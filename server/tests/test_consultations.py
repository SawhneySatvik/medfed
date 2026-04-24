"""Consultation endpoint tests."""


def test_create_consultation(client, doctor_headers, booked_appointment):
    resp = client.post(
        "/api/v1/consultations/",
        headers=doctor_headers,
        json={
            "appointment_id": booked_appointment,
            "subjective": "Cough for 2 days",
            "vitals": {"pulse": 80, "temperature": 99.1},
        },
    )
    assert resp.status_code == 201
    assert resp.json["status"] == "in_progress"
    assert resp.json["subjective"] == "Cough for 2 days"
    assert resp.json["vitals"]["pulse"] == 80


def test_duplicate_consultation_rejected(client, doctor_headers, booked_appointment):
    client.post(
        "/api/v1/consultations/",
        headers=doctor_headers,
        json={"appointment_id": booked_appointment},
    )
    resp = client.post(
        "/api/v1/consultations/",
        headers=doctor_headers,
        json={"appointment_id": booked_appointment},
    )
    assert resp.status_code == 409


def test_get_consultation(client, doctor_headers, consultation_record):
    resp = client.get(
        f"/api/v1/consultations/{consultation_record}", headers=doctor_headers
    )
    assert resp.status_code == 200
    assert resp.json["id"] == consultation_record
    assert resp.json["assessment"] == "Tension headache"


def test_update_consultation(client, doctor_headers, consultation_record):
    resp = client.put(
        f"/api/v1/consultations/{consultation_record}",
        headers=doctor_headers,
        json={
            "assessment": "Updated diagnosis",
            "plan": "Updated plan",
            "follow_up_date": "2026-05-01",
        },
    )
    assert resp.status_code == 200
    assert resp.json["assessment"] == "Updated diagnosis"
    assert resp.json["follow_up_date"] == "2026-05-01"


def test_complete_consultation(client, doctor_headers, consultation_record):
    resp = client.post(
        f"/api/v1/consultations/{consultation_record}/complete",
        headers=doctor_headers,
    )
    assert resp.status_code == 200
    assert resp.json["status"] == "completed"


def test_cannot_update_completed_consultation(client, doctor_headers, consultation_record):
    client.post(
        f"/api/v1/consultations/{consultation_record}/complete",
        headers=doctor_headers,
    )
    resp = client.put(
        f"/api/v1/consultations/{consultation_record}",
        headers=doctor_headers,
        json={"assessment": "Should fail"},
    )
    assert resp.status_code == 400


def test_patient_consultation_history(client, doctor_headers, consultation_record, patient_record):
    resp = client.get(
        f"/api/v1/consultations/patient/{patient_record}",
        headers=doctor_headers,
    )
    assert resp.status_code == 200
    assert resp.json["total"] >= 1


def test_patient_cannot_create_consultation(client, patient_headers, booked_appointment):
    resp = client.post(
        "/api/v1/consultations/",
        headers=patient_headers,
        json={"appointment_id": booked_appointment},
    )
    assert resp.status_code == 403
