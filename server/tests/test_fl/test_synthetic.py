"""Synthetic FL data — determinism + label distribution checks."""

from collections import Counter

from app.fl.synthetic import (
    SEVERITY_LABELS,
    bootstrap_for_patient_tag,
    generate_for,
)


def test_generate_is_deterministic():
    a = generate_for(123, 7, "diabetes_t2")
    b = generate_for(123, 7, "diabetes_t2")
    assert a == b


def test_generate_changes_with_patient_id():
    a = generate_for(123, 7, "diabetes_t2")
    b = generate_for(124, 7, "diabetes_t2")
    assert a != b


def test_generate_changes_with_tag():
    a = generate_for(123, 7, "diabetes_t2")
    b = generate_for(123, 7, "copd")
    assert a != b


def test_label_is_in_range():
    payload = generate_for(42, 1, "diabetes_t2")
    assert 0 <= payload["label"] <= 3
    assert payload["label_name"] in SEVERITY_LABELS


def test_label_distribution_uses_all_classes():
    """Across many patients, all 4 severity buckets should appear.

    Avoids degenerate cohorts where only one class is sampled — that
    would make the FL classifier trivially trainable to a constant.
    """
    counts = Counter()
    for pid in range(1, 401):
        payload = generate_for(pid, 1, "diabetes_t2")
        counts[payload["label"]] += 1
    assert set(counts) >= {0, 1, 2, 3}
    # No class should dominate >85% — sanity check on the bias settings.
    total = sum(counts.values())
    assert max(counts.values()) / total < 0.85


def test_payload_contains_expected_fields():
    p = generate_for(7, 3, "hypertension")
    assert set(p.keys()) >= {
        "schema_version",
        "vitals",
        "labs",
        "demographics",
        "history",
        "label",
        "label_name",
    }
    assert {"bp_systolic", "bp_diastolic", "heart_rate", "spo2", "temp_c", "bmi"} <= set(
        p["vitals"]
    )
    assert {"glucose_mg_dl", "creatinine_mg_dl", "hba1c_pct"} <= set(p["labs"])


class _StubPatient:
    def __init__(self):
        self.id = 99
        self.medical_history = {}


class _StubTag:
    def __init__(self, slug, _id):
        self.id = _id
        self.slug = slug


def test_bootstrap_persists_to_medical_history():
    patient = _StubPatient()
    tag = _StubTag("diabetes_t2", 1)
    payload = bootstrap_for_patient_tag(patient, tag)
    assert "fl_synthetic" in patient.medical_history
    assert patient.medical_history["fl_synthetic"]["diabetes_t2"] == payload


def test_bootstrap_is_idempotent_unless_force():
    patient = _StubPatient()
    tag = _StubTag("diabetes_t2", 1)
    p1 = bootstrap_for_patient_tag(patient, tag)
    p2 = bootstrap_for_patient_tag(patient, tag)
    assert p1 is p2 or p1 == p2

    # Mutating the persisted payload should not be overwritten without force.
    patient.medical_history["fl_synthetic"]["diabetes_t2"]["label"] = 99
    p3 = bootstrap_for_patient_tag(patient, tag)
    assert p3["label"] == 99

    p4 = bootstrap_for_patient_tag(patient, tag, force=True)
    assert p4["label"] != 99  # regenerated


def test_bootstrap_supports_multiple_tags_per_patient():
    patient = _StubPatient()
    tag_a = _StubTag("diabetes_t2", 1)
    tag_b = _StubTag("hypertension", 3)
    bootstrap_for_patient_tag(patient, tag_a)
    bootstrap_for_patient_tag(patient, tag_b)
    bucket = patient.medical_history["fl_synthetic"]
    assert {"diabetes_t2", "hypertension"} <= set(bucket)
    # Different seeds → different payloads.
    assert bucket["diabetes_t2"] != bucket["hypertension"]
