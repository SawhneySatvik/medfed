"""Auth schemas — login, register, user response."""

from marshmallow import Schema, fields, validate


class LoginSchema(Schema):
    email = fields.Email(required=True)
    password = fields.String(required=True, load_only=True)


class RegisterSchema(Schema):
    email = fields.Email(required=True)
    password = fields.String(
        required=True, load_only=True, validate=validate.Length(min=6)
    )
    first_name = fields.String(
        required=True, validate=validate.Length(min=1, max=100)
    )
    last_name = fields.String(
        required=True, validate=validate.Length(min=1, max=100)
    )
    role = fields.String(
        required=True,
        validate=validate.OneOf(["patient", "doctor", "admin"]),
    )


class UserSchema(Schema):
    id = fields.Integer(dump_only=True)
    email = fields.Email()
    first_name = fields.String()
    last_name = fields.String()
    role = fields.String()
    hospital_id = fields.Integer()
    is_active = fields.Boolean()
    avatar_url = fields.String()
    created_at = fields.DateTime()


class TokenSchema(Schema):
    access_token = fields.String()
    refresh_token = fields.String()
    token_type = fields.String(dump_default="bearer")


class AuthResponseSchema(Schema):
    user = fields.Nested(UserSchema)
    access_token = fields.String()
    refresh_token = fields.String()
    token_type = fields.String(dump_default="bearer")
