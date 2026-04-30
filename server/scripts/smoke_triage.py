"""End-to-end triage smoke against a running server.

Usage:
    flask run --no-reload --port 8000      # in another terminal (mock mode is fine)
    python scripts/smoke_triage.py [--language en|hi|ta|te|bn|kn]

Walks the full Phase 3 flow:
  1. GET /triage/languages — confirm 6-language vocabulary.
  2. POST /triage/chat (SSE) — assert delta+ then final, urgency in expected set,
     reconstructed deltas equal the assistant_reply.
  3. POST /triage/nearest-facilities — Bangalore origin, urgency=URGENT,
     assert at least one row + maps_directions_url shape.
  4. POST /triage/nearest-facilities — urgency=EMERGENCY, assert all
     returned hospitals are emergency-capable.

No DB access — pure HTTP. Designed for CI / local-demo / GSC live URL.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import urllib.error
from typing import Any, Dict
from urllib import request as urlrequest

DEFAULT_BASE = "http://localhost:8000/api/v1"

EXPECTED_LANGS = {"en", "hi", "ta", "te", "bn", "kn"}
URGENCY_VALUES = {"EMERGENCY", "URGENT", "ROUTINE"}


def _http_get(url: str) -> Dict[str, Any]:
    with urlrequest.urlopen(url, timeout=10) as resp:
        return json.loads(resp.read().decode())


def _http_post_json(url: str, body: Any) -> Dict[str, Any]:
    req = urlrequest.Request(
        url,
        data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urlrequest.urlopen(req, timeout=15) as resp:
            return json.loads(resp.read().decode())
    except urllib.error.HTTPError as exc:
        body_text = exc.read().decode()[:200]
        raise RuntimeError(f"POST {url} → {exc.code}: {body_text}") from exc


def _http_post_sse(url: str, body: Any) -> list[Dict[str, Any]]:
    """Open an SSE response and parse all event frames into a list."""
    req = urlrequest.Request(
        url,
        data=json.dumps(body).encode(),
        headers={
            "Content-Type": "application/json",
            "Accept": "text/event-stream",
        },
        method="POST",
    )
    with urlrequest.urlopen(req, timeout=30) as resp:
        text = resp.read().decode()

    events: list[Dict[str, Any]] = []
    for raw in re.split(r"\n\n+", text):
        raw = raw.strip()
        if not raw:
            continue
        kind: str | None = None
        data_lines: list[str] = []
        for line in raw.split("\n"):
            if line.startswith("event:"):
                kind = line[len("event:"):].strip()
            elif line.startswith("data:"):
                data_lines.append(line[len("data:"):].strip())
        if kind and data_lines:
            try:
                events.append(
                    {"event": kind, "data": json.loads("\n".join(data_lines))}
                )
            except json.JSONDecodeError:
                events.append({"event": kind, "data": "\n".join(data_lines)})
    return events


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base", default=DEFAULT_BASE)
    parser.add_argument(
        "--language",
        default="en",
        choices=sorted(EXPECTED_LANGS),
        help="Triage UI language code.",
    )
    args = parser.parse_args()

    print(f"[smoke] base={args.base} lang={args.language}")

    # 1. Languages.
    langs = _http_get(f"{args.base}/triage/languages")
    codes = {lang["code"] for lang in langs["items"]}
    if codes != EXPECTED_LANGS:
        print(
            f"[smoke] FAIL: expected {EXPECTED_LANGS}, got {codes}",
            file=sys.stderr,
        )
        return 2
    print(f"[smoke] languages: {len(codes)} OK")

    # 2. Chat.
    chat_body = {
        "session_id": "smoke-triage-001",
        "language": args.language,
        "message": (
            "मुझे सीने में तेज़ दर्द और साँस लेने में दिक्कत है"
            if args.language == "hi"
            else "I have severe chest pain and trouble breathing"
        ),
        "history": [],
    }
    events = _http_post_sse(f"{args.base}/triage/chat", chat_body)
    if not events:
        print("[smoke] FAIL: no SSE events returned", file=sys.stderr)
        return 3
    kinds = [e["event"] for e in events]
    if kinds[-1] != "final":
        print(
            f"[smoke] FAIL: expected last event 'final', got {kinds[-1]}",
            file=sys.stderr,
        )
        return 4

    final = events[-1]["data"]
    if final.get("urgency") not in URGENCY_VALUES:
        print(
            f"[smoke] FAIL: urgency '{final.get('urgency')}' not in {URGENCY_VALUES}",
            file=sys.stderr,
        )
        return 5

    deltas = "".join(
        e["data"]["text"] for e in events if e["event"] == "delta"
    )
    if deltas != final["assistant_reply"]:
        print(
            "[smoke] FAIL: concatenated deltas don't match assistant_reply",
            file=sys.stderr,
        )
        print(f"  deltas:           {deltas[:80]!r}", file=sys.stderr)
        print(f"  assistant_reply:  {final['assistant_reply'][:80]!r}", file=sys.stderr)
        return 6
    print(
        f"[smoke] chat OK — {len(events)-1} deltas, urgency={final['urgency']}, "
        f"reply len={len(final['assistant_reply'])}"
    )

    # 3. Nearest facilities — URGENT.
    urgent = _http_post_json(
        f"{args.base}/triage/nearest-facilities",
        {"latitude": 12.9716, "longitude": 77.5946, "urgency": "URGENT"},
    )["items"]
    if not urgent:
        print(
            "[smoke] FAIL: URGENT nearest-facilities returned no rows",
            file=sys.stderr,
        )
        return 7
    first = urgent[0]
    if not first.get("maps_directions_url", "").startswith(
        "https://www.google.com/maps/dir/"
    ):
        print(
            "[smoke] FAIL: maps_directions_url shape unexpected",
            file=sys.stderr,
        )
        return 8
    print(
        f"[smoke] nearest URGENT: {len(urgent)} rows, closest={first['name']} "
        f"({first['distance_km']:.1f} km)"
    )

    # 4. Nearest facilities — EMERGENCY filters out non-capable.
    emergency = _http_post_json(
        f"{args.base}/triage/nearest-facilities",
        {"latitude": 12.9716, "longitude": 77.5946, "urgency": "EMERGENCY"},
    )["items"]
    if any(not row["is_emergency_capable"] for row in emergency):
        print(
            "[smoke] FAIL: EMERGENCY filter let through a non-capable hospital",
            file=sys.stderr,
        )
        return 9
    print(
        f"[smoke] nearest EMERGENCY: {len(emergency)} rows (all emergency-capable)"
    )

    print("[smoke] OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
