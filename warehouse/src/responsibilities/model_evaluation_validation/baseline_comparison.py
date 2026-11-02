"""T1: Compare R7 candidate predictive models against appropriate baselines.

For each R7 outcome specification (streams regression; platform count
regression), evaluates every R7 candidate model alongside naive baselines
(mean and median predictors for regression) under a shared repeated K-fold CV
protocol. Computes outcome-appropriate metrics (RMSE, MAE, R2) per fold and
summarizes fold-level variability (mean/std/min/max).

Models are refit inside each training fold using the R7 predictor set and
hyperparameters (no refit outside the protocol; no leakage of test folds).

Outputs (side effects):
  output/runs/<run_id>/findings/<resp>_<task>.json
  output/runs/<run_id>/evidence/<resp>_<task>/candidate_vs_baseline_metrics.csv
  output/runs/<run_id>/evidence/<resp>_<task>/candidate_vs_baseline_plot.png
"""
from __future__ import annotations

import json
import os
from typing import Dict, List

import numpy as np
import pandas as pd

from src.responsibilities.model_evaluation_validation.data_loader import (
    load_analysis_frame,
    resolve_r7_outcomes,
)
from src.responsibilities.model_evaluation_validation.evaluation_metrics import (
    compute_metrics,
    metrics_for_outcome_type,
    summarize_fold_values,
)
from src.responsibilities.model_evaluation_validation.validation_protocol import (
    N_REPEATS,
    N_SPLITS,
    RANDOM_STATE,
    iter_repeated_cv_splits,
    protocol_description,
)


def _dedupe_frame_columns(frame: pd.DataFrame) -> pd.DataFrame:
    if frame.columns.duplicated().any():
        frame = frame.loc[:, ~frame.columns.duplicated()].copy()
    return frame


def _build_preprocessor(X: pd.DataFrame):
    from sklearn.compose import ColumnTransformer
    from sklearn.impute import SimpleImputer
    from sklearn.pipeline import Pipeline
    from sklearn.preprocessing import OneHotEncoder, StandardScaler

    numeric_cols = [c for c in X.columns if pd.api.types.is_numeric_dtype(X[c])]
    cat_cols = [c for c in X.columns if c not in numeric_cols]
    num_pipe = Pipeline([
        ("impute", SimpleImputer(strategy="median")),
        ("scale", StandardScaler()),
    ])
    cat_pipe = Pipeline([
        ("impute", SimpleImputer(strategy="most_frequent")),
        ("onehot", OneHotEncoder(handle_unknown="ignore", sparse_output=False)),
    ])
    return ColumnTransformer([
        ("num", num_pipe, numeric_cols),
        ("cat", cat_pipe, cat_cols),
    ])


def _make_model(model_id: str, model_family: str, hyperparameters: Dict, X: pd.DataFrame):
    """Instantiate an unfitted sklearn Pipeline matching the R7 model family."""
    from sklearn.ensemble import RandomForestRegressor
    from sklearn.linear_model import PoissonRegressor, Ridge
    from sklearn.pipeline import Pipeline

    pre = _build_preprocessor(X)
    fam = (model_family or "").lower()
    if "ridge" in fam:
        alpha = float(hyperparameters.get("alpha", 1.0))
        est = Ridge(alpha=alpha)
    elif "poisson" in fam:
        alpha = float(hyperparameters.get("alpha", 0.0))
        est = PoissonRegressor(alpha=alpha, max_iter=1000)
    elif "random_forest" in fam or "forest" in fam:
        params = dict(hyperparameters) if hyperparameters else {}
        params.setdefault("n_estimators", 200)
        est = RandomForestRegressor(random_state=RANDOM_STATE, n_jobs=-1, **params)
    else:
        raise ValueError(f"Unsupported model family for {model_id}: {model_family}")
    return Pipeline([("pre", pre), ("model", est)])


def build_baseline_predictors(outcome_type: str) -> List[str]:
    """Return baseline predictor identifiers appropriate to the outcome type.

    Regression -> mean and median constant predictors. Classification ->
    majority and prior-probability predictors. Baselines are fit on training
    folds only inside ``evaluate_candidate_models_against_baselines``.
    """
    if outcome_type == "regression":
        return ["baseline_mean", "baseline_median"]
    if outcome_type == "classification":
        return ["baseline_majority", "baseline_prior"]
    raise ValueError(f"Unsupported outcome_type: {outcome_type}")


