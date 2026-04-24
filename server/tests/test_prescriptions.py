"""Prescription endpoint tests."""


def test_create_prescription(client, doctor_headers, consultation_record):
    resp = client.post(
        "/api/v1/prescriptions/",
        headers=doctor_headers,
        json={
            "consultation_id": consultation_record,
            "items": [
                {"drug_name": "Paracetamol", "dosage": "500mg", "frequency": "TID", "duration": "5 days"},
                {"drug_name": "Ibuprofen", "dosage": "400mg", "frequency": "BD", "duration": "3 days"},
            ],
            "notes": "Take after food",
        },
    )
    assert resp.status_code == 201
    assert resp.json["status"] == "active"
    assert len(resp.json["items"]) == 2
    assert resp.json["items"][0]["drug_name"] == "Paracetamol"
    assert resp.json["notes"] == "Take after food"


def test_get_prescription(client, doctor_headers, consultation_record):
    create = client.post(
        "/api/v1/prescriptions/",
        headers=doctor_headers,
        json={
            "consultation_id": consultation_record,
            "items": [{"drug_name": "Amoxicillin", "dosage": "250mg"}],
        },
    )
    rx_id = create.json["id"]
    resp = client.get(f"/api/v1/prescriptions/{rx_id}", headers=doctor_headers)
    assert resp.status_code == 200
    assert resp.json["items"][0]["drug_name"] == "Amoxicillin"


def test_dispense_prescription(client, doctor_headers, admin_headers, consultation_record):
    create = client.post(
        "/api/v1/prescriptions/",
        headers=doctor_headers,
        json={
            "consultation_id": consultation_record,
            "items": [{"drug_name": "Metformin", "dosage": "500mg"}],
        },
    )
    rx_id = create.json["id"]
    resp = client.put(
        f"/api/v1/prescriptions/{rx_id}/dispense", headers=admin_headers
    )
    assert resp.status_code == 200
    assert resp.json["status"] == "dispensed"


def test_cannot_dispense_twice(client, doctor_headers, admin_headers, consultation_record):
    create = client.post(
        "/api/v1/prescriptions/",
        headers=doctor_headers,
        json={
            "consultation_id": consultation_record,
            "items": [{"drug_name": "Test Drug"}],
        },
    )
    rx_id = create.json["id"]
    client.put(f"/api/v1/prescriptions/{rx_id}/dispense", headers=admin_headers)
    resp = client.put(f"/api/v1/prescriptions/{rx_id}/dispense", headers=admin_headers)
    assert resp.status_code == 400


def test_patient_prescriptions(client, doctor_headers, consultation_record, patient_record):
    client.post(
        "/api/v1/prescriptions/",
        headers=doctor_headers,
        json={
            "consultation_id": consultation_record,
            "items": [{"drug_name": "Aspirin"}],
        },
    )
    resp = client.get(
        f"/api/v1/prescriptions/patient/{patient_record}", headers=doctor_headers
    )
    assert resp.status_code == 200
    assert resp.json["total"] >= 1


def test_patient_cannot_create_prescription(client, patient_headers, consultation_record):
    resp = client.post(
        "/api/v1/prescriptions/",
        headers=patient_headers,
        json={
            "consultation_id": consultation_record,
            "items": [{"drug_name": "Hack"}],
        },
    )
    assert resp.status_code == 403
