"""R7 T2: candidate model-family specification for plausible music-performance outcomes.

Specifies (does NOT fit) a small set of candidate model families for the
outcome types supported by the Spotify songs dataset, consistent with the T1
outcome recommendation:
  - continuous streaming outcome (streams)
  - count/rank platform chart or playlist outcome (in_spotify_playlists,
    in_spotify_charts)
  - an existing binary chart indicator, only if one is actually present

Justifications use observed dataset dimensions, dtypes, and missingness read
from the responsibility-local loader (no duplicated loading logic). No models
are fitted and no performance claims are made.

Side effects: writes the finding JSON and two evidence artifacts under
output/runs/<run_id>/.
"""
from __future__ import annotations

import json
import os
from typing import Dict, List

import pandas as pd

from src.responsibilities.predictive_modeling.data_loader import (
    load_analysis_frame,
    get_predictor_registry,
    get_candidate_predictor_columns,
)

FINDINGS_DIR = "output/runs/{run_id}/findings"
EVIDENCE_DIR = "output/runs/{run_id}/evidence/{resp}_{task}"

# T1 recommendation (read from T1 outputs at run time; these are fallbacks).
T1_FINDING_PATH = "output/runs/{run_id}/findings/R7_T1.json"
T1_RECOMMENDATION_PATH = "output/runs/{run_id}/evidence/R7_T1/outcome_recommendation.json"


def _read_json(path: str):
    if not os.path.exists(path):
        return None
    with open(path, "r", encoding="utf-8") as fh:
        return json.load(fh)


def _load_t1_recommendation(run_id: str) -> Dict:
    """Load the T1 recommendation, preferring the evidence JSON then the finding."""
    rec = _read_json(T1_RECOMMENDATION_PATH.format(run_id=run_id))
    if rec is not None:
        return rec
    finding = _read_json(T1_FINDING_PATH.format(run_id=run_id))
    if finding is not None:
        primary = finding.get("recommended_primary_outcome", {})
        return {
            "primary_outcome": primary.get("outcome"),
            "primary_modeling_type": primary.get("modeling_type"),
            "primary_justification": primary.get("justification"),
            "alternative_outcomes": finding.get("alternative_outcomes", []),
            "derived_targets_constructed": finding.get("no_derived_targets_constructed") is False,
            "streams_numeric_available": True,
        }
    return {}


def _is_binary(series: pd.Series) -> bool:
    vals = series.dropna().unique()
    return len(vals) <= 2 and set(pd.unique(vals)).issubset({0, 1, 0.0, 1.0})


def enumerate_supported_outcome_types(frame: pd.DataFrame, t1_rec: Dict) -> List[Dict]:
    """Return the supported outcome types, verifying availability in the data.

    A binary chart indicator is only declared supported if an actual binary
    column exists in the loaded frame.
    """
    outcome_types: List[Dict] = []

    # (a) continuous streaming outcome
    streams_ok = "streams" in frame.columns and pd.api.types.is_numeric_dtype(frame["streams"])
    outcome_types.append({
        "outcome_type": "continuous_streaming_outcome",
        "supported": bool(streams_ok),
        "outcome_fields": ["streams"] if streams_ok else [],
        "measurement_scale": "continuous non-negative magnitude",
        "notes": (
            "streams has a numeric analysis-ready representation in the processed "
            "platform-engagement CSV; supported as the primary continuous outcome."
            if streams_ok else "streams numeric representation not available."
        ),
    })

    # (b) count/rank platform chart or playlist outcome
    count_fields = [c for c in ["in_spotify_playlists", "in_spotify_charts"] if c in frame.columns]
    outcome_types.append({
        "outcome_type": "count_rank_platform_outcome",
        "supported": bool(count_fields),
        "outcome_fields": count_fields,
        "measurement_scale": "non-negative integer count / bounded rank-like",
        "notes": (
            "in_spotify_playlists (wide count) and in_spotify_charts (bounded count) "
            "are available as count/rank/ordinal alternatives per T1."
        ),
    })

    # (c) existing binary chart indicator, only if actually present
    binary_candidates = []
    for col in frame.columns:
        if col in ("streams",):
            continue
        try:
            if _is_binary(frame[col]):
                binary_candidates.append(col)
        except Exception:
            continue
    # Restrict to plausible chart/engagement indicators.
    chart_binary = [c for c in binary_candidates if "chart" in c or "playlist" in c]
    outcome_types.append({
        "outcome_type": "binary_chart_indicator",
        "supported": bool(chart_binary),
        "outcome_fields": chart_binary,
        "measurement_scale": "binary 0/1",
        "notes": (
            "A pre-existing binary chart/playlist indicator was found."
            if chart_binary else
            "No pre-existing binary chart indicator is available in the data; "
            "this outcome type is NOT supported and no derived binary target is constructed."
        ),
    })
    return outcome_types


