"""R4 T4: modeling variable specification (outcome/explanatory/exclusion classification).

Defines candidate target outcomes and leakage-safe feature sets for later
modeling of Spotify song popularity. For each modeling scenario it classifies
every candidate variable as outcome, explanatory, or excluded, documents
leakage risk for each platform popularity/engagement field, records
same-platform versus cross-platform feature restrictions and comparability
assumptions, and produces a leakage-safe modeling dataset specification that
references the processed datasets from T1, T2 and T3.

Inputs (read-only):
- data/processed/spotify_songs_platform_engagement_numeric.csv (T1)
- data/processed/spotify_songs_release_timing_features.csv (T2)
- data/processed/spotify_songs_audio_attribute_features.csv (T3)

Outputs (side effects):
- output/runs/<run_id>/evidence/<responsibility_id>_<task_id>/outcome_explanatory_classification.csv
- output/runs/<run_id>/evidence/<responsibility_id>_<task_id>/leakage_safe_modeling_dataset_specification.csv
- output/runs/<run_id>/findings/<responsibility_id>_<task_id>.json
"""

from __future__ import annotations

import json
import os

import pandas as pd

from src.responsibilities.feature_engineering_modeling_readiness.data_loader import (
    load_processed,
)

T1_DATASET = "spotify_songs_platform_engagement_numeric.csv"
T2_DATASET = "spotify_songs_release_timing_features.csv"
T3_DATASET = "spotify_songs_audio_attribute_features.csv"

# The eight platform popularity/engagement indicators plus streams.
PLATFORM_FIELDS = [
    "streams",
    "in_spotify_playlists",
    "in_spotify_charts",
    "in_apple_playlists",
    "in_apple_charts",
    "in_deezer_playlists",
    "in_deezer_charts",
    "in_shazam_charts",
]

# Platform -> fields belonging to that platform.
PLATFORM_GROUPS = {
    "spotify": ["streams", "in_spotify_playlists", "in_spotify_charts"],
    "apple": ["in_apple_playlists", "in_apple_charts"],
    "deezer": ["in_deezer_playlists", "in_deezer_charts"],
    "shazam": ["in_shazam_charts"],
}

# Modeling scenarios: scenario name -> target outcome column.
SCENARIOS = {
    "predict_streams": "streams",
    "predict_spotify_playlists": "in_spotify_playlists",
    "predict_apple_playlists": "in_apple_playlists",
    "predict_deezer_playlists": "in_deezer_playlists",
    "predict_shazam_charts": "in_shazam_charts",
}

# Non-platform candidate variables (identifiers, timing, audio attributes).
IDENTIFIER_COLUMNS = ["track_name", "artist(s)_name"]

# Release-timing feature columns produced by T2.
TIMING_COLUMNS = [
    "release_year",
    "release_month",
    "release_day",
    "quarter",
    "season",
    "release_age",
    "month_sin",
    "month_cos",
]

# Audio-attribute feature columns produced by T3.
AUDIO_COLUMNS = [
    "bpm__zscore",
    "danceability_%__zscore",
    "valence_%__zscore",
    "energy_%__zscore",
    "acousticness_%__zscore",
    "instrumentalness_%__zscore",
    "instrumentalness_%__log1p",
    "liveness_%__zscore",
    "liveness_%__log1p",
    "speechiness_%__zscore",
    "speechiness_%__log1p",
    "key_A",
    "key_A#",
    "key_B",
    "key_C#",
    "key_D",
    "key_D#",
    "key_E",
    "key_F",
    "key_F#",
    "key_G",
    "key_G#",
    "key_missing",
    "mode_is_major",
    "artist_count",
    "artist_count_is_group",
]


def _platform_of(field: str) -> str:
    for platform, fields in PLATFORM_GROUPS.items():
        if field in fields:
            return platform
    return "unknown"


