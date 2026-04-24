"""Lab order endpoint tests."""


def test_create_lab_order(client, doctor_headers, consultation_record):
    resp = client.post(
        "/api/v1/labs/",
        headers=doctor_headers,
        json={"consultation_id": consultation_record, "test_name": "CBC"},
    )
    assert resp.status_code == 201
    assert resp.json["test_name"] == "CBC"
    assert resp.json["status"] == "ordered"
    assert resp.json["critical_flag"] is False


def test_update_lab_status(client, doctor_headers, admin_headers, consultation_record):
    create = client.post(
        "/api/v1/labs/",
        headers=doctor_headers,
        json={"consultation_id": consultation_record, "test_name": "Blood Glucose"},
    )
    lab_id = create.json["id"]

    # Progress through status workflow
    for status in ["sample_collected", "processing"]:
        resp = client.put(
            f"/api/v1/labs/{lab_id}/status",
            headers=admin_headers,
            json={"status": status},
        )
        assert resp.status_code == 200
        assert resp.json["status"] == status


def test_upload_lab_results(client, doctor_headers, admin_headers, consultation_record):
    create = client.post(
        "/api/v1/labs/",
        headers=doctor_headers,
        json={"consultation_id": consultation_record, "test_name": "Hemoglobin"},
    )
    lab_id = create.json["id"]

    resp = client.put(
        f"/api/v1/labs/{lab_id}/results",
        headers=admin_headers,
        json={
            "result": {
                "parameters": [
                    {"name": "Hemoglobin", "value": "13.5", "unit": "g/dL", "reference_range": "12-16", "flag": "normal"}
                ],
                "conclusion": "Within normal limits",
            },
            "critical_flag": False,
        },
    )
    assert resp.status_code == 200
    assert resp.json["status"] == "completed"
    assert resp.json["result"]["parameters"][0]["value"] == "13.5"
    assert resp.json["completed_at"] is not None


def test_upload_critical_result(client, doctor_headers, admin_headers, consultation_record):
    create = client.post(
        "/api/v1/labs/",
        headers=doctor_headers,
        json={"consultation_id": consultation_record, "test_name": "Potassium"},
    )
    lab_id = create.json["id"]

    resp = client.put(
        f"/api/v1/labs/{lab_id}/results",
        headers=admin_headers,
        json={
            "result": {"parameters": [{"name": "K+", "value": "6.1", "flag": "critical"}]},
            "critical_flag": True,
        },
    )
    assert resp.status_code == 200
    assert resp.json["critical_flag"] is True


def test_get_lab_order(client, doctor_headers, consultation_record):
    create = client.post(
        "/api/v1/labs/",
        headers=doctor_headers,
        json={"consultation_id": consultation_record, "test_name": "Lipid Panel"},
    )
    lab_id = create.json["id"]
    resp = client.get(f"/api/v1/labs/{lab_id}", headers=doctor_headers)
    assert resp.status_code == 200
    assert resp.json["test_name"] == "Lipid Panel"


def test_list_lab_orders(client, doctor_headers, admin_headers, consultation_record):
    client.post(
        "/api/v1/labs/",
        headers=doctor_headers,
        json={"consultation_id": consultation_record, "test_name": "Urinalysis"},
    )
    resp = client.get("/api/v1/labs/", headers=admin_headers)
    assert resp.status_code == 200
    assert resp.json["total"] >= 1


def test_patient_lab_history(client, doctor_headers, consultation_record, patient_record):
    client.post(
        "/api/v1/labs/",
        headers=doctor_headers,
        json={"consultation_id": consultation_record, "test_name": "ESR"},
    )
    resp = client.get(
        f"/api/v1/labs/patient/{patient_record}", headers=doctor_headers
    )
    assert resp.status_code == 200
    assert resp.json["total"] >= 1


def test_patient_cannot_order_lab(client, patient_headers, consultation_record):
    resp = client.post(
        "/api/v1/labs/",
        headers=patient_headers,
        json={"consultation_id": consultation_record, "test_name": "CBC"},
    )
    assert resp.status_code == 403
