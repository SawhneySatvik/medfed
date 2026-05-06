"""Gemini service — wraps the `google-genai` SDK behind a streaming
interface, with a deterministic mock path for tests + offline dev.

Public contract
---------------
``stream_triage(messages, language)`` is a generator that yields
``(kind, payload)`` tuples for the API endpoint to forward as SSE:

- ``("delta", str)`` — incremental text token(s) for the assistant turn.
- ``("final", dict)`` — once the streamed turn is complete, a single
  structured payload:
  ``{"urgency": str, "reasoning": str, "recommended_action": str,
    "follow_up_questions": list[str]}``.
- ``("error", str)`` — any unrecoverable error, after which the
  generator stops.

The route handler treats these as opaque events; the contract is the
only thing it depends on. Both the live and mock implementations honour
it identically, so tests never call the real API.

Mode selection
--------------
- ``AI_MODE=mock`` (default) → canned response from ``MOCK_RESPONSES``,
  picked by language, streamed character-by-character. No SDK import.
- ``AI_MODE=live`` → real Gemini call via ``google.genai``. Requires
  ``GEMINI_API_KEY``.

The SDK is imported lazily so unit tests don't pay the import cost.
"""

from __future__ import annotations

import json
import logging
import time
from typing import Any, Dict, Generator, Iterable, List, Tuple

from flask import current_app

logger = logging.getLogger(__name__)

# ── Supported languages (single source of truth for the API + UI) ────

SUPPORTED_LANGUAGES: List[Dict[str, str]] = [
    {"code": "en", "name": "English", "stt_locale": "en-IN"},
    {"code": "hi", "name": "हिन्दी (Hindi)", "stt_locale": "hi-IN"},
    {"code": "ta", "name": "தமிழ் (Tamil)", "stt_locale": "ta-IN"},
    {"code": "te", "name": "తెలుగు (Telugu)", "stt_locale": "te-IN"},
    {"code": "bn", "name": "বাংলা (Bengali)", "stt_locale": "bn-IN"},
    {"code": "kn", "name": "ಕನ್ನಡ (Kannada)", "stt_locale": "kn-IN"},
]
SUPPORTED_LANGUAGE_CODES = {lang["code"] for lang in SUPPORTED_LANGUAGES}

URGENCY_LEVELS = ("EMERGENCY", "URGENT", "ROUTINE")

# ── System prompt + structured output schema ─────────────────────────

SYSTEM_PROMPT_TEMPLATE = """\
You are a medical triage assistant for a hospital management system in India.

Rules you must follow:
1. ALWAYS respond in {language_name} only. Never switch languages mid-message.
2. You are NOT a doctor. End every reply with a short safety disclaimer reminding the user to call emergency services for life-threatening symptoms and to consult a licensed clinician for diagnosis.
3. Ask one focused follow-up question at a time when more information is needed. Do not interrogate; keep the tone calm and reassuring.
4. Classify the conversation's overall urgency as one of:
   - EMERGENCY: chest pain with breathing difficulty, stroke signs, severe bleeding, anaphylaxis, suspected MI, loss of consciousness, severe trauma. Recommend the user call an ambulance / go to the nearest ER immediately.
   - URGENT: high fever with stiff neck, severe abdominal pain, fracture, persistent vomiting, dehydration in children, moderate respiratory distress. Recommend visiting an emergency department or urgent care within hours.
   - ROUTINE: cold/flu, mild rash, minor injury, chronic condition follow-up. Recommend booking an outpatient appointment.
5. Output the structured JSON payload requested by the schema. Keep `reasoning` short (1-2 sentences). The conversational reply should be 2-4 sentences.

Today's date is May 2026. The user is in India.
"""

URGENCY_RESPONSE_SCHEMA: Dict[str, Any] = {
    "type": "object",
    "properties": {
        "assistant_reply": {"type": "string"},
        "urgency": {"type": "string", "enum": list(URGENCY_LEVELS)},
        "reasoning": {"type": "string"},
        "recommended_action": {"type": "string"},
        "follow_up_questions": {
            "type": "array",
            "items": {"type": "string"},
            "maxItems": 3,
        },
    },
    "required": ["assistant_reply", "urgency", "reasoning", "recommended_action"],
}

# ── Mock responses — keyed by language. Language-specific copy keeps
#    the demo authentic without an API key. ───────────────────────────

