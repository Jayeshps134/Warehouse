"""T3: Target-leakage feature audit, leakage-mitigating re-evaluation, and
random-vs-grouped split comparison for R7 candidate models.

For each R7 outcome specification this module:
  * audits every predictor used by any R7 model and assigns a leakage-risk
    classification (high/medium/low/none) with a rationale, explicitly flagging
    contemporaneous platform popularity/chart/playlist metrics as high risk when
    the outcome is streams or another popularity measure;
  * re-evaluates each candidate model under the shared repeated-CV protocol on
    the full R7 feature set and on a leakage-mitigated feature set (high-risk
    features removed);
  * compares standard random splits against group-aware splits by
    artist(s)_name and by track_name to expose group leakage from repeated
    artists/tracks;
  * summarizes the resulting performance deltas and conclusions.

Models are refit inside each training fold using the R7 model families and
hyperparameters (reusing baseline_comparison helpers); no refit outside the
protocol.

Outputs (side effects):
  output/runs/<run_id>/findings/<resp>_<task>.json
  output/runs/<run_id>/evidence/<resp>_<task>/leakage_feature_audit.csv
  output/runs/<run_id>/evidence/<resp>_<task>/leakage_sensitivity_metrics.csv
  output/runs/<run_id>/evidence/<resp>_<task>/leakage_sensitivity_plot.png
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
    N_SPLITS,
    iter_group_cv_splits,
    iter_repeated_cv_splits,
    protocol_description,
)

HIGHER_BETTER = {"r2", "accuracy", "precision", "recall", "f1", "auc"}

# Contemporaneous platform popularity / chart / playlist metrics that are direct
# components or proxies of Spotify streams (or another popularity measure).
PLATFORM_POPULARITY_FEATURES = [
    "in_spotify_playlists",
    "in_spotify_charts",
    "in_apple_playlists",
    "in_apple_charts",
    "in_deezer_playlists",
    "in_deezer_charts",
    "in_shazam_charts",
]

# Popularity-like outcome names for which platform metrics are high risk.
POPULARITY_OUTCOMES = {
    "streams", "in_spotify_playlists", "in_spotify_charts", "in_apple_playlists",
    "in_apple_charts", "in_deezer_playlists", "in_deezer_charts", "in_shazam_charts",
}


def _inverse_transform(pred_fit, transform: str):
    if transform == "log1p":
        return np.expm1(pred_fit)
    return pred_fit


def _classify_feature(feature: str, outcome: str) -> Dict[str, str]:
    """Assign a leakage-risk classification and rationale to a single feature."""
    is_popularity_outcome = outcome in POPULARITY_OUTCOMES
    if feature in PLATFORM_POPULARITY_FEATURES:
        if is_popularity_outcome:
            return {
                "leakage_risk": "high",
                "rationale": (
                    f"Contemporaneous platform popularity/chart/playlist metric '{feature}' is a "
                    f"direct component or proxy of the popularity outcome '{outcome}'; including it "
                    "leaks target information and inflates apparent performance."
                ),
            }
        return {
            "leakage_risk": "medium",
            "rationale": (
                f"Platform popularity metric '{feature}' is contemporaneous with the outcome "
                f"'{outcome}' and may correlate with it; retained but flagged for sensitivity."
            ),
        }
    if feature == outcome:
        return {
            "leakage_risk": "high",
            "rationale": f"Feature '{feature}' is the outcome itself; direct target leakage.",
        }
    if feature in ("artist_count", "artist_count_is_group"):
        return {
            "leakage_risk": "low",
            "rationale": (
                f"Artist-count metadata '{feature}' is a structural descriptor of the track's "
                "artist listing, not a contemporaneous popularity measure; low leakage risk."
            ),
        }
    if feature in ("release_age",):
        return {
            "leakage_risk": "low",
            "rationale": (
                "Release age is derived from release timing and the observation date; it is a "
                "temporal covariate, not a direct popularity measure, so low leakage risk."
            ),
        }
    if feature.startswith("released_") or feature in ("quarter", "season", "month_sin", "month_cos"):
        return {
            "leakage_risk": "none",
            "rationale": (
                f"Release-timing feature '{feature}' is known at release and independent of "
                "contemporaneous platform popularity; no target leakage."
            ),
        }
    return {
        "leakage_risk": "none",
        "rationale": (
            f"Audio/metadata feature '{feature}' is an intrinsic track attribute measured "
            "independently of platform popularity; no target leakage."
        ),
    }


def audit_target_leakage_features(specs: List[Dict]) -> List[Dict]:
    """Audit every feature used by any R7 model, one row per feature.

    Returns a list of {feature, leakage_risk, rationale, outcomes} records with
    deterministic ordering. When a feature is used by multiple outcomes, the
    highest-risk classification is retained.
    """
    risk_order = {"high": 3, "medium": 2, "low": 1, "none": 0}
    audit: Dict[str, Dict] = {}
    for spec in specs:
        outcome = spec["outcome"]
        for feature in spec["predictors"]:
            cls = _classify_feature(feature, outcome)
            if feature not in audit:
                audit[feature] = {
                    "feature": feature,
                    "leakage_risk": cls["leakage_risk"],
                    "rationale": cls["rationale"],
                    "outcomes": [outcome],
                }
            else:
                audit[feature]["outcomes"].append(outcome)
                if risk_order[cls["leakage_risk"]] > risk_order[audit[feature]["leakage_risk"]]:
                    audit[feature]["leakage_risk"] = cls["leakage_risk"]
                    audit[feature]["rationale"] = cls["rationale"]
    # Always audit the named contemporaneous platform popularity/chart/playlist
    # metrics, even when R7 excluded them from the predictor sets, so the finding
    # JSON explicitly classifies them and records their inclusion/exclusion.
    used_features = set(audit.keys())
    for feature in PLATFORM_POPULARITY_FEATURES:
        if feature in used_features:
            continue
        # Determine the highest-risk classification across the audited outcomes.
        best = None
        for spec in specs:
            cls = _classify_feature(feature, spec["outcome"])
            if best is None or risk_order[cls["leakage_risk"]] > risk_order[best["leakage_risk"]]:
                best = cls
        if best is None:
            best = _classify_feature(feature, "streams")
        audit[feature] = {
            "feature": feature,
            "leakage_risk": best["leakage_risk"],
            "rationale": (
                best["rationale"] + " This metric was NOT included in the R7 predictor "
                "sets (excluded by R7), so it does not enter the evaluated feature sets; "
                "it is audited here for completeness of the leakage-risk assessment."
            ),
            "outcomes": [],
            "in_r7_predictors": False,
        }
    rows = sorted(audit.values(), key=lambda r: r["feature"])
    for r in rows:
        r["outcomes"] = sorted(set(r["outcomes"]))
        r.setdefault("in_r7_predictors", True)
    return rows


def _evaluate_feature_set(spec: Dict, frame: pd.DataFrame, predictors: List[str],
                          split_strategy: str, feature_set: str,
                          groups=None) -> List[Dict]:
    """Evaluate each candidate model under a given split strategy and feature set.

    Returns per-fold records: {model, metric, split_strategy, feature_set, value,
    fold, outcome, outcome_type}.
    """
    outcome = spec["outcome"]
    outcome_type = spec["outcome_type"]
    transform = spec.get("transform", "none")
    metrics = metrics_for_outcome_type(outcome_type)

    df = _dedupe_frame_columns(frame).dropna(subset=[outcome]).reset_index(drop=True)
    X_all = df[predictors].copy()
    y_raw = df[outcome].astype(float).to_numpy()
    y_fit = np.log1p(y_raw) if transform == "log1p" else y_raw
    n_rows = len(df)

    if split_strategy == "random_cv":
        splits = [(ri * N_SPLITS + fi, tr, te) for ri, fi, tr, te in iter_repeated_cv_splits(n_rows)]
    else:
        splits = [(fi, tr, te) for fi, tr, te in iter_group_cv_splits(groups, n_splits=N_SPLITS)]

    records: List[Dict] = []
    for fold_id, tr, te in splits:
        y_tr = y_fit[tr]
        y_te_raw = y_raw[te]
        for model in spec["models"]:
            model_id = model["model_id"]
            try:
                pipe = _make_model(model_id, model.get("model_family"),
                                   model.get("hyperparameters", {}), X_all.iloc[tr])
                pipe.fit(X_all.iloc[tr], y_tr)
                pred = _inverse_transform(pipe.predict(X_all.iloc[te]), transform)
                m = compute_metrics(outcome_type, y_te_raw, pred)
                for metric in metrics:
                    records.append({
                        "model": model_id, "metric": metric,
                        "split_strategy": split_strategy, "feature_set": feature_set,
                        "value": m[metric], "fold": fold_id,
                        "outcome": outcome, "outcome_type": outcome_type,
                    })
            except Exception as e:  # pragma: no cover
                for metric in metrics:
                    records.append({
                        "model": model_id, "metric": metric,
                        "split_strategy": split_strategy, "feature_set": feature_set,
                        "value": float("nan"), "fold": fold_id,
                        "outcome": outcome, "outcome_type": outcome_type,
                        "error": str(e),
                    })
    return records


def reevaluate_without_leaky_features(spec: Dict, frame: pd.DataFrame,
                                      audit_rows: List[Dict]) -> Dict:
    """Evaluate each candidate model on the full R7 feature set and on a
    leakage-mitigated feature set (high-risk features removed) under random CV.

    Returns {records, feature_sets, removed_features}.
    """
    high_risk = {r["feature"] for r in audit_rows if r["leakage_risk"] == "high"}
    full = list(spec["predictors"])
    mitigated = [f for f in full if f not in high_risk]
    removed = [f for f in full if f in high_risk]

    records: List[Dict] = []
    records.extend(_evaluate_feature_set(spec, frame, full, "random_cv", "full"))
    if mitigated:
        records.extend(_evaluate_feature_set(spec, frame, mitigated, "random_cv", "leakage_mitigated"))
    return {
        "records": records,
        "feature_sets": {"full": full, "leakage_mitigated": mitigated},
        "removed_features": removed,
    }


def compare_random_vs_grouped_splits(spec: Dict, frame: pd.DataFrame) -> Dict:
    """Compare random CV against group-aware CV by artist(s)_name and track_name.

    Returns {records, group_definitions}.
    """
    df = _dedupe_frame_columns(frame).dropna(subset=[spec["outcome"]]).reset_index(drop=True)
    predictors = list(spec["predictors"])
    records: List[Dict] = []
    group_definitions: List[Dict] = []

    records.extend(_evaluate_feature_set(spec, frame, predictors, "random_cv", "full"))

    # Map the conceptual group definition to the actual column name in the frame.
    group_col_map = {"artist(s)_name": "artist_name", "track_name": "track_name"}
    for group_def, group_col in group_col_map.items():
        if group_col not in df.columns:
            group_definitions.append({
                "group_definition": group_def, "group_column": group_col,
                "available": False, "n_groups": 0, "n_splits": 0,
                "reason": f"column '{group_col}' not present in resolved frame",
            })
            continue
        groups = df[group_col].astype(str).to_numpy()
        n_groups = int(len(np.unique(groups)))
        n_splits = int(min(N_SPLITS, n_groups))
        strategy = f"grouped_{group_col}"
        if n_splits >= 2:
            records.extend(_evaluate_feature_set(spec, frame, predictors, strategy, "full", groups=groups))
        group_definitions.append({
            "group_definition": group_col, "available": True,
            "n_groups": n_groups, "n_splits": n_splits,
            "n_rows": int(len(df)),
            "max_group_size": int(pd.Series(groups).value_counts().max()),
        })
    return {"records": records, "group_definitions": group_definitions}


def summarize_leakage_sensitivity(records: List[Dict]) -> Dict:
    """Aggregate per-fold values and compute deltas across feature sets and
    split strategies per model/metric.

    Returns {summary, deltas, conclusions}.
    """
    grouped: Dict[tuple, List[float]] = {}
    for r in records:
        key = (r["model"], r["metric"], r["split_strategy"], r["feature_set"])
        grouped.setdefault(key, []).append(r["value"])

    summary: Dict[str, Dict] = {}
    for (model, metric, strategy, fset), vals in grouped.items():
        summary.setdefault(model, {}).setdefault(metric, {}).setdefault(strategy, {})[fset] = summarize_fold_values(vals)

    deltas: List[Dict] = []
    conclusions: List[Dict] = []
    for model, metrics in summary.items():
        for metric, strategies in metrics.items():
            hb = metric in HIGHER_BETTER
            # Feature-set delta: full vs leakage_mitigated under random_cv.
            rand = strategies.get("random_cv", {})
            if "full" in rand and "leakage_mitigated" in rand:
                full_mean = rand["full"]["mean"]
                mit_mean = rand["leakage_mitigated"]["mean"]
                delta = mit_mean - full_mean
                deltas.append({
                    "model": model, "metric": metric,
                    "comparison": "leakage_mitigated_minus_full",
                    "split_strategy": "random_cv",
                    "full_mean": full_mean, "mitigated_mean": mit_mean,
                    "delta": delta,
                })
                material = abs(delta) > 0.05 * max(abs(full_mean), 1e-9)
                conclusions.append({
                    "model": model, "metric": metric,
                    "comparison": "feature_set",
                    "delta": delta, "material": bool(material),
                    "direction": "improved" if (delta > 0) == hb else "degraded",
                })
            # Split delta: random vs grouped (full feature set).
            full_rand = rand.get("full")
            for strategy, fsets in strategies.items():
                if strategy == "random_cv":
                    continue
                grp = fsets.get("full")
                if full_rand is None or grp is None:
                    continue
                delta = grp["mean"] - full_rand["mean"]
                deltas.append({
                    "model": model, "metric": metric,
                    "comparison": f"{strategy}_minus_random_cv",
                    "split_strategy": strategy,
                    "random_mean": full_rand["mean"], "grouped_mean": grp["mean"],
                    "delta": delta,
                })
                material = abs(delta) > 0.05 * max(abs(full_rand["mean"]), 1e-9)
                conclusions.append({
                    "model": model, "metric": metric,
                    "comparison": strategy,
                    "delta": delta, "material": bool(material),
                    "direction": "improved" if (delta > 0) == hb else "degraded",
                })
    return {"summary": summary, "deltas": deltas, "conclusions": conclusions}


def _plot_sensitivity(records: List[Dict], metrics: List[str], path: str) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    df = pd.DataFrame(records)
    models = sorted(df["model"].unique().tolist())
    strategies = sorted(df["split_strategy"].unique().tolist())
    feature_sets = sorted(df["feature_set"].unique().tolist())
    n_metrics = len(metrics)
    fig, axes = plt.subplots(1, n_metrics, figsize=(5.0 * n_metrics, 5.5), squeeze=False)
    for ax, metric in zip(axes[0], metrics):
        sub = df[df["metric"] == metric]
        labels = []
        data = []
        for m in models:
            for s in strategies:
                for fs in feature_sets:
                    vals = sub[(sub["model"] == m) & (sub["split_strategy"] == s) & (sub["feature_set"] == fs)]["value"].dropna().to_numpy()
                    if vals.size == 0:
                        continue
                    data.append(vals)
                    labels.append(f"{m}\n{s}\n{fs}")
        if data:
            try:
                ax.boxplot(data, tick_labels=labels, showfliers=False)
            except TypeError:
                ax.boxplot(data, labels=labels, showfliers=False)
        ax.set_title(metric)
        ax.set_ylabel(metric)
        ax.tick_params(axis="x", rotation=90, labelsize=5)
    fig.suptitle("Leakage sensitivity: feature sets x split strategies")
    fig.tight_layout()
    fig.savefig(path, dpi=120)
    plt.close(fig)


def _profile_checks(frame: pd.DataFrame, outcome: str) -> Dict:
    """Verify target preparation and profile counts; report observed values."""
    out: Dict = {"outcome": outcome}
    if outcome in frame.columns:
        col = frame[outcome]
        out["outcome_dtype"] = str(col.dtype)
        out["outcome_n_missing"] = int(col.isna().sum())
        out["outcome_n_unique"] = int(col.nunique(dropna=True))
        if col.dtype == object:
            parsed = pd.to_numeric(col.astype(str).str.replace(",", "", regex=False), errors="coerce")
            out["parse_attempted"] = True
            out["parse_n_failed"] = int(parsed.isna().sum() - col.isna().sum())
        else:
            out["parse_attempted"] = False
    out["n_rows"] = int(len(frame))
    if "track_name" in frame.columns:
        out["n_unique_track_name"] = int(frame["track_name"].nunique(dropna=True))
    artist_col = "artist_name" if "artist_name" in frame.columns else ("artist(s)_name" if "artist(s)_name" in frame.columns else None)
    if artist_col is not None:
        out["artist_column"] = artist_col
        out["n_unique_artist_name"] = int(frame[artist_col].nunique(dropna=True))
        out["max_artist_frequency"] = int(frame[artist_col].value_counts().max())
    return out


def run_leakage_audit(run_id: str, responsibility_id: str, task_id: str) -> Dict:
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
            "limitations": ["Cannot audit leakage without R7 artifacts."],
        }
        findings_path = os.path.join(findings_dir, f"{responsibility_id}_{task_id}.json")
        with open(findings_path, "w") as f:
            json.dump(finding, f, indent=2)
        return {"findings_path": findings_path, "status": "blocked", "errors": errors,
                "evidence_artifacts": []}

    frame = load_analysis_frame()

    audit_rows = audit_target_leakage_features(specs)

    all_records: List[Dict] = []
    per_outcome: List[Dict] = []
    profile_checks: List[Dict] = []

    for spec in specs:
        profile_checks.append(_profile_checks(frame, spec["outcome"]))
        reeval = reevaluate_without_leaky_features(spec, frame, audit_rows)
        split_cmp = compare_random_vs_grouped_splits(spec, frame)
        # Combine records; dedupe random_cv/full duplicates by keeping reeval's.
        combined = list(reeval["records"])
        for r in split_cmp["records"]:
            if r["split_strategy"] == "random_cv" and r["feature_set"] == "full":
                continue
            combined.append(r)
        all_records.extend(combined)
        summary = summarize_leakage_sensitivity(combined)
        metrics = metrics_for_outcome_type(spec["outcome_type"])
        per_outcome.append({
            "outcome": spec["outcome"],
            "outcome_type": spec["outcome_type"],
            "transform": spec.get("transform"),
            "n_predictors_full": len(reeval["feature_sets"]["full"]),
            "n_predictors_mitigated": len(reeval["feature_sets"]["leakage_mitigated"]),
            "removed_high_risk_features": reeval["removed_features"],
            "candidate_models": [m["model_id"] for m in spec["models"]],
            "metrics": metrics,
            "group_definitions": split_cmp["group_definitions"],
            "summary": summary["summary"],
            "deltas": summary["deltas"],
            "conclusions": summary["conclusions"],
        })

    # E01 audit CSV
    e01_path = os.path.join(evidence_dir, "leakage_feature_audit.csv")
    audit_df = pd.DataFrame(audit_rows)
    audit_cols = ["feature", "leakage_risk", "rationale", "outcomes"]
    for c in audit_cols:
        if c not in audit_df.columns:
            audit_df[c] = ""
    audit_df = audit_df[audit_cols].sort_values("feature").reset_index(drop=True)
    audit_df.to_csv(e01_path, index=False)

    # E02 metrics CSV
    e02_path = os.path.join(evidence_dir, "leakage_sensitivity_metrics.csv")
    cols = ["model", "metric", "split_strategy", "feature_set", "value", "fold", "outcome", "outcome_type"]
    df_out = pd.DataFrame(all_records)
    for c in cols:
        if c not in df_out.columns:
            df_out[c] = ""
    df_out = df_out.sort_values(["outcome", "model", "metric", "split_strategy", "feature_set", "fold"]).reset_index(drop=True)
    df_out[cols].to_csv(e02_path, index=False)

    # E03 plot
    e03_path = os.path.join(evidence_dir, "leakage_sensitivity_plot.png")
    plot_ok = True
    try:
        first = per_outcome[0]
        first_recs = [r for r in all_records if r["outcome"] == first["outcome"]]
        _plot_sensitivity(first_recs, first["metrics"], e03_path)
    except Exception as e:  # pragma: no cover
        plot_ok = False
        errors.append(f"Plot generation failed: {e}")

    # Main conclusions
    main_conclusions: List[str] = []
    material_drops = [c for c in per_outcome[0]["conclusions"] if c.get("material") and c.get("direction") == "degraded"] if per_outcome else []
    if material_drops:
        main_conclusions.append(
            f"{len(material_drops)} model/metric comparisons degrade materially when leakage is addressed "
            "(leakage-mitigated feature set or grouped splits)."
        )
    else:
        main_conclusions.append(
            "No model/metric comparison degrades materially (>5% of mean) when leakage is addressed."
        )
    high_risk_features = [r["feature"] for r in audit_rows if r["leakage_risk"] == "high"]
    if high_risk_features:
        main_conclusions.append(
            f"High-risk features flagged: {', '.join(high_risk_features)}."
        )
    else:
        main_conclusions.append(
            "No high-risk features present in the R7 predictor sets (platform popularity metrics already excluded by R7)."
        )

    protocol = protocol_description()
    finding = {
        "responsibility_id": responsibility_id,
        "task_id": task_id,
        "run_id": run_id,
        "status": "completed" if plot_ok else "partial",
        "validation_protocol": protocol,
        "target_preparation_and_profile": profile_checks,
        "feature_audit": audit_rows,
        "outcome_specifications": per_outcome,
        "main_conclusions": main_conclusions,
        "n_fold_records": len(all_records),
        "evidence_artifacts": [
            {"artifact_id": f"{responsibility_id}_{task_id}_E01", "path": e01_path, "format": "csv",
             "description": "Audit of each feature used by R7 models with leakage-risk classification and rationale.",
             "columns": ["feature", "leakage_risk", "rationale"],
             "extra_columns": ["outcomes"], "record_count": int(len(audit_df)),
             "purpose": "Detailed supporting evidence for target-leakage risk assessment."},
            {"artifact_id": f"{responsibility_id}_{task_id}_E02", "path": e02_path, "format": "csv",
             "description": "Per-model, per-metric, per-split-strategy, per-feature-set performance values.",
             "columns": ["model", "metric", "split_strategy", "feature_set", "value"],
             "extra_columns": ["fold", "outcome", "outcome_type"], "record_count": int(len(df_out)),
             "purpose": "Detailed supporting evidence for leakage-mitigating re-evaluation and grouped-split comparison."},
            {"artifact_id": f"{responsibility_id}_{task_id}_E03", "path": e03_path, "format": "png",
             "description": "Plot of performance differences across feature sets and split strategies.",
             "purpose": "Visual evidence supporting the leakage sensitivity conclusion."},
        ],
        "limitations": limitations + [
            "Models refit inside each CV training fold using R7 hyperparameters; R7 persisted artifacts are not re-scored on a single held-out set.",
            "Group-aware CV uses GroupKFold (single repeat) vs repeated random CV; fold counts differ.",
            "Modest sample (~953 rows) limits precision of fold-level estimates.",
        ],
        "errors": errors,
    }

    findings_path = os.path.join(findings_dir, f"{responsibility_id}_{task_id}.json")
    with open(findings_path, "w") as f:
        json.dump(finding, f, indent=2)

    return {
        "findings_path": findings_path,
        "evidence_artifacts": [e01_path, e02_path, e03_path],
        "status": finding["status"],
        "n_fold_records": len(all_records),
        "errors": errors,
    }
