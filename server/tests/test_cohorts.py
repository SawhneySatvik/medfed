"""Cohort breakdown endpoint tests (Phase 2B).

Each test app gets a fresh in-memory SQLite (see conftest), so rows added
in one test do not leak to others.
"""

import pytest

from app.extensions import db
from app.models.disease_tag import DiseaseTag
from app.models.hospital import Hospital
from app.models.patient import Patient
from app.models.patient_tag import PatientTag


@pytest.fixture
def cohort_world(app):
    """Set up 3 hospitals and a diabetes tag.

    Hospital 1 already exists from conftest. We add Hospital 2 (5 patients,
    eligible) and Hospital 3 (3 patients, below threshold).
    """
    with app.app_context():
        h2 = Hospital(id=2, name="Care Hospital", license_number="C-002")
        h3 = Hospital(id=3, name="Sunrise Hospital", license_number="C-003")
        db.session.add_all([h2, h3])
        db.session.flush()

        tag = DiseaseTag(slug="diabetes_t2", display_name="Type 2 Diabetes", category="metabolic")
        other_tag = DiseaseTag(slug="copd", display_name="COPD", category="respiratory")
        db.session.add_all([tag, other_tag])
        db.session.flush()

        def _add_tagged_patients(hospital_id, count, base_uhid):
            for i in range(count):
                patient = Patient(
                    hospital_id=hospital_id,
                    uhid=f"{base_uhid}{i:03d}",
                    first_name=f"P{i}",
                    last_name="Demo",
                )
                db.session.add(patient)
                db.session.flush()
                db.session.add(
                    PatientTag(
                        patient_id=patient.id,
                        disease_tag_id=tag.id,
                        hospital_id=hospital_id,
                        confidence="confirmed",
                    )
                )

        # Hospital 1 — 6 patients (eligible)
        _add_tagged_patients(1, 6, "H1-")
        # Hospital 2 — 5 patients (eligible at threshold)
        _add_tagged_patients(2, 5, "H2-")
        # Hospital 3 — 3 patients (below threshold)
        _add_tagged_patients(3, 3, "H3-")

        # Soft-removed row in H1 must not count.
        ghost_patient = Patient(hospital_id=1, uhid="H1-GHOST", first_name="Ghost", last_name="Demo")
        db.session.add(ghost_patient)
        db.session.flush()
        db.session.add(
            PatientTag(
                patient_id=ghost_patient.id,
                disease_tag_id=tag.id,
                hospital_id=1,
                confidence="confirmed",
                is_active=False,
            )
        )

        db.session.commit()
        return {"diabetes_tag_id": tag.id, "copd_tag_id": other_tag.id}


def test_cohort_breakdown_returns_per_hospital_counts(
    client, super_admin_headers, cohort_world
):
    tag_id = cohort_world["diabetes_tag_id"]
    resp = client.get(
        f"/api/v1/superadmin/disease-tags/{tag_id}/cohort",
        headers=super_admin_headers,
    )
    assert resp.status_code == 200
    data = resp.json
    assert data["disease_tag_slug"] == "diabetes_t2"
    assert data["total_patients"] == 14  # 6 + 5 + 3 (soft-removed excluded)
    assert data["hospitals_with_data"] == 3
    assert data["eligible_hospitals"] == 2  # H1, H2 at threshold; H3 below
    assert data["eligible_for_training"] is True
    assert data["min_patients_per_hospital"] == 5

    rows = {r["hospital_id"]: r for r in data["by_hospital"]}
    assert rows[1]["patient_count"] == 6 and rows[1]["eligible"] is True
    assert rows[2]["patient_count"] == 5 and rows[2]["eligible"] is True
    assert rows[3]["patient_count"] == 3 and rows[3]["eligible"] is False


def test_cohort_breakdown_empty_when_no_tagging(
    client, super_admin_headers, cohort_world
):
    tag_id = cohort_world["copd_tag_id"]
    resp = client.get(
        f"/api/v1/superadmin/disease-tags/{tag_id}/cohort",
        headers=super_admin_headers,
    )
    assert resp.status_code == 200
    data = resp.json
    assert data["total_patients"] == 0
    assert data["hospitals_with_data"] == 0
    assert data["eligible_hospitals"] == 0
    assert data["eligible_for_training"] is False
    # Hospitals with zero counts still appear so the UI shows the gap.
    assert {r["patient_count"] for r in data["by_hospital"]} == {0}


def test_cohort_breakdown_404_for_unknown_tag(client, super_admin_headers):
    resp = client.get(
        "/api/v1/superadmin/disease-tags/9999/cohort",
        headers=super_admin_headers,
    )
    assert resp.status_code == 404


def test_doctor_cannot_access_cohort(client, doctor_headers, cohort_world):
    tag_id = cohort_world["diabetes_tag_id"]
    resp = client.get(
        f"/api/v1/superadmin/disease-tags/{tag_id}/cohort",
        headers=doctor_headers,
    )
    assert resp.status_code == 403
