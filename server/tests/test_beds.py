"""Bed management endpoint tests."""


def test_create_bed(client, admin_headers):
    resp = client.post(
        "/api/v1/beds/",
        headers=admin_headers,
        json={"ward_name": "General Ward", "bed_number": "GW-01", "bed_type": "general"},
    )
    assert resp.status_code == 201
    assert resp.json["ward_name"] == "General Ward"
    assert resp.json["status"] == "available"


def test_list_beds(client, admin_headers):
    client.post(
        "/api/v1/beds/", headers=admin_headers,
        json={"ward_name": "ICU", "bed_number": "ICU-01", "bed_type": "icu"},
    )
    resp = client.get("/api/v1/beds/", headers=admin_headers)
    assert resp.status_code == 200
    assert resp.json["total"] >= 1


def test_bed_summary(client, admin_headers):
    for i in range(1, 4):
        client.post(
            "/api/v1/beds/", headers=admin_headers,
            json={"ward_name": "General", "bed_number": f"G-{i:02d}"},
        )
    client.post(
        "/api/v1/beds/", headers=admin_headers,
        json={"ward_name": "ICU", "bed_number": "I-01", "bed_type": "icu"},
    )

    resp = client.get("/api/v1/beds/summary", headers=admin_headers)
    assert resp.status_code == 200
    wards = {w["ward_name"]: w for w in resp.json["wards"]}
    assert wards["General"]["total"] == 3
    assert wards["General"]["available"] == 3
    assert wards["ICU"]["total"] == 1


def test_admit_patient(client, admin_headers, doctor_profile, patient_record):
    bed = client.post(
        "/api/v1/beds/", headers=admin_headers,
        json={"ward_name": "General", "bed_number": "ADM-01"},
    )
    bed_id = bed.json["id"]

    resp = client.post(
        f"/api/v1/beds/{bed_id}/admit",
        headers=admin_headers,
        json={
            "patient_id": patient_record,
            "doctor_id": doctor_profile,
            "diagnosis": "Observation",
        },
    )
    assert resp.status_code == 200
    assert resp.json["status"] == "occupied"
    assert resp.json["current_patient_id"] == patient_record


def test_cannot_admit_to_occupied_bed(client, admin_headers, doctor_profile, patient_record):
    bed = client.post(
        "/api/v1/beds/", headers=admin_headers,
        json={"ward_name": "General", "bed_number": "OCC-01"},
    )
    bed_id = bed.json["id"]

    client.post(
        f"/api/v1/beds/{bed_id}/admit",
        headers=admin_headers,
        json={"patient_id": patient_record, "doctor_id": doctor_profile},
    )
    # Try admitting another patient to same bed
    resp = client.post(
        f"/api/v1/beds/{bed_id}/admit",
        headers=admin_headers,
        json={"patient_id": patient_record, "doctor_id": doctor_profile},
    )
    assert resp.status_code == 409


def test_discharge_patient(client, admin_headers, doctor_profile, patient_record):
    bed = client.post(
        "/api/v1/beds/", headers=admin_headers,
        json={"ward_name": "General", "bed_number": "DIS-01"},
    )
    bed_id = bed.json["id"]

    client.post(
        f"/api/v1/beds/{bed_id}/admit",
        headers=admin_headers,
        json={"patient_id": patient_record, "doctor_id": doctor_profile},
    )
    resp = client.post(
        f"/api/v1/beds/{bed_id}/discharge", headers=admin_headers
    )
    assert resp.status_code == 200
    assert resp.json["status"] == "available"
    assert resp.json["current_patient_id"] is None


def test_transfer_patient(client, admin_headers, doctor_profile, patient_record):
    bed_a = client.post(
        "/api/v1/beds/", headers=admin_headers,
        json={"ward_name": "General", "bed_number": "TRF-01"},
    )
    bed_b = client.post(
        "/api/v1/beds/", headers=admin_headers,
        json={"ward_name": "ICU", "bed_number": "TRF-02", "bed_type": "icu"},
    )

    client.post(
        f"/api/v1/beds/{bed_a.json['id']}/admit",
        headers=admin_headers,
        json={"patient_id": patient_record, "doctor_id": doctor_profile},
    )
    resp = client.post(
        f"/api/v1/beds/{bed_a.json['id']}/transfer",
        headers=admin_headers,
        json={"target_bed_id": bed_b.json["id"]},
    )
    assert resp.status_code == 200
    assert resp.json["status"] == "occupied"
    assert resp.json["current_patient_id"] == patient_record

    # Source bed should be available now
    source = client.get(f"/api/v1/beds/", headers=admin_headers)
    beds = {b["bed_number"]: b for b in source.json["items"]}
    assert beds["TRF-01"]["status"] == "available"


def test_cannot_transfer_to_occupied(client, admin_headers, doctor_profile, patient_record):
    bed_a = client.post(
        "/api/v1/beds/", headers=admin_headers,
        json={"ward_name": "W", "bed_number": "TOCC-A"},
    )
    bed_b = client.post(
        "/api/v1/beds/", headers=admin_headers,
        json={"ward_name": "W", "bed_number": "TOCC-B"},
    )

    # Occupy both beds
    client.post(
        f"/api/v1/beds/{bed_a.json['id']}/admit",
        headers=admin_headers,
        json={"patient_id": patient_record, "doctor_id": doctor_profile},
    )
    # Create a second patient for bed B
    p2 = client.post(
        "/api/v1/patients/", headers=admin_headers,
        json={"first_name": "Other", "last_name": "Patient"},
    )
    client.post(
        f"/api/v1/beds/{bed_b.json['id']}/admit",
        headers=admin_headers,
        json={"patient_id": p2.json["id"], "doctor_id": doctor_profile},
    )

    resp = client.post(
        f"/api/v1/beds/{bed_a.json['id']}/transfer",
        headers=admin_headers,
        json={"target_bed_id": bed_b.json["id"]},
    )
    assert resp.status_code == 409


def test_patient_cannot_create_bed(client, patient_headers):
    resp = client.post(
        "/api/v1/beds/",
        headers=patient_headers,
        json={"ward_name": "General", "bed_number": "HACK-01"},
    )
    assert resp.status_code == 403
