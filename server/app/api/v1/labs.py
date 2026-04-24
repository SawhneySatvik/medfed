"""Lab order routes."""

from flask import g, request
from flask.views import MethodView
from flask_smorest import Blueprint

from app.middleware.auth import inject_user_context, role_required
from app.models.doctor import Doctor
from app.schemas.common import PaginationQuerySchema
from app.schemas.lab_order import (
    LabOrderCreateSchema,
    LabOrderListSchema,
    LabOrderResultSchema,
    LabOrderSchema,
    LabOrderStatusUpdateSchema,
)
from app.services import lab_service

blp = Blueprint("labs", __name__, description="Lab order management")


@blp.route("/")
class LabOrderList(MethodView):
    @role_required("doctor")
    @blp.arguments(LabOrderCreateSchema)
    @blp.response(201, LabOrderSchema)
    def post(self, data):
        """Order a lab test."""
        doctor = Doctor.query.filter_by(
            user_id=g.current_user_id, hospital_id=g.hospital_id
        ).first_or_404(description="Doctor profile not found")
        return lab_service.create_lab_order(data, g.hospital_id, doctor.id)

    @role_required("admin")
    @blp.arguments(PaginationQuerySchema, location="query")
    @blp.response(200, LabOrderListSchema)
    def get(self, args):
        """List all lab orders."""
        status = request.args.get("status")
        return lab_service.list_lab_orders(
            g.hospital_id, status=status,
            page=args.get("page", 1),
            per_page=args.get("per_page", 20),
        )


@blp.route("/<int:lab_order_id>")
class LabOrderDetail(MethodView):
    @inject_user_context()
    @blp.response(200, LabOrderSchema)
    def get(self, lab_order_id):
        """View lab order detail."""
        return lab_service.get_lab_order(lab_order_id, g.hospital_id)


@blp.route("/<int:lab_order_id>/status")
class LabOrderStatusUpdate(MethodView):
    @role_required("admin")
    @blp.arguments(LabOrderStatusUpdateSchema)
    @blp.response(200, LabOrderSchema)
    def put(self, data, lab_order_id):
        """Update lab order status."""
        return lab_service.update_lab_status(
            lab_order_id, data["status"], g.hospital_id
        )


@blp.route("/<int:lab_order_id>/results")
class LabOrderResults(MethodView):
    @role_required("admin")
    @blp.arguments(LabOrderResultSchema)
    @blp.response(200, LabOrderSchema)
    def put(self, data, lab_order_id):
        """Upload lab results."""
        return lab_service.upload_lab_results(
            lab_order_id, data, g.hospital_id
        )


@blp.route("/patient/<int:patient_id>")
class PatientLabOrders(MethodView):
    @inject_user_context()
    @blp.arguments(PaginationQuerySchema, location="query")
    @blp.response(200, LabOrderListSchema)
    def get(self, args, patient_id):
        """Get lab orders for a patient."""
        return lab_service.get_patient_lab_orders(
            patient_id, g.hospital_id,
            page=args.get("page", 1),
            per_page=args.get("per_page", 20),
        )
