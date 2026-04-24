"""Lab order model — test ordering and results."""

from datetime import datetime, timezone

import sqlalchemy as sa

from app.extensions import db
from app.models.base import AuditMixin, TenantMixin, TimestampMixin


class LabOrder(db.Model, TenantMixin, TimestampMixin, AuditMixin):
    __tablename__ = "lab_orders"

    id = sa.Column(sa.Integer, primary_key=True)
    consultation_id = sa.Column(
        sa.Integer, sa.ForeignKey("consultations.id"), nullable=False, index=True
    )
    patient_id = sa.Column(
        sa.Integer, sa.ForeignKey("patients.id"), nullable=False
    )
    doctor_id = sa.Column(
        sa.Integer, sa.ForeignKey("doctors.id"), nullable=False
    )
    test_name = sa.Column(sa.String(255), nullable=False)
    status = sa.Column(sa.String(30), default="ordered", nullable=False)
    result = sa.Column(sa.JSON, nullable=True)
    critical_flag = sa.Column(sa.Boolean, default=False, nullable=False)
    ordered_at = sa.Column(
        sa.DateTime,
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
    completed_at = sa.Column(sa.DateTime, nullable=True)

    # Relationships
    consultation = db.relationship("Consultation", back_populates="lab_orders")
    patient = db.relationship("Patient")
    doctor = db.relationship("Doctor")

    __table_args__ = (
        sa.Index("ix_lab_orders_patient_status", "patient_id", "status"),
    )

    def __repr__(self):
        return f"<LabOrder {self.id}: {self.test_name} ({self.status})>"
