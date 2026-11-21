import io
import os
from pathlib import Path
from unittest.mock import patch

import pytest

pymupdf = pytest.importorskip("pymupdf")
pdfium = pytest.importorskip("pypdfium2")
Image = pytest.importorskip("PIL.Image")

from app.pipeline import ocr  # noqa: E402


def _scan_png(top_black=True):
    img = Image.new("RGB", (400, 600), "white")
    px = img.load()
    for x in range(50, 350):
        for y in list(range(10, 50)) + list(range(300, 350)):   # "name" at the top, "answer" in the middle
            px[x, y] = (0, 0, 0)
    buf = io.BytesIO(); img.save(buf, format="PNG")
    return buf.getvalue()


def _text_pdf(path, pages=2):
    doc = pymupdf.open()
    for n in range(1, pages + 1):
        p = doc.new_page()
        p.insert_text((72, 120), f"Nom : Benjabar Chaimae (page {n})", fontsize=14)
        p.insert_text((72, 200), "Reponse : un pointeur contient une adresse memoire.", fontsize=12)
    doc.save(str(path))


def _scan_pdf(path, pages=1, with_text_first=False):
    doc = pymupdf.open()
    for n in range(1, pages + 1):
        p = doc.new_page(width=400, height=600)
        if with_text_first and n == 1:
            p.insert_text((72, 120), "Texte numerique de la premiere page, assez long.", fontsize=12)
        else:
            p.insert_image(p.rect, stream=_scan_png())
    doc.save(str(path))


class Recorder:
    """Fake OCR engine: remembers the (single-page) PDFs it receives and renders them."""
    def __init__(self):
        self.renders = []

    def read(self, path):
        pdf = pdfium.PdfDocument(path)
        self.renders.append(pdf[0].render(scale=1).to_pil().convert("L"))
        return ocr.OcrResult("texte ocr", 1)


def test_pdf_texte_ne_demande_ni_cle_ni_ocr(tmp_path):
    src = tmp_path / "t.pdf"; _text_pdf(src)
    with patch.dict(os.environ, {}, clear=True):
        res = ocr.read_document(str(src), header_ratio=0.15)       # no engine, no key
    assert res.page_count == 2 and "Benjabar" in res.text and "adresse memoire" in res.text


def test_page_scannee_1_est_masquee_et_page_2_intacte(tmp_path):
    src = tmp_path / "s.pdf"; _scan_pdf(src, pages=2)
    rec = Recorder()
    res = ocr.read_document(str(src), scanned_page_engine=rec, header_ratio=0.15)
    assert res.page_count == 2 and len(rec.renders) == 2
    first, second = rec.renders
    w, h = first.size
    assert first.getpixel((w // 2, int(h * 0.05))) > 200      # name masked on page 1
    assert first.getpixel((w // 2, int(h * 0.54))) < 60       # answer kept
    assert second.getpixel((w // 2, int(h * 0.05))) < 60      # page 2 untouched


def test_sans_masque_par_defaut(tmp_path):
    src = tmp_path / "s.pdf"; _scan_pdf(src, pages=1)
    rec = Recorder()
    ocr.read_document(str(src), scanned_page_engine=rec)
    w, h = rec.renders[0].size
    assert rec.renders[0].getpixel((w // 2, int(h * 0.05))) < 60


def test_pdf_mixte_seule_la_page_scannee_part_a_l_ocr(tmp_path):
    src = tmp_path / "m.pdf"; _scan_pdf(src, pages=2, with_text_first=True)
    rec = Recorder()
    res = ocr.read_document(str(src), scanned_page_engine=rec, header_ratio=0.15)
    assert len(rec.renders) == 1                               # only page 2 went out
    assert "Texte numerique" in res.text and "texte ocr" in res.text
    w, h = rec.renders[0].size
    assert rec.renders[0].getpixel((w // 2, int(h * 0.05))) < 60   # page 2: not masked (only page 1 is)


def test_cle_llm_non_reutilisee_pour_un_autre_fournisseur():
    env = {"OCR_BASE_URL": "https://autre.example/v1", "OCR_MODEL": "m", "LLM_API_KEY": "cle-groq",
           "LLM_BASE_URL": "https://api.groq.com/openai/v1"}
    with patch.dict(os.environ, env, clear=True):
        with pytest.raises(ocr.OcrConfigurationError):
            ocr.RemoteOcrEngine()


def test_cle_llm_reutilisee_pour_le_meme_fournisseur():
    env = {"OCR_BASE_URL": "https://api.groq.com/openai/v1", "OCR_MODEL": "m", "LLM_API_KEY": "cle-groq",
           "LLM_BASE_URL": "https://api.groq.com/openai/v1"}
    with patch.dict(os.environ, env, clear=True):
        assert ocr.RemoteOcrEngine().api_key == "cle-groq"


def test_modele_ocr_obligatoire_pas_de_repli_sur_le_modele_texte():
    with patch.dict(os.environ, {"OCR_API_KEY": "k", "LLM_MODEL": "qwen/qwen3-32b"}, clear=True):
        with pytest.raises(ocr.OcrConfigurationError, match="OCR_MODEL"):
            ocr.RemoteOcrEngine()


def test_url_to_path_refuse_de_sortir_du_dossier_uploads(tmp_path):
    prev = os.getcwd()
    try:
        os.chdir(tmp_path)
        (tmp_path / "uploads").mkdir()
        (tmp_path / "secret.txt").write_text("x")
        with pytest.raises(FileNotFoundError):
            ocr.url_to_path("http://localhost:5000/uploads/../secret.txt")
        (tmp_path / "uploads" / "a b.pdf").write_bytes(b"pdf")
        assert ocr.url_to_path("http://localhost:5000/uploads/a%20b.pdf").endswith("a b.pdf")
    finally:
        os.chdir(prev)
