"""Read PDFs locally and send only the scanned pages to a remote OCR service."""

import base64
import logging
import os
import tempfile
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol
from urllib.parse import unquote, urlparse

from pypdf import PageObject, PdfReader, PdfWriter

from app.pipeline.anonymize import mask_pdf_header
from app.pipeline.llm_client import GroqLlmClient

logger = logging.getLogger(__name__)

DEFAULT_BASE_URL = "https://api.groq.com/openai/v1"


@dataclass(frozen=True)
class OcrResult:
    text: str
    page_count: int


class OcrEngine(Protocol):
    def read(self, path: str) -> OcrResult:
        """Read a local PDF file and return its text and page count."""


class OcrConfigurationError(RuntimeError):
    """Raised when a required OCR provider is not configured."""


class LocalPdfEngine:
    """Extract selectable text from a local PDF without calling an external model."""

    def read(self, path: str) -> OcrResult:
        reader = PdfReader(path)
        pages = [
            f"--- Page {index} ---\n\n{self.read_page(page)}"
            for index, page in enumerate(reader.pages, start=1)
        ]
        return OcrResult(text="\n\n".join(pages).strip(), page_count=len(reader.pages))

    @staticmethod
    def read_page(page: PageObject) -> str:
        return (page.extract_text() or "").strip()


class RemoteOcrEngine:
    """Transcribe scanned pages through a configurable OpenAI-compatible vision API."""

    def __init__(self) -> None:
        self.base_url = (
            os.getenv("OCR_BASE_URL") or os.getenv("LLM_BASE_URL") or DEFAULT_BASE_URL
        ).rstrip("/")
        # No silent fallback to the text model: OCR needs a model that accepts images.
        model = os.getenv("OCR_MODEL")
        if not model:
            raise OcrConfigurationError(
                "OCR_MODEL manquante : choisissez un modèle qui accepte les images."
            )
        self.model: str = model
        api_key = os.getenv("OCR_API_KEY") or self._shared_llm_key()
        if not api_key:
            raise OcrConfigurationError(
                "OCR_API_KEY manquante : impossible de lire une page scannée."
            )
        self.api_key: str = api_key

    def _shared_llm_key(self) -> str | None:
        """Reuse the LLM key only when the LLM and OCR URLs point to the same provider.

        Otherwise the key of one provider would be sent to another one.
        """
        llm_url = (os.getenv("LLM_BASE_URL") or DEFAULT_BASE_URL).rstrip("/")
        if llm_url != self.base_url:
            return None
        return os.getenv("LLM_API_KEY") or os.getenv("GROQ_API_KEY")

    def read(self, path: str) -> OcrResult:
        import pymupdf

        document = pymupdf.open(path)
        pages = []
        try:
            for index, page in enumerate(document, start=1):
                image = _prepare_handwriting_image(page)
                text = _transcribe_page(
                    self.api_key, self.model, image, base_url=self.base_url
                )
                pages.append(f"--- Page {index} ---\n\n{text}")
        finally:
            document.close()
        return OcrResult(text="\n\n".join(pages).strip(), page_count=len(pages))

    def read_twice(self, path: str) -> tuple[OcrResult, OcrResult]:
        """Read a scanned document twice for an independent confidence check."""
        first = self.read(path)
        second = self.read(path)
        return first, second


class GroqOcrEngine(RemoteOcrEngine):
    """Backward-compatible name for the default remote OCR engine."""


def _prepare_handwriting_image(page) -> bytes:
    """Render a scanned page at high resolution and improve faint handwriting."""
    dpi = int(os.getenv("OCR_RENDER_DPI", "300"))
    if not 72 <= dpi <= 600:
        raise ValueError("OCR_RENDER_DPI doit être compris entre 72 et 600.")
    clip_limit = float(os.getenv("OCR_CONTRAST_CLIP_LIMIT", "2.0"))
    if clip_limit <= 0:
        raise ValueError("OCR_CONTRAST_CLIP_LIMIT doit être supérieur à zéro.")

    import cv2
    import numpy as np
    import pymupdf

    pixmap = page.get_pixmap(dpi=dpi, colorspace=pymupdf.csGRAY, alpha=False)
    grayscale = np.frombuffer(pixmap.samples, dtype=np.uint8).reshape(
        pixmap.height, pixmap.width
    )
    contrast = cv2.createCLAHE(
        clipLimit=clip_limit, tileGridSize=(8, 8)
    ).apply(grayscale)
    softened = cv2.GaussianBlur(contrast, (0, 0), sigmaX=1.0)
    sharpened = cv2.addWeighted(contrast, 1.35, softened, -0.35, 0)
    encoded, png = cv2.imencode(".png", sharpened)
    if not encoded:
        raise RuntimeError("Impossible d'encoder l'image préparée pour l'OCR.")
    return png.tobytes()


def url_to_path(file_url: str) -> str:
    """Resolve an upload URL or local path to an existing local file inside ./uploads."""
    if file_url and os.path.isfile(file_url):
        return file_url

    url_path = unquote(urlparse(file_url).path if "://" in file_url else file_url)
    marker = "/uploads/"
    index = url_path.find(marker)
    if index == -1:
        raise FileNotFoundError(f"Chemin d'upload introuvable dans {file_url}")

    relative = url_path[index + 1 :].replace("/", os.sep)
    uploads_root = os.path.normpath(os.path.join(os.getcwd(), "uploads"))
    path = os.path.normpath(os.path.join(os.getcwd(), relative))
    if os.path.commonpath([uploads_root, path]) != uploads_root:    # block ../ escapes
        raise FileNotFoundError(f"Chemin hors du dossier uploads : {file_url}")
    if not os.path.isfile(path):
        raise FileNotFoundError(f"PDF introuvable : {path}")
    return path


