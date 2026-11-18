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
        """Read a local document and return its text and page count."""


class LocalPdfEngine:
    """Extract selectable text from a local PDF without calling an external model."""

    def read(self, path: str) -> OcrResult:
        reader = PdfReader(path)
        pages = [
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
