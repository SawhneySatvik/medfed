"""DemoRun + DemoRunRound — persistence for the Phase 3.6 FL demo.

Fully isolated from `TrainingJob` / `FLClientRound` so the production FL
pipeline stays untouched. The "client_id" on a `DemoRunRound` is a
synthetic 0/1/2 (or -1 for the global aggregate row) — **not** a real
hospital_id. No tenant scoping; the demo is super-admin-only and global.
"""

import sqlalchemy as sa

from app.extensions import db
from app.models.base import TimestampMixin

# Sentinel client_id used for the per-round global aggregate row.
GLOBAL_CLIENT_ID = -1


class DemoRun(db.Model, TimestampMixin):
    __tablename__ = "demo_runs"

    id = sa.Column(sa.Integer, primary_key=True)
    kind = sa.Column(sa.String(40), nullable=False, default="diabetes_pima", index=True)
    strategy = sa.Column(sa.String(20), nullable=False, default="fedavg")
    status = sa.Column(sa.String(20), nullable=False, default="pending", index=True)

    num_rounds = sa.Column(sa.Integer, nullable=False, default=10)
    local_epochs = sa.Column(sa.Integer, nullable=False, default=2)
    learning_rate = sa.Column(sa.Float, nullable=False, default=0.01)
    batch_size = sa.Column(sa.Integer, nullable=False, default=16)
    fedprox_mu = sa.Column(sa.Float, nullable=True)
    num_clients = sa.Column(sa.Integer, nullable=False, default=3)
    seed = sa.Column(sa.Integer, nullable=False, default=42)
    partition_strategy = sa.Column(
        sa.String(40), nullable=False, default="age_tertile"
    )

    # Snapshot of the partition layout at start time so the chart stays
    # interpretable across runs even if the dataset is later swapped.
    partition_summary = sa.Column(sa.JSON, nullable=True)
    final_metrics = sa.Column(sa.JSON, nullable=True)
    error_message = sa.Column(sa.Text, nullable=True)

    triggered_by_user_id = sa.Column(
        sa.Integer, sa.ForeignKey("users.id"), nullable=True
    )

    started_at = sa.Column(sa.DateTime, nullable=True)
    completed_at = sa.Column(sa.DateTime, nullable=True)

    rounds = db.relationship(
        "DemoRunRound",
        back_populates="run",
        cascade="all, delete-orphan",
        order_by="DemoRunRound.round_num, DemoRunRound.client_id",
    )

    __table_args__ = (
        sa.Index("ix_demo_runs_status_created", "status", "created_at"),
    )

    def __repr__(self) -> str:  # pragma: no cover
        return f"<DemoRun {self.id} {self.strategy} status={self.status}>"


class DemoRunRound(db.Model, TimestampMixin):
    __tablename__ = "demo_run_rounds"

    id = sa.Column(sa.Integer, primary_key=True)
    demo_run_id = sa.Column(
        sa.Integer,
        sa.ForeignKey("demo_runs.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    round_num = sa.Column(sa.Integer, nullable=False)
    # 0..N-1 for per-client rows; GLOBAL_CLIENT_ID (-1) for the per-round
    # global-aggregate row computed against the held-out test set.
    client_id = sa.Column(sa.Integer, nullable=False)

    num_examples = sa.Column(sa.Integer, nullable=False, default=0)
    train_loss = sa.Column(sa.Float, nullable=True)
    val_loss = sa.Column(sa.Float, nullable=True)
    val_accuracy = sa.Column(sa.Float, nullable=True)
    val_f1 = sa.Column(sa.Float, nullable=True)

    run = db.relationship("DemoRun", back_populates="rounds")

    __table_args__ = (
        sa.UniqueConstraint(
            "demo_run_id", "round_num", "client_id", name="uq_demo_run_round"
        ),
    )

    def __repr__(self) -> str:  # pragma: no cover
        return (
            f"<DemoRunRound run={self.demo_run_id} r={self.round_num} "
            f"c={self.client_id}>"
        )
