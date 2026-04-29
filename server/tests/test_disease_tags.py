"""Disease tag vocabulary + patient tagging endpoint tests (Phase 2A)."""


def _create_tag(client, headers, slug="diabetes_t2", display_name="Type 2 Diabetes"):
    return client.post(
        "/api/v1/superadmin/disease-tags",
        headers=headers,
        json={
            "slug": slug,
            "display_name": display_name,
            "category": "metabolic",
            "icd10_hint": "E11",
        },
    )


def test_super_admin_creates_disease_tag(client, super_admin_headers):
    resp = _create_tag(client, super_admin_headers)
    assert resp.status_code == 201
    assert resp.json["slug"] == "diabetes_t2"
    assert resp.json["is_active"] is True


def test_disease_tag_slug_must_be_unique(client, super_admin_headers):
    _create_tag(client, super_admin_headers)
    resp = _create_tag(client, super_admin_headers)
    assert resp.status_code == 409


def test_invalid_slug_rejected(client, super_admin_headers):
    resp = client.post(
        "/api/v1/superadmin/disease-tags",
        headers=super_admin_headers,
        json={"slug": "Bad Slug!", "display_name": "x"},
    )
    assert resp.status_code in (400, 422)


def test_doctor_cannot_create_disease_tag(client, doctor_headers):
    resp = _create_tag(client, doctor_headers)
    assert resp.status_code == 403


def test_doctor_lists_active_tags(client, super_admin_headers, doctor_headers):
    _create_tag(client, super_admin_headers)
    resp = client.get("/api/v1/disease-tags/", headers=doctor_headers)
    assert resp.status_code == 200
    assert resp.json["total"] >= 1
    assert any(t["slug"] == "diabetes_t2" for t in resp.json["items"])


def test_inactive_tag_hidden_from_picker(client, super_admin_headers, doctor_headers):
    create = _create_tag(client, super_admin_headers)
    tag_id = create.json["id"]
    delete = client.delete(
        f"/api/v1/superadmin/disease-tags/{tag_id}",
        headers=super_admin_headers,
    )
    assert delete.status_code == 200
    resp = client.get("/api/v1/disease-tags/", headers=doctor_headers)
    slugs = [t["slug"] for t in resp.json["items"]]
    assert "diabetes_t2" not in slugs


def test_doctor_tags_patient(client, super_admin_headers, doctor_headers, patient_record):
    tag = _create_tag(client, super_admin_headers).json
    resp = client.post(
        f"/api/v1/patients/{patient_record}/tags",
        headers=doctor_headers,
        json={"disease_tag_id": tag["id"], "confidence": "confirmed", "notes": "fasting glucose 180"},
    )
    assert resp.status_code == 201
    assert resp.json["tag_slug"] == "diabetes_t2"
    assert resp.json["is_active"] is True


def test_duplicate_active_tag_rejected(client, super_admin_headers, doctor_headers, patient_record):
    tag = _create_tag(client, super_admin_headers).json
    client.post(
        f"/api/v1/patients/{patient_record}/tags",
        headers=doctor_headers,
        json={"disease_tag_id": tag["id"]},
    )
    resp = client.post(
        f"/api/v1/patients/{patient_record}/tags",
        headers=doctor_headers,
        json={"disease_tag_id": tag["id"]},
    )
    assert resp.status_code == 409


def test_list_then_remove_tag(client, super_admin_headers, doctor_headers, patient_record):
    tag = _create_tag(client, super_admin_headers).json
    create = client.post(
        f"/api/v1/patients/{patient_record}/tags",
        headers=doctor_headers,
        json={"disease_tag_id": tag["id"]},
    )
    pt_id = create.json["id"]

    listing = client.get(
        f"/api/v1/patients/{patient_record}/tags",
        headers=doctor_headers,
    )
    assert listing.status_code == 200
    assert len(listing.json["items"]) == 1

    remove = client.delete(
        f"/api/v1/patients/{patient_record}/tags/{pt_id}",
        headers=doctor_headers,
    )
    assert remove.status_code == 200
    assert remove.json["is_active"] is False

    after = client.get(
        f"/api/v1/patients/{patient_record}/tags",
        headers=doctor_headers,
    )
    assert len(after.json["items"]) == 0


def test_remove_then_re_add_tag(client, super_admin_headers, doctor_headers, patient_record):
    """After soft-removal, the same tag can be applied again."""
    tag = _create_tag(client, super_admin_headers).json
    first = client.post(
        f"/api/v1/patients/{patient_record}/tags",
        headers=doctor_headers,
        json={"disease_tag_id": tag["id"]},
    ).json
    client.delete(
        f"/api/v1/patients/{patient_record}/tags/{first['id']}",
        headers=doctor_headers,
    )
    re_add = client.post(
        f"/api/v1/patients/{patient_record}/tags",
        headers=doctor_headers,
        json={"disease_tag_id": tag["id"]},
    )
    assert re_add.status_code == 201


def test_cross_hospital_tagging_blocked(
    client, super_admin_headers, doctor_headers, other_hospital_patient
):
    """Hospital-1 doctor must not be able to tag a Hospital-2 patient.

    Tenant scoping is enforced in `_ensure_patient` — the patient lookup
    filters on the caller's hospital_id, so the cross-tenant patient looks
    like 404.
    """
    tag = _create_tag(client, super_admin_headers).json
    resp = client.post(
        f"/api/v1/patients/{other_hospital_patient}/tags",
        headers=doctor_headers,
        json={"disease_tag_id": tag["id"]},
    )
    assert resp.status_code == 404
    listing = client.get(
        f"/api/v1/patients/{other_hospital_patient}/tags",
        headers=doctor_headers,
    )
    assert listing.status_code == 404
