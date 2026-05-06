"""Doctor-facing clinical AI tasks — SOAP summary, ICD-10 suggest,
discharge summary. Each task wraps :func:`gemini_service.generate_structured`
with a task-specific prompt + JSON schema + deterministic mock response.

Drug-interaction checking is **not** here — see
:mod:`app.services.drug_interaction_service`.
"""

from __future__ import annotations

import logging
from typing import Any, Dict, List

from app.models.consultation import Consultation
from app.models.lab_order import LabOrder
from app.models.patient import Patient
from app.models.prescription import Prescription
from app.services.gemini_service import generate_structured

logger = logging.getLogger(__name__)


# ── SOAP summarisation ───────────────────────────────────────────────

_SOAP_SUMMARY_PROMPT = """\
You are a clinical scribe assisting a doctor. Read the SOAP note +
vitals + assigned ICD-10 codes below and produce a structured summary
that another clinician could read in 20 seconds.

Rules:
- Be concise. The summary itself should be 2-3 sentences.
- `key_findings` = 3 to 5 bullet-style findings, each ≤12 words.
- `differential_diagnoses` = up to 4 plausible alternatives the doctor
  may want to rule out, each 2-5 words.
- Do NOT invent labs, vitals, or history that aren't in the input.
- Output valid JSON only. No markdown, no preamble.
"""

_SOAP_SUMMARY_SCHEMA: Dict[str, Any] = {
    "type": "object",
    "properties": {
        "summary": {"type": "string"},
        "key_findings": {
            "type": "array",
            "items": {"type": "string"},
            "maxItems": 5,
        },
        "differential_diagnoses": {
            "type": "array",
            "items": {"type": "string"},
            "maxItems": 4,
        },
    },
    "required": ["summary", "key_findings"],
}

_SOAP_SUMMARY_MOCK: Dict[str, Any] = {
    "summary": (
        "Patient presents with the chief complaint described in the "
        "subjective; vitals are within reported ranges. Assessment "
        "matches the recorded diagnosis. Plan is consistent with "
        "guideline-based outpatient management."
    ),
    "key_findings": [
        "Symptoms consistent with stated diagnosis",
        "No abnormal vitals flagged",
        "Plan aligns with the assessment",
    ],
    "differential_diagnoses": [
        "Atypical presentation",
        "Comorbidity-driven variant",
    ],
}


# ── ICD-10 suggestion ────────────────────────────────────────────────

_ICD10_PROMPT = """\
You are a medical coder. Given the free-text diagnosis below, suggest
the top 3 ICD-10 codes that best match. Use ICD-10-CM (US) codes;
stick to canonical 3-7 character codes (no dashes, no extra spaces).

Rules:
- Each suggestion has the `code`, the official `description`, and a
  `confidence` between 0.0 and 1.0.
- Confidence sums need NOT equal 1; treat each as an independent score.
- If the text is too vague to code, return an empty `suggestions` array
  and explain why in `notes`.
- Output valid JSON only.
"""

_ICD10_SCHEMA: Dict[str, Any] = {
    "type": "object",
    "properties": {
        "suggestions": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "code": {"type": "string"},
                    "description": {"type": "string"},
                    "confidence": {"type": "number"},
                },
                "required": ["code", "description", "confidence"],
            },
            "maxItems": 3,
        },
        "notes": {"type": "string"},
    },
    "required": ["suggestions"],
}

_ICD10_MOCK: Dict[str, Any] = {
    "suggestions": [
        {
            "code": "R51",
            "description": "Headache",
            "confidence": 0.72,
        },
        {
            "code": "G44.2",
            "description": "Tension-type headache",
            "confidence": 0.61,
        },
        {
            "code": "G43.909",
            "description": "Migraine, unspecified, not intractable, without status migrainosus",
            "confidence": 0.41,
        },
    ],
    "notes": (
        "Demo response — replace with live Gemini output by setting "
        "AI_MODE=live and supplying GEMINI_API_KEY."
    ),
}


# ── Discharge summary ────────────────────────────────────────────────

_DISCHARGE_PROMPT = """\
You are drafting a discharge summary that the patient and downstream
clinicians will read. Use the consultation, prescription, and lab
context below.

Rules:
- `summary` is the one-paragraph clinical narrative (3-5 sentences).
- `medications_at_discharge` lists each drug with dose + frequency +
  duration if known; if no prescription was given, return [].
- `follow_up_instructions` is 2-4 plain-language bullets the patient
  should follow over the next 1-2 weeks.
- `red_flags` lists 2-3 symptoms that should bring the patient back
  immediately. Keep them specific (e.g. "fever above 39°C", not "if
  worse").
- Use simple, patient-friendly language — no jargon, no Latin
  abbreviations. Output JSON only.
"""

