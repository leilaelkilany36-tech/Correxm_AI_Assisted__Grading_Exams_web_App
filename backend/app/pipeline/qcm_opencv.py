"""Local OpenCV detection of ticked boxes in a QCM (multiple-choice) answer sheet."""

from dataclasses import dataclass
from typing import Iterable

try:
    import cv2
    import numpy as np
except ImportError:
    cv2 = None
    np = None


@dataclass(frozen=True)
class QcmMarkResult:
    status: str
    mark_count: int
    regions: tuple[tuple[int, int, int, int], ...]


@dataclass(frozen=True)
class QuestionMarks:
    """Boxes belonging to one question, in reading order (top to bottom)."""
    status: str                      # "none", "single" or "multiple"
    marked_indexes: tuple[int, ...]  # positions (0 = first box) of the ticked boxes
    option_count: int
    region: tuple[int, int, int, int]


def _require_cv2():
    if cv2 is None or np is None:
        raise RuntimeError("OpenCV support is not installed")


def find_boxes(image, *, min_size: int = 14, marked_threshold: float = 0.12):
    """Find the boxes (squares) on a BGR or grayscale page.

    Returns a list of (x, y, width, height, ticked). Printed letters are not filled squares,
    so they are ignored, unlike a detection based on contours alone.
    """
    _require_cv2()
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY) if image.ndim == 3 else image
    gray = cv2.GaussianBlur(gray, (3, 3), 0)                                   # reduces scan noise
    _, th = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV | cv2.THRESH_OTSU)
    th = cv2.morphologyEx(th, cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8))      # closes small gaps in the strokes
    contours, _ = cv2.findContours(th, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)
    max_size = max(min_size * 4, int(gray.shape[1] * 0.06))
    boxes = []
    for c in contours:
        x, y, w, h = cv2.boundingRect(c)
        if not (min_size <= w <= max_size and min_size <= h <= max_size):
            continue
        if not 0.8 <= w / h <= 1.25:
            continue
        if cv2.contourArea(c) / (w * h) < 0.85:                    # the contour must fill its bounding box: a square
            continue
        if len(cv2.approxPolyDP(c, 0.05 * cv2.arcLength(c, True), True)) != 4:
            continue
        bx, by = max(1, int(w * 0.2)), max(1, int(h * 0.2))
        inner = th[y + by:y + h - by, x + bx:x + w - bx]
        ratio = cv2.countNonZero(inner) / inner.size if inner.size else 0.0
        boxes.append((x, y, w, h, ratio >= marked_threshold))
    return _dedupe(boxes)


def _dedupe(boxes, dist: int = 6):
    out = []
    for b in boxes:
        cx, cy = b[0] + b[2] / 2, b[1] + b[3] / 2
        if not any(abs(cx - (o[0] + o[2] / 2)) <= dist and abs(cy - (o[1] + o[3] / 2)) <= dist for o in out):
            out.append(b)
    return out


def group_boxes(boxes, gap_factor: float = 1.8):
    """Group the boxes by question (boxes stacked vertically).

    A new group starts when the vertical gap exceeds gap_factor times the usual gap
    between two options (first quartile of the gaps).
    """
    ordered = sorted(boxes, key=lambda b: (b[1], b[0]))
    if not ordered:
        return []
    gaps = [ordered[i + 1][1] - ordered[i][1] for i in range(len(ordered) - 1)]
    if not gaps:
        return [ordered]
    _require_cv2()
    limit = gap_factor * max(1.0, float(np.percentile(gaps, 25)))
    groups, current = [], [ordered[0]]
    for gap, box in zip(gaps, ordered[1:]):
        if gap > limit:
            groups.append(current)
            current = []
        current.append(box)
    groups.append(current)
    return groups


def detect_marks_by_question(image, *, min_size: int = 14) -> list[QuestionMarks]:
    """One entry per detected question: status and position of the ticked boxes."""
    results = []
    for group in group_boxes(find_boxes(image, min_size=min_size)):
        marked = tuple(i for i, b in enumerate(group) if b[4])
        status = "none" if not marked else "single" if len(marked) == 1 else "multiple"
        x1, y1 = min(b[0] for b in group), min(b[1] for b in group)
        x2, y2 = max(b[0] + b[2] for b in group), max(b[1] + b[3] for b in group)
        results.append(QuestionMarks(status, marked, len(group), (x1, y1, x2 - x1, y2 - y1)))
    return results


def detect_marks(image, *, min_size: int = 14) -> QcmMarkResult:
    """Global result for one image (same shape as before): number of ticked boxes on the whole page."""
    marked = [b[:4] for b in find_boxes(image, min_size=min_size) if b[4]]
    status = "none" if not marked else "single" if len(marked) == 1 else "multiple"
    return QcmMarkResult(status=status, mark_count=len(marked), regions=tuple(marked))


def render_pdf_page_images(pdf_bytes: bytes, dpi: int = 150) -> list:
    """Render each PDF page as a BGR image using PyMuPDF."""
    _require_cv2()
    import pymupdf

    document = pymupdf.open(stream=pdf_bytes, filetype="pdf")
    try:
        images = []
        for page in document:
            pixmap = page.get_pixmap(
                dpi=dpi,
                colorspace=pymupdf.csRGB,
                alpha=False,
            )
            samples = np.frombuffer(pixmap.samples, dtype=np.uint8).reshape(
                pixmap.height, pixmap.stride
            )
            rgb = samples[:, : pixmap.width * 3].reshape(
                pixmap.height, pixmap.width, 3
            )
            images.append(cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR))
        return images
    finally:
        document.close()


def detect_pdf_marks(pdf_bytes: bytes, dpi: int = 150) -> list[QcmMarkResult]:
    """Detect marked boxes on every page of a PDF."""
    return [detect_marks(image) for image in render_pdf_page_images(pdf_bytes, dpi=dpi)]


def combine_page_results(results: Iterable[QcmMarkResult]) -> QcmMarkResult:
    pages = list(results)
    regions = tuple(region for result in pages for region in result.regions)
    mark_count = sum(result.mark_count for result in pages)
    status = "none" if mark_count == 0 else "single" if mark_count == 1 else "multiple"
    return QcmMarkResult(status=status, mark_count=mark_count, regions=regions)


def reconcile_mcq_detection(
    student_answer: str | None,
    is_answered: bool,
    detection: QcmMarkResult | None,
) -> tuple[str | None, bool, str | None]:
    """Keep OCR as a suggestion and require a human to verify each QCM answer.

    Page-level box detection has no question/option coordinates, so it cannot
    safely confirm or reject the OCR answer for a particular question.
    """
    if detection is None:
        detail = "Box detection was unavailable."
    elif detection.mark_count == 0 and is_answered:
        detail = "OCR found an answer, but no marked box was detected."
    else:
        detail = "The detected marks cannot be matched to this question."
    return student_answer, True, f"{detail} Verify the answer against the scanned page."
