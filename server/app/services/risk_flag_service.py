"""Risk flag read-side. Writes are owned by `app.fl.inference`."""

from flask import abort

from app.models.patient import Patient
from app.models.risk_flag import RiskFlag


def list_for_patient(patient_id: int, hospital_id: int) -> list[RiskFlag]:
    patient = Patient.query.filter_by(
        id=patient_id, hospital_id=hospital_id
    ).first()
    if not patient:
        abort(404, description="Patient not found")
    return (
        RiskFlag.query.filter_by(patient_id=patient_id, is_active=True)
        .order_by(RiskFlag.generated_at.desc())
        .all()
    )
