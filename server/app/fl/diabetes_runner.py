"""Demo-only training runners for the Pima Diabetes FL showcase.

Two entry points:

- :func:`run_centralised` — train on the pooled training set, evaluate on
  the held-out test set. Used as the upper-bound reference line in the
  super-admin demo UI. Cached process-wide so the baseline appears
  instantly on every demo open.

- :func:`run_federated` — orchestrate FedAvg / FedProx across the
  age-tertile partitions. Calls back after each round so the service
  layer can persist progress, enabling the live convergence chart.

This module is **deliberately separate** from ``fl/runner.py`` (which
drives the production synthetic-data pipeline). The demo's binary task,
custom partitioning, and bespoke comparison flow don't fit cleanly into
the existing 4-class severity orchestrator.
"""

from __future__ import annotations

import threading
from dataclasses import dataclass, field
from functools import lru_cache
from typing import Callable, Dict, List, Optional

import numpy as np
import torch

from app.fl import diabetes_pima as pima_model
from app.fl.diabetes_dataset import DemoDataset, build_demo_dataset

DEFAULT_NUM_ROUNDS = 10
DEFAULT_LOCAL_EPOCHS = 2
DEFAULT_LR = 0.01
DEFAULT_BATCH_SIZE = 16
DEFAULT_FEDPROX_MU = 0.01
DEFAULT_CENTRALISED_EPOCHS = 30


# ─────────────────────────────────────────────────────────────────────
# Centralised baseline — cached at module level
# ─────────────────────────────────────────────────────────────────────


@dataclass(frozen=True)
class CentralisedResult:
    accuracy: float
    f1: float
    precision: float
    recall: float
    loss: float
    confusion: List[List[int]]
    num_epochs: int
    train_size: int
    test_size: int


def _train_centralised(
    ds: DemoDataset,
    *,
    num_epochs: int,
    lr: float,
    batch_size: int,
    seed: int,
) -> CentralisedResult:
    torch.manual_seed(seed)
    np.random.seed(seed)
    model = pima_model.DiabetesPimaMLP()
    model.set_normalisation(ds.feat_mean, ds.feat_std)
    for _ in range(num_epochs):
        pima_model.train_one_epoch(
            model,
            ds.X_train_full,
            ds.y_train_full,
            learning_rate=lr,
            batch_size=batch_size,
        )
    metrics = pima_model.evaluate(model, ds.X_test, ds.y_test)
    return CentralisedResult(
        accuracy=metrics["accuracy"],
        f1=metrics["f1"],
        precision=metrics["precision"],
        recall=metrics["recall"],
        loss=metrics["loss"],
        confusion=metrics["confusion"],
        num_epochs=num_epochs,
        train_size=int(len(ds.y_train_full)),
        test_size=int(len(ds.y_test)),
    )


@lru_cache(maxsize=1)
def run_centralised(
    *,
    seed: int = 42,
    num_epochs: int = DEFAULT_CENTRALISED_EPOCHS,
    lr: float = DEFAULT_LR,
    batch_size: int = DEFAULT_BATCH_SIZE,
) -> CentralisedResult:
    """Compute the centralised reference once per process and cache it.

    Re-call with different kwargs to produce a separate cache entry — but
    in practice the demo only ever calls this with the defaults.
    """
    ds = get_dataset()
    return _train_centralised(
        ds,
        num_epochs=num_epochs,
        lr=lr,
        batch_size=batch_size,
        seed=seed,
    )


# ─────────────────────────────────────────────────────────────────────
# Dataset accessor — cached so we don't re-load + re-impute every run
# ─────────────────────────────────────────────────────────────────────


@lru_cache(maxsize=4)
def get_dataset(
    *,
    num_clients: int = 3,
    seed: int = 42,
) -> DemoDataset:
    return build_demo_dataset(num_clients=num_clients, seed=seed)


# ─────────────────────────────────────────────────────────────────────
# Federated runner
# ─────────────────────────────────────────────────────────────────────


@dataclass
class RoundReport:
    round_num: int
    per_client: List[Dict[str, float]]  # one dict per client_id
    global_metrics: Dict[str, float]


@dataclass
class FederatedResult:
    final_metrics: Dict[str, float]
    rounds: List[RoundReport] = field(default_factory=list)
    cancelled: bool = False
    num_rounds_completed: int = 0


RoundCallback = Callable[[RoundReport], None]


