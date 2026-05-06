"""DemoRun service — start/cancel/inspect FL demo runs.

Mirrors the threaded-runner pattern from `training_job_service` but runs
on the standalone Pima diabetes pipeline. Single-flight: only one demo
run can be active at a time (returns 409 otherwise) so concurrent
super-admin clicks don't race during a presentation.
"""

from __future__ import annotations

import logging
import threading
from datetime import datetime, timezone
from typing import Dict, Optional

from flask import current_app
from flask_smorest import abort

from app.extensions import db
from app.fl import diabetes_runner
from app.fl.diabetes_dataset import FEATURE_NAMES, summarise_partitions
from app.models.demo_run import GLOBAL_CLIENT_ID, DemoRun, DemoRunRound

logger = logging.getLogger(__name__)

ACTIVE_STATUSES = ("pending", "running")

_ACTIVE: Dict[int, dict] = {}
_LOCK = threading.Lock()


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


# ── Read accessors ─────────────────────────────────────────────────────


def get_dataset_summary() -> dict:
    ds = diabetes_runner.get_dataset()
    return {
        "feature_names": list(FEATURE_NAMES),
        "total_rows": ds.total_rows,
        "positive_rate": float(ds.positive_rate),
        "train_size": int(len(ds.y_train_full)),
        "test_size": int(len(ds.y_test)),
        "num_clients": len(ds.partitions),
        "partition_strategy": "age_tertile",
        "partitions": summarise_partitions(ds),
    }


def get_centralised_baseline() -> dict:
    res = diabetes_runner.run_centralised()
    return {
        "accuracy": res.accuracy,
        "f1": res.f1,
        "precision": res.precision,
        "recall": res.recall,
        "loss": res.loss,
        "confusion": res.confusion,
        "num_epochs": res.num_epochs,
        "train_size": res.train_size,
        "test_size": res.test_size,
    }


def get_run(run_id: int) -> DemoRun:
    run = db.session.get(DemoRun, run_id)
    if run is None:
        abort(404, message="Demo run not found")
    return run


def list_runs(*, limit: int = 10) -> dict:
    runs = (
        DemoRun.query.order_by(DemoRun.created_at.desc()).limit(limit).all()
    )
    total = DemoRun.query.count()
    return {"items": runs, "total": total}


def list_rounds(run_id: int) -> list:
    get_run(run_id)
    rows = (
        DemoRunRound.query.filter_by(demo_run_id=run_id)
        .order_by(DemoRunRound.round_num.asc(), DemoRunRound.client_id.asc())
        .all()
    )
    return rows


def is_active(run_id: int) -> bool:
    with _LOCK:
        return run_id in _ACTIVE


# ── Lifecycle ─────────────────────────────────────────────────────────


def create_run(data: dict, triggered_by_user_id: Optional[int]) -> DemoRun:
    """Insert a `pending` row + immediately spawn the worker thread.

    Single-flight: rejects if any other demo run is currently active.
    """
    with _LOCK:
        existing_active = (
            DemoRun.query.filter(DemoRun.status.in_(ACTIVE_STATUSES))
            .order_by(DemoRun.id.desc())
            .first()
        )
        if existing_active is not None:
            abort(
                409,
                message=(
                    f"Another demo run (#{existing_active.id}, "
                    f"{existing_active.strategy}) is already active. "
                    "Wait for it to finish or cancel it."
                ),
            )

        ds = diabetes_runner.get_dataset()
        run = DemoRun(
            kind="diabetes_pima",
            strategy=data["strategy"],
            status="pending",
            num_rounds=data.get("num_rounds", 10),
            local_epochs=data.get("local_epochs", 2),
            learning_rate=data.get("learning_rate", 0.01),
            batch_size=data.get("batch_size", 16),
            fedprox_mu=data.get("fedprox_mu", 0.01)
            if data["strategy"] == "fedprox"
            else None,
            num_clients=len(ds.partitions),
            seed=42,
            partition_strategy="age_tertile",
            partition_summary=summarise_partitions(ds),
            triggered_by_user_id=triggered_by_user_id,
        )
        db.session.add(run)
        db.session.commit()
        db.session.refresh(run)

    _spawn_worker(run.id)
    return run


