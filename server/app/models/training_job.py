"""TrainingJob — one row per FL run launched from the super-admin UI.

Owned by super_admin (no TenantMixin). The `cohort_snapshot` JSON freezes
the per-hospital row counts at trigger time so the job's metrics remain
interpretable even if patients are tagged/untagged later.
"""

import sqlalchemy as sa

from app.extensions import db
from app.models.base import TimestampMixin


class TrainingJob(db.Model, TimestampMixin):
    __tablename__ = "training_jobs"

    id = sa.Column(sa.Integer, primary_key=True)
    disease_tag_id = sa.Column(
        sa.Integer, sa.ForeignKey("disease_tags.id"), nullable=False, index=True
    )
    triggered_by_user_id = sa.Column(
        sa.Integer, sa.ForeignKey("users.id"), nullable=True
    )

    status = sa.Column(sa.String(20), nullable=False, default="pending", index=True)
    strategy = sa.Column(sa.String(20), nullable=False, default="fedavg")
    num_rounds = sa.Column(sa.Integer, nullable=False, default=5)
    local_epochs = sa.Column(sa.Integer, nullable=False, default=2)
    learning_rate = sa.Column(sa.Float, nullable=False, default=1e-3)
    batch_size = sa.Column(sa.Integer, nullable=False, default=16)
    fedprox_mu = sa.Column(sa.Float, nullable=True)

    dp_enabled = sa.Column(sa.Boolean, nullable=False, default=False)
    dp_noise_multiplier = sa.Column(sa.Float, nullable=True)

    min_clients = sa.Column(sa.Integer, nullable=False, default=2)
    min_patients_per_client = sa.Column(sa.Integer, nullable=False, default=5)
    auto_apply = sa.Column(sa.Boolean, nullable=False, default=False)

    cohort_snapshot = sa.Column(sa.JSON, nullable=True)
    metrics = sa.Column(sa.JSON, nullable=True)

    model_version = sa.Column(sa.String(50), nullable=True)
    model_path = sa.Column(sa.String(255), nullable=True)
    error_message = sa.Column(sa.Text, nullable=True)

    started_at = sa.Column(sa.DateTime, nullable=True)
    completed_at = sa.Column(sa.DateTime, nullable=True)

    # Relationships
    disease_tag = db.relationship("DiseaseTag")
    rounds = db.relationship(
        "FLClientRound",
        back_populates="job",
        cascade="all, delete-orphan",
        order_by="FLClientRound.round_num",
    )

    __table_args__ = (
        sa.Index("ix_training_jobs_status_created", "status", "created_at"),
    )

    def __repr__(self):
        return f"<TrainingJob {self.id} tag={self.disease_tag_id} status={self.status}>"
