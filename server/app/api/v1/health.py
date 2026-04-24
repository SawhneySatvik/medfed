"""Health check endpoint."""

from flask import current_app
from flask.views import MethodView
from flask_smorest import Blueprint

blp = Blueprint("health", __name__, description="Health check")


@blp.route("/health")
class HealthCheck(MethodView):
    def get(self):
        """Check API and database health."""
        from app.extensions import db

        # Verify database connectivity
        db_status = "ok"
        try:
            db.session.execute(db.text("SELECT 1"))
        except Exception:
            db_status = "error"

        return {
            "status": "healthy" if db_status == "ok" else "degraded",
            "environment": current_app.config.get("ENVIRONMENT", "dev"),
            "database": db_status,
        }
