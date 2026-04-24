"""Billing routes — invoices and payments."""

from flask import g, request
from flask.views import MethodView
from flask_smorest import Blueprint

from app.middleware.auth import inject_user_context, role_required
from app.schemas.common import PaginationQuerySchema
from app.schemas.invoice import (
    InvoiceCreateSchema,
    InvoiceListSchema,
    InvoicePaymentSchema,
    InvoiceSchema,
)
from app.services import billing_service

blp = Blueprint("billing", __name__, description="Billing and invoices")


@blp.route("/invoices")
class InvoiceList(MethodView):
    @role_required("admin", "doctor")
    @blp.arguments(InvoiceCreateSchema)
    @blp.response(201, InvoiceSchema)
    def post(self, data):
        """Generate an invoice."""
        return billing_service.create_invoice(
            data, g.hospital_id, g.current_user_id
        )

    @role_required("admin")
    @blp.arguments(PaginationQuerySchema, location="query")
    @blp.response(200, InvoiceListSchema)
    def get(self, args):
        """List invoices."""
        status = request.args.get("status")
        return billing_service.list_invoices(
            g.hospital_id, status=status,
            page=args.get("page", 1),
            per_page=args.get("per_page", 20),
        )


@blp.route("/invoices/<int:invoice_id>")
class InvoiceDetail(MethodView):
    @inject_user_context()
    @blp.response(200, InvoiceSchema)
    def get(self, invoice_id):
        """View invoice."""
        return billing_service.get_invoice(invoice_id, g.hospital_id)


@blp.route("/invoices/<int:invoice_id>/pay")
class InvoicePayment(MethodView):
    @role_required("admin")
    @blp.arguments(InvoicePaymentSchema)
    @blp.response(200, InvoiceSchema)
    def post(self, data, invoice_id):
        """Record payment."""
        return billing_service.record_payment(
            invoice_id, data["amount"], data["payment_method"], g.hospital_id
        )


@blp.route("/patient/<int:patient_id>")
class PatientBilling(MethodView):
    @inject_user_context()
    @blp.arguments(PaginationQuerySchema, location="query")
    @blp.response(200, InvoiceListSchema)
    def get(self, args, patient_id):
        """Billing history for a patient."""
        return billing_service.get_patient_invoices(
            patient_id, g.hospital_id,
            page=args.get("page", 1),
            per_page=args.get("per_page", 20),
        )
