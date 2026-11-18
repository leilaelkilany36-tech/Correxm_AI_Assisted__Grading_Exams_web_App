from flask import Blueprint, jsonify, request
from app.services.classroom_service import ClassroomService
from app.utils.auth import require_auth, require_role
from app.utils.helpers import internal_error

classrooms_bp = Blueprint("classrooms", __name__, url_prefix="/api/classrooms")


@classrooms_bp.route("/", methods=["GET"])
def get_classrooms():
    """
    Get all classrooms
    Query parameters:
        - instructor_id: Filter by instructor
        - major: Filter by major
        - academic_year: Filter by academic year
        - limit: Optional limit
        - offset: Optional offset
    """
    try:
        instructor_id = request.args.get("instructor_id")
        major = request.args.get("major")
        academic_year = request.args.get("academic_year")
        limit = request.args.get("limit", 100, type=int)
        offset = request.args.get("offset", 0, type=int)

        classrooms = ClassroomService.get_classrooms(
            instructor_id=instructor_id,
            major=major,
            academic_year=academic_year,
            limit=limit,
            offset=offset,
        )

        return (
            jsonify({"success": True, "data": classrooms, "count": len(classrooms)}),
            200,
        )

    except Exception as e:
        return internal_error(e)


@classrooms_bp.route("/<classroom_id>", methods=["GET"])
def get_classroom(classroom_id):
    """Get a specific classroom by ID"""
    try:
        classroom = ClassroomService.get_classroom_by_id(classroom_id)

        if not classroom:
            return jsonify({"success": False, "error": "Classroom not found"}), 404

        return jsonify({"success": True, "data": classroom}), 200

    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@classrooms_bp.route("/<classroom_id>/students", methods=["GET"])
@require_auth
def get_classroom_students(current_user, classroom_id):
    """Get all students in a classroom"""
    try:
        students = ClassroomService.get_classroom_students(classroom_id)
        return jsonify({"success": True, "data": students}), 200
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@classrooms_bp.route("/<classroom_id>/exams", methods=["GET"])
@require_auth
def get_classroom_exams(current_user, classroom_id):
    """Get all exams in a classroom"""
    try:
        exams = ClassroomService.get_classroom_exams(classroom_id)
        return jsonify({"success": True, "data": exams}), 200
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@classrooms_bp.route("/<classroom_id>/enroll", methods=["POST"])
@require_auth
def enroll_student(current_user, classroom_id):
    """
    Enroll a student in a classroom
    Expected JSON body:
        - exam_number: integer (required)
        - student_id: string (optional, for existing student)
        - name: string (optional, for new student)
        - email: string (optional, for new student)
    """
    try:
        data = request.get_json()
        exam_number = data.get("exam_number")
        student_id = data.get("student_id")
        name = data.get("name")
        email = data.get("email")

        if exam_number is None:
            return jsonify({"success": False, "error": "Exam number is required"}), 400

        student = ClassroomService.enroll_student(
            classroom_id=classroom_id,
            exam_number=exam_number,
            student_id=student_id,
            name=name,
            email=email,
        )

        return (
            jsonify(
                {
                    "success": True,
                    "data": student,
                    "message": "Student enrolled successfully",
                }
            ),
            200,
        )

    except ValueError as e:
        return jsonify({"success": False, "error": str(e)}), 400
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@classrooms_bp.route("/<classroom_id>/students/<student_id>", methods=["DELETE"])
@require_auth
def unenroll_student(current_user, classroom_id, student_id):
    """Remove a student from a classroom"""
    try:
        success = ClassroomService.unenroll_student(classroom_id, student_id)
        if not success:
            return (
                jsonify({"success": False, "error": "Enrollment not found"}),
                404,
            )

        return (
            jsonify({"success": True, "message": "Student removed from classroom"}),
            200,
        )
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@classrooms_bp.route("/<classroom_id>/students/import", methods=["POST"])
@require_auth
def bulk_enroll_students(current_user, classroom_id):
    """Bulk enroll students from a CSV file"""
    try:
        if "file" not in request.files:
            return jsonify({"success": False, "error": "No file provided"}), 400

        file = request.files["file"]
        if file.filename == "":
            return jsonify({"success": False, "error": "No file selected"}), 400

        if not file.filename.endswith(".csv"):
            return jsonify({"success": False, "error": "File must be a CSV"}), 400

        results = ClassroomService.bulk_enroll_students(classroom_id, file)
        return jsonify({"success": True, "data": results}), 200

    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500
        return jsonify({"success": False, "error": str(e)}), 400
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@classrooms_bp.route("/", methods=["POST"])
@require_role("admin")
def create_classroom(current_user):
    """
    Create a new classroom (requires teacher or admin role)
    Expected JSON body:
        - name: string (required)
        - description: string (optional)
        - major: string (optional)
        - academic_year: string (required)
        - instructor_id: string (required)

    JWT Authentication: Bearer token required
    Current user info available in current_user parameter
    """
    try:
        data = request.get_json()

        if not data.get("name"):
            return (
                jsonify({"success": False, "error": "Classroom name is required"}),
                400,
            )

        if not data.get("academic_year"):
            return (
                jsonify({"success": False, "error": "Academic year is required"}),
                400,
            )

        if not data.get("instructor_id"):
            return (
                jsonify({"success": False, "error": "Instructor ID is required"}),
                400,
            )

        classroom = ClassroomService.create_classroom(
            name=data["name"],
            academic_year=data["academic_year"],
            instructor_id=data["instructor_id"],
            description=data.get("description"),
            major=data.get("major"),
        )

        return jsonify({"success": True, "data": classroom}), 201

    except ValueError as e:
        return jsonify({"success": False, "error": str(e)}), 400
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500
