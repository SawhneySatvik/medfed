"""TrainingJob service — create, start (threaded), inspect, cancel.

Uses a module-level dict to track in-flight jobs. Per-tag mutex prevents
two simultaneous jobs for the same disease tag (we'd otherwise produce
non-deterministic results because both runs would mutate the same
model file path).
"""

from __future__ import annotations

import logging
import threading
from datetime import datetime, timezone
from typing import Dict, Optional

from flask import abort, current_app

from app.extensions import db
from app.fl import runner as fl_runner
from app.models.disease_tag import DiseaseTag
from app.models.fl_client_round import FLClientRound
from app.models.training_job import TrainingJob
from app.utils.pagination import paginate

logger = logging.getLogger(__name__)

# Active job registry: job_id -> {"thread": Thread, "cancel": Event}
_ACTIVE: Dict[int, dict] = {}
_LOCK = threading.Lock()

ACTIVE_STATUSES = ("pending", "running", "aggregating")


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


# ── Create / Start ─────────────────────────────────────────────────────


def create_job(data: dict, triggered_by_user_id: int) -> TrainingJob:
    """Validate cohort + insert a `pending` row. Caller decides whether to
    immediately start it (super-admin POST does both)."""
    tag = db.session.get(DiseaseTag, data["disease_tag_id"])
    if not tag or not tag.is_active:
        abort(404, description="Disease tag not found or inactive")

    with _LOCK:
        # Reject if another active job is already running for this tag.
        existing = (
            TrainingJob.query.filter(
                TrainingJob.disease_tag_id == tag.id,
                TrainingJob.status.in_(ACTIVE_STATUSES),
            )
            .order_by(TrainingJob.id.desc())
            .first()
        )
        if existing:
            abort(
                409,
                description=(
                    f"Training job #{existing.id} is already active for "
                    f"'{tag.slug}' (status={existing.status})"
                ),
            )

        job = TrainingJob(
            disease_tag_id=tag.id,
            triggered_by_user_id=triggered_by_user_id,
            status="pending",
            strategy=data.get("strategy", "fedavg"),
            num_rounds=data.get("num_rounds", 5),
            local_epochs=data.get("local_epochs", 2),
            learning_rate=data.get("learning_rate", 1e-3),
            batch_size=data.get("batch_size", 16),
            fedprox_mu=data.get("fedprox_mu"),
            dp_enabled=bool(data.get("dp_enabled", False)),
            dp_noise_multiplier=data.get("dp_noise_multiplier"),
            min_clients=data.get("min_clients", 2),
            min_patients_per_client=data.get("min_patients_per_client", 5),
            auto_apply=bool(data.get("auto_apply", False)),
        )
        db.session.add(job)
        db.session.commit()
        db.session.refresh(job)
        return job


def start_job(job_id: int) -> TrainingJob:
    """Spawn a daemon thread that runs the FL pipeline."""
    job = db.session.get(TrainingJob, job_id)
    if job is None:
        abort(404, description="Training job not found")
    if job.status not in ("pending",):
        abort(
            409,
            description=f"Job is not pending (current status: {job.status})",
        )

    app = current_app._get_current_object()  # type: ignore[attr-defined]
    cancel_event = threading.Event()

    def _worker():
        try:
            fl_runner.execute(job_id, app, cancel_event)
        except Exception:
            logger.exception("Training job %s crashed", job_id)
            with app.app_context():
                j = db.session.get(TrainingJob, job_id)
                if j is not None:
                    j.status = "failed"
                    j.completed_at = _utcnow()
                    j.error_message = "Worker thread crashed; see server logs"
                    db.session.commit()
        finally:
            with _LOCK:
                _ACTIVE.pop(job_id, None)

    thread = threading.Thread(target=_worker, name=f"fl-job-{job_id}", daemon=True)
    with _LOCK:
        _ACTIVE[job_id] = {"thread": thread, "cancel": cancel_event}
    thread.start()
    return job


def cancel_job(job_id: int) -> TrainingJob:
    job = db.session.get(TrainingJob, job_id)
    if job is None:
        abort(404, description="Training job not found")
    if job.status not in ACTIVE_STATUSES:
        abort(409, description=f"Job is already {job.status}")
    with _LOCK:
        entry = _ACTIVE.get(job_id)
    if entry is not None:
        entry["cancel"].set()
    else:
        # No worker registered (e.g. server restarted). Mark cancelled directly.
        job.status = "cancelled"
        job.completed_at = _utcnow()
        job.error_message = "Cancelled before worker started"
        db.session.commit()
    return job


# ── Read ──────────────────────────────────────────────────────────────


def list_jobs(
    *,
    status: Optional[str] = None,
    disease_tag_id: Optional[int] = None,
    page: int = 1,
    per_page: int = 20,
):
    query = TrainingJob.query
    if status:
        query = query.filter(TrainingJob.status == status)
    if disease_tag_id:
        query = query.filter(TrainingJob.disease_tag_id == disease_tag_id)
    query = query.order_by(TrainingJob.created_at.desc())
    return paginate(query, page, per_page)


def get_job(job_id: int) -> TrainingJob:
    job = db.session.get(TrainingJob, job_id)
    if job is None:
        abort(404, description="Training job not found")
    return job


def list_rounds(job_id: int):
    get_job(job_id)
    rows = (
        FLClientRound.query.filter_by(training_job_id=job_id)
        .order_by(FLClientRound.round_num.asc(), FLClientRound.hospital_id.asc())
        .all()
    )
    return rows


def is_active(job_id: int) -> bool:
    with _LOCK:
        return job_id in _ACTIVE


def apply_model(job_id: int) -> dict:
    """Synchronously score the cohort + write RiskFlags for a completed job."""
    from app.fl.inference import apply_model as _apply  # local import keeps
    # cold-start light when training never runs.

    job = get_job(job_id)
    if job.status != "completed":
        abort(409, description=f"Job is not completed (status={job.status})")
    if not job.model_path:
        abort(409, description="Job has no persisted model")
    try:
        return _apply(job)
    except ValueError as exc:
        abort(409, description=str(exc))
