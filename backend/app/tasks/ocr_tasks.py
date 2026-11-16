import logging
from app.config.rq import celery
from app.config.database import db
from app.models.exam import Exam
from app.pipeline.ocr import (
    OcrConfigurationError,
    read_document,
    url_to_path,
)

logger = logging.getLogger(__name__)

# JSON Schema for structured exam parsing via OCR document_annotation_format
EXAM_STRUCTURE_SCHEMA = {
    "type": "object",
    "title": "ExamStructure",
    "properties": {
        "sections": {
            "type": "array",
            "description": "Array of exam sections (QCM, Exercises, etc.)",
            "items": {
                "type": "object",
                "properties": {
                    "title": {
                        "type": "string",
                        "description": "Section title (e.g., 'QCM', 'Exercise 1')"
                    },
                    "type": {
                        "type": "string",
                        "enum": ["qcm", "written", "mixed"],
                        "description": "Type of section"
                    },
                    "points": {
                        "type": "number",
                        "description": "Points allocated to this section"
                    },
                    "questions": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {
                                "questionNumber": {
                                    "type": "string",
                                    "description": "Question number (e.g., '1', '1.a', '2.3')"
                                },
                                "question": {
                                    "type": "string",
                                    "description": "The complete question text including all context, formulas (in LaTeX or markdown), code blocks, and the actual question. Questions can be multiline and may span multiple paragraphs."
                                },
                                "points": {
                                    "type": "number",
                                    "description": "Points allocated to this specific question"
                                },
                                "questionType": {
                                    "type": "string",
                                    "enum": ["mcq", "open", "algorithm", "proof", "calculation", "truefalse", "shortanswer"],
                                    "description": "Type of question"
                                },
                                "options": {
                                    "type": "array",
                                    "description": "For MCQ questions: Extract all options AND determine which ones are correct. Use multiple methods: 1) Look for answer keys, checked boxes (☑,✓,✔), circles (●), asterisks (*), or bold/highlighted correct answers in the document. 2) If no visual indicators exist, ANALYZE the question content and options using your knowledge to determine the technically correct answer(s). For programming/technical questions, evaluate based on correctness of concepts, syntax, and logic. You MUST set isCorrect=true for at least one option per question.",
                                    "items": {
                                        "type": "object",
                                        "properties": {
                                            "id": {
                                                "type": "string",
                                                "description": "Option identifier (A, B, C, D, etc.)"
                                            },
                                            "text": {
                                                "type": "string",
                                                "description": "Option text with full content (supports Markdown/LaTeX)"
                                            },
                                            "isCorrect": {
                                                "type": "boolean",
                                                "description": "REQUIRED: Set to true if this is the correct answer. Determine by: (a) Visual markers in document (checkmarks, answer keys), OR (b) Analyzing the question and using your knowledge to identify the technically correct answer. For programming questions, verify syntax, logic, and concepts. Default to false only if genuinely uncertain after analysis."
                                            }
                                        },
                                        "required": ["id", "text", "isCorrect"]
                                    }
                                },
                                "subQuestions": {
                                    "type": "array",
                                    "description": "Nested sub-questions (for questions with multiple parts)",
                                    "items": {
                                        "type": "object",
                                        "properties": {
                                            "questionNumber": {
                                                "type": "string"
                                            },
                                            "question": {
                                                "type": "string"
                                            },
                                            "points": {
                                                "type": "number"
                                            },
                                            "questionType": {
                                                "type": "string"
                                            }
                                        },
                                        "required": ["question"]
                                    }
                                }
                            },
                            "required": ["question"]
                        }
                    }
                },
                "required": ["title", "type", "questions"]
            }
        }
    },
    "required": ["sections"]
}

@celery.task(bind=True)
def process_exam_ocr(self, exam_id):
    """
    Lit le PDF du sujet sur le disque et enregistre le texte dans exam_transcript.
    """
    exam = Exam.query.get(exam_id)
    if not exam:
        logger.error(f"Exam {exam_id} not found")
        return

    if not exam.pdf_url:
        logger.error(f"Exam {exam_id} has no PDF URL")
        return

    try:
        pdf_path = url_to_path(exam.pdf_url)
        logger.info(f"Reading exam {exam_id} from {pdf_path}")
        result = read_document(pdf_path)
        exam.exam_transcript = result.text
        db.session.commit()
        logger.info(
            "Saved exam transcript %s: %s pages, %s characters",
            exam_id,
            result.page_count,
            len(result.text),
        )
    except OcrConfigurationError:
        logger.exception("OCR provider is not configured for exam %s", exam_id)
        db.session.rollback()
        raise
    except Exception as e:
        logger.error(f"Error processing OCR for exam {exam_id}")
        logger.error(str(e).encode('utf-8', errors='replace').decode('utf-8'))
        db.session.rollback()
        raise self.retry(exc=e, countdown=60, max_retries=3)
