"""Patient service — registration, search, CRUD."""

from sqlalchemy import or_

from app.extensions import db
from app.models.patient import Patient
from app.utils.pagination import paginate
from app.utils.uhid import generate_uhid


def create_patient(data, hospital_id):
    """Register a new patient with auto-generated UHID."""
    uhid = generate_uhid(hospital_id)
    patient = Patient(
        uhid=uhid,
        hospital_id=hospital_id,
        **data,
    )
    db.session.add(patient)
    db.session.commit()
    return patient


def get_patient(patient_id, hospital_id):
    """Get a patient by ID, scoped to hospital."""
    return Patient.query.filter_by(
        id=patient_id, hospital_id=hospital_id
    ).first_or_404(description="Patient not found")


def get_patient_by_user(user_id, hospital_id):
    """Get patient profile linked to a user account."""
    return Patient.query.filter_by(
        user_id=user_id, hospital_id=hospital_id
    ).first_or_404(description="Patient profile not found")


def update_patient(patient_id, data, hospital_id):
    """Update patient info."""
    patient = get_patient(patient_id, hospital_id)
    for key, value in data.items():
        setattr(patient, key, value)
    db.session.commit()
    return patient


def search_patients(hospital_id, q=None, page=1, per_page=20):
    """List/search patients for a hospital."""
    query = Patient.query.filter_by(hospital_id=hospital_id, is_active=True)

    if q:
        search_term = f"%{q}%"
        query = query.filter(
            or_(
                Patient.first_name.ilike(search_term),
                Patient.last_name.ilike(search_term),
                Patient.uhid.ilike(search_term),
                Patient.phone.ilike(search_term),
            )
        )

    query = query.order_by(Patient.created_at.desc())
    return paginate(query, page, per_page)
