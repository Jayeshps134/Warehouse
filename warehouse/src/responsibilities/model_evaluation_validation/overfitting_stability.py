"""T2: Overfitting and stability assessment for R7 candidate models.

For each R7 candidate model (streams regression; platform count regression),
compares training-set performance with validation (out-of-fold) performance
under the shared repeated K-fold CV protocol, quantifies the train-vs-validation
gap per model/metric/fold, measures variability of validation metrics across
folds/resamples, and (where sample size permits) runs a learning-curve analysis
of train vs validation metric values across increasing training-set fractions.

Models are refit inside each training fold using the R7 predictor set and
hyperparameters (reusing baseline_comparison helpers); no leakage of test folds.

Outputs (side effects):
  output/runs/<run_id>/findings/<resp>_<task>.json
  output/runs/<run_id>/evidence/<resp>_<task>/train_validation_gap.csv
  output/runs/<run_id>/evidence/<resp>_<task>/stability_plot.png
"""
from __future__ import annotations

import json
import os
from typing import Dict, List

import numpy as np
import pandas as pd

from src.responsibilities.model_evaluation_validation.baseline_comparison import (
    _dedupe_frame_columns,
    _make_model,
)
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

# Metrics where a higher value is better (used for gap direction interpretation).
HIGHER_BETTER = {"r2", "accuracy", "precision", "recall", "f1", "auc"}

# Learning-curve training-set fractions (of the training fold).
LC_FRACTIONS = [0.25, 0.5, 0.75, 1.0]
# Minimum rows required to attempt a learning curve.
LC_MIN_ROWS = 60


def _inverse_transform(pred_fit, transform: str):
    if transform == "log1p":
        return np.expm1(pred_fit)
    return pred_fit


def compute_train_validation_gap(train_values: List[float],
                                 validation_values: List[float]) -> Dict[str, float]:
    """Compute train-minus-validation gap statistics from paired fold values.

    ``train_values`` and ``validation_values`` are aligned per fold. Returns
    mean/std/min/max of the per-fold gap (train - validation) plus the mean
    train and validation values.
    """
    tr = np.asarray(train_values, dtype=float)
    va = np.asarray(validation_values, dtype=float)
    n = min(len(tr), len(va))
    tr, va = tr[:n], va[:n]
    mask = ~(np.isnan(tr) | np.isnan(va))
    tr, va = tr[mask], va[mask]
    if tr.size == 0:
        return {
            "mean_train": float("nan"), "mean_validation": float("nan"),
            "gap_mean": float("nan"), "gap_std": float("nan"),
            "gap_min": float("nan"), "gap_max": float("nan"),
            "gap_range": float("nan"), "n_folds": 0,
        }
    gaps = tr - va
    return {
        "mean_train": float(np.mean(tr)),
        "mean_validation": float(np.mean(va)),
        "gap_mean": float(np.mean(gaps)),
        "gap_std": float(np.std(gaps, ddof=1)) if gaps.size > 1 else 0.0,
        "gap_min": float(np.min(gaps)),
        "gap_max": float(np.max(gaps)),
        "gap_range": float(np.max(gaps) - np.min(gaps)),
        "n_folds": int(gaps.size),
    }


