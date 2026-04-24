"""Prescription service — create and dispense."""

from flask import abort

from app.extensions import db
from app.models.consultation import Consultation
from app.models.prescription import Prescription, PrescriptionItem
from app.utils.pagination import paginate


def create_prescription(data, hospital_id, doctor_id):
    """Create a prescription with items."""
    consultation = Consultation.query.filter_by(
        id=data["consultation_id"], hospital_id=hospital_id
    ).first()
    if not consultation:
        abort(404, description="Consultation not found")

    prescription = Prescription(
        consultation_id=consultation.id,
        patient_id=consultation.patient_id,
        doctor_id=doctor_id,
        hospital_id=hospital_id,
        notes=data.get("notes"),
        created_by=doctor_id,
    )
    db.session.add(prescription)
    db.session.flush()  # get prescription.id before adding items

    for item_data in data["items"]:
        item = PrescriptionItem(
            prescription_id=prescription.id,
            drug_name=item_data["drug_name"],
            dosage=item_data.get("dosage"),
            frequency=item_data.get("frequency"),
            duration=item_data.get("duration"),
            route=item_data.get("route"),
            instructions=item_data.get("instructions"),
        )
        db.session.add(item)

    db.session.commit()
    return prescription


def get_prescription(prescription_id, hospital_id):
    """Get prescription by ID."""
    return Prescription.query.filter_by(
        id=prescription_id, hospital_id=hospital_id
    ).first_or_404(description="Prescription not found")


def dispense_prescription(prescription_id, hospital_id):
    """Mark prescription as dispensed."""
    prescription = get_prescription(prescription_id, hospital_id)
    if prescription.status != "active":
        abort(400, description="Only active prescriptions can be dispensed")
    prescription.status = "dispensed"
    db.session.commit()
    return prescription


def get_patient_prescriptions(patient_id, hospital_id, page=1, per_page=20):
    """Get prescriptions for a patient."""
    query = Prescription.query.filter_by(
        patient_id=patient_id, hospital_id=hospital_id
    ).order_by(Prescription.created_at.desc())
    return paginate(query, page, per_page)
