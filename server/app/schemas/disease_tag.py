"""DiseaseTag schemas — global vocabulary managed by super_admin."""

from marshmallow import Schema, fields, validate


class DiseaseTagCreateSchema(Schema):
    slug = fields.String(
        required=True,
        validate=[
            validate.Length(min=2, max=64),
            validate.Regexp(
                r"^[a-z0-9_]+$",
                error="slug must be lowercase letters, digits, and underscores only",
            ),
        ],
    )
    display_name = fields.String(required=True, validate=validate.Length(min=1, max=120))
    description = fields.String(required=False, load_default=None)
    category = fields.String(required=False, validate=validate.Length(max=40), load_default=None)
    icd10_hint = fields.String(required=False, validate=validate.Length(max=20), load_default=None)


class DiseaseTagUpdateSchema(Schema):
    display_name = fields.String(validate=validate.Length(min=1, max=120))
    description = fields.String()
    category = fields.String(validate=validate.Length(max=40))
    icd10_hint = fields.String(validate=validate.Length(max=20))
    is_active = fields.Boolean()


class DiseaseTagSchema(Schema):
    id = fields.Integer(dump_only=True)
    slug = fields.String()
    display_name = fields.String()
    description = fields.String()
    category = fields.String()
    icd10_hint = fields.String()
    is_active = fields.Boolean()
    created_by_user_id = fields.Integer()
    created_at = fields.DateTime()
    updated_at = fields.DateTime()
    # Optional enrichment populated by service for super-admin views
    patient_count = fields.Integer(dump_only=True)


class DiseaseTagListSchema(Schema):
    items = fields.List(fields.Nested(DiseaseTagSchema))
    total = fields.Integer()
    page = fields.Integer()
    per_page = fields.Integer()
    pages = fields.Integer()


class DiseaseTagQuerySchema(Schema):
    q = fields.String(required=False)
    category = fields.String(required=False)
    is_active = fields.Boolean(required=False)
    page = fields.Integer(load_default=1, validate=validate.Range(min=1))
    per_page = fields.Integer(load_default=50, validate=validate.Range(min=1, max=200))
