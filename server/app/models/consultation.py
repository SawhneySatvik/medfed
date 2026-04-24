"""Consultation model — SOAP notes and clinical data."""

import sqlalchemy as sa

from app.extensions import db
from app.models.base import AuditMixin, TenantMixin, TimestampMixin


class Consultation(db.Model, TenantMixin, TimestampMixin, AuditMixin):
    __tablename__ = "consultations"

    id = sa.Column(sa.Integer, primary_key=True)
    appointment_id = sa.Column(
        sa.Integer,
        sa.ForeignKey("appointments.id"),
        unique=True,
        nullable=False,
        index=True,
    )
    patient_id = sa.Column(
        sa.Integer, sa.ForeignKey("patients.id"), nullable=False
    )
    doctor_id = sa.Column(
        sa.Integer, sa.ForeignKey("doctors.id"), nullable=False
    )

    # SOAP fields — independently editable
    subjective = sa.Column(sa.Text, nullable=True)
    objective = sa.Column(sa.Text, nullable=True)
    assessment = sa.Column(sa.Text, nullable=True)
    plan = sa.Column(sa.Text, nullable=True)

    diagnosis = sa.Column(sa.String(500), nullable=True)
    icd10_codes = sa.Column(sa.JSON, default=list)
    vitals = sa.Column(sa.JSON, default=dict)
    follow_up_date = sa.Column(sa.Date, nullable=True)
    notes = sa.Column(sa.Text, nullable=True)
    status = sa.Column(sa.String(20), default="in_progress", nullable=False)

    # Relationships
    appointment = db.relationship("Appointment", back_populates="consultation")
    patient = db.relationship("Patient")
    doctor = db.relationship("Doctor")
    prescriptions = db.relationship(
        "Prescription", back_populates="consultation", lazy="dynamic"
    )
    lab_orders = db.relationship(
        "LabOrder", back_populates="consultation", lazy="dynamic"
    )

    __table_args__ = (
        sa.Index("ix_consultations_patient_created", "patient_id", "created_at"),
    )

    def __repr__(self):
        return f"<Consultation {self.id}: appt={self.appointment_id}>"
