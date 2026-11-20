import base64
from types import SimpleNamespace as NS
from unittest.mock import patch

import pymupdf
import pytest

from app.pipeline.anonymize import (
    anonymize_data,
    anonymize_text,
    anonymized_pdf_data_url,
    mask_header,
    mask_pdf_header,
    student_terms,
)


def test_student_terms_nom_et_email():
    terms = student_terms(NS(name="Chaimae Benjabar", email="chaimae.benjabar@example.com"))
    assert "Chaimae Benjabar" in terms and "Chaimae" in terms and "Benjabar" in terms
    assert "chaimae.benjabar@example.com" in terms and "chaimae.benjabar" in terms
    assert terms == sorted(terms, key=len, reverse=True)


def test_student_terms_ignore_les_particules_courtes():
    terms = student_terms(NS(name="El Idrissi", email=None))
    assert "El" not in terms and "Idrissi" in terms


def test_student_terms_sans_donnees():
    assert student_terms(NS(name=None, email=None)) == []


def test_student_terms_includes_student_identifier():
    assert "student-123" in student_terms(
        NS(name=None, email=None, id="student-123")
    )


def test_anonymize_nom_insensible_a_la_casse():
    out = anonymize_text("Je suis CHAIMAE Benjabar.", ["Chaimae", "Benjabar"])
    assert "chaimae" not in out.lower() and "benjabar" not in out.lower()
    assert out.count("[ÉTUDIANT]") == 2


def test_anonymize_mot_entier_seulement():
    # « ali » ne doit pas casser « capitale »
    assert anonymize_text("La capitale du Maroc", ["Ali"]) == "La capitale du Maroc"


def test_anonymize_email_telephone_identifiant():
    out = anonymize_text("Mail : a.b@ecole.ma, tél 06 12 34 56 78, code 123456789")
    assert "[EMAIL]" in out and "[TÉLÉPHONE]" in out and "[ID]" in out
    assert "ecole.ma" not in out and "56 78" not in out and "123456789" not in out


def test_anonymize_telephone_international():
    assert "[TÉLÉPHONE]" in anonymize_text("Appelez le +212612345678")


def test_anonymize_regex_identifiant_personnalisee():
    assert anonymize_text("CNE K1234567", id_regex=r"[A-Z]\d{7}") == "CNE [ID]"


def test_anonymize_ne_masque_pas_un_nombre_court():
    assert anonymize_text("Le résultat est 12345") == "Le résultat est 12345"


def test_anonymize_texte_vide():
    assert anonymize_text("") == ""
    assert anonymize_text(None) is None


def test_anonymize_data_scrubs_nested_ocr_strings_and_preserves_shape():
    data = {
        "sections": [
            {
                "title": "Chaimae Benjabar",
                "answers": ["chaimae.benjabar@example.com", "123456789"],
                "points": 2,
            }
        ]
    }

    result = anonymize_data(data, ["Chaimae Benjabar", "chaimae.benjabar"])

    assert result["sections"][0]["title"] == "[ÉTUDIANT]"
    assert result["sections"][0]["answers"] == ["[EMAIL]", "[ID]"]
    assert result["sections"][0]["points"] == 2


def test_anonymized_pdf_url_encodes_the_masked_pdf():
    with patch(
        "app.pipeline.anonymize.mask_pdf_header",
        return_value=b"masked-pdf",
    ) as mask:
        result = anonymized_pdf_data_url(b"original-pdf")

    mask.assert_called_once_with(b"original-pdf", ratio=0.15)
    assert result == (
        "data:application/pdf;base64,"
        + base64.b64encode(b"masked-pdf").decode("ascii")
    )


def test_mask_header_blanchit_le_haut():
    Image = pytest.importorskip("PIL.Image")
    img = Image.new("RGB", (100, 200), "black")
    out = mask_header(img, 0.15)
    assert out.getpixel((50, 5)) == (255, 255, 255)
    assert out.getpixel((50, 100)) == (0, 0, 0)
    assert img.getpixel((50, 5)) == (0, 0, 0)


def test_mask_pdf_header_garde_les_pages_et_masque_le_haut():
    source = pymupdf.open()
    source.set_metadata(
        {
            "title": "Student report",
            "author": "Chaimae Benjabar",
            "subject": "",
            "keywords": "",
            "creator": "",
            "producer": "",
            "creationDate": "",
            "modDate": "",
            "trapped": "",
        }
    )
    first_page = source.new_page(width=400, height=600)
    first_page.draw_rect(pymupdf.Rect(50, 10, 350, 50), color=None, fill=(0, 0, 0))
    first_page.draw_rect(pymupdf.Rect(50, 300, 350, 350), color=None, fill=(0, 0, 0))
    second_page = source.new_page(width=400, height=600)
    second_page.draw_rect(pymupdf.Rect(50, 10, 350, 50), color=None, fill=(0, 0, 0))
    original = source.tobytes()
    source.close()

    masked = mask_pdf_header(original, ratio=0.15)
    document = pymupdf.open(stream=masked, filetype="pdf")
    assert document.page_count == 2
    assert not document.metadata["author"]
    first = document[0].get_pixmap()
    second = document[1].get_pixmap()
    assert min(first.pixel(200, 30)) > 200
    assert max(first.pixel(200, 325)) < 60
    assert max(second.pixel(200, 30)) < 60
    document.close()


def test_mask_pdf_header_ratio_zero_ne_change_rien():
    assert mask_pdf_header(b"%PDF-fake", ratio=0) == b"%PDF-fake"