"""
MedFlow HMS — Flask Application Factory
"""

import os

import click
from flask import Flask

from app.config import config_map
from app.extensions import api as smorest_api
from app.extensions import bcrypt, cors, db, jwt, limiter, ma, migrate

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
    limiter.init_app(flask_app)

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

    @flask_app.cli.command("reset-fl")
    def reset_fl_command():
        """Wipe FL state (training jobs + rounds + risk flags + model files).

        Useful between demo runs. Leaves disease_tags + patient_tags + the
        synthetic payloads on patients intact — those are the *inputs* to
        the FL pipeline, not its outputs.
        """
        from pathlib import Path

        from app.models.fl_client_round import FLClientRound
        from app.models.risk_flag import RiskFlag
        from app.models.training_job import TrainingJob

        n_rounds = FLClientRound.query.delete()
        n_jobs = TrainingJob.query.delete()
        n_flags = RiskFlag.query.delete()
        db.session.commit()

        model_dir = Path(flask_app.instance_path) / "fl_models"
        n_files = 0
        if model_dir.exists():
            for path in model_dir.glob("*.pt"):
                path.unlink()
                n_files += 1
        # Older runs wrote into ./instance/fl_models (relative to cwd).
        legacy = Path("instance") / "fl_models"
        if legacy.exists() and legacy.resolve() != model_dir.resolve():
            for path in legacy.glob("*.pt"):
                path.unlink()
                n_files += 1

        print(
            f"Reset FL: {n_jobs} jobs, {n_rounds} round rows, "
            f"{n_flags} risk flags, {n_files} model files removed."
        )

    @flask_app.cli.command("cleanup-triage")
    @click.option(
        "--days",
        type=int,
        default=30,
        show_default=True,
        help="Delete triage_conversations rows older than this many days.",
    )
    def cleanup_triage_command(days):
        """TTL sweep for the triage_conversations table.

        Phase 3 stores anonymous chat audit rows for analytics. Run this
        periodically (cron, or on a schedule via Cloud Run jobs) to keep
        the table bounded.
        """
        from datetime import datetime, timedelta, timezone

        from app.models.triage_conversation import TriageConversation

        cutoff = datetime.now(timezone.utc) - timedelta(days=days)
        deleted = TriageConversation.query.filter(
            TriageConversation.occurred_at < cutoff
        ).delete()
        db.session.commit()
        print(
            f"cleanup-triage: removed {deleted} rows older than {days} days "
            f"(cutoff: {cutoff.isoformat()})."
        )
