"""Cohort schemas — per-disease-tag breakdown across hospital tenants."""

from marshmallow import Schema, fields


class CohortHospitalRowSchema(Schema):
    hospital_id = fields.Integer()
    hospital_name = fields.String()
    patient_count = fields.Integer()
    eligible = fields.Boolean()


class CohortBreakdownSchema(Schema):
    disease_tag_id = fields.Integer()
    disease_tag_slug = fields.String()
    disease_tag_display_name = fields.String()
    total_patients = fields.Integer()
    hospitals_with_data = fields.Integer()
    eligible_hospitals = fields.Integer()
    eligible_for_training = fields.Boolean()
    min_patients_per_hospital = fields.Integer()
    by_hospital = fields.List(fields.Nested(CohortHospitalRowSchema))
