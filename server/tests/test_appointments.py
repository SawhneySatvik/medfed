"""Appointment endpoint tests."""

from datetime import date, timedelta
from tests.conftest import _next_weekday


def test_book_appointment(client, doctor_headers, doctor_profile, patient_record):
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
            "reason": "Test appointment",
        },
    )
    assert resp.status_code == 201
    assert resp.json["status"] == "scheduled"
    assert resp.json["appointment_type"] == "opd"


def test_double_booking_rejected(client, doctor_headers, doctor_profile, patient_record):
    target = _next_weekday()
    payload = {
        "patient_id": patient_record,
        "doctor_id": doctor_profile,
        "scheduled_date": target.isoformat(),
        "slot_start": "10:00",
        "slot_end": "10:30",
    }
    client.post("/api/v1/appointments/", headers=doctor_headers, json=payload)
    resp = client.post("/api/v1/appointments/", headers=doctor_headers, json=payload)
    assert resp.status_code == 409


def test_list_appointments(client, doctor_headers, booked_appointment):
    resp = client.get("/api/v1/appointments/", headers=doctor_headers)
    assert resp.status_code == 200
    assert resp.json["total"] >= 1


def test_get_appointment(client, doctor_headers, booked_appointment):
    resp = client.get(
        f"/api/v1/appointments/{booked_appointment}", headers=doctor_headers
    )
    assert resp.status_code == 200
    assert resp.json["id"] == booked_appointment


def test_cancel_appointment(client, doctor_headers, doctor_profile, patient_record):
    target = _next_weekday()
    create = client.post(
        "/api/v1/appointments/",
        headers=doctor_headers,
        json={
            "patient_id": patient_record,
            "doctor_id": doctor_profile,
            "scheduled_date": target.isoformat(),
            "slot_start": "11:00",
            "slot_end": "11:30",
        },
    )
    appt_id = create.json["id"]
    resp = client.post(
        f"/api/v1/appointments/{appt_id}/cancel",
        headers=doctor_headers,
        json={"reason": "Patient requested"},
    )
    assert resp.status_code == 200
    assert resp.json["status"] == "cancelled"
    assert resp.json["cancellation_reason"] == "Patient requested"


def test_reschedule_appointment(client, doctor_headers, doctor_profile, patient_record):
    target = _next_weekday()
    create = client.post(
        "/api/v1/appointments/",
        headers=doctor_headers,
        json={
            "patient_id": patient_record,
            "doctor_id": doctor_profile,
            "scheduled_date": target.isoformat(),
            "slot_start": "11:30",
            "slot_end": "12:00",
        },
    )
    appt_id = create.json["id"]
    resp = client.post(
        f"/api/v1/appointments/{appt_id}/reschedule",
        headers=doctor_headers,
        json={
            "scheduled_date": target.isoformat(),
            "slot_start": "12:00",
            "slot_end": "12:30",
        },
    )
    assert resp.status_code == 200
    assert resp.json["slot_start"] == "12:00:00"
    assert resp.json["status"] == "scheduled"


def test_update_appointment_status(client, admin_headers, booked_appointment):
    resp = client.put(
        f"/api/v1/appointments/{booked_appointment}/status",
        headers=admin_headers,
        json={"status": "checked_in"},
    )
    assert resp.status_code == 200
    assert resp.json["status"] == "checked_in"


def test_cannot_cancel_completed(client, doctor_headers, admin_headers, booked_appointment):
    # Mark as completed first
    client.put(
        f"/api/v1/appointments/{booked_appointment}/status",
        headers=admin_headers,
        json={"status": "completed"},
    )
    resp = client.post(
        f"/api/v1/appointments/{booked_appointment}/cancel",
        headers=doctor_headers,
        json={},
    )
    assert resp.status_code == 400