def classify_candidate_outcomes_and_explanatory_variables() -> list[dict]:
    """Classify every candidate variable per scenario as outcome/explanatory/excluded.

    Returns a list of dicts with keys: variable, scenario, role, leakage_rationale.
    """
    rows: list[dict] = []
    for scenario, target in SCENARIOS.items():
        target_platform = _platform_of(target)

        # Platform popularity/engagement fields.
        for field in PLATFORM_FIELDS:
            field_platform = _platform_of(field)
            if field == target:
                role = "outcome"
                rationale = (
                    f"'{field}' is the target popularity measure for scenario "
                    f"'{scenario}'; it defines the label and cannot be a predictor."
                )
            elif field_platform == target_platform:
                role = "excluded"
                rationale = (
                    f"Same-platform ({field_platform}) engagement indicator as the target "
                    f"'{target}'; conceptually overlapping and leakage-prone, so excluded "
                    f"from predictors for '{scenario}'."
                )
            else:
                role = "excluded"
                rationale = (
                    f"Cross-platform ({field_platform}) popularity/engagement indicator; "
                    f"excluded from predictors for '{scenario}' to avoid conceptual overlap "
                    f"and comparability/scale problems with the {target_platform} target."
                )
            rows.append(
                {
                    "variable": field,
                    "scenario": scenario,
                    "role": role,
                    "leakage_rationale": rationale,
                }
            )

        # Identifier columns: excluded (not predictive, high cardinality).
        for col in IDENTIFIER_COLUMNS:
            rows.append(
                {
                    "variable": col,
                    "scenario": scenario,
                    "role": "excluded",
                    "leakage_rationale": (
                        "Identifier/metadata column; not a valid numeric predictor and "
                        "carries no generalizable signal (high cardinality)."
                    ),
                }
            )

        # Release-timing features: explanatory.
        for col in TIMING_COLUMNS:
            rows.append(
                {
                    "variable": col,
                    "scenario": scenario,
                    "role": "explanatory",
                    "leakage_rationale": (
                        "Release-timing feature (T2); known at release time and does not "
                        "encode the target popularity measure, so leakage-safe."
                    ),
                }
            )

        # Audio-attribute features: explanatory.
        for col in AUDIO_COLUMNS:
            rows.append(
                {
                    "variable": col,
                    "scenario": scenario,
                    "role": "explanatory",
                    "leakage_rationale": (
                        "Audio-attribute feature (T3); intrinsic to the track and does not "
                        "encode platform popularity, so leakage-safe."
                    ),
                }
            )
    return rows


def assess_leakage_risk_for_platform_fields() -> list[dict]:
    """Document leakage risk for each platform field per scenario.

    Returns a list of dicts with keys: field, scenario, excluded_from_predictors,
    risk_type, rationale.
    """
    rows: list[dict] = []
    for scenario, target in SCENARIOS.items():
        target_platform = _platform_of(target)
        for field in PLATFORM_FIELDS:
            field_platform = _platform_of(field)
            if field == target:
                excluded = False
                risk_type = "target"
                rationale = f"'{field}' is the outcome for '{scenario}'."
            elif field_platform == target_platform:
                excluded = True
                risk_type = "same_platform_leakage"
                rationale = (
                    f"'{field}' is a same-platform ({field_platform}) engagement measure "
                    f"conceptually overlapping the target '{target}'; excluded to prevent "
                    f"target leakage."
                )
            else:
                excluded = True
                risk_type = "cross_platform_comparability"
                rationale = (
                    f"'{field}' is a cross-platform ({field_platform}) engagement measure; "
                    f"excluded to avoid conceptual overlap and scale/comparability issues "
                    f"with the {target_platform} target '{target}'."
                )
            rows.append(
                {
                    "field": field,
                    "scenario": scenario,
                    "excluded_from_predictors": excluded,
                    "risk_type": risk_type,
                    "rationale": rationale,
                }
            )
    return rows


