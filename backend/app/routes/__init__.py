def register_blueprints(app):
    """Register all blueprints"""
    from app.routes.users import users_bp
    from app.routes.classrooms import classrooms_bp
    from app.routes.exams import exams_bp
    from app.routes.submissions import submissions_bp
    from app.routes.dashboard import dashboard_bp
    from app.routes.audit import audit_bp
    
    app.register_blueprint(users_bp)
    app.register_blueprint(classrooms_bp)
    app.register_blueprint(exams_bp)
    app.register_blueprint(submissions_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(audit_bp)
