"""Consultation routes — SOAP notes."""

from flask import g
from flask.views import MethodView
from flask_smorest import Blueprint

from app.middleware.auth import inject_user_context, role_required
from app.models.doctor import Doctor
from app.schemas.common import PaginationQuerySchema
from app.schemas.consultation import (
    ConsultationCreateSchema,
    ConsultationListSchema,
    ConsultationSchema,
    ConsultationUpdateSchema,
)
from app.services import consultation_service

blp = Blueprint("consultations", __name__, description="Consultations / SOAP notes")


@blp.route("/")
class ConsultationCreate(MethodView):
    @role_required("doctor")
    @blp.arguments(ConsultationCreateSchema)
    @blp.response(201, ConsultationSchema)
    def post(self, data):
        """Start a consultation."""
        doctor = Doctor.query.filter_by(
            user_id=g.current_user_id, hospital_id=g.hospital_id
        ).first_or_404(description="Doctor profile not found")
        return consultation_service.create_consultation(
            data, g.hospital_id, doctor.id
        )


@blp.route("/<int:consultation_id>")
class ConsultationDetail(MethodView):
    @inject_user_context()
    @blp.response(200, ConsultationSchema)
    def get(self, consultation_id):
        """View consultation."""
        return consultation_service.get_consultation(consultation_id, g.hospital_id)

    @role_required("doctor")
    @blp.arguments(ConsultationUpdateSchema)
    @blp.response(200, ConsultationSchema)
    def put(self, data, consultation_id):
        """Update SOAP notes, vitals, diagnosis."""
        return consultation_service.update_consultation(
            consultation_id, data, g.hospital_id
        )


@blp.route("/<int:consultation_id>/complete")
class ConsultationComplete(MethodView):
    @role_required("doctor")
    @blp.response(200, ConsultationSchema)
    def post(self, consultation_id):
        """Mark consultation as completed."""
        return consultation_service.complete_consultation(
            consultation_id, g.hospital_id
        )


@blp.route("/patient/<int:patient_id>")
class PatientConsultations(MethodView):
    @inject_user_context()
    @blp.arguments(PaginationQuerySchema, location="query")
    @blp.response(200, ConsultationListSchema)
    def get(self, args, patient_id):
        """Get consultation history for a patient."""
        return consultation_service.get_patient_consultations(
            patient_id, g.hospital_id,
            page=args.get("page", 1),
            per_page=args.get("per_page", 20),
        )
