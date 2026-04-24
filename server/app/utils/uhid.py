"""UHID (Unique Hospital ID) generation for patients."""

from app.extensions import db
from app.models.patient import Patient


def generate_uhid(hospital_id):
    """Generate next UHID for a hospital.

    Format: MF-{hospital_id:04d}-{sequence:04d}
    Example: MF-0001-0042
    """
    prefix = f"MF-{hospital_id:04d}-"

    last_patient = (
        Patient.query.filter(
            Patient.hospital_id == hospital_id,
            Patient.uhid.like(f"{prefix}%"),
        )
        .order_by(Patient.uhid.desc())
        .first()
    )

    if last_patient is None:
        next_seq = 1
    else:
        current_seq = int(last_patient.uhid.split("-")[2])
        next_seq = current_seq + 1

    return f"{prefix}{next_seq:04d}"
