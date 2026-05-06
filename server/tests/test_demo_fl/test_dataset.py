"""Tests for the Pima dataset loader and non-IID partitioner."""

import numpy as np
import pytest

from app.fl.diabetes_dataset import (
    DEFAULT_NUM_CLIENTS,
    FEATURE_NAMES,
    ZERO_AS_MISSING_COLS,
    build_demo_dataset,
    load_pima_csv,
    summarise_partitions,
)


def test_csv_loads_with_expected_shape():
    X, y = load_pima_csv()
    assert X.shape == (768, len(FEATURE_NAMES))
    assert y.shape == (768,)
    assert set(np.unique(y).tolist()) == {0, 1}


def test_demo_dataset_is_deterministic():
    a = build_demo_dataset()
    b = build_demo_dataset()
    np.testing.assert_array_equal(a.X_train_full, b.X_train_full)
    np.testing.assert_array_equal(a.y_test, b.y_test)
    np.testing.assert_allclose(a.feat_mean, b.feat_mean)


def test_partition_count_and_disjoint_age_ranges():
    ds = build_demo_dataset()
    assert len(ds.partitions) == DEFAULT_NUM_CLIENTS
    # Tertiles must be ordered low → high.
    age_maxes = [p.age_max for p in ds.partitions]
    age_mins = [p.age_min for p in ds.partitions]
    assert age_maxes[0] <= age_mins[1]
    assert age_maxes[1] <= age_mins[2]


def test_partition_sizes_are_balanced():
    ds = build_demo_dataset()
    sizes = [len(p.y_train) + len(p.y_val) for p in ds.partitions]
    # Each tertile should hold roughly a third of the post-split training
    # set. Allow ±20% slack for ties at the boundary.
    expected = sum(sizes) / len(sizes)
    for s in sizes:
        assert 0.6 * expected <= s <= 1.4 * expected


def test_zero_imputation_eliminates_zeros_in_protected_columns():
    ds = build_demo_dataset()
    for col in ZERO_AS_MISSING_COLS:
        idx = FEATURE_NAMES.index(col)
        # Pima `Pregnancies` and `Age` may legitimately have 0s but those
        # aren't in ZERO_AS_MISSING_COLS. The protected columns must have
        # no zero values left in the imputed training set.
        assert (ds.X_train_full[:, idx] == 0).sum() == 0
        assert (ds.X_test[:, idx] == 0).sum() == 0


def test_global_normalisation_stats_have_correct_shape():
    ds = build_demo_dataset()
    assert ds.feat_mean.shape == (len(FEATURE_NAMES),)
    assert ds.feat_std.shape == (len(FEATURE_NAMES),)
    # No NaN, no inf.
    assert np.all(np.isfinite(ds.feat_mean))
    assert np.all(np.isfinite(ds.feat_std))
    # Std is positive everywhere.
    assert np.all(ds.feat_std > 0)


def test_summarise_partitions_returns_one_row_per_client():
    ds = build_demo_dataset()
    rows = summarise_partitions(ds)
    assert len(rows) == DEFAULT_NUM_CLIENTS
    for row in rows:
        assert {
            "client_id",
            "label",
            "n_total",
            "n_positive",
            "positive_rate",
            "age_min",
            "age_max",
            "glucose_mean",
        } <= set(row)
        assert 0.0 <= row["positive_rate"] <= 1.0


def test_test_split_preserves_positive_rate_within_tolerance():
    ds = build_demo_dataset()
    full_rate = ds.positive_rate
    test_rate = float(np.mean(ds.y_test))
    # Stratified split should land within ±5pp of the full-dataset rate.
    assert abs(full_rate - test_rate) < 0.05


def test_unknown_csv_path_raises_clear_error():
    with pytest.raises(FileNotFoundError):
        load_pima_csv("/tmp/this-file-does-not-exist.csv")
