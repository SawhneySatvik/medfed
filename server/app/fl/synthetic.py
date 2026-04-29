"""Deterministic synthetic data bootstrap for FL training.

Real consultation/lab fields are sparse in the seeded demo data, so to make
federated training meaningful we synthesise a stable feature payload per
(patient, disease_tag) pair. The payload is deterministic — seeded by a
hash of (patient.id, disease_tag.id) — so repeated seed runs produce the
same vectors and labels. This matters: the FL convergence story in the
FYP report depends on partitions being reproducible across runs.

The synthetic payload is persisted on the patient record under
`Patient.medical_history["fl_synthetic"][<tag_slug>]`. Reading it back at
training time is the job of `app.fl.features.extract_features`.

Important: these are **not** clinical features and must not drive any
real care decision. The labels are derived from a controlled linear
combination of the features so that an MLP can actually learn the
mapping — this lets us demo FL convergence without claiming clinical
efficacy. The FYP report should call this out plainly.
"""

from __future__ import annotations

import hashlib
from typing import Any, Dict

import numpy as np

# Per-tag bias on the latent severity score so different cohorts trend
# differently — diabetes_t2 sits a bit higher (sicker average), copd
# higher still, asthma a bit milder, etc. Tag slugs that aren't listed
# fall back to 0.0 (neutral).
TAG_SEVERITY_BIAS: Dict[str, float] = {
    "diabetes_t2": 0.10,
    "diabetes_t1": 0.12,
    "hypertension": 0.05,
    "ihd": 0.20,
    "mi_history": 0.25,
    "stroke_history": 0.22,
    "copd": 0.15,
    "asthma": 0.00,
    "ckd": 0.18,
    "obesity": 0.08,
}

SEVERITY_LABELS = ("low", "medium", "high", "critical")


def _seed_for(patient_id: int, disease_tag_id: int) -> int:
    """Stable 32-bit seed for numpy RandomState."""
    digest = hashlib.sha1(f"{patient_id}:{disease_tag_id}".encode()).digest()
    return int.from_bytes(digest[:4], "big")


def _bucket_severity(score: float) -> int:
    """Map a continuous severity score onto the 4-class enum.

    Thresholds chosen so that with the default tag biases the seeded
    cohorts produce a healthy mix of all four classes (no degenerate
    single-class cohorts that would make FL meaningless).
    """
    if score < -0.10:
        return 0  # low
    if score < 0.30:
        return 1  # medium
    if score < 0.65:
        return 2  # high
    return 3  # critical


def generate_for(patient_id: int, disease_tag_id: int, tag_slug: str) -> Dict[str, Any]:
    """Build the deterministic synthetic payload for one (patient, tag) row."""
    rng = np.random.default_rng(_seed_for(patient_id, disease_tag_id))
    bias = TAG_SEVERITY_BIAS.get(tag_slug, 0.0)

    age = float(rng.uniform(20, 90))
    gender_male = bool(rng.integers(0, 2))
    bp_systolic = float(rng.normal(135 if bias > 0.1 else 122, 14))
    bp_diastolic = float(rng.normal(85 if bias > 0.1 else 78, 9))
    heart_rate = float(rng.normal(82, 11))
    spo2 = float(np.clip(rng.normal(97 - 4 * bias, 1.5), 80, 100))
    temp_c = float(rng.normal(36.8, 0.4))
    bmi = float(rng.normal(28 + 6 * bias, 4))
    glucose = float(rng.normal(115 + 50 * bias, 28))
    creatinine = float(np.clip(rng.normal(1.0 + 0.6 * bias, 0.4), 0.4, 4.5))
    hba1c = float(np.clip(rng.normal(6.0 + 1.5 * bias, 0.9), 4.0, 13.0))
    smoker = bool(rng.random() < (0.15 + 0.4 * bias))
    alcohol = bool(rng.random() < 0.20)
    num_consultations = int(rng.integers(0, 8))
    allergy_count = int(rng.integers(0, 4))

    # Latent severity score: a noisy linear combo of clinical features +
    # tag-specific bias. Coefficients picked so age, BP, BMI, glucose,
    # HbA1c, and creatinine each carry signal — i.e. a small MLP should
    # be able to recover the relationship.
    latent = (
        0.20 * (age - 50) / 30
        + 0.20 * (bp_systolic - 120) / 25
        + 0.15 * (bmi - 25) / 8
        + 0.20 * (glucose - 100) / 50
        + 0.20 * (hba1c - 6.0) / 2.0
        + 0.15 * (creatinine - 1.0) / 0.5
        + 0.10 * (1 if smoker else 0)
        - 0.10 * (spo2 - 97) / 3
        + bias
        + float(rng.normal(0, 0.08))
    )
    severity = _bucket_severity(latent)

    return {
        "schema_version": 1,
        "vitals": {
            "bp_systolic": round(bp_systolic, 1),
            "bp_diastolic": round(bp_diastolic, 1),
            "heart_rate": round(heart_rate, 1),
            "spo2": round(spo2, 1),
            "temp_c": round(temp_c, 2),
            "bmi": round(bmi, 1),
        },
        "labs": {
            "glucose_mg_dl": round(glucose, 1),
            "creatinine_mg_dl": round(creatinine, 2),
            "hba1c_pct": round(hba1c, 2),
        },
        "demographics": {
            "age_years": round(age, 1),
            "gender_male": gender_male,
        },
        "history": {
            "smoker": smoker,
            "alcohol": alcohol,
            "num_consultations": num_consultations,
            "allergy_count": allergy_count,
        },
        "label": int(severity),
        "label_name": SEVERITY_LABELS[severity],
    }


def bootstrap_for_patient_tag(patient, disease_tag, *, force: bool = False) -> Dict[str, Any]:
    """Ensure a synthetic payload exists on `patient.medical_history`.

    Returns the payload (existing or newly generated). When `force=True`
    the payload is regenerated from scratch — useful if `TAG_SEVERITY_BIAS`
    is tuned and we want fresh labels.
    """
    history = dict(patient.medical_history or {})
    bucket = dict(history.get("fl_synthetic", {}))

    if not force and disease_tag.slug in bucket:
        return bucket[disease_tag.slug]

    payload = generate_for(patient.id, disease_tag.id, disease_tag.slug)
    bucket[disease_tag.slug] = payload
    history["fl_synthetic"] = bucket
    patient.medical_history = history  # SQLAlchemy will pick up the rebound dict
    return payload
