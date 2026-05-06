"""Phase 3.5A — clinical AI endpoints (SOAP / ICD-10 / discharge).

All tests run in mock mode (`AI_MODE=mock` is forced by `TestConfig`),
so no live Gemini calls. The mock payloads in
`app.services.clinical_ai_service` are the source of truth for expected
output shape.
"""

import pytest

from app.extensions import db
from app.models.consultation import Consultation


@pytest.fixture
def consultation_with_data(app, booked_appointment, doctor_profile, patient_record):
    """Reuse the appointment fixture (which already creates patient + doctor +
    schedule) and attach a Consultation with realistic SOAP content."""
    with app.app_context():
        consultation = Consultation(
            appointment_id=booked_appointment,
            patient_id=patient_record,
            doctor_id=doctor_profile,
            hospital_id=1,
            subjective="Headache for 3 days, throbbing, mostly frontal.",
            objective="BP 130/85, pulse 78, no neuro deficits.",
            assessment="Likely tension-type headache.",
            plan="Analgesics, hydration, follow up in 1 week.",
            diagnosis="Tension headache",
            icd10_codes=[{"code": "G44.2", "description": "Tension-type headache"}],
            vitals={"bp_systolic": 130, "bp_diastolic": 85, "pulse": 78},
            status="in_progress",
        )
        db.session.add(consultation)
        db.session.commit()
        return consultation.id


# ── Auth / RBAC ─────────────────────────────────────────────────────


def test_soap_summary_rejects_patient_role(client, patient_headers, consultation_with_data):
    resp = client.post(
        "/api/v1/clinical/soap-summary",
        headers=patient_headers,
        json={"consultation_id": consultation_with_data},
    )
    assert resp.status_code == 403


def test_clinical_endpoints_reject_anonymous(client):
    """All four endpoints must require auth."""
    for path in (
        "/api/v1/clinical/soap-summary",
        "/api/v1/clinical/icd10-suggest",
        "/api/v1/clinical/discharge-summary",
        "/api/v1/clinical/drug-interactions",
    ):
        resp = client.post(path, json={})
        assert resp.status_code == 401, f"{path} should require auth, got {resp.status_code}"


# ── SOAP summary ────────────────────────────────────────────────────


def test_soap_summary_happy_path(client, doctor_headers, consultation_with_data):
    resp = client.post(
        "/api/v1/clinical/soap-summary",
        headers=doctor_headers,
        json={"consultation_id": consultation_with_data},
    )
    assert resp.status_code == 200, resp.json
    body = resp.json
    assert {"summary", "key_findings"} <= body.keys()
    assert isinstance(body["summary"], str) and len(body["summary"]) > 20
    assert isinstance(body["key_findings"], list) and len(body["key_findings"]) >= 1


def test_soap_summary_404_for_unknown_consultation(client, doctor_headers):
    resp = client.post(
        "/api/v1/clinical/soap-summary",
        headers=doctor_headers,
        json={"consultation_id": 999_999},
    )
    assert resp.status_code == 404


def test_soap_summary_tenant_scoped(client, doctor_headers, app):
    """Hospital-1 doctor must not summarise a Hospital-2 consultation."""
    from datetime import date, time, timedelta

    from app.models.appointment import Appointment
    from app.models.doctor import Doctor, DoctorSchedule
    from app.models.hospital import Hospital
    from app.models.patient import Patient
    from app.models.user import User

    with app.app_context():
        h2 = Hospital(id=2, name="H2", license_number="H2-CLI")
        db.session.add(h2)
        db.session.flush()
        u = User(
            email="doctor2@test.dev", password_hash="x",
            first_name="D2", last_name="Test", role="doctor", hospital_id=2,
        )
        db.session.add(u); db.session.flush()
        doctor = Doctor(
            user_id=u.id, hospital_id=2,
            specialization="GP", consultation_fee=100.0,
        )
        db.session.add(doctor); db.session.flush()
        db.session.add(
            DoctorSchedule(
                doctor_id=doctor.id, hospital_id=2,
                day_of_week=0, start_time=time(9, 0),
                end_time=time(13, 0), slot_duration_minutes=30,
            )
        )
        p = Patient(
            hospital_id=2, uhid="MF-0002-0001",
            first_name="Other", last_name="Tenant",
        )
        db.session.add(p); db.session.flush()
        next_monday = date.today()
        while next_monday.weekday() != 0:
            next_monday += timedelta(days=1)
        appt = Appointment(
            patient_id=p.id, doctor_id=doctor.id, hospital_id=2,
            scheduled_date=next_monday, slot_start=time(9, 0), slot_end=time(9, 30),
            status="scheduled",
        )
        db.session.add(appt); db.session.flush()
        c = Consultation(
            appointment_id=appt.id, patient_id=p.id, doctor_id=doctor.id,
            hospital_id=2,
            subjective="x", objective="y", assessment="z", plan="p",
            status="in_progress",
        )
        db.session.add(c); db.session.commit()
        cross_tenant_id = c.id

    resp = client.post(
        "/api/v1/clinical/soap-summary",
        headers=doctor_headers,
        json={"consultation_id": cross_tenant_id},
    )
    assert resp.status_code == 404  # tenant scope makes it look unfound


