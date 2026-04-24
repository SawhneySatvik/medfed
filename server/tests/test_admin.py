"""Admin endpoint tests."""


def test_list_staff(client, admin_headers):
    resp = client.get("/api/v1/admin/staff", headers=admin_headers)
    assert resp.status_code == 200
    assert resp.json["total"] == 3  # admin, doctor, patient from seed


def test_create_staff(client, admin_headers):
    resp = client.post(
        "/api/v1/admin/staff",
        headers=admin_headers,
        json={
            "email": "nurse@test.dev",
            "password": "nurse123",
            "first_name": "Nurse",
            "last_name": "One",
            "role": "admin",
        },
        content_type="application/json",
    )
    assert resp.status_code == 201
    assert resp.json["email"] == "nurse@test.dev"


def test_update_staff(client, admin_headers):
    resp = client.put(
        "/api/v1/admin/staff/2",
        headers=admin_headers,
        json={"first_name": "Updated"},
        content_type="application/json",
    )
    assert resp.status_code == 200
    assert resp.json["first_name"] == "Updated"


def test_deactivate_staff(client, admin_headers):
    resp = client.put(
        "/api/v1/admin/staff/3",
        headers=admin_headers,
        json={"is_active": False},
        content_type="application/json",
    )
    assert resp.status_code == 200
    assert resp.json["is_active"] is False


def test_dashboard_kpis(client, admin_headers):
    resp = client.get("/api/v1/admin/dashboard", headers=admin_headers)
    assert resp.status_code == 200
    data = resp.json
    assert "total_patients" in data
    assert "total_doctors" in data
    assert "appointments_today" in data
    assert "beds_total" in data
    assert "revenue_this_month" in data
    assert "pending_invoices" in data


def test_dashboard_with_data(
    client, admin_headers, doctor_profile, patient_record
):
    """Dashboard should reflect created data."""
    # Create some beds
    for i in range(3):
        client.post(
            "/api/v1/beds/", headers=admin_headers,
            json={"ward_name": "Ward", "bed_number": f"D-{i}"},
        )

    resp = client.get("/api/v1/admin/dashboard", headers=admin_headers)
    assert resp.json["total_patients"] >= 1
    assert resp.json["total_doctors"] >= 1
    assert resp.json["beds_total"] >= 3


def test_doctor_cannot_access_admin(client, doctor_headers):
    resp = client.get("/api/v1/admin/staff", headers=doctor_headers)
    assert resp.status_code == 403


def test_patient_cannot_access_admin(client, patient_headers):
    resp = client.get("/api/v1/admin/dashboard", headers=patient_headers)
    assert resp.status_code == 403
