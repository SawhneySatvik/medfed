"""SeverityMLP — small PyTorch classifier for 4-class disease severity.

Designed to converge fast on tabular synthetic data so the FL demo finishes
in seconds, not minutes. Architecture is intentionally tiny — the FYP
narrative is *infrastructure for federated training*, not a clinical SOTA.
"""

from __future__ import annotations

from typing import List, Sequence, Tuple

import numpy as np
import torch
import torch.nn as nn
from torch.utils.data import DataLoader, TensorDataset

from app.fl.features import FEATURE_DIM, FEATURE_NAMES

NUM_CLASSES = 4
HIDDEN_DIMS: Tuple[int, int] = (128, 64)

# Hand-set feature centres + scales from clinical priors. Fixed (not
# learned from data) so they don't leak per-hospital statistics — every
# client uses the exact same normalisation, which is one of the things
# that makes federated training stable. Order must match FEATURE_NAMES.
_CLINICAL_PRIORS = {
    "age_years": (50.0, 20.0),
    "gender_male": (0.5, 0.5),
    "bp_systolic": (125.0, 20.0),
    "bp_diastolic": (80.0, 12.0),
    "heart_rate": (78.0, 12.0),
    "spo2": (96.0, 3.0),
    "temp_c": (36.8, 0.5),
    "bmi": (27.0, 5.0),
    "glucose_mg_dl": (110.0, 35.0),
    "creatinine_mg_dl": (1.1, 0.5),
    "hba1c_pct": (6.0, 1.5),
    "smoker": (0.2, 0.4),
    "alcohol": (0.2, 0.4),
    "num_consultations": (3.0, 2.5),
    "allergy_count": (1.0, 1.5),
    "comorbidity_count": (0.5, 1.0),
}
FEATURE_MEAN = np.array(
    [_CLINICAL_PRIORS[name][0] for name in FEATURE_NAMES], dtype=np.float32
)
FEATURE_SCALE = np.array(
    [_CLINICAL_PRIORS[name][1] for name in FEATURE_NAMES], dtype=np.float32
)


class SeverityMLP(nn.Module):
    def __init__(
        self,
        in_dim: int = FEATURE_DIM,
        hidden_dims: Sequence[int] = HIDDEN_DIMS,
        out_dim: int = NUM_CLASSES,
        dropout: float = 0.1,
    ):
        super().__init__()
        # Fixed normalisation buffers — not parameters, so they don't
        # participate in FedAvg aggregation. Identical across all clients.
        self.register_buffer("feat_mean", torch.from_numpy(FEATURE_MEAN.copy()))
        self.register_buffer("feat_scale", torch.from_numpy(FEATURE_SCALE.copy()))

        layers: List[nn.Module] = []
        prev = in_dim
        for h in hidden_dims:
            layers += [nn.Linear(prev, h), nn.ReLU(), nn.Dropout(dropout)]
            prev = h
        layers.append(nn.Linear(prev, out_dim))
        self.net = nn.Sequential(*layers)

    def forward(self, x: torch.Tensor) -> torch.Tensor:  # type: ignore[override]
        x = (x - self.feat_mean) / self.feat_scale
        return self.net(x)


# ── Parameter exchange (NumPyClient-style) ─────────────────────────────


def get_parameters(model: nn.Module) -> List[np.ndarray]:
    return [p.detach().cpu().numpy().copy() for p in model.parameters()]


def set_parameters(model: nn.Module, params: Sequence[np.ndarray]) -> None:
    if len(params) != sum(1 for _ in model.parameters()):
        raise ValueError("Parameter count mismatch")
    with torch.no_grad():
        for tensor, arr in zip(model.parameters(), params):
            tensor.copy_(torch.from_numpy(arr).to(tensor.device).to(tensor.dtype))


def average_parameters(
    weighted_params: Sequence[Tuple[List[np.ndarray], int]],
) -> List[np.ndarray]:
    """Standard FedAvg aggregation weighted by num_examples per client."""
    if not weighted_params:
        raise ValueError("No client parameters to aggregate")
    total = float(sum(n for _, n in weighted_params)) or 1.0
    accum = [np.zeros_like(p) for p in weighted_params[0][0]]
    for params, n in weighted_params:
        w = n / total
        for i, p in enumerate(params):
            accum[i] += w * p
    return accum


