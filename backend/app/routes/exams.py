from app.utils.audit import log_action
from flask import Blueprint, request, jsonify
from app.services.exam_service import ExamService
from app.utils.helpers import validate_pdf, internal_error
from app.utils.auth import require_auth
from app.models.classroom import Classroom, ClassroomStudent
from app.models.exam import Exam
import csv
import io
from flask import Response
from app.utils.export import build_results_rows, build_results_xlsx  # Added for XLSX export
from app.extensions import limit_uploads

exams_bp = Blueprint("exams", __name__, url_prefix="/api/exams")


def _is_admin(user):
    return user.get("role") == "admin"


def _is_classroom_teacher(user, classroom):
    return bool(classroom) and classroom.instructor_id == user.get("id")


def _is_enrolled(user, classroom_id):
    return (
        ClassroomStudent.query.filter_by(
            classroom_id=classroom_id, student_id=user.get("id")
        ).first()
        is not None
    )


@exams_bp.route("/", methods=["POST"])
@limit_uploads
@require_auth
def create_exam(current_user):
    """Create a new exam (admin ou enseignant proprietaire de la classe)."""
    if request.is_json:
        data = request.get_json()
    else:
        data = request.form.to_dict()

    if not data:
        return jsonify({"success": False, "error": "No data provided"}), 400

    required_fields = ["classroom_id", "title", "type"]
    for field in required_fields:
        if field not in data:
            return (
                jsonify({"success": False, "error": f"Missing required field: {field}"}),
                400,
            )

    classroom = Classroom.query.get(data["classroom_id"])
    if not classroom:
        return jsonify({"success": False, "error": "Classroom not found"}), 404

    if not _is_admin(current_user) and not _is_classroom_teacher(current_user, classroom):
        return jsonify({"success": False, "error": "Access denied"}), 403

    pdf_file = request.files.get("file")
    if not pdf_file:
       return jsonify({"success": False, "error": "Le sujet PDF de l'examen est obligatoire"}), 400
    if pdf_file:
        try:
            validate_pdf(pdf_file)
        except ValueError as e:
            return jsonify({"success": False, "error": str(e)}), 400

    try:
        exam = ExamService.create_exam(
            classroom_id=data["classroom_id"],
            title=data["title"],
            exam_type=data["type"],
            grading_criteria=data.get("grading_criteria"),
            total_score=int(data.get("total_score", 20)),
            pdf_file=pdf_file,
        )
        return jsonify({"success": True, "data": exam}), 201
    except ValueError as e:
        return jsonify({"success": False, "error": str(e)}), 404
    except Exception as e:
        return internal_error(e)


@exams_bp.route("/<exam_id>", methods=["GET"])
@require_auth
def get_exam(current_user, exam_id):
    """Get exam by ID (admin, enseignant proprietaire, etudiant inscrit)."""
    include_structure = request.args.get("include_structure", "false").lower() == "true"
    exam = Exam.query.get(exam_id)
    if not exam:
        return jsonify({"success": False, "error": "Exam not found"}), 404

    allowed = (
        _is_admin(current_user)
        or _is_classroom_teacher(current_user, exam.classroom)
        or _is_enrolled(current_user, exam.classroom_id)
    )
    if not allowed:
        return jsonify({"success": False, "error": "Access denied"}), 403

    exam_data = ExamService.get_exam_by_id(exam_id, include_structure=include_structure)
    return jsonify({"success": True, "data": exam_data})


@exams_bp.route("/<exam_id>", methods=["DELETE"])
@require_auth
def delete_exam(current_user, exam_id):
    """Delete an exam (admin ou enseignant proprietaire)."""
    exam = Exam.query.get(exam_id)
    if not exam:
        return jsonify({"success": False, "error": "Exam not found"}), 404

    if not _is_admin(current_user) and not _is_classroom_teacher(
        current_user, exam.classroom
    ):
        return jsonify({"success": False, "error": "Access denied"}), 403

    title = exam.title
    ExamService.delete_exam(exam_id)
    log_action(current_user, "exam.delete", "exam", exam_id, {"title": title})
    return jsonify({"success": True, "message": "Exam deleted successfully"})


