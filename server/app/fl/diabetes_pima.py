"""DiabetesPimaMLP — binary classifier for the Pima Indians Diabetes dataset.

Used **only** by the super-admin FL demo (Phase 3.6). Lives alongside the
production `SeverityMLP` but is fully isolated:

- Different input dim (8 features, not 16)
- Different output dim (2 classes, not 4)
- Different normalisation (computed from the training set, not clinical priors)
- Different downstream eval (returns a 2x2 confusion matrix)

Mirrors the existing `fl/model.py` API surface (`get_parameters`,
`set_parameters`, `train_one_epoch`, `evaluate`) so the runner code can stay
parallel and the FedProx proximal-term plumbing transfers verbatim.
"""

from __future__ import annotations

from typing import List, Sequence, Tuple

import numpy as np
import torch
import torch.nn as nn
from torch.utils.data import DataLoader, TensorDataset

INPUT_DIM = 8
NUM_CLASSES = 2
HIDDEN_DIMS: Tuple[int, int] = (32, 16)


class DiabetesPimaMLP(nn.Module):
    """Tiny MLP: 8 -> 32 -> 16 -> 2.

    Normalisation buffers are **set externally** by the caller after
    computing mean/std from the global training set — this is the key
    detail that keeps FedAvg stable. Every client's model uses the
    identical normalisation so aggregated weights remain meaningful.
    """

    def __init__(
        self,
        in_dim: int = INPUT_DIM,
        hidden_dims: Sequence[int] = HIDDEN_DIMS,
        out_dim: int = NUM_CLASSES,
        dropout: float = 0.1,
    ):
        super().__init__()
        # Buffers, not parameters — excluded from FedAvg aggregation.
        self.register_buffer("feat_mean", torch.zeros(in_dim, dtype=torch.float32))
        self.register_buffer("feat_scale", torch.ones(in_dim, dtype=torch.float32))

        layers: List[nn.Module] = []
        prev = in_dim
        for h in hidden_dims:
            layers += [nn.Linear(prev, h), nn.ReLU(), nn.Dropout(dropout)]
            prev = h
        layers.append(nn.Linear(prev, out_dim))
        self.net = nn.Sequential(*layers)

    def set_normalisation(self, mean: np.ndarray, std: np.ndarray) -> None:
        if mean.shape != (INPUT_DIM,) or std.shape != (INPUT_DIM,):
            raise ValueError(f"Expected ({INPUT_DIM},) shaped stats")
        with torch.no_grad():
            self.feat_mean.copy_(torch.from_numpy(mean.astype(np.float32)))
            # Guard against zero-variance features.
            safe = np.where(std < 1e-6, 1.0, std).astype(np.float32)
            self.feat_scale.copy_(torch.from_numpy(safe))

    def forward(self, x: torch.Tensor) -> torch.Tensor:  # type: ignore[override]
        x = (x - self.feat_mean) / self.feat_scale
        return self.net(x)


# ── Parameter exchange (identical contract to fl/model.py) ────────────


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
    if not weighted_params:
        raise ValueError("No client parameters to aggregate")
    total = float(sum(n for _, n in weighted_params)) or 1.0
    accum = [np.zeros_like(p) for p in weighted_params[0][0]]
    for params, n in weighted_params:
        w = n / total
        for i, p in enumerate(params):
            accum[i] += w * p
    return accum


# ── Training / evaluation ─────────────────────────────────────────────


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
    weight_decay: float = 1e-4,
) -> float:
    model.train()
    loader = _make_loader(X, y, batch_size=batch_size, shuffle=True)
    optimiser = torch.optim.Adam(
        model.parameters(), lr=learning_rate, weight_decay=weight_decay
    )
    loss_fn = nn.CrossEntropyLoss()

    proximal_targets = None
    if proximal_mu > 0 and global_params is not None:
        device = next(model.parameters()).device
        proximal_targets = [
            torch.from_numpy(g.copy()).to(device) for g in global_params
        ]

    total_loss = 0.0
    n_batches = 0
    for xb, yb in loader:
        optimiser.zero_grad()
        logits = model(xb)
        loss = loss_fn(logits, yb)
        if proximal_targets is not None:
            prox = torch.zeros((), device=loss.device)
            # Only iterate over learnable params (proximal_targets is in
            # the same order as model.parameters()).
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
    """Return loss + accuracy + macro-F1 + precision + recall + 2x2 confusion."""
    model.eval()
    if len(X) == 0:
        return {
            "loss": 0.0,
            "accuracy": 0.0,
            "f1": 0.0,
            "precision": 0.0,
            "recall": 0.0,
            "confusion": [[0, 0], [0, 0]],
            "n": 0,
        }
    xb = torch.from_numpy(X.astype(np.float32))
    yb = torch.from_numpy(y.astype(np.int64))
    logits = model(xb)
    loss = float(nn.CrossEntropyLoss()(logits, yb).item())
    preds = logits.argmax(dim=1).cpu().numpy()
    y_arr = y.astype(np.int64)
    correct = int((preds == y_arr).sum())
    accuracy = correct / len(y_arr)

    # Binary confusion: [[TN, FP], [FN, TP]] with positive=1.
    tn = int(((preds == 0) & (y_arr == 0)).sum())
    fp = int(((preds == 1) & (y_arr == 0)).sum())
    fn = int(((preds == 0) & (y_arr == 1)).sum())
    tp = int(((preds == 1) & (y_arr == 1)).sum())

    precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    f1 = (
        2 * precision * recall / (precision + recall)
        if (precision + recall) > 0
        else 0.0
    )

    return {
        "loss": loss,
        "accuracy": float(accuracy),
        "f1": float(f1),
        "precision": float(precision),
        "recall": float(recall),
        "confusion": [[tn, fp], [fn, tp]],
        "n": int(len(y_arr)),
    }


@torch.no_grad()
def predict_proba(model: nn.Module, X: np.ndarray) -> np.ndarray:
    model.eval()
    xb = torch.from_numpy(X.astype(np.float32))
    return torch.softmax(model(xb), dim=1).cpu().numpy()
