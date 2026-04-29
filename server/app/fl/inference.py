"""Score a completed training job's cohort and write `RiskFlag` rows.

Reads back the persisted PyTorch state, runs argmax + softmax over each
cohort patient's feature vector, and emits one `RiskFlag` per patient
with severity = predicted class. Re-applying the same model is
idempotent: prior flags written by the same `model_version` are
deactivated and replaced.
"""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import List, Tuple

import numpy as np
import torch

from app.extensions import db
from app.fl import model as model_module
from app.fl.features import extract_features
from app.models.disease_tag import DiseaseTag
from app.models.enums import RiskSeverity
from app.models.patient import Patient
from app.models.patient_tag import PatientTag
from app.models.risk_flag import RiskFlag
from app.models.training_job import TrainingJob

SEVERITY_FROM_CLASS = (
    RiskSeverity.LOW.value,
    RiskSeverity.MEDIUM.value,
    RiskSeverity.HIGH.value,
    RiskSeverity.CRITICAL.value,
)


def _load_model(path: str) -> torch.nn.Module:
    bundle = torch.load(Path(path), map_location="cpu")
    params: List[np.ndarray] = bundle["params"]
    model = model_module.SeverityMLP()
    model_module.set_parameters(model, params)
    model.eval()
    return model


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def apply_model(job: TrainingJob) -> dict:
    """Write RiskFlag rows for every active cohort patient.

    Returns a dict with `flags_written` and per-class breakdown for the
    response payload + UI.
    """
    if job.status != "completed":
        raise ValueError(f"Job {job.id} is not completed (status={job.status})")
    if not job.model_path or not job.model_version:
        raise ValueError(f"Job {job.id} has no persisted model")

    tag = db.session.get(DiseaseTag, job.disease_tag_id)
    if tag is None:
        raise ValueError(f"Disease tag {job.disease_tag_id} not found")

    model = _load_model(job.model_path)

    rows: List[Tuple[Patient, np.ndarray]] = []
    cohort = (
        db.session.query(PatientTag, Patient)
        .join(Patient, PatientTag.patient_id == Patient.id)
        .filter(
            PatientTag.disease_tag_id == job.disease_tag_id,
            PatientTag.is_active.is_(True),
        )
        .all()
    )
    for _pt, patient in cohort:
        vec, _label = extract_features(patient, tag)
        rows.append((patient, vec))

    if not rows:
        return {"flags_written": 0, "by_severity": {}, "model_version": job.model_version}

    X = np.stack([v for _, v in rows]).astype(np.float32)
    probs = model_module.predict_proba(model, X)  # (n, 4)
    preds = probs.argmax(axis=1)
    confidences = probs.max(axis=1)

    flag_type = f"fl:{tag.slug}"

    # Deactivate prior flags from THIS model_version (re-apply idempotency)
    # plus any older flags for the same (patient, flag_type) so the doctor
    # only sees one active row per cohort tag.
    prior = (
        RiskFlag.query.filter(
            RiskFlag.flag_type == flag_type,
            RiskFlag.is_active.is_(True),
        )
    )
    deactivated = 0
    for rf in prior.all():
        rf.is_active = False
        deactivated += 1

    by_severity: dict[str, int] = {}
    now = _utcnow()
    for (patient, _vec), pred, conf in zip(rows, preds, confidences):
        severity_str = SEVERITY_FROM_CLASS[int(pred)]
        by_severity[severity_str] = by_severity.get(severity_str, 0) + 1
        db.session.add(
            RiskFlag(
                patient_id=patient.id,
                hospital_id=patient.hospital_id,
                flag_type=flag_type,
                severity=severity_str,
                score=float(conf),
                description=(
                    f"Federated model predicted '{severity_str}' severity for "
                    f"{tag.display_name} cohort (confidence {conf:.2f})."
                ),
                model_version=job.model_version,
                is_active=True,
                generated_at=now,
            )
        )
    db.session.commit()
    return {
        "flags_written": len(rows),
        "flags_deactivated": deactivated,
        "by_severity": by_severity,
        "model_version": job.model_version,
    }
