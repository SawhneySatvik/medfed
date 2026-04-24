"""Appointment routes — booking, cancel, reschedule."""

from flask import g
from flask.views import MethodView
from flask_smorest import Blueprint

from app.middleware.auth import inject_user_context, role_required
from app.schemas.appointment import (
    AppointmentCancelSchema,
    AppointmentCreateSchema,
    AppointmentListSchema,
    AppointmentRescheduleSchema,
    AppointmentSchema,
    AppointmentUpdateStatusSchema,
)
from app.schemas.common import PaginationQuerySchema
from app.services import appointment_service

blp = Blueprint("appointments", __name__, description="Appointment management")


@blp.route("/")
class AppointmentList(MethodView):
    @inject_user_context()
    @blp.arguments(PaginationQuerySchema, location="query")
    @blp.response(200, AppointmentListSchema)
    def get(self, args):
        """List appointments (role-filtered)."""
        return appointment_service.list_appointments(
            hospital_id=g.hospital_id,
            role=g.current_role,
            user_id=g.current_user_id,
            page=args.get("page", 1),
            per_page=args.get("per_page", 20),
        )

    @inject_user_context()
    @blp.arguments(AppointmentCreateSchema)
    @blp.response(201, AppointmentSchema)
    def post(self, data):
        """Book an appointment."""
        return appointment_service.book_appointment(
            data, g.hospital_id, g.current_user_id
        )


@blp.route("/<int:appointment_id>")
class AppointmentDetail(MethodView):
    @inject_user_context()
    @blp.response(200, AppointmentSchema)
    def get(self, appointment_id):
        """Get appointment detail."""
        return appointment_service.get_appointment(appointment_id, g.hospital_id)


@blp.route("/<int:appointment_id>/status")
class AppointmentStatus(MethodView):
    @role_required("admin", "doctor")
    @blp.arguments(AppointmentUpdateStatusSchema)
    @blp.response(200, AppointmentSchema)
    def put(self, data, appointment_id):
        """Update appointment status."""
        return appointment_service.update_status(
            appointment_id, data["status"], g.hospital_id
        )


@blp.route("/<int:appointment_id>/cancel")
class AppointmentCancel(MethodView):
    @inject_user_context()
    @blp.arguments(AppointmentCancelSchema)
    @blp.response(200, AppointmentSchema)
    def post(self, data, appointment_id):
        """Cancel an appointment."""
        return appointment_service.cancel_appointment(
            appointment_id, g.hospital_id, data.get("reason")
        )


@blp.route("/<int:appointment_id>/reschedule")
class AppointmentReschedule(MethodView):
    @inject_user_context()
    @blp.arguments(AppointmentRescheduleSchema)
    @blp.response(200, AppointmentSchema)
    def post(self, data, appointment_id):
        """Reschedule to a new slot."""
        return appointment_service.reschedule_appointment(
            appointment_id, data, g.hospital_id
        )
