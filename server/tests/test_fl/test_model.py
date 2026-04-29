"""SeverityMLP unit tests — shape, parameter exchange, FedAvg aggregation."""

import numpy as np
import torch

from app.fl.features import FEATURE_DIM
from app.fl.model import (
    NUM_CLASSES,
    SeverityMLP,
    average_parameters,
    evaluate,
    get_parameters,
    set_parameters,
    train_one_epoch,
)


def test_forward_shape():
    model = SeverityMLP()
    x = torch.zeros(5, FEATURE_DIM)
    out = model(x)
    assert out.shape == (5, NUM_CLASSES)


def test_normalisation_buffers_excluded_from_params():
    model = SeverityMLP()
    params = get_parameters(model)
    # Buffers (feat_mean, feat_scale) must not appear in trainable params
    # because we don't want them in FedAvg aggregation.
    assert all(p.shape != (FEATURE_DIM,) or p.size != FEATURE_DIM for p in params)


def test_set_and_get_round_trip():
    a = SeverityMLP()
    b = SeverityMLP()
    pa = get_parameters(a)
    set_parameters(b, pa)
    pb = get_parameters(b)
    for x, y in zip(pa, pb):
        assert np.allclose(x, y)


def test_average_parameters_is_weighted_mean():
    a = SeverityMLP()
    b = SeverityMLP()
    pa = get_parameters(a)
    pb = get_parameters(b)
    avg = average_parameters([(pa, 1), (pb, 3)])
    for x, y, m in zip(pa, pb, avg):
        expected = (1 * x + 3 * y) / 4
        assert np.allclose(m, expected, atol=1e-6)


def test_train_reduces_loss_on_separable_data():
    """Synthetic two-class data linearly separable on age — loss should drop."""
    rng = np.random.RandomState(0)
    n = 200
    X = rng.normal(0, 1, size=(n, FEATURE_DIM)).astype(np.float32)
    # Class is determined by feature 0 (age_years) crossing 50.
    X[:, 0] = rng.uniform(20, 80, size=n)
    y = (X[:, 0] > 50).astype(np.int64)

    model = SeverityMLP()
    initial = evaluate(model, X, y)
    for _ in range(5):
        train_one_epoch(model, X, y, learning_rate=1e-2, batch_size=32)
    final = evaluate(model, X, y)
    assert final["loss"] < initial["loss"]
    assert final["accuracy"] > initial["accuracy"]
