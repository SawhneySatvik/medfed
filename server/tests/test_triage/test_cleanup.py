"""flask cleanup-triage CLI tests (Phase 3F)."""

from datetime import datetime, timedelta, timezone

from app.extensions import db
from app.models.triage_conversation import TriageConversation


def _make_row(app, *, occurred_at: datetime) -> int:
    with app.app_context():
        row = TriageConversation(
            session_id="cleanup-test",
            language="en",
            user_message="probe",
            assistant_response="ok",
            occurred_at=occurred_at,
        )
        db.session.add(row)
        db.session.commit()
        return row.id


def test_cleanup_removes_only_old_rows(app):
    now = datetime.now(timezone.utc)
    fresh_id = _make_row(app, occurred_at=now)
    stale_id = _make_row(app, occurred_at=now - timedelta(days=45))

    runner = app.test_cli_runner()
    result = runner.invoke(args=["cleanup-triage", "--days", "30"])
    assert result.exit_code == 0
    assert "removed 1 rows" in result.output

    with app.app_context():
        assert TriageConversation.query.get(fresh_id) is not None
        assert TriageConversation.query.get(stale_id) is None


def test_cleanup_is_idempotent_and_zero_when_clean(app):
    runner = app.test_cli_runner()
    first = runner.invoke(args=["cleanup-triage"])
    assert first.exit_code == 0
    second = runner.invoke(args=["cleanup-triage"])
    assert second.exit_code == 0
    assert "removed 0 rows" in second.output


def test_cleanup_respects_custom_days(app):
    now = datetime.now(timezone.utc)
    _make_row(app, occurred_at=now - timedelta(days=8))
    _make_row(app, occurred_at=now - timedelta(days=3))

    runner = app.test_cli_runner()
    result = runner.invoke(args=["cleanup-triage", "--days", "7"])
    assert result.exit_code == 0
    assert "removed 1 rows" in result.output
    with app.app_context():
        assert TriageConversation.query.count() == 1
