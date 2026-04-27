"""Super admin routes — hospital management + cross-hospital dashboard."""

from flask.views import MethodView
from flask_smorest import Blueprint

from app.middleware.auth import role_required
from app.schemas.common import PaginationQuerySchema
from app.schemas.superadmin import (
    HospitalCreateSchema,
    HospitalListSchema,
    HospitalSchema,
    HospitalUpdateSchema,
    SuperAdminDashboardSchema,
)
from app.services import superadmin_service

blp = Blueprint("superadmin", __name__, description="Super admin operations")


@blp.route("/hospitals")
class HospitalList(MethodView):
    @role_required("super_admin")
    @blp.arguments(PaginationQuerySchema, location="query")
    @blp.response(200, HospitalListSchema)
    def get(self, args):
        """List all hospitals."""
        return superadmin_service.list_hospitals(
            page=args.get("page", 1),
            per_page=args.get("per_page", 20),
        )

    @role_required("super_admin")
    @blp.arguments(HospitalCreateSchema)
    @blp.response(201, HospitalSchema)
    def post(self, data):
        """Create a new hospital."""
        return superadmin_service.create_hospital(data)


@blp.route("/hospitals/<int:hospital_id>")
class HospitalDetail(MethodView):
    @role_required("super_admin")
    @blp.response(200, HospitalSchema)
    def get(self, hospital_id):
        """Get hospital detail with stats."""
        return superadmin_service.get_hospital(hospital_id)

    @role_required("super_admin")
    @blp.arguments(HospitalUpdateSchema)
    @blp.response(200, HospitalSchema)
    def put(self, data, hospital_id):
        """Update hospital info."""
        return superadmin_service.update_hospital(hospital_id, data)


@blp.route("/dashboard")
class SuperAdminDashboard(MethodView):
    @role_required("super_admin")
    @blp.response(200, SuperAdminDashboardSchema)
    def get(self):
        """Cross-hospital aggregate KPIs."""
        return superadmin_service.get_cross_hospital_stats()
