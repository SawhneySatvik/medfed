"""Bed model — ward and bed management."""

import sqlalchemy as sa

from app.extensions import db
from app.models.base import TenantMixin, TimestampMixin


class Bed(db.Model, TenantMixin, TimestampMixin):
    __tablename__ = "beds"

    id = sa.Column(sa.Integer, primary_key=True)
    ward_name = sa.Column(sa.String(100), nullable=False)
    bed_number = sa.Column(sa.String(20), nullable=False)
    bed_type = sa.Column(sa.String(30), default="general", nullable=False)
    status = sa.Column(sa.String(20), default="available", nullable=False)
    current_patient_id = sa.Column(
        sa.Integer, sa.ForeignKey("patients.id"), nullable=True
    )

    # Relationships
    current_patient = db.relationship("Patient")

    __table_args__ = (
        sa.UniqueConstraint(
            "hospital_id", "ward_name", "bed_number",
            name="uq_bed_per_hospital_ward",
        ),
        sa.Index("ix_beds_hospital_status", "hospital_id", "status"),
    )

    def __repr__(self):
        return f"<Bed {self.ward_name}-{self.bed_number} ({self.status})>"
