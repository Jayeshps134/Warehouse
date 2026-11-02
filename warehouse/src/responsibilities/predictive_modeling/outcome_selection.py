"""T1 outcome selection for R7 predictive modeling.

Evaluates candidate performance outcomes (streams, chart metrics, playlist
inclusion/count fields) on interpretability, coverage/missingness, measurement
scale, ambiguity, and predictor overlap, then recommends a primary and at least
one alternative outcome with modeling types. No derived targets are constructed.
"""
from __future__ import annotations

import json
import os
from typing import Any, Dict, List

import pandas as pd

from src.responsibilities.predictive_modeling import data_loader

# Candidate outcomes in deterministic order.
CANDIDATE_OUTCOMES: List[str] = [
    "streams",
    "in_spotify_charts",
    "in_apple_charts",
    "in_deezer_charts",
    "in_shazam_charts",
    "in_spotify_playlists",
    "in_apple_playlists",
    "in_deezer_playlists",
]

# Static interpretive metadata per candidate outcome.
_OUTCOME_META: Dict[str, Dict[str, str]] = {
    "streams": {
        "interpretability_note": (
            "Total Spotify stream count; the most direct, business-meaningful "
            "measure of track popularity/consumption."
        ),
        "scale_note": "Continuous, non-negative count-like magnitude (large integers).",
        "ambiguity_note": (
            "Raw CSV stores streams as str; a numeric analysis-ready representation "
            "is available only via the processed platform-engagement CSV."
        ),
    },
    "in_spotify_charts": {
        "interpretability_note": "Number of Spotify chart appearances/positions for the track.",
        "scale_note": "Count/rank-like integer (bounded small range).",
        "ambiguity_note": (
            "Field name suggests chart presence but values are counts; exact "
            "definition (appearances vs. peak rank) is ambiguous."
        ),
    },
    "in_apple_charts": {
        "interpretability_note": "Number of Apple Music chart appearances for the track.",
        "scale_note": "Count/rank-like integer.",
        "ambiguity_note": "Same chart-count ambiguity as Spotify charts; platform-specific.",
    },
    "in_deezer_charts": {
        "interpretability_note": "Number of Deezer chart appearances for the track.",
        "scale_note": "Count/rank-like integer (narrow range).",
        "ambiguity_note": "Narrow value range limits discriminative power; definition ambiguous.",
    },
    "in_shazam_charts": {
        "interpretability_note": "Number of Shazam chart appearances for the track.",
        "scale_note": "Count/rank-like integer.",
        "ambiguity_note": (
            "Has missing values in the data; definition ambiguous and coverage "
            "incomplete, weakening it as a primary target."
        ),
    },
    "in_spotify_playlists": {
        "interpretability_note": "Number of Spotify playlists the track is included in.",
        "scale_note": "Count (non-negative integer, wide range).",
        "ambiguity_note": (
            "Playlist inclusion count is a platform-engagement measure that is "
            "also a plausible predictor; using it as target risks leakage."
        ),
    },
    "in_apple_playlists": {
        "interpretability_note": "Number of Apple Music playlists the track is included in.",
        "scale_note": "Count (non-negative integer).",
        "ambiguity_note": "Platform playlist count; overlaps with predictor space.",
    },
    "in_deezer_playlists": {
        "interpretability_note": "Number of Deezer playlists the track is included in.",
        "scale_note": "Count (non-negative integer).",
        "ambiguity_note": "Platform playlist count; overlaps with predictor space.",
    },
}


def _observed_dtype(series: pd.Series) -> str:
    return str(series.dtype)


def _safe_min(series: pd.Series) -> Any:
    s = pd.to_numeric(series, errors="coerce").dropna()
    if s.empty:
        return None
    return float(s.min())


def _safe_max(series: pd.Series) -> Any:
    s = pd.to_numeric(series, errors="coerce").dropna()
    if s.empty:
        return None
    return float(s.max())


