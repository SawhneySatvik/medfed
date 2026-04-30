"""Triage service — coordinates one chat turn end-to-end.

Responsibilities:

1. Validate inbound history (`max_turns`) so a single session can't run
   the bill up unbounded — caps come from app config.
2. Hash the client IP (SHA-256) once at the top of the request so we
   don't ever store the raw IP in `triage_conversations`.
3. Call `gemini_service.stream_triage`, forwarding `(kind, payload)`
   tuples to the route handler unchanged so the SSE writer stays
   simple.
4. Persist exactly one `TriageConversation` row per turn — at the end,
   regardless of success or failure. If a final event fires, urgency +
   recommended_action are populated; if the stream errors out, the row
   is still inserted with `assistant_response="<error: …>"` for
   forensics. Geo coordinates are saved when present (for cohort-style
   analytics in 3.5).
"""

from __future__ import annotations

import hashlib
import logging
import math
from typing import Any, Dict, Generator, Iterable, List, Tuple
from urllib.parse import urlencode

from flask import current_app

from app.extensions import db
from app.models.hospital import Hospital
from app.models.triage_conversation import TriageConversation
from app.services import gemini_service

logger = logging.getLogger(__name__)

EARTH_RADIUS_KM = 6371.0
MAPS_DIRECTIONS_BASE = "https://www.google.com/maps/dir/"

# Public re-exports so the route handler doesn't need two imports.
SUPPORTED_LANGUAGE_CODES = gemini_service.SUPPORTED_LANGUAGE_CODES

ChatRequest = Dict[str, Any]  # validated TriageChatRequestSchema payload
StreamEvent = Tuple[str, Any]


def hash_ip(ip: str | None) -> str | None:
    if not ip:
        return None
    return hashlib.sha256(ip.encode()).hexdigest()


