"""
SQLAlchemy mixins — inherited by all models.

- TimestampMixin: created_at / updated_at
- TenantMixin: hospital_id FK (multi-tenancy)
- AuditMixin: created_by / updated_by FKs
"""

from datetime import datetime, timezone

import sqlalchemy as sa
from sqlalchemy import ForeignKey
from sqlalchemy.orm import declared_attr


def utcnow():
    return datetime.now(timezone.utc)


class TimestampMixin:
    """Auto-managed created_at and updated_at columns."""

    created_at = sa.Column(sa.DateTime, default=utcnow, nullable=False)
    updated_at = sa.Column(sa.DateTime, default=utcnow, onupdate=utcnow, nullable=False)


class TenantMixin:
    """Multi-tenancy — every tenant-scoped table gets hospital_id FK."""

    @declared_attr
    def hospital_id(cls):
        return sa.Column(
            sa.Integer,
            ForeignKey("hospitals.id", ondelete="CASCADE"),
            nullable=True,  # Nullable for super_admin (not scoped to a hospital)
            index=True,
        )


class AuditMixin:
    """Track who created/updated a record."""

    @declared_attr
    def created_by(cls):
        return sa.Column(sa.Integer, ForeignKey("users.id"), nullable=True)

    @declared_attr
    def updated_by(cls):
        return sa.Column(sa.Integer, ForeignKey("users.id"), nullable=True)
