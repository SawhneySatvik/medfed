"""Prescription schemas."""

from marshmallow import Schema, fields, validate


class PrescriptionItemSchema(Schema):
    id = fields.Integer(dump_only=True)
    drug_name = fields.String(required=True, validate=validate.Length(min=1, max=255))
    dosage = fields.String(required=False)
    frequency = fields.String(required=False)
    duration = fields.String(required=False)
    route = fields.String(required=False)
    instructions = fields.String(required=False)


class PrescriptionCreateSchema(Schema):
    consultation_id = fields.Integer(required=True)
    items = fields.List(fields.Nested(PrescriptionItemSchema), required=True)
    notes = fields.String(required=False)


class PrescriptionSchema(Schema):
    id = fields.Integer(dump_only=True)
    consultation_id = fields.Integer()
    patient_id = fields.Integer()
    doctor_id = fields.Integer()
    hospital_id = fields.Integer()
    status = fields.String()
    notes = fields.String()
    items = fields.List(fields.Nested(PrescriptionItemSchema))
    created_at = fields.DateTime()


class PrescriptionListSchema(Schema):
    items = fields.List(fields.Nested(PrescriptionSchema))
    total = fields.Integer()
    page = fields.Integer()
    per_page = fields.Integer()
    pages = fields.Integer()
