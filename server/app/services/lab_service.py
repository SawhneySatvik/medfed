"""Lab order service — ordering, status updates, results."""

from datetime import datetime, timezone

from flask import abort

from app.extensions import db
from app.models.consultation import Consultation
from app.models.lab_order import LabOrder
from app.utils.pagination import paginate


def create_lab_order(data, hospital_id, doctor_id):
    """Order a lab test linked to a consultation."""
    consultation = Consultation.query.filter_by(
        id=data["consultation_id"], hospital_id=hospital_id
    ).first()
    if not consultation:
        abort(404, description="Consultation not found")

    lab_order = LabOrder(
        consultation_id=consultation.id,
        patient_id=consultation.patient_id,
        doctor_id=doctor_id,
        hospital_id=hospital_id,
        test_name=data["test_name"],
        created_by=doctor_id,
    )
    db.session.add(lab_order)
    db.session.commit()
    return lab_order


def get_lab_order(lab_order_id, hospital_id):
    """Get lab order by ID."""
    return LabOrder.query.filter_by(
        id=lab_order_id, hospital_id=hospital_id
    ).first_or_404(description="Lab order not found")


def update_lab_status(lab_order_id, status, hospital_id):
    """Update lab order status."""
    lab_order = get_lab_order(lab_order_id, hospital_id)
    lab_order.status = status
    if status == "completed":
        lab_order.completed_at = datetime.now(timezone.utc)
    db.session.commit()
    return lab_order


def upload_lab_results(lab_order_id, result_data, hospital_id):
    """Upload results for a lab order."""
    lab_order = get_lab_order(lab_order_id, hospital_id)
    lab_order.result = result_data["result"]
    lab_order.critical_flag = result_data.get("critical_flag", False)
    lab_order.status = "completed"
    lab_order.completed_at = datetime.now(timezone.utc)
    db.session.commit()
    return lab_order


def list_lab_orders(hospital_id, status=None, page=1, per_page=20):
    """List lab orders for a hospital."""
    query = LabOrder.query.filter_by(hospital_id=hospital_id)
    if status:
        query = query.filter_by(status=status)
    query = query.order_by(LabOrder.ordered_at.desc())
    return paginate(query, page, per_page)


def get_patient_lab_orders(patient_id, hospital_id, page=1, per_page=20):
    """Get lab orders for a patient."""
    query = LabOrder.query.filter_by(
        patient_id=patient_id, hospital_id=hospital_id
    ).order_by(LabOrder.ordered_at.desc())
    return paginate(query, page, per_page)
