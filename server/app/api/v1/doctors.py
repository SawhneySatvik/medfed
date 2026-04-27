"""Doctor routes — profiles, schedules, availability."""

from flask import g
from flask.views import MethodView
from flask_smorest import Blueprint

from app.middleware.auth import inject_user_context, role_required
from app.schemas.common import PaginationQuerySchema
from app.schemas.doctor import (
    DoctorCreateSchema,
    DoctorDetailSchema,
    DoctorListSchema,
    DoctorSchema,
    DoctorUpdateSchema,
    ScheduleUpdateSchema,
    SlotQuerySchema,
    SlotSchema,
)
from app.services import doctor_service

blp = Blueprint("doctors", __name__, description="Doctor management")


@blp.route("/")
class DoctorList(MethodView):
    @inject_user_context()
    @blp.arguments(PaginationQuerySchema, location="query")
    @blp.response(200, DoctorListSchema)
    def get(self, args):
        """List doctors (filterable by specialization)."""
        return doctor_service.list_doctors(
            hospital_id=g.hospital_id,
            page=args.get("page", 1),
            per_page=args.get("per_page", 20),
        )

    @role_required("admin")
    @blp.arguments(DoctorCreateSchema)
    @blp.response(201, DoctorSchema)
    def post(self, data):
        """Create a doctor profile (admin only)."""
        return doctor_service.create_doctor(data, g.hospital_id)


@blp.route("/me")
class DoctorMe(MethodView):
    @role_required("doctor")
    @blp.response(200, DoctorDetailSchema)
    def get(self):
        """Get own doctor profile."""
        return doctor_service.get_doctor_by_user(
            g.current_user_id, g.hospital_id
        )


@blp.route("/<int:doctor_id>")
class DoctorDetail(MethodView):
    @inject_user_context()
    @blp.response(200, DoctorDetailSchema)
    def get(self, doctor_id):
        """Get doctor detail with schedule."""
        return doctor_service.get_doctor(doctor_id, g.hospital_id)

    @role_required("admin", "doctor")
    @blp.arguments(DoctorUpdateSchema)
    @blp.response(200, DoctorSchema)
    def put(self, data, doctor_id):
        """Update doctor profile."""
        return doctor_service.update_doctor(doctor_id, data, g.hospital_id)


@blp.route("/<int:doctor_id>/slots")
class DoctorSlots(MethodView):
    @inject_user_context()
    @blp.arguments(SlotQuerySchema, location="query")
    @blp.response(200, SlotSchema(many=True))
    def get(self, args, doctor_id):
        """Get available appointment slots for a date."""
        return doctor_service.get_slots(
            doctor_id, args["date"], g.hospital_id
        )


@blp.route("/<int:doctor_id>/schedule")
class DoctorScheduleUpdate(MethodView):
    @role_required("admin", "doctor")
    @blp.arguments(ScheduleUpdateSchema)
    @blp.response(200, DoctorDetailSchema)
    def put(self, data, doctor_id):
        """Replace doctor's schedule windows."""
        return doctor_service.update_schedule(
            doctor_id, data["schedules"], g.hospital_id
        )
