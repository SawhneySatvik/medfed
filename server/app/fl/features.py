"""Feature extraction — turn (patient, disease_tag) into a fixed-dim vector + label.

The schema is frozen so the FL model definition in 2D can rely on a
constant input dimension. Adding a feature is a breaking change for any
already-trained model — bump the schema version and retrain.

Source priority for each field:
  1. Real value off the patient / latest consultation if present.
  2. Synthetic payload at `medical_history["fl_synthetic"][<slug>]`.
  3. Median fallback constant (kept conservative).

This module is intentionally side-effect free: it only reads. To
populate synthetic data, call `synthetic.bootstrap_for_patient_tag`
during seeding (see scripts/seed.py).
"""

from __future__ import annotations

from datetime import date
from typing import Any, Dict, Optional, Tuple

import numpy as np

# Frozen feature order. Changing this list requires a schema_version bump
# and full re-training of any persisted model.
FEATURE_NAMES: Tuple[str, ...] = (
    "age_years",
    "gender_male",
    "bp_systolic",
    "bp_diastolic",
    "heart_rate",
    "spo2",
    "temp_c",
    "bmi",
    "glucose_mg_dl",
    "creatinine_mg_dl",
    "hba1c_pct",
    "smoker",
    "alcohol",
    "num_consultations",
    "allergy_count",
    "comorbidity_count",
)
FEATURE_DIM: int = len(FEATURE_NAMES)
SCHEMA_VERSION: int = 1

# Conservative medians for missing values — picked from typical adult ranges.
_DEFAULTS: Dict[str, float] = {
    "age_years": 45.0,
    "gender_male": 0.0,
    "bp_systolic": 120.0,
    "bp_diastolic": 80.0,
    "heart_rate": 75.0,
    "spo2": 97.0,
    "temp_c": 36.8,
    "bmi": 25.0,
    "glucose_mg_dl": 100.0,
    "creatinine_mg_dl": 1.0,
    "hba1c_pct": 5.5,
    "smoker": 0.0,
    "alcohol": 0.0,
    "num_consultations": 0.0,
    "allergy_count": 0.0,
    "comorbidity_count": 0.0,
}


def _age_from_dob(dob) -> Optional[float]:
    if dob is None:
        return None
    try:
        today = date.today()
        years = today.year - dob.year - (
            (today.month, today.day) < (dob.month, dob.day)
        )
        return float(years)
    except Exception:
        return None


def _coerce(value, default: float) -> float:
    if value is None:
        return default
    if isinstance(value, bool):
        return 1.0 if value else 0.0
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _synthetic_for(patient, tag_slug: str) -> Optional[Dict[str, Any]]:
    history = patient.medical_history or {}
    bucket = history.get("fl_synthetic")
    if not isinstance(bucket, dict):
        return None
    payload = bucket.get(tag_slug)
    return payload if isinstance(payload, dict) else None


def _comorbidity_count(patient, current_tag_id: Optional[int]) -> float:
    """Number of *other* active disease tags on the patient."""
    try:
        # patient.tags is `lazy="dynamic"` so this returns a Query.
        q = patient.tags.filter_by(is_active=True)
        rows = q.all()
        if current_tag_id is None:
            return float(len(rows))
        return float(sum(1 for r in rows if r.disease_tag_id != current_tag_id))
    except Exception:
        return 0.0


def extract_features(
    patient,
    disease_tag,
) -> Tuple[np.ndarray, Optional[int]]:
    """Build a (FEATURE_DIM,) float32 vector + severity label for a patient/tag.

    Returns `(vec, label)`. `label` is `None` when neither real outcome
    data nor a synthetic payload exists — caller decides whether to drop
    the row or proceed unlabelled (training cannot use unlabelled rows).
    """
    synth = _synthetic_for(patient, disease_tag.slug) or {}
    syn_vitals = synth.get("vitals", {})
    syn_labs = synth.get("labs", {})
    syn_demo = synth.get("demographics", {})
    syn_hist = synth.get("history", {})

    real_age = _age_from_dob(getattr(patient, "date_of_birth", None))
    real_gender_male = (
        1.0 if getattr(patient, "gender", None) == "male" else
        (0.0 if getattr(patient, "gender", None) is not None else None)
    )
    real_allergy_count = (
        len(patient.allergies) if isinstance(patient.allergies, list) else None
    )

    raw = {
        "age_years": real_age if real_age is not None else syn_demo.get("age_years"),
        "gender_male": (
            real_gender_male if real_gender_male is not None
            else (1.0 if syn_demo.get("gender_male") else 0.0 if "gender_male" in syn_demo else None)
        ),
        "bp_systolic": syn_vitals.get("bp_systolic"),
        "bp_diastolic": syn_vitals.get("bp_diastolic"),
        "heart_rate": syn_vitals.get("heart_rate"),
        "spo2": syn_vitals.get("spo2"),
        "temp_c": syn_vitals.get("temp_c"),
        "bmi": syn_vitals.get("bmi"),
        "glucose_mg_dl": syn_labs.get("glucose_mg_dl"),
        "creatinine_mg_dl": syn_labs.get("creatinine_mg_dl"),
        "hba1c_pct": syn_labs.get("hba1c_pct"),
        "smoker": syn_hist.get("smoker"),
        "alcohol": syn_hist.get("alcohol"),
        "num_consultations": syn_hist.get("num_consultations"),
        "allergy_count": (
            real_allergy_count
            if real_allergy_count is not None
            else syn_hist.get("allergy_count")
        ),
        "comorbidity_count": _comorbidity_count(patient, disease_tag.id),
    }

    vec = np.array(
        [_coerce(raw[name], _DEFAULTS[name]) for name in FEATURE_NAMES],
        dtype=np.float32,
    )
    label = synth.get("label")
    label = int(label) if isinstance(label, int) else None
    return vec, label


def feature_dim() -> int:
    """Stable accessor for callers that don't want to import the constant."""
    return FEATURE_DIM
