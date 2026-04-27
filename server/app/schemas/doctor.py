"""Doctor schemas."""

from marshmallow import Schema, fields, validate


class DoctorScheduleSchema(Schema):
    id = fields.Integer(dump_only=True)
    day_of_week = fields.Integer(required=True, validate=validate.Range(min=0, max=6))
    start_time = fields.Time(required=True)
    end_time = fields.Time(required=True)
    slot_duration_minutes = fields.Integer(load_default=30, validate=validate.Range(min=5, max=120))


class DoctorCreateSchema(Schema):
    user_id = fields.Integer(required=True)
    specialization = fields.String(required=False, validate=validate.Length(max=100))
    department = fields.String(required=False, validate=validate.Length(max=100))
    qualification = fields.String(required=False, validate=validate.Length(max=255))
    license_number = fields.String(required=False, validate=validate.Length(max=100))
    consultation_fee = fields.Float(load_default=0.0)
    accepting_new_patients = fields.Boolean(load_default=True)


class DoctorUpdateSchema(Schema):
    specialization = fields.String(validate=validate.Length(max=100))
    department = fields.String(validate=validate.Length(max=100))
    qualification = fields.String(validate=validate.Length(max=255))
    license_number = fields.String(validate=validate.Length(max=100))
    consultation_fee = fields.Float()
    is_available = fields.Boolean()
    accepting_new_patients = fields.Boolean()


class DoctorSchema(Schema):
    id = fields.Integer(dump_only=True)
    user_id = fields.Integer()
    specialization = fields.String()
    department = fields.String()
    qualification = fields.String()
    license_number = fields.String()
    consultation_fee = fields.Float()
    is_available = fields.Boolean()
    accepting_new_patients = fields.Boolean()
    hospital_id = fields.Integer()
    created_at = fields.DateTime()
    # Nested user info
    user_email = fields.Method("get_user_email")
    user_name = fields.Method("get_user_name")
    user_avatar = fields.Method("get_user_avatar")

    def get_user_email(self, obj):
        return obj.user.email if obj.user else None

    def get_user_name(self, obj):
        if obj.user:
            return f"{obj.user.first_name} {obj.user.last_name}"
        return None

    def get_user_avatar(self, obj):
        return obj.user.avatar_url if obj.user else None


class DoctorDetailSchema(DoctorSchema):
    schedules = fields.List(fields.Nested(DoctorScheduleSchema))


class DoctorListSchema(Schema):
    items = fields.List(fields.Nested(DoctorSchema))
    total = fields.Integer()
    page = fields.Integer()
    per_page = fields.Integer()
    pages = fields.Integer()


class SlotQuerySchema(Schema):
    date = fields.Date(required=True)


class SlotSchema(Schema):
    start = fields.String()
    end = fields.String()


class ScheduleUpdateSchema(Schema):
    schedules = fields.List(fields.Nested(DoctorScheduleSchema), required=True)
