import math

from flask import Blueprint, request, jsonify, current_app
from app.utils.audit import log_action
from app.utils.auth import require_auth
from app.services.submission_service import SubmissionQueueError, SubmissionService
from app.utils.helpers import validate_pdf
from app.utils.helpers import internal_error
from app.config.database import db
from app.extensions import limit_uploads

submissions_bp = Blueprint("submissions", __name__, url_prefix="/api/submissions")


def _is_submission_manager(user, submission):
    return user.get("role") == "admin" or (
        user.get("role") == "teacher"
        and submission.exam is not None
        and submission.exam.classroom is not None
        and submission.exam.classroom.instructor_id == user.get("id")
    )


def _submission_payload(submission, user):
    data = SubmissionService.get_submission_by_id(submission.id)
    if user.get("role") == "student" and submission.status.value != "PUBLISHED":
        data["submissionTranscript"] = None
        data["confidence"] = None
        data["totalScore"] = None
        data.pop("sections", None)
    return data


@submissions_bp.route("/<submission_id>/transcription/validate", methods=["POST"])
@require_auth
def validate_submission_transcription(current_user, submission_id):
    """Validate a transcription and enqueue the remaining grading work."""
    from app.models.submission import Submission, GradingStatus

    submission = Submission.query.get(submission_id)
    if not submission:
        return jsonify({"success": False, "error": "Submission not found"}), 404

    if not _is_submission_manager(current_user, submission):
        return jsonify({"success": False, "error": "Access denied"}), 403

    if submission.status != GradingStatus.TRANSCRIPTION_A_VERIFIER:
        return (
            jsonify(
                {
                    "success": False,
                    "error": "Submission transcription is not waiting for validation",
                }
            ),
            409,
        )

    data = request.get_json(silent=True) or {}
    if "transcript" in data:
        transcript = data["transcript"]
        if not isinstance(transcript, str):
            return (
                jsonify({"success": False, "error": "Transcript must be text"}),
                400,
            )
        submission.submission_transcript = transcript

    if not submission.submission_transcript or not submission.submission_transcript.strip():
        return (
            jsonify({"success": False, "error": "Transcript cannot be empty"}),
            400,
        )

    submission.status = GradingStatus.PROCESSING
    db.session.commit()

    try:
        from app.tasks.submission_tasks import process_submission_ocr

        process_submission_ocr.delay(submission.id)
    except Exception:
        # A failed broker connection must not leave the submission looking active.
        db.session.rollback()
        submission = Submission.query.get(submission_id)
        if submission is not None:
            submission.status = GradingStatus.TRANSCRIPTION_A_VERIFIER
            db.session.commit()
        current_app.logger.exception(
            "Could not enqueue transcription validation for submission %s",
            submission_id,
        )
        return (
            jsonify({
                "success": False,
                "error": "Impossible de lancer le traitement. Vérifiez que Redis et le worker Celery sont démarrés, puis réessayez.",
            }),
            503,
        )
    return jsonify({"success": True, "data": submission.to_dict(include_structure=True)})