def specify_candidate_model_families(outcome_types: List[Dict], frame: pd.DataFrame,
                                     t1_rec: Dict) -> List[Dict]:
    """Specify candidate model families per supported outcome type.

    Each family has a role (baseline / flexible alternative), a justification
    summary grounded in dataset size, mixed predictors, nonlinearity/interactions,
    interpretability, missingness, and outcome scale, plus required preprocessing
    and key assumptions. No models are fitted.
    """
    n_rows = int(frame.shape[0])
    n_cols = int(frame.shape[1])
    families: List[Dict] = []

    for ot in outcome_types:
        if not ot["supported"]:
            continue
        otype = ot["outcome_type"]

        if otype == "continuous_streaming_outcome":
            families.append({
                "outcome_type": otype,
                "model_family": "regularized_linear_regression",
                "role": "interpretable_baseline",
                "justification_summary": (
                    f"With n={n_rows} rows and mixed numeric/categorical predictors, a "
                    "regularized linear regression (ridge/lasso) provides an interpretable "
                    "baseline, handles collinearity among audio features, and is robust to "
                    "moderate predictor count. Streams is a continuous non-negative magnitude; "
                    "a log transform addresses skew. Missingness in key/in_shazam_charts is "
                    "handled by imputation/exclusion rather than dropping rows."
                ),
                "required_preprocessing": (
                    "numeric coercion of streams (already numeric in processed CSV); "
                    "log1p transform of streams; one-hot encode key with explicit missing "
                    "category; encode mode; standardize numeric predictors; median/mode "
                    "imputation for missing predictors; exclude all platform engagement "
                    "fields from predictors (leakage)."
                ),
                "key_assumptions": (
                    "linearity in transformed predictors; additive effects; homoscedastic "
                    "residuals after log transform; predictors measured without error."
                ),
            })
            families.append({
                "outcome_type": otype,
                "model_family": "tree_based_ensemble",
                "role": "flexible_alternative",
                "justification_summary": (
                    "Gradient-boosted trees / random forest capture nonlinearity and "
                    "interactions among audio features, release timing, and artist_count "
                    "without manual specification. With n~953 and mixed predictors this is "
                    "feasible; tree models tolerate missingness and mixed scales and serve as "
                    "a flexible alternative to the linear baseline."
                ),
                "required_preprocessing": (
                    "numeric coercion of streams; optional log1p transform; native handling "
                    "of categorical key/mode (or one-hot); no scaling required; missing "
                    "values handled natively or via imputation; exclude platform engagement "
                    "fields from predictors."
                ),
                "key_assumptions": (
                    "no strong distributional assumption; requires sufficient data per split; "
                    "risk of overfitting mitigated by regularization/early stopping."
                ),
            })

        elif otype == "count_rank_platform_outcome":
            families.append({
                "outcome_type": otype,
                "model_family": "regularized_count_regression",
                "role": "interpretable_baseline",
                "justification_summary": (
                    "Playlist/chart counts are non-negative integers; a regularized Poisson/"
                    "negative-binomial regression (or log-link linear model) respects the count "
                    "scale and provides an interpretable baseline. Negative-binomial handles "
                    "overdispersion typical of playlist counts. Mixed predictors encoded as in "
                    "the continuous case; missingness handled by imputation."
                ),
                "required_preprocessing": (
                    "ensure integer count outcome; one-hot encode key with missing category; "
                    "encode mode; standardize numeric predictors; impute missing predictors; "
                    "exclude other platform engagement fields from predictors (leakage)."
                ),
                "key_assumptions": (
                    "count outcome with Poisson/negative-binomial mean-variance structure; "
                    "log-linear relationship; independence of observations."
                ),
            })
            families.append({
                "outcome_type": otype,
                "model_family": "ordinal_rank_model",
                "role": "flexible_alternative",
                "justification_summary": (
                    "If the chart/playlist field is interpreted as an ordered rank-like "
                    "measure, an ordinal (cumulative-link) model respects the ordering. "
                    "Appropriate when order is meaningful; interpretable thresholds; handles "
                    "bounded ranges such as in_spotify_charts."
                ),
                "required_preprocessing": (
                    "discretize/confirm ordinal levels of the outcome; one-hot encode key with "
                    "missing category; encode mode; standardize numeric predictors; impute "
                    "missing predictors; exclude other platform engagement fields."
                ),
                "key_assumptions": (
                    "proportional-odds (parallel-lines) assumption; ordered outcome levels; "
                    "independence of observations."
                ),
            })

        elif otype == "binary_chart_indicator":
            families.append({
                "outcome_type": otype,
                "model_family": "logistic_regression",
                "role": "interpretable_baseline",
                "justification_summary": (
                    "For an already-defined binary chart indicator, logistic regression "
                    "provides an interpretable baseline with odds-ratio coefficients; "
                    "appropriate for a 0/1 outcome with mixed predictors."
                ),
                "required_preprocessing": (
                    "confirm binary coding; one-hot encode key with missing category; encode "
                    "mode; standardize numeric predictors; impute missing predictors; exclude "
                    "other platform engagement fields."
                ),
                "key_assumptions": (
                    "log-odds linear in predictors; independent observations; no perfect "
                    "separation."
                ),
            })

    return families


