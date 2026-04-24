"""Admission model — IPD admit/discharge/transfer."""

import sqlalchemy as sa

from app.extensions import db
from app.models.base import AuditMixin, TenantMixin, TimestampMixin


class Admission(db.Model, TenantMixin, TimestampMixin, AuditMixin):
    __tablename__ = "admissions"

    id = sa.Column(sa.Integer, primary_key=True)
    patient_id = sa.Column(
        sa.Integer, sa.ForeignKey("patients.id"), nullable=False
    )
    doctor_id = sa.Column(
        sa.Integer, sa.ForeignKey("doctors.id"), nullable=False
    )
    bed_id = sa.Column(
        sa.Integer, sa.ForeignKey("beds.id"), nullable=True, index=True
    )
    admission_date = sa.Column(sa.DateTime, nullable=False)
    discharge_date = sa.Column(sa.DateTime, nullable=True)
    status = sa.Column(sa.String(20), default="admitted", nullable=False)
    diagnosis = sa.Column(sa.Text, nullable=True)

    # Relationships
    patient = db.relationship("Patient", back_populates="admissions")
    doctor = db.relationship("Doctor")
    bed = db.relationship("Bed")

    __table_args__ = (
        sa.Index("ix_admissions_patient_status", "patient_id", "status"),
    )

    def __repr__(self):
        return f"<Admission {self.id}: patient={self.patient_id} ({self.status})>"