@submissions_bp.route("/<submission_id>/grade", methods=["PATCH"])
@require_auth
def update_submission_grade(current_user, submission_id):
    """Save teacher corrections and recompute the submission result."""
    from app.models.question import Question
    from app.models.submission import Submission, GradingStatus
    from app.models.submission_question import SubmissionQuestion
    from app.models.submission_section import SubmissionSection
    from app.pipeline.grading_scale import clamp_question_score, scale_score_to_total

    submission = Submission.query.get(submission_id)
    if not submission:
        return jsonify({"success": False, "error": "Submission not found"}), 404
    if not _is_submission_manager(current_user, submission):
        return jsonify({"success": False, "error": "Access denied"}), 403
    if submission.status not in (GradingStatus.NEEDS_MANUAL_REVIEW, GradingStatus.GRADED):
        return jsonify({"success": False, "error": "Submission is not ready for grading review"}), 409

    payload = request.get_json(silent=True) or {}
    grades = payload.get("grades")
    if not isinstance(grades, list):
        return jsonify({"success": False, "error": "grades must be a list"}), 400

    # Older clients can send a child question both at the section root and
    # nested under its parent. Collapse identical entries, but reject
    # conflicting scores for the same question.
    unique_grades = {}
    for grade in grades:
        if not isinstance(grade, dict) or not isinstance(grade.get("questionId"), str):
            return jsonify({"success": False, "error": "Each grade needs a questionId"}), 400
        question_id = grade["questionId"]
        previous = unique_grades.get(question_id)
        if previous is not None:
            if previous != grade:
                return jsonify({"success": False, "error": "Conflicting grades for the same questionId"}), 400
            continue
        unique_grades[question_id] = grade
    grades = list(unique_grades.values())

    questions = (
        SubmissionQuestion.query.join(SubmissionSection)
        .filter(SubmissionSection.submission_id == submission.id)
        .all()
    )
    by_id = {question.id: question for question in questions}
    for grade in grades:
        question = by_id.get(grade["questionId"])
        if question is None:
            return jsonify({"success": False, "error": "Question does not belong to this submission"}), 400
        if question.sub_questions:
            return jsonify({"success": False, "error": "Grade sub-questions individually"}), 400
        exam_question = Question.query.filter_by(
            id=question.exam_question_id, exam_id=submission.exam_id
        ).first()
        if exam_question is None:
            return jsonify({"success": False, "error": "Question has no matching exam rubric"}), 400
        score = grade.get("score")
        if isinstance(score, bool) or not isinstance(score, (int, float)) or not math.isfinite(score):
            return jsonify({"success": False, "error": "Score must be a finite number"}), 400
        if score < 0 or score > exam_question.points:
            return jsonify({"success": False, "error": f"Score must be between 0 and {exam_question.points}"}), 400
        feedback = grade.get("feedback", question.feedback or "")
        if not isinstance(feedback, str):
            return jsonify({"success": False, "error": "Feedback must be text"}), 400
        question.score = clamp_question_score(score, exam_question.points)
        question.feedback = feedback.strip()
        question.is_correct = (
            question.student_answer in {
                option.get("id") for option in (exam_question.options or [])
                if isinstance(option, dict) and option.get("isCorrect") is True
            }
            if getattr(exam_question.question_type, "value", exam_question.question_type) == "mcq"
            else question.score >= exam_question.points * 0.5
        )

    exam_questions = [q for q in submission.exam.questions if q.parent_question_id is None]
    earned = 0.0
    complete = bool(exam_questions)
    for exam_question in exam_questions:
        if exam_question.sub_questions:
            child_scores = [
                next((item.score for item in questions if item.exam_question_id == child.id), None)
                for child in exam_question.sub_questions
            ]
            if any(score is None for score in child_scores):
                complete = False
                continue
            parent_score = clamp_question_score(sum(child_scores), exam_question.points) or 0.0
            parent_submission = next(
                (item for item in questions if item.exam_question_id == exam_question.id), None
            )
            if parent_submission:
                parent_submission.score = parent_score
            earned += parent_score
        else:
            answer = next(
                (item for item in questions if item.exam_question_id == exam_question.id), None
            )
            if answer is None or answer.score is None:
                complete = False
                continue
            earned += answer.score

    available = sum(float(question.points) for question in exam_questions)
    if available <= 0 or submission.exam.total_score < 0:
        return jsonify({"success": False, "error": "The exam has an invalid scoring rubric"}), 409
    submission.total_score = (
        scale_score_to_total(earned, available, submission.exam.total_score)
        if available > 0 else None
    )
    submission.status = GradingStatus.GRADED if complete else GradingStatus.NEEDS_MANUAL_REVIEW
    db.session.commit()
    log_action(current_user, "submission.grade", "submission", submission.id, {"complete": complete})
    return jsonify({"success": True, "data": _submission_payload(submission, current_user)})


@submissions_bp.route("/<submission_id>/publish", methods=["POST"])
@require_auth
def publish_submission_grade(current_user, submission_id):
    """Publish a complete grade so the student can see it."""
    from app.models.submission import Submission, GradingStatus

    submission = Submission.query.get(submission_id)
    if not submission:
        return jsonify({"success": False, "error": "Submission not found"}), 404
    if not _is_submission_manager(current_user, submission):
        return jsonify({"success": False, "error": "Access denied"}), 403
    if submission.status != GradingStatus.GRADED or submission.total_score is None:
        return jsonify({"success": False, "error": "Complete the grading review before publishing"}), 409
    submission.status = GradingStatus.PUBLISHED
    db.session.commit()
    log_action(current_user, "submission.publish", "submission", submission.id, {})
    return jsonify({"success": True, "data": _submission_payload(submission, current_user)})


