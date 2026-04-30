"""Public triage chatbot endpoints — anonymous, rate-limited.

Sub-phase 3A shipped `/languages` + stubs for `/chat` and
`/nearest-facilities`. Sub-phase 3B replaces the `/chat` stub with a
real SSE implementation backed by `triage_service`. `/nearest-facilities`
remains a stub until 3D.
"""

import json

from flask import Response, current_app, request, stream_with_context
from flask.views import MethodView
from flask_smorest import Blueprint, abort

from app.extensions import limiter
from app.schemas.triage import (
    LanguageListSchema,
    NearestFacilitiesRequestSchema,
    NearestFacilitiesResponseSchema,
    TriageChatRequestSchema,
)
from app.services import gemini_service, triage_service


def _sse_event(kind: str, payload) -> str:
    """Format a Server-Sent Event line. Named events let the frontend
    register handlers per kind (delta / final / error)."""
    body = json.dumps(payload) if not isinstance(payload, str) else json.dumps({"text": payload})
    return f"event: {kind}\ndata: {body}\n\n"

blp = Blueprint("triage", __name__, description="Public triage chatbot")


def _rate_limit():
    """Resolve the rate-limit string from app config so operators can
    override per environment without re-deploying. Falls back to a
    sensible default if the var is missing."""
    return current_app.config.get(
        "TRIAGE_RATE_LIMIT", "10 per minute, 100 per day"
    )


@blp.route("/languages")
class TriageLanguages(MethodView):
    @blp.response(200, LanguageListSchema)
    def get(self):
        """Supported triage languages (single source of truth shared with the UI)."""
        return {"items": gemini_service.SUPPORTED_LANGUAGES}


@blp.route("/chat")
class TriageChat(MethodView):
    decorators = [limiter.limit(lambda: _rate_limit())]

    @blp.arguments(TriageChatRequestSchema)
    def post(self, data):
        """SSE stream of the assistant's reply.

        Returns ``text/event-stream`` with named events:
          - ``event: delta`` — incremental ``{"text": str}`` chunks of the assistant reply.
          - ``event: final`` — full structured payload ``{urgency, reasoning, recommended_action, follow_up_questions, assistant_reply}`` once the turn is complete.
          - ``event: error`` — terminal ``{"text": str}`` if anything fails.

        Persists exactly one ``TriageConversation`` row per turn for
        analytics and forensics; client IP is hashed (SHA-256), never
        stored raw.
        """
        # Capture IP outside the generator so request context isn't
        # required inside `stream_with_context`.
        client_ip = request.headers.get("X-Forwarded-For", request.remote_addr)
        if client_ip and "," in client_ip:
            # First entry of XFF is the originating client.
            client_ip = client_ip.split(",")[0].strip()

        @stream_with_context
        def generate():
            for kind, payload in triage_service.stream_chat(
                data, client_ip=client_ip
            ):
                yield _sse_event(kind, payload)

        headers = {
            "Cache-Control": "no-cache",
            # Disable proxy buffering (nginx/Cloud Run) so chunks reach
            # the browser as they're produced.
            "X-Accel-Buffering": "no",
        }
        return Response(
            generate(), mimetype="text/event-stream", headers=headers
        )


@blp.route("/nearest-facilities")
class TriageNearestFacilities(MethodView):
    decorators = [limiter.limit(lambda: _rate_limit())]

    @blp.arguments(NearestFacilitiesRequestSchema)
    @blp.response(200, NearestFacilitiesResponseSchema)
    def post(self, data):
        """Top-N nearest hospitals by haversine distance.

        Filters hospitals without coordinates; when ``urgency=EMERGENCY``
        also filters to ``is_emergency_capable=True``. Each row carries
        a Google Maps deep-link to driving directions.
        """
        rows = triage_service.nearest_hospitals(
            latitude=data["latitude"],
            longitude=data["longitude"],
            urgency=data.get("urgency", "URGENT"),
            limit=data.get("limit", 3),
        )
        return {"items": rows}
