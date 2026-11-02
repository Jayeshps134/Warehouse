"""T4: Develop candidate predictive models for a non-stream alternative platform outcome.

Selects a non-stream platform chart/engagement outcome (aligned with T1's
alternative recommendation), builds a leakage-aware predictor set from
track/artist metadata, artist_count, release timing, audio features, and
non-leaking platform indicators, then fits one interpretable baseline and one
flexible alternative using outcome-appropriate model families.

For a count/rank platform outcome (e.g. in_spotify_playlists) the interpretable
baseline is a regularized count regression (Poisson GLM with L2 penalty via
sklearn PoissonRegressor) and the flexible alternative is a tree-based ensemble
(RandomForestRegressor on the native count scale). Hyperparameters are selected
on a deterministic train/validation split.

Final performance/robustness/overfitting/generalization assessment is DEFERRED
to the evaluation responsibility.

Outputs (side effects):
  output/runs/<run_id>/findings/<resp>_<task>.json
  output/runs/<run_id>/evidence/<resp>_<task>/platform_outcome_predictor_set.csv
  output/runs/<run_id>/evidence/<resp>_<task>/platform_outcome_model_artifacts.json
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
from sklearn.linear_model import PoissonRegressor
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from src.responsibilities.predictive_modeling.data_loader import (
    CANDIDATE_OUTCOMES,
    PLATFORM_OUTCOME_FIELDS,
    load_analysis_frame,
)

RANDOM_STATE = 42

# Candidate non-stream platform chart/engagement fields to evaluate.
CANDIDATE_PLATFORM_OUTCOMES: List[str] = [
    "in_spotify_charts",
    "in_apple_charts",
    "in_deezer_charts",
    "in_shazam_charts",
    "in_spotify_playlists",
    "in_apple_playlists",
    "in_deezer_playlists",
]

# Native semantics per candidate field.
NATIVE_SEMANTICS: Dict[str, str] = {
    "in_spotify_charts": "count/rank (bounded non-negative integer chart appearances)",
    "in_apple_charts": "count/rank (bounded non-negative integer chart appearances)",
    "in_deezer_charts": "count/rank (bounded non-negative integer chart appearances)",
    "in_shazam_charts": "count/rank (non-negative integer chart appearances)",
    "in_spotify_playlists": "count (non-negative integer playlist inclusion count)",
    "in_apple_playlists": "count (non-negative integer playlist inclusion count)",
    "in_deezer_playlists": "count (non-negative integer playlist inclusion count)",
}

# Preferred outcome aligned with T1's alternative recommendation.
PREFERRED_OUTCOME = "in_spotify_playlists"

IDENTIFIER_FIELDS = {"track_name", "artist_name"}


def _dedupe(cols: List[str]) -> List[str]:
    seen = set()
    out = []
    for c in cols:
        if c not in seen:
            seen.add(c)
            out.append(c)
    return out


def _dedupe_frame_columns(frame: pd.DataFrame) -> pd.DataFrame:
    if frame.columns.duplicated().any():
        frame = frame.loc[:, ~frame.columns.duplicated()].copy()
    return frame


def _read_dependency_findings(run_id: str) -> Dict:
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


def select_alternative_platform_outcome(frame: pd.DataFrame) -> Dict:
    """Profile candidate non-stream platform outcomes and select one.

    Reports observed dtype, non-missing/missing counts and pct, unique count,
    observed min/max, and native semantics for each candidate. Selects the
    preferred outcome (in_spotify_playlists) when present and fully covered,
    otherwise the first fully-covered candidate. No derived targets constructed.
    """
    frame = _dedupe_frame_columns(frame)
    n_rows = int(len(frame))
    profiles: List[Dict] = []
    for field in CANDIDATE_PLATFORM_OUTCOMES:
        if field not in frame.columns:
            profiles.append({
                "outcome_field": field,
                "present": False,
                "native_semantics": NATIVE_SEMANTICS.get(field, "unknown"),
            })
            continue
        s = frame[field]
        non_missing = int(s.notna().sum())
        missing = int(s.isna().sum())
        missing_pct = round(100.0 * missing / n_rows, 4) if n_rows else None
        numeric = pd.to_numeric(s, errors="coerce")
        profiles.append({
            "outcome_field": field,
            "present": True,
            "observed_dtype": str(s.dtype),
            "non_missing_count": non_missing,
            "missing_count": missing,
            "missing_pct": missing_pct,
            "unique_count": int(s.nunique(dropna=True)),
            "observed_min": float(numeric.min()) if numeric.notna().any() else None,
            "observed_max": float(numeric.max()) if numeric.notna().any() else None,
            "native_semantics": NATIVE_SEMANTICS.get(field, "unknown"),
        })

    # Selection: prefer PREFERRED_OUTCOME if present and fully covered.
    selected = None
    rationale = ""
    pref = next((p for p in profiles if p["outcome_field"] == PREFERRED_OUTCOME and p.get("present")), None)
    if pref is not None and pref.get("missing_count", 1) == 0:
        selected = PREFERRED_OUTCOME
        rationale = (
            "Selected in_spotify_playlists: aligned with T1's alternative recommendation, "
            "full coverage (no missing), wide non-negative integer count range, and "
            "interpretable as playlist reach. Native count semantics retained (no derived target)."
        )
    else:
        for p in profiles:
            if p.get("present") and p.get("missing_count", 1) == 0:
                selected = p["outcome_field"]
                rationale = (
                    f"Preferred outcome unavailable/not fully covered; selected {selected} "
                    "as first fully-covered non-stream platform outcome. Native semantics retained."
                )
                break
    if selected is None:
        raise RuntimeError("No fully-covered non-stream platform outcome available.")

    return {
        "selected_outcome": selected,
        "native_semantics": NATIVE_SEMANTICS.get(selected, "unknown"),
        "selection_rationale": rationale,
        "candidate_profiles": profiles,
        "n_rows": n_rows,
    }


def build_platform_outcome_predictor_set(frame: pd.DataFrame, outcome: str) -> Dict[str, List[str]]:
    """Assemble leakage-aware predictor list grouped by source for the outcome.

    Excludes the selected outcome and all other platform engagement fields
    (direct components / contemporaneous proxies -> leakage). Categorical
    predictors handled via one-hot encoding; missingness via imputation.
    """
    frame = _dedupe_frame_columns(frame)
    cols = list(frame.columns)

    def present(cands: List[str]) -> List[str]:
        return _dedupe([
            c for c in cands
            if c in cols and c not in PLATFORM_OUTCOME_FIELDS
            and c not in IDENTIFIER_FIELDS and c != outcome
        ])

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
    # All platform engagement fields are outcomes/proxies -> no non-leaking ones.
    groups["non-leaking platform indicators"] = []
    return groups


def _leakage_records(frame: pd.DataFrame, outcome: str, groups: Dict[str, List[str]]) -> List[Dict[str, str]]:
    records: List[Dict[str, str]] = []
    predictor_to_group: Dict[str, str] = {}
    for g, cols in groups.items():
        for c in cols:
            predictor_to_group.setdefault(c, g)

    for c in _dedupe([c for cols in groups.values() for c in cols]):
        records.append({
            "predictor": c,
            "source_group": predictor_to_group[c],
            "role": "predictor",
            "rationale": "Leakage-safe predictor available prior to/independent of the platform outcome.",
        })

    for c in CANDIDATE_PLATFORM_OUTCOMES:
        if c in frame.columns:
            if c == outcome:
                why = "Selected target outcome; must never be used as a predictor."
            else:
                why = "Platform engagement field; direct component/contemporaneous proxy of the selected platform outcome (leakage risk)."
            records.append({
                "predictor": c,
                "source_group": "non-leaking platform indicators",
                "role": "excluded-leakage",
                "rationale": why,
            })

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
        ("onehot", OneHotEncoder(handle_unknown="ignore", sparse_output=False)),
    ])
    return ColumnTransformer([
        ("num", num_pipe, numeric_cols),
        ("cat", cat_pipe, cat_cols),
    ])


def _xy(frame: pd.DataFrame, predictors: List[str], outcome: str) -> Tuple[pd.DataFrame, pd.Series]:
    df = _dedupe_frame_columns(frame).dropna(subset=[outcome]).copy()
    X = df[predictors].copy()
    y = df[outcome].astype(float)
    return X, y


def _select_hyperparameters(frame: pd.DataFrame, predictors: List[str], outcome: str) -> Dict:
    X, y = _xy(frame, predictors, outcome)
    X_tr, X_val, y_tr, y_val = train_test_split(
        X, y, test_size=0.2, random_state=RANDOM_STATE
    )
    # Poisson GLM alpha grid (L2 regularization strength).
    poisson_grid = [0.0, 0.001, 0.01, 0.1]
    poisson_scores = {}
    for a in poisson_grid:
        pipe = Pipeline([("pre", _build_preprocessor(X_tr)),
                         ("model", PoissonRegressor(alpha=a, max_iter=1000))])
        try:
            pipe.fit(X_tr, y_tr)
            # Negative mean Poisson deviance (higher is better).
            pred = pipe.predict(X_val)
            pred = np.clip(pred, 1e-9, None)
            dev = float(np.mean(2.0 * (y_val * np.log(np.clip(y_val, 1e-9, None) / pred) - (y_val - pred))))
            poisson_scores[a] = -dev
        except Exception as e:  # pragma: no cover
            poisson_scores[a] = float("-inf")
    best_poisson = max(poisson_scores, key=poisson_scores.get)

    rf_grid = [
        {"n_estimators": 200, "max_depth": None, "min_samples_leaf": 1},
        {"n_estimators": 200, "max_depth": 12, "min_samples_leaf": 2},
    ]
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
        "split": {"test_size": 0.2, "random_state": RANDOM_STATE,
                  "n_train": int(len(X_tr)), "n_val": int(len(X_val))},
        "poisson_grid": poisson_grid,
        "poisson_val_neg_deviance": poisson_scores,
        "best_poisson_alpha": best_poisson,
        "rf_grid": rf_grid,
        "rf_val_r2": rf_scores,
        "best_rf_params": best_rf,
    }


def fit_platform_outcome_baseline(frame: pd.DataFrame, predictors: List[str], outcome: str, alpha: float) -> Pipeline:
    """Fit interpretable regularized count regression (Poisson GLM, L2)."""
    X, y = _xy(frame, predictors, outcome)
    pipe = Pipeline([("pre", _build_preprocessor(X)),
                     ("model", PoissonRegressor(alpha=alpha, max_iter=1000))])
    pipe.fit(X, y)
    return pipe


def fit_platform_outcome_flexible_alternative(frame: pd.DataFrame, predictors: List[str], outcome: str, params: Dict) -> Pipeline:
    """Fit flexible tree-based ensemble on the native count scale."""
    X, y = _xy(frame, predictors, outcome)
    pipe = Pipeline([("pre", _build_preprocessor(X)),
                     ("model", RandomForestRegressor(random_state=RANDOM_STATE, n_jobs=-1, **params))])
    pipe.fit(X, y)
    return pipe


def persist_platform_outcome_model_artifacts(models: Dict[str, Pipeline], evidence_dir: str) -> Dict[str, str]:
    os.makedirs(evidence_dir, exist_ok=True)
    paths = {}
    for model_id, model in models.items():
        p = os.path.join(evidence_dir, f"{model_id}.joblib")
        joblib.dump(model, p)
        paths[model_id] = p
    return paths


def run_platform_outcome_model_development(run_id: str, responsibility_id: str, task_id: str) -> Dict:
    dependency_findings = _read_dependency_findings(run_id)
    frame = load_analysis_frame()

    selection = select_alternative_platform_outcome(frame)
    outcome = selection["selected_outcome"]

    groups = build_platform_outcome_predictor_set(frame, outcome)
    predictors = _dedupe([c for cols in groups.values() for c in cols])
    assert outcome not in predictors, "selected outcome must not be a predictor"

    leakage_records = _leakage_records(frame, outcome, groups)

    findings_dir = os.path.join("output", "runs", run_id, "findings")
    evidence_dir = os.path.join("output", "runs", run_id, "evidence", f"{responsibility_id}_{task_id}")
    os.makedirs(findings_dir, exist_ok=True)
    os.makedirs(evidence_dir, exist_ok=True)

    # E01 predictor set CSV
    e01_path = os.path.join(evidence_dir, "platform_outcome_predictor_set.csv")
    pd.DataFrame(leakage_records, columns=["predictor", "source_group", "role", "rationale"]).to_csv(e01_path, index=False)

    # Hyperparameter selection
    hp = _select_hyperparameters(frame, predictors, outcome)

    # Fit final models on full data with chosen hyperparameters
    baseline = fit_platform_outcome_baseline(frame, predictors, outcome, hp["best_poisson_alpha"])
    flexible = fit_platform_outcome_flexible_alternative(frame, predictors, outcome, hp["best_rf_params"])

    artifact_paths = persist_platform_outcome_model_artifacts(
        {"platform_outcome_poisson_baseline": baseline,
         "platform_outcome_random_forest_alternative": flexible},
        evidence_dir,
    )

    split_desc = hp["split"]
    e02_records = [
        {
            "selected_outcome": outcome,
            "target_semantics": selection["native_semantics"],
            "model_id": "platform_outcome_poisson_baseline",
            "model_family": "regularized_count_regression_poisson_glm",
            "role": "interpretable_baseline",
            "artifact_path": artifact_paths["platform_outcome_poisson_baseline"],
            "hyperparameter_selection_procedure": f"Grid over alpha={hp['poisson_grid']} scored by validation negative Poisson deviance on deterministic split; best alpha={hp['best_poisson_alpha']}.",
            "train_validation_split": split_desc,
            "final_performance_deferred": True,
        },
        {
            "selected_outcome": outcome,
            "target_semantics": selection["native_semantics"],
            "model_id": "platform_outcome_random_forest_alternative",
            "model_family": "tree_based_ensemble_random_forest",
            "role": "flexible_alternative",
            "artifact_path": artifact_paths["platform_outcome_random_forest_alternative"],
            "hyperparameter_selection_procedure": f"Grid over {hp['rf_grid']} scored by validation R^2; best params={hp['best_rf_params']}.",
            "train_validation_split": split_desc,
            "final_performance_deferred": True,
        },
    ]
    e02_path = os.path.join(evidence_dir, "platform_outcome_model_artifacts.json")
    with open(e02_path, "w") as f:
        json.dump(e02_records, f, indent=2)

    # Observed counts for the selected outcome
    s = frame[outcome]
    n_rows = int(len(frame))
    outcome_missing = int(s.isna().sum())
    outcome_unique = int(s.nunique(dropna=True))
    numeric = pd.to_numeric(s, errors="coerce")

    finding = {
        "responsibility_id": responsibility_id,
        "task_id": task_id,
        "run_id": run_id,
        "selected_outcome": outcome,
        "target_semantics": selection["native_semantics"],
        "selection_rationale": selection["selection_rationale"],
        "candidate_profiles": selection["candidate_profiles"],
        "fitted_models": [
            {"model_id": "platform_outcome_poisson_baseline",
             "model_family": "regularized_count_regression_poisson_glm",
             "role": "interpretable_baseline",
             "chosen_hyperparameters": {"alpha": hp["best_poisson_alpha"]},
             "artifact_path": artifact_paths["platform_outcome_poisson_baseline"]},
            {"model_id": "platform_outcome_random_forest_alternative",
             "model_family": "tree_based_ensemble_random_forest",
             "role": "flexible_alternative",
             "chosen_hyperparameters": hp["best_rf_params"],
             "artifact_path": artifact_paths["platform_outcome_random_forest_alternative"]},
        ],
        "model_assumptions": [
            "Count outcome modeled on native non-negative integer scale via log link (Poisson GLM baseline).",
            "Poisson mean-variance structure; overdispersion may be present (noted as limitation).",
            "Tree ensemble relaxes linearity and distributional assumptions.",
            "Observations are independent songs; predictors measured without material error.",
            "No causal interpretation implied.",
        ],
        "predictor_set": {
            "grouped_by_source": groups,
            "n_predictors": len(predictors),
            "selected_outcome_excluded": True,
        },
        "leakage_handling": {
            "excluded_leakage_fields": [c for c in CANDIDATE_PLATFORM_OUTCOMES if c in frame.columns],
            "rationale": "All platform engagement fields are direct components or contemporaneous proxies of the selected platform outcome and are excluded from predictors.",
            "retained_platform_indicators": [],
        },
        "train_validation_and_selection": {
            "split": split_desc,
            "poisson_grid": hp["poisson_grid"],
            "best_poisson_alpha": hp["best_poisson_alpha"],
            "rf_grid": hp["rf_grid"],
            "best_rf_params": hp["best_rf_params"],
            "note": "Validation metrics used only for hyperparameter selection; not reported as final performance.",
        },
        "final_performance_deferred": True,
        "deferral_statement": "Final performance, robustness, overfitting, and generalization assessment are DEFERRED to the evaluation responsibility.",
        "observed_counts": {
            "n_rows": n_rows,
            "selected_outcome_missing_count": outcome_missing,
            "selected_outcome_unique_count": outcome_unique,
            "selected_outcome_observed_min": float(numeric.min()) if numeric.notna().any() else None,
            "selected_outcome_observed_max": float(numeric.max()) if numeric.notna().any() else None,
            "in_shazam_charts_missing_count": int(frame["in_shazam_charts"].isna().sum()) if "in_shazam_charts" in frame.columns else None,
        },
        "profile_discrepancy_notes": [
            "Observed values reported from actual loaded analysis frame; chart fields differ in ranges/cardinality as expected.",
        ],
        "dependency_findings": dependency_findings,
        "evidence_artifacts": [
            {"artifact_id": f"{responsibility_id}_{task_id}_E01", "path": e01_path, "format": "csv",
             "description": "Full predictor list with role/source_group/rationale including excluded-leakage platform fields.",
             "columns": ["predictor", "source_group", "role", "rationale"],
             "purpose": "Detailed supporting evidence for leakage-aware predictor use."},
            {"artifact_id": f"{responsibility_id}_{task_id}_E02", "path": e02_path, "format": "json",
             "description": "Manifest of fitted model artifacts with selection procedure and split.",
             "columns": ["selected_outcome", "target_semantics", "model_id", "model_family", "artifact_path", "final_performance_deferred"],
             "purpose": "Machine-readable manifest supporting model artifact documentation and reproducibility."},
        ],
        "model_artifact_paths": artifact_paths,
        "limitations": [
            "Analysis frame contains duplicate one-hot key columns; deduplicated in predictor set.",
            "No non-leaking platform indicators remain after excluding all platform engagement fields.",
            "Poisson GLM assumes mean-variance equality; overdispersion may be present.",
            "Final performance/robustness/generalization not assessed here (deferred to evaluation).",
            _dependency_limitation(dependency_findings),
        ],
        "errors": [],
    }

    findings_path = os.path.join(findings_dir, f"{responsibility_id}_{task_id}.json")
    with open(findings_path, "w") as f:
        json.dump(finding, f, indent=2)

    structured_evidence = [
        {
            "artifact_id": f"{responsibility_id}_{task_id}_E01",
            "path": e01_path,
            "format": "csv",
            "description": "Full predictor list for the selected alternative platform outcome with source group and role (predictor or excluded-leakage) with rationale.",
            "columns": ["predictor", "source_group", "role", "rationale"],
            "record_count": len(leakage_records),
            "purpose": "Detailed supporting evidence for predictor documentation for the alternative outcome model.",
        },
        {
            "artifact_id": f"{responsibility_id}_{task_id}_E02",
            "path": e02_path,
            "format": "json",
            "description": "Manifest of fitted model artifacts (interpretable baseline and flexible alternative) for the selected alternative platform outcome, including target semantics, chosen model family, artifact paths, and explicit deferral of final performance assessment.",
            "columns": ["selected_outcome", "target_semantics", "model_id", "model_family", "artifact_path", "final_performance_deferred"],
            "record_count": len(e02_records),
            "purpose": "Machine-readable manifest supporting model artifact documentation and reproducibility for the alternative outcome.",
        },
        {
            "artifact_id": f"{responsibility_id}_{task_id}_M01",
            "path": artifact_paths["platform_outcome_poisson_baseline"],
            "format": "joblib",
            "description": "Fitted interpretable baseline: regularized count regression (Poisson GLM with L2 penalty).",
            "purpose": "Persisted fitted interpretable baseline model artifact for the selected alternative platform outcome.",
        },
        {
            "artifact_id": f"{responsibility_id}_{task_id}_M02",
            "path": artifact_paths["platform_outcome_random_forest_alternative"],
            "format": "joblib",
            "description": "Fitted flexible alternative: tree-based ensemble (RandomForestRegressor) on the native count scale.",
            "purpose": "Persisted fitted flexible alternative model artifact for the selected alternative platform outcome.",
        },
    ]

    return {
        "findings_path": findings_path,
        "evidence_artifacts": structured_evidence,
        "model_artifact_paths": artifact_paths,
    }
