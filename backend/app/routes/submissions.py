from app.utils.audit import log_action
from flask import Blueprint, request, jsonify
from app.utils.auth import require_auth
from app.services.submission_service import SubmissionService
from app.utils.helpers import validate_pdf
from app.utils.helpers import internal_error
from flask import Blueprint, request, jsonify, g
from app.config.database import db
from app.extensions import limit_uploads
submissions_bp = Blueprint("submissions", __name__, url_prefix="/api/submissions")


@submissions_bp.route("/<submission_id>/transcription/validate", methods=["POST"])
@require_auth
def validate_submission_transcription(current_user, submission_id):
    """Validate a transcription and enqueue the remaining grading work."""
    from app.models.submission import Submission, GradingStatus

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

    from app.tasks.submission_tasks import process_submission_ocr

    process_submission_ocr.delay(submission.id)
    return jsonify({"success": True, "data": submission.to_dict(include_structure=True)})


@submissions_bp.route("/", methods=["POST"])
@limit_uploads
@require_auth
def create_submission():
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
        # S10 : un etudiant ne peut deposer que pour lui-meme
    current = getattr(g, "current_user", None)
    if current and current.get("role") == "student":
        if current.get("id") != data.get("student_id"):
            return (
                jsonify(
                    {
                        "success": False,
                        "error": "Un etudiant ne peut deposer une copie que pour lui-meme",
                    }
                ),
                403,
            )    

    pdf_file = request.files.get("file")
    if not pdf_file:
        return jsonify({"success": False, "error": "No file provided"}), 400

    # Validation du fichier (type, signature, taille)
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
    is_teacher_owner = (
        role == "teacher"
        and submission.exam is not None
        and submission.exam.classroom is not None
        and submission.exam.classroom.instructor_id == current_user.get("id")
    )

    if role != "admin" and not is_student_owner and not is_teacher_owner:
        return jsonify({"success": False, "error": "Access denied"}), 403

    submission_data = SubmissionService.get_submission_by_id(submission_id)
    return jsonify({"success": True, "data": submission_data})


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