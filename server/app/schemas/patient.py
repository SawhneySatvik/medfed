"""Patient schemas."""

from marshmallow import Schema, fields, validate


class PatientCreateSchema(Schema):
    first_name = fields.String(required=True, validate=validate.Length(min=1, max=100))
    last_name = fields.String(required=True, validate=validate.Length(min=1, max=100))
    date_of_birth = fields.Date(required=False)
    gender = fields.String(
        required=False, validate=validate.OneOf(["male", "female", "other"])
    )
    blood_group = fields.String(
        required=False,
        validate=validate.OneOf(["A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-"]),
    )
    phone = fields.String(required=False, validate=validate.Length(max=20))
    email = fields.Email(required=False)
    address = fields.String(required=False)
    emergency_contact_name = fields.String(required=False)
    emergency_contact_phone = fields.String(required=False)
    allergies = fields.List(fields.String(), required=False, load_default=[])
    medical_history = fields.Dict(required=False, load_default={})


class PatientUpdateSchema(Schema):
    first_name = fields.String(validate=validate.Length(min=1, max=100))
    last_name = fields.String(validate=validate.Length(min=1, max=100))
    date_of_birth = fields.Date()
    gender = fields.String(validate=validate.OneOf(["male", "female", "other"]))
    blood_group = fields.String(
        validate=validate.OneOf(["A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-"])
    )
    phone = fields.String(validate=validate.Length(max=20))
    email = fields.Email()
    address = fields.String()
    emergency_contact_name = fields.String()
    emergency_contact_phone = fields.String()
    allergies = fields.List(fields.String())
    medical_history = fields.Dict()


class PatientSchema(Schema):
    id = fields.Integer(dump_only=True)
    uhid = fields.String()
    user_id = fields.Integer()
    first_name = fields.String()
    last_name = fields.String()
    date_of_birth = fields.Date()
    gender = fields.String()
    blood_group = fields.String()
    phone = fields.String()
    email = fields.Email()
    address = fields.String()
    emergency_contact_name = fields.String()
    emergency_contact_phone = fields.String()
    allergies = fields.List(fields.String())
    medical_history = fields.Dict()
    hospital_id = fields.Integer()
    is_active = fields.Boolean()
    created_at = fields.DateTime()


class PatientSearchSchema(Schema):
    q = fields.String(required=False)
    page = fields.Integer(load_default=1, validate=validate.Range(min=1))
    per_page = fields.Integer(load_default=20, validate=validate.Range(min=1, max=100))


class PatientListSchema(Schema):
    items = fields.List(fields.Nested(PatientSchema))
    total = fields.Integer()
    page = fields.Integer()
    per_page = fields.Integer()
    pages = fields.Integer()
