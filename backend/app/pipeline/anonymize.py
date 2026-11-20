"""Retrait des informations personnelles avant tout envoi à un service externe (IA, OCR)."""
import base64
import os
import re

PLACEHOLDER = "[ÉTUDIANT]"
EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
PHONE_RE = re.compile(r"(?<!\d)(?:\+212|00212|0)[\s.-]?[5-7](?:[\s.-]?\d){8}(?!\d)")
DEFAULT_ID_REGEX = r"(?<!\d)\d{8,12}(?!\d)"   # suite de 8 à 12 chiffres : à adapter au format de votre établissement


def student_terms(student):
    """Return a student's name, email, and identifier terms, longest first."""
    terms = set()
    name = (getattr(student, "name", None) or "").strip()
    email = (getattr(student, "email", None) or "").strip()
    if name:
        terms.add(name)
        terms.update(p for p in re.split(r"[\s\-']+", name) if len(p) >= 3)
    if email:
        terms.add(email)
        terms.add(email.split("@")[0])
    identifier = (getattr(student, "id", None) or "").strip()
    if identifier:
        terms.add(identifier)
    return sorted((t for t in terms if t), key=len, reverse=True)


def anonymize_text(text, known_terms=None, id_regex=None):
    """Remplace nom, e-mail, téléphone et identifiants par des repères neutres."""
    if not text:
        return text
    text = EMAIL_RE.sub("[EMAIL]", text)
    text = PHONE_RE.sub("[TÉLÉPHONE]", text)
    pattern = id_regex if id_regex is not None else os.getenv("ANONYMIZE_ID_REGEX", DEFAULT_ID_REGEX)
    if pattern:
        text = re.sub(pattern, "[ID]", text)

    terms = sorted({t.strip() for t in (known_terms or []) if t and t.strip()}, key=len, reverse=True)
    for term in terms:
        text = re.sub(r"(?<!\w)" + re.escape(term) + r"(?!\w)", PLACEHOLDER, text, flags=re.IGNORECASE)
    return text


def anonymize_data(value, known_terms=None):
    """Anonymize every string in a nested OCR result while preserving its shape."""
    if isinstance(value, str):
        return anonymize_text(value, known_terms)
    if isinstance(value, list):
        return [anonymize_data(item, known_terms) for item in value]
    if isinstance(value, dict):
        return {
            key: anonymize_data(item, known_terms)
            for key, item in value.items()
        }
    return value


def anonymized_pdf_data_url(pdf_bytes, ratio=0.15):
    """Mask the first-page identity header before encoding a PDF for remote OCR."""
    anonymized_pdf = mask_pdf_header(pdf_bytes, ratio=ratio)
    encoded_pdf = base64.b64encode(anonymized_pdf).decode("ascii")
    return f"data:application/pdf;base64,{encoded_pdf}"


def mask_header(img, ratio=0.15):
    """Copie de l'image (PIL) dont la partie haute est remplie en blanc."""
    from PIL import ImageDraw
    out = img.copy()
    ratio = max(0.0, min(float(ratio), 1.0))
    if ratio > 0:
        ImageDraw.Draw(out).rectangle([0, 0, out.width, int(out.height * ratio)], fill="white")
    return out


def mask_pdf_header(pdf_bytes, ratio=0.15):
    """Redact the top area of the first PDF page while preserving other content."""
    if not ratio or ratio <= 0:
        return pdf_bytes
    import pymupdf

    with pymupdf.open(stream=pdf_bytes, filetype="pdf") as document:
        if not document.page_count:
            return pdf_bytes
        document.set_metadata(
            {
                "title": "",
                "author": "",
                "subject": "",
                "keywords": "",
                "creator": "",
                "producer": "",
                "creationDate": "",
                "modDate": "",
                "trapped": "",
            }
        )
        document.del_xml_metadata()
        page = document[0]
        header_bottom = page.rect.y0 + page.rect.height * max(
            0.0,
            min(float(ratio), 1.0),
        )
        header = pymupdf.Rect(
            page.rect.x0,
            page.rect.y0,
            page.rect.x1,
            header_bottom,
        )
        page.add_redact_annot(header, fill=(1, 1, 1), cross_out=False)
        page.apply_redactions(images=1)
        return document.tobytes(garbage=4, deflate=True)