def cancel_run(run_id: int) -> DemoRun:
    run = get_run(run_id)
    if run.status not in ACTIVE_STATUSES:
        abort(409, message=f"Run is already {run.status}")
    with _LOCK:
        entry = _ACTIVE.get(run_id)
    if entry is not None:
        entry["cancel"].set()
    else:
        run.status = "cancelled"
        run.completed_at = _utcnow()
        run.error_message = "Cancelled before worker started"
        db.session.commit()
    return run


# ── Worker ───────────────────────────────────────────────────────────


def _spawn_worker(run_id: int) -> None:
    app = current_app._get_current_object()  # type: ignore[attr-defined]
    cancel_event = threading.Event()

    def _worker():
        try:
            _execute(run_id, app, cancel_event)
        except Exception:
            logger.exception("Demo run %s crashed", run_id)
            with app.app_context():
                run = db.session.get(DemoRun, run_id)
                if run is not None:
                    run.status = "failed"
                    run.completed_at = _utcnow()
                    run.error_message = "Worker thread crashed; see server logs"
                    db.session.commit()
        finally:
            with _LOCK:
                _ACTIVE.pop(run_id, None)

    thread = threading.Thread(
        target=_worker, name=f"demo-fl-{run_id}", daemon=True
    )
    with _LOCK:
        _ACTIVE[run_id] = {"thread": thread, "cancel": cancel_event}
    thread.start()


def _execute(run_id: int, app, cancel_event: threading.Event) -> None:
    """Run the federated training inside an app context.

    Persists per-round telemetry through the `on_round_complete`
    callback so the live convergence chart updates as training
    progresses.
    """
    with app.app_context():
        run = db.session.get(DemoRun, run_id)
        if run is None:
            return
        run.status = "running"
        run.started_at = _utcnow()
        db.session.commit()

        def on_round(report: diabetes_runner.RoundReport):
            # Per-client rows.
            for c in report.per_client:
                db.session.add(
                    DemoRunRound(
                        demo_run_id=run_id,
                        round_num=report.round_num,
                        client_id=int(c["client_id"]),
                        num_examples=int(c.get("n_train", 0) or 0),
                        train_loss=float(c.get("train_loss", 0.0) or 0.0),
                        val_loss=float(c.get("val_loss", 0.0) or 0.0),
                        val_accuracy=float(c.get("val_accuracy", 0.0) or 0.0),
                        val_f1=float(c.get("val_f1", 0.0) or 0.0),
                    )
                )
            # Global aggregate row (client_id = -1).
            g = report.global_metrics
            db.session.add(
                DemoRunRound(
                    demo_run_id=run_id,
                    round_num=report.round_num,
                    client_id=GLOBAL_CLIENT_ID,
                    num_examples=int(g.get("n_test", 0) or 0),
                    train_loss=None,
                    val_loss=float(g.get("loss", 0.0) or 0.0),
                    val_accuracy=float(g.get("accuracy", 0.0) or 0.0),
                    val_f1=float(g.get("f1", 0.0) or 0.0),
                )
            )
            db.session.commit()

        try:
            result = diabetes_runner.run_federated(
                strategy=run.strategy,
                num_rounds=run.num_rounds,
                local_epochs=run.local_epochs,
                learning_rate=run.learning_rate,
                batch_size=run.batch_size,
                fedprox_mu=run.fedprox_mu or 0.01,
                seed=run.seed,
                on_round_complete=on_round,
                cancel_event=cancel_event,
            )
        except Exception as exc:
            logger.exception("Demo run %s failed during training", run_id)
            run.status = "failed"
            run.error_message = f"{type(exc).__name__}: {exc}"
            run.completed_at = _utcnow()
            db.session.commit()
            return

        run = db.session.get(DemoRun, run_id)
        if run is None:
            return
        if result.cancelled:
            run.status = "cancelled"
        else:
            run.status = "completed"
        run.final_metrics = result.final_metrics or None
        run.completed_at = _utcnow()
        db.session.commit()
