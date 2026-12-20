"""Metrics for the temperature models: regression errors plus hot-cell classification."""
import numpy as np
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score, roc_auc_score, precision_score, recall_score, f1_score


def regression_metrics(y, p):
    return {"mae": float(mean_absolute_error(y, p)), "rmse": float(np.sqrt(mean_squared_error(y, p))), "r2": float(r2_score(y, p))}


def hot_metrics(y_train, y_test, p_test, top=0.2):
    """'Hot' = the hottest fifth of cells, with the cut-off taken from training cells only.
    Precision, recall and F1 use the model's predicted value against the same cut-off. ROC-AUC uses the predicted value as a score."""
    cut = np.quantile(y_train, 1 - top)
    truth, flag = y_test > cut, p_test > cut
    if truth.all() or not truth.any():
        return {"precision": np.nan, "recall": np.nan, "f1": np.nan, "roc_auc": np.nan}
    return {"precision": float(precision_score(truth, flag, zero_division=0)), "recall": float(recall_score(truth, flag, zero_division=0)),
            "f1": float(f1_score(truth, flag, zero_division=0)), "roc_auc": float(roc_auc_score(truth, p_test))}
