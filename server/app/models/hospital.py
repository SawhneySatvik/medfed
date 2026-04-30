"""Hospital model — the multi-tenancy anchor."""

import sqlalchemy as sa

from app.extensions import db
from app.models.base import TimestampMixin


class Hospital(db.Model, TimestampMixin):
    __tablename__ = "hospitals"

    id = sa.Column(sa.Integer, primary_key=True)
    name = sa.Column(sa.String(255), nullable=False)
    address = sa.Column(sa.Text, nullable=True)
    city = sa.Column(sa.String(100), nullable=True)
    state = sa.Column(sa.String(100), nullable=True)
    phone = sa.Column(sa.String(20), nullable=True)
    license_number = sa.Column(sa.String(100), unique=True, nullable=True)
    is_active = sa.Column(sa.Boolean, default=True, nullable=False)

    # Phase 3 — geo + capability data for triage facility routing
    latitude = sa.Column(sa.Float, nullable=True)
    longitude = sa.Column(sa.Float, nullable=True)
    specialties = sa.Column(sa.JSON, default=list, nullable=False)
    is_emergency_capable = sa.Column(sa.Boolean, default=True, nullable=False)

    def __repr__(self):
        return f"<Hospital {self.id}: {self.name}>"
