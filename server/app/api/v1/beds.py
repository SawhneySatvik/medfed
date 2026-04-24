"""Bed management routes — ward board, admit/discharge/transfer."""

from flask import g, request
from flask.views import MethodView
from flask_smorest import Blueprint

from app.middleware.auth import inject_user_context, role_required
from app.schemas.bed import (
    BedAdmitSchema,
    BedCreateSchema,
    BedListSchema,
    BedSchema,
    BedSummarySchema,
    BedTransferSchema,
)
from app.schemas.common import PaginationQuerySchema
from app.services import bed_service

blp = Blueprint("beds", __name__, description="Bed and ward management")


@blp.route("/")
class BedList(MethodView):
    @role_required("admin", "doctor")
    @blp.arguments(PaginationQuerySchema, location="query")
    @blp.response(200, BedListSchema)
    def get(self, args):
        """List beds."""
        return bed_service.list_beds(
            g.hospital_id,
            ward_name=request.args.get("ward_name"),
            status=request.args.get("status"),
            page=args.get("page", 1),
            per_page=args.get("per_page", 50),
        )

    @role_required("admin")
    @blp.arguments(BedCreateSchema)
    @blp.response(201, BedSchema)
    def post(self, data):
        """Create a bed record."""
        return bed_service.create_bed(data, g.hospital_id)


@blp.route("/summary")
class BedSummary(MethodView):
    @role_required("admin", "doctor")
    @blp.response(200, BedSummarySchema)
    def get(self):
        """Per-ward bed availability summary."""
        return bed_service.get_bed_summary(g.hospital_id)


@blp.route("/<int:bed_id>/admit")
class BedAdmit(MethodView):
    @role_required("admin")
    @blp.arguments(BedAdmitSchema)
    @blp.response(200, BedSchema)
    def post(self, data, bed_id):
        """Admit a patient to a bed."""
        return bed_service.admit_patient(
            bed_id, data, g.hospital_id, g.current_user_id
        )


@blp.route("/<int:bed_id>/discharge")
class BedDischarge(MethodView):
    @role_required("admin")
    @blp.response(200, BedSchema)
    def post(self, bed_id):
        """Discharge patient from a bed."""
        return bed_service.discharge_patient(bed_id, g.hospital_id)


@blp.route("/<int:bed_id>/transfer")
class BedTransfer(MethodView):
    @role_required("admin")
    @blp.arguments(BedTransferSchema)
    @blp.response(200, BedSchema)
    def post(self, data, bed_id):
        """Transfer patient to a different bed."""
        return bed_service.transfer_patient(
            bed_id, data["target_bed_id"], g.hospital_id
        )
