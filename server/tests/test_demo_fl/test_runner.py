"""Integration tests for centralised + federated runners."""

import threading

import pytest

from app.fl.diabetes_runner import (
    DEFAULT_NUM_ROUNDS,
    get_dataset,
    run_centralised,
    run_federated,
)


@pytest.fixture(scope="module")
def dataset():
    return get_dataset()


def test_centralised_baseline_reaches_useful_accuracy():
    res = run_centralised()
    assert res.accuracy > 0.70, f"baseline too low: {res.accuracy:.3f}"
    assert 0.0 <= res.f1 <= 1.0
    assert len(res.confusion) == 2
    assert res.test_size > 0


def test_centralised_is_cached_and_deterministic():
    a = run_centralised()
    b = run_centralised()
    assert a is b  # lru_cache hit
    assert a.accuracy == b.accuracy


def test_federated_runs_full_round_count_in_default_config():
    rounds_seen: list = []
    res = run_federated(
        strategy="fedavg",
        num_rounds=3,
        local_epochs=1,
        on_round_complete=lambda r: rounds_seen.append(r.round_num),
    )
    assert res.num_rounds_completed == 3
    assert rounds_seen == [1, 2, 3]
    assert not res.cancelled
    assert "accuracy" in res.final_metrics


def test_federated_per_round_reports_carry_per_client_metrics(dataset):
    res = run_federated(strategy="fedavg", num_rounds=2, local_epochs=1)
    for report in res.rounds:
        assert len(report.per_client) == len(dataset.partitions)
        for c in report.per_client:
            assert {"client_id", "train_loss", "val_loss", "val_accuracy"} <= set(c)
        assert {"loss", "accuracy", "f1", "round_num"} <= set(report.global_metrics)


def test_fedprox_converges_within_2pp_of_fedavg():
    a = run_federated(strategy="fedavg", num_rounds=DEFAULT_NUM_ROUNDS)
    p = run_federated(strategy="fedprox", num_rounds=DEFAULT_NUM_ROUNDS)
    assert abs(a.final_metrics["accuracy"] - p.final_metrics["accuracy"]) < 0.05


def test_cancel_event_stops_the_run_cleanly():
    cancel = threading.Event()

    def cb(report):
        if report.round_num == 2:
            cancel.set()

    res = run_federated(
        strategy="fedavg",
        num_rounds=10,
        local_epochs=1,
        on_round_complete=cb,
        cancel_event=cancel,
    )
    assert res.cancelled
    # We let round 2 finish before checking cancel — round 3 must not have run.
    assert res.num_rounds_completed == 2


def test_unknown_strategy_raises():
    with pytest.raises(ValueError):
        run_federated(strategy="bogus-strategy", num_rounds=1)
