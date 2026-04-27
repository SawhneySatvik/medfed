"""User model — authentication and RBAC."""

import sqlalchemy as sa

from app.extensions import db
from app.models.base import TenantMixin, TimestampMixin


class User(db.Model, TenantMixin, TimestampMixin):
    __tablename__ = "users"

    id = sa.Column(sa.Integer, primary_key=True)
    email = sa.Column(sa.String(255), unique=True, nullable=False, index=True)
    password_hash = sa.Column(sa.String(255), nullable=False)
    first_name = sa.Column(sa.String(100), nullable=False)
    last_name = sa.Column(sa.String(100), nullable=False)
    role = sa.Column(sa.String(20), nullable=False)  # UserRole.value
    phone = sa.Column(sa.String(20), nullable=True)
    is_active = sa.Column(sa.Boolean, default=True, nullable=False)
    avatar_url = sa.Column(sa.String(500), nullable=True)

    # Relationships
    patient_profile = db.relationship(
        "Patient", back_populates="user", uselist=False
    )
    doctor_profile = db.relationship(
        "Doctor", back_populates="user", uselist=False
    )

    __table_args__ = (
        sa.Index("ix_users_hospital_role", "hospital_id", "role"),
    )

    def __repr__(self):
        return f"<User {self.id}: {self.email} ({self.role})>"