MOCK_RESPONSES: Dict[str, Dict[str, Any]] = {
    "en": {
        "assistant_reply": (
            "I understand you're worried. Based on what you've shared, "
            "this sounds urgent and you should head to the nearest emergency "
            "department right away. Try to stay calm and have someone go with you. "
            "I'm not a doctor — please call emergency services if symptoms worsen."
        ),
        "urgency": "URGENT",
        "reasoning": "Symptoms described warrant in-person evaluation within hours.",
        "recommended_action": "Visit the nearest emergency department or call 108.",
        "follow_up_questions": [
            "When did the symptoms start?",
            "Have you taken any medication today?",
        ],
    },
    "hi": {
        "assistant_reply": (
            "मैं समझ सकता हूँ कि आप चिंतित हैं। आपने जो बताया उसके आधार पर, "
            "यह ज़रूरी लगता है — कृपया तुरंत निकटतम आपातकालीन विभाग में जाएँ। "
            "शांत रहने की कोशिश करें और किसी को साथ लेकर जाएँ। मैं डॉक्टर नहीं हूँ — "
            "लक्षण बिगड़ने पर 108 पर कॉल करें।"
        ),
        "urgency": "URGENT",
        "reasoning": "वर्णित लक्षणों के लिए कुछ घंटों में चिकित्सकीय जाँच आवश्यक है।",
        "recommended_action": "निकटतम आपातकालीन विभाग में जाएँ या 108 पर कॉल करें।",
        "follow_up_questions": [
            "लक्षण कब शुरू हुए?",
            "क्या आपने आज कोई दवा ली है?",
        ],
    },
    "ta": {
        "assistant_reply": (
            "உங்கள் கவலையை நான் புரிந்துகொள்கிறேன். நீங்கள் கூறியதன் அடிப்படையில், "
            "இது அவசரமானது போல் தோன்றுகிறது — உடனடியாக அருகிலுள்ள அவசர சிகிச்சை "
            "பிரிவுக்குச் செல்லவும். நான் டாக்டர் அல்ல — அறிகுறிகள் மோசமடைந்தால் 108 ஐ அழைக்கவும்."
        ),
        "urgency": "URGENT",
        "reasoning": "விவரிக்கப்பட்ட அறிகுறிகளுக்கு மணி நேரத்திற்குள் மருத்துவ ஆலோசனை தேவை.",
        "recommended_action": "அருகிலுள்ள அவசர சிகிச்சை பிரிவுக்குச் செல்லுங்கள் அல்லது 108 ஐ அழைக்கவும்.",
        "follow_up_questions": [
            "அறிகுறிகள் எப்போது தொடங்கின?",
            "இன்று ஏதேனும் மருந்து எடுத்தீர்களா?",
        ],
    },
    "te": {
        "assistant_reply": (
            "మీ ఆందోళనను నేను అర్థం చేసుకున్నాను. మీరు చెప్పిన దాని ఆధారంగా, "
            "ఇది అత్యవసరంగా ఉన్నట్లు అనిపిస్తుంది — దయచేసి వెంటనే సమీపంలోని "
            "ఎమర్జెన్సీ విభాగానికి వెళ్లండి. నేను డాక్టర్ కాదు — లక్షణాలు దిగజారితే 108కి కాల్ చేయండి."
        ),
        "urgency": "URGENT",
        "reasoning": "వివరించిన లక్షణాలకు గంటల్లోపు వైద్య పరీక్ష అవసరం.",
        "recommended_action": "సమీప ఎమర్జెన్సీ విభాగానికి వెళ్లండి లేదా 108కి కాల్ చేయండి.",
        "follow_up_questions": [
            "లక్షణాలు ఎప్పుడు మొదలయ్యాయి?",
            "ఈ రోజు ఏదైనా మందు తీసుకున్నారా?",
        ],
    },
    "bn": {
        "assistant_reply": (
            "আমি বুঝতে পারছি আপনি চিন্তিত। আপনি যা বলেছেন তার ভিত্তিতে, "
            "এটি জরুরি বলে মনে হচ্ছে — অনুগ্রহ করে এখনই নিকটতম ইমার্জেন্সি বিভাগে যান। "
            "আমি ডাক্তার নই — উপসর্গ খারাপ হলে ১০৮-এ কল করুন।"
        ),
        "urgency": "URGENT",
        "reasoning": "বর্ণিত উপসর্গগুলির জন্য কয়েক ঘণ্টার মধ্যে চিকিৎসা মূল্যায়ন প্রয়োজন।",
        "recommended_action": "নিকটতম ইমার্জেন্সি বিভাগে যান বা ১০৮-এ কল করুন।",
        "follow_up_questions": [
            "উপসর্গ কখন শুরু হয়েছিল?",
            "আজ কোনো ওষুধ নিয়েছেন কি?",
        ],
    },
    "kn": {
        "assistant_reply": (
            "ನಿಮ್ಮ ಆತಂಕವನ್ನು ನಾನು ಅರ್ಥಮಾಡಿಕೊಂಡಿದ್ದೇನೆ. ನೀವು ಹೇಳಿದ್ದರ ಆಧಾರದ ಮೇಲೆ, "
            "ಇದು ತುರ್ತು ಎಂದು ತೋರುತ್ತದೆ — ದಯವಿಟ್ಟು ಹತ್ತಿರದ ತುರ್ತು ವಿಭಾಗಕ್ಕೆ ತಕ್ಷಣ ಹೋಗಿ. "
            "ನಾನು ಡಾಕ್ಟರ್ ಅಲ್ಲ — ಲಕ್ಷಣಗಳು ಹದಗೆಟ್ಟರೆ 108ಕ್ಕೆ ಕರೆ ಮಾಡಿ."
        ),
        "urgency": "URGENT",
        "reasoning": "ವಿವರಿಸಲಾದ ಲಕ್ಷಣಗಳಿಗೆ ಗಂಟೆಗಳೊಳಗೆ ವೈದ್ಯಕೀಯ ಪರೀಕ್ಷೆ ಅಗತ್ಯ.",
        "recommended_action": "ಹತ್ತಿರದ ತುರ್ತು ವಿಭಾಗಕ್ಕೆ ಹೋಗಿ ಅಥವಾ 108ಕ್ಕೆ ಕರೆ ಮಾಡಿ.",
        "follow_up_questions": [
            "ಲಕ್ಷಣಗಳು ಯಾವಾಗ ಪ್ರಾರಂಭವಾದವು?",
            "ಇಂದು ಯಾವುದಾದರೂ ಔಷಧ ತೆಗೆದುಕೊಂಡಿದ್ದೀರಾ?",
        ],
    },
}

