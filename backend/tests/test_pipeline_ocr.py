import os
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

from app.pipeline import ocr


class PipelineOcrTests(unittest.TestCase):
    def test_local_pdf_engine_extracts_each_page(self):
        pages = [Mock(), Mock()]
        pages[0].extract_text.return_value = "Texte de la première page"
        pages[1].extract_text.return_value = None

        with patch.object(ocr, "PdfReader", return_value=SimpleNamespace(pages=pages)):
            result = ocr.LocalPdfEngine().read("exam.pdf")

        self.assertEqual(result.page_count, 2)
        self.assertIn("--- Page 1 ---\n\nTexte de la première page", result.text)
        self.assertIn("--- Page 2 ---", result.text)

    def test_read_document_uses_local_text_without_ocr_engine(self):
        page = Mock()
        page.extract_text.return_value = "Réponse texte"

        with (
            patch.object(ocr, "PdfReader", return_value=SimpleNamespace(pages=[page])),
            patch.dict(os.environ, {}, clear=True),
        ):
            result = ocr.read_document("submission.pdf")

        self.assertEqual(result, ocr.OcrResult("--- Page 1 ---\n\nRéponse texte", 1))

    def test_scanned_page_requires_groq_api_key_by_default(self):
        page = Mock()
        page.extract_text.return_value = None

        with (
            patch.object(ocr, "PdfReader", return_value=SimpleNamespace(pages=[page])),
            patch.dict(os.environ, {}, clear=True),
        ):
            with self.assertRaises(ocr.OcrConfigurationError):
                ocr.read_document("scan.pdf")

    def test_scanned_page_uses_groq_engine_by_default(self):
        page = Mock()
        page.extract_text.return_value = None
        writer = Mock()
        writer.write.side_effect = lambda file_obj: file_obj.write(b"temporary page")
        groq_engine = Mock()
        groq_engine.read.return_value = ocr.OcrResult("Texte OCR Groq", 1)

        with (
            patch.object(ocr, "PdfReader", return_value=SimpleNamespace(pages=[page])),
            patch.object(ocr, "PdfWriter", return_value=writer),
            patch.object(ocr, "GroqOcrEngine", return_value=groq_engine),
        ):
            result = ocr.read_document("scan.pdf")

        self.assertIn("--- Page 1 ---\n\nTexte OCR Groq", result.text)
        groq_engine.read.assert_called_once()

    def test_mixed_pdf_sends_only_scanned_page_to_engine(self):
        text_page = Mock()
        text_page.extract_text.return_value = "Texte déjà présent"
        scanned_page = Mock()
        scanned_page.extract_text.return_value = None
        writer = Mock()
        writer.write.side_effect = lambda file_obj: file_obj.write(b"temporary page")
        engine = Mock()
        engine.read.return_value = ocr.OcrResult("Texte OCR", 1)

        with (
            patch.object(
                ocr,
                "PdfReader",
                return_value=SimpleNamespace(pages=[text_page, scanned_page]),
            ),
            patch.object(ocr, "PdfWriter", return_value=writer),
        ):
            result = ocr.read_document("mixed.pdf", scanned_page_engine=engine)

        self.assertEqual(result.page_count, 2)
        self.assertIn("--- Page 1 ---\n\nTexte déjà présent", result.text)
        self.assertIn("--- Page 2 ---\n\nTexte OCR", result.text)
        writer.add_page.assert_called_once_with(scanned_page)
        engine.read.assert_called_once()
        self.assertFalse(Path(engine.read.call_args.args[0]).exists())

    def test_rejects_ocr_engine_that_returns_multiple_pages_for_one_page(self):
        page = Mock()
        page.extract_text.return_value = None
        writer = Mock()
        writer.write.side_effect = lambda file_obj: file_obj.write(b"temporary page")
        engine = Mock()
        engine.read.return_value = ocr.OcrResult("Texte OCR", 2)

        with (
            patch.object(ocr, "PdfReader", return_value=SimpleNamespace(pages=[page])),
            patch.object(ocr, "PdfWriter", return_value=writer),
        ):
            with self.assertRaisesRegex(ValueError, "doit retourner une page"):
                ocr.read_document("scan.pdf", scanned_page_engine=engine)

    def test_url_to_path_resolves_encoded_upload_path(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            previous_cwd = os.getcwd()
            try:
                os.chdir(temp_dir)
                upload = Path("uploads") / "exam copy.pdf"
                upload.parent.mkdir()
                upload.write_bytes(b"pdf")

                resolved = ocr.url_to_path(
                    "http://localhost:5000/uploads/exam%20copy.pdf"
                )
            finally:
                os.chdir(previous_cwd)

        self.assertEqual(resolved, os.path.normpath(str(Path(temp_dir) / upload)))

    def test_groq_request_sends_bearer_key_and_image(self):
        response = Mock(status_code=200)
        response.json.return_value = {
            "choices": [{"message": {"content": "Texte extrait"}}]
        }

        with patch.object(ocr.requests, "post", return_value=response) as post:
            result = ocr._transcribe_page("test-key", "vision-model", b"png-data")

        self.assertEqual(result, "Texte extrait")
        self.assertEqual(
            post.call_args.kwargs["headers"]["Authorization"], "Bearer test-key"
        )
        self.assertIn(
            "data:image/png;base64,",
            post.call_args.kwargs["json"]["messages"][0]["content"][1]["image_url"][
                "url"
            ],
        )


if __name__ == "__main__":
    unittest.main()