_DISCHARGE_SCHEMA: Dict[str, Any] = {
    "type": "object",
    "properties": {
        "summary": {"type": "string"},
        "medications_at_discharge": {
            "type": "array",
            "items": {"type": "string"},
        },
        "follow_up_instructions": {
            "type": "array",
            "items": {"type": "string"},
            "maxItems": 4,
        },
        "red_flags": {
            "type": "array",
            "items": {"type": "string"},
            "maxItems": 3,
        },
    },
    "required": [
        "summary",
        "medications_at_discharge",
        "follow_up_instructions",
        "red_flags",
    ],
}

_DISCHARGE_MOCK: Dict[str, Any] = {
    "summary": (
        "The patient was evaluated for the symptoms documented in the "
        "consultation. The clinical assessment supported a working "
        "diagnosis consistent with the recorded ICD-10 codes, and a "
        "treatment plan was initiated as outlined below. The patient "
        "was stable at the time of discharge and counselled on "
        "expected recovery and follow-up."
    ),
    "medications_at_discharge": [
        "Continue prescribed medications as listed on the chart.",
    ],
    "follow_up_instructions": [
        "Take medications as prescribed and complete the full course.",
        "Rest, hydrate, and avoid strenuous activity for 48 hours.",
        "Schedule a follow-up appointment in 7 days.",
    ],
    "red_flags": [
        "High fever above 39°C that doesn't respond to medication",
        "Severe chest pain or difficulty breathing",
        "Sudden weakness or confusion",
    ],
}


# ── Public entry points ──────────────────────────────────────────────


def _format_consultation_context(consultation: Consultation) -> str:
    """Compose a compact text block representing the consultation, ready
    to drop into the user prompt of any clinical task."""
    patient: Patient = consultation.patient if consultation.patient_id else None  # type: ignore[assignment]
    icd_codes = consultation.icd10_codes or []
    vitals = consultation.vitals or {}
    parts = [
        "## Consultation",
        f"Subjective: {consultation.subjective or '—'}",
        f"Objective: {consultation.objective or '—'}",
        f"Assessment: {consultation.assessment or '—'}",
        f"Plan: {consultation.plan or '—'}",
        f"Diagnosis (free-text): {consultation.diagnosis or '—'}",
        f"ICD-10 codes: {', '.join(c.get('code', '') for c in icd_codes) or '—'}",
        f"Vitals: {vitals or '—'}",
    ]
    if patient:
        age = None
        if patient.date_of_birth:
            from datetime import date
            today = date.today()
            age = today.year - patient.date_of_birth.year
        parts.insert(
            0,
            f"## Patient — {patient.first_name} {patient.last_name}, "
            f"age {age or '—'}, gender {patient.gender or '—'}, "
            f"allergies: {', '.join(patient.allergies or []) or 'none'}.",
        )
    return "\n".join(parts)


def summarise_soap(consultation: Consultation) -> Dict[str, Any]:
    """Generate a structured SOAP summary for a single consultation."""
    user_prompt = _format_consultation_context(consultation)
    return generate_structured(
        system_prompt=_SOAP_SUMMARY_PROMPT,
        user_prompt=user_prompt,
        response_schema=_SOAP_SUMMARY_SCHEMA,
        mock_response=_SOAP_SUMMARY_MOCK,
    )


def suggest_icd10(diagnosis_text: str) -> Dict[str, Any]:
    """Suggest top-3 ICD-10 codes for a free-text diagnosis."""
    return generate_structured(
        system_prompt=_ICD10_PROMPT,
        user_prompt=f"Diagnosis: {diagnosis_text}",
        response_schema=_ICD10_SCHEMA,
        mock_response=_ICD10_MOCK,
    )


def generate_discharge_summary(
    consultation: Consultation,
    *,
    prescriptions: List[Prescription] | None = None,
    lab_orders: List[LabOrder] | None = None,
) -> Dict[str, Any]:
    """Generate a structured discharge summary for the patient."""
    parts = [_format_consultation_context(consultation)]

    if prescriptions:
        rx_lines = ["## Prescriptions"]
        for rx in prescriptions:
            for item in rx.items or []:
                bits = [item.drug_name]
                if item.dosage:
                    bits.append(item.dosage)
                if item.frequency:
                    bits.append(item.frequency)
                if item.duration:
                    bits.append(f"x {item.duration}")
                if item.route:
                    bits.append(f"({item.route})")
                rx_lines.append("- " + " ".join(bits))
            if rx.notes:
                rx_lines.append(f"Notes: {rx.notes}")
        parts.append("\n".join(rx_lines))

    if lab_orders:
        lab_lines = ["## Lab orders"]
        for lab in lab_orders:
            label = f"- {lab.test_name} (status: {lab.status})"
            if lab.critical_flag:
                label += " — CRITICAL"
            lab_lines.append(label)
        parts.append("\n".join(lab_lines))

    user_prompt = "\n\n".join(parts)
    return generate_structured(
        system_prompt=_DISCHARGE_PROMPT,
        user_prompt=user_prompt,
        response_schema=_DISCHARGE_SCHEMA,
        mock_response=_DISCHARGE_MOCK,
    )
