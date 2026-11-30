import os
import logging
import json
import re
import uuid
import tempfile
from pathlib import Path
from pypdf import PdfReader
from app.config.rq import celery
from app.config.database import db
from app.models.submission import Submission, GradingStatus
from app.models.exam import Exam
from app.pipeline.ocr import (
    read_document,
    read_document_twice,
    RemoteOcrEngine,
    url_to_path,
)
from app.pipeline.confidence import (
    average_similarity,
    combined_confidence,
    should_require_review,
)
from app.models.submission_section import SubmissionSection
from app.models.submission_question import SubmissionQuestion
from app.pipeline.answer_key import missing_answer_key
from app.pipeline.question_matching import QuestionMatcher
from app.pipeline.grading_scale import clamp_question_score, scale_score_to_total
from app.pipeline.subquestion_grading import aggregate_subquestion_scores
from app.pipeline.anonymize import (
    anonymize_data,
    anonymize_text,
    anonymized_pdf_data_url,
    student_terms,
)
from app.pipeline.llm_client import (
    GroqLlmClient,
    LlmConfigurationError,
    LlmResponseError,
)
from app.pipeline.grading_engine import GradingEngine
from app.pipeline.anti_injection import detect_prompt_injection
from app.pipeline.structuration import structure_submission_text
from app.pipeline.qcm_opencv import (
    combine_page_results,
    detect_pdf_marks,
    reconcile_mcq_detection,
)
from app.pipeline.anonymize import mask_pdf_header

logger = logging.getLogger(__name__)
MAX_PROCESSING_RETRIES = 3


class PermanentSubmissionProcessingError(RuntimeError):
    """Raised when a submission cannot be processed without configuration changes."""


def needs_transcription_validation(submission):
    """Return whether this task must run OCR before grading the submission."""
    transcript = submission.submission_transcript
    return not isinstance(transcript, str) or not transcript.strip()


def _mark_submission_failed(submission_id):
    db.session.rollback()
    submission = Submission.query.get(submission_id)
    if submission is None:
        logger.error(
            "Cannot mark missing submission %s as failed",
            submission_id,
        )
        return
    submission.status = GradingStatus.FAILED
    db.session.commit()


def grade_mcq_question(student_answer, exam_options, max_points):
    """
    Grade a multiple choice question
    
    Args:
        student_answer: Student's selected option (e.g., "A")
        exam_options: List of exam options with correct answers
        max_points: Maximum points for this question
        
    Returns:
        (score, feedback, is_correct)
    """
    if not exam_options:
        return None, "No options available for grading", None
    
    # Find correct option(s)
    correct_options = [
        option
        for option in exam_options
        if isinstance(option, dict)
        and option.get('isCorrect') is True
        and isinstance(option.get('id'), str)
        and option['id'].strip()
    ]
    
    if not correct_options:
        return None, "No correct answer marked in exam", None
    
    # Check if student answer matches any correct option
    correct_ids = [opt['id'] for opt in correct_options]
    
    if student_answer in correct_ids:
        return max_points, f"✓ Correct! The answer is {student_answer}.", True
    else:
        correct_answer = correct_ids[0] if len(correct_ids) == 1 else ', '.join(correct_ids)
        return 0.0, f"✗ Incorrect. You answered {student_answer}, but the correct answer is {correct_answer}.", False


def grade_written_answer_with_ai(
    question_text,
    student_answer,
    max_points,
    expected_answer=None,
    known_terms=None,
    grading_criteria=None,
):
    """
    Grade a written answer using the shared Groq-compatible LLM client
    
    Args:
        question_text: The exam question text
        student_answer: Student's written answer
        max_points: Maximum points for this question
        expected_answer: Optional expected answer/rubric from exam
        
    Returns:
        (score, feedback)
    """
    try:
        question_text = anonymize_text(question_text, known_terms)
        student_answer = anonymize_text(student_answer, known_terms)
        expected_answer = anonymize_text(expected_answer, known_terms)
        if detect_prompt_injection(student_answer):
            return (
                None,
                "Consigne cachée détectée dans la réponse; revue manuelle requise",
                True,
            )
        engine = GradingEngine(
            llm_client=GroqLlmClient(),
            parallelism=int(os.getenv("LLM_GRADING_CONCURRENCY", "3")),
        )
        score, feedback, needs_review = engine.grade_written_answer(
            question_text=question_text,
            student_answer=student_answer,
            max_points=max_points,
            expected_answer=expected_answer,
            grading_criteria=grading_criteria,
        )
        return score, feedback, needs_review

    except LlmConfigurationError as e:
        logger.error("LLM configuration error: %s", e)
        return None, "AI grading unavailable - API key not configured", True
    except Exception as e:
        logger.error(f"Error during AI grading: {e}")
        return None, f"AI grading failed: {str(e)}", True