def _build_client_models(ds: DemoDataset) -> List[pima_model.DiabetesPimaMLP]:
    models: List[pima_model.DiabetesPimaMLP] = []
    for _ in ds.partitions:
        m = pima_model.DiabetesPimaMLP()
        m.set_normalisation(ds.feat_mean, ds.feat_std)
        models.append(m)
    return models


def run_federated(
    *,
    strategy: str = "fedavg",
    num_rounds: int = DEFAULT_NUM_ROUNDS,
    local_epochs: int = DEFAULT_LOCAL_EPOCHS,
    learning_rate: float = DEFAULT_LR,
    batch_size: int = DEFAULT_BATCH_SIZE,
    fedprox_mu: float = DEFAULT_FEDPROX_MU,
    seed: int = 42,
    on_round_complete: Optional[RoundCallback] = None,
    cancel_event: Optional[threading.Event] = None,
) -> FederatedResult:
    """Run a federated training session and return the final metrics.

    After every round (1) updates each client's model with the freshly
    aggregated global weights, (2) collects per-client validation
    metrics, (3) evaluates the new global on the held-out test set, and
    (4) invokes ``on_round_complete`` with both. Honours
    ``cancel_event.is_set()`` between rounds so the user can stop a run
    cleanly without a half-written DB row.
    """
    if strategy not in {"fedavg", "fedprox"}:
        raise ValueError(f"Unknown strategy {strategy!r}")
    proximal_mu = fedprox_mu if strategy == "fedprox" else 0.0

    torch.manual_seed(seed)
    np.random.seed(seed)

    ds = get_dataset()
    client_models = _build_client_models(ds)

    # Global model (used solely for held-out test eval).
    global_model = pima_model.DiabetesPimaMLP()
    global_model.set_normalisation(ds.feat_mean, ds.feat_std)
    global_params = pima_model.get_parameters(global_model)

    rounds: List[RoundReport] = []
    final_metrics: Dict[str, float] = {}
    cancelled = False
    completed = 0

    for r in range(1, num_rounds + 1):
        if cancel_event is not None and cancel_event.is_set():
            cancelled = True
            break

        weighted_updates: List[tuple] = []
        per_client: List[Dict[str, float]] = []

        for partition, client_model in zip(ds.partitions, client_models):
            pima_model.set_parameters(client_model, global_params)
            last_loss = 0.0
            for _ in range(local_epochs):
                last_loss = pima_model.train_one_epoch(
                    client_model,
                    partition.X_train,
                    partition.y_train,
                    learning_rate=learning_rate,
                    batch_size=batch_size,
                    proximal_mu=proximal_mu,
                    global_params=global_params if proximal_mu > 0 else None,
                )
            new_params = pima_model.get_parameters(client_model)
            n = int(len(partition.y_train))
            weighted_updates.append((new_params, n))

            val_metrics = pima_model.evaluate(
                client_model, partition.X_val, partition.y_val
            )
            per_client.append(
                {
                    "client_id": partition.client_id,
                    "n_train": n,
                    "n_val": int(len(partition.y_val)),
                    "train_loss": float(last_loss),
                    "val_loss": float(val_metrics["loss"]),
                    "val_accuracy": float(val_metrics["accuracy"]),
                    "val_f1": float(val_metrics["f1"]),
                }
            )

        # FedAvg / FedProx aggregation (FedProx only differs in the local
        # training step; aggregation is identical).
        global_params = pima_model.average_parameters(weighted_updates)
        pima_model.set_parameters(global_model, global_params)

        global_eval = pima_model.evaluate(global_model, ds.X_test, ds.y_test)
        global_metrics = {
            "round_num": r,
            "loss": float(global_eval["loss"]),
            "accuracy": float(global_eval["accuracy"]),
            "f1": float(global_eval["f1"]),
            "precision": float(global_eval["precision"]),
            "recall": float(global_eval["recall"]),
            "n_test": int(global_eval["n"]),
        }
        report = RoundReport(
            round_num=r, per_client=per_client, global_metrics=global_metrics
        )
        rounds.append(report)
        completed = r
        final_metrics = {
            **global_metrics,
            "confusion": global_eval["confusion"],
        }
        if on_round_complete is not None:
            on_round_complete(report)

    return FederatedResult(
        final_metrics=final_metrics,
        rounds=rounds,
        cancelled=cancelled,
        num_rounds_completed=completed,
    )
