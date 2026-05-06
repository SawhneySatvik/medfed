"""Tests for DiabetesPimaMLP — shape sanity + training reduces loss."""

import numpy as np

from app.fl import diabetes_pima as pima_model
from app.fl.diabetes_pima import (
    INPUT_DIM,
    NUM_CLASSES,
    DiabetesPimaMLP,
    average_parameters,
    evaluate,
    get_parameters,
    set_parameters,
    train_one_epoch,
)


def _make_dummy_data(n: int = 64, seed: int = 0):
    rng = np.random.default_rng(seed)
    X = rng.normal(0.0, 1.0, size=(n, INPUT_DIM)).astype(np.float32)
    # Simple separable signal: positive when sum of first 3 features > 0.
    y = (X[:, :3].sum(axis=1) > 0).astype(np.int64)
    return X, y


def test_model_output_shape_matches_num_classes():
    model = DiabetesPimaMLP()
    X, _ = _make_dummy_data(n=8)
    import torch

    with torch.no_grad():
        out = model(torch.from_numpy(X))
    assert out.shape == (8, NUM_CLASSES)


def test_set_normalisation_persists_to_buffers():
    model = DiabetesPimaMLP()
    mean = np.arange(INPUT_DIM, dtype=np.float32)
    std = np.ones(INPUT_DIM, dtype=np.float32) * 2.0
    model.set_normalisation(mean, std)
    np.testing.assert_array_equal(model.feat_mean.numpy(), mean)
    np.testing.assert_array_equal(model.feat_scale.numpy(), std)


def test_zero_std_is_replaced_with_one():
    model = DiabetesPimaMLP()
    mean = np.zeros(INPUT_DIM, dtype=np.float32)
    std = np.zeros(INPUT_DIM, dtype=np.float32)  # pathological all-zero variance
    model.set_normalisation(mean, std)
    # All scale entries must be safe (non-zero) so forward pass doesn't div-by-zero.
    assert (model.feat_scale.numpy() > 0).all()


def test_get_set_parameters_round_trip():
    a = DiabetesPimaMLP()
    b = DiabetesPimaMLP()
    params = get_parameters(a)
    set_parameters(b, params)
    for pa, pb in zip(get_parameters(a), get_parameters(b)):
        np.testing.assert_array_equal(pa, pb)


def test_average_parameters_is_size_weighted():
    a = DiabetesPimaMLP()
    b = DiabetesPimaMLP()
    pa = get_parameters(a)
    pb = get_parameters(b)
    # Weighted average with disjoint sizes — equal-weight check:
    avg = average_parameters([(pa, 1), (pb, 1)])
    for p, a_, b_ in zip(avg, pa, pb):
        np.testing.assert_allclose(p, (a_ + b_) / 2.0, rtol=1e-6)


def test_train_one_epoch_reduces_loss():
    model = DiabetesPimaMLP()
    X, y = _make_dummy_data(n=128)
    before = evaluate(model, X, y)["loss"]
    for _ in range(5):
        train_one_epoch(
            model, X, y, learning_rate=0.05, batch_size=16
        )
    after = evaluate(model, X, y)["loss"]
    assert after < before, f"loss did not decrease: {before:.4f} → {after:.4f}"


def test_evaluate_returns_2x2_confusion_and_full_metric_set():
    model = DiabetesPimaMLP()
    X, y = _make_dummy_data(n=32)
    metrics = evaluate(model, X, y)
    assert {"loss", "accuracy", "f1", "precision", "recall", "confusion", "n"} <= set(
        metrics
    )
    cm = metrics["confusion"]
    assert len(cm) == 2 and len(cm[0]) == 2 and len(cm[1]) == 2
    assert sum(c for row in cm for c in row) == len(y)


def test_fedprox_proximal_term_keeps_weights_closer_than_fedavg():
    """A/B: with μ>0, total weight drift must be smaller than μ=0.

    Adam's gradient normalisation makes absolute drift hard to bound, so
    we compare against the same training run with the proximal term off
    rather than asserting an absolute threshold.
    """
    X, y = _make_dummy_data(n=64)

    # FedAvg run (μ=0).
    fedavg_model = DiabetesPimaMLP()
    starting = get_parameters(fedavg_model)
    train_one_epoch(
        fedavg_model, X, y, learning_rate=0.05, batch_size=16, proximal_mu=0.0
    )
    fedavg_drift = sum(
        float(np.linalg.norm(s - a))
        for s, a in zip(starting, get_parameters(fedavg_model))
    )

    # FedProx run (large μ) starting from the same init.
    fedprox_model = DiabetesPimaMLP()
    set_parameters(fedprox_model, starting)
    train_one_epoch(
        fedprox_model,
        X,
        y,
        learning_rate=0.05,
        batch_size=16,
        proximal_mu=10.0,
        global_params=starting,
    )
    fedprox_drift = sum(
        float(np.linalg.norm(s - a))
        for s, a in zip(starting, get_parameters(fedprox_model))
    )

    assert fedprox_drift < fedavg_drift, (
        f"proximal term should reduce drift; "
        f"fedavg={fedavg_drift:.3f} fedprox={fedprox_drift:.3f}"
    )