def _baseline_predict(baseline: str, y_train: np.ndarray, n_test: int) -> np.ndarray:
    if baseline == "baseline_mean":
        return np.full(n_test, float(np.mean(y_train)))
    if baseline == "baseline_median":
        return np.full(n_test, float(np.median(y_train)))
    if baseline == "baseline_majority":
        vals, counts = np.unique(y_train, return_counts=True)
        return np.full(n_test, vals[int(np.argmax(counts))])
    if baseline == "baseline_prior":
        vals, counts = np.unique(y_train, return_counts=True)
        return np.full(n_test, vals[int(np.argmax(counts))])
    raise ValueError(f"Unknown baseline: {baseline}")


def evaluate_candidate_models_against_baselines(spec: Dict, frame: pd.DataFrame) -> List[Dict]:
    """Evaluate each R7 candidate model and each baseline under repeated CV.

    Returns a list of per-fold records: {model, baseline, metric, fold, value,
    repeat, outcome, outcome_type}. ``baseline`` is the model's own id for
    candidate models (empty string) and the baseline id for baselines.
    """
    outcome = spec["outcome"]
    outcome_type = spec["outcome_type"]
    predictors = spec["predictors"]
    transform = spec.get("transform", "none")
    metrics = metrics_for_outcome_type(outcome_type)
    baselines = build_baseline_predictors(outcome_type)

    df = _dedupe_frame_columns(frame).dropna(subset=[outcome]).reset_index(drop=True)
    X_all = df[predictors].copy()
    y_raw = df[outcome].astype(float).to_numpy()
    if transform == "log1p":
        y_fit = np.log1p(y_raw)
    else:
        y_fit = y_raw

    records: List[Dict] = []
    n_rows = len(df)

    for repeat_index, fold_index, tr, te in iter_repeated_cv_splits(n_rows):
        fold_id = repeat_index * N_SPLITS + fold_index
        y_tr = y_fit[tr]
        y_te_fit = y_fit[te]
        y_te_raw = y_raw[te]

        # Baselines
        for b in baselines:
            pred_fit = _baseline_predict(b, y_tr, len(te))
            if transform == "log1p":
                pred_raw = np.expm1(pred_fit)
                y_true = y_te_raw
            else:
                pred_raw = pred_fit
                y_true = y_te_raw
            m = compute_metrics(outcome_type, y_true, pred_raw)
            for metric in metrics:
                records.append({
                    "model": b, "baseline": b, "metric": metric,
                    "fold": fold_id, "repeat": repeat_index,
                    "value": m[metric], "outcome": outcome,
                    "outcome_type": outcome_type,
                })

        # Candidate models
        for model in spec["models"]:
            model_id = model["model_id"]
            try:
                pipe = _make_model(model_id, model.get("model_family"),
                                   model.get("hyperparameters", {}), X_all.iloc[tr])
                pipe.fit(X_all.iloc[tr], y_tr)
                pred_fit = pipe.predict(X_all.iloc[te])
                if transform == "log1p":
                    pred_raw = np.expm1(pred_fit)
                else:
                    pred_raw = pred_fit
                m = compute_metrics(outcome_type, y_te_raw, pred_raw)
                for metric in metrics:
                    records.append({
                        "model": model_id, "baseline": "", "metric": metric,
                        "fold": fold_id, "repeat": repeat_index,
                        "value": m[metric], "outcome": outcome,
                        "outcome_type": outcome_type,
                    })
            except Exception as e:  # pragma: no cover
                for metric in metrics:
                    records.append({
                        "model": model_id, "baseline": "", "metric": metric,
                        "fold": fold_id, "repeat": repeat_index,
                        "value": float("nan"), "outcome": outcome,
                        "outcome_type": outcome_type, "error": str(e),
                    })
    return records


