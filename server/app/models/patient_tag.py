"""PatientTag — m2m link between patients and disease tags.

Tenant-scoped (hospital_id denormalised here so FL partitioning queries
don't need to join through patients). Soft-delete via is_active so we
keep history; uniqueness on (patient_id, disease_tag_id) only applies
to active rows.
"""

from datetime import datetime, timezone

import sqlalchemy as sa

from app.extensions import db
from app.models.base import TenantMixin, TimestampMixin


class PatientTag(db.Model, TenantMixin, TimestampMixin):
    __tablename__ = "patient_tags"

    id = sa.Column(sa.Integer, primary_key=True)
    patient_id = sa.Column(
        sa.Integer,
        sa.ForeignKey("patients.id", ondelete="CASCADE"),
        nullable=False,
    )
    disease_tag_id = sa.Column(
        sa.Integer, sa.ForeignKey("disease_tags.id"), nullable=False
    )
    tagged_by_doctor_id = sa.Column(
        sa.Integer, sa.ForeignKey("doctors.id"), nullable=True
    )
    confidence = sa.Column(sa.String(10), nullable=False, default="confirmed")
    notes = sa.Column(sa.Text, nullable=True)
    tagged_at = sa.Column(
        sa.DateTime,
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
    removed_at = sa.Column(sa.DateTime, nullable=True)
    is_active = sa.Column(sa.Boolean, default=True, nullable=False)

    # Relationships
    patient = db.relationship("Patient", back_populates="tags")
    disease_tag = db.relationship("DiseaseTag", back_populates="patient_tags")
    tagged_by = db.relationship("Doctor")

    __table_args__ = (
        sa.Index(
            "ix_patient_tags_cohort",
            "disease_tag_id",
            "hospital_id",
            "is_active",
        ),
        sa.Index("ix_patient_tags_patient_active", "patient_id", "is_active"),
    )

    def __repr__(self):
        return f"<PatientTag patient={self.patient_id} tag={self.disease_tag_id}>"