def haversine_km(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    """Great-circle distance in kilometres between two (lat, lng) pairs."""
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    delta_phi = math.radians(lat2 - lat1)
    delta_lambda = math.radians(lng2 - lng1)
    a = (
        math.sin(delta_phi / 2) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(delta_lambda / 2) ** 2
    )
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return EARTH_RADIUS_KM * c


def _maps_directions_url(lat: float, lng: float) -> str:
    """Google Maps deep-link to driving directions to a coordinate.

    Works on mobile (opens the Maps app) and desktop (renders the
    web Maps view).
    """
    params = {
        "api": "1",
        "destination": f"{lat},{lng}",
        "travelmode": "driving",
    }
    return f"{MAPS_DIRECTIONS_BASE}?{urlencode(params)}"


def nearest_hospitals(
    *,
    latitude: float,
    longitude: float,
    urgency: str = "URGENT",
    limit: int = 3,
) -> List[Dict[str, Any]]:
    """Top-N nearest active hospitals by haversine distance.

    Filters:
      - Skips hospitals with no `latitude`/`longitude` so they don't
        dominate the list with NULL placeholders.
      - When `urgency=EMERGENCY`, only includes hospitals where
        `is_emergency_capable=True`.
    """
    query = Hospital.query.filter(
        Hospital.is_active.is_(True),
        Hospital.latitude.isnot(None),
        Hospital.longitude.isnot(None),
    )
    if (urgency or "").upper() == "EMERGENCY":
        query = query.filter(Hospital.is_emergency_capable.is_(True))

    rows: List[Dict[str, Any]] = []
    for hospital in query.all():
        distance = haversine_km(
            latitude, longitude, float(hospital.latitude), float(hospital.longitude)
        )
        rows.append(
            {
                "hospital_id": hospital.id,
                "name": hospital.name,
                "city": hospital.city,
                "distance_km": round(distance, 2),
                "is_emergency_capable": bool(hospital.is_emergency_capable),
                "specialties": list(hospital.specialties or []),
                "maps_directions_url": _maps_directions_url(
                    float(hospital.latitude),
                    float(hospital.longitude),
                ),
            }
        )
    rows.sort(key=lambda r: r["distance_km"])
    return rows[: max(1, min(limit, 10))]


def _build_messages(history: Iterable[Dict[str, str]], user_message: str) -> list[Dict[str, str]]:
    """Transform the validated history list + new user message into the
    flat message stream that ``gemini_service`` expects."""
    messages = []
    for turn in history or []:
        role = turn.get("role")
        text = turn.get("text", "").strip()
        if role in ("user", "assistant") and text:
            messages.append({"role": role, "text": text})
    messages.append({"role": "user", "text": user_message})
    return messages


def _persist(
    *,
    request: ChatRequest,
    client_ip_hash: str | None,
    assistant_response: str,
    urgency: str | None,
    recommended_action: str | None,
) -> None:
    row = TriageConversation(
        session_id=request["session_id"],
        language=request["language"],
        user_message=request["message"],
        assistant_response=assistant_response,
        urgency=urgency,
        recommended_action=recommended_action,
        requested_geo_lat=request.get("latitude"),
        requested_geo_lng=request.get("longitude"),
        client_ip_hash=client_ip_hash,
    )
    db.session.add(row)
    db.session.commit()


def stream_chat(
    request: ChatRequest,
    *,
    client_ip: str | None,
) -> Generator[StreamEvent, None, None]:
    """Generator producing SSE-shaped events for one chat turn.

    Yields the same ``(kind, payload)`` tuples emitted by
    ``gemini_service.stream_triage`` plus enforces side-effects
    (persistence, max-turn guard).
    """
    # Enforce turn cap before any Gemini work.
    max_turns = int(current_app.config.get("MAX_TRIAGE_TURNS", 10))
    history = list(request.get("history") or [])
    if len(history) > max_turns * 2:
        yield ("error", f"Conversation exceeded {max_turns} turns; please refresh.")
        return

    # Normalise language to a supported one (defensive — schema also validates).
    if request.get("language") not in SUPPORTED_LANGUAGE_CODES:
        request = {**request, "language": "en"}

    messages = _build_messages(history, request["message"])
    ip_hash = hash_ip(client_ip)

    accumulated_reply = ""
    final_payload: Dict[str, Any] | None = None
    error_message: str | None = None

    try:
        try:
            for kind, payload in gemini_service.stream_triage(
                messages, request["language"]
            ):
                if kind == "delta":
                    accumulated_reply += payload
                elif kind == "final":
                    final_payload = payload
                elif kind == "error":
                    error_message = payload
                yield (kind, payload)
                if kind == "error":
                    break
        except GeneratorExit:
            # Client disconnected mid-stream. Re-raise after the
            # `finally` block has logged what we have so far.
            raise
        except Exception as exc:
            logger.exception("triage stream blew up")
            error_message = f"Internal error: {exc}"
            try:
                yield ("error", error_message)
            except Exception:
                pass
    finally:
        # Persist once, regardless of how the generator exited (final
        # event, error event, or client disconnect). Even partial
        # conversations are useful for analytics.
        try:
            if final_payload is not None:
                assistant_response = (
                    final_payload.get("assistant_reply") or accumulated_reply
                )
                urgency = final_payload.get("urgency")
                recommended = final_payload.get("recommended_action")
            elif error_message:
                assistant_response = f"<error: {error_message}>"
                urgency = None
                recommended = None
            elif accumulated_reply:
                # Disconnect before final event — keep partial text.
                assistant_response = f"<partial: {accumulated_reply}>"
                urgency = None
                recommended = None
            else:
                assistant_response = "<no response>"
                urgency = None
                recommended = None

            _persist(
                request=request,
                client_ip_hash=ip_hash,
                assistant_response=assistant_response,
                urgency=urgency,
                recommended_action=recommended,
            )
        except Exception:
            logger.exception("triage persistence failed; continuing")
            db.session.rollback()
