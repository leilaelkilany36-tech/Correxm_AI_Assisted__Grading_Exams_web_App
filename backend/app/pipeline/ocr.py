"""Lecture locale des PDF et OCR Groq page par page pour les scans."""

import base64
import logging
import os
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol
from urllib.parse import unquote, urlparse

import requests
from pypdf import PageObject, PdfReader, PdfWriter

logger = logging.getLogger(__name__)

GROQ_CHAT_URL = "https://api.groq.com/openai/v1/chat/completions"
"""Local PDF text extraction behind a replaceable document-reading interface."""

import os
from dataclasses import dataclass
from typing import Protocol
from urllib.parse import unquote, urlparse

from pypdf import PdfReader


@dataclass(frozen=True)
class OcrResult:
    text: str
    page_count: int


class OcrEngine(Protocol):
    def read(self, path: str) -> OcrResult:
        """Lit un fichier PDF local et renvoie le texte ainsi que le nombre de pages."""


class OcrConfigurationError(RuntimeError):
    """Raised when a required OCR provider is not configured."""


class LocalPdfEngine:
    """Extrait la couche texte d'un PDF numérique sans appeler de modèle."""
        """Read a local document and return its text and page count."""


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


class GroqOcrEngine:
    """Transcrit un PDF scanné avec le modèle multimodal configuré sur Groq."""

    def __init__(self) -> None:
        api_key = os.getenv("GROQ_API_KEY")
        if not api_key:
            raise OcrConfigurationError(
                "GROQ_API_KEY manquante : impossible de lire une page scannée."
            )
        self.api_key: str = api_key
        self.model = os.getenv("GROQ_MODEL", "qwen/qwen3.8-27b")

    def read(self, path: str) -> OcrResult:
        import pymupdf

        document = pymupdf.open(path)
        pages = []
        try:
            for index, page in enumerate(document, start=1):
                image = page.get_pixmap(dpi=120).tobytes("png")
                pages.append(
                    f"--- Page {index} ---\n\n"
                    f"{_transcribe_page(self.api_key, self.model, image)}"
                )
        finally:
            document.close()
        return OcrResult(text="\n\n".join(pages).strip(), page_count=len(pages))


def url_to_path(file_url: str) -> str:
    """Retrouve le fichier dans uploads/ à partir de l'URL enregistrée en base."""
            f"--- Page {index} ---\n\n{page.extract_text() or ''}".rstrip()
            for index, page in enumerate(reader.pages, start=1)
        ]
        return OcrResult(
            text="\n\n".join(pages).strip(),
            page_count=len(reader.pages),
        )


def url_to_path(file_url: str) -> str:
    """Resolve an upload URL or local path to an existing local file."""
    if file_url and os.path.isfile(file_url):
        return file_url

    url_path = unquote(urlparse(file_url).path if "://" in file_url else file_url)
    marker = "/uploads/"
    index = url_path.find(marker)
    if index == -1:
        raise FileNotFoundError(f"Chemin d'upload introuvable dans {file_url}")

    relative = url_path[index + 1 :].replace("/", os.sep)
    path = os.path.normpath(os.path.join(os.getcwd(), relative))
    if not os.path.isfile(path):
        raise FileNotFoundError(f"PDF introuvable : {path}")
    return path


def read_document(
    path: str, scanned_page_engine: OcrEngine | None = None
) -> OcrResult:
    """Lit les pages textuelles localement et envoie uniquement les scans à Groq."""
    reader = PdfReader(path)
    pages = []
    scanned_pages = 0
    local_engine = LocalPdfEngine()
    ocr_engine = scanned_page_engine

    for index, page in enumerate(reader.pages, start=1):
        text = local_engine.read_page(page)
        if not text:
            if ocr_engine is None:
                ocr_engine = GroqOcrEngine()
            text = _read_scanned_page(page, ocr_engine, index)
            scanned_pages += 1
        pages.append(f"--- Page {index} ---\n\n{text}")

    logger.info(
        "PDF lu : %s pages au total, %s pages traitées par OCR",
        len(reader.pages),
        scanned_pages,
    )
    return OcrResult(text="\n\n".join(pages).strip(), page_count=len(reader.pages))


def _read_scanned_page(page: PageObject, engine: OcrEngine, page_number: int) -> str:
    with tempfile.TemporaryDirectory(prefix="pipeline-ocr-") as temp_dir:
        page_path = Path(temp_dir) / f"page-{page_number}.pdf"
        writer = PdfWriter()
        writer.add_page(page)
        with page_path.open("wb") as page_file:
            writer.write(page_file)

        result = engine.read(str(page_path))
        if result.page_count != 1:
            raise ValueError(
                f"Le moteur OCR doit retourner une page pour la page {page_number}, "
                f"mais en a retourné {result.page_count}."
            )
        return result.text.strip()


def _transcribe_page(api_key: str, model: str, png: bytes) -> str:
    encoded = base64.b64encode(png).decode("ascii")
    response = requests.post(
        GROQ_CHAT_URL,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        json={
            "model": model,
            "temperature": 0,
            "messages": [
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "text",
                            "text": (
                                "Transcris fidèlement tout le texte visible sur cette page. "
                                "Réponds uniquement avec le texte, sans commentaire."
                            ),
                        },
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:image/png;base64,{encoded}"
                            },
                        },
                    ],
                }
            ],
        },
        timeout=120,
    )
    if response.status_code != 200:
        raise RuntimeError(
            f"Groq OCR a répondu {response.status_code} : {response.text}"
        )

    try:
        content = response.json()["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError) as exc:
        raise RuntimeError("Réponse Groq OCR invalide.") from exc
    if not isinstance(content, str):
        raise RuntimeError("Réponse Groq OCR invalide : texte attendu.")
    return content.strip()
    marker_index = url_path.find(marker)
    if marker_index == -1:
        raise FileNotFoundError(f"Upload path not found in {file_url}")

    relative_path = url_path[marker_index + 1 :].replace("/", os.sep)
    upload_root = os.path.abspath(os.getcwd())
    resolved_path = os.path.abspath(os.path.join(upload_root, relative_path))
    if os.path.commonpath((upload_root, resolved_path)) != upload_root:
        raise FileNotFoundError(f"Upload path is outside the local uploads directory")
    if not os.path.isfile(resolved_path):
        raise FileNotFoundError(f"PDF not found: {resolved_path}")
    return resolved_path


def read_document(path: str, engine: OcrEngine | None = None) -> OcrResult:
    """Read a local PDF using the supplied engine or the default pypdf engine."""
    selected_engine = engine if engine is not None else LocalPdfEngine()
    return selected_engine.read(path)


def read_document_from_url(
    file_url: str, engine: OcrEngine | None = None
) -> OcrResult:
    """Resolve a saved upload URL, then read the local PDF."""
    return read_document(url_to_path(file_url), engine)
