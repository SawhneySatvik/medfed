"""Partition a tag's cohort into per-hospital train/val sets for FL.

The partition is the boundary the FL story relies on: every hospital
trains on its own (X, y); only the model weights leave the tenant. This
module is the single place where we materialise that split.
"""

from __future__ import annotations

from typing import Dict, Tuple

import numpy as np
from sklearn.model_selection import train_test_split

from app.extensions import db
from app.fl.features import extract_features
from app.models.disease_tag import DiseaseTag
from app.models.patient import Patient
from app.models.patient_tag import PatientTag

Partition = Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]


def _stratified_split(X: np.ndarray, y: np.ndarray, val_fraction: float, seed: int) -> Partition:
    """Stratify when we have ≥2 examples per class; otherwise plain split."""
    n = len(y)
    if n < 4:
        # Too few rows — give everything to train, empty val.
        return X, y, X[:0], y[:0]

    classes, counts = np.unique(y, return_counts=True)
    can_stratify = len(classes) >= 2 and counts.min() >= 2 and val_fraction * n >= len(classes)
    stratify = y if can_stratify else None
    X_tr, X_va, y_tr, y_va = train_test_split(
        X, y, test_size=val_fraction, random_state=seed, stratify=stratify
    )
    return X_tr, y_tr, X_va, y_va


def build_partitions(
    disease_tag_id: int,
    *,
    min_per_client: int = 5,
    val_fraction: float = 0.25,
    seed: int = 42,
) -> Tuple[Dict[int, Partition], Dict[int, int]]:
    """Return (partitions_by_hospital, all_hospital_counts).

    `partitions_by_hospital` only contains hospitals that hit
    `min_per_client` after dropping unlabelled rows. `all_hospital_counts`
    includes the dropped hospitals too — the caller (runner) snapshots it
    onto `training_job.cohort_snapshot`.
    """
    tag = db.session.get(DiseaseTag, disease_tag_id)
    if tag is None:
        raise ValueError(f"Disease tag {disease_tag_id} not found")

    rows = (
        db.session.query(PatientTag, Patient)
        .join(Patient, PatientTag.patient_id == Patient.id)
        .filter(
            PatientTag.disease_tag_id == disease_tag_id,
            PatientTag.is_active.is_(True),
        )
        .all()
    )

    by_hospital: Dict[int, list] = {}
    raw_counts: Dict[int, int] = {}
    for pt, patient in rows:
        raw_counts[pt.hospital_id] = raw_counts.get(pt.hospital_id, 0) + 1
        vec, label = extract_features(patient, tag)
        if label is None:
            continue
        by_hospital.setdefault(pt.hospital_id, []).append((vec, label))

    partitions: Dict[int, Partition] = {}
    for hid, samples in by_hospital.items():
        if len(samples) < min_per_client:
            continue
        X = np.stack([v for v, _ in samples])
        y = np.array([lbl for _, lbl in samples], dtype=np.int64)
        partitions[hid] = _stratified_split(X, y, val_fraction, seed=seed + hid)

    return partitions, raw_counts


def stack_for_global_eval(
    partitions: Dict[int, Partition],
) -> Tuple[np.ndarray, np.ndarray]:
    """Concatenate every client's validation set for a global eval pass."""
    if not partitions:
        return np.zeros((0,), dtype=np.float32), np.zeros((0,), dtype=np.int64)
    Xs, ys = [], []
    for _, _, X_val, y_val in partitions.values():
        Xs.append(X_val)
        ys.append(y_val)
    return np.concatenate(Xs, axis=0), np.concatenate(ys, axis=0)
