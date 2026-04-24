"""Invoice model — billing and payments."""

import sqlalchemy as sa

from app.extensions import db
from app.models.base import AuditMixin, TenantMixin, TimestampMixin


class Invoice(db.Model, TenantMixin, TimestampMixin, AuditMixin):
    __tablename__ = "invoices"

    id = sa.Column(sa.Integer, primary_key=True)
    invoice_number = sa.Column(sa.String(50), unique=True, nullable=False)
    patient_id = sa.Column(
        sa.Integer, sa.ForeignKey("patients.id"), nullable=False
    )
    appointment_id = sa.Column(
        sa.Integer, sa.ForeignKey("appointments.id"), nullable=True, index=True
    )
    line_items = sa.Column(sa.JSON, nullable=False, default=list)
    subtotal = sa.Column(sa.Float, default=0.0, nullable=False)
    discount = sa.Column(sa.Float, default=0.0, nullable=False)
    total = sa.Column(sa.Float, default=0.0, nullable=False)
    paid_amount = sa.Column(sa.Float, default=0.0, nullable=False)
    status = sa.Column(sa.String(20), default="pending", nullable=False)
    payment_method = sa.Column(sa.String(20), nullable=True)
    paid_at = sa.Column(sa.DateTime, nullable=True)
    notes = sa.Column(sa.Text, nullable=True)

    # Relationships
    patient = db.relationship("Patient")
    appointment = db.relationship("Appointment", back_populates="invoice")

    __table_args__ = (
        sa.Index("ix_invoices_patient_status", "patient_id", "status"),
        sa.Index("ix_invoices_hospital_status", "hospital_id", "status"),
    )

    def __repr__(self):
        return f"<Invoice {self.invoice_number}: {self.total} ({self.status})>"
