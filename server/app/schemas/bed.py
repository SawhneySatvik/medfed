"""Bed and admission schemas."""

from marshmallow import Schema, fields, validate


class BedCreateSchema(Schema):
    ward_name = fields.String(required=True, validate=validate.Length(min=1, max=100))
    bed_number = fields.String(required=True, validate=validate.Length(min=1, max=20))
    bed_type = fields.String(
        load_default="general",
        validate=validate.OneOf(["general", "semi_private", "private", "icu"]),
    )


class BedAdmitSchema(Schema):
    patient_id = fields.Integer(required=True)
    doctor_id = fields.Integer(required=True)
    diagnosis = fields.String(required=False)


class BedTransferSchema(Schema):
    target_bed_id = fields.Integer(required=True)


class BedSchema(Schema):
    id = fields.Integer(dump_only=True)
    ward_name = fields.String()
    bed_number = fields.String()
    bed_type = fields.String()
    status = fields.String()
    current_patient_id = fields.Integer()
    hospital_id = fields.Integer()
    created_at = fields.DateTime()


class BedListSchema(Schema):
    items = fields.List(fields.Nested(BedSchema))
    total = fields.Integer()
    page = fields.Integer()
    per_page = fields.Integer()
    pages = fields.Integer()


class BedSummaryItemSchema(Schema):
    ward_name = fields.String()
    total = fields.Integer()
    available = fields.Integer()
    occupied = fields.Integer()


class BedSummarySchema(Schema):
    wards = fields.List(fields.Nested(BedSummaryItemSchema))