# ── Local training / evaluation ────────────────────────────────────────


def _make_loader(
    X: np.ndarray, y: np.ndarray, batch_size: int, shuffle: bool
) -> DataLoader:
    ds = TensorDataset(
        torch.from_numpy(X.astype(np.float32)),
        torch.from_numpy(y.astype(np.int64)),
    )
    return DataLoader(ds, batch_size=batch_size, shuffle=shuffle)


def train_one_epoch(
    model: nn.Module,
    X: np.ndarray,
    y: np.ndarray,
    *,
    learning_rate: float,
    batch_size: int,
    proximal_mu: float = 0.0,
    global_params: Sequence[np.ndarray] | None = None,
) -> float:
    """Run a single training epoch. Returns mean loss.

    `proximal_mu > 0` adds the FedProx proximal regulariser pulling local
    weights toward `global_params` (the round's starting weights).
    """
    model.train()
    loader = _make_loader(X, y, batch_size=batch_size, shuffle=True)
    optimiser = torch.optim.Adam(model.parameters(), lr=learning_rate)
    loss_fn = nn.CrossEntropyLoss()

    proximal_targets = None
    if proximal_mu > 0 and global_params is not None:
        proximal_targets = [
            torch.from_numpy(g.copy()).to(next(model.parameters()).device)
            for g in global_params
        ]

    total_loss = 0.0
    n_batches = 0
    for xb, yb in loader:
        optimiser.zero_grad()
        logits = model(xb)
        loss = loss_fn(logits, yb)
        if proximal_targets is not None:
            prox = torch.zeros((), device=loss.device)
            for p, g in zip(model.parameters(), proximal_targets):
                prox = prox + ((p - g) ** 2).sum()
            loss = loss + 0.5 * proximal_mu * prox
        loss.backward()
        optimiser.step()
        total_loss += float(loss.item())
        n_batches += 1
    return total_loss / max(n_batches, 1)


@torch.no_grad()
def evaluate(model: nn.Module, X: np.ndarray, y: np.ndarray) -> dict:
    """Return loss + accuracy + macro-F1 on (X, y)."""
    model.eval()
    if len(X) == 0:
        return {"loss": 0.0, "accuracy": 0.0, "f1_macro": 0.0, "n": 0}
    xb = torch.from_numpy(X.astype(np.float32))
    yb = torch.from_numpy(y.astype(np.int64))
    logits = model(xb)
    loss = float(nn.CrossEntropyLoss()(logits, yb).item())
    preds = logits.argmax(dim=1).cpu().numpy()
    correct = (preds == y).sum()
    accuracy = float(correct) / len(y)

    # Macro-F1 (one-vs-rest, class-imbalance aware) — implemented inline
    # to avoid pulling sklearn into a hot path.
    f1s = []
    for c in range(NUM_CLASSES):
        tp = int(((preds == c) & (y == c)).sum())
        fp = int(((preds == c) & (y != c)).sum())
        fn = int(((preds != c) & (y == c)).sum())
        if tp + fp == 0 or tp + fn == 0:
            continue
        prec = tp / (tp + fp)
        rec = tp / (tp + fn)
        f1 = 2 * prec * rec / (prec + rec) if (prec + rec) > 0 else 0.0
        f1s.append(f1)
    f1_macro = float(np.mean(f1s)) if f1s else 0.0
    return {
        "loss": loss,
        "accuracy": accuracy,
        "f1_macro": f1_macro,
        "n": int(len(y)),
    }


@torch.no_grad()
def predict_proba(model: nn.Module, X: np.ndarray) -> np.ndarray:
    """Softmax probabilities used downstream by inference (sub-phase 2E)."""
    model.eval()
    xb = torch.from_numpy(X.astype(np.float32))
    return torch.softmax(model(xb), dim=1).cpu().numpy()
