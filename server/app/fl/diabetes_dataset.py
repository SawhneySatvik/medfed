"""Pima Indians Diabetes dataset loader + non-IID partitioner.

Used by the super-admin FL demo only. The CSV at
``server/data/diabetes.csv`` is the classic 768-row Kaggle/UCI fixture with
8 features + binary outcome.

Key design notes:

- **Zero-as-missing imputation** — Glucose, BloodPressure, SkinThickness,
  Insulin, BMI cannot legitimately be 0 in living humans. Naive ingestion
  drops centralised accuracy by ~13pp. We median-impute these columns
  using **training-set medians only** (no test leakage).
- **Stratified train/test split** — preserves the ~35% positive rate.
- **Non-IID partition by Age tertile** — each of the 3 simulated hospitals
  gets a disjoint age bucket. Easy to narrate ("hospital A serves
  elderly patients") and creates real non-IID skew without contrived
  label imbalance.
- **Shared global normalisation** — mean/std are computed on the full
  training set and pushed into every client's model. If we used per-client
  stats, FedAvg would aggregate weights trained against incompatible
  feature scales and convergence would collapse.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import List, Tuple

import numpy as np

FEATURE_NAMES = (
    "Pregnancies",
    "Glucose",
    "BloodPressure",
    "SkinThickness",
    "Insulin",
    "BMI",
    "DiabetesPedigreeFunction",
    "Age",
)
LABEL_NAME = "Outcome"
ZERO_AS_MISSING_COLS = ("Glucose", "BloodPressure", "SkinThickness", "Insulin", "BMI")
DEFAULT_CSV_PATH = (
    Path(__file__).resolve().parent.parent.parent / "data" / "diabetes.csv"
)
DEFAULT_NUM_CLIENTS = 3
DEFAULT_SEED = 42
DEFAULT_TEST_FRAC = 0.15


@dataclass(frozen=True)
class ClientPartition:
    client_id: int  # 0-indexed simulated-hospital id
    label: str  # human-friendly label, e.g., "Hospital A — younger cohort"
    X_train: np.ndarray
    y_train: np.ndarray
    X_val: np.ndarray
    y_val: np.ndarray
    age_min: int
    age_max: int


@dataclass(frozen=True)
class DemoDataset:
    feature_names: Tuple[str, ...]
    X_train_full: np.ndarray  # pooled training features (post-imputation)
    y_train_full: np.ndarray
    X_test: np.ndarray  # held-out test set (~15% of total)
    y_test: np.ndarray
    partitions: List[ClientPartition]
    feat_mean: np.ndarray  # global normalisation stats from X_train_full
    feat_std: np.ndarray
    total_rows: int
    positive_rate: float  # full-dataset positive rate


# ── CSV loading ──────────────────────────────────────────────────────


def load_pima_csv(path: Path | str = DEFAULT_CSV_PATH) -> Tuple[np.ndarray, np.ndarray]:
    """Load the raw CSV. Returns ``(X, y)`` as float32 / int64 arrays.

    Does **not** impute or split — that's the caller's job via
    :func:`build_demo_dataset`.
    """
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(
            f"Pima dataset not found at {p}. Drop diabetes.csv into server/data/."
        )
    raw = np.genfromtxt(p, delimiter=",", skip_header=1, dtype=np.float64)
    if raw.ndim != 2 or raw.shape[1] != len(FEATURE_NAMES) + 1:
        raise ValueError(
            f"Unexpected Pima CSV shape {raw.shape}; expected (n, "
            f"{len(FEATURE_NAMES) + 1})"
        )
    X = raw[:, :-1].astype(np.float32)
    y = raw[:, -1].astype(np.int64)
    return X, y


def _impute_zero_missing(
    X_train: np.ndarray, X_test: np.ndarray
) -> Tuple[np.ndarray, np.ndarray]:
    """Replace 0s in the zero-as-missing columns with training-set medians."""
    X_train = X_train.copy()
    X_test = X_test.copy()
    for col_name in ZERO_AS_MISSING_COLS:
        col_idx = FEATURE_NAMES.index(col_name)
        train_col = X_train[:, col_idx]
        nonzero = train_col[train_col > 0]
        median = float(np.median(nonzero)) if len(nonzero) else 0.0
        X_train[X_train[:, col_idx] == 0, col_idx] = median
        X_test[X_test[:, col_idx] == 0, col_idx] = median
    return X_train, X_test


def _stratified_split(
    X: np.ndarray, y: np.ndarray, *, test_frac: float, seed: int
) -> Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    rng = np.random.default_rng(seed)
    indices_by_class = {c: np.where(y == c)[0] for c in np.unique(y)}
    train_idx: List[int] = []
    test_idx: List[int] = []
    for c, idx in indices_by_class.items():
        idx = idx.copy()
        rng.shuffle(idx)
        n_test = max(1, int(round(len(idx) * test_frac)))
        test_idx.extend(idx[:n_test].tolist())
        train_idx.extend(idx[n_test:].tolist())
    train_idx_arr = np.array(sorted(train_idx))
    test_idx_arr = np.array(sorted(test_idx))
    return X[train_idx_arr], y[train_idx_arr], X[test_idx_arr], y[test_idx_arr]


# ── Non-IID partition ─────────────────────────────────────────────────


def _age_tertile_partition(
    X: np.ndarray, y: np.ndarray, *, num_clients: int, seed: int
) -> List[Tuple[np.ndarray, np.ndarray, int, int]]:
    """Split rows into ``num_clients`` cohorts by Age tertile.

    Returns a list of ``(X_i, y_i, age_min, age_max)`` per client.
    Within each tertile the order is shuffled deterministically so a
    further train/val split feels random.
    """
    age_idx = FEATURE_NAMES.index("Age")
    ages = X[:, age_idx]
    # Use quantiles (not raw min/max) so each shard is roughly balanced
    # in size — important when ages are right-skewed (most patients < 35).
    boundaries = np.quantile(ages, np.linspace(0, 1, num_clients + 1))
    boundaries[0] = boundaries[0] - 1.0  # ensure lowest age is included
    boundaries[-1] = boundaries[-1] + 1.0  # and highest

    rng = np.random.default_rng(seed)
    shards: List[Tuple[np.ndarray, np.ndarray, int, int]] = []
    for i in range(num_clients):
        lo, hi = boundaries[i], boundaries[i + 1]
        mask = (ages >= lo) & (ages < hi)
        idx = np.where(mask)[0]
        rng.shuffle(idx)
        shard_X = X[idx]
        shard_y = y[idx]
        if len(shard_X) == 0:
            shards.append((shard_X, shard_y, 0, 0))
            continue
        a_min = int(shard_X[:, age_idx].min())
        a_max = int(shard_X[:, age_idx].max())
        shards.append((shard_X, shard_y, a_min, a_max))
    return shards


def _split_train_val(
    X: np.ndarray, y: np.ndarray, *, val_frac: float, seed: int
) -> Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    if len(X) < 4:
        # Edge case for tiny shards — return same data for train and val so
        # downstream evaluate() doesn't choke.
        return X, y, X, y
    rng = np.random.default_rng(seed)
    idx = np.arange(len(X))
    rng.shuffle(idx)
    n_val = max(1, int(round(len(X) * val_frac)))
    val_idx = idx[:n_val]
    train_idx = idx[n_val:]
    return X[train_idx], y[train_idx], X[val_idx], y[val_idx]


# ── Public entry point ────────────────────────────────────────────────


def build_demo_dataset(
    *,
    csv_path: Path | str = DEFAULT_CSV_PATH,
    num_clients: int = DEFAULT_NUM_CLIENTS,
    seed: int = DEFAULT_SEED,
    test_frac: float = DEFAULT_TEST_FRAC,
    client_val_frac: float = 0.20,
) -> DemoDataset:
    """One-shot pipeline: load → split → impute → partition → normalise.

    The result is fully deterministic for a given ``seed``. Callers (the
    runner + service layer) should treat the returned dataclass as
    read-only and cache it at module level.
    """
    X_raw, y_raw = load_pima_csv(csv_path)
    total = int(len(X_raw))
    pos_rate = float(np.mean(y_raw))

    X_train_raw, y_train, X_test_raw, y_test = _stratified_split(
        X_raw, y_raw, test_frac=test_frac, seed=seed
    )
    X_train, X_test = _impute_zero_missing(X_train_raw, X_test_raw)

    # Global normalisation from the pooled training set ONLY.
    feat_mean = X_train.mean(axis=0)
    feat_std = X_train.std(axis=0)

    # Non-IID partition over the imputed training set.
    shards = _age_tertile_partition(
        X_train, y_train, num_clients=num_clients, seed=seed
    )

    partitions: List[ClientPartition] = []
    labels = ["Hospital A", "Hospital B", "Hospital C", "Hospital D", "Hospital E"]
    descriptors = [
        "younger cohort",
        "middle-aged cohort",
        "older cohort",
        "additional cohort",
        "additional cohort",
    ]
    for i, (shard_X, shard_y, a_min, a_max) in enumerate(shards):
        Xtr, ytr, Xv, yv = _split_train_val(
            shard_X, shard_y, val_frac=client_val_frac, seed=seed + i
        )
        label = (
            f"{labels[i] if i < len(labels) else f'Hospital {i+1}'}"
            f" — {descriptors[i] if i < len(descriptors) else 'cohort'}"
        )
        partitions.append(
            ClientPartition(
                client_id=i,
                label=label,
                X_train=Xtr,
                y_train=ytr,
                X_val=Xv,
                y_val=yv,
                age_min=a_min,
                age_max=a_max,
            )
        )

    return DemoDataset(
        feature_names=FEATURE_NAMES,
        X_train_full=X_train,
        y_train_full=y_train,
        X_test=X_test,
        y_test=y_test,
        partitions=partitions,
        feat_mean=feat_mean.astype(np.float32),
        feat_std=feat_std.astype(np.float32),
        total_rows=total,
        positive_rate=pos_rate,
    )


def summarise_partitions(ds: DemoDataset) -> List[dict]:
    """Compact per-client summary used by the dataset endpoint."""
    glucose_idx = FEATURE_NAMES.index("Glucose")
    out: List[dict] = []
    for p in ds.partitions:
        n_total = int(len(p.y_train) + len(p.y_val))
        full_y = np.concatenate([p.y_train, p.y_val]) if n_total else np.array([])
        full_X = (
            np.concatenate([p.X_train, p.X_val], axis=0)
            if n_total
            else np.zeros((0, len(FEATURE_NAMES)), dtype=np.float32)
        )
        n_positive = int((full_y == 1).sum()) if n_total else 0
        glucose_mean = (
            float(full_X[:, glucose_idx].mean()) if n_total else 0.0
        )
        out.append(
            {
                "client_id": p.client_id,
                "label": p.label,
                "n_total": n_total,
                "n_train": int(len(p.y_train)),
                "n_val": int(len(p.y_val)),
                "n_positive": n_positive,
                "n_negative": n_total - n_positive,
                "positive_rate": (n_positive / n_total) if n_total else 0.0,
                "age_min": p.age_min,
                "age_max": p.age_max,
                "glucose_mean": glucose_mean,
            }
        )
    return out
