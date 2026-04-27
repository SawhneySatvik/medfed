"""Patient routes — registration, search, CRUD."""

from flask import g
from flask.views import MethodView
from flask_smorest import Blueprint, abort

from app.middleware.auth import inject_user_context, role_required
from app.schemas.patient import (
    PatientCreateSchema,
    PatientListSchema,
    PatientSchema,
    PatientSearchSchema,
    PatientUpdateSchema,
)
from app.services import patient_service

blp = Blueprint("patients", __name__, description="Patient management")


@blp.route("/")
class PatientList(MethodView):
    @role_required("admin", "doctor")
    @blp.arguments(PatientSearchSchema, location="query")
    @blp.response(200, PatientListSchema)
    def get(self, args):
        """List patients (paginated, searchable)."""
        return patient_service.search_patients(
            hospital_id=g.hospital_id,
            q=args.get("q"),
            page=args.get("page", 1),
            per_page=args.get("per_page", 20),
        )

    @role_required("admin", "doctor")
    @blp.arguments(PatientCreateSchema)
    @blp.response(201, PatientSchema)
    def post(self, data):
        """Register a new patient."""
        return patient_service.create_patient(data, g.hospital_id)


@blp.route("/me")
class PatientMe(MethodView):
    @role_required("patient")
    @blp.response(200, PatientSchema)
    def get(self):
        """Get own patient record (for logged-in patient users)."""
        return patient_service.get_patient_by_user(
            g.current_user_id, g.hospital_id
        )


@blp.route("/<int:patient_id>")
class PatientDetail(MethodView):
    @inject_user_context()
    @blp.response(200, PatientSchema)
    def get(self, patient_id):
        """Get patient detail."""
        patient = patient_service.get_patient(patient_id, g.hospital_id)
        # Patients can only view their own record
        if g.current_role == "patient" and patient.user_id != g.current_user_id:
            abort(403, message="You can only view your own record")
        return patient

    @role_required("admin", "doctor")
    @blp.arguments(PatientUpdateSchema)
    @blp.response(200, PatientSchema)
    def put(self, data, patient_id):
        """Update patient info."""
        return patient_service.update_patient(patient_id, data, g.hospital_id)