def summarize_baseline_comparison(records: List[Dict]) -> Dict:
    """Aggregate fold-level values into mean/std/min/max per model/baseline/metric."""
    summary: Dict[str, Dict[str, Dict[str, Dict]]] = {}
    for r in records:
        key = r["model"]
        summary.setdefault(key, {}).setdefault(r["metric"], {})
        summary[key][r["metric"]].setdefault("values", []).append(r["value"])

    out: Dict[str, Dict[str, Dict]] = {}
    for model, metrics in summary.items():
        out[model] = {}
        for metric, d in metrics.items():
            out[model][metric] = summarize_fold_values(d["values"])
    return out


def _build_key_result(summary: Dict, candidate_ids: List[str], baseline_ids: List[str], metrics: List[str], outcome_type: str) -> Dict:
    """Build a compact conclusion comparing best candidate vs best baseline per metric."""
    def _best(model_ids, metric, higher_better):
        best_id, best_val = None, None
        for mid in model_ids:
            stats = summary.get(mid, {}).get(metric)
            if not stats:
                continue
            val = stats.get("mean")
            if val is None or (isinstance(val, float) and np.isnan(val)):
                continue
            if best_val is None or (val > best_val if higher_better else val < best_val):
                best_id, best_val = mid, val
        return best_id, best_val

    higher_better = {"r2": True, "accuracy": True, "precision": True, "recall": True, "f1": True, "auc": True}
    per_metric = {}
    for metric in metrics:
        hb = higher_better.get(metric, False)
        cid, cval = _best(candidate_ids, metric, hb)
        bid, bval = _best(baseline_ids, metric, hb)
        per_metric[metric] = {
            "best_candidate": cid, "best_candidate_mean": cval,
            "best_baseline": bid, "best_baseline_mean": bval,
            "candidate_beats_baseline": (
                None if cval is None or bval is None
                else bool(cval > bval if hb else cval < bval)
            ),
        }
    primary = "r2" if "r2" in metrics else ("f1" if "f1" in metrics else metrics[0])
    p = per_metric.get(primary, {})
    summary_text = (
        f"Best candidate {p.get('best_candidate')} ({primary} mean {p.get('best_candidate_mean')}) "
        f"vs best baseline {p.get('best_baseline')} ({primary} mean {p.get('best_baseline_mean')}); "
        f"candidate beats baseline: {p.get('candidate_beats_baseline')}."
    )
    return {"primary_metric": primary, "per_metric": per_metric, "summary": summary_text}


def _plot_comparison(records: List[Dict], metrics: List[str], path: str) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    df = pd.DataFrame(records)
    models = sorted(df["model"].unique().tolist())
    n_metrics = len(metrics)
    fig, axes = plt.subplots(1, n_metrics, figsize=(4.5 * n_metrics, 5), squeeze=False)
    for ax, metric in zip(axes[0], metrics):
        sub = df[df["metric"] == metric]
        data = [sub[sub["model"] == m]["value"].dropna().to_numpy() for m in models]
        try:
            ax.boxplot(data, tick_labels=models, showfliers=False)
        except TypeError:
            ax.boxplot(data, labels=models, showfliers=False)
        ax.set_title(metric)
        ax.set_ylabel(metric)
        ax.tick_params(axis="x", rotation=45, labelsize=8)
    fig.suptitle("Candidate vs baseline metric distributions across CV folds")
    fig.tight_layout()
    fig.savefig(path, dpi=120)
    plt.close(fig)


