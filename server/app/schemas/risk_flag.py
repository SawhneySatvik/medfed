"""Risk flag schemas — read-only output for the doctor patient detail page."""

from marshmallow import Schema, fields


class RiskFlagSchema(Schema):
    id = fields.Integer(dump_only=True)
    patient_id = fields.Integer()
    flag_type = fields.String()
    severity = fields.String()
    score = fields.Float()
    description = fields.String()
    model_version = fields.String()
    is_active = fields.Boolean()
    generated_at = fields.DateTime()


class RiskFlagListSchema(Schema):
    items = fields.List(fields.Nested(RiskFlagSchema))
