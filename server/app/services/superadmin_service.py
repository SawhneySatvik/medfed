"""Super admin service — hospital CRUD + cross-hospital stats."""

from sqlalchemy import func

from app.extensions import db
from app.models.doctor import Doctor
from app.models.hospital import Hospital
from app.models.invoice import Invoice
from app.models.patient import Patient
from app.models.user import User
from app.utils.pagination import paginate


def list_hospitals(page=1, per_page=20):
    """List all hospitals with basic stats."""
    query = Hospital.query.order_by(Hospital.id)
    result = paginate(query, page, per_page)

    # Enrich with counts
    for hospital in result["items"]:
        hospital.patient_count = Patient.query.filter_by(hospital_id=hospital.id).count()
        hospital.doctor_count = Doctor.query.filter_by(hospital_id=hospital.id).count()
        hospital.user_count = User.query.filter_by(hospital_id=hospital.id).count()

    return result


def create_hospital(data):
    """Create a new hospital."""
    hospital = Hospital(**data)
    db.session.add(hospital)
    db.session.commit()
    hospital.patient_count = 0
    hospital.doctor_count = 0
    hospital.user_count = 0
    return hospital


def get_hospital(hospital_id):
    """Get hospital detail with stats."""
    hospital = Hospital.query.get_or_404(hospital_id, description="Hospital not found")
    hospital.patient_count = Patient.query.filter_by(hospital_id=hospital.id).count()
    hospital.doctor_count = Doctor.query.filter_by(hospital_id=hospital.id).count()
    hospital.user_count = User.query.filter_by(hospital_id=hospital.id).count()
    return hospital


def update_hospital(hospital_id, data):
    """Update hospital info."""
    hospital = Hospital.query.get_or_404(hospital_id, description="Hospital not found")
    for key, value in data.items():
        setattr(hospital, key, value)
    db.session.commit()
    hospital.patient_count = Patient.query.filter_by(hospital_id=hospital.id).count()
    hospital.doctor_count = Doctor.query.filter_by(hospital_id=hospital.id).count()
    hospital.user_count = User.query.filter_by(hospital_id=hospital.id).count()
    return hospital


def get_cross_hospital_stats():
    """Aggregate KPIs across all hospitals."""
    total_hospitals = Hospital.query.filter_by(is_active=True).count()
    total_patients = Patient.query.count()
    total_doctors = Doctor.query.count()
    total_users = User.query.count()
    total_revenue = db.session.query(
        func.coalesce(func.sum(Invoice.paid_amount), 0)
    ).scalar()

    return {
        "total_hospitals": total_hospitals,
        "total_patients": total_patients,
        "total_doctors": total_doctors,
        "total_users": total_users,
        "total_revenue": float(total_revenue),
    }