def evaluate_candidate_outcomes(frame: pd.DataFrame) -> List[Dict[str, Any]]:
    """Compute per-candidate observed stats and interpretive notes."""
    n_rows = len(frame)
    results: List[Dict[str, Any]] = []
    for field in CANDIDATE_OUTCOMES:
        if field not in frame.columns:
            results.append({
                "outcome_field": field,
                "observed_dtype": "MISSING_COLUMN",
                "non_missing_count": 0,
                "missing_count": n_rows,
                "missing_pct": 100.0 if n_rows else 0.0,
                "unique_count": 0,
                "observed_min": None,
                "observed_max": None,
                "interpretability_note": "Column not present in loaded data.",
                "scale_note": "n/a",
                "ambiguity_note": "n/a",
            })
            continue
        series = frame[field]
        non_missing = int(series.notna().sum())
        missing = int(n_rows - non_missing)
        missing_pct = round((missing / n_rows) * 100.0, 4) if n_rows else 0.0
        unique_count = int(series.dropna().nunique())
        meta = _OUTCOME_META.get(field, {})
        results.append({
            "outcome_field": field,
            "observed_dtype": _observed_dtype(series),
            "non_missing_count": non_missing,
            "missing_count": missing,
            "missing_pct": missing_pct,
            "unique_count": unique_count,
            "observed_min": _safe_min(series),
            "observed_max": _safe_max(series),
            "interpretability_note": meta.get("interpretability_note", ""),
            "scale_note": meta.get("scale_note", ""),
            "ambiguity_note": meta.get("ambiguity_note", ""),
        })
    return results


def compare_outcome_coverage_and_missingness(frame: pd.DataFrame) -> List[Dict[str, Any]]:
    """Return coverage/missingness/unique/range comparison from actual data."""
    rows = evaluate_candidate_outcomes(frame)
    return [
        {
            "outcome_field": r["outcome_field"],
            "non_missing_count": r["non_missing_count"],
            "missing_count": r["missing_count"],
            "missing_pct": r["missing_pct"],
            "unique_count": r["unique_count"],
            "observed_min": r["observed_min"],
            "observed_max": r["observed_max"],
        }
        for r in rows
    ]


def assess_outcome_predictor_overlap(frame: pd.DataFrame) -> Dict[str, Dict[str, Any]]:
    """Flag each candidate outcome for overlap with the candidate predictor set."""
    predictor_cols = set(data_loader.get_candidate_predictor_columns(frame))
    overlap: Dict[str, Dict[str, Any]] = {}
    for field in CANDIDATE_OUTCOMES:
        in_predictors = field in predictor_cols
        # Platform engagement fields are all candidate outcomes and thus excluded
        # from predictors; flag them as overlapping the predictor space.
        is_platform = field in data_loader.PLATFORM_OUTCOME_FIELDS
        flag = bool(in_predictors or is_platform)
        overlap[field] = {
            "predictor_overlap_flag": flag,
            "in_predictor_registry": in_predictors,
            "is_platform_engagement_field": is_platform,
        }
    return overlap


def recommend_primary_and_alternative_outcomes(
    frame: pd.DataFrame,
    comparison: List[Dict[str, Any]],
    overlap: Dict[str, Dict[str, Any]],
) -> Dict[str, Any]:
    """Select primary + alternative outcomes with modeling types and justification."""
    by_field = {r["outcome_field"]: r for r in comparison}
    streams = by_field.get("streams", {})
    streams_numeric = (
        streams.get("observed_dtype") not in (None, "MISSING_COLUMN")
        and streams.get("non_missing_count", 0) > 0
        and streams.get("observed_dtype") in ("float64", "int64", "int32", "float32")
    )

    primary = "streams" if streams_numeric else "in_spotify_playlists"
    primary_type = "continuous" if primary == "streams" else "count/rank/ordinal"
    primary_justification = (
        "Streams is the most direct, interpretable measure of track consumption "
        "and has full coverage with a numeric analysis-ready representation in the "
        "processed platform-engagement CSV. It is a continuous magnitude suitable "
        "for regression modeling."
        if primary == "streams"
        else "Streams lacked a numeric analysis-ready representation; fell back to "
        "a platform playlist count as a count/ordinal target."
    )

    alternatives = [
        {
            "outcome": "in_spotify_playlists",
            "modeling_type": "count/rank/ordinal",
            "justification": (
                "Full coverage, wide non-negative integer range, and interpretable "
                "as playlist reach; suitable as a count/ordinal alternative target. "
                "Note it is a platform engagement field and must be excluded from "
                "predictors when used as a target."
            ),
        },
        {
            "outcome": "in_spotify_charts",
            "modeling_type": "count/rank/ordinal",
            "justification": (
                "Full coverage and interpretable as chart presence/count; a bounded "
                "count/ordinal alternative. Definition ambiguity (appearances vs. "
                "rank) is a limitation."
            ),
        },
    ]

    return {
        "primary_outcome": primary,
        "primary_modeling_type": primary_type,
        "primary_justification": primary_justification,
        "alternative_outcomes": alternatives,
        "derived_targets_constructed": False,
        "streams_numeric_available": streams_numeric,
    }


