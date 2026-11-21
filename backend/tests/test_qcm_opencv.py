import io

import pytest

np = pytest.importorskip("numpy")
cv2 = pytest.importorskip("cv2")
PIL_Image = pytest.importorskip("PIL.Image")
from PIL import ImageDraw, ImageFont, ImageFilter  # noqa: E402

from app.pipeline.qcm_opencv import (  # noqa: E402
    detect_marks, detect_marks_by_question, group_boxes, render_pdf_page_images,
)

W, H = 1240, 1754                       # A4 à 150 dpi


def _font():
    for name in ("DejaVuSans.ttf", "arial.ttf"):       # Linux, puis Windows
        try:
            return ImageFont.truetype(name, 30)
        except OSError:
            continue
    return ImageFont.load_default()


FONT = _font()


def _page(questions, text=True, scan=False):
    """questions : liste de listes de styles par case (None = vide, 'x', 'tick', 'fill')."""
    im = PIL_Image.new("RGB", (W, H), "white")
    d = ImageDraw.Draw(im)
    if text:
        for i in range(25):
            d.text((80, 120 + i * 60), f"Question {i + 1} : Quelle option décrit un pointeur ?", fill="black", font=FONT)
    y = 300
    for options in questions:
        for style in options:
            x = 1000
            d.rectangle([x, y, x + 36, y + 36], outline="black", width=3)
            if style == "x":
                d.line([x + 6, y + 6, x + 30, y + 30], fill="black", width=5)
                d.line([x + 30, y + 6, x + 6, y + 30], fill="black", width=5)
            elif style == "tick":
                d.line([x + 6, y + 20, x + 14, y + 30, x + 32, y + 6], fill="black", width=5)
            elif style == "fill":
                d.rectangle([x + 4, y + 4, x + 32, y + 32], fill="black")
            y += 60                      # écart entre deux options
        y += 120                         # écart supplémentaire entre deux questions
    arr = np.array(im)
    if scan:
        arr = np.array(PIL_Image.fromarray(arr).filter(ImageFilter.GaussianBlur(1.0)))
        arr = np.clip(arr.astype(float) + np.random.normal(0, 10, arr.shape) + 6, 0, 255).astype(np.uint8)
        ok, buf = cv2.imencode(".jpg", cv2.cvtColor(arr, cv2.COLOR_RGB2BGR), [cv2.IMWRITE_JPEG_QUALITY, 70])
        return cv2.imdecode(buf, 1)
    return cv2.cvtColor(arr, cv2.COLOR_RGB2BGR)


def test_texte_imprime_seul_ne_donne_aucune_marque():
    r = detect_marks(_page([], text=True))
    assert (r.status, r.mark_count) == ("none", 0)


def test_cases_vides_ne_sont_pas_cochees():
    assert detect_marks(_page([[None, None, None, None]])).status == "none"


@pytest.mark.parametrize("style", ["x", "tick", "fill"])
def test_une_case_cochee_est_detectee(style):
    r = detect_marks(_page([[None, style, None, None]]))
    assert (r.status, r.mark_count) == ("single", 1)


def test_deux_cases_cochees_donnent_multiple():
    assert detect_marks(_page([["x", None, "x", None]])).status == "multiple"


def test_regroupement_par_question_et_position_de_la_case():
    q = detect_marks_by_question(_page([
        [None, "x", None, None],      # question 1 : 2e option
        [None, None, None, "fill"],   # question 2 : 4e option
        [None, None, None, None],     # question 3 : aucune réponse
        ["x", None, "tick", None],    # question 4 : deux cases
    ]))
    assert [(g.status, g.marked_indexes, g.option_count) for g in q] == [
        ("single", (1,), 4), ("single", (3,), 4), ("none", (), 4), ("multiple", (0, 2), 4),
    ]


def test_group_boxes_sans_case():
    assert group_boxes([]) == []


def test_scan_bruite():
    np.random.seed(1)
    q = detect_marks_by_question(_page([[None, "x", None, None], [None, None, "fill", None]], scan=True))
    assert [(g.status, g.marked_indexes) for g in q] == [("single", (1,)), ("single", (2,))]


def test_render_pdf_page_images():
    pytest.importorskip("pypdfium2")
    pil = PIL_Image.new("RGB", (400, 600), "white")
    buf = io.BytesIO()
    pil.save(buf, format="PDF", save_all=True, append_images=[pil.copy()])
    images = render_pdf_page_images(buf.getvalue(), dpi=72)
    assert len(images) == 2 and images[0].ndim == 3