def run_repeated_cv_stability(spec: Dict, frame: pd.DataFrame) -> List[Dict]:
    """Run repeated CV for each R7 candidate model, recording train and
    validation metric values plus the train-minus-validation gap per fold.

    Returns a list of per-fold records with keys: model, metric, fold, repeat,
    split ('train'|'validation'), value, gap, outcome, outcome_type.
    """
    outcome = spec["outcome"]
    outcome_type = spec["outcome_type"]
    predictors = spec["predictors"]
    transform = spec.get("transform", "none")
    metrics = metrics_for_outcome_type(outcome_type)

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
        y_tr_raw = y_raw[tr]
        y_te_raw = y_raw[te]

        for model in spec["models"]:
            model_id = model["model_id"]
            try:
                pipe = _make_model(model_id, model.get("model_family"),
                                   model.get("hyperparameters", {}), X_all.iloc[tr])
                pipe.fit(X_all.iloc[tr], y_tr)
                pred_tr_fit = pipe.predict(X_all.iloc[tr])
                pred_te_fit = pipe.predict(X_all.iloc[te])
                pred_tr = _inverse_transform(pred_tr_fit, transform)
                pred_te = _inverse_transform(pred_te_fit, transform)
                m_tr = compute_metrics(outcome_type, y_tr_raw, pred_tr)
                m_te = compute_metrics(outcome_type, y_te_raw, pred_te)
                for metric in metrics:
                    tr_val = m_tr[metric]
                    va_val = m_te[metric]
                    gap = float(tr_val - va_val) if not (
                        isinstance(tr_val, float) and np.isnan(tr_val)
                    ) and not (isinstance(va_val, float) and np.isnan(va_val)) else float("nan")
                    records.append({
                        "model": model_id, "metric": metric, "fold": fold_id,
                        "repeat": repeat_index, "split": "train",
                        "value": tr_val, "gap": gap,
                        "outcome": outcome, "outcome_type": outcome_type,
                    })
                    records.append({
                        "model": model_id, "metric": metric, "fold": fold_id,
                        "repeat": repeat_index, "split": "validation",
                        "value": va_val, "gap": gap,
                        "outcome": outcome, "outcome_type": outcome_type,
                    })
            except Exception as e:  # pragma: no cover
                for metric in metrics:
                    for split in ("train", "validation"):
                        records.append({
                            "model": model_id, "metric": metric, "fold": fold_id,
                            "repeat": repeat_index, "split": split,
                            "value": float("nan"), "gap": float("nan"),
                            "outcome": outcome, "outcome_type": outcome_type,
                            "error": str(e),
                        })
    return records


def compute_learning_curve_gap(spec: Dict, frame: pd.DataFrame) -> Dict:
    """Learning-curve train vs validation metric values across increasing
    training-set fractions, using the first repeat's folds.

    For each candidate model and metric, fits on subsamples of each training
    fold and records train/validation metric values. Returns a dict with
    ``feasible`` flag, per-model/per-metric/fraction results, and a limitation
    note when not feasible.
    """
    outcome = spec["outcome"]
    outcome_type = spec["outcome_type"]
    predictors = spec["predictors"]
    transform = spec.get("transform", "none")
    metrics = metrics_for_outcome_type(outcome_type)

    df = _dedupe_frame_columns(frame).dropna(subset=[outcome]).reset_index(drop=True)
    n_rows = len(df)
    if n_rows < LC_MIN_ROWS:
        return {
            "feasible": False,
            "reason": f"Sample size {n_rows} below learning-curve minimum {LC_MIN_ROWS}.",
            "results": [],
        }

    X_all = df[predictors].copy()
    y_raw = df[outcome].astype(float).to_numpy()
    if transform == "log1p":
        y_fit = np.log1p(y_raw)
    else:
        y_fit = y_raw

    rng = np.random.RandomState(RANDOM_STATE)
    results: List[Dict] = []

    # Use the first repeat's folds only (n_splits folds) to bound cost.
    fold_splits = []
    for repeat_index, fold_index, tr, te in iter_repeated_cv_splits(n_rows):
        if repeat_index != 0:
            break
        fold_splits.append((fold_index, tr, te))

    for model in spec["models"]:
        model_id = model["model_id"]
        for frac in LC_FRACTIONS:
            tr_vals: Dict[str, List[float]] = {m: [] for m in metrics}
            va_vals: Dict[str, List[float]] = {m: [] for m in metrics}
            for fold_index, tr, te in fold_splits:
                n_sub = max(2, int(round(len(tr) * frac)))
                if n_sub >= len(tr):
                    sub_idx = tr
                else:
                    sub_idx = rng.choice(tr, size=n_sub, replace=False)
                try:
                    pipe = _make_model(model_id, model.get("model_family"),
                                       model.get("hyperparameters", {}), X_all.iloc[sub_idx])
                    pipe.fit(X_all.iloc[sub_idx], y_fit[sub_idx])
                    pred_tr = _inverse_transform(pipe.predict(X_all.iloc[sub_idx]), transform)
                    pred_te = _inverse_transform(pipe.predict(X_all.iloc[te]), transform)
                    m_tr = compute_metrics(outcome_type, y_raw[sub_idx], pred_tr)
                    m_te = compute_metrics(outcome_type, y_raw[te], pred_te)
                    for metric in metrics:
                        tr_vals[metric].append(m_tr[metric])
                        va_vals[metric].append(m_te[metric])
                except Exception as e:  # pragma: no cover
                    for metric in metrics:
                        tr_vals[metric].append(float("nan"))
                        va_vals[metric].append(float("nan"))
            for metric in metrics:
                gap_stats = compute_train_validation_gap(tr_vals[metric], va_vals[metric])
                results.append({
                    "model": model_id, "metric": metric,
                    "train_fraction": frac,
                    "mean_train": gap_stats["mean_train"],
                    "mean_validation": gap_stats["mean_validation"],
                    "gap_mean": gap_stats["gap_mean"],
                    "n_folds": gap_stats["n_folds"],
                })

    return {"feasible": True, "reason": None, "results": results}


