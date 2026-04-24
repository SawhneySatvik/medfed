"""Invoice/billing schemas."""

from marshmallow import Schema, fields, validate


class InvoiceCreateSchema(Schema):
    patient_id = fields.Integer(required=True)
    appointment_id = fields.Integer(required=False)
    line_items = fields.List(fields.Dict(), required=True)
    subtotal = fields.Float(required=True)
    discount = fields.Float(load_default=0.0)
    total = fields.Float(required=True)
    notes = fields.String(required=False)


class InvoicePaymentSchema(Schema):
    amount = fields.Float(required=True, validate=validate.Range(min=0.01))
    payment_method = fields.String(
        required=True,
        validate=validate.OneOf(["cash", "upi", "card"]),
    )


class InvoiceSchema(Schema):
    id = fields.Integer(dump_only=True)
    invoice_number = fields.String()
    patient_id = fields.Integer()
    appointment_id = fields.Integer()
    hospital_id = fields.Integer()
    line_items = fields.List(fields.Dict())
    subtotal = fields.Float()
    discount = fields.Float()
    total = fields.Float()
    paid_amount = fields.Float()
    status = fields.String()
    payment_method = fields.String()
    paid_at = fields.DateTime()
    notes = fields.String()
    created_at = fields.DateTime()


class InvoiceListSchema(Schema):
    items = fields.List(fields.Nested(InvoiceSchema))
    total = fields.Integer()
    page = fields.Integer()
    per_page = fields.Integer()
    pages = fields.Integer()