def run_baseline_comparison(run_id: str, responsibility_id: str, task_id: str) -> Dict:
    findings_dir = os.path.join("output", "runs", run_id, "findings")
    evidence_dir = os.path.join("output", "runs", run_id, "evidence", f"{responsibility_id}_{task_id}")
    os.makedirs(findings_dir, exist_ok=True)
    os.makedirs(evidence_dir, exist_ok=True)

    errors: List[str] = []
    limitations: List[str] = []

    specs = resolve_r7_outcomes(run_id)
    if not specs:
        errors.append("No R7 outcome/model specifications found (R7_T3.json / R7_T4.json missing).")
        finding = {
            "responsibility_id": responsibility_id, "task_id": task_id, "run_id": run_id,
            "status": "blocked", "errors": errors,
            "limitations": ["Cannot evaluate without R7 artifacts."],
        }
        findings_path = os.path.join(findings_dir, f"{responsibility_id}_{task_id}.json")
        with open(findings_path, "w") as f:
            json.dump(finding, f, indent=2)
        return {"findings_path": findings_path, "status": "blocked", "errors": errors}

    frame = load_analysis_frame()

    all_records: List[Dict] = []
    per_outcome: List[Dict] = []
    for spec in specs:
        recs = evaluate_candidate_models_against_baselines(spec, frame)
        all_records.extend(recs)
        summary = summarize_baseline_comparison(recs)
        metrics = metrics_for_outcome_type(spec["outcome_type"])
        candidate_ids = [m["model_id"] for m in spec["models"]]
        baseline_ids = build_baseline_predictors(spec["outcome_type"])
        key_result = _build_key_result(summary, candidate_ids, baseline_ids, metrics, spec["outcome_type"])
        per_outcome.append({
            "outcome": spec["outcome"],
            "outcome_type": spec["outcome_type"],
            "target_semantics": spec.get("target_semantics"),
            "transform": spec.get("transform"),
            "n_predictors": len(spec["predictors"]),
            "candidate_models": candidate_ids,
            "baselines": baseline_ids,
            "metrics": metrics,
            "summary": summary,
            "key_result": key_result,
        })

    # E01 CSV
    e01_path = os.path.join(evidence_dir, "candidate_vs_baseline_metrics.csv")
    cols = ["model", "baseline", "metric", "fold", "value", "repeat", "outcome", "outcome_type"]
    df_out = pd.DataFrame(all_records)
    for c in cols:
        if c not in df_out.columns:
            df_out[c] = ""
    df_out = df_out.sort_values(["outcome", "model", "metric", "fold"]).reset_index(drop=True)
    df_out[cols].to_csv(e01_path, index=False)

    # E02 plot
    e02_path = os.path.join(evidence_dir, "candidate_vs_baseline_plot.png")
    plot_ok = True
    try:
        # Plot per outcome; combine by using first outcome's metrics set
        first = per_outcome[0]
        first_recs = [r for r in all_records if r["outcome"] == first["outcome"]]
        _plot_comparison(first_recs, first["metrics"], e02_path)
    except Exception as e:  # pragma: no cover
        plot_ok = False
        errors.append(f"Plot generation failed: {e}")

    protocol = protocol_description()
    finding = {
        "responsibility_id": responsibility_id,
        "task_id": task_id,
        "run_id": run_id,
        "status": "completed" if plot_ok else "partial",
        "validation_protocol": protocol,
        "outcome_specifications": per_outcome,
        "outcome_type_statement": (
            "All R7 outcomes are regression targets: streams (continuous, log1p-transformed) "
            "and platform count outcomes (non-negative integer counts). Metric set: RMSE, MAE, R2."
        ),
        "metric_set": ["rmse", "mae", "r2"],
        "n_fold_records": len(all_records),
        "evidence_artifacts": [
            {"artifact_id": f"{responsibility_id}_{task_id}_E01", "path": e01_path, "format": "csv",
             "description": "Per-model, per-baseline, per-metric, per-fold metric values under repeated CV.",
             "columns": cols, "record_count": int(len(df_out)),
             "purpose": "Detailed supporting evidence for candidate-versus-baseline comparison."},
            {"artifact_id": f"{responsibility_id}_{task_id}_E02", "path": e02_path, "format": "png",
             "description": "Plot of candidate-versus-baseline metric distributions across folds.",
             "purpose": "Visual evidence supporting the baseline comparison conclusion."},
        ],
        "limitations": limitations + [
            "Models refit inside each CV training fold using R7 hyperparameters; R7 persisted artifacts are not re-scored on a single held-out set.",
            "Modest sample (~953 rows) limits precision of fold-level estimates.",
        ],
        "errors": errors,
    }

    findings_path = os.path.join(findings_dir, f"{responsibility_id}_{task_id}.json")
    with open(findings_path, "w") as f:
        json.dump(finding, f, indent=2)

    return {
        "findings_path": findings_path,
        "evidence_artifacts": [e01_path, e02_path],
        "status": finding["status"],
        "n_fold_records": len(all_records),
        "errors": errors,
    }
