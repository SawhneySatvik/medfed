"""Schemas for the doctor-facing clinical AI endpoints."""

from marshmallow import Schema, fields, validate


# ── SOAP summary ────────────────────────────────────────────────────


class SoapSummaryRequestSchema(Schema):
    consultation_id = fields.Integer(required=True)


class SoapSummaryResponseSchema(Schema):
    summary = fields.String()
    key_findings = fields.List(fields.String())
    differential_diagnoses = fields.List(fields.String())


# ── ICD-10 suggestion ───────────────────────────────────────────────


class IcdSuggestRequestSchema(Schema):
    diagnosis_text = fields.String(
        required=True, validate=validate.Length(min=2, max=500)
    )


class IcdSuggestionItemSchema(Schema):
    code = fields.String()
    description = fields.String()
    confidence = fields.Float()


class IcdSuggestResponseSchema(Schema):
    suggestions = fields.List(fields.Nested(IcdSuggestionItemSchema))
    notes = fields.String()


# ── Discharge summary ───────────────────────────────────────────────


class DischargeSummaryRequestSchema(Schema):
    consultation_id = fields.Integer(required=True)


class DischargeSummaryResponseSchema(Schema):
    summary = fields.String()
    medications_at_discharge = fields.List(fields.String())
    follow_up_instructions = fields.List(fields.String())
    red_flags = fields.List(fields.String())


# ── Drug interactions (Phase 3.5B) ──────────────────────────────────


class DrugInteractionsRequestSchema(Schema):
    drug_names = fields.List(
        fields.String(validate=validate.Length(min=1, max=120)),
        required=True,
        validate=validate.Length(min=1, max=20),
    )


class DrugInteractionItemSchema(Schema):
    drug_a = fields.String()
    drug_b = fields.String()
    severity = fields.String()
    description = fields.String()
    references_url = fields.String()


class DrugInteractionsResponseSchema(Schema):
    items = fields.List(fields.Nested(DrugInteractionItemSchema))
    unmatched_drugs = fields.List(fields.String())
