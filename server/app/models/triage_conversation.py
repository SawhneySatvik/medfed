"""TriageConversation — anonymous chat audit log for the public triage widget.

Stores one row per assistant turn so we can compute "patients served"
metrics for GSC and replay sessions for QA. **No PII is logged**: the
client IP is hashed (SHA-256), and the user-side messages live in
plain text but are never read back through any read API. A 30-day TTL
sweep is planned for Phase 3.5.
"""

from datetime import datetime, timezone

import sqlalchemy as sa

from app.extensions import db
from app.models.base import TimestampMixin


class TriageConversation(db.Model, TimestampMixin):
    __tablename__ = "triage_conversations"

    id = sa.Column(sa.Integer, primary_key=True)
    session_id = sa.Column(sa.String(64), nullable=False, index=True)
    language = sa.Column(sa.String(10), nullable=False, default="en")
    user_message = sa.Column(sa.Text, nullable=False)
    assistant_response = sa.Column(sa.Text, nullable=True)
    urgency = sa.Column(sa.String(20), nullable=True)
    recommended_action = sa.Column(sa.Text, nullable=True)
    requested_geo_lat = sa.Column(sa.Float, nullable=True)
    requested_geo_lng = sa.Column(sa.Float, nullable=True)
    selected_hospital_id = sa.Column(
        sa.Integer, sa.ForeignKey("hospitals.id"), nullable=True
    )
    client_ip_hash = sa.Column(sa.String(64), nullable=True)
    occurred_at = sa.Column(
        sa.DateTime,
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    __table_args__ = (
        sa.Index("ix_triage_conversations_session_time", "session_id", "occurred_at"),
    )

    def __repr__(self):
        return (
            f"<TriageConversation session={self.session_id} "
            f"urgency={self.urgency}>"
        )
