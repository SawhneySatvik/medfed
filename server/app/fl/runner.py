"""Run one FL training job end-to-end.

The runner is the only place that mutates a `TrainingJob` row from
`pending` → `running` → `completed`/`failed`/`cancelled`. It is invoked
by `training_job_service.start_job` either inside a daemon thread (live
mode) or synchronously inside a Flask app context (test mode — see
`run_synchronously`).

Steps
-----
1. Snapshot the cohort (per-hospital active patient counts) onto the
   job — locks the partitions for reproducibility even if tagging
   changes mid-run.
2. Build per-hospital partitions (drops hospitals below threshold).
3. Init the global model with random weights.
4. For each round:
     a. For each client: load global weights, run `local_epochs`,
        return (updated weights, num_examples, train_loss).
     b. Aggregate via FedAvg.
     c. Evaluate the new global model on each client's val set —
        record one `FLClientRound` row per (job, hospital, round).
5. Pickle the final params + standardisation stats to
   `instance/fl_models/<job_id>_<tag_slug>.pt`.
6. Persist final metrics + status.
7. (Sub-phase 2E) optionally call inference to write RiskFlag rows.

Cancellation: caller passes a `threading.Event`; the runner checks it
between rounds and stops cleanly with `status=cancelled`.
"""

from __future__ import annotations

import os
import threading
import traceback
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Optional

import numpy as np
import torch

from app.extensions import db
from app.fl import model as model_module
from app.fl.client import LocalClient
from app.fl.partitions import Partition, build_partitions, stack_for_global_eval
from app.fl.strategy import StrategyConfig, aggregate, make_strategy
from app.models.disease_tag import DiseaseTag
from app.models.fl_client_round import FLClientRound
from app.models.training_job import TrainingJob

MODEL_DIR = Path("instance") / "fl_models"


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _set_status(job: TrainingJob, status: str, **fields) -> None:
    job.status = status
    for key, value in fields.items():
        setattr(job, key, value)
    db.session.commit()


def _record_client_round(
    job_id: int,
    hospital_id: int,
    round_num: int,
    *,
    num_examples: int,
    train_loss: Optional[float],
    val_metrics: dict,
    dp_epsilon: Optional[float],
) -> None:
    db.session.add(
        FLClientRound(
            training_job_id=job_id,
            hospital_id=hospital_id,
            round_num=round_num,
            num_examples=num_examples,
            train_loss=train_loss,
            val_loss=val_metrics.get("loss"),
            val_accuracy=val_metrics.get("accuracy"),
            val_f1_macro=val_metrics.get("f1_macro"),
            dp_epsilon=dp_epsilon,
        )
    )
    db.session.commit()


def _save_model(job: TrainingJob, params, tag_slug: str) -> str:
    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    fname = f"{job.id:04d}_{tag_slug}.pt"
    path = MODEL_DIR / fname
    torch.save({"params": params}, path)
    return str(path)


def _build_clients(
    partitions: Dict[int, Partition],
    *,
    strategy: StrategyConfig,
    local_epochs: int,
    learning_rate: float,
    batch_size: int,
    dp_noise_multiplier: float = 0.0,
    base_seed: int = 0,
) -> Dict[int, LocalClient]:
    clients = {}
    for hid, (X_tr, y_tr, X_va, y_va) in partitions.items():
        # Per-client RNG so DP noise is reproducible per (job, hospital).
        dp_rng = np.random.default_rng(base_seed + hid * 7919)
        clients[hid] = LocalClient(
            hospital_id=hid,
            X_train=X_tr,
            y_train=y_tr,
            X_val=X_va,
            y_val=y_va,
            local_epochs=local_epochs,
            learning_rate=learning_rate,
            batch_size=batch_size,
            proximal_mu=strategy.proximal_mu,
            dp_noise_multiplier=dp_noise_multiplier,
            dp_rng=dp_rng,
        )
    return clients


def _model_version(tag_slug: str, job_id: int) -> str:
    return f"{tag_slug}-v{job_id}-{_utcnow().strftime('%Y_%m_%d')}"


def execute(job_id: int, app, cancel_event: Optional[threading.Event] = None) -> None:
    """Run the job inside `app.app_context()`. Designed for thread use."""
    cancel_event = cancel_event or threading.Event()
    with app.app_context():
        _execute_in_context(job_id, cancel_event)


def run_synchronously(job_id: int) -> TrainingJob:
    """Same as `execute` but assumes the caller already holds an app
    context. Used by tests so the runner is observable inline."""
    cancel_event = threading.Event()
    return _execute_in_context(job_id, cancel_event)


