"""Triage /chat endpoint — SSE happy path + persistence + edge cases."""

import json
import re
from typing import Iterable

from app.extensions import db
from app.models.triage_conversation import TriageConversation
from app.services import triage_service


def _parse_sse(stream: Iterable[bytes]) -> list[dict]:
    """Decode a `text/event-stream` body into ordered ``[{event, data}]``."""
    buffer = b"".join(stream).decode("utf-8")
    events = []
    for raw in re.split(r"\n\n+", buffer):
        raw = raw.strip()
        if not raw:
            continue
        event = None
        data_lines = []
        for line in raw.split("\n"):
            if line.startswith("event:"):
                event = line[len("event:"):].strip()
            elif line.startswith("data:"):
                data_lines.append(line[len("data:"):].strip())
        if event and data_lines:
            try:
                events.append(
                    {"event": event, "data": json.loads("\n".join(data_lines))}
                )
            except json.JSONDecodeError:
                events.append({"event": event, "data": "\n".join(data_lines)})
    return events


_VALID_BODY = {
    "session_id": "smoke-test-session",
    "language": "en",
    "message": "I have a sharp chest pain and feel breathless.",
    "history": [],
}


def test_chat_streams_deltas_then_final_in_mock_mode(client, app):
    resp = client.post("/api/v1/triage/chat", json=_VALID_BODY)
    assert resp.status_code == 200
    assert resp.mimetype == "text/event-stream"
    events = _parse_sse(resp.response)

    kinds = [e["event"] for e in events]
    assert kinds[-1] == "final"
    assert all(k == "delta" for k in kinds[:-1])
    assert len(kinds) > 1

    final = events[-1]["data"]
    assert {"assistant_reply", "urgency", "reasoning", "recommended_action"} <= final.keys()
    assert final["urgency"] in {"EMERGENCY", "URGENT", "ROUTINE"}

    # Concatenated deltas must reconstruct the assistant_reply exactly —
    # this is the contract the React consumer relies on.
    reconstructed = "".join(e["data"]["text"] for e in events if e["event"] == "delta")
    assert reconstructed == final["assistant_reply"]


def test_chat_persists_one_triage_conversation_row(client, app):
    with app.app_context():
        before = TriageConversation.query.count()

    resp = client.post("/api/v1/triage/chat", json=_VALID_BODY)
    list(resp.response)  # exhaust the generator so persistence runs
    assert resp.status_code == 200

    with app.app_context():
        rows = TriageConversation.query.order_by(TriageConversation.id.desc()).all()
        assert len(rows) == before + 1
        row = rows[0]
        assert row.session_id == _VALID_BODY["session_id"]
        assert row.language == "en"
        assert row.user_message == _VALID_BODY["message"]
        assert row.urgency in {"EMERGENCY", "URGENT", "ROUTINE"}
        assert row.assistant_response  # non-empty
        # IP hash present (test client uses 127.0.0.1).
        assert row.client_ip_hash and len(row.client_ip_hash) == 64


def test_chat_persists_geo_when_provided(client, app):
    body = {**_VALID_BODY, "latitude": 12.97, "longitude": 77.59}
    resp = client.post("/api/v1/triage/chat", json=body)
    list(resp.response)
    with app.app_context():
        row = TriageConversation.query.order_by(TriageConversation.id.desc()).first()
        assert row.requested_geo_lat == 12.97
        assert row.requested_geo_lng == 77.59


def test_chat_rejects_message_too_long(client):
    body = {**_VALID_BODY, "message": "x" * 4001}
    resp = client.post("/api/v1/triage/chat", json=body)
    assert resp.status_code in (400, 422)


def test_chat_rejects_history_too_long(client):
    body = {
        **_VALID_BODY,
        "history": [{"role": "user", "text": "hi"}] * 21,
    }
    resp = client.post("/api/v1/triage/chat", json=body)
    assert resp.status_code in (400, 422)


def test_chat_rejects_invalid_language_via_schema(client):
    """Schema enforces 2-10 chars on `language`; service additionally
    coerces unknown but well-shaped codes to 'en'."""
    resp = client.post(
        "/api/v1/triage/chat", json={**_VALID_BODY, "language": "x"}
    )
    assert resp.status_code in (400, 422)


def test_chat_coerces_unknown_language_to_english(client, app):
    """Unknown but well-shaped language codes (passes schema length check)
    are silently coerced to English by the service so the user gets a
    response. The persisted row records the *coerced* language since
    that's what the model actually answered in."""
    resp = client.post(
        "/api/v1/triage/chat", json={**_VALID_BODY, "language": "fr"}
    )
    assert resp.status_code == 200
    list(resp.response)
    with app.app_context():
        row = TriageConversation.query.order_by(TriageConversation.id.desc()).first()
        assert row.language == "en"
        # Reply content matches the English mock.
        assert "I'm not a doctor" in row.assistant_response


def test_history_max_turns_enforced(client, app):
    """Exceeding MAX_TRIAGE_TURNS in the *runtime* check (independent of
    schema's 20-cap) yields an error event, not a 200-with-final."""
    # Schema allows up to 20 history entries (10 turns). MAX_TRIAGE_TURNS
    # default is 10 → service threshold is 20 entries. Push history right
    # to the schema cap and bump MAX_TRIAGE_TURNS down for one request to
    # trigger the runtime guard cleanly.
    long_history = [{"role": "user", "text": "x"}] * 18
    with app.app_context():
        app.config["MAX_TRIAGE_TURNS"] = 5  # service cap = 10 entries
    body = {**_VALID_BODY, "history": long_history}
    resp = client.post("/api/v1/triage/chat", json=body)
    assert resp.status_code == 200  # endpoint still returns 200; error in stream
    events = _parse_sse(resp.response)
    kinds = [e["event"] for e in events]
    assert "error" in kinds
    assert "final" not in kinds


def test_hash_ip_is_stable_and_64_hex():
    a = triage_service.hash_ip("203.0.113.5")
    b = triage_service.hash_ip("203.0.113.5")
    c = triage_service.hash_ip("203.0.113.6")
    assert a == b
    assert a != c
    assert len(a) == 64
    assert all(ch in "0123456789abcdef" for ch in a)
    assert triage_service.hash_ip(None) is None
    assert triage_service.hash_ip("") is None
