from functools import wraps
from flask import request, jsonify
from flask import jsonify, current_app

def validate_json(*required_fields):
    """
    Decorator to validate JSON request body

    Usage:
        @validate_json('name', 'email')
        def create_user():
            # name and email are guaranteed to be in request.json
            pass
    """

    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if not request.is_json:
                return (
                    jsonify(
                        {
                            "success": False,
                            "error": "Content-Type must be application/json",
                        }
                    ),
                    400,
                )

            data = request.get_json()
            missing_fields = [field for field in required_fields if field not in data]

            if missing_fields:
                return (
                    jsonify(
                        {
                            "success": False,
                            "error": f'Missing required fields: {", ".join(missing_fields)}',
                        }
                    ),
                    400,
                )

            return f(*args, **kwargs)

        return decorated_function

    return decorator


def paginate(query, page=1, per_page=20):
    """
    Helper function to paginate SQLAlchemy queries

    Args:
        query: SQLAlchemy query object
        page: Page number (1-indexed)
        per_page: Items per page

    Returns:
        Dictionary with pagination info and items
    """
    page = max(1, page)
    per_page = min(100, max(1, per_page))  # Limit to 100 items per page

    pagination = query.paginate(page=page, per_page=per_page, error_out=False)

    return {
        "items": pagination.items,
        "total": pagination.total,
        "page": page,
        "per_page": per_page,
        "pages": pagination.pages,
        "has_next": pagination.has_next,
        "has_prev": pagination.has_prev,
    }


MAX_PDF_BYTES = 10 * 1024 * 1024  # 10 Mo


def validate_pdf(file_storage, max_bytes=MAX_PDF_BYTES):
    """Verifie qu'un fichier uploade est bien un PDF valide et de taille raisonnable.

    Leve ValueError si le fichier est absent, trop gros, ou n'est pas un PDF.
    """
    if file_storage is None:
        raise ValueError("Aucun fichier fourni")

    filename = (file_storage.filename or "").lower()
    if not filename.endswith(".pdf"):
        raise ValueError("Le fichier doit etre un PDF (.pdf)")

    stream = file_storage.stream

    # Binary signature: every PDF starts with %PDF-
    head = stream.read(5)
    stream.seek(0)
    if head != b"%PDF-":
        raise ValueError("Le fichier n'est pas un PDF valide (signature manquante)")

    # Actual size
    stream.seek(0, 2)
    size = stream.tell()
    stream.seek(0)
    if size > max_bytes:
        raise ValueError(
            f"Fichier trop volumineux ({size // (1024 * 1024)} Mo, maximum "
            f"{max_bytes // (1024 * 1024)} Mo)"
        )

    return True

def internal_error(exc):
    """Journalise l'erreur reelle et renvoie un message generique au client."""
    current_app.logger.exception("Erreur interne : %s", exc)
    payload = {"success": False, "error": "Erreur interne du serveur"}
    if current_app.config.get("DEBUG"):
        payload["detail"] = str(exc)
    return jsonify(payload), 500



