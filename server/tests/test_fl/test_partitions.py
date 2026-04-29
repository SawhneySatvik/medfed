"""Partition builder — eligibility filtering + train/val split shape."""

import pytest

from app.extensions import db
from app.fl.partitions import build_partitions
from app.fl.synthetic import bootstrap_for_patient_tag
from app.models.disease_tag import DiseaseTag
from app.models.hospital import Hospital
from app.models.patient import Patient
from app.models.patient_tag import PatientTag


@pytest.fixture
def two_hospital_world(app):
    with app.app_context():
        h2 = Hospital(id=2, name="H2", license_number="H2-001")
        db.session.add(h2)
        db.session.flush()
        tag = DiseaseTag(slug="t2d", display_name="T2D")
        db.session.add(tag)
        db.session.flush()

        def _add(hospital_id, count, base):
            for i in range(count):
                p = Patient(
                    hospital_id=hospital_id,
                    uhid=f"{base}{i:03d}",
                    first_name=f"P{i}", last_name="X",
                )
                db.session.add(p); db.session.flush()
                bootstrap_for_patient_tag(p, tag)
                db.session.add(
                    PatientTag(
                        patient_id=p.id, disease_tag_id=tag.id,
                        hospital_id=hospital_id, confidence="confirmed",
                    )
                )

        _add(1, 12, "H1-")
        _add(2, 3, "H2-")  # below threshold
        db.session.commit()
        return tag.id


def test_filters_hospitals_below_threshold(app, two_hospital_world):
    with app.app_context():
        partitions, raw_counts = build_partitions(
            two_hospital_world, min_per_client=5
        )
        assert raw_counts == {1: 12, 2: 3}
        assert set(partitions) == {1}
        X_tr, y_tr, X_va, y_va = partitions[1]
        # 25% val by default → 9 train, 3 val (rounding)
        assert len(X_tr) + len(X_va) == 12
        assert len(X_va) >= 1
        assert X_tr.shape[1] == X_va.shape[1]


def test_returns_empty_for_unknown_tag(app):
    with app.app_context():
        with pytest.raises(ValueError):
            build_partitions(99999, min_per_client=5)


def test_skips_unlabelled_patients(app):
    """Patients without an `fl_synthetic` payload must not enter partitions."""
    with app.app_context():
        h2 = Hospital(id=2, name="H2", license_number="H2-002")
        db.session.add(h2); db.session.flush()
        tag = DiseaseTag(slug="copd2", display_name="COPD2")
        db.session.add(tag); db.session.flush()
        # 6 patients, only 5 with synthetic — one stays unlabelled.
        for i in range(6):
            p = Patient(
                hospital_id=1, uhid=f"U-{i}", first_name=f"P{i}", last_name="X",
            )
            db.session.add(p); db.session.flush()
            if i < 5:
                bootstrap_for_patient_tag(p, tag)
            db.session.add(
                PatientTag(
                    patient_id=p.id, disease_tag_id=tag.id,
                    hospital_id=1, confidence="confirmed",
                )
            )
        db.session.commit()

        partitions, raw_counts = build_partitions(tag.id, min_per_client=5)
        assert raw_counts == {1: 6}
        assert 1 in partitions
        X_tr, y_tr, X_va, y_va = partitions[1]
        # Only 5 labelled rows make it through.
        assert len(X_tr) + len(X_va) == 5