ChatMessage = Dict[str, str]  # {"role": "user"|"assistant", "text": str}
StreamEvent = Tuple[str, Any]


def _resolve_language(language: str) -> Dict[str, str]:
    for entry in SUPPORTED_LANGUAGES:
        if entry["code"] == language:
            return entry
    return SUPPORTED_LANGUAGES[0]


def _mock_stream(language: str) -> Generator[StreamEvent, None, None]:
    """Stream the canned response character-by-character.

    The pacing is exposed as a tiny sleep so the SSE consumer's animation
    looks alive in dev — turned off when the test config sets `TESTING`.
    """
    payload = MOCK_RESPONSES.get(language) or MOCK_RESPONSES["en"]
    text = payload["assistant_reply"]
    sleep_per_chunk = 0.0
    try:
        sleep_per_chunk = 0.0 if current_app.config.get("TESTING") else 0.01
    except RuntimeError:
        pass

    chunk_size = 6
    for i in range(0, len(text), chunk_size):
        yield ("delta", text[i : i + chunk_size])
        if sleep_per_chunk:
            time.sleep(sleep_per_chunk)
    final = {
        "assistant_reply": text,
        "urgency": payload["urgency"],
        "reasoning": payload["reasoning"],
        "recommended_action": payload["recommended_action"],
        "follow_up_questions": payload["follow_up_questions"],
    }
    yield ("final", final)