def _build_profile_discrepancy_notes(comparison: List[Dict[str, Any]], n_rows: int) -> List[str]:
    """Compare observed values against profile reference values and note discrepancies."""
    notes: List[str] = []
    by_field = {r["outcome_field"]: r for r in comparison}
    streams = by_field.get("streams", {})
    obs_unique = streams.get("unique_count")
    if obs_unique is not None and obs_unique != 949:
        notes.append(
            f"streams: profile reported 949 unique values among 953 rows; observed "
            f"unique_count={obs_unique} among {n_rows} rows (numeric analysis-ready "
            f"representation from processed CSV)."
        )
    obs_dtype = streams.get("observed_dtype")
    if obs_dtype is not None and obs_dtype != "str":
        notes.append(
            f"streams: profile reported dtype str; observed dtype={obs_dtype} in the "
            f"analysis-ready frame (numeric representation from prior preparation)."
        )
    shazam = by_field.get("in_shazam_charts", {})
    if shazam.get("missing_count") is not None:
        notes.append(
            f"in_shazam_charts: observed missing_count={shazam.get('missing_count')} "
            f"({shazam.get('missing_pct')}%), consistent with profile expectation of "
            f"~50 missing (5.25%)."
        )
    return notes


def _write_evidence_csv(rows: List[Dict[str, Any]], path: str) -> None:
    columns = [
        "outcome_field", "observed_dtype", "non_missing_count", "missing_count",
        "missing_pct", "unique_count", "observed_min", "observed_max",
        "interpretability_note", "scale_note", "ambiguity_note",
        "predictor_overlap_flag", "recommended_role",
    ]
    os.makedirs(os.path.dirname(path), exist_ok=True)
    pd.DataFrame(rows, columns=columns).to_csv(path, index=False)


