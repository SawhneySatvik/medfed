"""Consultation service — SOAP notes, vitals, completion."""

from flask import abort

from app.extensions import db
from app.models.appointment import Appointment
from app.models.consultation import Consultation
from app.utils.pagination import paginate


def create_consultation(data, hospital_id, doctor_id):
    """Start a consultation linked to an appointment."""
    appointment = Appointment.query.filter_by(
        id=data["appointment_id"], hospital_id=hospital_id
    ).first()
    if not appointment:
        abort(404, description="Appointment not found")
    if appointment.consultation:
        abort(409, description="Consultation already exists for this appointment")

    # Update appointment status
    appointment.status = "in_progress"

    consultation = Consultation(
        appointment_id=appointment.id,
        patient_id=appointment.patient_id,
        doctor_id=doctor_id,
        hospital_id=hospital_id,
        subjective=data.get("subjective"),
        objective=data.get("objective"),
        assessment=data.get("assessment"),
        plan=data.get("plan"),
        vitals=data.get("vitals", {}),
        diagnosis=data.get("diagnosis"),
        icd10_codes=data.get("icd10_codes", []),
        created_by=doctor_id,
    )
    db.session.add(consultation)
    db.session.commit()
    return consultation


def get_consultation(consultation_id, hospital_id):
    """Get consultation by ID."""
    return Consultation.query.filter_by(
        id=consultation_id, hospital_id=hospital_id
    ).first_or_404(description="Consultation not found")


def update_consultation(consultation_id, data, hospital_id):
    """Update SOAP notes, vitals, diagnosis."""
    consultation = get_consultation(consultation_id, hospital_id)
    if consultation.status == "completed":
        abort(400, description="Cannot update a completed consultation")
    for key, value in data.items():
        setattr(consultation, key, value)
    db.session.commit()
    return consultation


def complete_consultation(consultation_id, hospital_id):
    """Mark consultation and its appointment as completed."""
    consultation = get_consultation(consultation_id, hospital_id)
    consultation.status = "completed"
    consultation.appointment.status = "completed"
    db.session.commit()
    return consultation


def get_patient_consultations(patient_id, hospital_id, page=1, per_page=20):
    """Get consultation history for a patient."""
    query = Consultation.query.filter_by(
        patient_id=patient_id, hospital_id=hospital_id
    ).order_by(Consultation.created_at.desc())
    return paginate(query, page, per_page)
