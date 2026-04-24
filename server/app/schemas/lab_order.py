"""Lab order schemas."""

from marshmallow import Schema, fields, validate


class LabOrderCreateSchema(Schema):
    consultation_id = fields.Integer(required=True)
    test_name = fields.String(required=True, validate=validate.Length(min=1, max=255))


class LabOrderStatusUpdateSchema(Schema):
    status = fields.String(
        required=True,
        validate=validate.OneOf([
            "ordered", "sample_collected", "processing", "completed", "cancelled",
        ]),
    )


class LabOrderResultSchema(Schema):
    result = fields.Dict(required=True)
    critical_flag = fields.Boolean(load_default=False)


class LabOrderSchema(Schema):
    id = fields.Integer(dump_only=True)
    consultation_id = fields.Integer()
    patient_id = fields.Integer()
    doctor_id = fields.Integer()
    hospital_id = fields.Integer()
    test_name = fields.String()
    status = fields.String()
    result = fields.Dict()
    critical_flag = fields.Boolean()
    ordered_at = fields.DateTime()
    completed_at = fields.DateTime()
    created_at = fields.DateTime()


class LabOrderListSchema(Schema):
    items = fields.List(fields.Nested(LabOrderSchema))
    total = fields.Integer()
    page = fields.Integer()
    per_page = fields.Integer()
    pages = fields.Integer()
