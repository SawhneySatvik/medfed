"""Risk flag model — populated by FL layer in Phase 2."""

from datetime import datetime, timezone

import sqlalchemy as sa

from app.extensions import db
from app.models.base import TenantMixin, TimestampMixin


class RiskFlag(db.Model, TenantMixin, TimestampMixin):
    __tablename__ = "risk_flags"

    id = sa.Column(sa.Integer, primary_key=True)
    patient_id = sa.Column(
        sa.Integer, sa.ForeignKey("patients.id"), nullable=False, index=True
    )
    flag_type = sa.Column(sa.String(30), nullable=False)
    severity = sa.Column(sa.String(20), nullable=False)
    score = sa.Column(sa.Float, nullable=True)
    description = sa.Column(sa.Text, nullable=True)
    model_version = sa.Column(sa.String(50), nullable=True)
    is_active = sa.Column(sa.Boolean, default=True, nullable=False)
    generated_at = sa.Column(
        sa.DateTime,
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    # Relationships
    patient = db.relationship("Patient", back_populates="risk_flags")

    __table_args__ = (
        sa.Index("ix_risk_flags_patient_active", "patient_id", "is_active"),
    )

    def __repr__(self):
        return f"<RiskFlag {self.flag_type}: {self.severity}>"
