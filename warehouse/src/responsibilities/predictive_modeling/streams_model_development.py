"""T3: Develop and fit candidate predictive models for Spotify streams (continuous).

Builds a leakage-aware predictor set from track/artist metadata, artist_count,
release timing, audio features, and non-leaking platform indicators; fits an
interpretable regularized linear baseline (Ridge) and a nonlinear tree-based
alternative (RandomForestRegressor); selects hyperparameters on a deterministic
train/validation split; persists fitted artifacts and the predictor list.

Final performance/robustness/overfitting/generalization assessment is DEFERRED
to the evaluation responsibility (T4).

Outputs (side effects):
  output/runs/<run_id>/findings/<resp>_<task>.json
  output/runs/<run_id>/evidence/<resp>_<task>/streams_predictor_set.csv
  output/runs/<run_id>/evidence/<resp>_<task>/streams_model_artifacts.json
  output/runs/<run_id>/evidence/<resp>_<task>/*.joblib
"""
from __future__ import annotations

import json
import os
from typing import Dict, List, Tuple

import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestRegressor
from sklearn.impute import SimpleImputer
from sklearn.linear_model import Ridge
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from src.responsibilities.predictive_modeling.data_loader import (
    CANDIDATE_OUTCOMES,
    PLATFORM_OUTCOME_FIELDS,
    load_analysis_frame,
)

OUTCOME = "streams"
RANDOM_STATE = 42

# Platform fields that are direct components / contemporaneous proxies of
# Spotify streams -> excluded as leakage.
LEAKAGE_PLATFORM_FIELDS = {
    "in_spotify_playlists": "Direct Spotify platform engagement count; contemporaneous proxy of streams.",
    "in_spotify_charts": "Direct Spotify chart count; contemporaneous proxy of streams.",
    "in_apple_playlists": "Cross-platform playlist count; contemporaneous engagement proxy correlated with streams.",
    "in_apple_charts": "Cross-platform chart count; contemporaneous engagement proxy correlated with streams.",
    "in_deezer_playlists": "Cross-platform playlist count; contemporaneous engagement proxy correlated with streams.",
    "in_deezer_charts": "Cross-platform chart count; contemporaneous engagement proxy correlated with streams.",
    "in_shazam_charts": "Cross-platform chart count; contemporaneous engagement proxy correlated with streams.",
}

# Identifier columns that are not usable numeric predictors.
IDENTIFIER_FIELDS = {"track_name", "artist_name"}


def _dedupe(cols: List[str]) -> List[str]:
    seen = set()
    out = []
    for c in cols:
        if c not in seen:
            seen.add(c)
            out.append(c)
    return out


def build_streams_predictor_set(frame: pd.DataFrame) -> Dict[str, List[str]]:
    """Assemble leakage-aware predictor list grouped by source.

    Excludes streams itself and all platform engagement fields. Categorical
    predictors (key, mode, quarter, season) are handled via one-hot encoding in
    the preprocessing pipeline; missingness handled by median/most-frequent
    imputation. Returns dict source_group -> list of predictor columns present.
    """
    cols = list(frame.columns)

    def present(cands: List[str]) -> List[str]:
        return _dedupe([c for c in cands if c in cols and c not in PLATFORM_OUTCOME_FIELDS
                        and c not in IDENTIFIER_FIELDS and c != OUTCOME])

    groups: Dict[str, List[str]] = {}
    groups["track/artist metadata"] = present(["artist_count_is_group"])
    groups["artist_count"] = present(["artist_count"])
    groups["release timing"] = present([
        "released_year", "released_month", "released_day",
        "quarter", "season", "release_age", "month_sin", "month_cos",
    ])
    groups["audio features"] = present([
        "bpm", "key", "mode", "danceability_pct", "valence_pct",
        "energy_pct", "acousticness_pct", "instrumentalness_pct",
        "liveness_pct", "speechiness_pct",
        "bpm_zscore", "danceability_pct_zscore", "valence_pct_zscore",
        "energy_pct_zscore", "acousticness_pct_zscore",
        "instrumentalness_pct_zscore", "liveness_pct_zscore",
        "speechiness_pct_zscore", "instrumentalness_pct_log1p",
        "liveness_pct_log1p", "speechiness_pct_log1p",
        "mode_is_major",
        "key_a", "key_b", "key_c", "key_d", "key_e", "key_f", "key_g", "key_missing",
    ])
    # No non-leaking platform indicators remain (all are outcomes/proxies).
    groups["non-leaking platform indicators"] = []
    return groups


