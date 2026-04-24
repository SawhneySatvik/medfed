"""Appointment service — booking, cancellation, rescheduling."""

from datetime import datetime, timezone

from flask import abort

from app.extensions import db
from app.models.appointment import Appointment
from app.models.doctor import Doctor
from app.models.patient import Patient
from app.utils.pagination import paginate


def book_appointment(data, hospital_id, user_id=None):
    """Book an appointment with double-booking prevention."""
    # Verify doctor
    doctor = Doctor.query.filter_by(
        id=data["doctor_id"], hospital_id=hospital_id, is_available=True
    ).first()
    if not doctor:
        abort(404, description="Doctor not found or unavailable")

    # Verify patient
    patient = Patient.query.filter_by(
        id=data["patient_id"], hospital_id=hospital_id
    ).first()
    if not patient:
        abort(404, description="Patient not found")

    # Check double-booking for doctor
    existing = Appointment.query.filter(
        Appointment.doctor_id == data["doctor_id"],
        Appointment.scheduled_date == data["scheduled_date"],
        Appointment.slot_start == data["slot_start"],
        Appointment.status.in_(["scheduled", "checked_in", "in_progress", "completed"]),
    ).first()
    if existing:
        abort(409, description="This time slot is already booked")

    appointment = Appointment(
        patient_id=data["patient_id"],
        doctor_id=data["doctor_id"],
        hospital_id=hospital_id,
        scheduled_date=data["scheduled_date"],
        slot_start=data["slot_start"],
        slot_end=data["slot_end"],
        appointment_type=data.get("appointment_type", "opd"),
        reason=data.get("reason"),
        created_by=user_id,
    )
    db.session.add(appointment)
    db.session.commit()
    return appointment


def get_appointment(appointment_id, hospital_id):
    """Get appointment by ID."""
    return Appointment.query.filter_by(
        id=appointment_id, hospital_id=hospital_id
    ).first_or_404(description="Appointment not found")


def list_appointments(hospital_id, role, user_id, page=1, per_page=20):
    """List appointments filtered by role."""
    query = Appointment.query.filter_by(hospital_id=hospital_id)

    if role == "patient":
        # Get patient linked to this user
        patient = Patient.query.filter_by(
            user_id=user_id, hospital_id=hospital_id
        ).first()
        if patient:
            query = query.filter_by(patient_id=patient.id)
        else:
            query = query.filter(False)  # no results
    elif role == "doctor":
        doctor = Doctor.query.filter_by(
            user_id=user_id, hospital_id=hospital_id
        ).first()
        if doctor:
            query = query.filter_by(doctor_id=doctor.id)
        else:
            query = query.filter(False)

    query = query.order_by(Appointment.scheduled_date.desc(), Appointment.slot_start)
    return paginate(query, page, per_page)


def update_status(appointment_id, status, hospital_id):
    """Update appointment status."""
    appointment = get_appointment(appointment_id, hospital_id)
    appointment.status = status
    db.session.commit()
    return appointment


def cancel_appointment(appointment_id, hospital_id, reason=None):
    """Cancel an appointment."""
    appointment = get_appointment(appointment_id, hospital_id)
    if appointment.status in ("completed", "cancelled"):
        abort(400, description=f"Cannot cancel appointment with status '{appointment.status}'")
    appointment.status = "cancelled"
    appointment.cancelled_at = datetime.now(timezone.utc)
    appointment.cancellation_reason = reason
    db.session.commit()
    return appointment


def reschedule_appointment(appointment_id, data, hospital_id):
    """Reschedule an appointment to a new slot."""
    appointment = get_appointment(appointment_id, hospital_id)
    if appointment.status in ("completed", "cancelled"):
        abort(400, description="Cannot reschedule a completed or cancelled appointment")

    # Check double-booking at new slot
    existing = Appointment.query.filter(
        Appointment.doctor_id == appointment.doctor_id,
        Appointment.scheduled_date == data["scheduled_date"],
        Appointment.slot_start == data["slot_start"],
        Appointment.id != appointment.id,
        Appointment.status.in_(["scheduled", "checked_in", "in_progress", "completed"]),
    ).first()
    if existing:
        abort(409, description="New time slot is already booked")

    appointment.scheduled_date = data["scheduled_date"]
    appointment.slot_start = data["slot_start"]
    appointment.slot_end = data["slot_end"]
    appointment.status = "scheduled"
    db.session.commit()
    return appointment
