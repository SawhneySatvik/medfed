"""Triage schemas — request validation + response shapes for the public
chat endpoint."""

from marshmallow import Schema, fields, validate

URGENCY_VALUES = ("EMERGENCY", "URGENT", "ROUTINE")


class LanguageSchema(Schema):
    code = fields.String()
    name = fields.String()
    stt_locale = fields.String()


class LanguageListSchema(Schema):
    items = fields.List(fields.Nested(LanguageSchema))


class TriageMessageSchema(Schema):
    role = fields.String(
        required=True, validate=validate.OneOf(["user", "assistant"])
    )
    text = fields.String(required=True, validate=validate.Length(min=1, max=4000))


class TriageChatRequestSchema(Schema):
    session_id = fields.String(required=True, validate=validate.Length(min=8, max=64))
    language = fields.String(required=True, validate=validate.Length(min=2, max=10))
    message = fields.String(required=True, validate=validate.Length(min=1, max=4000))
    history = fields.List(
        fields.Nested(TriageMessageSchema),
        load_default=list,
        validate=validate.Length(max=20),
    )
    latitude = fields.Float(required=False, load_default=None)
    longitude = fields.Float(required=False, load_default=None)


class NearestFacilitiesRequestSchema(Schema):
    latitude = fields.Float(required=True, validate=validate.Range(min=-90, max=90))
    longitude = fields.Float(required=True, validate=validate.Range(min=-180, max=180))
    urgency = fields.String(
        required=False,
        validate=validate.OneOf(list(URGENCY_VALUES)),
        load_default="URGENT",
    )
    limit = fields.Integer(load_default=3, validate=validate.Range(min=1, max=10))


class NearestFacilityRowSchema(Schema):
    hospital_id = fields.Integer()
    name = fields.String()
    city = fields.String()
    distance_km = fields.Float()
    is_emergency_capable = fields.Boolean()
    specialties = fields.List(fields.String())
    maps_directions_url = fields.String()


class NearestFacilitiesResponseSchema(Schema):
    items = fields.List(fields.Nested(NearestFacilityRowSchema))
