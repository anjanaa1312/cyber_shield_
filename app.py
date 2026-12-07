import logging

from flask import Flask, jsonify, request

from backend.auth import init_login
from backend.config import Config
from backend.database import db
from backend.extensions import csrf, limiter, login_manager
from backend.routes import register_routes
from backend.services.scheduler_service import scheduler_service
from backend.utils.logger import configure_logging


def create_app(config_object=Config, start_scheduler=None):
    app = Flask(__name__, template_folder="templates", static_folder="static")
    app.config.from_object(config_object)

    db.init_app(app)
    login_manager.init_app(app)
    init_login(login_manager)
    csrf.init_app(app)
    limiter.init_app(app)

    configure_logging(app)
    register_routes(app)
    register_error_handlers(app)

    with app.app_context():
        import backend.models  # noqa: F401  (registers all tables)
        db.create_all()

    if start_scheduler is None:
        start_scheduler = app.config.get("SCHEDULER_ENABLED", True)
    if start_scheduler:
        scheduler_service.start(app)

    return app


def register_error_handlers(app):
    @app.errorhandler(404)
    def not_found(error):
        if request.path.startswith("/api/"):
            return jsonify({"error": "Resource not found"}), 404
        return "<h2>404 - Page not found</h2><a href='/dashboard'>Back to dashboard</a>", 404

    @app.errorhandler(429)
    def rate_limited(error):
        return jsonify({"error": "Too many requests, slow down."}), 429

    @app.errorhandler(500)
    def internal_error(error):
        db.session.rollback()
        app.logger.exception("Internal server error")
        return jsonify({"error": "Internal server error"}), 500


app = create_app()

if __name__ == "__main__":
    # use_reloader=False stops the scheduler from starting twice
    app.run(host="127.0.0.1", port=5000, debug=False, use_reloader=False)