def flag_streams_leakage_risks(frame: pd.DataFrame) -> List[Dict[str, str]]:
    """Return per-candidate-field role/source_group/rationale records."""
    records: List[Dict[str, str]] = []
    groups = build_streams_predictor_set(frame)
    predictor_to_group: Dict[str, str] = {}
    for g, cols in groups.items():
        for c in cols:
            predictor_to_group.setdefault(c, g)

    # Predictors
    for c in _dedupe([c for cols in groups.values() for c in cols]):
        records.append({
            "predictor": c,
            "source_group": predictor_to_group[c],
            "role": "predictor",
            "rationale": "Leakage-safe predictor available prior to/independent of Spotify stream outcome.",
        })

    # Excluded leakage platform fields
    for c, why in LEAKAGE_PLATFORM_FIELDS.items():
        if c in frame.columns:
            records.append({
                "predictor": c,
                "source_group": "non-leaking platform indicators",
                "role": "excluded-leakage",
                "rationale": why,
            })

    # The outcome itself, explicitly excluded
    records.append({
        "predictor": OUTCOME,
        "source_group": "non-leaking platform indicators",
        "role": "excluded-leakage",
        "rationale": "Target outcome; must never be used as a predictor.",
    })

    # Deterministic ordering
    records.sort(key=lambda r: (r["role"], r["source_group"], r["predictor"]))
    return records


def _build_preprocessor(X: pd.DataFrame) -> ColumnTransformer:
    numeric_cols = [c for c in X.columns if pd.api.types.is_numeric_dtype(X[c])]
    cat_cols = [c for c in X.columns if c not in numeric_cols]
    num_pipe = Pipeline([
        ("impute", SimpleImputer(strategy="median")),
        ("scale", StandardScaler()),
    ])
    cat_pipe = Pipeline([
        ("impute", SimpleImputer(strategy="most_frequent")),
        ("onehot", __import__("sklearn.preprocessing", fromlist=["OneHotEncoder"]).OneHotEncoder(handle_unknown="ignore", sparse_output=False)),
    ])
    return ColumnTransformer([
        ("num", num_pipe, numeric_cols),
        ("cat", cat_pipe, cat_cols),
    ])


def _dedupe_frame_columns(frame: pd.DataFrame) -> pd.DataFrame:
    """Drop duplicate column names, keeping the first occurrence."""
    if frame.columns.duplicated().any():
        frame = frame.loc[:, ~frame.columns.duplicated()].copy()
    return frame


def _xy(frame: pd.DataFrame, predictors: List[str]) -> Tuple[pd.DataFrame, pd.Series]:
    df = _dedupe_frame_columns(frame).dropna(subset=[OUTCOME]).copy()
    X = df[predictors].copy()
    y = np.log1p(df[OUTCOME].astype(float))
    return X, y


def select_streams_hyperparameters(frame: pd.DataFrame, predictors: List[str]) -> Dict:
    """Deterministic train/validation split + small grid search on validation."""
    X, y = _xy(frame, predictors)
    X_tr, X_val, y_tr, y_val = train_test_split(
        X, y, test_size=0.2, random_state=RANDOM_STATE
    )
    ridge_grid = [0.1, 1.0, 10.0]
    rf_grid = [
        {"n_estimators": 200, "max_depth": None, "min_samples_leaf": 1},
        {"n_estimators": 200, "max_depth": 12, "min_samples_leaf": 2},
    ]
    ridge_scores = {}
    for a in ridge_grid:
        pipe = Pipeline([("pre", _build_preprocessor(X_tr)), ("model", Ridge(alpha=a))])
        pipe.fit(X_tr, y_tr)
        ridge_scores[a] = float(pipe.score(X_val, y_val))
    best_ridge = max(ridge_scores, key=ridge_scores.get)

    rf_scores = {}
    for params in rf_grid:
        pipe = Pipeline([("pre", _build_preprocessor(X_tr)),
                         ("model", RandomForestRegressor(random_state=RANDOM_STATE, n_jobs=-1, **params))])
        pipe.fit(X_tr, y_tr)
        key = json.dumps(params, sort_keys=True)
        rf_scores[key] = float(pipe.score(X_val, y_val))
    best_rf_key = max(rf_scores, key=rf_scores.get)
    best_rf = json.loads(best_rf_key)

    return {
        "split": {"test_size": 0.2, "random_state": RANDOM_STATE, "n_train": int(len(X_tr)), "n_val": int(len(X_val))},
        "ridge_grid": ridge_grid,
        "ridge_val_r2": ridge_scores,
        "best_ridge_alpha": best_ridge,
        "rf_grid": rf_grid,
        "rf_val_r2": rf_scores,
        "best_rf_params": best_rf,
    }


