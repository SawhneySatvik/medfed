"""FLClientRound — per-round per-client telemetry, drives the convergence chart."""

import sqlalchemy as sa

from app.extensions import db
from app.models.base import TimestampMixin


class FLClientRound(db.Model, TimestampMixin):
    __tablename__ = "fl_client_rounds"

    id = sa.Column(sa.Integer, primary_key=True)
    training_job_id = sa.Column(
        sa.Integer,
        sa.ForeignKey("training_jobs.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    hospital_id = sa.Column(
        sa.Integer, sa.ForeignKey("hospitals.id"), nullable=False, index=True
    )
    round_num = sa.Column(sa.Integer, nullable=False)
    num_examples = sa.Column(sa.Integer, nullable=False, default=0)
    train_loss = sa.Column(sa.Float, nullable=True)
    val_loss = sa.Column(sa.Float, nullable=True)
    val_accuracy = sa.Column(sa.Float, nullable=True)
    val_f1_macro = sa.Column(sa.Float, nullable=True)
    dp_epsilon = sa.Column(sa.Float, nullable=True)

    # Relationships
    job = db.relationship("TrainingJob", back_populates="rounds")
    hospital = db.relationship("Hospital")

    __table_args__ = (
        sa.UniqueConstraint(
            "training_job_id", "hospital_id", "round_num",
            name="uq_fl_client_round",
        ),
    )

    def __repr__(self):
        return (
            f"<FLClientRound job={self.training_job_id} h={self.hospital_id} "
            f"r={self.round_num}>"
        )