def read_document(
    path: str,
    scanned_page_engine: OcrEngine | None = None,
    header_ratio: float = 0.0,
    engine: OcrEngine | None = None,
) -> OcrResult:
    """Read text pages locally and send only scanned pages to the OCR engine.

    Pass the ORIGINAL pdf: masking it first would remove its text layer.
    header_ratio blanks the top of page 1 (student name) of a scanned page before it
    leaves the server. Text pages keep their text: run anonymize_text on the result.
    """
    if engine is not None:
        return engine.read(path)
    local_engine = LocalPdfEngine()
    ocr_engine = scanned_page_engine
    min_chars = int(os.getenv("PDF_TEXT_MIN_CHARS", "10"))

    if ocr_engine is None:
        initial_result = local_engine.read(path)
        try:
            reader = PdfReader(path)
            scanned_pages = [
                (index, page)
                for index, page in enumerate(reader.pages, start=1)
                if len(local_engine.read_page(page)) < min_chars
            ]
        except (FileNotFoundError, OSError):
            return initial_result
        if not scanned_pages:
            return initial_result
        ocr_engine = GroqOcrEngine()
    else:
        reader = PdfReader(path)
        scanned_pages = [
            (index, page)
            for index, page in enumerate(reader.pages, start=1)
            if len(local_engine.read_page(page)) < min_chars
        ]

    pages = []
    processed_scans = 0
    for index, page in enumerate(reader.pages, start=1):
        text = local_engine.read_page(page)
        if len(text) < min_chars:
            text = _read_scanned_page(
                page,
                ocr_engine,
                index,
                header_ratio if index == 1 else 0.0,
            )
            processed_scans += 1
        pages.append(f"--- Page {index} ---\n\n{text}")

    logger.info(
        "PDF lu : %s pages au total, %s pages traitées par OCR",
        len(reader.pages),
        processed_scans,
    )
    return OcrResult(text="\n\n".join(pages).strip(), page_count=len(reader.pages))


def read_document_twice(
    path: str,
    *,
    scanned_page_engine: OcrEngine,
    header_ratio: float = 0.0,
) -> tuple[OcrResult, OcrResult]:
    """Read a document twice concurrently for confidence scoring."""
    with ThreadPoolExecutor(max_workers=2) as executor:
        first = executor.submit(
            read_document,
            path,
            scanned_page_engine=scanned_page_engine,
            header_ratio=header_ratio,
        )
        second = executor.submit(
            read_document,
            path,
            scanned_page_engine=scanned_page_engine,
            header_ratio=header_ratio,
        )
        return first.result(), second.result()


def _read_scanned_page(
    page: PageObject, engine: OcrEngine, page_number: int, header_ratio: float = 0.0
) -> str:
    with tempfile.TemporaryDirectory(prefix="pipeline-ocr-") as temp_dir:
        page_path = Path(temp_dir) / f"page-{page_number}.pdf"
        writer = PdfWriter()
        writer.add_page(page)
        with page_path.open("wb") as page_file:
            writer.write(page_file)
        if header_ratio > 0:
            page_path.write_bytes(mask_pdf_header(page_path.read_bytes(), header_ratio))

        result = engine.read(str(page_path))
        if result.page_count != 1:
            raise ValueError(
                f"Le moteur OCR doit retourner une page pour la page {page_number}, "
                f"mais en a retourné {result.page_count}."
            )
        return result.text.strip()


def _transcribe_page(
    api_key: str, model: str, png: bytes, *, base_url: str | None = None
) -> str:
    encoded = base64.b64encode(png).decode("ascii")
    client = GroqLlmClient(
        base_url=(base_url or os.getenv("OCR_BASE_URL") or os.getenv("LLM_BASE_URL") or DEFAULT_BASE_URL),
        api_key=api_key,
        model=model,
    )
    content = client.chat(
        [
            {
                "role": "user",
                "content": [
                    {
                        "type": "text",
                        "text": (
                            "Transcris fidèlement tout le texte visible sur cette page, "
                            "y compris l'écriture manuscrite. Ne devine pas les mots "
                            "illisibles : remplace chaque mot ou passage impossible à lire "
                            "par [illisible]. Respecte l'orthographe et la mise en ordre "
                            "du texte. Réponds uniquement avec la transcription, sans commentaire."
                        ),
                    },
                    {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{encoded}"}},
                ],
            }
        ],
        temperature=0,
    )
    return content.strip()


def read_document_from_url(
    file_url: str,
    engine: OcrEngine | None = None,
    *,
    scanned_page_engine: OcrEngine | None = None,
    header_ratio: float = 0.0,
) -> OcrResult:
    """Resolve a saved upload URL, then read the local PDF."""
    return read_document(
        url_to_path(file_url),
        scanned_page_engine=scanned_page_engine,
        header_ratio=header_ratio,
        engine=engine,
    )
