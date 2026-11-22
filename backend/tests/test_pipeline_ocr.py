import os
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

from app.pipeline import ocr


class PipelineOcrTests(unittest.TestCase):
    def test_remote_ocr_requires_an_api_key(self):
        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaises(ocr.OcrConfigurationError):
                ocr.RemoteOcrEngine()

    def test_remote_ocr_uses_dedicated_environment(self):
        with patch.dict(
            os.environ,
            {
                "OCR_BASE_URL": "https://ocr.example/v1",
                "OCR_API_KEY": "remote-key",
                "OCR_MODEL": "remote-ocr-model",
            },
            clear=True,
        ):
            engine = ocr.RemoteOcrEngine()

        self.assertEqual(engine.base_url, "https://ocr.example/v1")
        self.assertEqual(engine.api_key, "remote-key")
        self.assertEqual(engine.model, "remote-ocr-model")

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

    def test_transcribe_page_sends_image_through_the_llm_client(self):
        with patch.object(ocr, "GroqLlmClient") as client_cls:
            client_cls.return_value.chat.return_value = " Texte extrait "
            result = ocr._transcribe_page(
                "test-key", "vision-model", b"png-data", base_url="https://ocr.example/v1"
            )
        self.assertEqual(result, "Texte extrait")
        client_cls.assert_called_once_with(
            base_url="https://ocr.example/v1", api_key="test-key", model="vision-model"
        )
        content = client_cls.return_value.chat.call_args.args[0][0]["content"]
        self.assertTrue(content[1]["image_url"]["url"].startswith("data:image/png;base64,"))
        self.assertIn("[illisible]", content[0]["text"])
        self.assertIn("écriture manuscrite", content[0]["text"])

    def test_handwriting_preprocessing_renders_high_resolution_grayscale(self):
        try:
            import cv2
            import numpy as np
            import pymupdf
        except ImportError as error:
            self.skipTest(f"dépendance OCR indisponible : {error.name}")

        document = pymupdf.open()
        page = document.new_page(width=72, height=72)
        page.insert_text((8, 36), "Réponse", fontsize=12)
        with patch.dict(os.environ, {"OCR_RENDER_DPI": "300"}, clear=False):
            image_bytes = ocr._prepare_handwriting_image(page)
        document.close()

        image = cv2.imdecode(np.frombuffer(image_bytes, dtype=np.uint8), cv2.IMREAD_UNCHANGED)
        self.assertEqual(image.shape, (300, 300))
        self.assertEqual(image.dtype, np.uint8)

    def test_handwriting_preprocessing_rejects_invalid_resolution(self):
        with (
            patch.dict(os.environ, {"OCR_RENDER_DPI": "50"}, clear=False),
            self.assertRaisesRegex(ValueError, "OCR_RENDER_DPI"),
        ):
            ocr._prepare_handwriting_image(Mock())


if __name__ == "__main__":
    unittest.main()