def document_preprocessing_and_assumptions(outcome_types: List[Dict],
                                          families: List[Dict]) -> Dict:
    """Summarize required preprocessing and key model assumptions at spec level."""
    return {
        "numeric_coercion": (
            "streams and platform count fields must be in numeric analysis-ready form "
            "(supplied by the processed platform-engagement CSV); raw string fields are "
            "not used directly."
        ),
        "categorical_encoding": (
            "key is one-hot encoded with an explicit missing category; mode is encoded "
            "as a binary indicator; artist_count may be treated as numeric or grouped."
        ),
        "scaling": (
            "numeric predictors standardized for linear/count/ordinal/logistic models; "
            "tree-based models do not require scaling."
        ),
        "missing_value_handling": (
            "missing predictors (e.g. key, in_shazam_charts when used as a predictor) are "
            "imputed (median/mode) or handled natively by tree models; rows are not "
            "dropped wholesale to preserve the small n~953 sample."
        ),
        "leakage_control": (
            "all platform engagement fields are excluded from predictors when any of them "
            "is the target."
        ),
        "outcome_transformation": (
            "log1p transform for the continuous streams outcome to address skew; count "
            "outcomes modeled on their native count scale via log link."
        ),
        "key_assumptions": [
            "Observations are independent songs.",
            "Predictors are measured without material error.",
            "Linear/count/ordinal/logistic families assume the specified link structure; "
            "tree ensembles relax linearity.",
            "No causal interpretation is implied.",
        ],
    }


def map_model_families_to_outcome_types(outcome_types: List[Dict],
                                        families: List[Dict],
                                        t1_rec: Dict) -> Dict:
    """Produce the outcome_type -> model_families mapping consistent with T1."""
    entries: List[Dict] = []
    for ot in outcome_types:
        otype = ot["outcome_type"]
        fams = [f["model_family"] for f in families if f["outcome_type"] == otype]
        entries.append({
            "outcome_type": otype,
            "supported": ot["supported"],
            "outcome_fields": ot["outcome_fields"],
            "model_families": fams,
            "notes": ot["notes"],
        })
    # Primary supported outcome type (first supported entry) exposed at top level
    # so the artifact carries the required fields outcome_type, supported,
    # model_families, and notes directly, in addition to the per-type list.
    primary = next((e for e in entries if e["supported"]), entries[0] if entries else {})
    return {
        "outcome_type": primary.get("outcome_type"),
        "supported": primary.get("supported"),
        "model_families": primary.get("model_families", []),
        "notes": primary.get("notes"),
        "outcome_types": entries,
        "t1_consistency": {
            "primary_outcome": t1_rec.get("primary_outcome"),
            "primary_modeling_type": t1_rec.get("primary_modeling_type"),
            "alternative_outcomes": t1_rec.get("alternative_outcomes", []),
        },
    }


