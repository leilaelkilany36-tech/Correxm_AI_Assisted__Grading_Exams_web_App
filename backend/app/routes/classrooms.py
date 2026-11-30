from flask import Blueprint, jsonify, request
from app.services.classroom_service import ClassroomService
from app.utils.auth import require_auth, require_role
from app.utils.helpers import internal_error
from app.extensions import limit_imports
from app.models.classroom import Classroom, ClassroomStudent

classrooms_bp = Blueprint("classrooms", __name__, url_prefix="/api/classrooms")


@classrooms_bp.route("/", methods=["GET"])
@require_auth
def get_classrooms(current_user):
    """
    Get all classrooms (filtre selon le role)
    Query parameters:
        - instructor_id: Filter by instructor (ignore pour un enseignant)
        - major: Filter by major
        - academic_year: Filter by academic year
        - limit / offset
    """
    try:
        role = current_user.get("role")
        user_id = current_user.get("id")

        # Students can see only the classes they are enrolled in
        if role == "student":
            from app.models.classroom import Classroom, ClassroomStudent

            enrollments = ClassroomStudent.query.filter_by(student_id=user_id).all()
            classrooms = []
            for enrollment in enrollments:
                classroom = Classroom.query.get(enrollment.classroom_id)
                if classroom:
                    classrooms.append(classroom.to_dict(include_relations=True))
            return (
                jsonify({"success": True, "data": classrooms, "count": len(classrooms)}),
                200,
            )

        instructor_id = request.args.get("instructor_id")
        major = request.args.get("major")
        academic_year = request.args.get("academic_year")
        limit = request.args.get("limit", 100, type=int)
        offset = request.args.get("offset", 0, type=int)

        # Teachers can see only their own classes; this takes precedence over the filter
        if role == "teacher":
            instructor_id = user_id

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
@require_auth
def get_classroom(current_user, classroom_id):
    """Get a specific classroom (admin, enseignant proprietaire, etudiant inscrit)."""
    from app.models.classroom import Classroom, ClassroomStudent

    classroom = Classroom.query.get(classroom_id)
    if not classroom:
        return jsonify({"success": False, "error": "Classroom not found"}), 404

    role = current_user.get("role")
    user_id = current_user.get("id")

    if role != "admin" and classroom.instructor_id != user_id:
        enrolled = ClassroomStudent.query.filter_by(
            classroom_id=classroom_id, student_id=user_id
        ).first()
        if not enrolled:
            return jsonify({"success": False, "error": "Access denied"}), 403

    return jsonify({"success": True, "data": classroom.to_dict(include_relations=True)}), 200


@classrooms_bp.route("/<classroom_id>/students", methods=["GET"])
@require_auth
def get_classroom_students(current_user, classroom_id):
    """Get all students in a classroom"""
    classroom = Classroom.query.get(classroom_id)
    if not classroom:
        return jsonify({"success": False, "error": "Classroom not found"}), 404
    if current_user.get("role") != "admin" and classroom.instructor_id != current_user.get("id"):
        return jsonify({"success": False, "error": "Access denied"}), 403
    try:
        students = ClassroomService.get_classroom_students(classroom_id)
        return jsonify({"success": True, "data": students}), 200
    except Exception as e:
        return internal_error(e)


@classrooms_bp.route("/<classroom_id>/exams", methods=["GET"])
@require_auth
def get_classroom_exams(current_user, classroom_id):
    """Get all exams in a classroom"""
    classroom = Classroom.query.get(classroom_id)
    if not classroom:
        return jsonify({"success": False, "error": "Classroom not found"}), 404
    is_owner = classroom.instructor_id == current_user.get("id")
    is_enrolled = ClassroomStudent.query.filter_by(
        classroom_id=classroom_id,
        student_id=current_user.get("id"),
    ).first() is not None
    if current_user.get("role") != "admin" and not is_owner and not is_enrolled:
        return jsonify({"success": False, "error": "Access denied"}), 403
    try:
        exams = ClassroomService.get_classroom_exams(classroom_id)
        return jsonify({"success": True, "data": exams}), 200
    except Exception as e:
        return internal_error(e)


@classrooms_bp.route("/<classroom_id>/enroll", methods=["POST"])
@require_auth
def enroll_student(current_user, classroom_id):
    """
    Enroll a student in a classroom
    Expected JSON body:
        - exam_number: integer (required)
        - student_id: string (optional)
        - name: string (optional)
        - email: string (optional)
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
        return internal_error(e)


@classrooms_bp.route("/<classroom_id>/students/<student_id>", methods=["DELETE"])
@require_auth
def unenroll_student(current_user, classroom_id, student_id):
    """Remove a student from a classroom"""
    try:
        success = ClassroomService.unenroll_student(classroom_id, student_id)
        if not success:
            return jsonify({"success": False, "error": "Enrollment not found"}), 404

        return (
            jsonify({"success": True, "message": "Student removed from classroom"}),
            200,
        )
    except Exception as e:
        return internal_error(e)


@classrooms_bp.route("/<classroom_id>/students/import", methods=["POST"])
@limit_imports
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
        return internal_error(e)


@classrooms_bp.route("/", methods=["POST"])
@require_role("admin", "teacher")
def create_classroom(current_user):
    """
    Create a classroom. Admins choose the instructor; teachers own the classroom.
    Expected JSON body:
        - name (required), academic_year (required), instructor_id (required)
        - description, major (optional)
    """
    try:
        data = request.get_json()

        if not data.get("name"):
            return jsonify({"success": False, "error": "Classroom name is required"}), 400

        if not data.get("academic_year"):
            return jsonify({"success": False, "error": "Academic year is required"}), 400

        role = current_user.get("role")
        instructor_id = (
            current_user.get("id") if role == "teacher" else data.get("instructor_id")
        )
        if not instructor_id:
            return jsonify({"success": False, "error": "Instructor ID is required"}), 400

        classroom = ClassroomService.create_classroom(
            name=data["name"],
            academic_year=data["academic_year"],
            instructor_id=instructor_id,
            description=data.get("description"),
            major=data.get("major"),
        )

        return jsonify({"success": True, "data": classroom}), 201

    except ValueError as e:
        return jsonify({"success": False, "error": str(e)}), 400
    except Exception as e:
        return internal_error(e)