def summarize_overfitting_and_stability(records: List[Dict],
                                        learning_curves: List[Dict]) -> Dict:
    """Aggregate per-fold train/validation values into per-model/per-metric
    gap and variability summaries, plus a stability conclusion.

    ``records`` are the per-fold records from run_repeated_cv_stability.
    ``learning_curves`` is a list of {outcome, feasible, reason, results}.
    """
    # Group values by (model, metric, split).
    grouped: Dict[str, Dict[str, Dict[str, List[float]]]] = {}
    for r in records:
        grouped.setdefault(r["model"], {}).setdefault(r["metric"], {}).setdefault(
            r["split"], []).append(r["value"])

    summary: Dict[str, Dict[str, Dict]] = {}
    for model, metrics in grouped.items():
        summary[model] = {}
        for metric, splits in metrics.items():
            tr_vals = splits.get("train", [])
            va_vals = splits.get("validation", [])
            gap_stats = compute_train_validation_gap(tr_vals, va_vals)
            va_summary = summarize_fold_values(va_vals)
            tr_summary = summarize_fold_values(tr_vals)
            summary[model][metric] = {
                "train": tr_summary,
                "validation": va_summary,
                "gap": gap_stats,
                "validation_range": (
                    float(va_summary["max"] - va_summary["min"])
                    if va_summary["n_folds"] > 0 else float("nan")
                ),
            }

    # Stability conclusion per model/metric.
    conclusions: List[Dict] = []
    for model, metrics in summary.items():
        for metric, s in metrics.items():
            gap_mean = s["gap"]["gap_mean"]
            va_std = s["validation"]["std"]
            va_mean = s["validation"]["mean"]
            higher_better = metric in HIGHER_BETTER
            # Overfitting signal: train better than validation by a meaningful margin.
            if np.isnan(gap_mean):
                overfit_flag = None
            elif higher_better:
                overfit_flag = bool(gap_mean > 0.05 * max(abs(va_mean), 1e-9))
            else:
                overfit_flag = bool(gap_mean < -0.05 * max(abs(va_mean), 1e-9))
            # Instability signal: validation std large relative to mean.
            if np.isnan(va_std) or np.isnan(va_mean) or abs(va_mean) < 1e-9:
                unstable_flag = None
            else:
                unstable_flag = bool(va_std > 0.25 * abs(va_mean))
            conclusions.append({
                "model": model, "metric": metric,
                "gap_mean": gap_mean,
                "validation_std": va_std,
                "validation_range": s["validation_range"],
                "overfitting_signal": overfit_flag,
                "instability_signal": unstable_flag,
            })

    return {
        "per_model_metric": summary,
        "conclusions": conclusions,
        "learning_curves": learning_curves,
    }


