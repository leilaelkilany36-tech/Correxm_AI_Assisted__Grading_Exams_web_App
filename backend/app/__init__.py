import os
from flask import Flask, send_from_directory, request, jsonify
from flask_cors import CORS
from app.config.database import db
from app.routes import register_blueprints
from app.utils.auth import get_current_user
from app.extensions import limiter, rate_limit_exceeded
from flask import Flask, send_from_directory, request, jsonify, g
from werkzeug.exceptions import HTTPException


def create_app(config_name="development"):
    """Application factory pattern"""
    app = Flask(__name__)
    app.config.from_object(f"app.config.settings.{config_name.capitalize()}Config")

    # S9: refuse to start with the default secret outside development
    if (
        os.getenv("FLASK_ENV", "development") != "development"
        and app.config.get("SECRET_KEY") == "dev-secret-key-change-in-production"
    ):
        raise RuntimeError(
            "SECRET_KEY par defaut detectee : demarrage refuse hors developpement"
        )

    # Get CORS origins from environment variable
    cors_origins = os.getenv("CORS_ORIGINS", "http://localhost:3000").split(",")

    CORS(
        app,
        resources={
            r"/api/*": {
                "origins": cors_origins,
                "methods": ["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
                "allow_headers": ["Content-Type", "Authorization", "Accept"],
                "expose_headers": ["Content-Type"],
                "supports_credentials": True,
                "max_age": 3600,
            },
            r"/uploads/*": {
                "origins": cors_origins,
                "methods": ["GET", "OPTIONS"],
                "allow_headers": ["Content-Type"],
            },
        },
    )

    # Serve uploaded files
    @app.route("/uploads/<path:filename>")
    def uploaded_file(filename):
        return send_from_directory(os.path.join(os.getcwd(), "uploads"), filename)

    db.init_app(app)
    register_blueprints(app)

    # with app.app_context():
    #     db.create_all()

    # S2: authentication is required for all /api/* routes
    @app.before_request
    def protect_api():
        if not request.path.startswith("/api/"):
            return None
        if request.method == "OPTIONS":
            return None
        user = get_current_user()
        if not user:
            return jsonify({"success": False, "error": "Authentication required"}), 401
        g.current_user = user
        return None
    # Initialize rate limiting after protect_api so the authenticated user
    # (g.current_user) is used as the key; otherwise, the IP address is used.
    limiter.init_app(app)
    app.register_error_handler(429, rate_limit_exceeded)
    # S6: request body is too large
    @app.errorhandler(413)
    def too_large(_err):
        return (
            jsonify({"success": False, "error": "Fichier trop volumineux (max 10 Mo)"}),
            413,
        )

    @app.errorhandler(Exception)
    def unhandled_api_error(error):
        if isinstance(error, HTTPException) and error.code != 500:
            return error
        if request.path.startswith("/api/"):
            original_error = getattr(error, "original_exception", None) or error
            app.logger.exception("Unhandled API error: %s", original_error)
            payload = {"success": False, "error": "Erreur interne du serveur"}
            if app.config.get("DEBUG"):
                payload["detail"] = str(original_error)
            return jsonify(payload), 500
        raise error

    return app
