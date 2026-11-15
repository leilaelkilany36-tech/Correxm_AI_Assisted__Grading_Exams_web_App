"""Tasks module for background job processing"""

from app.tasks.ocr_tasks import process_exam_ocr
from app.tasks.submission_tasks import process_submission_ocr

__all__ = [
    'process_exam_ocr',
    'process_submission_ocr'
]

