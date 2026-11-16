import os
import logging
import re
from app.config.rq import celery
from app.config.database import db
from app.models.submission import Submission, GradingStatus
from app.models.exam import Exam
from app.pipeline.ocr import (
    OcrConfigurationError,
    read_document,
    url_to_path,
)
from mistralai import Mistral

logger = logging.getLogger(__name__)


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
    correct_options = [opt for opt in exam_options if opt.get('isCorrect', False)]
    
    if not correct_options:
        return None, "No correct answer marked in exam", None
    
    # Check if student answer matches any correct option
    correct_ids = [opt['id'] for opt in correct_options]
    
    if student_answer in correct_ids:
        return max_points, f"✓ Correct! The answer is {student_answer}.", True
    else:
        correct_answer = correct_ids[0] if len(correct_ids) == 1 else ', '.join(correct_ids)
        return 0.0, f"✗ Incorrect. You answered {student_answer}, but the correct answer is {correct_answer}.", False


def grade_written_answer_with_ai(question_text, student_answer, max_points, expected_answer=None):
    """
    Grade a written answer using Mistral AI
    
    Args:
        question_text: The exam question text
        student_answer: Student's written answer
        max_points: Maximum points for this question
        expected_answer: Optional expected answer/rubric from exam
        
    Returns:
        (score, feedback)
    """
    try:
        api_key = os.getenv("MISTRAL_API_KEY")
        if not api_key:
            logger.error("MISTRAL_API_KEY not set for AI grading")
            return None, "AI grading unavailable - API key not configured"
        
        # Construct grading prompt
        prompt = f"""You are an exam grader. Grade the following student answer.

**Question:**
{question_text}

**Student's Answer:**
{student_answer}
"""
        
        if expected_answer:
            prompt += f"""
**Expected Answer/Rubric:**
{expected_answer}
"""
        
        prompt += f"""
**Instructions:**
- Assign a score from 0 to {max_points} points
- Provide constructive feedback explaining why you gave this score
- Be fair but thorough
- Consider partial credit for partially correct answers

**Response format:**
Score: [X.X out of {max_points}]
Feedback: [Your detailed feedback here]
"""
        
        # Call Mistral AI
        client = Mistral(api_key=api_key)
        response = client.chat.complete(
            model="mistral-large-latest",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.3  # Lower temperature for more consistent grading
        )
        
        ai_response = response.choices[0].message.content
        logger.debug(f"AI grading response: {ai_response}")
        
        # Parse the AI response to extract score and feedback
        score = None
        feedback = ai_response
        
        # Try to extract score from response
        score_match = re.search(r'Score:\s*(\d+\.?\d*)', ai_response, re.IGNORECASE)
        if score_match:
            score = float(score_match.group(1))
            # Ensure score doesn't exceed max_points
            score = min(score, max_points)
        
        # Try to extract feedback
        feedback_match = re.search(r'Feedback:\s*(.+)', ai_response, re.IGNORECASE | re.DOTALL)
        if feedback_match:
            feedback = feedback_match.group(1).strip()
        
        return score, feedback
        
    except Exception as e:
        logger.error(f"Error during AI grading: {e}")
        return None, f"AI grading failed: {str(e)}"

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
    submission = Submission.query.get(submission_id)
    if not submission:
        logger.error(f"Submission {submission_id} not found")
        return
    
    if not submission.file_url:
        logger.error(f"Submission {submission_id} has no file URL")
        return
    
    # Get the exam with structure
    exam = Exam.query.get(submission.exam_id)
    if not exam:
        logger.error(f"Exam {submission.exam_id} not found")
        return
    
    try:
        pdf_path = url_to_path(submission.file_url)
        logger.info(f"Reading submission {submission_id} from {pdf_path}")
        result = read_document(pdf_path)
        submission.submission_transcript = result.text
        submission.page_count = result.page_count
        submission.status = GradingStatus.NEEDS_MANUAL_REVIEW
        db.session.commit()
        logger.info(
            "Saved submission transcript %s: %s pages, %s characters",
            submission_id,
            result.page_count,
            len(result.text),
        )
    except OcrConfigurationError:
        logger.exception("OCR provider is not configured for submission %s", submission_id)
        db.session.rollback()
        submission.status = GradingStatus.NEEDS_MANUAL_REVIEW
        db.session.add(submission)
        db.session.commit()
        raise
    except Exception as e:
        logger.error(f"Error processing submission {submission_id}")
        logger.error(str(e).encode('utf-8', errors='replace').decode('utf-8'))
        db.session.rollback()
        submission.status = GradingStatus.NEEDS_MANUAL_REVIEW
        db.session.add(submission)
        db.session.commit()
        raise self.retry(exc=e, countdown=60, max_retries=3)
