"""Appointment schemas."""

from marshmallow import Schema, fields, validate


class AppointmentCreateSchema(Schema):
    patient_id = fields.Integer(required=True)
    doctor_id = fields.Integer(required=True)
    scheduled_date = fields.Date(required=True)
    slot_start = fields.Time(required=True)
    slot_end = fields.Time(required=True)
    appointment_type = fields.String(
        load_default="opd",
        validate=validate.OneOf(["opd", "follow_up", "emergency"]),
    )
    reason = fields.String(required=False)


class AppointmentUpdateStatusSchema(Schema):
    status = fields.String(
        required=True,
        validate=validate.OneOf([
            "scheduled", "checked_in", "in_progress",
            "completed", "cancelled", "no_show",
        ]),
    )


class AppointmentCancelSchema(Schema):
    reason = fields.String(required=False)


class AppointmentRescheduleSchema(Schema):
    scheduled_date = fields.Date(required=True)
    slot_start = fields.Time(required=True)
    slot_end = fields.Time(required=True)


class AppointmentSchema(Schema):
    id = fields.Integer(dump_only=True)
    patient_id = fields.Integer()
    doctor_id = fields.Integer()
    hospital_id = fields.Integer()
    scheduled_date = fields.Date()
    slot_start = fields.Time()
    slot_end = fields.Time()
    status = fields.String()
    appointment_type = fields.String()
    reason = fields.String()
    notes = fields.String()
    cancelled_at = fields.DateTime()
    cancellation_reason = fields.String()
    created_at = fields.DateTime()


class AppointmentListSchema(Schema):
    items = fields.List(fields.Nested(AppointmentSchema))
    total = fields.Integer()
    page = fields.Integer()
    per_page = fields.Integer()
    pages = fields.Integer()