def fit_regularized_linear_streams_baseline(frame: pd.DataFrame, predictors: List[str], alpha: float) -> Pipeline:
    X, y = _xy(frame, predictors)
    pipe = Pipeline([("pre", _build_preprocessor(X)), ("model", Ridge(alpha=alpha))])
    pipe.fit(X, y)
    return pipe


def fit_tree_based_streams_alternative(frame: pd.DataFrame, predictors: List[str], params: Dict) -> Pipeline:
    X, y = _xy(frame, predictors)
    pipe = Pipeline([("pre", _build_preprocessor(X)),
                     ("model", RandomForestRegressor(random_state=RANDOM_STATE, n_jobs=-1, **params))])
    pipe.fit(X, y)
    return pipe


def persist_streams_model_artifacts(models: Dict[str, Pipeline], evidence_dir: str) -> Dict[str, str]:
    os.makedirs(evidence_dir, exist_ok=True)
    paths = {}
    for model_id, model in models.items():
        p = os.path.join(evidence_dir, f"{model_id}.joblib")
        joblib.dump(model, p)
        paths[model_id] = p
    return paths


def _read_dependency_findings(run_id: str) -> Dict:
    """Read T1/T2 findings if present; report read/absent status."""
    status = {}
    for dep in ("T1", "T2"):
        p = os.path.join("output", "runs", run_id, "findings", f"R7_{dep}.json")
        if os.path.exists(p):
            try:
                with open(p) as f:
                    json.load(f)
                status[dep] = {"path": p, "status": "read"}
            except Exception as e:  # pragma: no cover
                status[dep] = {"path": p, "status": "read_error", "error": str(e)}
        else:
            status[dep] = {"path": p, "status": "absent"}
    return status


def _dependency_limitation(dependency_findings: Dict) -> str:
    parts = []
    for dep in ("T1", "T2"):
        st = dependency_findings.get(dep, {})
        parts.append(f"R7_{dep}.json {st.get('status', 'unknown')}")
    return "Dependency findings status: " + "; ".join(parts) + "."