def _grade_submission_question(
    submission_question,
    exam_question,
    known_terms=None,
    grading_criteria=None,
):
    """Grade one leaf question; aggregate parents with subquestions separately."""
    if not submission_question.is_answered:
        return 0.0, "No answer provided", False, True, False

    if exam_question is None:
        return None, "Unable to grade - no matching exam question found", None, False, True

    needs_review = False
    question_type = getattr(
        exam_question.question_type,
        "value",
        exam_question.question_type,
    )
    if question_type == "mcq":
        score, feedback, is_correct = grade_mcq_question(
            submission_question.student_answer,
            exam_question.options,
            exam_question.points,
        )
        needs_review = score is None
    else:
        score, feedback, needs_review = grade_written_answer_with_ai(
            question_text=exam_question.text,
            student_answer=submission_question.student_answer,
            max_points=exam_question.points,
            expected_answer=exam_question.expected_answer,
            known_terms=known_terms,
            grading_criteria=grading_criteria,
        )
        is_correct = (
            score >= exam_question.points * 0.5 if score is not None else None
        )
    score = clamp_question_score(score, exam_question.points)
    return score, feedback, is_correct, score is not None, needs_review


# JSON Schema for structured submission parsing (complete document with questions AND answers)
SUBMISSION_STRUCTURE_SCHEMA = {
    "type": "object",
    "title": "StudentSubmissionStructure",
    "properties": {
        "sections": {
            "type": "array",
            "description": "Array of exam sections as they appear on the student's sheet",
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
                    "questions": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {
                                "questionNumber": {
                                    "type": "string",
                                    "description": "Question number (e.g., '1', '1.a', '2.3')"
                                },
                                "questionText": {
                                    "type": "string",
                                    "description": "The question text as it appears on the student sheet (may be abbreviated or complete)"
                                },
                                "questionType": {
                                    "type": "string",
                                    "enum": ["mcq", "open", "algorithm", "proof", "calculation", "truefalse", "shortanswer"],
                                    "description": "Type of question"
                                },
                                "studentAnswer": {
                                    "type": "string",
                                    "description": "Student's answer. For MCQ: the selected option letter (A/B/C/D). For written: the complete text answer with markdown/LaTeX"
                                },
                                "isAnswered": {
                                    "type": "boolean",
                                    "description": "Whether the student provided an answer"
                                },
                                "options": {
                                    "type": "array",
                                    "description": "MCQ options if visible on student sheet",
                                    "items": {
                                        "type": "object",
                                        "properties": {
                                            "id": {
                                                "type": "string",
                                                "description": "Option identifier (A, B, C, D)"
                                            },
                                            "text": {
                                                "type": "string",
                                                "description": "Option text"
                                            }
                                        },
                                        "required": ["id"]
                                    }
                                },
                                "subQuestions": {
                                    "type": "array",
                                    "description": "Nested sub-questions with student answers",
                                    "items": {
                                        "type": "object",
                                        "properties": {
                                            "questionNumber": {
                                                "type": "string"
                                            },
                                            "questionText": {
                                                "type": "string"
                                            },
                                            "questionType": {
                                                "type": "string"
                                            },
                                            "studentAnswer": {
                                                "type": "string"
                                            },
                                            "isAnswered": {
                                                "type": "boolean"
                                            }
                                        },
                                        "required": ["questionNumber"]
                                    }
                                }
                            },
                            "required": ["questionNumber", "questionType"]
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
def process_submission_ocr(self, submission_id):
    """
    Lit le PDF de la copie sur le disque et enregistre le texte dans submission_transcript.
    """
    db.session.rollback()
    submission = Submission.query.get(submission_id)
    if not submission:
        logger.error(f"Submission {submission_id} not found")
        return

    if submission.status in (
        GradingStatus.TRANSCRIPTION_A_VERIFIER,
        GradingStatus.NEEDS_MANUAL_REVIEW,
        GradingStatus.GRADED,
        GradingStatus.PUBLISHED,
        GradingStatus.FAILED,
    ):
        logger.info(
            "Skipping submission %s with status %s",
            submission_id,
            submission.status.value,
        )
        return

    needs_ocr = needs_transcription_validation(submission)
    ocr_similarity = submission.confidence if submission.confidence is not None else 1.0

    try:
        for section in list(submission.sections):
            db.session.delete(section)
        if needs_ocr:
            submission.submission_transcript = None
        submission.confidence = None
        submission.total_score = None
        submission.status = GradingStatus.PROCESSING
        db.session.commit()

        if not submission.file_url:
            raise PermanentSubmissionProcessingError(
                f"Submission {submission_id} has no file URL"
            )

        exam = Exam.query.get(submission.exam_id)
        if not exam:
            raise PermanentSubmissionProcessingError(
                f"Exam {submission.exam_id} not found for submission {submission_id}"
            )

        pdf_path = url_to_path(submission.file_url)
        with open(pdf_path, "rb") as pdf_file:
            pdf_bytes = pdf_file.read()
        pdf_page_count = len(PdfReader(pdf_path).pages)
        known_terms = student_terms(submission.student)
        document_data_url = anonymized_pdf_data_url(pdf_bytes)
        submission.page_count = pdf_page_count
        try:
            qcm_page_results = detect_pdf_marks(pdf_bytes)
            qcm_detection = combine_page_results(qcm_page_results)
        except (RuntimeError, ValueError, OSError) as error:
            logger.warning(
                "OpenCV QCM detection unavailable for submission %s: %s",
                submission_id,
                error,
            )
            qcm_detection = None

        if needs_ocr:
            logger.info("Starting remote OCR for submission %s", submission_id)
            masked_pdf_bytes = mask_pdf_header(pdf_bytes)
            with tempfile.TemporaryDirectory(prefix="pipeline-ocr-") as temp_dir:
                masked_pdf_path = Path(temp_dir) / "submission-anonymized.pdf"
                masked_pdf_path.write_bytes(masked_pdf_bytes)
                first_ocr, second_ocr = read_document_twice(
                    str(masked_pdf_path),
                    scanned_page_engine=RemoteOcrEngine(),
                )

            markdown_content = anonymize_text(
                first_ocr.text,
                known_terms,
            )
            ocr_similarity = average_similarity(
                [first_ocr.text, second_ocr.text]
            )
            submission.confidence = ocr_similarity
            submission.page_count = first_ocr.page_count
            submission.submission_transcript = markdown_content
            submission.status = GradingStatus.TRANSCRIPTION_A_VERIFIER
            db.session.commit()
            logger.info(
                "Submission %s is waiting for transcription validation",
                submission_id,
            )
            return
        else:
            markdown_content = submission.submission_transcript or ""

        structured_data = None
        
        if not structured_data:
            logger.warning(
                "No document annotation returned for submission %s; structuring transcript",
                submission_id,
            )
            try:
                structured_data = structure_submission_text(
                    markdown_content.strip(),
                    SUBMISSION_STRUCTURE_SCHEMA,
                )
            except (LlmConfigurationError, LlmResponseError, ValueError) as error:
                logger.error(
                    "Cannot structure submission %s: %s",
                    submission_id,
                    error,
                )
                submission.status = GradingStatus.FAILED
                db.session.commit()
                return
        
        # Parse if it's a string
        if isinstance(structured_data, str):
            logger.info(f"Parsing structured data from JSON string")
            structured_data = json.loads(structured_data)
        structured_data = anonymize_data(structured_data, known_terms)
        
        logger.info(f"Structured data type: {type(structured_data)}")
        logger.info(f"Structured data keys: {list(structured_data.keys()) if isinstance(structured_data, dict) else 'Not a dict'}")
        
        if isinstance(structured_data, dict) and 'sections' in structured_data:
            logger.info(f"Found {len(structured_data['sections'])} sections in structured data")
            for idx, sec in enumerate(structured_data['sections']):
                logger.info(f"  Section {idx + 1}: '{sec.get('title', 'NO TITLE')}' with {len(sec.get('questions', []))} questions")
        
        logger.info(f"Processing submission structure and answers for submission {submission_id}")
        
        # Fetch exam questions for grading comparison
        from app.models.question import Question
        
        all_exam_questions = Question.query.filter_by(exam_id=exam.id).all()
        missing_keys = missing_answer_key(all_exam_questions)
        if missing_keys:
            logger.warning(
                "QCM questions without answer keys will require manual grading for submission %s: %s",
                submission_id,
                ", ".join(str(number) for number in missing_keys),
            )

        top_level_exam_questions = [
            exam_question
            for exam_question in all_exam_questions
            if exam_question.parent_question_id is None
        ]
        question_matcher = QuestionMatcher(top_level_exam_questions)
        
        logger.info(
            "Loaded %s exam questions for grading reference",
            len(top_level_exam_questions),
        )

        max_possible_points = sum(
            float(question.points) for question in top_level_exam_questions
        )
        if max_possible_points <= 0 or exam.total_score < 0:
            logger.error(
                "Cannot grade submission %s: exam %s has an invalid point rubric",
                submission_id,
                exam.id,
            )
            submission.total_score = None
            submission.confidence = None
            submission.status = GradingStatus.NEEDS_MANUAL_REVIEW
            db.session.commit()
            return
        
        total_score = 0.0
        questions_processed = 0
        questions_graded = 0
        structured_question_count = 0
        matched_question_count = 0
        grading_needs_manual_review = False
        qcm_needs_manual_review = False
        matched_exam_question_ids = set()
        created_sections = []
        
        for section_idx, section_data in enumerate(structured_data.get('sections', [])):
            section = SubmissionSection(
                id=str(uuid.uuid4()),
                submission_id=submission.id,
                title=section_data.get('title', f'Section {section_idx + 1}'),
                type=section_data.get('type', 'written'),
                order=section_idx
            )
            db.session.add(section)
            created_sections.append(section)
            logger.info(f"Created section: '{section.title}' ({section.type})")
            
            for question_idx, question_data in enumerate(section_data.get('questions', [])):
                structured_question_count += 1
                question_number = question_data.get('questionNumber') or ""
                student_answer = question_data.get('studentAnswer')
                is_answered = question_data.get('isAnswered', False)
                
                question = SubmissionQuestion(
                    id=str(uuid.uuid4()),
                    section_id=section.id,
                    question_number=question_number,
                    order=question_idx,
                    question_text=question_data.get('questionText'),
                    question_type=question_data.get('questionType', 'open'),
                    options=question_data.get('options'),
                    student_answer=student_answer,
                    is_answered=is_answered
                )
                
                # Find matching exam question
                exam_question = question_matcher.match(
                    question_number,
                    question_data.get('questionText'),
                )
                if exam_question:
                    matched_question_count += 1
                    matched_exam_question_ids.add(exam_question.id)
                    question.exam_question_id = exam_question.id
                    logger.info(f"  Matched question {question_number} to exam question")
                    subquestion_matcher = QuestionMatcher(
                        exam_question.sub_questions
                    )
                else:
                    subquestion_matcher = QuestionMatcher([])
                
                exam_sub_questions = (
                    list(exam_question.sub_questions) if exam_question else []
                )
                student_sub_questions = question_data.get('subQuestions') or []
                has_sub_questions = bool(exam_sub_questions)

                if has_sub_questions:
                    question.score = None
                    question.feedback = "Score is calculated from sub-questions"
                    question.is_correct = None
                else:
                    score, feedback, is_correct, graded, needs_review = _grade_submission_question(
                        question,
                        exam_question,
                        known_terms,
                        getattr(exam, "grading_criteria", None),
                    )
                    question.score = score
                    question.feedback = feedback
                    question.is_correct = is_correct
                    questions_processed += 1
                    if graded:
                        questions_graded += 1
                    if score is not None:
                        total_score += score
                    if needs_review:
                        grading_needs_manual_review = True
                    if exam_question and getattr(
                        exam_question.question_type,
                        "value",
                        exam_question.question_type,
                    ) == "mcq":
                        student_answer, mcq_review, mcq_feedback = reconcile_mcq_detection(
                            question.student_answer,
                            question.is_answered,
                            qcm_detection,
                        )
                        question.student_answer = student_answer
                        if mcq_review:
                            question.score = None
                            question.is_correct = None
                            question.feedback = mcq_feedback
                            qcm_needs_manual_review = True

                db.session.add(question)

                matched_sub_question_ids = set()
                sub_question_scores = []
                for sub_idx, sub_question_data in enumerate(student_sub_questions):
                    sub_question_number = sub_question_data.get('questionNumber') or ""

                    sub_question_number = (
                        sub_question_data.get('questionNumber') or ""
                    )

                    sub_question = SubmissionQuestion(
                        id=str(uuid.uuid4()),
                        section_id=section.id,
                        parent_question_id=question.id,
                        question_number=sub_question_number,
                        order=sub_idx,
                        question_text=sub_question_data.get('questionText'),
                        question_type=sub_question_data.get('questionType', 'open'),
                        options=sub_question_data.get('options'),
                        student_answer=sub_question_data.get('studentAnswer'),
                        is_answered=sub_question_data.get('isAnswered', False),
                    )
                    db.session.add(sub_question)
                    exam_sub_question = subquestion_matcher.match(
                        sub_question_number,
                        sub_question_data.get('questionText'),
                        parent_question_number=(
                            exam_question.question_number
                            if exam_question
                            else None
                        ),
                    )
                    if (
                        exam_sub_question
                        and exam_sub_question.id in matched_sub_question_ids
                    ):
                        exam_sub_question = None
                    if exam_sub_question:
                        matched_sub_question_ids.add(exam_sub_question.id)
                        sub_question.exam_question_id = exam_sub_question.id

                    score, feedback, is_correct, graded, needs_review = _grade_submission_question(
                        sub_question,
                        exam_sub_question,
                        known_terms,
                        getattr(exam, "grading_criteria", None),
                    )
                    sub_question.score = score
                    sub_question.feedback = feedback
                    sub_question.is_correct = is_correct

                    questions_processed += 1
                    if graded:
                        questions_graded += 1
                    sub_question_scores.append(score)
                    if needs_review:
                        grading_needs_manual_review = True
                    sub_question_type = getattr(
                        exam_sub_question.question_type,
                        "value",
                        exam_sub_question.question_type,
                    ) if exam_sub_question else sub_question.question_type
                    if sub_question_type == "mcq":
                        sub_answer, mcq_review, mcq_feedback = reconcile_mcq_detection(
                            sub_question.student_answer,
                            sub_question.is_answered,
                            qcm_detection,
                        )
                        sub_question.student_answer = sub_answer
                        if mcq_review:
                            sub_question.score = None
                            sub_question.is_correct = None
                            sub_question.feedback = mcq_feedback
                            qcm_needs_manual_review = True

                    if exam_sub_question:
                        sub_question.exam_question_id = exam_sub_question.id
                    db.session.add(sub_question)

                missing_order = len(student_sub_questions)
                for exam_sub_question in exam_sub_questions:
                    if exam_sub_question.id in matched_sub_question_ids:
                        continue

                    missing_sub_question = SubmissionQuestion(
                        id=str(uuid.uuid4()),
                        section_id=section.id,
                        parent_question_id=question.id,
                        question_number=exam_sub_question.question_number,
                        order=missing_order,
                        question_text=exam_sub_question.text,
                        question_type=getattr(
                            exam_sub_question.question_type,
                            "value",
                            exam_sub_question.question_type,
                        ),
                        options=exam_sub_question.options,
                        student_answer=None,
                        is_answered=False,
                        score=None,
                        feedback="Sub-question not detected; manual review required",
                        exam_question_id=exam_sub_question.id,
                    )
                    db.session.add(missing_sub_question)
                    questions_processed += 1
                    sub_question_scores.append(None)
                    missing_order += 1

                if has_sub_questions:
                    all_exam_sub_questions_matched = (
                        matched_sub_question_ids
                        == {sub_question.id for sub_question in exam_sub_questions}
                    )
                    question.score = (
                        clamp_question_score(
                            aggregate_subquestion_scores(
                                sub_question_scores,
                                expected_count=len(exam_sub_questions),
                            ),
                            exam_question.points,
                        )
                        if all_exam_sub_questions_matched
                        else None
                    )
                    total_score += clamp_question_score(
                        sum(score for score in sub_question_scores if score is not None),
                        exam_question.points,
                    ) or 0.0

        # Preserve exam questions the structurer missed so a teacher can grade them.
        for exam_question in top_level_exam_questions:
            if exam_question.id in matched_exam_question_ids:
                continue
            if not created_sections:
                section = SubmissionSection(
                    id=str(uuid.uuid4()),
                    submission_id=submission.id,
                    title="Manual review",
                    type="written",
                    order=0,
                )
                db.session.add(section)
                created_sections.append(section)
            section = created_sections[0]
            missing_question = SubmissionQuestion(
                id=str(uuid.uuid4()),
                section_id=section.id,
                question_number=exam_question.question_number,
                order=len(section.questions),
                question_text=exam_question.text,
                question_type=getattr(exam_question.question_type, "value", exam_question.question_type),
                options=exam_question.options,
                student_answer=None,
                is_answered=False,
                score=None,
                feedback="Question not detected; manual grading required",
                exam_question_id=exam_question.id,
            )
            db.session.add(missing_question)
            questions_processed += 1
            grading_needs_manual_review = True
            for child_order, exam_sub_question in enumerate(exam_question.sub_questions):
                db.session.add(SubmissionQuestion(
                    id=str(uuid.uuid4()),
                    section_id=section.id,
                    parent_question_id=missing_question.id,
                    question_number=exam_sub_question.question_number,
                    order=child_order,
                    question_text=exam_sub_question.text,
                    question_type=getattr(exam_sub_question.question_type, "value", exam_sub_question.question_type),
                    options=exam_sub_question.options,
                    student_answer=None,
                    is_answered=False,
                    score=None,
                    feedback="Sub-question not detected; manual grading required",
                    exam_question_id=exam_sub_question.id,
                ))
                questions_processed += 1
        
        # Update submission with total score and status
        submission.total_score = scale_score_to_total(
            total_score,
            max_possible_points,
            exam.total_score,
        )
        grading_consistent = (
            questions_processed > 0
            and questions_graded == questions_processed
        )
        submission.confidence = combined_confidence(
            ocr_similarity=ocr_similarity,
            structured_question_count=structured_question_count,
            matched_question_count=matched_question_count,
            grading_passes_consistent=grading_consistent,
        )
        low_confidence = should_require_review(submission.confidence)
        
        # Determine status based on how many were auto-graded
        if (
            qcm_needs_manual_review
            or grading_needs_manual_review
            or low_confidence
        ):
            submission.status = GradingStatus.NEEDS_MANUAL_REVIEW
        elif questions_processed > 0 and questions_graded == questions_processed:
            submission.status = GradingStatus.GRADED
        elif questions_graded > 0:
            submission.status = GradingStatus.NEEDS_MANUAL_REVIEW
        else:
            submission.status = GradingStatus.NEEDS_MANUAL_REVIEW
        
        db.session.commit()
        logger.info(
            "Saved submission transcript %s: %s pages, %s characters",
            submission_id,
            submission.page_count,
            len(submission.submission_transcript or ""),
        )
    except PermanentSubmissionProcessingError:
        logger.exception(
            "Permanent processing error for submission %s",
            submission_id,
        )
        _mark_submission_failed(submission_id)
        raise
    except Exception as e:
        logger.exception("Error processing submission %s", submission_id)
        db.session.rollback()
        if self.request.retries >= MAX_PROCESSING_RETRIES:
            logger.error(
                "Processing retries exhausted for submission %s",
                submission_id,
            )
            _mark_submission_failed(submission_id)
            raise
        raise self.retry(
            exc=e,
            countdown=60,
            max_retries=MAX_PROCESSING_RETRIES,
        )
