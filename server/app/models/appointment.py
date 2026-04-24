"""Appointment model — scheduling with double-booking prevention."""

import sqlalchemy as sa

from app.extensions import db
from app.models.base import AuditMixin, TenantMixin, TimestampMixin


class Appointment(db.Model, TenantMixin, TimestampMixin, AuditMixin):
    __tablename__ = "appointments"

    id = sa.Column(sa.Integer, primary_key=True)
    patient_id = sa.Column(
        sa.Integer, sa.ForeignKey("patients.id"), nullable=False, index=True
    )
    doctor_id = sa.Column(
        sa.Integer, sa.ForeignKey("doctors.id"), nullable=False, index=True
    )
    scheduled_date = sa.Column(sa.Date, nullable=False)
    slot_start = sa.Column(sa.Time, nullable=False)
    slot_end = sa.Column(sa.Time, nullable=False)
    status = sa.Column(sa.String(20), default="scheduled", nullable=False)
    appointment_type = sa.Column(sa.String(20), default="opd", nullable=False)
    reason = sa.Column(sa.Text, nullable=True)
    notes = sa.Column(sa.Text, nullable=True)
    cancelled_at = sa.Column(sa.DateTime, nullable=True)
    cancellation_reason = sa.Column(sa.Text, nullable=True)

    # Relationships
    patient = db.relationship("Patient", back_populates="appointments")
    doctor = db.relationship("Doctor", back_populates="appointments")
    consultation = db.relationship(
        "Consultation", back_populates="appointment", uselist=False
    )
    invoice = db.relationship(
        "Invoice", back_populates="appointment", uselist=False
    )

    __table_args__ = (
        sa.UniqueConstraint(
            "doctor_id", "scheduled_date", "slot_start",
            name="uq_doctor_slot_booking",
        ),
        sa.Index(
            "ix_appointments_patient_date", "patient_id", "scheduled_date"
        ),
        sa.Index(
            "ix_appointments_hospital_date_status",
            "hospital_id", "scheduled_date", "status",
        ),
    )

    def __repr__(self):
        return f"<Appointment {self.id}: {self.scheduled_date} {self.slot_start}>"