@exams_bp.route("/<exam_id>/submissions", methods=["GET"])
@require_auth
def get_exam_submissions(current_user, exam_id):
    """Get all submissions for an exam (admin ou enseignant proprietaire)."""
    exam = Exam.query.get(exam_id)
    if not exam:
        return jsonify({"success": False, "error": "Exam not found"}), 404

    if not _is_admin(current_user) and not _is_classroom_teacher(
        current_user, exam.classroom
    ):
        return jsonify({"success": False, "error": "Access denied"}), 403

    try:
        submissions = ExamService.get_exam_submissions(exam_id)
        return jsonify({"success": True, "data": submissions}), 200
    except Exception as e:
        return internal_error(e)


@exams_bp.route("/<exam_id>/questions/<question_id>", methods=["PATCH"])
@require_auth
def update_question(current_user, exam_id, question_id):
    """Update a question (admin ou enseignant proprietaire)."""
    data = request.get_json()
    if not data:
        return jsonify({"success": False, "error": "No data provided"}), 400

    exam = Exam.query.get(exam_id)
    if not exam:
        return jsonify({"success": False, "error": "Exam not found"}), 404

    if not _is_admin(current_user) and not _is_classroom_teacher(
        current_user, exam.classroom
    ):
        return jsonify({"success": False, "error": "Access denied"}), 403

    try:
        question = ExamService.update_question(exam_id, question_id, data)
        if not question:
            return jsonify({"success": False, "error": "Question not found"}), 404
        return jsonify({"success": True, "data": question}), 200
    except ValueError as e:
        return jsonify({"success": False, "error": str(e)}), 400
    except Exception as e:
        return internal_error(e)


@exams_bp.route("/<exam_id>/export.csv", methods=["GET"])
@require_auth
def export_exam_results(current_user, exam_id):
    """Export CSV des resultats d'un examen (admin ou enseignant proprietaire)."""
    exam = Exam.query.get(exam_id)
    if not exam:
        return jsonify({"success": False, "error": "Exam not found"}), 404

    if not _is_admin(current_user) and not _is_classroom_teacher(
        current_user, exam.classroom
    ):
        return jsonify({"success": False, "error": "Access denied"}), 403

    submissions = ExamService.get_exam_submissions(exam_id)

    output = io.StringIO()
    writer = csv.writer(output, delimiter=";")
    writer.writerow(
        [
            "Etudiant",
            "Email",
            "Statut",
            "Note",
            "Note maximale",
            "Confiance",
            "Depose le",
        ]
    )

    for submission in submissions:
        writer.writerow(
            [
                submission.get("studentName") or "",
                submission.get("studentEmail") or "",
                submission.get("status") or "",
                submission.get("totalScore")
                if submission.get("totalScore") is not None
                else "",
                exam.total_score,
                submission.get("confidence")
                if submission.get("confidence") is not None
                else "",
                submission.get("createdAt") or "",
            ]
        )

    log_action(current_user, "export.csv", "exam", exam_id, {"rows": len(submissions)})
    content = "\ufeff" + output.getvalue()  # UTF-8 BOM for Excel
    response = Response(content, mimetype="text/csv")
    response.headers["Content-Disposition"] = (
        f'attachment; filename="resultats_{exam_id}.csv"'
    )
    return response


# Native Excel export
@exams_bp.route("/<exam_id>/export.xlsx", methods=["GET"])
@require_auth
def export_exam_results_xlsx(current_user, exam_id):
    """Export results as a native Excel (.xlsx) file for an admin or owning teacher."""
    exam = Exam.query.get(exam_id)
    if not exam:
        return jsonify({"success": False, "error": "Exam not found"}), 404

    if not _is_admin(current_user) and not _is_classroom_teacher(
        current_user, exam.classroom
    ):
        return jsonify({"success": False, "error": "Access denied"}), 403

    submissions = ExamService.get_exam_submissions(exam_id)
    rows = build_results_rows(exam.total_score, submissions)
    log_action(current_user, "export.xlsx", "exam", exam_id, {"rows": len(rows)})
    content = build_results_xlsx(rows)
    response = Response(
        content,
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
    response.headers["Content-Disposition"] = (
        f'attachment; filename="resultats_{exam_id}.xlsx"'
    )
    return response