# ── ICD-10 suggest ──────────────────────────────────────────────────


def test_icd10_suggest_happy_path(client, doctor_headers):
    resp = client.post(
        "/api/v1/clinical/icd10-suggest",
        headers=doctor_headers,
        json={"diagnosis_text": "Severe tension headache, no aura"},
    )
    assert resp.status_code == 200, resp.json
    suggestions = resp.json["suggestions"]
    assert isinstance(suggestions, list) and len(suggestions) > 0
    for item in suggestions:
        assert {"code", "description", "confidence"} <= item.keys()
        assert 0.0 <= item["confidence"] <= 1.0


def test_icd10_suggest_rejects_too_short(client, doctor_headers):
    resp = client.post(
        "/api/v1/clinical/icd10-suggest",
        headers=doctor_headers,
        json={"diagnosis_text": "x"},
    )
    assert resp.status_code in (400, 422)


def test_icd10_suggest_rejects_too_long(client, doctor_headers):
    resp = client.post(
        "/api/v1/clinical/icd10-suggest",
        headers=doctor_headers,
        json={"diagnosis_text": "y" * 501},
    )
    assert resp.status_code in (400, 422)


# ── Discharge summary ───────────────────────────────────────────────


def test_discharge_summary_happy_path(client, doctor_headers, consultation_with_data):
    resp = client.post(
        "/api/v1/clinical/discharge-summary",
        headers=doctor_headers,
        json={"consultation_id": consultation_with_data},
    )
    assert resp.status_code == 200, resp.json
    body = resp.json
    assert {"summary", "medications_at_discharge", "follow_up_instructions", "red_flags"} <= body.keys()
    assert isinstance(body["follow_up_instructions"], list) and len(body["follow_up_instructions"]) >= 1
    assert isinstance(body["red_flags"], list) and len(body["red_flags"]) >= 1


def test_discharge_summary_includes_prescriptions(
    client, doctor_headers, consultation_with_data, app
):
    """The user prompt must include prescription items when present —
    in mock mode we can't see the prompt, so we just confirm the
    endpoint doesn't blow up when prescriptions exist."""
    from app.models.prescription import Prescription, PrescriptionItem

    with app.app_context():
        rx = Prescription(
            consultation_id=consultation_with_data,
            patient_id=1, doctor_id=1, hospital_id=1,
            status="active",
        )
        db.session.add(rx)
        db.session.flush()
        db.session.add(
            PrescriptionItem(
                prescription_id=rx.id,
                drug_name="Paracetamol",
                dosage="500 mg",
                frequency="QID",
                duration="3 days",
                route="oral",
            )
        )
        db.session.commit()

    resp = client.post(
        "/api/v1/clinical/discharge-summary",
        headers=doctor_headers,
        json={"consultation_id": consultation_with_data},
    )
    assert resp.status_code == 200


# ── Service-layer determinism ───────────────────────────────────────


def test_mock_mode_is_deterministic_across_calls(app, consultation_with_data):
    from app.services import clinical_ai_service

    with app.app_context():
        c = db.session.get(Consultation, consultation_with_data)
        a = clinical_ai_service.summarise_soap(c)
        b = clinical_ai_service.summarise_soap(c)
    assert a == b
