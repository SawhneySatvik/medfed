"""Patient endpoint tests."""


def test_create_patient(client, doctor_headers):
    resp = client.post(
        "/api/v1/patients/",
        headers=doctor_headers,
        json={
            "first_name": "Rahul",
            "last_name": "Sharma",
            "gender": "male",
            "blood_group": "O+",
            "phone": "+919876543210",
        },
    )
    assert resp.status_code == 201
    assert resp.json["uhid"].startswith("MF-0001-")
    assert resp.json["first_name"] == "Rahul"


def test_list_patients(client, doctor_headers):
    # Create a patient first
    client.post(
        "/api/v1/patients/",
        headers=doctor_headers,
        json={"first_name": "Test", "last_name": "Patient"},
    )
    resp = client.get("/api/v1/patients/", headers=doctor_headers)
    assert resp.status_code == 200
    assert resp.json["total"] >= 1


def test_search_patients(client, doctor_headers):
    client.post(
        "/api/v1/patients/",
        headers=doctor_headers,
        json={"first_name": "Unique", "last_name": "Name"},
    )
    resp = client.get("/api/v1/patients/?q=Unique", headers=doctor_headers)
    assert resp.status_code == 200
    assert resp.json["total"] >= 1


def test_get_patient(client, doctor_headers):
    create_resp = client.post(
        "/api/v1/patients/",
        headers=doctor_headers,
        json={"first_name": "Get", "last_name": "Test"},
    )
    pid = create_resp.json["id"]
    resp = client.get(f"/api/v1/patients/{pid}", headers=doctor_headers)
    assert resp.status_code == 200
    assert resp.json["id"] == pid


def test_update_patient(client, doctor_headers):
    create_resp = client.post(
        "/api/v1/patients/",
        headers=doctor_headers,
        json={"first_name": "Old", "last_name": "Name"},
    )
    pid = create_resp.json["id"]
    resp = client.put(
        f"/api/v1/patients/{pid}",
        headers=doctor_headers,
        json={"first_name": "New"},
    )
    assert resp.status_code == 200
    assert resp.json["first_name"] == "New"
