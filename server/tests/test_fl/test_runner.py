"""End-to-end runner test — uses the synchronous entry point so the test
sees deterministic state without thread coordination."""

import pytest

from app.extensions import db
from app.fl.runner import run_synchronously
from app.fl.synthetic import bootstrap_for_patient_tag
from app.models.disease_tag import DiseaseTag
from app.models.fl_client_round import FLClientRound
from app.models.hospital import Hospital
from app.models.patient import Patient
from app.models.patient_tag import PatientTag
from app.models.training_job import TrainingJob


@pytest.fixture
def fl_world(app):
    with app.app_context():
        h2 = Hospital(id=2, name="H2", license_number="H2-RUN")
        h3 = Hospital(id=3, name="H3", license_number="H3-RUN")
        db.session.add_all([h2, h3])
        db.session.flush()
        tag = DiseaseTag(slug="t2d_run", display_name="T2D run")
        db.session.add(tag)
        db.session.flush()

        for hid, n in [(1, 8), (2, 7), (3, 6)]:
            for i in range(n):
                p = Patient(
                    hospital_id=hid, uhid=f"R-{hid}-{i:03d}",
                    first_name=f"P{i}", last_name="Run",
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
        return tag.id


def test_runner_completes_and_persists_metrics(app, fl_world):
    with app.app_context():
        job = TrainingJob(
            disease_tag_id=fl_world, status="pending", strategy="fedavg",
            num_rounds=2, local_epochs=1, learning_rate=1e-2,
            batch_size=8, min_clients=2, min_patients_per_client=5,
        )
        db.session.add(job); db.session.commit()

        run_synchronously(job.id)
        db.session.refresh(job)

        assert job.status == "completed"
        assert job.model_path and job.model_path.endswith(".pt")
        assert job.model_version and job.model_version.startswith("t2d_run-v")
        assert job.cohort_snapshot == {
            "1": {"raw": 8, "eligible": True},
            "2": {"raw": 7, "eligible": True},
            "3": {"raw": 6, "eligible": True},
        }
        assert job.metrics is not None
        assert "rounds" in job.metrics
        assert len(job.metrics["rounds"]) == 2
        assert "final" in job.metrics

        # 2 rounds × 3 clients = 6 telemetry rows.
        rows = (
            FLClientRound.query.filter_by(training_job_id=job.id)
            .order_by(FLClientRound.round_num, FLClientRound.hospital_id)
            .all()
        )
        assert len(rows) == 6
        for r in rows:
            assert r.num_examples > 0
            assert r.val_loss is not None


def test_runner_fails_when_no_eligible_clients(app, fl_world):
    with app.app_context():
        job = TrainingJob(
            disease_tag_id=fl_world, status="pending", strategy="fedavg",
            num_rounds=1, local_epochs=1, learning_rate=1e-3,
            batch_size=8, min_clients=2, min_patients_per_client=999,
        )
        db.session.add(job); db.session.commit()

        run_synchronously(job.id)
        db.session.refresh(job)
        assert job.status == "failed"
        assert "eligible hospitals" in (job.error_message or "")


def test_fedprox_path_completes(app, fl_world):
    with app.app_context():
        job = TrainingJob(
            disease_tag_id=fl_world, status="pending", strategy="fedprox",
            fedprox_mu=0.05, num_rounds=1, local_epochs=1,
            learning_rate=1e-2, batch_size=8,
            min_clients=2, min_patients_per_client=5,
        )
        db.session.add(job); db.session.commit()
        run_synchronously(job.id)
        db.session.refresh(job)
        assert job.status == "completed"
