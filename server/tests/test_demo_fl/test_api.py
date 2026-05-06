"""End-to-end API tests for the FL demo blueprint."""

import time

import pytest


def test_dataset_endpoint_returns_partition_summary(client, super_admin_headers):
    resp = client.get(
        "/api/v1/superadmin/demo/diabetes/dataset", headers=super_admin_headers
    )
    assert resp.status_code == 200
    body = resp.json
    assert body["total_rows"] == 768
    assert len(body["partitions"]) == 3
    assert all("age_min" in p and "age_max" in p for p in body["partitions"])


def test_baseline_endpoint_returns_useful_accuracy(client, super_admin_headers):
    resp = client.get(
        "/api/v1/superadmin/demo/diabetes/baseline", headers=super_admin_headers
    )
    assert resp.status_code == 200
    body = resp.json
    assert body["accuracy"] > 0.70
    assert len(body["confusion"]) == 2


def test_dataset_requires_super_admin(client, doctor_headers):
    resp = client.get(
        "/api/v1/superadmin/demo/diabetes/dataset", headers=doctor_headers
    )
    assert resp.status_code == 403


def test_full_run_flow_completes_with_metrics(client, super_admin_headers):
    """Start a tiny run → poll until completed → verify final metrics shape."""
    start = client.post(
        "/api/v1/superadmin/demo/diabetes/runs",
        headers=super_admin_headers,
        json={"strategy": "fedavg", "num_rounds": 2, "local_epochs": 1},
    )
    assert start.status_code == 202
    run_id = start.json["id"]
    assert start.json["status"] == "pending"

    deadline = time.time() + 90
    final = None
    while time.time() < deadline:
        resp = client.get(
            f"/api/v1/superadmin/demo/diabetes/runs/{run_id}",
            headers=super_admin_headers,
        )
        assert resp.status_code == 200
        if resp.json["status"] == "completed":
            final = resp.json
            break
        time.sleep(0.4)

    assert final is not None, "demo run did not complete within deadline"
    assert "accuracy" in final["final_metrics"]
    assert len(final["final_metrics"]["confusion"]) == 2

    rounds = client.get(
        f"/api/v1/superadmin/demo/diabetes/runs/{run_id}/rounds",
        headers=super_admin_headers,
    ).json["items"]
    # 2 rounds × (3 clients + 1 global) = 8 rows.
    assert len(rounds) == 8
    assert any(r["client_id"] == -1 for r in rounds)


def test_concurrent_run_returns_409(client, super_admin_headers):
    """Two starts in quick succession — second one must be rejected."""
    first = client.post(
        "/api/v1/superadmin/demo/diabetes/runs",
        headers=super_admin_headers,
        json={"strategy": "fedavg", "num_rounds": 5, "local_epochs": 1},
    )
    assert first.status_code == 202

    second = client.post(
        "/api/v1/superadmin/demo/diabetes/runs",
        headers=super_admin_headers,
        json={"strategy": "fedprox", "num_rounds": 1, "local_epochs": 1},
    )
    assert second.status_code == 409

    # Cancel the first to clean up.
    client.post(
        f"/api/v1/superadmin/demo/diabetes/runs/{first.json['id']}/cancel",
        headers=super_admin_headers,
    )


def test_unknown_strategy_rejected_at_schema_validation(client, super_admin_headers):
    resp = client.post(
        "/api/v1/superadmin/demo/diabetes/runs",
        headers=super_admin_headers,
        json={"strategy": "fedbogus", "num_rounds": 1},
    )
    assert resp.status_code in (400, 422)


def test_get_unknown_run_returns_404(client, super_admin_headers):
    resp = client.get(
        "/api/v1/superadmin/demo/diabetes/runs/999999",
        headers=super_admin_headers,
    )
    assert resp.status_code == 404


@pytest.fixture(autouse=True)
def _reset_active_registry():
    """Ensure the in-process active-run registry is empty between tests."""
    from app.services import demo_fl_service

    yield
    with demo_fl_service._LOCK:
        demo_fl_service._ACTIVE.clear()