@submissions_bp.route("/", methods=["POST"])
@limit_uploads
@require_auth
def create_submission(current_user):
    """Upload a new submission"""
    # Handle form data
    data = request.form.to_dict()

    if not data:
        return jsonify({"success": False, "error": "No data provided"}), 400

    required_fields = ["exam_id", "student_id"]
    for field in required_fields:
        if field not in data:
            return (
                jsonify({"success": False, "error": f"Missing required field: {field}"}),
                400,
            )
    from app.models.exam import Exam
    from app.models.classroom import ClassroomStudent

    exam = Exam.query.get(data["exam_id"])
    if not exam:
        return jsonify({"success": False, "error": "Exam not found"}), 404

    role = current_user.get("role")
    allowed = role == "admin"
    if role == "student":
        allowed = (
            current_user.get("id") == data.get("student_id")
            and ClassroomStudent.query.filter_by(
                classroom_id=exam.classroom_id,
                student_id=current_user.get("id"),
            ).first() is not None
        )
    elif role == "teacher":
        allowed = (
            exam.classroom.instructor_id == current_user.get("id")
            and ClassroomStudent.query.filter_by(
                classroom_id=exam.classroom_id,
                student_id=data.get("student_id"),
            ).first() is not None
        )
    if not allowed:
        return jsonify({"success": False, "error": "Access denied"}), 403

    pdf_file = request.files.get("file")
    if not pdf_file:
        return jsonify({"success": False, "error": "No file provided"}), 400

    # Validate the file type, signature, and size
    try:
        validate_pdf(pdf_file)
    except ValueError as e:
        return jsonify({"success": False, "error": str(e)}), 400

    try:
        submission = SubmissionService.create_submission(
            exam_id=data["exam_id"],
            student_id=data["student_id"],
            pdf_file=pdf_file,
        )
        return jsonify({"success": True, "data": submission}), 201
    except ValueError as e:
        return jsonify({"success": False, "error": str(e)}), 404
    except SubmissionQueueError as e:
        return jsonify({"success": False, "error": str(e)}), 503
    except Exception as e:
        return internal_error(e)


@submissions_bp.route("/<submission_id>", methods=["GET"])
@require_auth
def get_submission(current_user, submission_id):
    """Get submission by ID (owner student, owner teacher or admin)."""
    from app.models.submission import Submission

    submission = Submission.query.get(submission_id)
    if not submission:
        return jsonify({"success": False, "error": "Submission not found"}), 404

    role = current_user.get("role")
    is_student_owner = submission.student_id == current_user.get("id")
    is_teacher_owner = _is_submission_manager(current_user, submission)

    if role != "admin" and not is_student_owner and not is_teacher_owner:
        return jsonify({"success": False, "error": "Access denied"}), 403

    submission_data = _submission_payload(submission, current_user)
    return jsonify({"success": True, "data": submission_data})


@submissions_bp.route("/mine", methods=["GET"])
@require_auth
def get_my_published_submissions(current_user):
    """List a student's own results without exposing unpublished scores."""
    from app.models.submission import Submission, GradingStatus

    if current_user.get("role") != "student":
        return jsonify({"success": False, "error": "Students only"}), 403
    submissions = Submission.query.filter_by(
        student_id=current_user.get("id")
    ).order_by(Submission.updated_at.desc()).all()
    data = []
    for submission in submissions:
        published = submission.status == GradingStatus.PUBLISHED
        data.append({
            "id": submission.id,
            "examId": submission.exam_id,
            "examTitle": submission.exam.title if submission.exam else "Exam",
            "status": "PUBLISHED" if published else "PENDING_PUBLICATION",
            "totalScore": submission.total_score if published else None,
            "examTotalScore": submission.exam.total_score if published and submission.exam else None,
            "createdAt": submission.created_at.isoformat() if submission.created_at else None,
            "updatedAt": submission.updated_at.isoformat() if submission.updated_at else None,
        })
    return jsonify({"success": True, "data": data})


@submissions_bp.route("/<submission_id>", methods=["DELETE"])
@require_auth
def delete_submission(current_user, submission_id):
    """Delete a submission (owner teacher or admin)."""
    from app.models.submission import Submission

    submission = Submission.query.get(submission_id)
    if not submission:
        return jsonify({"success": False, "error": "Submission not found"}), 404

    role = current_user.get("role")
    is_teacher_owner = (
        role == "teacher"
        and submission.exam is not None
        and submission.exam.classroom is not None
        and submission.exam.classroom.instructor_id == current_user.get("id")
    )

    if role != "admin" and not is_teacher_owner:
        return jsonify({"success": False, "error": "Access denied"}), 403

    details = {"examId": submission.exam_id, "studentId": submission.student_id}
    success = SubmissionService.delete_submission(submission_id)
    if not success:
        return jsonify({"success": False, "error": "Submission not found"}), 404

    log_action(current_user, "submission.delete", "submission", submission_id, details)

    return jsonify({"success": True, "message": "Submission deleted successfully"})
