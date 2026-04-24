"""Billing service — invoice generation and payments."""

from datetime import datetime, timezone

from flask import abort

from app.extensions import db
from app.models.invoice import Invoice
from app.utils.pagination import paginate


def _generate_invoice_number(hospital_id):
    """Generate sequential invoice number: INV-{hospital}-{YYYYMM}-{seq}."""
    now = datetime.now(timezone.utc)
    prefix = f"INV-{hospital_id}-{now.strftime('%Y%m')}-"

    last = (
        Invoice.query.filter(Invoice.invoice_number.like(f"{prefix}%"))
        .order_by(Invoice.invoice_number.desc())
        .first()
    )
    if last:
        seq = int(last.invoice_number.split("-")[3]) + 1
    else:
        seq = 1

    return f"{prefix}{seq:04d}"


def create_invoice(data, hospital_id, user_id=None):
    """Generate an invoice."""
    invoice_number = _generate_invoice_number(hospital_id)
    invoice = Invoice(
        invoice_number=invoice_number,
        hospital_id=hospital_id,
        patient_id=data["patient_id"],
        appointment_id=data.get("appointment_id"),
        line_items=data["line_items"],
        subtotal=data["subtotal"],
        discount=data.get("discount", 0.0),
        total=data["total"],
        notes=data.get("notes"),
        created_by=user_id,
    )
    db.session.add(invoice)
    db.session.commit()
    return invoice


def get_invoice(invoice_id, hospital_id):
    """Get invoice by ID."""
    return Invoice.query.filter_by(
        id=invoice_id, hospital_id=hospital_id
    ).first_or_404(description="Invoice not found")


def record_payment(invoice_id, amount, payment_method, hospital_id):
    """Record a payment against an invoice."""
    invoice = get_invoice(invoice_id, hospital_id)
    if invoice.status in ("paid", "cancelled"):
        abort(400, description=f"Cannot pay an invoice with status '{invoice.status}'")

    invoice.paid_amount += amount
    invoice.payment_method = payment_method

    if invoice.paid_amount >= invoice.total:
        invoice.paid_amount = invoice.total
        invoice.status = "paid"
        invoice.paid_at = datetime.now(timezone.utc)
    else:
        invoice.status = "partial"

    db.session.commit()
    return invoice


def list_invoices(hospital_id, status=None, page=1, per_page=20):
    """List invoices for a hospital."""
    query = Invoice.query.filter_by(hospital_id=hospital_id)
    if status:
        query = query.filter_by(status=status)
    query = query.order_by(Invoice.created_at.desc())
    return paginate(query, page, per_page)


def get_patient_invoices(patient_id, hospital_id, page=1, per_page=20):
    """Get invoices for a patient."""
    query = Invoice.query.filter_by(
        patient_id=patient_id, hospital_id=hospital_id
    ).order_by(Invoice.created_at.desc())
    return paginate(query, page, per_page)