def run_streams_model_development(run_id: str, responsibility_id: str, task_id: str) -> Dict:
    dependency_findings = _read_dependency_findings(run_id)
    frame = load_analysis_frame()
    groups = build_streams_predictor_set(frame)
    predictors = _dedupe([c for cols in groups.values() for c in cols])
    assert OUTCOME not in predictors, "streams must not be a predictor"

    leakage_records = flag_streams_leakage_risks(frame)

    findings_dir = os.path.join("output", "runs", run_id, "findings")
    evidence_dir = os.path.join("output", "runs", run_id, "evidence", f"{responsibility_id}_{task_id}")
    os.makedirs(findings_dir, exist_ok=True)
    os.makedirs(evidence_dir, exist_ok=True)

    # E01 predictor set CSV
    e01_path = os.path.join(evidence_dir, "streams_predictor_set.csv")
    pd.DataFrame(leakage_records, columns=["predictor", "source_group", "role", "rationale"]).to_csv(e01_path, index=False)

    # Hyperparameter selection
    selection = select_streams_hyperparameters(frame, predictors)

    # Fit final models on full data with chosen hyperparameters
    ridge = fit_regularized_linear_streams_baseline(frame, predictors, selection["best_ridge_alpha"])
    rf = fit_tree_based_streams_alternative(frame, predictors, selection["best_rf_params"])

    artifact_paths = persist_streams_model_artifacts(
        {"streams_ridge_baseline": ridge, "streams_random_forest_alternative": rf}, evidence_dir
    )

    split_desc = selection["split"]
    e02_records = [
        {
            "model_id": "streams_ridge_baseline",
            "model_family": "regularized_linear_regression_ridge",
            "artifact_path": artifact_paths["streams_ridge_baseline"],
            "hyperparameter_selection_procedure": f"Grid over alpha={selection['ridge_grid']} scored by validation R^2 on deterministic split; best alpha={selection['best_ridge_alpha']}.",
            "train_validation_split": split_desc,
            "final_performance_deferred": True,
        },
        {
            "model_id": "streams_random_forest_alternative",
            "model_family": "tree_based_ensemble_random_forest",
            "artifact_path": artifact_paths["streams_random_forest_alternative"],
            "hyperparameter_selection_procedure": f"Grid over {selection['rf_grid']} scored by validation R^2; best params={selection['best_rf_params']}.",
            "train_validation_split": split_desc,
            "final_performance_deferred": True,
        },
    ]
    e02_path = os.path.join(evidence_dir, "streams_model_artifacts.json")
    with open(e02_path, "w") as f:
        json.dump(e02_records, f, indent=2)

    # Observed counts
    n_rows = int(len(frame))
    streams_missing = int(frame[OUTCOME].isna().sum())
    streams_unique = int(frame[OUTCOME].nunique())
    shazam_missing = int(frame["in_shazam_charts"].isna().sum()) if "in_shazam_charts" in frame.columns else None

    finding = {
        "responsibility_id": responsibility_id,
        "task_id": task_id,
        "run_id": run_id,
        "outcome": OUTCOME,
        "outcome_transform": "log1p applied to streams for model fitting",
        "fitted_models": [
            {"model_id": "streams_ridge_baseline", "model_family": "regularized_linear_regression_ridge", "role": "interpretable_baseline", "chosen_hyperparameters": {"alpha": selection["best_ridge_alpha"]}, "artifact_path": artifact_paths["streams_ridge_baseline"]},
            {"model_id": "streams_random_forest_alternative", "model_family": "tree_based_ensemble_random_forest", "role": "nonlinear_alternative", "chosen_hyperparameters": selection["best_rf_params"], "artifact_path": artifact_paths["streams_random_forest_alternative"]},
        ],
        "predictor_set": {
            "grouped_by_source": groups,
            "n_predictors": len(predictors),
            "streams_excluded": True,
        },
        "leakage_handling": {
            "excluded_leakage_fields": list(LEAKAGE_PLATFORM_FIELDS.keys()),
            "rationale": "All platform engagement fields (Spotify/Apple/Deezer/Shazam chart and playlist counts) are direct components or contemporaneous proxies of Spotify streams and are excluded from predictors.",
            "retained_platform_indicators": [],
        },
        "train_validation_and_selection": {
            "split": split_desc,
            "ridge_grid": selection["ridge_grid"],
            "best_ridge_alpha": selection["best_ridge_alpha"],
            "rf_grid": selection["rf_grid"],
            "best_rf_params": selection["best_rf_params"],
            "note": "Validation R^2 used only for hyperparameter selection; not reported as final performance.",
        },
        "final_performance_deferred": True,
        "deferral_statement": "Final performance, robustness, overfitting, and generalization assessment are DEFERRED to the evaluation responsibility (T4).",
        "observed_counts": {
            "n_rows": n_rows,
            "streams_missing_count": streams_missing,
            "streams_unique_count": streams_unique,
            "in_shazam_charts_missing_count": shazam_missing,
        },
        "profile_discrepancy_notes": [
            f"streams observed unique_count={streams_unique} among {n_rows} rows (profile reported 949).",
            "streams observed dtype=float64 in analysis-ready frame (profile reported str).",
        ],
        "dependency_findings": dependency_findings,
        "evidence_artifacts": [
            {"artifact_id": f"{responsibility_id}_{task_id}_E01", "path": e01_path, "format": "csv", "description": "Full predictor list with role/source_group/rationale including excluded-leakage platform fields.", "columns": ["predictor", "source_group", "role", "rationale"], "purpose": "Detailed supporting evidence for leakage-aware predictor use."},
            {"artifact_id": f"{responsibility_id}_{task_id}_E02", "path": e02_path, "format": "json", "description": "Manifest of fitted model artifacts with selection procedure and split.", "columns": ["model_id", "model_family", "artifact_path", "hyperparameter_selection_procedure", "train_validation_split", "final_performance_deferred"], "purpose": "Machine-readable manifest supporting model artifact documentation and reproducibility."},
        ],
        "model_artifact_paths": artifact_paths,
        "limitations": [
            "Analysis frame contains duplicate one-hot key columns (e.g. key_a repeated); deduplicated in predictor set.",
            "No non-leaking platform indicators remain after excluding all platform engagement fields.",
            "Final performance/robustness/generalization not assessed here (deferred to T4).",
            _dependency_limitation(dependency_findings),
        ],
        "errors": [],
    }

    findings_path = os.path.join(findings_dir, f"{responsibility_id}_{task_id}.json")
    with open(findings_path, "w") as f:
        json.dump(finding, f, indent=2)

    return {
        "findings_path": findings_path,
        "evidence_artifacts": [e01_path, e02_path],
        "model_artifact_paths": artifact_paths,
    }
