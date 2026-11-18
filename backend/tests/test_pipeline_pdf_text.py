import os
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

from app.pipeline.ocr import (
    LocalPdfEngine,
    OcrResult,
    read_document,
    read_document_from_url,
    url_to_path,
)


class PipelinePdfTextTests(unittest.TestCase):
    def test_local_engine_extracts_each_page_without_remote_services(self):
        first_page = Mock()
        first_page.extract_text.return_value = "Texte de la première page"
        second_page = Mock()
        second_page.extract_text.return_value = None

        with patch(
            "app.pipeline.ocr.PdfReader",
            return_value=SimpleNamespace(pages=[first_page, second_page]),
        ):
            result = LocalPdfEngine().read("exam.pdf")

        self.assertEqual(result.page_count, 2)
        self.assertIn("--- Page 1 ---\n\nTexte de la première page", result.text)
        self.assertIn("--- Page 2 ---", result.text)

    def test_read_document_uses_local_engine_by_default(self):
        expected = OcrResult(text="Texte extrait", page_count=1)
        engine = Mock()
        engine.read.return_value = expected

        with patch("app.pipeline.ocr.LocalPdfEngine", return_value=engine):
            result = read_document("exam.pdf")

        self.assertEqual(result, expected)
        engine.read.assert_called_once_with("exam.pdf")

    def test_read_document_allows_injecting_an_engine(self):
        expected = OcrResult(text="Texte personnalisé", page_count=1)
        engine = Mock()
        engine.read.return_value = expected

        result = read_document("exam.pdf", engine=engine)

        self.assertEqual(result, expected)
        engine.read.assert_called_once_with("exam.pdf")

    def test_url_to_path_resolves_encoded_upload_url(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            previous_cwd = os.getcwd()
            try:
                os.chdir(temp_dir)
                upload = Path("uploads") / "exam copy.pdf"
                upload.parent.mkdir()
                upload.write_bytes(b"pdf")

                result = url_to_path(
                    "http://localhost:5000/uploads/exam%20copy.pdf"
                )
            finally:
                os.chdir(previous_cwd)

        self.assertEqual(result, os.path.normpath(str(Path(temp_dir) / upload)))

    def test_url_to_path_rejects_missing_upload_marker(self):
        with self.assertRaises(FileNotFoundError):
            url_to_path("https://example.test/exam.pdf")

    def test_read_document_from_url_reads_resolved_local_file(self):
        expected = OcrResult(text="Texte extrait", page_count=1)
        engine = Mock()
        engine.read.return_value = expected

        with patch(
            "app.pipeline.ocr.url_to_path", return_value="uploads/exam.pdf"
        ) as resolve_path:
            result = read_document_from_url(
                "http://localhost:5000/uploads/exam.pdf",
                engine=engine,
            )

        resolve_path.assert_called_once_with(
            "http://localhost:5000/uploads/exam.pdf"
        )
        engine.read.assert_called_once_with("uploads/exam.pdf")
        self.assertEqual(result, expected)


if __name__ == "__main__":
    unittest.main()