def define_same_platform_and_cross_platform_feature_restrictions() -> dict:
    """Document same-platform vs cross-platform restrictions and comparability assumptions."""
    # Compute observed scale differences from T1 processed dataset.
    t1 = load_processed(T1_DATASET)
    scale_summary = {}
    for field in PLATFORM_FIELDS:
        if field in t1.columns:
            series = pd.to_numeric(t1[field], errors="coerce")
            scale_summary[field] = {
                "max": None if series.dropna().empty else float(series.max()),
                "median": None if series.dropna().empty else float(series.median()),
                "non_null": int(series.notna().sum()),
            }

    restrictions = {
        "same_platform_restriction": (
            "When predicting a platform popularity measure, all other engagement "
            "indicators from the SAME platform are excluded from predictors because "
            "they are conceptually overlapping and leakage-prone."
        ),
        "cross_platform_restriction": (
            "Engagement indicators from OTHER platforms are also excluded from "
            "predictors because they are conceptually related popularity measures and "
            "their scales are not comparable to the target platform's scale."
        ),
        "excluded_variables": PLATFORM_FIELDS,
        "comparability_assumptions": [
            "Platform engagement fields use different, non-comparable scales "
            "(e.g. playlist counts vs chart counts vs stream counts).",
            "Raw platform counts are not directly comparable across platforms; "
            "cross-platform predictors would introduce scale artifacts.",
            "Only intrinsic track features (audio attributes, release timing) are "
            "treated as leakage-safe predictors across all scenarios.",
        ],
        "observed_scale_summary": scale_summary,
    }
    return restrictions


def build_leakage_safe_modeling_dataset_specification() -> list[dict]:
    """Build per-scenario leakage-safe dataset specification.

    Returns a list of dicts with keys: scenario, outcome_columns,
    predictor_columns, excluded_columns, source_processed_dataset.
    """
    predictor_columns = TIMING_COLUMNS + AUDIO_COLUMNS
    rows: list[dict] = []
    for scenario, target in SCENARIOS.items():
        excluded = [f for f in PLATFORM_FIELDS if f != target] + IDENTIFIER_COLUMNS
        rows.append(
            {
                "scenario": scenario,
                "outcome_columns": target,
                "predictor_columns": ";".join(predictor_columns),
                "excluded_columns": ";".join(excluded),
                "source_processed_dataset": ";".join([T1_DATASET, T2_DATASET, T3_DATASET]),
            }
        )
    return rows


