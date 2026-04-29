"""PatientTag schemas — doctor-applied disease tags on patients."""

from marshmallow import Schema, fields, validate


class TagPatientSchema(Schema):
    disease_tag_id = fields.Integer(required=True)
    confidence = fields.String(
        required=False,
        validate=validate.OneOf(["suspected", "confirmed"]),
        load_default="confirmed",
    )
    notes = fields.String(required=False, load_default=None)


class PatientTagSchema(Schema):
    id = fields.Integer(dump_only=True)
    patient_id = fields.Integer()
    disease_tag_id = fields.Integer()
    tagged_by_doctor_id = fields.Integer()
    confidence = fields.String()
    notes = fields.String()
    tagged_at = fields.DateTime()
    removed_at = fields.DateTime()
    is_active = fields.Boolean()
    hospital_id = fields.Integer()
    # Enrichment for UI — populated by service when listing
    tag_slug = fields.String(dump_only=True)
    tag_display_name = fields.String(dump_only=True)
    tag_category = fields.String(dump_only=True)


class PatientTagListSchema(Schema):
    items = fields.List(fields.Nested(PatientTagSchema))
