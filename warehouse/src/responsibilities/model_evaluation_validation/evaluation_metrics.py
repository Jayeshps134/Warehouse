"""Outcome-appropriate metric computation plus fold-level variability summaries.

For regression outcomes: RMSE, MAE, R2. For classification outcomes: accuracy,
precision, recall, F1, AUC. Provides per-fold metric computation and aggregation
of fold-level values into mean/std/min/max summaries.
"""
from __future__ import annotations

from typing import Dict, List

import numpy as np
from sklearn.metrics import (
    accuracy_score,
    f1_score,
    mean_absolute_error,
    mean_squared_error,
    precision_score,
    r2_score,
    recall_score,
    roc_auc_score,
)

REGRESSION_METRICS: List[str] = ["rmse", "mae", "r2"]
CLASSIFICATION_METRICS: List[str] = ["accuracy", "precision", "recall", "f1", "auc"]


def metrics_for_outcome_type(outcome_type: str) -> List[str]:
    if outcome_type == "regression":
        return list(REGRESSION_METRICS)
    if outcome_type == "classification":
        return list(CLASSIFICATION_METRICS)
    raise ValueError(f"Unsupported outcome_type: {outcome_type}")


def compute_regression_metrics(y_true, y_pred) -> Dict[str, float]:
    y_true = np.asarray(y_true, dtype=float)
    y_pred = np.asarray(y_pred, dtype=float)
    return {
        "rmse": float(np.sqrt(mean_squared_error(y_true, y_pred))),
        "mae": float(mean_absolute_error(y_true, y_pred)),
        "r2": float(r2_score(y_true, y_pred)) if len(y_true) > 1 else float("nan"),
    }


def compute_classification_metrics(y_true, y_pred, y_score=None) -> Dict[str, float]:
    y_true = np.asarray(y_true)
    y_pred = np.asarray(y_pred)
    out = {
        "accuracy": float(accuracy_score(y_true, y_pred)),
        "precision": float(precision_score(y_true, y_pred, average="weighted", zero_division=0)),
        "recall": float(recall_score(y_true, y_pred, average="weighted", zero_division=0)),
        "f1": float(f1_score(y_true, y_pred, average="weighted", zero_division=0)),
    }
    try:
        if y_score is not None and len(np.unique(y_true)) == 2:
            out["auc"] = float(roc_auc_score(y_true, y_score))
        else:
            out["auc"] = float("nan")
    except Exception:
        out["auc"] = float("nan")
    return out


def compute_metrics(outcome_type: str, y_true, y_pred, y_score=None) -> Dict[str, float]:
    if outcome_type == "regression":
        return compute_regression_metrics(y_true, y_pred)
    if outcome_type == "classification":
        return compute_classification_metrics(y_true, y_pred, y_score)
    raise ValueError(f"Unsupported outcome_type: {outcome_type}")


def summarize_fold_values(values: List[float]) -> Dict[str, float]:
    """Aggregate fold-level metric values into mean/std/min/max."""
    arr = np.asarray([v for v in values if v is not None and not (isinstance(v, float) and np.isnan(v))], dtype=float)
    if arr.size == 0:
        return {"mean": float("nan"), "std": float("nan"), "min": float("nan"), "max": float("nan"), "n_folds": 0}
    return {
        "mean": float(np.mean(arr)),
        "std": float(np.std(arr, ddof=1)) if arr.size > 1 else 0.0,
        "min": float(np.min(arr)),
        "max": float(np.max(arr)),
        "n_folds": int(arr.size),
    }
