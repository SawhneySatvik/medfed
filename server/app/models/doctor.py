"""Doctor model and DoctorSchedule — profiles and availability windows."""

import sqlalchemy as sa

from app.extensions import db
from app.models.base import TenantMixin, TimestampMixin


class Doctor(db.Model, TenantMixin, TimestampMixin):
    __tablename__ = "doctors"

    id = sa.Column(sa.Integer, primary_key=True)
    user_id = sa.Column(
        sa.Integer, sa.ForeignKey("users.id"), unique=True, nullable=False, index=True
    )
    specialization = sa.Column(sa.String(100), nullable=True)
    department = sa.Column(sa.String(100), nullable=True)
    qualification = sa.Column(sa.String(255), nullable=True)
    license_number = sa.Column(sa.String(100), nullable=True)
    consultation_fee = sa.Column(sa.Float, default=0.0, nullable=False)
    is_available = sa.Column(sa.Boolean, default=True, nullable=False)
    accepting_new_patients = sa.Column(sa.Boolean, default=True, nullable=False)

    # Relationships
    user = db.relationship("User", back_populates="doctor_profile")
    hospital = db.relationship("Hospital", backref="doctors")
    schedules = db.relationship(
        "DoctorSchedule", back_populates="doctor", cascade="all, delete-orphan"
    )
    appointments = db.relationship("Appointment", back_populates="doctor", lazy="dynamic")

    __table_args__ = (
        sa.Index("ix_doctors_hospital_specialization", "hospital_id", "specialization"),
    )

    def __repr__(self):
        return f"<Doctor {self.id}: {self.specialization}>"


class DoctorSchedule(db.Model, TenantMixin):
    __tablename__ = "doctor_schedules"

    id = sa.Column(sa.Integer, primary_key=True)
    doctor_id = sa.Column(
        sa.Integer,
        sa.ForeignKey("doctors.id", ondelete="CASCADE"),
        nullable=False,
    )
    day_of_week = sa.Column(sa.Integer, nullable=False)  # 0=Mon, 6=Sun
    start_time = sa.Column(sa.Time, nullable=False)
    end_time = sa.Column(sa.Time, nullable=False)
    slot_duration_minutes = sa.Column(sa.Integer, default=30, nullable=False)

    # Relationships
    doctor = db.relationship("Doctor", back_populates="schedules")

    __table_args__ = (
        sa.UniqueConstraint(
            "doctor_id", "day_of_week", "start_time",
            name="uq_doctor_schedule_slot",
        ),
    )

    def __repr__(self):
        return f"<DoctorSchedule day={self.day_of_week} {self.start_time}-{self.end_time}>"
