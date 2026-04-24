"""Bed service — ward management, admit/discharge/transfer."""

from datetime import datetime, timezone

from flask import abort
from sqlalchemy import func

from app.extensions import db
from app.models.admission import Admission
from app.models.bed import Bed
from app.utils.pagination import paginate


def create_bed(data, hospital_id):
    """Create a bed record."""
    bed = Bed(hospital_id=hospital_id, **data)
    db.session.add(bed)
    db.session.commit()
    return bed


def get_bed(bed_id, hospital_id):
    """Get bed by ID."""
    return Bed.query.filter_by(
        id=bed_id, hospital_id=hospital_id
    ).first_or_404(description="Bed not found")


def list_beds(hospital_id, ward_name=None, status=None, page=1, per_page=50):
    """List beds for a hospital."""
    query = Bed.query.filter_by(hospital_id=hospital_id)
    if ward_name:
        query = query.filter_by(ward_name=ward_name)
    if status:
        query = query.filter_by(status=status)
    query = query.order_by(Bed.ward_name, Bed.bed_number)
    return paginate(query, page, per_page)


def get_bed_summary(hospital_id):
    """Per-ward summary: total, available, occupied."""
    results = (
        db.session.query(
            Bed.ward_name,
            func.count(Bed.id).label("total"),
            func.sum(func.cast(Bed.status == "available", db.Integer)).label("available"),
            func.sum(func.cast(Bed.status == "occupied", db.Integer)).label("occupied"),
        )
        .filter_by(hospital_id=hospital_id)
        .group_by(Bed.ward_name)
        .all()
    )
    return {
        "wards": [
            {
                "ward_name": r.ward_name,
                "total": r.total,
                "available": r.available or 0,
                "occupied": r.occupied or 0,
            }
            for r in results
        ]
    }


def admit_patient(bed_id, data, hospital_id, user_id=None):
    """Admit a patient to a bed."""
    bed = get_bed(bed_id, hospital_id)
    if bed.status != "available":
        abort(409, description=f"Bed is not available (status: {bed.status})")

    bed.status = "occupied"
    bed.current_patient_id = data["patient_id"]

    admission = Admission(
        patient_id=data["patient_id"],
        doctor_id=data["doctor_id"],
        hospital_id=hospital_id,
        bed_id=bed.id,
        admission_date=datetime.now(timezone.utc),
        diagnosis=data.get("diagnosis"),
        created_by=user_id,
    )
    db.session.add(admission)
    db.session.commit()
    return bed


def discharge_patient(bed_id, hospital_id):
    """Discharge patient from a bed."""
    bed = get_bed(bed_id, hospital_id)
    if bed.status != "occupied":
        abort(400, description="Bed is not occupied")

    # Update active admission
    admission = Admission.query.filter_by(
        bed_id=bed.id, status="admitted"
    ).first()
    if admission:
        admission.status = "discharged"
        admission.discharge_date = datetime.now(timezone.utc)

    bed.status = "available"
    bed.current_patient_id = None
    db.session.commit()
    return bed


def transfer_patient(bed_id, target_bed_id, hospital_id):
    """Transfer patient from one bed to another."""
    source_bed = get_bed(bed_id, hospital_id)
    target_bed = get_bed(target_bed_id, hospital_id)

    if source_bed.status != "occupied":
        abort(400, description="Source bed is not occupied")
    if target_bed.status != "available":
        abort(409, description="Target bed is not available")

    patient_id = source_bed.current_patient_id

    # Update source bed
    source_bed.status = "available"
    source_bed.current_patient_id = None

    # Update target bed
    target_bed.status = "occupied"
    target_bed.current_patient_id = patient_id

    # Update admission record
    admission = Admission.query.filter_by(
        bed_id=source_bed.id, status="admitted"
    ).first()
    if admission:
        admission.bed_id = target_bed.id
        admission.status = "transferred"

        # Create new admission for target bed
        new_admission = Admission(
            patient_id=admission.patient_id,
            doctor_id=admission.doctor_id,
            hospital_id=hospital_id,
            bed_id=target_bed.id,
            admission_date=datetime.now(timezone.utc),
            diagnosis=admission.diagnosis,
        )
        db.session.add(new_admission)

    db.session.commit()
    return target_bed