def run_modeling_variable_specification(
    run_id: str,
    responsibility_id: str = "R4",
    task_id: str = "T4",
) -> dict:
    """Orchestrate T4: write evidence CSVs and the compact finding JSON."""
    evidence_dir = os.path.join(
        "output", "runs", run_id, "evidence", f"{responsibility_id}_{task_id}"
    )
    findings_dir = os.path.join("output", "runs", run_id, "findings")
    os.makedirs(evidence_dir, exist_ok=True)
    os.makedirs(findings_dir, exist_ok=True)

    errors: list[str] = []
    limitations: list[str] = []

    classification = classify_candidate_outcomes_and_explanatory_variables()
    leakage = assess_leakage_risk_for_platform_fields()
    restrictions = define_same_platform_and_cross_platform_feature_restrictions()
    dataset_spec = build_leakage_safe_modeling_dataset_specification()

    e01_path = os.path.join(evidence_dir, "outcome_explanatory_classification.csv")
    e02_path = os.path.join(evidence_dir, "leakage_safe_modeling_dataset_specification.csv")

    e01_df = pd.DataFrame(
        classification, columns=["variable", "scenario", "role", "leakage_rationale"]
    )
    e01_df.to_csv(e01_path, index=False)

    e02_df = pd.DataFrame(
        dataset_spec,
        columns=[
            "scenario",
            "outcome_columns",
            "predictor_columns",
            "excluded_columns",
            "source_processed_dataset",
        ],
    )
    e02_df.to_csv(e02_path, index=False)

    # Validation checks.
    checks = []
    roles_by_scenario = {}
    for row in classification:
        roles_by_scenario.setdefault(row["scenario"], {})[row["variable"]] = row["role"]
    all_platform_covered = all(
        all(f in roles_by_scenario.get(s, {}) for f in PLATFORM_FIELDS)
        for s in SCENARIOS
    )
    checks.append(
        {
            "name": "all_platform_fields_classified_per_scenario",
            "passed": all_platform_covered,
            "details": f"{len(SCENARIOS)} scenarios x {len(PLATFORM_FIELDS)} platform fields classified.",
        }
    )
    leakage_covered = all(
        any(r["field"] == f and r["scenario"] == s for r in leakage)
        for s in SCENARIOS
        for f in PLATFORM_FIELDS
    )
    checks.append(
        {
            "name": "leakage_risk_documented_per_field",
            "passed": leakage_covered,
            "details": f"{len(leakage)} field-scenario leakage rows documented.",
        }
    )
    checks.append(
        {
            "name": "same_and_cross_platform_restrictions_documented",
            "passed": bool(
                restrictions.get("same_platform_restriction")
                and restrictions.get("cross_platform_restriction")
            ),
            "details": "Same-platform and cross-platform restrictions plus comparability assumptions recorded.",
        }
    )
    spec_references_all = all(
        all(ds in row["source_processed_dataset"] for ds in (T1_DATASET, T2_DATASET, T3_DATASET))
        for row in dataset_spec
    )
    checks.append(
        {
            "name": "dataset_spec_references_t1_t2_t3",
            "passed": spec_references_all,
            "details": "Every scenario spec references T1, T2 and T3 processed datasets.",
        }
    )
    checks.append(
        {
            "name": "evidence_files_written",
            "passed": os.path.exists(e01_path) and os.path.exists(e02_path),
            "details": f"E01={os.path.exists(e01_path)}, E02={os.path.exists(e02_path)}",
        }
    )

    status = "completed" if all(c["passed"] for c in checks) else "partial"

    finding = {
        "responsibility_id": responsibility_id,
        "task_id": task_id,
        "status": status,
        "scenarios": SCENARIOS,
        "platform_fields": PLATFORM_FIELDS,
        "n_classification_rows": len(classification),
        "n_leakage_rows": len(leakage),
        "n_scenarios": len(SCENARIOS),
        "n_predictor_columns": len(TIMING_COLUMNS) + len(AUDIO_COLUMNS),
        "predictor_columns": TIMING_COLUMNS + AUDIO_COLUMNS,
        "same_platform_restriction": restrictions["same_platform_restriction"],
        "cross_platform_restriction": restrictions["cross_platform_restriction"],
        "comparability_assumptions": restrictions["comparability_assumptions"],
        "observed_scale_summary": restrictions["observed_scale_summary"],
        "dataset_specification": dataset_spec,
        "checks": checks,
        "evidence_artifacts": [
            {
                "artifact_id": f"{responsibility_id}_{task_id}_E01",
                "path": e01_path.replace(os.sep, "/"),
                "format": "csv",
                "description": "Full per-scenario classification of every candidate variable as outcome/explanatory/excluded with leakage rationale.",
            },
            {
                "artifact_id": f"{responsibility_id}_{task_id}_E02",
                "path": e02_path.replace(os.sep, "/"),
                "format": "csv",
                "description": "Leakage-safe modeling dataset specification per scenario (outcome/predictor/excluded columns and source datasets).",
            },
        ],
        "limitations": limitations,
        "errors": errors,
    }

    finding_path = os.path.join(findings_dir, f"{responsibility_id}_{task_id}.json")
    with open(finding_path, "w", encoding="utf-8") as fh:
        json.dump(finding, fh, indent=2)

    return finding
