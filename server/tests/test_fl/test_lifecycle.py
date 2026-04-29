"""Lifecycle edge cases for the training_job service."""

import threading
from unittest.mock import patch

import pytest

from app.extensions import db
from app.fl import runner as fl_runner
from app.fl.synthetic import bootstrap_for_patient_tag
from app.models.disease_tag import DiseaseTag
from app.models.hospital import Hospital
from app.models.patient import Patient
from app.models.patient_tag import PatientTag
from app.models.training_job import TrainingJob
from app.services import training_job_service


@pytest.fixture
def small_world(app):
    with app.app_context():
        h2 = Hospital(id=2, name="H2", license_number="H2-LIFE")
        db.session.add(h2); db.session.flush()
        tag = DiseaseTag(slug="t2d_life", display_name="lifecycle")
        db.session.add(tag); db.session.flush()
        for hid, n in [(1, 6), (2, 5)]:
            for i in range(n):
                p = Patient(
                    hospital_id=hid, uhid=f"L-{hid}-{i}",
                    first_name="P", last_name="L",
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


def test_duplicate_active_job_per_tag_rejected(app, small_world):
    """Service must refuse a second job while one is already active."""
    with app.app_context():
        # Manually plant an active job — simulates one running in the
        # registry without us actually starting a thread.
        first = TrainingJob(
            disease_tag_id=small_world, status="running",
            strategy="fedavg", num_rounds=1, local_epochs=1,
            learning_rate=1e-3, batch_size=8,
        )
        db.session.add(first); db.session.commit()

        with pytest.raises(Exception) as exc:
            training_job_service.create_job(
                {
                    "disease_tag_id": small_world,
                    "strategy": "fedavg",
                    "num_rounds": 1, "local_epochs": 1,
                    "learning_rate": 1e-3, "batch_size": 8,
                    "min_clients": 2, "min_patients_per_client": 5,
                },
                triggered_by_user_id=None,
            )
        # flask-smorest abort surfaces as HTTPException; check the status
        assert getattr(exc.value, "code", None) == 409


def test_cancel_completed_job_is_409(app, small_world):
    with app.app_context():
        job = TrainingJob(
            disease_tag_id=small_world, status="completed",
            strategy="fedavg", num_rounds=1, local_epochs=1,
            learning_rate=1e-3, batch_size=8,
        )
        db.session.add(job); db.session.commit()
        with pytest.raises(Exception) as exc:
            training_job_service.cancel_job(job.id)
        assert getattr(exc.value, "code", None) == 409


def test_cancel_active_without_thread_marks_cancelled(app, small_world):
    """If no worker is in the registry (e.g. server restarted),
    cancel should still flip status to cancelled."""
    with app.app_context():
        job = TrainingJob(
            disease_tag_id=small_world, status="running",
            strategy="fedavg", num_rounds=1, local_epochs=1,
            learning_rate=1e-3, batch_size=8,
        )
        db.session.add(job); db.session.commit()

        result = training_job_service.cancel_job(job.id)
        assert result.status == "cancelled"
        assert "before worker started" in (result.error_message or "")


def test_cancel_event_stops_runner_between_rounds(app, small_world):
    """When the cancel event fires, the runner should halt and persist
    status='cancelled' without raising."""
    with app.app_context():
        job = TrainingJob(
            disease_tag_id=small_world, status="pending",
            strategy="fedavg", num_rounds=10, local_epochs=1,
            learning_rate=1e-3, batch_size=8,
            min_clients=2, min_patients_per_client=5,
        )
        db.session.add(job); db.session.commit()

        cancel = threading.Event()
        cancel.set()  # cancel before any round runs
        fl_runner._execute_in_context(job.id, cancel)
        db.session.refresh(job)
        assert job.status == "cancelled"


def test_runner_records_failure_when_apply_blows_up(app, small_world):
    """Auto-apply errors must not flip the job to 'failed' — the run is
    successful, only the post-step failed; the operator can retry via
    the apply endpoint."""
    with app.app_context():
        job = TrainingJob(
            disease_tag_id=small_world, status="pending",
            strategy="fedavg", num_rounds=1, local_epochs=1,
            learning_rate=1e-2, batch_size=8,
            min_clients=2, min_patients_per_client=5,
            auto_apply=True,
        )
        db.session.add(job); db.session.commit()

        with patch("app.fl.inference.apply_model", side_effect=RuntimeError("boom")):
            fl_runner.run_synchronously(job.id)
        db.session.refresh(job)
        assert job.status == "completed"
        assert "auto-apply failed" in (job.error_message or "")
