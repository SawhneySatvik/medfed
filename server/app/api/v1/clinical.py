"""Phase 3.5 — doctor-facing clinical AI endpoints.

All routes are JWT-protected (admin / doctor / super_admin via the
existing middleware) and tenant-scoped via ``g.hospital_id``. Drug-
interaction lookup is the only one that doesn't read a Consultation.
"""

from flask import g
from flask.views import MethodView
from flask_smorest import Blueprint, abort

from app.middleware.auth import role_required
from app.models.lab_order import LabOrder
from app.models.prescription import Prescription
from app.schemas.clinical import (
    DischargeSummaryRequestSchema,
    DischargeSummaryResponseSchema,
    DrugInteractionsRequestSchema,
    DrugInteractionsResponseSchema,
    IcdSuggestRequestSchema,
    IcdSuggestResponseSchema,
    SoapSummaryRequestSchema,
    SoapSummaryResponseSchema,
)
from app.services import clinical_ai_service, consultation_service
from app.services.gemini_service import GeminiError

blp = Blueprint(
    "clinical", __name__, description="Doctor-facing clinical AI"
)


def _gemini_or_502(call):
    try:
        return call()
    except GeminiError as exc:
        abort(502, message=f"AI service unavailable: {exc}")


@blp.route("/soap-summary")
class SoapSummary(MethodView):
    @role_required("doctor", "admin")
    @blp.arguments(SoapSummaryRequestSchema)
    @blp.response(200, SoapSummaryResponseSchema)
    def post(self, data):
        """Generate a structured 2-3 sentence SOAP summary."""
        consultation = consultation_service.get_consultation(
            data["consultation_id"], g.hospital_id
        )
        return _gemini_or_502(
            lambda: clinical_ai_service.summarise_soap(consultation)
        )


@blp.route("/icd10-suggest")
class IcdSuggest(MethodView):
    @role_required("doctor", "admin")
    @blp.arguments(IcdSuggestRequestSchema)
    @blp.response(200, IcdSuggestResponseSchema)
    def post(self, data):
        """Suggest top-3 ICD-10 codes for a free-text diagnosis."""
        return _gemini_or_502(
            lambda: clinical_ai_service.suggest_icd10(data["diagnosis_text"])
        )


@blp.route("/discharge-summary")
class DischargeSummary(MethodView):
    @role_required("doctor", "admin")
    @blp.arguments(DischargeSummaryRequestSchema)
    @blp.response(200, DischargeSummaryResponseSchema)
    def post(self, data):
        """Generate a structured discharge summary using consultation +
        prescriptions + lab orders as context."""
        consultation = consultation_service.get_consultation(
            data["consultation_id"], g.hospital_id
        )
        prescriptions = (
            Prescription.query.filter_by(
                consultation_id=consultation.id, hospital_id=g.hospital_id
            ).all()
        )
        lab_orders = (
            LabOrder.query.filter_by(
                consultation_id=consultation.id, hospital_id=g.hospital_id
            ).all()
        )
        return _gemini_or_502(
            lambda: clinical_ai_service.generate_discharge_summary(
                consultation,
                prescriptions=prescriptions,
                lab_orders=lab_orders,
            )
        )


@blp.route("/drug-interactions")
class DrugInteractions(MethodView):
    @role_required("doctor", "admin")
    @blp.arguments(DrugInteractionsRequestSchema)
    @blp.response(200, DrugInteractionsResponseSchema)
    def post(self, data):
        """Look up pairwise drug interactions in the curated rules table.

        Implementation lives in :mod:`app.services.drug_interaction_service`
        (Phase 3.5B).
        """
        from app.services import drug_interaction_service

        return drug_interaction_service.check_interactions(data["drug_names"])
