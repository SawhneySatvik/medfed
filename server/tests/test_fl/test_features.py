"""Feature extraction — fixed shape, dtype, no NaNs, prefers real over synthetic."""

from datetime import date

import numpy as np

from app.fl.features import FEATURE_DIM, FEATURE_NAMES, extract_features
from app.fl.synthetic import bootstrap_for_patient_tag


class _StubPatient:
    def __init__(self, **kwargs):
        self.id = kwargs.get("id", 1)
        self.date_of_birth = kwargs.get("date_of_birth")
        self.gender = kwargs.get("gender")
        self.allergies = kwargs.get("allergies", [])
        self.medical_history = kwargs.get("medical_history", {})
        self.tags = _EmptyDynamic()


class _EmptyDynamic:
    """Mimic SQLAlchemy lazy='dynamic' — `.filter_by(...).all()` returns []."""

    def filter_by(self, **_):
        return self

    def all(self):
        return []


class _StubTag:
    def __init__(self, slug="diabetes_t2", _id=1):
        self.id = _id
        self.slug = slug


def _make_synth_patient(slug="diabetes_t2", _id=1):
    p = _StubPatient(id=_id)
    bootstrap_for_patient_tag(p, _StubTag(slug=slug, _id=_id))
    return p


def test_feature_vector_shape_and_dtype():
    p = _make_synth_patient()
    vec, label = extract_features(p, _StubTag())
    assert vec.shape == (FEATURE_DIM,)
    assert vec.dtype == np.float32
    assert label is not None
    assert 0 <= label <= 3


def test_feature_names_match_dim():
    assert len(FEATURE_NAMES) == FEATURE_DIM


def test_no_nans_or_infs():
    p = _make_synth_patient()
    vec, _ = extract_features(p, _StubTag())
    assert np.isfinite(vec).all()


def test_unlabelled_when_no_synthetic():
    """Patient without any synthetic data → label=None, vector still emitted."""
    p = _StubPatient(id=999)
    vec, label = extract_features(p, _StubTag(_id=999))
    assert vec.shape == (FEATURE_DIM,)
    assert label is None


def test_real_age_overrides_synthetic():
    p = _make_synth_patient(_id=2)
    p.date_of_birth = date(1990, 1, 1)
    vec, _ = extract_features(p, _StubTag(_id=2))
    age_idx = FEATURE_NAMES.index("age_years")
    real_age = vec[age_idx]
    assert 33 < real_age < 40  # roughly 36 in 2026


def test_real_gender_overrides_synthetic():
    p = _make_synth_patient(_id=3)
    p.gender = "male"
    vec, _ = extract_features(p, _StubTag(_id=3))
    g_idx = FEATURE_NAMES.index("gender_male")
    assert vec[g_idx] == 1.0


def test_real_allergy_count_overrides_synthetic():
    p = _make_synth_patient(_id=4)
    p.allergies = ["Penicillin", "Sulfa", "Latex"]
    vec, _ = extract_features(p, _StubTag(_id=4))
    a_idx = FEATURE_NAMES.index("allergy_count")
    assert vec[a_idx] == 3.0


def test_extract_features_is_deterministic():
    p1 = _make_synth_patient(_id=42)
    p2 = _make_synth_patient(_id=42)
    v1, l1 = extract_features(p1, _StubTag(_id=42))
    v2, l2 = extract_features(p2, _StubTag(_id=42))
    assert np.array_equal(v1, v2)
    assert l1 == l2
