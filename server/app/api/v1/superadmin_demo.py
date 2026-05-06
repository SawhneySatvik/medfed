"""Super-admin FL Demo endpoints — Phase 3.6 (Pima Indians Diabetes).

All endpoints require the `super_admin` role. Tenant scope is **not**
applied: the demo is global by design (no patient data, just the public
Pima fixture).
"""

from flask import g
from flask.views import MethodView
from flask_smorest import Blueprint

from app.middleware.auth import role_required
from app.schemas.demo_fl import (
    DemoBaselineSchema,
    DemoDatasetSchema,
    DemoRunCreateSchema,
    DemoRunListSchema,
    DemoRunRoundListSchema,
    DemoRunSchema,
)
from app.services import demo_fl_service

blp = Blueprint(
    "superadmin_demo",
    __name__,
    description="Super-admin FL Demo (Pima Diabetes) — Phase 3.6",
)


@blp.route("/diabetes/dataset")
class DiabetesDataset(MethodView):
    @role_required("super_admin")
    @blp.response(200, DemoDatasetSchema)
    def get(self):
        """Partition layout, label distribution, feature names."""
        return demo_fl_service.get_dataset_summary()


@blp.route("/diabetes/baseline")
class DiabetesBaseline(MethodView):
    @role_required("super_admin")
    @blp.response(200, DemoBaselineSchema)
    def get(self):
        """Centralised reference run (cached per process)."""
        return demo_fl_service.get_centralised_baseline()


@blp.route("/diabetes/runs")
class DiabetesRuns(MethodView):
    @role_required("super_admin")
    @blp.response(200, DemoRunListSchema)
    def get(self):
        """Last 10 demo runs (most recent first)."""
        return demo_fl_service.list_runs(limit=10)

    @role_required("super_admin")
    @blp.arguments(DemoRunCreateSchema)
    @blp.response(202, DemoRunSchema)
    def post(self, data):
        """Start a new federated demo run."""
        return demo_fl_service.create_run(
            data, triggered_by_user_id=getattr(g, "current_user_id", None)
        )


@blp.route("/diabetes/runs/<int:run_id>")
class DiabetesRunDetail(MethodView):
    @role_required("super_admin")
    @blp.response(200, DemoRunSchema)
    def get(self, run_id):
        """Full run state — final_metrics populated once status='completed'."""
        return demo_fl_service.get_run(run_id)


@blp.route("/diabetes/runs/<int:run_id>/rounds")
class DiabetesRunRounds(MethodView):
    @role_required("super_admin")
    @blp.response(200, DemoRunRoundListSchema)
    def get(self, run_id):
        """Per-round telemetry (per-client + per-round global)."""
        return {"items": demo_fl_service.list_rounds(run_id)}


@blp.route("/diabetes/runs/<int:run_id>/cancel")
class DiabetesRunCancel(MethodView):
    @role_required("super_admin")
    @blp.response(200, DemoRunSchema)
    def post(self, run_id):
        """Cancel an active run cleanly."""
        return demo_fl_service.cancel_run(run_id)
