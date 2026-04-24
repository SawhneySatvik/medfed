"""Config routes — feature flags for frontend."""

from flask import current_app
from flask.views import MethodView
from flask_smorest import Blueprint

blp = Blueprint("config", __name__, description="Configuration")


@blp.route("/features")
class FeatureFlags(MethodView):
    def get(self):
        """Get active feature flags (no auth required)."""
        return current_app.config.get("FEATURE_FLAGS", {})
