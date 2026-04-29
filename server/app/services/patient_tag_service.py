"""PatientTag service — doctor-applied disease tags, tenant-scoped."""

from datetime import datetime, timezone

from flask import abort

from app.extensions import db
from app.models.disease_tag import DiseaseTag
from app.models.doctor import Doctor
from app.models.patient import Patient
from app.models.patient_tag import PatientTag


def _resolve_doctor_id(current_user_id):
    """Best-effort: look up the doctor profile for the current user.

    Returns None if the caller is an admin (no doctor profile) — the FK is
    nullable, so admin tagging is allowed but anonymous in the audit trail.
    """
    if current_user_id is None:
        return None
    doctor = Doctor.query.filter_by(user_id=current_user_id).first()
    return doctor.id if doctor else None


def _serialize(pt):
    """Flatten a PatientTag with its DiseaseTag fields for the API response."""
    tag = pt.disease_tag
    return {
        "id": pt.id,
        "patient_id": pt.patient_id,
        "disease_tag_id": pt.disease_tag_id,
        "tagged_by_doctor_id": pt.tagged_by_doctor_id,
        "confidence": pt.confidence,
        "notes": pt.notes,
        "tagged_at": pt.tagged_at,
        "removed_at": pt.removed_at,
        "is_active": pt.is_active,
        "hospital_id": pt.hospital_id,
        "tag_slug": tag.slug if tag else None,
        "tag_display_name": tag.display_name if tag else None,
        "tag_category": tag.category if tag else None,
    }


def _ensure_patient(patient_id, hospital_id):
    """Patient must belong to the caller's hospital."""
    patient = Patient.query.filter_by(id=patient_id, hospital_id=hospital_id).first()
    if not patient:
        abort(404, description="Patient not found")
    return patient


def list_patient_tags(patient_id, hospital_id, include_inactive=False):
    _ensure_patient(patient_id, hospital_id)
    query = PatientTag.query.filter_by(patient_id=patient_id)
    if not include_inactive:
        query = query.filter(PatientTag.is_active.is_(True))
    rows = query.order_by(PatientTag.tagged_at.desc()).all()
    return {"items": [_serialize(pt) for pt in rows]}


def tag_patient(patient_id, data, hospital_id, current_user_id):
    _ensure_patient(patient_id, hospital_id)
    tag = db.session.get(DiseaseTag, data["disease_tag_id"])
    if not tag or not tag.is_active:
        abort(404, description="Disease tag not found or inactive")

    existing = PatientTag.query.filter_by(
        patient_id=patient_id,
        disease_tag_id=data["disease_tag_id"],
        is_active=True,
    ).first()
    if existing:
        abort(409, description="This tag is already applied to the patient")

    pt = PatientTag(
        patient_id=patient_id,
        disease_tag_id=data["disease_tag_id"],
        hospital_id=hospital_id,
        tagged_by_doctor_id=_resolve_doctor_id(current_user_id),
        confidence=data.get("confidence", "confirmed"),
        notes=data.get("notes"),
    )
    db.session.add(pt)
    db.session.commit()
    db.session.refresh(pt)
    return _serialize(pt)


def untag_patient(patient_id, patient_tag_id, hospital_id):
    _ensure_patient(patient_id, hospital_id)
    pt = PatientTag.query.filter_by(
        id=patient_tag_id, patient_id=patient_id
    ).first()
    if not pt:
        abort(404, description="Patient tag not found")
    if not pt.is_active:
        return _serialize(pt)
    pt.is_active = False
    pt.removed_at = datetime.now(timezone.utc)
    db.session.commit()
    return _serialize(pt)
