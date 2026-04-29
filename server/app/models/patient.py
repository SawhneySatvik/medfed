"""Patient model — clinical patient record with UHID."""

import sqlalchemy as sa

from app.extensions import db
from app.models.base import TenantMixin, TimestampMixin


class Patient(db.Model, TenantMixin, TimestampMixin):
    __tablename__ = "patients"

    id = sa.Column(sa.Integer, primary_key=True)
    user_id = sa.Column(
        sa.Integer, sa.ForeignKey("users.id"), nullable=True, index=True
    )  # nullable for walk-in patients
    uhid = sa.Column(sa.String(20), nullable=False, index=True)
    first_name = sa.Column(sa.String(100), nullable=False)
    last_name = sa.Column(sa.String(100), nullable=False)
    date_of_birth = sa.Column(sa.Date, nullable=True)
    gender = sa.Column(sa.String(10), nullable=True)
    blood_group = sa.Column(sa.String(5), nullable=True)
    phone = sa.Column(sa.String(20), nullable=True)
    email = sa.Column(sa.String(255), nullable=True)
    address = sa.Column(sa.Text, nullable=True)
    emergency_contact_name = sa.Column(sa.String(255), nullable=True)
    emergency_contact_phone = sa.Column(sa.String(20), nullable=True)
    allergies = sa.Column(sa.JSON, default=list)
    medical_history = sa.Column(sa.JSON, default=dict)
    is_active = sa.Column(sa.Boolean, default=True, nullable=False)

    # Relationships
    user = db.relationship("User", back_populates="patient_profile")
    hospital = db.relationship("Hospital", backref="patients")
    appointments = db.relationship("Appointment", back_populates="patient", lazy="dynamic")
    admissions = db.relationship("Admission", back_populates="patient", lazy="dynamic")
    risk_flags = db.relationship("RiskFlag", back_populates="patient", lazy="dynamic")
    tags = db.relationship(
        "PatientTag",
        back_populates="patient",
        lazy="dynamic",
        cascade="all, delete-orphan",
    )

    __table_args__ = (
        sa.UniqueConstraint("hospital_id", "uhid", name="uq_patient_uhid_per_hospital"),
    )

    def __repr__(self):
        return f"<Patient {self.uhid}: {self.first_name} {self.last_name}>"