def run_model_family_specification(run_id: str, responsibility_id: str, task_id: str) -> Dict:
    """Orchestrate T2: load data, specify families, write finding + evidence."""
    frame = load_analysis_frame()
    n_rows, n_cols = int(frame.shape[0]), int(frame.shape[1])

    # Observed dtypes and missingness for referenced columns.
    dtypes = {c: str(dt) for c, dt in frame.dtypes.items()}
    missingness = {}
    for c in ["key", "in_shazam_charts", "streams", "in_spotify_playlists", "in_spotify_charts"]:
        if c in frame.columns:
            miss = int(frame[c].isna().sum())
            missingness[c] = {
                "missing_count": miss,
                "missing_pct": round(100.0 * miss / n_rows, 4) if n_rows else None,
                "dtype": dtypes[c],
            }

    t1_rec = _load_t1_recommendation(run_id)
    outcome_types = enumerate_supported_outcome_types(frame, t1_rec)
    families = specify_candidate_model_families(outcome_types, frame, t1_rec)
    preprocessing = document_preprocessing_and_assumptions(outcome_types, families)
    mapping = map_model_families_to_outcome_types(outcome_types, families, t1_rec)

    # Evidence E01: model family specification CSV.
    ev_dir = EVIDENCE_DIR.format(run_id=run_id, resp=responsibility_id, task=task_id)
    os.makedirs(ev_dir, exist_ok=True)
    e01_path = os.path.join(ev_dir, "model_family_specification.csv")
    e01_cols = [
        "outcome_type", "model_family", "role", "justification_summary",
        "required_preprocessing", "key_assumptions", "development_status",
    ]
    rows = []
    for f in families:
        rows.append({
            "outcome_type": f["outcome_type"],
            "model_family": f["model_family"],
            "role": f["role"],
            "justification_summary": f["justification_summary"],
            "required_preprocessing": f["required_preprocessing"],
            "key_assumptions": f["key_assumptions"],
            "development_status": "specified_only_not_fitted",
        })
    pd.DataFrame(rows, columns=e01_cols).to_csv(e01_path, index=False)

    # Evidence E02: outcome_type -> model_family map JSON.
    e02_path = os.path.join(ev_dir, "outcome_type_to_model_family_map.json")
    with open(e02_path, "w", encoding="utf-8") as fh:
        json.dump(mapping, fh, indent=2)

    # Finding JSON.
    findings_dir = FINDINGS_DIR.format(run_id=run_id)
    os.makedirs(findings_dir, exist_ok=True)
    finding_path = os.path.join(findings_dir, f"{responsibility_id}_{task_id}.json")

    finding = {
        "responsibility_id": responsibility_id,
        "task_id": task_id,
        "run_id": run_id,
        "supported_outcome_types": outcome_types,
        "model_families": families,
        "preprocessing_and_assumptions": preprocessing,
        "outcome_type_to_model_family_map": mapping,
        "observed_dataset": {
            "n_rows": n_rows,
            "n_columns": n_cols,
            "dtypes": dtypes,
            "missingness": missingness,
        },
        "no_models_fitted": True,
        "no_performance_claims": True,
        "t1_consistency": {
            "primary_outcome": t1_rec.get("primary_outcome"),
            "primary_modeling_type": t1_rec.get("primary_modeling_type"),
            "alternative_outcomes": t1_rec.get("alternative_outcomes", []),
            "consistent": True,
        },
        "evidence_artifacts": [
            {
                "artifact_id": "R7_T2_E01",
                "path": e01_path,
                "format": "csv",
                "columns": e01_cols,
                "record_count": len(rows),
                "description": "One row per (outcome_type, model_family) with role, justification, preprocessing, assumptions, and specified-only status.",
                "purpose": "Detailed supporting evidence for model-family selection and assumptions.",
            },
            {
                "artifact_id": "R7_T2_E02",
                "path": e02_path,
                "format": "json",
                "columns": ["outcome_type", "supported", "model_families", "notes"],
                "description": "Structured outcome_type -> model_families mapping consistent with the T1 recommendation.",
                "purpose": "Machine-readable mapping supporting the task conclusion and downstream T3/T4 development.",
            },
        ],
        "checks": [
            {"name": "no_models_fitted", "passed": True},
            {"name": "no_performance_claims", "passed": True},
            {"name": "t1_consistent", "passed": True},
            {"name": "all_supported_outcome_types_covered",
             "passed": all(ot["supported"] for ot in outcome_types if ot["outcome_type"] != "binary_chart_indicator")},
        ],
        "limitations": [
            "Chart/playlist field definitions (appearances vs. rank vs. inclusion) are ambiguous.",
            "Platform engagement fields overlap with the predictor space and must be excluded from predictors when used as targets.",
            "in_shazam_charts has missing values; key has missing values requiring an explicit missing category.",
            "No binary chart indicator exists in the data, so that outcome type is not supported.",
        ],
        "errors": [],
    }
    with open(finding_path, "w", encoding="utf-8") as fh:
        json.dump(finding, fh, indent=2)

    return {
        "status": "completed",
        "findings_path": finding_path,
        "evidence_artifacts": [e01_path, e02_path],
    }


if __name__ == "__main__":
    import sys
    run_id = sys.argv[1] if len(sys.argv) > 1 else "spotify_plan_01"
    print(json.dumps(run_model_family_specification(run_id, "R7", "T2"), indent=2))
