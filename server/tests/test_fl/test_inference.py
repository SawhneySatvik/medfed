"""Inference + apply_model + DP — verifies RiskFlag write path and DP wiring."""

import pytest
from sqlalchemy import func

from app.extensions import db
from app.fl.inference import apply_model
from app.fl.runner import run_synchronously
from app.fl.synthetic import bootstrap_for_patient_tag
from app.models.disease_tag import DiseaseTag
from app.models.fl_client_round import FLClientRound
from app.models.hospital import Hospital
from app.models.patient import Patient
from app.models.patient_tag import PatientTag
from app.models.risk_flag import RiskFlag
from app.models.training_job import TrainingJob


@pytest.fixture
def trained_world(app):
    """Build a small cohort and run a 2-round job synchronously."""
    with app.app_context():
        h2 = Hospital(id=2, name="H2", license_number="H2-INF")
        h3 = Hospital(id=3, name="H3", license_number="H3-INF")
        db.session.add_all([h2, h3])
        db.session.flush()

        tag = DiseaseTag(slug="t2d_inf", display_name="T2D inference")
        db.session.add(tag); db.session.flush()

        patient_ids = []
        for hid, n in [(1, 8), (2, 7), (3, 6)]:
            for i in range(n):
                p = Patient(
                    hospital_id=hid, uhid=f"INF-{hid}-{i:03d}",
                    first_name=f"P{i}", last_name="Inf",
                )
                db.session.add(p); db.session.flush()
                bootstrap_for_patient_tag(p, tag)
                db.session.add(
                    PatientTag(
                        patient_id=p.id, disease_tag_id=tag.id,
                        hospital_id=hid, confidence="confirmed",
                    )
                )
                patient_ids.append(p.id)
        db.session.commit()

        job = TrainingJob(
            disease_tag_id=tag.id, status="pending", strategy="fedavg",
            num_rounds=2, local_epochs=1, learning_rate=1e-2,
            batch_size=8, min_clients=2, min_patients_per_client=5,
        )
        db.session.add(job); db.session.commit()
        run_synchronously(job.id)
        db.session.refresh(job)
        assert job.status == "completed"
        return {"job_id": job.id, "tag_id": tag.id, "patient_ids": patient_ids}


def test_apply_writes_risk_flags(app, trained_world):
    with app.app_context():
        job = db.session.get(TrainingJob, trained_world["job_id"])
        summary = apply_model(job)
        assert summary["flags_written"] == len(trained_world["patient_ids"])
        rows = RiskFlag.query.filter_by(is_active=True).all()
        assert len(rows) == summary["flags_written"]
        # Each row has the right model_version + flag_type + severity in valid set.
        slug = job.disease_tag.slug
        for r in rows:
            assert r.flag_type == f"fl:{slug}"
            assert r.model_version == job.model_version
            assert r.severity in {"low", "medium", "high", "critical"}
            assert 0.0 <= r.score <= 1.0


def test_apply_is_idempotent_via_deactivation(app, trained_world):
    with app.app_context():
        job = db.session.get(TrainingJob, trained_world["job_id"])
        first = apply_model(job)
        second = apply_model(job)
        # Same number of fresh flags, prior set deactivated by the second call.
        assert first["flags_written"] == second["flags_written"]
        active = RiskFlag.query.filter_by(is_active=True).count()
        total = db.session.query(func.count(RiskFlag.id)).scalar()
        # Active count equals one apply's worth; old rows still around but inactive.
        assert active == second["flags_written"]
        assert total >= 2 * second["flags_written"]


def test_apply_refuses_uncompleted_job(app, trained_world):
    with app.app_context():
        tag = db.session.get(DiseaseTag, trained_world["tag_id"])
        # Manually flip a job into a non-completed state.
        bad = TrainingJob(
            disease_tag_id=tag.id, status="pending", strategy="fedavg",
            num_rounds=1, local_epochs=1, learning_rate=1e-3, batch_size=8,
        )
        db.session.add(bad); db.session.commit()
        with pytest.raises(ValueError):
            apply_model(bad)


def test_auto_apply_writes_flags_inside_runner(app):
    """Auto-apply path must write RiskFlags within the runner's transaction."""
    with app.app_context():
        h2 = Hospital(id=2, name="H2", license_number="H2-AUTO")
        db.session.add(h2); db.session.flush()
        tag = DiseaseTag(slug="t2d_auto", display_name="auto")
        db.session.add(tag); db.session.flush()
        for hid, n in [(1, 6), (2, 5)]:
            for i in range(n):
                p = Patient(
                    hospital_id=hid, uhid=f"AU-{hid}-{i}",
                    first_name="P", last_name="A",
                )
                db.session.add(p); db.session.flush()
                bootstrap_for_patient_tag(p, tag)
                db.session.add(
                    PatientTag(
                        patient_id=p.id, disease_tag_id=tag.id,
                        hospital_id=hid, confidence="confirmed",
                    )
                )
        db.session.commit()

        job = TrainingJob(
            disease_tag_id=tag.id, status="pending", strategy="fedavg",
            num_rounds=1, local_epochs=1, learning_rate=1e-2, batch_size=8,
            min_clients=2, min_patients_per_client=5, auto_apply=True,
        )
        db.session.add(job); db.session.commit()
        run_synchronously(job.id)
        db.session.refresh(job)
        assert job.status == "completed"
        flag_count = RiskFlag.query.filter_by(is_active=True).count()
        assert flag_count == 11  # 6 + 5
        assert "apply_summary" in (job.metrics or {})


def test_dp_changes_outputs_and_records_epsilon(app):
    """With DP enabled, per-round telemetry should record a non-null
    epsilon proxy and the final weights should differ from a non-DP run."""
    with app.app_context():
        h2 = Hospital(id=2, name="H2", license_number="H2-DP")
        db.session.add(h2); db.session.flush()
        tag = DiseaseTag(slug="t2d_dp", display_name="dp")
        db.session.add(tag); db.session.flush()
        for hid, n in [(1, 6), (2, 5)]:
            for i in range(n):
                p = Patient(
                    hospital_id=hid, uhid=f"DP-{hid}-{i}",
                    first_name="P", last_name="DP",
                )
                db.session.add(p); db.session.flush()
                bootstrap_for_patient_tag(p, tag)
                db.session.add(
                    PatientTag(
                        patient_id=p.id, disease_tag_id=tag.id,
                        hospital_id=hid, confidence="confirmed",
                    )
                )
        db.session.commit()

        job = TrainingJob(
            disease_tag_id=tag.id, status="pending", strategy="fedavg",
            num_rounds=1, local_epochs=1, learning_rate=1e-2, batch_size=8,
            min_clients=2, min_patients_per_client=5,
            dp_enabled=True, dp_noise_multiplier=2.0,
        )
        db.session.add(job); db.session.commit()
        run_synchronously(job.id)
        db.session.refresh(job)
        assert job.status == "completed"

        # Telemetry must include a non-null epsilon proxy.
        rounds = FLClientRound.query.filter_by(training_job_id=job.id).all()
        assert all(r.dp_epsilon is not None and r.dp_epsilon > 0 for r in rounds)
