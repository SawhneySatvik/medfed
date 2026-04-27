"""
MedFlow HMS — Flask Application Factory
"""

import os

from flask import Flask

from app.config import config_map
from app.extensions import api as smorest_api
from app.extensions import bcrypt, cors, db, jwt, ma, migrate

# Import all models so they register with SQLAlchemy metadata (needed for migrations).
# This must happen at module level before create_app runs.
from app.models import *  # noqa: F401, F403


def create_app(config_name=None):
    """Create and configure the Flask application."""
    flask_app = Flask(__name__)

    # Load configuration
    config_name = config_name or os.getenv("ENVIRONMENT", "dev")
    flask_app.config.from_object(config_map[config_name])

    # Initialize extensions
    db.init_app(flask_app)
    migrate.init_app(flask_app, db)
    jwt.init_app(flask_app)
    bcrypt.init_app(flask_app)
    ma.init_app(flask_app)
    cors.init_app(flask_app, origins=flask_app.config["ALLOWED_ORIGINS"])
    smorest_api.init_app(flask_app)

    # Register blueprints
    from app.api import register_blueprints

    register_blueprints(smorest_api)

    # Register error handlers
    from app.middleware.error_handlers import register_error_handlers

    register_error_handlers(flask_app)

    # Serve uploaded files (avatars) in dev
    _register_uploads(flask_app)

    # Register CLI commands
    _register_cli(flask_app)

    return flask_app


def _register_uploads(flask_app):
    """Serve uploaded files in development."""
    from flask import send_from_directory

    @flask_app.route("/uploads/avatars/<filename>")
    def serve_avatar(filename):
        upload_dir = os.path.join(flask_app.config.get("UPLOAD_FOLDER", "uploads"), "avatars")
        return send_from_directory(upload_dir, filename)


def _register_cli(flask_app):
    """Register custom Flask CLI commands."""

    @flask_app.cli.command("seed")
    def seed_command():
        """Seed the database with default data."""
        from scripts.seed import run_seed

        run_seed()
