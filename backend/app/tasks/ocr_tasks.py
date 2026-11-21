import logging
import uuid
from app.config.rq import celery
from app.config.database import db
from app.models.exam import Exam
from app.models.section import Section, SectionType
from app.models.question import Question, QuestionType
from app.pipeline.structuration import structure_exam_text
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
                                    "description": "For MCQ questions: extract all options. Set isCorrect=true ONLY for options that the document explicitly marks as correct: an answer key, a checked box (☑ ✓ ✔), a filled circle (●), an asterisk (*), or bold/highlighted text. If the document gives no such marking, set isCorrect=false for EVERY option. NEVER deduce the correct answer from your own knowledge.",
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
                                                "description": "Set to true ONLY if the document explicitly marks this option as correct (answer key, checkmark, filled circle). Otherwise false. Never guess.",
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
        structured = structure_exam_text(result.text, EXAM_STRUCTURE_SCHEMA)

        for existing_section in list(exam.sections):
            db.session.delete(existing_section)
        db.session.flush()

        for section_index, section_data in enumerate(structured["sections"]):
            try:
                section_type = SectionType(section_data.get("type", "written"))
            except ValueError:
                section_type = SectionType.written
            section = Section(
                id=str(uuid.uuid4()),
                exam_id=exam.id,
                title=section_data.get("title", f"Section {section_index + 1}") ,
                type=section_type,
                order=section_index,
                points=section_data.get("points"),
            )
            db.session.add(section)
            db.session.flush()

            for question_index, question_data in enumerate(
                section_data.get("questions", [])
            ):
                question_text = (
                    question_data.get("question")
                    or question_data.get("questionText")
                )
                try:
                    question_type = QuestionType(
                        question_data.get("questionType", "open")
                    )
                except ValueError:
                    question_type = QuestionType.open
                question = Question(
                    id=str(uuid.uuid4()),
                    exam_id=exam.id,
                    section_id=section.id,
                    question_number=(
                        question_data.get("questionNumber")
                        or str(question_index + 1)
                    ),
                    order=question_index,
                    text=question_text,
                    question_type=question_type,
                    points=question_data.get("points", 1.0),
                    options=question_data.get("options"),
                )
                db.session.add(question)
                db.session.flush()

                for sub_index, sub_data in enumerate(
                    question_data.get("subQuestions", [])
                ):
                    sub_text = sub_data.get("question") or sub_data.get("text")
                    if not sub_text:
                        continue
                    try:
                        sub_type = QuestionType(
                            sub_data.get("questionType", "open")
                        )
                    except ValueError:
                        sub_type = QuestionType.open
                    sub_question = Question(
                        id=str(uuid.uuid4()),
                        exam_id=exam.id,
                        section_id=section.id,
                        parent_question_id=question.id,
                        question_number=(
                            sub_data.get("questionNumber")
                            or f"{question.question_number}.{sub_index + 1}"
                        ),
                        order=sub_index,
                        text=sub_text,
                        question_type=sub_type,
                        points=sub_data.get("points", 1.0),
                        options=sub_data.get("options"),
                    )
                    db.session.add(sub_question)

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
