from app.utils.audit import log_action
from flask import Blueprint, jsonify, request
from app.services.user_service import UserService
from app.utils.auth import require_role, require_auth
from app.utils.helpers import internal_error
from app.extensions import limit_imports

users_bp = Blueprint("users", __name__, url_prefix="/api/users")


@users_bp.route("/", methods=["POST"])
@require_role("admin")
def create_user(current_user):
    """
    Create a new user (Admin only)
    JWT Authentication: Bearer token required
    Required roles: admin

    Request body:
        - name: User's full name (required)
        - email: User's email address (required)
        - password: User's password (required, min 8 chars)
        - role: User role - student, teacher, or admin (optional, default: student)
    """
    try:
        data = request.get_json()

        # Validate required fields
        if not data:
            return jsonify({"success": False, "error": "Request body is required"}), 400

        name = data.get("name")
        email = data.get("email")
        password = data.get("password")
        role = data.get("role", "student")

        if not name:
            return jsonify({"success": False, "error": "Name is required"}), 400

        if not email:
            return jsonify({"success": False, "error": "Email is required"}), 400

        if not password:
            return jsonify({"success": False, "error": "Password is required"}), 400

        if len(password) < 8:
            return (
                jsonify(
                    {
                        "success": False,
                        "error": "Password must be at least 8 characters long",
                    }
                ),
                400,
            )

        # Create the user
        user = UserService.create_user(
            name=name, email=email, password=password, role=role
        )
        log_action(current_user, "user.create", "user", user.get("id"), {"role": role})

        return (
            jsonify(
                {"success": True, "data": user, "message": "User created successfully"}
            ),
            201,
        )

    except ValueError as e:
        return jsonify({"success": False, "error": str(e)}), 400
    except Exception as e:
        print(f"Error creating user: {e}")
        import traceback

        traceback.print_exc()
        return jsonify({"success": False, "error": "Failed to create user"}), 500


@users_bp.route("/bulk", methods=["POST"])
@limit_imports
@require_auth
def bulk_import_users(current_user):
    """
    Bulk import users from a CSV file or JSON list (Admin only)
    JWT Authentication: Bearer token required
    Required roles: admin
    """
    try:
        users_data = []

        # Check if it's a file upload
        if "file" in request.files:
            file = request.files["file"]
            if not file.filename.endswith(".csv"):
                return jsonify({"success": False, "error": "Only CSV files are allowed"}), 400

            import csv
            import io

            stream = io.StringIO(file.stream.read().decode("UTF8"), newline=None)
            csv_input = csv.DictReader(stream)
            for row in csv_input:
                users_data.append(row)
        else:
            # Assume JSON list
            data = request.get_json()
            if not data or not isinstance(data.get("users"), list):
                return (
                    jsonify(
                        {"success": False, "error": "Invalid request. Provide a CSV file or a JSON list of users"}
                    ),
                    400,
                )
            users_data = data["users"]

        if not users_data:
            return jsonify({"success": False, "error": "No user data found"}), 400

        # Bulk create users
        results = UserService.bulk_create_users(users_data)
        log_action(
            current_user,
            "user.bulk_import",
            "user",
            None,
            {"success": results["success"], "failed": results["failed"]},
        )

        return (
            jsonify(
                {
                    "success": True,
                    "data": results,
                    "message": f"Import completed: {results['success']} succeeded, {results['failed']} failed",
                }
            ),
            200,
        )

    except Exception as e:
        print(f"Error in bulk import: {e}")
        import traceback
        traceback.print_exc()
        return internal_error(e)


@users_bp.route("/teachers", methods=["GET"])
@require_role("teacher", "admin")
def get_teachers(current_user):
    """
    Get all users with role 'teacher'
    JWT Authentication: Bearer token required
    Required roles: teacher, admin

    Query parameters:
        - search: Optional search term for filtering by name or email
        - limit: Optional limit for results (default: 100)
        - offset: Optional offset for pagination (default: 0)
    """
    try:
        search = request.args.get("search", "")
        limit = request.args.get("limit", 100, type=int)
        offset = request.args.get("offset", 0, type=int)

        teachers = UserService.get_teachers(search=search, limit=limit, offset=offset)

        return jsonify({"success": True, "data": teachers, "count": len(teachers)}), 200

    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@users_bp.route("/students", methods=["GET"])
@require_role("teacher", "admin")
def get_students(current_user):
    """
    Get all users with role 'student'
    JWT Authentication: Bearer token required
    Required roles: teacher, admin

    Query parameters:
        - search: Optional search term for filtering by name or email
        - limit: Optional limit for results (default: 100)
        - offset: Optional offset for pagination (default: 0)
    """
    try:
        search = request.args.get("search", "")
        limit = request.args.get("limit", 100, type=int)
        offset = request.args.get("offset", 0, type=int)

        students = UserService.get_students(search=search, limit=limit, offset=offset)

        return jsonify({"success": True, "data": students, "count": len(students)}), 200

    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@users_bp.route("/<user_id>", methods=["GET"])
@require_auth
def get_user(current_user, user_id):
    """Get a specific user by ID"""
    if current_user.get("role") != "admin" and current_user.get("id") != user_id:
        return jsonify({"success": False, "error": "Access denied"}), 403
    try:
        user = UserService.get_user_by_id(user_id)

        if not user:
            return jsonify({"success": False, "error": "User not found"}), 404

        return jsonify({"success": True, "data": user}), 200

    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@users_bp.route("/", methods=["GET"])
@require_role("admin")
def get_users(current_user):
    """
    Get all users
    Query parameters:
        - role: Optional role filter (student, teacher, admin)
        - search: Optional search term
        - limit: Optional limit
        - offset: Optional offset
    """
    try:
        role = request.args.get("role")
        search = request.args.get("search", "")
        limit = request.args.get("limit", 100, type=int)
        offset = request.args.get("offset", 0, type=int)

        users = UserService.get_users(
            role=role, search=search, limit=limit, offset=offset
        )

        return jsonify({"success": True, "data": users, "count": len(users)}), 200

    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500
