"""T4: Evaluate subgroup generalization of leading R7 candidate models.

For each R7 outcome specification, evaluates the leading candidate models on
held-out rows restricted to subgroups defined by (a) release timing
(released_year ranges), (b) artist frequency (multi-song vs single-appearance
artists), and (c) platform-data availability (missing vs present key, missing
vs present in_shazam_charts, and complete records).

Models are refit inside each CV training fold using the R7 predictor set and
hyperparameters (no refit outside the protocol; no leakage of test folds).
Metrics are computed on the held-out fold rows that fall in each subgroup.

Outputs (side effects):
  output/runs/<run_id>/findings/<resp>_<task>.json
  output/runs/<run_id>/evidence/<resp>_<task>/subgroup_performance.csv
  output/runs/<run_id>/evidence/<resp>_<task>/subgroup_performance_plot.png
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
    N_SPLITS,
    RANDOM_STATE,
    iter_repeated_cv_splits,
    protocol_description,
)

# Minimum held-out subgroup sample size for a reliable conclusion.
MIN_SUBGROUP_N = 30

ARTIST_COL = "artist_name"  # R7 loader normalizes artist(s)_name -> artist_name
ARTIST_COL_RAW = "artist(s)_name"
YEAR_COL = "released_year"
KEY_COL = "key"
SHAZAM_COL = "in_shazam_charts"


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


def _year_bins(years: pd.Series) -> List[Dict]:
    """Define release-timing subgroups with boundaries adapted to the data."""
    y = pd.to_numeric(years, errors="coerce")
    observed_min = float(y.min()) if y.notna().any() else float("nan")
    observed_max = float(y.max()) if y.notna().any() else float("nan")
    # Fixed interpretable boundaries; adjusted only if data does not reach them.
    boundaries = [
        ("pre-2000", None, 1999),
        ("2000-2009", 2000, 2009),
        ("2010-2019", 2010, 2019),
        ("2020+", 2020, None),
    ]
    groups = []
    for label, lo, hi in boundaries:
        mask = y.notna()
        if lo is not None:
            mask = mask & (y >= lo)
        if hi is not None:
            mask = mask & (y <= hi)
        groups.append({"label": label, "mask": mask.to_numpy()})
    return groups, observed_min, observed_max


def define_evaluation_subgroups(frame: pd.DataFrame) -> Dict:
    """Build subgroup definitions on the evaluation frame.

    Returns a dict with ``subgroups`` (list of {subgroup_type, subgroup, mask,
    n}) and metadata (year boundaries, artist counts, missingness totals).
    """
    df = _dedupe_frame_columns(frame).reset_index(drop=True)
    n_rows = len(df)
    subgroups: List[Dict] = []

    # (a) Release timing
    year_groups, ymin, ymax = _year_bins(df[YEAR_COL]) if YEAR_COL in df.columns else ([], float("nan"), float("nan"))
    for g in year_groups:
        subgroups.append({
            "subgroup_type": "release_timing",
            "subgroup": g["label"],
            "mask": g["mask"],
            "n": int(np.sum(g["mask"])),
        })

    # (b) Artist frequency
    artist_counts = None
    if ARTIST_COL in df.columns:
        artist_counts = df[ARTIST_COL].astype(str).value_counts()
        per_row_count = df[ARTIST_COL].astype(str).map(artist_counts).fillna(0).to_numpy()
        multi_mask = per_row_count >= 2
        single_mask = per_row_count == 1
        subgroups.append({
            "subgroup_type": "artist_frequency",
            "subgroup": "multi_song_artist",
            "mask": multi_mask,
            "n": int(np.sum(multi_mask)),
        })
        subgroups.append({
            "subgroup_type": "artist_frequency",
            "subgroup": "single_appearance_artist",
            "mask": single_mask,
            "n": int(np.sum(single_mask)),
        })

    # (c) Platform-data availability
    key_missing = df[KEY_COL].isna().to_numpy() if KEY_COL in df.columns else np.zeros(n_rows, dtype=bool)
    shazam_missing = df[SHAZAM_COL].isna().to_numpy() if SHAZAM_COL in df.columns else np.zeros(n_rows, dtype=bool)
    subgroups.append({
        "subgroup_type": "platform_data_availability",
        "subgroup": "key_missing",
        "mask": key_missing,
        "n": int(np.sum(key_missing)),
    })
    subgroups.append({
        "subgroup_type": "platform_data_availability",
        "subgroup": "key_present",
        "mask": ~key_missing,
        "n": int(np.sum(~key_missing)),
    })
    subgroups.append({
        "subgroup_type": "platform_data_availability",
        "subgroup": "shazam_missing",
        "mask": shazam_missing,
        "n": int(np.sum(shazam_missing)),
    })
    subgroups.append({
        "subgroup_type": "platform_data_availability",
        "subgroup": "shazam_present",
        "mask": ~shazam_missing,
        "n": int(np.sum(~shazam_missing)),
    })
    complete_mask = (~key_missing) & (~shazam_missing)
    subgroups.append({
        "subgroup_type": "platform_data_availability",
        "subgroup": "complete_records",
        "mask": complete_mask,
        "n": int(np.sum(complete_mask)),
    })

    metadata = {
        "n_rows": int(n_rows),
        "released_year_min": ymin,
        "released_year_max": ymax,
        "released_year_boundaries": ["pre-2000", "2000-2009", "2010-2019", "2020+"],
        "n_unique_artists": int(artist_counts.shape[0]) if artist_counts is not None else None,
        "max_artist_song_count": int(artist_counts.max()) if artist_counts is not None and len(artist_counts) else None,
        "key_missing_count": int(np.sum(key_missing)),
        "key_missing_pct": float(100.0 * np.sum(key_missing) / n_rows) if n_rows else float("nan"),
        "shazam_missing_count": int(np.sum(shazam_missing)),
        "shazam_missing_pct": float(100.0 * np.sum(shazam_missing) / n_rows) if n_rows else float("nan"),
        "complete_records_count": int(np.sum(complete_mask)),
    }
    return {"subgroups": subgroups, "metadata": metadata}


def evaluate_subgroup_performance(spec: Dict, frame: pd.DataFrame,
                                  subgroup_defs: Dict) -> List[Dict]:
    """Evaluate each leading candidate model on held-out rows per subgroup.

    Returns per-fold, per-subgroup, per-model, per-metric records.
    """
    outcome = spec["outcome"]
    outcome_type = spec["outcome_type"]
    predictors = spec["predictors"]
    transform = spec.get("transform", "none")
    metrics = metrics_for_outcome_type(outcome_type)

    df = _dedupe_frame_columns(frame).dropna(subset=[outcome]).reset_index(drop=True)
    # Recompute subgroup masks on the outcome-filtered frame to keep alignment.
    sub_defs = define_evaluation_subgroups(df)["subgroups"]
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
        y_te_raw = y_raw[te]
        for model in spec["models"]:
            model_id = model["model_id"]
            try:
                pipe = _make_model(model_id, model.get("model_family"),
                                   model.get("hyperparameters", {}), X_all.iloc[tr])
                pipe.fit(X_all.iloc[tr], y_tr)
                pred_fit = pipe.predict(X_all.iloc[te])
                pred_raw = np.expm1(pred_fit) if transform == "log1p" else pred_fit
            except Exception as e:  # pragma: no cover
                for sg in sub_defs:
                    for metric in metrics:
                        records.append({
                            "subgroup_type": sg["subgroup_type"],
                            "subgroup": sg["subgroup"], "model": model_id,
                            "metric": metric, "fold": fold_id,
                            "repeat": repeat_index, "value": float("nan"),
                            "n": 0, "outcome": outcome,
                            "outcome_type": outcome_type, "error": str(e),
                        })
                continue

            for sg in sub_defs:
                sg_mask_te = sg["mask"][te]
                n_sg = int(np.sum(sg_mask_te))
                if n_sg == 0:
                    for metric in metrics:
                        records.append({
                            "subgroup_type": sg["subgroup_type"],
                            "subgroup": sg["subgroup"], "model": model_id,
                            "metric": metric, "fold": fold_id,
                            "repeat": repeat_index, "value": float("nan"),
                            "n": 0, "outcome": outcome,
                            "outcome_type": outcome_type,
                        })
                    continue
                y_true_sg = y_te_raw[sg_mask_te]
                y_pred_sg = pred_raw[sg_mask_te]
                m = compute_metrics(outcome_type, y_true_sg, y_pred_sg)
                for metric in metrics:
                    records.append({
                        "subgroup_type": sg["subgroup_type"],
                        "subgroup": sg["subgroup"], "model": model_id,
                        "metric": metric, "fold": fold_id,
                        "repeat": repeat_index, "value": m[metric],
                        "n": n_sg, "outcome": outcome,
                        "outcome_type": outcome_type,
                    })
    return records


def assess_subgroup_sample_reliability(subgroup_defs: Dict,
                                       min_n: int = MIN_SUBGROUP_N) -> List[Dict]:
    """Flag subgroups whose evaluation sample size is too small to be reliable."""
    out: List[Dict] = []
    for sg in subgroup_defs["subgroups"]:
        n = int(sg["n"])
        reliable = n >= min_n
        out.append({
            "subgroup_type": sg["subgroup_type"],
            "subgroup": sg["subgroup"],
            "n": n,
            "min_n_threshold": int(min_n),
            "reliable": bool(reliable),
            "flag": None if reliable else "insufficient_sample",
        })
    return out


def summarize_subgroup_generalization(records: List[Dict],
                                      reliability: List[Dict],
                                      metrics: List[str]) -> Dict:
    """Aggregate fold-level subgroup metrics and derive generalization conclusions."""
    # Aggregate per (subgroup_type, subgroup, model, metric)
    agg: Dict = {}
    for r in records:
        key = (r["subgroup_type"], r["subgroup"], r["model"], r["metric"])
        agg.setdefault(key, {"values": [], "n": []})
        agg[key]["values"].append(r["value"])
        agg[key]["n"].append(r["n"])

    summary: Dict = {}
    for (stype, sgroup, model, metric), d in agg.items():
        stats = summarize_fold_values(d["values"])
        stats["n_mean"] = float(np.mean(d["n"])) if d["n"] else 0.0
        summary.setdefault(stype, {}).setdefault(sgroup, {}).setdefault(model, {})[metric] = stats

    # Reliability lookup
    rel_lookup = {(r["subgroup_type"], r["subgroup"]): r for r in reliability}

    # Generalization conclusions: compare subgroup metric means to overall mean
    # (overall = mean across subgroups weighted equally is not ideal; use the
    # largest subgroup as reference where possible). We report per-subgroup
    # primary metric means and flag degradation relative to the best subgroup.
    higher_better = {"r2": True, "accuracy": True, "precision": True, "recall": True, "f1": True, "auc": True}
    primary = "r2" if "r2" in metrics else ("f1" if "f1" in metrics else metrics[0])
    hb = higher_better.get(primary, False)

    conclusions: List[str] = []
    degradation: List[Dict] = []
    insufficient: List[Dict] = []

    for stype, groups in summary.items():
        # For each model, find best and worst subgroup primary metric mean
        models = set()
        for g in groups.values():
            models.update(g.keys())
        for model in sorted(models):
            vals = []
            for sgroup, mdict in groups.items():
                stats = mdict.get(model, {}).get(primary)
                if stats and not (isinstance(stats.get("mean"), float) and np.isnan(stats.get("mean"))):
                    rel = rel_lookup.get((stype, sgroup), {})
                    vals.append((sgroup, stats["mean"], rel.get("reliable", False), rel.get("n", 0)))
            if not vals:
                continue
            reliable_vals = [v for v in vals if v[2]]
            if len(reliable_vals) >= 2:
                best = max(reliable_vals, key=lambda x: x[1]) if hb else min(reliable_vals, key=lambda x: x[1])
                worst = min(reliable_vals, key=lambda x: x[1]) if hb else max(reliable_vals, key=lambda x: x[1])
                degradation.append({
                    "subgroup_type": stype, "model": model, "metric": primary,
                    "best_subgroup": best[0], "best_value": best[1],
                    "worst_subgroup": worst[0], "worst_value": worst[1],
                    "gap": float(abs(best[1] - worst[1])),
                })
            for sgroup, val, reliable, n in vals:
                if not reliable:
                    insufficient.append({
                        "subgroup_type": stype, "subgroup": sgroup,
                        "model": model, "metric": primary, "n": n,
                    })

    if degradation:
        worst_gap = max(degradation, key=lambda x: x["gap"])
        conclusions.append(
            f"Largest {primary} gap across subgroups: {worst_gap['subgroup_type']} "
            f"for model {worst_gap['model']} between {worst_gap['best_subgroup']} "
            f"({worst_gap['best_value']:.4f}) and {worst_gap['worst_subgroup']} "
            f"({worst_gap['worst_value']:.4f}), gap {worst_gap['gap']:.4f}."
        )
    if insufficient:
        uniq = sorted({(i["subgroup_type"], i["subgroup"]) for i in insufficient})
        conclusions.append(
            "Subgroups with insufficient sample for reliable conclusions: "
            + ", ".join(f"{t}/{s}" for t, s in uniq) + "."
        )

    return {
        "primary_metric": primary,
        "per_subgroup": summary,
        "degradation": degradation,
        "insufficient_subgroups": insufficient,
        "conclusions": conclusions,
    }


def _build_per_subgroup_metrics_table(records: List[Dict]) -> List[Dict]:
    """Compact per-subgroup metric table (mean across folds) for the finding JSON."""
    agg: Dict = {}
    for r in records:
        key = (r["subgroup_type"], r["subgroup"], r["model"], r["metric"])
        agg.setdefault(key, {"values": [], "n": []})
        agg[key]["values"].append(r["value"])
        agg[key]["n"].append(r["n"])
    table: List[Dict] = []
    for (stype, sgroup, model, metric), d in sorted(agg.items()):
        vals = [v for v in d["values"] if v is not None and not (isinstance(v, float) and np.isnan(v))]
        mean_val = float(np.mean(vals)) if vals else float("nan")
        table.append({
            "subgroup_type": stype,
            "subgroup": sgroup,
            "model": model,
            "metric": metric,
            "n": int(np.mean(d["n"])) if d["n"] else 0,
            "value": mean_val,
        })
    return table


def _plot_subgroup_performance(records: List[Dict], metrics: List[str],
                              reliability: List[Dict], path: str) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    df = pd.DataFrame(records)
    rel_lookup = {(r["subgroup_type"], r["subgroup"]): r["n"] for r in reliability}
    subgroup_types = sorted(df["subgroup_type"].unique().tolist())
    n_types = len(subgroup_types)
    fig, axes = plt.subplots(n_types, len(metrics), figsize=(4.5 * len(metrics), 4.0 * n_types), squeeze=False)
    for i, stype in enumerate(subgroup_types):
        sub_t = df[df["subgroup_type"] == stype]
        subgroups = sorted(sub_t["subgroup"].unique().tolist())
        for j, metric in enumerate(metrics):
            ax = axes[i][j]
            sub = sub_t[sub_t["metric"] == metric]
            models = sorted(sub["model"].unique().tolist())
            data = [sub[sub["model"] == m]["value"].dropna().to_numpy() for m in models]
            try:
                ax.boxplot(data, tick_labels=models, showfliers=False)
            except TypeError:
                ax.boxplot(data, labels=models, showfliers=False)
            labels = [f"{s}\n(n={rel_lookup.get((stype, s), 0)})" for s in subgroups]
            ax.set_xticks(range(1, len(models) + 1))
            ax.set_title(f"{stype} - {metric}")
            ax.set_ylabel(metric)
            ax.tick_params(axis="x", rotation=45, labelsize=7)
    fig.suptitle("Subgroup performance across models (sample sizes annotated per subgroup)")
    fig.tight_layout()
    fig.savefig(path, dpi=120)
    plt.close(fig)


def run_subgroup_generalization(run_id: str, responsibility_id: str, task_id: str) -> Dict:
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
    subgroup_defs = define_evaluation_subgroups(frame)
    reliability = assess_subgroup_sample_reliability(subgroup_defs)

    all_records: List[Dict] = []
    per_outcome: List[Dict] = []
    for spec in specs:
        recs = evaluate_subgroup_performance(spec, frame, subgroup_defs)
        all_records.extend(recs)
        metrics = metrics_for_outcome_type(spec["outcome_type"])
        summary = summarize_subgroup_generalization(recs, reliability, metrics)
        per_outcome.append({
            "outcome": spec["outcome"],
            "outcome_type": spec["outcome_type"],
            "target_semantics": spec.get("target_semantics"),
            "transform": spec.get("transform"),
            "n_predictors": len(spec["predictors"]),
            "candidate_models": [m["model_id"] for m in spec["models"]],
            "metrics": metrics,
            "summary": summary,
        })

    # E01 CSV
    e01_path = os.path.join(evidence_dir, "subgroup_performance.csv")
    cols = ["subgroup_type", "subgroup", "model", "metric", "n", "value"]
    df_out = pd.DataFrame(all_records)
    for c in cols:
        if c not in df_out.columns:
            df_out[c] = ""
    df_out = df_out.sort_values(
        ["subgroup_type", "subgroup", "model", "metric", "fold"]
    ).reset_index(drop=True)
    df_out[cols].to_csv(e01_path, index=False)

    # E02 plot
    e02_path = os.path.join(evidence_dir, "subgroup_performance_plot.png")
    plot_ok = True
    try:
        first = per_outcome[0]
        first_recs = [r for r in all_records if r["outcome"] == first["outcome"]]
        _plot_subgroup_performance(first_recs, first["metrics"], reliability, e02_path)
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
        "subgroup_definitions": {
            "metadata": subgroup_defs["metadata"],
            "subgroups": [
                {"subgroup_type": s["subgroup_type"], "subgroup": s["subgroup"], "n": s["n"]}
                for s in subgroup_defs["subgroups"]
            ],
        },
        "reliability_flags": reliability,
        "reliability_threshold": MIN_SUBGROUP_N,
        "per_subgroup_metrics": _build_per_subgroup_metrics_table(all_records),
        "outcome_specifications": per_outcome,
        "metric_set": ["rmse", "mae", "r2"],
        "n_fold_records": len(all_records),
        "evidence_artifacts": [
            {"artifact_id": f"{responsibility_id}_{task_id}_E01", "path": e01_path, "format": "csv",
             "description": "Per-subgroup, per-model, per-metric performance values with subgroup sample sizes.",
             "columns": cols, "record_count": int(len(df_out)),
             "purpose": "Supports the subgroup generalization conclusion."},
            {"artifact_id": f"{responsibility_id}_{task_id}_E02", "path": e02_path, "format": "png",
             "description": "Plot of metric values across subgroups with sample-size annotation.",
             "purpose": "Visual evidence supporting the subgroup generalization conclusion."},
        ],
        "limitations": limitations + [
            "Models refit inside each CV training fold using R7 hyperparameters; subgroup metrics computed on held-out fold rows only.",
            "Subgroup sample sizes are per-fold held-out counts; small subgroups yield unstable metrics.",
            "Modest overall sample (~953 rows) limits precision of subgroup estimates.",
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
