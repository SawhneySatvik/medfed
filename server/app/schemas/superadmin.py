"""Super admin schemas — hospital CRUD, cross-hospital dashboard."""

from marshmallow import Schema, fields, validate


class HospitalCreateSchema(Schema):
    name = fields.String(required=True, validate=validate.Length(min=1, max=255))
    address = fields.String(required=False)
    city = fields.String(required=False, validate=validate.Length(max=100))
    state = fields.String(required=False, validate=validate.Length(max=100))
    phone = fields.String(required=False, validate=validate.Length(max=20))
    license_number = fields.String(required=False, validate=validate.Length(max=100))


class HospitalUpdateSchema(Schema):
    name = fields.String(validate=validate.Length(min=1, max=255))
    address = fields.String()
    city = fields.String(validate=validate.Length(max=100))
    state = fields.String(validate=validate.Length(max=100))
    phone = fields.String(validate=validate.Length(max=20))
    license_number = fields.String(validate=validate.Length(max=100))
    is_active = fields.Boolean()


class HospitalSchema(Schema):
    id = fields.Integer(dump_only=True)
    name = fields.String()
    address = fields.String()
    city = fields.String()
    state = fields.String()
    phone = fields.String()
    license_number = fields.String()
    is_active = fields.Boolean()
    created_at = fields.DateTime()
    # Stats (populated by service)
    patient_count = fields.Integer(dump_only=True)
    doctor_count = fields.Integer(dump_only=True)
    user_count = fields.Integer(dump_only=True)


class HospitalListSchema(Schema):
    items = fields.List(fields.Nested(HospitalSchema))
    total = fields.Integer()
    page = fields.Integer()
    per_page = fields.Integer()
    pages = fields.Integer()


class SuperAdminDashboardSchema(Schema):
    total_hospitals = fields.Integer()
    total_patients = fields.Integer()
    total_doctors = fields.Integer()
    total_users = fields.Integer()
    total_revenue = fields.Float()