def _execute_in_context(job_id: int, cancel_event: threading.Event) -> TrainingJob:
    job = db.session.get(TrainingJob, job_id)
    if job is None:
        raise ValueError(f"Training job {job_id} not found")

    tag = db.session.get(DiseaseTag, job.disease_tag_id)
    if tag is None:
        _set_status(job, "failed", error_message="Disease tag missing")
        return job

    try:
        partitions, raw_counts = build_partitions(
            job.disease_tag_id, min_per_client=job.min_patients_per_client
        )
    except Exception as exc:  # pragma: no cover — should be rare
        _set_status(
            job,
            "failed",
            error_message=f"Partition build failed: {exc}",
            cohort_snapshot={},
        )
        return job

    snapshot = {
        str(hid): {"raw": int(raw_counts.get(hid, 0)), "eligible": hid in partitions}
        for hid in raw_counts
    }
    if len(partitions) < job.min_clients:
        _set_status(
            job,
            "failed",
            cohort_snapshot=snapshot,
            error_message=(
                f"Not enough eligible hospitals: "
                f"{len(partitions)} < min_clients={job.min_clients}"
            ),
        )
        return job

    _set_status(
        job,
        "running",
        started_at=_utcnow(),
        cohort_snapshot=snapshot,
        error_message=None,
    )

    strategy = make_strategy(job.strategy, fedprox_mu=job.fedprox_mu)
    dp_nm = float(job.dp_noise_multiplier or 0.0) if job.dp_enabled else 0.0
    clients = _build_clients(
        partitions,
        strategy=strategy,
        local_epochs=job.local_epochs,
        learning_rate=job.learning_rate,
        batch_size=job.batch_size,
        dp_noise_multiplier=dp_nm,
        base_seed=1234 + job.id,
    )

    # Init the global model with random weights — clients pull them every round.
    rng_seed = 1234 + job.id
    torch.manual_seed(rng_seed)
    np.random.seed(rng_seed)
    global_model = model_module.SeverityMLP()
    global_params = model_module.get_parameters(global_model)

    rounds_metrics: list[dict] = []

    for round_num in range(1, job.num_rounds + 1):
        if cancel_event.is_set():
            _set_status(
                job,
                "cancelled",
                completed_at=_utcnow(),
                error_message="Cancelled by user",
                metrics={"rounds": rounds_metrics},
            )
            return job

        # Local training — collect (params, num_examples, train_loss) per client.
        client_updates: list = []
        round_records: dict[int, dict] = {}
        for hid, client in clients.items():
            if client.num_train_examples == 0:
                continue
            new_params, n, info = client.fit(global_params)
            client_updates.append((new_params, n))
            round_records[hid] = {
                "train_loss": info["train_loss"],
                "n": n,
                "dp_epsilon": info.get("dp_epsilon_proxy"),
            }

        # Aggregate.
        if not client_updates:
            _set_status(
                job,
                "failed",
                completed_at=_utcnow(),
                error_message="No clients had training data",
                metrics={"rounds": rounds_metrics},
            )
            return job
        global_params = aggregate(client_updates)
        model_module.set_parameters(global_model, global_params)

        # Evaluate per client + globally.
        round_summary = {"round": round_num, "clients": {}}
        for hid, client in clients.items():
            val = client.evaluate(global_params)
            rec = round_records.get(hid, {"train_loss": None, "n": 0})
            _record_client_round(
                job.id,
                hid,
                round_num,
                num_examples=int(rec.get("n", 0)),
                train_loss=rec.get("train_loss"),
                val_metrics=val,
                dp_epsilon=rec.get("dp_epsilon"),
            )
            round_summary["clients"][str(hid)] = {
                "train_loss": rec.get("train_loss"),
                "val_loss": val.get("loss"),
                "val_accuracy": val.get("accuracy"),
                "val_f1_macro": val.get("f1_macro"),
                "n": rec.get("n"),
            }

        # Global eval on the union of client val sets — this is the
        # number the chart treats as the "global" line.
        X_global, y_global = stack_for_global_eval(partitions)
        global_eval = model_module.evaluate(global_model, X_global, y_global)
        round_summary["global"] = global_eval
        rounds_metrics.append(round_summary)

    # Save final model.
    model_path = _save_model(job, global_params, tag.slug)
    final_global = rounds_metrics[-1]["global"] if rounds_metrics else {}
    metrics = {
        "rounds": rounds_metrics,
        "final": final_global,
        "num_clients": len(clients),
        "feature_dim": int(model_module.FEATURE_DIM),  # type: ignore[attr-defined]
    }
    _set_status(
        job,
        "completed",
        completed_at=_utcnow(),
        model_path=model_path,
        model_version=_model_version(tag.slug, job.id),
        metrics=metrics,
        error_message=None,
    )

    # Optional auto-apply: write RiskFlag rows immediately. Failures here
    # don't fail the training job — operators can retry via the apply
    # endpoint.
    if job.auto_apply:
        try:
            from app.fl.inference import apply_model

            apply_summary = apply_model(job)
            metrics = dict(metrics)
            metrics["apply_summary"] = apply_summary
            job.metrics = metrics
            db.session.commit()
        except Exception as exc:  # pragma: no cover — defensive
            job.error_message = (
                f"Training succeeded but auto-apply failed: {exc}"
            )
            db.session.commit()
    return job
