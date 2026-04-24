"""Consultation schemas."""

from marshmallow import Schema, fields


class ConsultationCreateSchema(Schema):
    appointment_id = fields.Integer(required=True)
    subjective = fields.String(required=False)
    objective = fields.String(required=False)
    assessment = fields.String(required=False)
    plan = fields.String(required=False)
    vitals = fields.Dict(required=False, load_default={})
    diagnosis = fields.String(required=False)
    icd10_codes = fields.List(fields.Dict(), required=False, load_default=[])


class ConsultationUpdateSchema(Schema):
    subjective = fields.String()
    objective = fields.String()
    assessment = fields.String()
    plan = fields.String()
    vitals = fields.Dict()
    diagnosis = fields.String()
    icd10_codes = fields.List(fields.Dict())
    follow_up_date = fields.Date()
    notes = fields.String()


class ConsultationSchema(Schema):
    id = fields.Integer(dump_only=True)
    appointment_id = fields.Integer()
    patient_id = fields.Integer()
    doctor_id = fields.Integer()
    hospital_id = fields.Integer()
    subjective = fields.String()
    objective = fields.String()
    assessment = fields.String()
    plan = fields.String()
    diagnosis = fields.String()
    icd10_codes = fields.List(fields.Dict())
    vitals = fields.Dict()
    follow_up_date = fields.Date()
    notes = fields.String()
    status = fields.String()
    created_at = fields.DateTime()


class ConsultationListSchema(Schema):
    items = fields.List(fields.Nested(ConsultationSchema))
    total = fields.Integer()
    page = fields.Integer()
    per_page = fields.Integer()
    pages = fields.Integer()
