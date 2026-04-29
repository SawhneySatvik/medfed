"""Pytest fixtures — test app, client, auth headers, and shared data helpers."""

from datetime import date, time, timedelta

import pytest

from app import create_app
from app.extensions import bcrypt, db
from app.models.doctor import Doctor, DoctorSchedule
from app.models.hospital import Hospital
from app.models.patient import Patient
from app.models.user import User


@pytest.fixture
def app():
    """Create test app with in-memory SQLite."""
    flask_app = create_app("test")
    with flask_app.app_context():
        db.create_all()
        _seed_test_data()
        yield flask_app
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    """Flask test client."""
    return app.test_client()


def _seed_test_data():
    """Create minimal seed data for tests."""
    hospital = Hospital(id=1, name="Test Hospital", license_number="TEST-001")
    db.session.add(hospital)
    db.session.flush()

    for email, password, first_name, role, hospital_id in [
        ("admin@test.dev", "admin123", "Admin", "admin", 1),
        ("doctor@test.dev", "doctor123", "Doctor", "doctor", 1),
        ("patient@test.dev", "patient123", "Patient", "patient", 1),
        ("super@test.dev", "super123", "Super", "super_admin", None),
    ]:
        user = User(
            email=email,
            password_hash=bcrypt.generate_password_hash(password).decode("utf-8"),
            first_name=first_name,
            last_name="Test",
            role=role,
            hospital_id=hospital_id,
        )
        db.session.add(user)

    db.session.commit()


def _login(client, email, password):
    """Helper to login and get token."""
    resp = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": password},
    )
    return resp.json["access_token"]


@pytest.fixture
def admin_headers(client):
    token = _login(client, "admin@test.dev", "admin123")
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def doctor_headers(client):
    token = _login(client, "doctor@test.dev", "doctor123")
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def patient_headers(client):
    token = _login(client, "patient@test.dev", "patient123")
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def super_admin_headers(client):
    token = _login(client, "super@test.dev", "super123")
    return {"Authorization": f"Bearer {token}"}


# ── Shared data fixtures ──────────────────────────────────────────


def _next_weekday():
    """Get the next Monday-Friday date."""
    d = date.today() + timedelta(days=1)
    while d.weekday() > 4:
        d += timedelta(days=1)
    return d


@pytest.fixture
def doctor_profile(app):
    """Create a doctor profile with schedule. Returns doctor id."""
    with app.app_context():
        doctor = Doctor(
            user_id=2, hospital_id=1,
            specialization="General Medicine", consultation_fee=500.0,
        )
        db.session.add(doctor)
        db.session.flush()
        for day in range(5):
            db.session.add(DoctorSchedule(
                doctor_id=doctor.id, hospital_id=1,
                day_of_week=day, start_time=time(9, 0),
                end_time=time(13, 0), slot_duration_minutes=30,
            ))
        db.session.commit()
        return doctor.id


@pytest.fixture
def patient_record(app):
    """Create a patient record. Returns patient id."""
    with app.app_context():
        patient = Patient(
            hospital_id=1, uhid="MF-0001-0001",
            first_name="Test", last_name="Patient",
            user_id=3, gender="male", blood_group="O+",
            allergies=["Penicillin"],
        )
        db.session.add(patient)
        db.session.commit()
        return patient.id


@pytest.fixture
def other_hospital_patient(app):
    """Create a Hospital 2 + a patient there. Returns the patient id.

    Used for cross-tenant scope tests — Hospital 1 callers must not be able
    to see/touch this patient.
    """
    with app.app_context():
        hospital2 = Hospital(id=2, name="Other Hospital", license_number="TEST-002")
        db.session.add(hospital2)
        db.session.flush()
        patient = Patient(
            hospital_id=2, uhid="MF-0002-0001",
            first_name="Other", last_name="Tenant",
        )
        db.session.add(patient)
        db.session.commit()
        return patient.id


@pytest.fixture
def booked_appointment(client, doctor_headers, doctor_profile, patient_record):
    """Book an appointment and return its id."""
    target = _next_weekday()
    resp = client.post(
        "/api/v1/appointments/",
        headers=doctor_headers,
        json={
            "patient_id": patient_record,
            "doctor_id": doctor_profile,
            "scheduled_date": target.isoformat(),
            "slot_start": "09:00",
            "slot_end": "09:30",
            "reason": "Test visit",
        },
    )
    return resp.json["id"]


@pytest.fixture
def consultation_record(client, doctor_headers, booked_appointment):
    """Create a consultation and return its id."""
    resp = client.post(
        "/api/v1/consultations/",
        headers=doctor_headers,
        json={
            "appointment_id": booked_appointment,
            "subjective": "Headache for 3 days",
            "objective": "BP 130/85",
            "assessment": "Tension headache",
            "plan": "Analgesics, follow up",
            "vitals": {"bp_systolic": 130, "bp_diastolic": 85, "pulse": 78},
            "icd10_codes": [{"code": "G44.2", "description": "Tension-type headache"}],
        },
    )
    return resp.json["id"]
