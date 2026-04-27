"""Doctor service — profiles, schedules, availability."""

from app.extensions import db
from app.models.doctor import Doctor, DoctorSchedule
from app.utils.pagination import paginate
from app.utils.slot_engine import get_available_slots


def create_doctor(data, hospital_id):
    """Create a doctor profile linked to an existing user."""
    doctor = Doctor(hospital_id=hospital_id, **data)
    db.session.add(doctor)
    db.session.commit()
    return doctor


def get_doctor(doctor_id, hospital_id):
    """Get doctor by ID, scoped to hospital."""
    return Doctor.query.filter_by(
        id=doctor_id, hospital_id=hospital_id
    ).first_or_404(description="Doctor not found")


def get_doctor_by_user(user_id, hospital_id):
    """Get doctor profile linked to a user account."""
    return Doctor.query.filter_by(
        user_id=user_id, hospital_id=hospital_id
    ).first_or_404(description="Doctor profile not found")


def update_doctor(doctor_id, data, hospital_id):
    """Update doctor profile."""
    doctor = get_doctor(doctor_id, hospital_id)
    for key, value in data.items():
        setattr(doctor, key, value)
    db.session.commit()
    return doctor


def list_doctors(hospital_id, specialization=None, page=1, per_page=20):
    """List doctors for a hospital, optionally filtered by specialization."""
    query = Doctor.query.filter_by(hospital_id=hospital_id, is_available=True)
    if specialization:
        query = query.filter(Doctor.specialization.ilike(f"%{specialization}%"))
    query = query.order_by(Doctor.id)
    return paginate(query, page, per_page)


def get_slots(doctor_id, target_date, hospital_id):
    """Get available appointment slots for a doctor on a given date."""
    # Verify doctor exists
    get_doctor(doctor_id, hospital_id)
    return get_available_slots(doctor_id, target_date, hospital_id)


def update_schedule(doctor_id, schedules_data, hospital_id):
    """Replace a doctor's schedule windows."""
    doctor = get_doctor(doctor_id, hospital_id)

    # Remove existing schedules
    DoctorSchedule.query.filter_by(doctor_id=doctor.id).delete()

    # Create new schedules
    for s in schedules_data:
        schedule = DoctorSchedule(
            doctor_id=doctor.id,
            hospital_id=hospital_id,
            day_of_week=s["day_of_week"],
            start_time=s["start_time"],
            end_time=s["end_time"],
            slot_duration_minutes=s.get("slot_duration_minutes", 30),
        )
        db.session.add(schedule)

    db.session.commit()
    return doctor
