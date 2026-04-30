"""Languages endpoint + Gemini mock-stream contract tests (Phase 3A)."""

from app.services import gemini_service


def test_languages_endpoint_returns_six_languages(client):
    resp = client.get("/api/v1/triage/languages")
    assert resp.status_code == 200
    items = resp.json["items"]
    assert len(items) == 6
    codes = {item["code"] for item in items}
    assert codes == {"en", "hi", "ta", "te", "bn", "kn"}
    for item in items:
        assert {"code", "name", "stt_locale"} <= item.keys()


def test_languages_endpoint_is_unauthenticated(client):
    """No JWT header sent — endpoint must still return 200."""
    resp = client.get("/api/v1/triage/languages")
    assert resp.status_code == 200


def test_mock_stream_yields_delta_then_final_for_english(app):
    """Public contract: stream_triage emits ('delta', str)+ then ('final', dict)."""
    with app.app_context():
        events = list(gemini_service.stream_triage([], "en"))
    kinds = [k for k, _ in events]
    assert kinds[-1] == "final"
    assert all(k == "delta" for k in kinds[:-1])
    assert len(kinds) > 1  # at least one delta + final

    payload = events[-1][1]
    assert {"assistant_reply", "urgency", "reasoning", "recommended_action"} <= payload.keys()
    assert payload["urgency"] in {"EMERGENCY", "URGENT", "ROUTINE"}


def test_mock_stream_falls_back_to_english_for_unknown_language(app):
    with app.app_context():
        events = list(gemini_service.stream_triage([], "xx"))
    final = events[-1][1]
    assert final["assistant_reply"] == gemini_service.MOCK_RESPONSES["en"]["assistant_reply"]


def test_mock_stream_uses_language_specific_copy_for_hindi(app):
    with app.app_context():
        events = list(gemini_service.stream_triage([], "hi"))
    final = events[-1][1]
    # Devanagari ⇒ confirms language-specific mock fired.
    assert any("ऀ" <= c <= "ॿ" for c in final["assistant_reply"])
