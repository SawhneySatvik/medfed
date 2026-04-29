"""Super admin FL routes — disease-tag vocabulary CRUD.

Cohort and training-job endpoints will be added in sub-phases 2B+/2D.
"""

from flask import g
from flask.views import MethodView
from flask_smorest import Blueprint

from flask import g

from app.middleware.auth import inject_user_context, role_required
from app.schemas.cohort import CohortBreakdownSchema
from app.schemas.disease_tag import (
    DiseaseTagCreateSchema,
    DiseaseTagListSchema,
    DiseaseTagQuerySchema,
    DiseaseTagSchema,
    DiseaseTagUpdateSchema,
)
from app.schemas.training_job import (
    FLClientRoundListSchema,
    TrainingJobApplyResponseSchema,
    TrainingJobCreateSchema,
    TrainingJobListQuerySchema,
    TrainingJobListSchema,
    TrainingJobSchema,
)
from app.services import cohort_service, disease_tag_service, training_job_service

# Super admin scope — full CRUD
superadmin_fl_blp = Blueprint(
    "superadmin_fl", __name__, description="Super admin FL operations"
)

# Public scope — read-only listing for clinical roles (doctor/admin tag picker)
disease_tags_blp = Blueprint(
    "disease_tags", __name__, description="Disease tag vocabulary (read-only)"
)


# ------------------ Super admin: full vocabulary CRUD ------------------ #


@superadmin_fl_blp.route("/disease-tags")
class DiseaseTagList(MethodView):
    @role_required("super_admin")
    @superadmin_fl_blp.arguments(DiseaseTagQuerySchema, location="query")
    @superadmin_fl_blp.response(200, DiseaseTagListSchema)
    def get(self, args):
        """List disease tags with filters (super admin)."""
        return disease_tag_service.list_disease_tags(
            q=args.get("q"),
            category=args.get("category"),
            is_active=args.get("is_active"),
            page=args.get("page", 1),
            per_page=args.get("per_page", 50),
        )

    @role_required("super_admin")
    @superadmin_fl_blp.arguments(DiseaseTagCreateSchema)
    @superadmin_fl_blp.response(201, DiseaseTagSchema)
    def post(self, data):
        """Create a new disease tag."""
        return disease_tag_service.create_disease_tag(
            data, created_by_user_id=g.current_user_id
        )


@superadmin_fl_blp.route("/disease-tags/<int:tag_id>/cohort")
class DiseaseTagCohort(MethodView):
    @role_required("super_admin")
    @superadmin_fl_blp.response(200, CohortBreakdownSchema)
    def get(self, tag_id):
        """Per-hospital patient counts for a disease tag (cohort breakdown)."""
        return cohort_service.get_cohort_breakdown(tag_id)


@superadmin_fl_blp.route("/disease-tags/<int:tag_id>")
class DiseaseTagDetail(MethodView):
    @role_required("super_admin")
    @superadmin_fl_blp.response(200, DiseaseTagSchema)
    def get(self, tag_id):
        """Get a disease tag (super admin)."""
        return disease_tag_service.get_disease_tag(tag_id)

    @role_required("super_admin")
    @superadmin_fl_blp.arguments(DiseaseTagUpdateSchema)
    @superadmin_fl_blp.response(200, DiseaseTagSchema)
    def put(self, data, tag_id):
        """Update a disease tag."""
        return disease_tag_service.update_disease_tag(tag_id, data)

    @role_required("super_admin")
    @superadmin_fl_blp.response(200, DiseaseTagSchema)
    def delete(self, tag_id):
        """Soft-delete (sets is_active=False)."""
        return disease_tag_service.soft_delete_disease_tag(tag_id)


# ------------------ Public: read-only listing for clinical roles ------------------ #


@disease_tags_blp.route("/")
class DiseaseTagPublicList(MethodView):
    @inject_user_context()
    @disease_tags_blp.arguments(DiseaseTagQuerySchema, location="query")
    @disease_tags_blp.response(200, DiseaseTagListSchema)
    def get(self, args):
        """Active tags for the doctor/admin tag-picker autocomplete."""
        # Public listing forces is_active=True regardless of caller args.
        return disease_tag_service.list_disease_tags(
            q=args.get("q"),
            category=args.get("category"),
            is_active=True,
            page=args.get("page", 1),
            per_page=args.get("per_page", 50),
        )


# ------------------ Super admin: training jobs (FL) ------------------ #


@superadmin_fl_blp.route("/training-jobs")
class TrainingJobList(MethodView):
    @role_required("super_admin")
    @superadmin_fl_blp.arguments(TrainingJobListQuerySchema, location="query")
    @superadmin_fl_blp.response(200, TrainingJobListSchema)
    def get(self, args):
        """List training jobs (paginated, filterable)."""
        return training_job_service.list_jobs(
            status=args.get("status"),
            disease_tag_id=args.get("disease_tag_id"),
            page=args.get("page", 1),
            per_page=args.get("per_page", 20),
        )

    @role_required("super_admin")
    @superadmin_fl_blp.arguments(TrainingJobCreateSchema)
    @superadmin_fl_blp.response(202, TrainingJobSchema)
    def post(self, data):
        """Create a training job and start it asynchronously (HTTP 202)."""
        job = training_job_service.create_job(data, triggered_by_user_id=g.current_user_id)
        training_job_service.start_job(job.id)
        return job


@superadmin_fl_blp.route("/training-jobs/<int:job_id>")
class TrainingJobDetail(MethodView):
    @role_required("super_admin")
    @superadmin_fl_blp.response(200, TrainingJobSchema)
    def get(self, job_id):
        """Full job detail incl. metrics + cohort snapshot."""
        return training_job_service.get_job(job_id)


@superadmin_fl_blp.route("/training-jobs/<int:job_id>/rounds")
class TrainingJobRounds(MethodView):
    @role_required("super_admin")
    @superadmin_fl_blp.response(200, FLClientRoundListSchema)
    def get(self, job_id):
        """Per-round per-client telemetry — drives the convergence chart."""
        return {"items": training_job_service.list_rounds(job_id)}


@superadmin_fl_blp.route("/training-jobs/<int:job_id>/cancel")
class TrainingJobCancel(MethodView):
    @role_required("super_admin")
    @superadmin_fl_blp.response(200, TrainingJobSchema)
    def post(self, job_id):
        """Signal the worker thread to stop after the current round."""
        return training_job_service.cancel_job(job_id)


@superadmin_fl_blp.route("/training-jobs/<int:job_id>/apply")
class TrainingJobApply(MethodView):
    @role_required("super_admin")
    @superadmin_fl_blp.response(200, TrainingJobApplyResponseSchema)
    def post(self, job_id):
        """Score the cohort with the trained model and write RiskFlag rows."""
        return training_job_service.apply_model(job_id)
