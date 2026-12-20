import numpy as np
from urban_heat.models import evaluate as ev


def test_perfect_and_constant_predictions():
    y = np.arange(10.0)
    m = ev.regression_metrics(y, y)
    assert m["mae"] == 0 and m["rmse"] == 0 and m["r2"] == 1
    assert ev.regression_metrics(y, np.full(10, y.mean()))["r2"] == 0


def test_hot_metrics_perfect_and_cutoff_from_training_only():
    ytr = np.arange(100.0)                      # cut-off = 80th percentile = 79.2
    yte = np.array([10.0, 50.0, 90.0, 95.0])
    m = ev.hot_metrics(ytr, yte, yte)
    assert m["precision"] == m["recall"] == m["f1"] == m["roc_auc"] == 1
    m2 = ev.hot_metrics(ytr, yte, np.array([90.0, 10, 10, 10]))
    assert m2["recall"] == 0 and m2["precision"] == 0


def test_hot_metrics_nan_when_one_class():
    assert np.isnan(ev.hot_metrics(np.arange(10.0), np.array([1.0, 2.0]), np.array([1.0, 2.0]))["roc_auc"])
