"""Phase 3.5B — drug-interaction lookup tests."""

import pytest

from app.extensions import db
from app.models.drug_interaction_rule import DrugInteractionRule
from app.services import drug_interaction_service as svc


@pytest.fixture
def rules(app):
    """Insert a tiny rules table covering 3 severities."""
    with app.app_context():
        rows = [
            DrugInteractionRule(
                drug_a="ibuprofen", drug_b="warfarin",
                severity="major",
                description="Bleeding risk.", references_url="https://example.test/ibu-warf",
            ),
            DrugInteractionRule(
                drug_a="aspirin", drug_b="ibuprofen",
                severity="moderate",
                description="Reduced antiplatelet effect.", references_url=None,
            ),
            DrugInteractionRule(
                drug_a="calcium carbonate", drug_b="levothyroxine",
                severity="minor",
                description="Reduced absorption.", references_url=None,
            ),
        ]
        db.session.add_all(rows); db.session.commit()
        yield


# ── Service-layer ────────────────────────────────────────────────────


def test_normalise_lowercases_and_strips_dose():
    assert svc._normalise("Warfarin") == "warfarin"
    assert svc._normalise("  Aspirin  ") == "aspirin"
    assert svc._normalise("Ibuprofen 400mg") == "ibuprofen"
    assert svc._normalise("Levothyroxine 50 mcg") == "levothyroxine"
    assert svc._normalise("") == ""
    assert svc._normalise("   ") == ""


def test_no_pairs_when_single_drug(rules, app):
    with app.app_context():
        result = svc.check_interactions(["warfarin"])
    assert result["items"] == []
    assert result["unmatched_drugs"] == ["warfarin"]


def test_finds_pair_regardless_of_order(rules, app):
    with app.app_context():
        forward = svc.check_interactions(["ibuprofen", "warfarin"])
        reverse = svc.check_interactions(["warfarin", "ibuprofen"])
    assert len(forward["items"]) == 1
    assert forward == reverse  # symmetric


def test_dose_annotations_stripped(rules, app):
    with app.app_context():
        result = svc.check_interactions(["Ibuprofen 400mg", "Warfarin 5 mg"])
    assert len(result["items"]) == 1
    assert result["items"][0]["severity"] == "major"


def test_severity_sort_major_first(rules, app):
    with app.app_context():
        result = svc.check_interactions([
            "Aspirin", "Ibuprofen", "Warfarin", "Calcium Carbonate", "Levothyroxine",
        ])
    severities = [item["severity"] for item in result["items"]]
    # Major (warfarin+ibuprofen) before moderate (aspirin+ibuprofen) before minor.
    assert severities == sorted(severities, key=lambda s: svc.SEVERITY_RANK[s])
    assert severities[0] == "major"


def test_unmatched_drugs_reported(rules, app):
    with app.app_context():
        result = svc.check_interactions(["warfarin", "paracetamol", "vitamin c"])
    matched = {item["drug_a"] for item in result["items"]} | {item["drug_b"] for item in result["items"]}
    # Warfarin doesn't pair with either paracetamol or vitamin c in our seeds.
    assert matched == set()
    assert set(result["unmatched_drugs"]) == {"paracetamol", "vitamin c", "warfarin"}


def test_partial_match_reports_only_unmatched(rules, app):
    """warfarin+ibuprofen matches; metformin doesn't pair with anything → reported unmatched."""
    with app.app_context():
        result = svc.check_interactions(["warfarin", "ibuprofen", "metformin"])
    assert len(result["items"]) == 1
    assert result["unmatched_drugs"] == ["metformin"]


def test_empty_input_yields_empty_response(app):
    with app.app_context():
        result = svc.check_interactions([])
    assert result == {"items": [], "unmatched_drugs": []}


def test_blank_strings_filtered_out(rules, app):
    with app.app_context():
        result = svc.check_interactions(["  ", "", "warfarin", "ibuprofen"])
    assert len(result["items"]) == 1


# ── Endpoint ─────────────────────────────────────────────────────────


def test_endpoint_happy_path(client, doctor_headers, rules):
    resp = client.post(
        "/api/v1/clinical/drug-interactions",
        headers=doctor_headers,
        json={"drug_names": ["Warfarin", "Ibuprofen 400mg"]},
    )
    assert resp.status_code == 200, resp.json
    assert len(resp.json["items"]) == 1
    assert resp.json["items"][0]["severity"] == "major"


def test_endpoint_rejects_empty_list(client, doctor_headers):
    resp = client.post(
        "/api/v1/clinical/drug-interactions",
        headers=doctor_headers,
        json={"drug_names": []},
    )
    assert resp.status_code in (400, 422)


def test_endpoint_rejects_too_many_drugs(client, doctor_headers):
    resp = client.post(
        "/api/v1/clinical/drug-interactions",
        headers=doctor_headers,
        json={"drug_names": [f"drug{i}" for i in range(30)]},
    )
    assert resp.status_code in (400, 422)


def test_endpoint_rejects_patient_role(client, patient_headers):
    resp = client.post(
        "/api/v1/clinical/drug-interactions",
        headers=patient_headers,
        json={"drug_names": ["a", "b"]},
    )
    assert resp.status_code == 403
