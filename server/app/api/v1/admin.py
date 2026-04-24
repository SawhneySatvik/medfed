"""Admin routes — staff management and KPI dashboard."""

from datetime import datetime, timezone

from flask import g
from flask.views import MethodView
from flask_smorest import Blueprint

from app.extensions import db
from app.middleware.auth import role_required
from app.models.appointment import Appointment
from app.models.bed import Bed
from app.models.consultation import Consultation
from app.models.invoice import Invoice
from app.models.patient import Patient
from app.models.doctor import Doctor
from app.models.user import User
from app.schemas.auth import UserSchema
from app.schemas.common import PaginationQuerySchema
from app.utils.pagination import paginate

blp = Blueprint("admin", __name__, description="Admin operations")


@blp.route("/staff")
class StaffList(MethodView):
    @role_required("admin")
    @blp.arguments(PaginationQuerySchema, location="query")
    @blp.response(200)
    def get(self, args):
        """List all staff users."""
        query = User.query.filter_by(hospital_id=g.hospital_id).order_by(User.id)
        result = paginate(query, args.get("page", 1), args.get("per_page", 20))
        schema = UserSchema(many=True)
        result["items"] = schema.dump(result["items"])
        return result

    @role_required("admin")
    @blp.response(201, UserSchema)
    def post(self):
        """Create a staff user (via auth/register — admin can also use this)."""
        from flask import request
        from app.services.auth_service import register_user

        data = request.get_json()
        user, error = register_user(
            email=data["email"],
            password=data["password"],
            first_name=data["first_name"],
            last_name=data["last_name"],
            role=data["role"],
            hospital_id=g.hospital_id,
        )
        if error:
            from flask_smorest import abort
            abort(409, message=error)
        return user


@blp.route("/staff/<int:user_id>")
class StaffDetail(MethodView):
    @role_required("admin")
    @blp.response(200, UserSchema)
    def put(self, user_id):
        """Update staff details / deactivate."""
        from flask import request

        user = User.query.filter_by(
            id=user_id, hospital_id=g.hospital_id
        ).first_or_404()
        data = request.get_json()
        for key in ("first_name", "last_name", "phone", "is_active"):
            if key in data:
                setattr(user, key, data[key])
        db.session.commit()
        return user


@blp.route("/dashboard")
class AdminDashboard(MethodView):
    @role_required("admin")
    @blp.response(200)
    def get(self):
        """KPI dashboard."""
        hid = g.hospital_id
        now = datetime.now(timezone.utc)
        today = now.date()

        # Start of current week (Monday)
        from datetime import timedelta
        week_start = today - timedelta(days=today.weekday())

        # Start of current month
        month_start = today.replace(day=1)

        total_patients = Patient.query.filter_by(hospital_id=hid, is_active=True).count()
        total_doctors = Doctor.query.filter_by(hospital_id=hid, is_available=True).count()

        appointments_today = Appointment.query.filter(
            Appointment.hospital_id == hid,
            Appointment.scheduled_date == today,
        ).count()

        appointments_this_week = Appointment.query.filter(
            Appointment.hospital_id == hid,
            Appointment.scheduled_date >= week_start,
            Appointment.scheduled_date <= today,
        ).count()

        consultations_today = Consultation.query.filter(
            Consultation.hospital_id == hid,
            db.func.date(Consultation.created_at) == today,
        ).count()

        beds_total = Bed.query.filter_by(hospital_id=hid).count()
        beds_occupied = Bed.query.filter_by(hospital_id=hid, status="occupied").count()
        beds_available = Bed.query.filter_by(hospital_id=hid, status="available").count()

        # Revenue this month
        from sqlalchemy import func
        revenue_result = db.session.query(
            func.coalesce(func.sum(Invoice.paid_amount), 0)
        ).filter(
            Invoice.hospital_id == hid,
            Invoice.paid_at >= datetime.combine(month_start, datetime.min.time()),
        ).scalar()

        pending_invoices = Invoice.query.filter_by(
            hospital_id=hid, status="pending"
        ).count()

        return {
            "total_patients": total_patients,
            "total_doctors": total_doctors,
            "appointments_today": appointments_today,
            "appointments_this_week": appointments_this_week,
            "consultations_today": consultations_today,
            "beds_total": beds_total,
            "beds_occupied": beds_occupied,
            "beds_available": beds_available,
            "revenue_this_month": float(revenue_result),
            "pending_invoices": pending_invoices,
        }