def _live_stream(
    messages: Iterable[ChatMessage], language: str
) -> Generator[StreamEvent, None, None]:
    """Talk to Gemini via google-genai. Imports are lazy so the mock
    path doesn't trigger them. Errors are caught and surfaced as
    ``("error", message)`` events without crashing the request."""
    try:
        from google import genai  # type: ignore[import-untyped]
        from google.genai import types  # type: ignore[import-untyped]
    except ImportError as exc:
        yield ("error", f"google-genai not installed: {exc}")
        return

    api_key = current_app.config.get("GEMINI_API_KEY", "")
    if not api_key:
        yield ("error", "GEMINI_API_KEY is not configured")
        return

    model = current_app.config.get("GEMINI_MODEL", "gemini-2.5-flash")
    language_name = _resolve_language(language)["name"]
    system_prompt = SYSTEM_PROMPT_TEMPLATE.format(language_name=language_name)

    contents: List[Any] = []
    for msg in messages:
        role = "user" if msg["role"] == "user" else "model"
        contents.append({"role": role, "parts": [{"text": msg["text"]}]})

    try:
        client = genai.Client(api_key=api_key)
        config = types.GenerateContentConfig(
            system_instruction=system_prompt,
            response_mime_type="application/json",
            response_schema=URGENCY_RESPONSE_SCHEMA,
            temperature=0.3,
        )
        # google-genai returns an iterator of GenerateContentResponse
        # chunks. We accumulate them server-side, parse the structured
        # JSON, then re-stream `assistant_reply` as text deltas — same
        # contract as the mock path. The slight TTFB cost vs forwarding
        # raw JSON fragments is worth a uniform interface for the route
        # handler + the React consumer.
        accumulated = ""
        for chunk in client.models.generate_content_stream(
            model=model, contents=contents, config=config
        ):
            text = getattr(chunk, "text", None)
            if text:
                accumulated += text
        try:
            parsed = json.loads(accumulated)
        except json.JSONDecodeError:
            yield ("error", "Gemini response was not valid JSON")
            return
        # Sanity-check schema before forwarding.
        urgency = parsed.get("urgency")
        if urgency not in URGENCY_LEVELS:
            urgency = "ROUTINE"
            parsed["urgency"] = urgency
        reply = parsed.get("assistant_reply") or ""
        chunk_size = 12
        for i in range(0, len(reply), chunk_size):
            yield ("delta", reply[i : i + chunk_size])
        yield ("final", parsed)
    except Exception as exc:  # pragma: no cover — network paths
        logger.exception("Gemini call failed")
        yield ("error", f"Gemini call failed: {exc}")


def stream_triage(
    messages: Iterable[ChatMessage], language: str
) -> Generator[StreamEvent, None, None]:
    """Public entry point used by the Flask route handler."""
    if language not in SUPPORTED_LANGUAGE_CODES:
        language = "en"

    mode = current_app.config.get("AI_MODE", "mock")
    if mode == "live":
        yield from _live_stream(messages, language)
    else:
        yield from _mock_stream(language)


# ── Phase 3.5: non-streaming structured-output helper ────────────────


class GeminiError(RuntimeError):
    """Raised when a structured-output call fails (parse error, no key,
    SDK exception). The clinical service catches and surfaces these as
    HTTP 502s so the doctor sees a clear retry-able failure."""


def generate_structured(
    *,
    system_prompt: str,
    user_prompt: str,
    response_schema: Dict[str, Any],
    mock_response: Dict[str, Any],
    temperature: float = 0.2,
) -> Dict[str, Any]:
    """One-shot Gemini call that returns a parsed JSON object.

    Used by the doctor-facing clinical AI features (SOAP summary,
    ICD-10 suggest, discharge summary) where the route handler doesn't
    need streaming — just give me the structured output.

    Mode selection:
      - ``AI_MODE=mock`` → return ``mock_response`` deepcopy unchanged.
      - ``AI_MODE=live`` → call Gemini with ``response_schema`` enforcement.
        Raises :class:`GeminiError` on any failure (no API key, bad JSON,
        SDK exception). Caller is expected to translate to HTTP.
    """
    mode = current_app.config.get("AI_MODE", "mock")
    if mode != "live":
        # Deep copy via json round-trip so callers can safely mutate.
        return json.loads(json.dumps(mock_response))

    try:
        from google import genai  # type: ignore[import-untyped]
        from google.genai import types  # type: ignore[import-untyped]
    except ImportError as exc:
        raise GeminiError(f"google-genai not installed: {exc}") from exc

    api_key = current_app.config.get("GEMINI_API_KEY", "")
    if not api_key:
        raise GeminiError("GEMINI_API_KEY is not configured")

    model = current_app.config.get("GEMINI_MODEL", "gemini-2.5-flash")

    try:
        client = genai.Client(api_key=api_key)
        config = types.GenerateContentConfig(
            system_instruction=system_prompt,
            response_mime_type="application/json",
            response_schema=response_schema,
            temperature=temperature,
        )
        response = client.models.generate_content(
            model=model,
            contents=[{"role": "user", "parts": [{"text": user_prompt}]}],
            config=config,
        )
        text = getattr(response, "text", "") or ""
    except Exception as exc:  # pragma: no cover — network paths
        logger.exception("Gemini structured call failed")
        raise GeminiError(f"Gemini call failed: {exc}") from exc

    try:
        return json.loads(text)
    except json.JSONDecodeError as exc:
        raise GeminiError(
            f"Gemini response was not valid JSON: {text[:200]}"
        ) from exc
