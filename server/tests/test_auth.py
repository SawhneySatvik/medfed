"""Auth endpoint tests."""


def test_login_success(client):
    resp = client.post(
        "/api/v1/auth/login",
        json={"email": "admin@test.dev", "password": "admin123"},
    )
    assert resp.status_code == 200
    assert "access_token" in resp.json
    assert "refresh_token" in resp.json


def test_login_invalid_credentials(client):
    resp = client.post(
        "/api/v1/auth/login",
        json={"email": "admin@test.dev", "password": "wrong"},
    )
    assert resp.status_code == 401


def test_register_success(client):
    resp = client.post(
        "/api/v1/auth/register",
        json={
            "email": "new@test.dev",
            "password": "newpass123",
            "first_name": "New",
            "last_name": "User",
            "role": "patient",
        },
    )
    assert resp.status_code == 201
    assert resp.json["user"]["email"] == "new@test.dev"
    assert "access_token" in resp.json


def test_register_duplicate_email(client):
    resp = client.post(
        "/api/v1/auth/register",
        json={
            "email": "admin@test.dev",
            "password": "pass123",
            "first_name": "Dup",
            "last_name": "User",
            "role": "admin",
        },
    )
    assert resp.status_code == 409


def test_me_authenticated(client, admin_headers):
    resp = client.get("/api/v1/auth/me", headers=admin_headers)
    assert resp.status_code == 200
    assert resp.json["email"] == "admin@test.dev"
    assert resp.json["role"] == "admin"


def test_me_unauthenticated(client):
    resp = client.get("/api/v1/auth/me")
    assert resp.status_code == 401


def test_role_based_access(client, patient_headers):
    # Patient cannot create patients (requires admin/doctor)
    resp = client.post(
        "/api/v1/patients/",
        headers=patient_headers,
        json={"first_name": "Test", "last_name": "Patient"},
    )
    assert resp.status_code == 403
