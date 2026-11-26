import os
from flask import Flask, send_from_directory, request, jsonify
from flask_cors import CORS
from app.config.database import db
from app.routes import register_blueprints
from app.utils.auth import get_current_user
from app.extensions import limiter, rate_limit_exceeded
from flask import Flask, send_from_directory, request, jsonify, g


def create_app(config_name="development"):
    """Application factory pattern"""
    app = Flask(__name__)
    app.config.from_object(f"app.config.settings.{config_name.capitalize()}Config")

    # S9 : refuser de demarrer avec le secret par defaut hors developpement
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

    # S2 : authentification obligatoire sur toutes les routes /api/*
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
    # Limitation de debit : initialisee APRES protect_api, pour que l'utilisateur
    # authentifie (g.current_user) serve de cle ; sinon l'adresse IP est utilisee.
    limiter.init_app(app)
    app.register_error_handler(429, rate_limit_exceeded)
    # S6 : requete trop volumineuse
    @app.errorhandler(413)
    def too_large(_err):
        return (
            jsonify({"success": False, "error": "Fichier trop volumineux (max 10 Mo)"}),
            413,
        )

    return app