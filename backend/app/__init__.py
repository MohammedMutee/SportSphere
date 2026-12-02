"""Flask application factory."""
import logging

from flask import Flask, jsonify
from flask_cors import CORS
from werkzeug.exceptions import HTTPException

from .config import Config
from .extensions import db
from .utils.errors import ApiError


def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)
    app.json.sort_keys = False
    logging.basicConfig(level=logging.INFO)

    db.init_app(app)
    CORS(app, resources={r"/api/*": {"origins": app.config["CORS_ORIGINS"]}})

    from .routes import api

    app.register_blueprint(api)

    @app.errorhandler(ApiError)
    def handle_api_error(err):
        return jsonify({"error": err.message}), err.status

    @app.errorhandler(HTTPException)
    def handle_http_error(err):
        return jsonify({"error": err.description}), err.code

    @app.errorhandler(Exception)
    def handle_unexpected(err):
        app.logger.exception("Unhandled error")
        db.session.rollback()
        return jsonify({"error": "Something went wrong on the server"}), 500

    @app.get("/")
    def root():
        return jsonify({"name": "SportSphere API", "docs": "/api/health"})

    with app.app_context():
        from . import models  # noqa: F401  (register tables)

        db.create_all()  # safe: only creates missing tables

    return app