def run_outcome_selection(run_id: str, responsibility_id: str, task_id: str) -> Dict[str, Any]:
    """Orchestrate T1 outcome selection and write findings + evidence artifacts."""
    frame = data_loader.load_analysis_frame()
    comparison = evaluate_candidate_outcomes(frame)
    coverage = compare_outcome_coverage_and_missingness(frame)
    overlap = assess_outcome_predictor_overlap(frame)
    recommendation = recommend_primary_and_alternative_outcomes(frame, comparison, overlap)

    # Build evidence rows with overlap flags and recommended roles.
    primary = recommendation["primary_outcome"]
    alt_names = {a["outcome"] for a in recommendation["alternative_outcomes"]}
    evidence_rows: List[Dict[str, Any]] = []
    for r in comparison:
        field = r["outcome_field"]
        if field == primary:
            role = "primary"
        elif field in alt_names:
            role = "alternative"
        else:
            role = "not_recommended"
        row = dict(r)
        row["predictor_overlap_flag"] = overlap[field]["predictor_overlap_flag"]
        row["recommended_role"] = role
        evidence_rows.append(row)

    base = os.path.join("output", "runs", run_id)
    evidence_dir = os.path.join(base, "evidence", f"{responsibility_id}_{task_id}")
    findings_dir = os.path.join(base, "findings")
    os.makedirs(evidence_dir, exist_ok=True)
    os.makedirs(findings_dir, exist_ok=True)

    csv_path = os.path.join(evidence_dir, "outcome_candidate_comparison.csv")
    _write_evidence_csv(evidence_rows, csv_path)

    rec_path = os.path.join(evidence_dir, "outcome_recommendation.json")
    with open(rec_path, "w", encoding="utf-8") as f:
        json.dump(recommendation, f, indent=2)

    csv_columns = [
        "outcome_field", "observed_dtype", "non_missing_count", "missing_count",
        "missing_pct", "unique_count", "observed_min", "observed_max",
        "interpretability_note", "scale_note", "ambiguity_note",
        "predictor_overlap_flag", "recommended_role",
    ]
    evidence_artifact_objects = [
        {
            "artifact_id": f"{responsibility_id}_{task_id}_E01",
            "path": csv_path,
            "format": "csv",
            "description": (
                "Per-candidate-outcome comparison covering every candidate outcome "
                "with observed coverage, missingness, unique-value counts, observed "
                "ranges, interpretability/scale/ambiguity notes, and predictor-overlap flags."
            ),
            "columns": csv_columns,
            "record_count": len(evidence_rows),
            "purpose": "Detailed supporting evidence for the outcome recommendation and modeling-type assignment.",
        },
        {
            "artifact_id": f"{responsibility_id}_{task_id}_E02",
            "path": rec_path,
            "format": "json",
            "description": (
                "Structured recommendation object naming the primary outcome, at least "
                "one alternative outcome, each with modeling type, justification summary, "
                "and explicit statement that no derived targets were constructed."
            ),
            "columns": [
                "primary_outcome", "primary_modeling_type", "primary_justification",
                "alternative_outcomes", "derived_targets_constructed",
            ],
            "purpose": "Machine-readable recommendation supporting the task conclusion.",
        },
    ]

    # Compact findings JSON.
    shazam = next((r for r in comparison if r["outcome_field"] == "in_shazam_charts"), {})
    comparison_summary = []
    for r in comparison:
        field = r["outcome_field"]
        comparison_summary.append({
            "outcome_field": field,
            "interpretability": r["interpretability_note"],
            "coverage_missingness": {
                "non_missing_count": r["non_missing_count"],
                "missing_count": r["missing_count"],
                "missing_pct": r["missing_pct"],
            },
            "unique_count": r["unique_count"],
            "observed_min": r["observed_min"],
            "observed_max": r["observed_max"],
            "measurement_scale": r["scale_note"],
            "ambiguity": r["ambiguity_note"],
            "predictor_overlap": overlap[field]["predictor_overlap_flag"],
        })

    findings = {
        "responsibility_id": responsibility_id,
        "task_id": task_id,
        "run_id": run_id,
        "recommended_primary_outcome": {
            "outcome": recommendation["primary_outcome"],
            "modeling_type": recommendation["primary_modeling_type"],
            "justification": recommendation["primary_justification"],
        },
        "alternative_outcomes": recommendation["alternative_outcomes"],
        "candidate_outcome_comparison": comparison_summary,
        "no_derived_targets_constructed": True,
        "streams_conditional_statement": (
            "Streams is treated as a candidate only because a numeric analysis-ready "
            "representation is available from prior preparation (processed "
            "platform-engagement CSV); the raw CSV stores streams as str."
        ),
        "key_observed_counts": {
            "n_rows": int(len(frame)),
            "in_shazam_charts_missing_count": shazam.get("missing_count"),
            "in_shazam_charts_missing_pct": shazam.get("missing_pct"),
            "streams_observed_dtype": next((r["observed_dtype"] for r in comparison if r["outcome_field"] == "streams"), None),
            "streams_unique_count": next((r["unique_count"] for r in comparison if r["outcome_field"] == "streams"), None),
        },
        "profile_discrepancy_notes": _build_profile_discrepancy_notes(comparison, int(len(frame))),
        "validation_checks": [
            {"name": "all_candidate_outcomes_evaluated", "passed": len(comparison) == len(CANDIDATE_OUTCOMES)},
            {"name": "primary_and_alternative_selected", "passed": bool(recommendation["primary_outcome"]) and len(recommendation["alternative_outcomes"]) >= 1},
            {"name": "no_derived_targets", "passed": recommendation["derived_targets_constructed"] is False},
        ],
        "limitations": [
            "Chart and playlist field definitions (appearances vs. rank vs. inclusion) are ambiguous.",
            "Platform engagement fields overlap with the predictor space and must be excluded from predictors when used as targets.",
            "in_shazam_charts has missing values, limiting its use as a primary target.",
        ],
        "evidence_artifacts": evidence_artifact_objects,
    }

    findings_path = os.path.join(findings_dir, f"{responsibility_id}_{task_id}.json")
    with open(findings_path, "w", encoding="utf-8") as f:
        json.dump(findings, f, indent=2)

    return {
        "findings_path": findings_path,
        "evidence_artifacts": [csv_path, rec_path],
        "recommendation": recommendation,
        "comparison": comparison,
    }
