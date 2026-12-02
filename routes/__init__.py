from routes.auth import auth_bp
from routes.dashboard import dashboard_bp
from routes.students import students_bp
from routes.faculty import faculty_bp
from routes.courses import courses_bp
from routes.attendance import attendance_bp
from routes.exams import exams_bp
from routes.fees import fees_bp


def register_blueprints(app):
    """Register all application blueprints."""
    app.register_blueprint(auth_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(students_bp)
    app.register_blueprint(faculty_bp)
    app.register_blueprint(courses_bp)
    app.register_blueprint(attendance_bp)
    app.register_blueprint(exams_bp)
    app.register_blueprint(fees_bp)
