"""DiseaseTag model — global vocabulary owned by super_admin.

No TenantMixin: tags are shared across all hospitals so cohorts can be
aggregated for federated learning.
"""

import sqlalchemy as sa

from app.extensions import db
from app.models.base import TimestampMixin


class DiseaseTag(db.Model, TimestampMixin):
    __tablename__ = "disease_tags"

    id = sa.Column(sa.Integer, primary_key=True)
    slug = sa.Column(sa.String(64), nullable=False, unique=True, index=True)
    display_name = sa.Column(sa.String(120), nullable=False)
    description = sa.Column(sa.Text, nullable=True)
    category = sa.Column(sa.String(40), nullable=True)
    icd10_hint = sa.Column(sa.String(20), nullable=True)
    is_active = sa.Column(sa.Boolean, default=True, nullable=False)
    created_by_user_id = sa.Column(
        sa.Integer, sa.ForeignKey("users.id"), nullable=True
    )

    # Relationships
    patient_tags = db.relationship(
        "PatientTag", back_populates="disease_tag", lazy="dynamic"
    )

    def __repr__(self):
        return f"<DiseaseTag {self.slug}>"
