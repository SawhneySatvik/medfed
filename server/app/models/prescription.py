"""Prescription and PrescriptionItem models."""

import sqlalchemy as sa

from app.extensions import db
from app.models.base import AuditMixin, TenantMixin, TimestampMixin


class Prescription(db.Model, TenantMixin, TimestampMixin, AuditMixin):
    __tablename__ = "prescriptions"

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
    status = sa.Column(sa.String(20), default="active", nullable=False)
    notes = sa.Column(sa.Text, nullable=True)

    # Relationships
    consultation = db.relationship("Consultation", back_populates="prescriptions")
    items = db.relationship(
        "PrescriptionItem",
        back_populates="prescription",
        cascade="all, delete-orphan",
    )

    __table_args__ = (
        sa.Index("ix_prescriptions_patient_status", "patient_id", "status"),
    )

    def __repr__(self):
        return f"<Prescription {self.id}: consult={self.consultation_id}>"


class PrescriptionItem(db.Model):
    __tablename__ = "prescription_items"

    id = sa.Column(sa.Integer, primary_key=True)
    prescription_id = sa.Column(
        sa.Integer,
        sa.ForeignKey("prescriptions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    drug_name = sa.Column(sa.String(255), nullable=False)
    dosage = sa.Column(sa.String(100), nullable=True)
    frequency = sa.Column(sa.String(100), nullable=True)
    duration = sa.Column(sa.String(100), nullable=True)
    route = sa.Column(sa.String(50), nullable=True)
    instructions = sa.Column(sa.Text, nullable=True)

    # Relationships
    prescription = db.relationship("Prescription", back_populates="items")

    def __repr__(self):
        return f"<PrescriptionItem {self.drug_name}>"
