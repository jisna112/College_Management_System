import secrets
from flask import Flask, session, request, abort, render_template
import mysql.connector
from config import Config
from db import init_db_pool
from routes import register_blueprints


def create_app(config_class=Config):
    """Application factory for the College Management System."""
    app = Flask(__name__)
    app.config.from_object(config_class)

    # Initialize MySQL connection pool if DB is available at startup
    try:
        init_db_pool(app)
    except mysql.connector.Error:
        # Pool will fall back to per-request connection until MySQL is started
        pass

    # CSRF Protection for all state-changing POST requests
    @app.before_request
    def csrf_protect():
        if "csrf_token" not in session:
            session["csrf_token"] = secrets.token_hex(32)
        if request.method == "POST":
            token = request.form.get("csrf_token") or request.headers.get("X-CSRF-Token")
            if not token or not secrets.compare_digest(token, session.get("csrf_token", "")):
                abort(403, description="Invalid or missing CSRF token.")

    @app.context_processor
    def inject_globals():
        return {
            "csrf_token": session.get("csrf_token", ""),
            "current_user": {
                "id": session.get("user_id"),
                "username": session.get("username"),
                "full_name": session.get("full_name"),
                "role": session.get("role"),
            },
        }

    @app.errorhandler(403)
    def forbidden(error):
        return render_template("errors/error.html", code=403, message=str(error)), 403

    @app.errorhandler(404)
    def not_found(error):
        return render_template("errors/error.html", code=404, message="The requested page was not found."), 404

    @app.errorhandler(500)
    def server_error(error):
        return render_template("errors/error.html", code=500, message="An internal server error occurred."), 500

    register_blueprints(app)
    return app


app = create_app()

if __name__ == "__main__":
    app.run(debug=True, host="127.0.0.1", port=5000)
