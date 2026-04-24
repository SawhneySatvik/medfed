"""Prescription routes."""

from flask import g
from flask.views import MethodView
from flask_smorest import Blueprint

from app.middleware.auth import inject_user_context, role_required
from app.models.doctor import Doctor
from app.schemas.common import PaginationQuerySchema
from app.schemas.prescription import (
    PrescriptionCreateSchema,
    PrescriptionListSchema,
    PrescriptionSchema,
)
from app.services import prescription_service

blp = Blueprint("prescriptions", __name__, description="Prescription management")


@blp.route("/")
class PrescriptionCreate(MethodView):
    @role_required("doctor")
    @blp.arguments(PrescriptionCreateSchema)
    @blp.response(201, PrescriptionSchema)
    def post(self, data):
        """Create a prescription with items."""
        doctor = Doctor.query.filter_by(
            user_id=g.current_user_id, hospital_id=g.hospital_id
        ).first_or_404(description="Doctor profile not found")
        return prescription_service.create_prescription(
            data, g.hospital_id, doctor.id
        )


@blp.route("/<int:prescription_id>")
class PrescriptionDetail(MethodView):
    @inject_user_context()
    @blp.response(200, PrescriptionSchema)
    def get(self, prescription_id):
        """View prescription with items."""
        return prescription_service.get_prescription(
            prescription_id, g.hospital_id
        )


@blp.route("/<int:prescription_id>/dispense")
class PrescriptionDispense(MethodView):
    @role_required("admin")
    @blp.response(200, PrescriptionSchema)
    def put(self, prescription_id):
        """Mark prescription as dispensed."""
        return prescription_service.dispense_prescription(
            prescription_id, g.hospital_id
        )


@blp.route("/patient/<int:patient_id>")
class PatientPrescriptions(MethodView):
    @inject_user_context()
    @blp.arguments(PaginationQuerySchema, location="query")
    @blp.response(200, PrescriptionListSchema)
    def get(self, args, patient_id):
        """Get prescriptions for a patient."""
        return prescription_service.get_patient_prescriptions(
            patient_id, g.hospital_id,
            page=args.get("page", 1),
            per_page=args.get("per_page", 20),
        )