def _plot_stability(records: List[Dict], metrics: List[str], path: str) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    df = pd.DataFrame(records)
    models = sorted(df["model"].unique().tolist())
    n_metrics = len(metrics)
    fig, axes = plt.subplots(1, n_metrics, figsize=(4.5 * n_metrics, 5), squeeze=False)
    for ax, metric in zip(axes[0], metrics):
        sub = df[df["metric"] == metric]
        positions = []
        data = []
        labels = []
        pos = 1
        for m in models:
            for split in ("train", "validation"):
                vals = sub[(sub["model"] == m) & (sub["split"] == split)]["value"].dropna().to_numpy()
                data.append(vals)
                positions.append(pos)
                labels.append(f"{m}\n{split[:4]}")
                pos += 1
            pos += 0.5
        try:
            ax.boxplot(data, positions=positions, widths=0.7, showfliers=False)
        except TypeError:
            ax.boxplot(data, positions=positions, widths=0.7, showfliers=False)
        ax.set_xticks(positions)
        ax.set_xticklabels(labels, rotation=90, fontsize=6)
        ax.set_title(metric)
        ax.set_ylabel(metric)
    fig.suptitle("Train vs validation metric distributions across CV folds")
    fig.tight_layout()
    fig.savefig(path, dpi=120)
    plt.close(fig)


def run_overfitting_stability(run_id: str, responsibility_id: str, task_id: str) -> Dict:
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
            "limitations": ["Cannot assess overfitting/stability without R7 artifacts."],
        }
        findings_path = os.path.join(findings_dir, f"{responsibility_id}_{task_id}.json")
        with open(findings_path, "w") as f:
            json.dump(finding, f, indent=2)
        return {"findings_path": findings_path, "status": "blocked", "errors": errors,
                "evidence_artifacts": []}

    frame = load_analysis_frame()

    all_records: List[Dict] = []
    per_outcome: List[Dict] = []
    learning_curves: List[Dict] = []

    for spec in specs:
        recs = run_repeated_cv_stability(spec, frame)
        all_records.extend(recs)
        lc = compute_learning_curve_gap(spec, frame)
        lc["outcome"] = spec["outcome"]
        learning_curves.append(lc)
        if not lc["feasible"]:
            limitations.append(
                f"Learning curve not feasible for outcome '{spec['outcome']}': {lc['reason']}"
            )
        summary = summarize_overfitting_and_stability(recs, [lc])
        metrics = metrics_for_outcome_type(spec["outcome_type"])
        per_outcome.append({
            "outcome": spec["outcome"],
            "outcome_type": spec["outcome_type"],
            "target_semantics": spec.get("target_semantics"),
            "transform": spec.get("transform"),
            "n_predictors": len(spec["predictors"]),
            "candidate_models": [m["model_id"] for m in spec["models"]],
            "metrics": metrics,
            "summary": summary["per_model_metric"],
            "conclusions": summary["conclusions"],
            "learning_curve": {"feasible": lc["feasible"], "reason": lc["reason"],
                               "results": lc["results"]},
        })

    # E01 CSV
    e01_path = os.path.join(evidence_dir, "train_validation_gap.csv")
    cols = ["model", "metric", "fold", "split", "value", "gap", "repeat", "outcome", "outcome_type"]
    df_out = pd.DataFrame(all_records)
    for c in cols:
        if c not in df_out.columns:
            df_out[c] = ""
    df_out = df_out.sort_values(["outcome", "model", "metric", "fold", "split"]).reset_index(drop=True)
    df_out[cols].to_csv(e01_path, index=False)

    # E02 plot
    e02_path = os.path.join(evidence_dir, "stability_plot.png")
    plot_ok = True
    try:
        first = per_outcome[0]
        first_recs = [r for r in all_records if r["outcome"] == first["outcome"]]
        _plot_stability(first_recs, first["metrics"], e02_path)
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
             "description": "Per-model, per-metric, per-fold train and validation values with computed gaps.",
             "columns": cols, "record_count": int(len(df_out)),
             "purpose": "Detailed supporting evidence for overfitting and stability assessment."},
            {"artifact_id": f"{responsibility_id}_{task_id}_E02", "path": e02_path, "format": "png",
             "description": "Plot of train-versus-validation metric distributions per model across folds.",
             "purpose": "Visual evidence supporting the stability conclusion."},
        ],
        "limitations": limitations + [
            "Models refit inside each CV training fold using R7 hyperparameters; R7 persisted artifacts are not re-scored on a single held-out set.",
            "Modest sample (~953 rows) limits precision of fold-level estimates.",
            "Learning curves use the first repeat's folds only to bound computational cost.",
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
