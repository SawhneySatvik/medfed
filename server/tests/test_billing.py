"""Billing/invoice endpoint tests."""


def test_create_invoice(client, admin_headers, patient_record):
    resp = client.post(
        "/api/v1/billing/invoices",
        headers=admin_headers,
        json={
            "patient_id": patient_record,
            "line_items": [
                {"description": "Consultation", "amount": 500, "quantity": 1},
                {"description": "CBC Test", "amount": 300, "quantity": 1},
            ],
            "subtotal": 800,
            "total": 800,
        },
    )
    assert resp.status_code == 201
    assert resp.json["invoice_number"].startswith("INV-1-")
    assert resp.json["total"] == 800
    assert resp.json["status"] == "pending"
    assert len(resp.json["line_items"]) == 2


def test_get_invoice(client, admin_headers, patient_record):
    create = client.post(
        "/api/v1/billing/invoices",
        headers=admin_headers,
        json={
            "patient_id": patient_record,
            "line_items": [{"description": "Test", "amount": 100}],
            "subtotal": 100,
            "total": 100,
        },
    )
    inv_id = create.json["id"]
    resp = client.get(f"/api/v1/billing/invoices/{inv_id}", headers=admin_headers)
    assert resp.status_code == 200
    assert resp.json["id"] == inv_id


def test_full_payment(client, admin_headers, patient_record):
    create = client.post(
        "/api/v1/billing/invoices",
        headers=admin_headers,
        json={
            "patient_id": patient_record,
            "line_items": [{"description": "Consultation", "amount": 500}],
            "subtotal": 500,
            "total": 500,
        },
    )
    inv_id = create.json["id"]
    resp = client.post(
        f"/api/v1/billing/invoices/{inv_id}/pay",
        headers=admin_headers,
        json={"amount": 500, "payment_method": "upi"},
    )
    assert resp.status_code == 200
    assert resp.json["status"] == "paid"
    assert resp.json["paid_amount"] == 500
    assert resp.json["payment_method"] == "upi"
    assert resp.json["paid_at"] is not None


def test_partial_payment(client, admin_headers, patient_record):
    create = client.post(
        "/api/v1/billing/invoices",
        headers=admin_headers,
        json={
            "patient_id": patient_record,
            "line_items": [{"description": "Surgery", "amount": 10000}],
            "subtotal": 10000,
            "total": 10000,
        },
    )
    inv_id = create.json["id"]

    # First partial payment
    resp = client.post(
        f"/api/v1/billing/invoices/{inv_id}/pay",
        headers=admin_headers,
        json={"amount": 3000, "payment_method": "cash"},
    )
    assert resp.status_code == 200
    assert resp.json["status"] == "partial"
    assert resp.json["paid_amount"] == 3000

    # Second payment clears the balance
    resp = client.post(
        f"/api/v1/billing/invoices/{inv_id}/pay",
        headers=admin_headers,
        json={"amount": 7000, "payment_method": "card"},
    )
    assert resp.status_code == 200
    assert resp.json["status"] == "paid"
    assert resp.json["paid_amount"] == 10000


def test_cannot_pay_paid_invoice(client, admin_headers, patient_record):
    create = client.post(
        "/api/v1/billing/invoices",
        headers=admin_headers,
        json={
            "patient_id": patient_record,
            "line_items": [{"description": "Test", "amount": 100}],
            "subtotal": 100,
            "total": 100,
        },
    )
    inv_id = create.json["id"]
    client.post(
        f"/api/v1/billing/invoices/{inv_id}/pay",
        headers=admin_headers,
        json={"amount": 100, "payment_method": "cash"},
    )
    resp = client.post(
        f"/api/v1/billing/invoices/{inv_id}/pay",
        headers=admin_headers,
        json={"amount": 50, "payment_method": "cash"},
    )
    assert resp.status_code == 400


def test_list_invoices(client, admin_headers, patient_record):
    client.post(
        "/api/v1/billing/invoices",
        headers=admin_headers,
        json={
            "patient_id": patient_record,
            "line_items": [{"description": "Test", "amount": 200}],
            "subtotal": 200,
            "total": 200,
        },
    )
    resp = client.get("/api/v1/billing/invoices", headers=admin_headers)
    assert resp.status_code == 200
    assert resp.json["total"] >= 1


def test_patient_billing_history(client, admin_headers, patient_record):
    client.post(
        "/api/v1/billing/invoices",
        headers=admin_headers,
        json={
            "patient_id": patient_record,
            "line_items": [{"description": "Lab", "amount": 300}],
            "subtotal": 300,
            "total": 300,
        },
    )
    resp = client.get(
        f"/api/v1/billing/patient/{patient_record}", headers=admin_headers
    )
    assert resp.status_code == 200
    assert resp.json["total"] >= 1


def test_doctor_cannot_list_invoices(client, doctor_headers):
    resp = client.get("/api/v1/billing/invoices", headers=doctor_headers)
    assert resp.status_code == 403
