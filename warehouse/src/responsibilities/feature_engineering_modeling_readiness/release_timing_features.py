"""R4 T2: release-timing feature engineering from released_year/month/day.

Derives calendar and recency features from the separate integer release fields
of the Spotify songs dataset so later modeling can use timing information
without arbitrary date artifacts (no synthetic day-of-month is invented).

Derived features:
  release_year, release_month, release_day  (typed copies of source fields)
  quarter   -- Q1=1-3, Q2=4-6, Q3=7-9, Q4=10-12
  season    -- meteorological: Winter=Dec/Jan/Feb, Spring=Mar/Apr/May,
               Summer=Jun/Jul/Aug, Autumn=Sep/Oct/Nov
  release_age -- max_observed_release_year - released_year (recency)
  month_sin, month_cos -- sin/cos(2*pi*month/12) cyclical encoding

Missing / out-of-range source values are preserved (NaN propagation) rather
than coerced to zero or dropped; discrepancies are reported, not adjusted.

Side effects: writes a processed dataset under data/processed/, two evidence
CSVs and a finding JSON under output/runs/<run_id>/.
"""

from __future__ import annotations

import json
import math
import os

import numpy as np
import pandas as pd

from src.responsibilities.feature_engineering_modeling_readiness.data_loader import (
    PROCESSED_DIR,
    load_songs,
)

PROCESSED_FILENAME = "spotify_songs_release_timing_features.csv"

# Documented mappings -------------------------------------------------------
QUARTER_MAP = {1: "Q1", 2: "Q1", 3: "Q1", 4: "Q2", 5: "Q2", 6: "Q2",
               7: "Q3", 8: "Q3", 9: "Q3", 10: "Q4", 11: "Q4", 12: "Q4"}
SEASON_MAP = {12: "Winter", 1: "Winter", 2: "Winter",
              3: "Spring", 4: "Spring", 5: "Spring",
              6: "Summer", 7: "Summer", 8: "Summer",
              9: "Autumn", 10: "Autumn", 11: "Autumn"}

EXPECTED_YEAR_RANGE = (1930, 2023)
EXPECTED_MONTH_RANGE = (1, 12)
EXPECTED_DAY_RANGE = (1, 31)

# Identifying columns carried through from the raw dataset.
ID_COLUMNS = ["track_id", "track_name", "artist_name", "album_name"]


def _to_numeric(series: pd.Series) -> pd.Series:
    """Coerce a string/object series to numeric, preserving missing as NaN."""
    return pd.to_numeric(series, errors="coerce")


def derive_release_calendar_features(df: pd.DataFrame) -> pd.DataFrame:
    """Derive release_year/month/day, quarter and season from source fields.

    Returns a new DataFrame with the derived calendar columns added. Missing or
    out-of-range month values yield NaN quarter/season (no silent coercion).
    """
    out = df.copy()
    year = _to_numeric(out["released_year"])
    month = _to_numeric(out["released_month"])
    day = _to_numeric(out["released_day"])

    out["release_year"] = year.astype("Int64")
    out["release_month"] = month.astype("Int64")
    out["release_day"] = day.astype("Int64")

    month_int = month.astype("Int64")
    out["quarter"] = month_int.map(QUARTER_MAP).astype("object")
    out["season"] = month_int.map(SEASON_MAP).astype("object")
    return out


def derive_release_age_and_cyclical_month(df: pd.DataFrame) -> pd.DataFrame:
    """Add release_age and cyclical month encodings.

    release_age = max_observed_release_year - release_year, where the max is
    computed from the data (expected 2023). month_sin/month_cos use
    sin/cos(2*pi*month/12); missing months propagate to NaN.
    """
    out = df.copy()
    year = _to_numeric(out["released_year"])
    month = _to_numeric(out["released_month"])

    max_year = year.max()
    out["release_age"] = (max_year - year).astype("Int64")

    radians = 2.0 * math.pi * month / 12.0
    out["month_sin"] = np.sin(radians)
    out["month_cos"] = np.cos(radians)
    return out


def validate_release_timing_consistency(df: pd.DataFrame) -> pd.DataFrame:
    """Validate internal consistency of derived calendar features.

    Returns a DataFrame with columns check_name, rows_checked, rows_failing,
    example_failing_rows. Checks: quarter matches month, season matches month,
    release_age equals max_year minus released_year.
    """
    month = _to_numeric(df["released_month"])
    year = _to_numeric(df["released_year"])
    max_year = year.max()

    expected_quarter = month.map(QUARTER_MAP)
    expected_season = month.map(SEASON_MAP)
    expected_age = max_year - year

    def _check(name: str, expected: pd.Series, actual: pd.Series) -> dict:
        # Only rows where the source month/year is present are checkable.
        mask = expected.notna()
        rows_checked = int(mask.sum())
        mismatch = mask & (actual.astype("object") != expected.astype("object"))
        # NaN actual where expected present counts as failing.
        mismatch = mismatch | (mask & actual.isna())
        rows_failing = int(mismatch.sum())
        examples = []
        if rows_failing:
            idx = df.index[mismatch][:5]
            for i in idx:
                examples.append({
                    "index": int(i) if isinstance(i, (int, np.integer)) else str(i),
                    "released_month": None if pd.isna(month.loc[i]) else int(month.loc[i]),
                    "released_year": None if pd.isna(year.loc[i]) else int(year.loc[i]),
                    "expected": None if pd.isna(expected.loc[i]) else str(expected.loc[i]),
                    "actual": None if pd.isna(actual.loc[i]) else str(actual.loc[i]),
                })
        return {
            "check_name": name,
            "rows_checked": rows_checked,
            "rows_failing": rows_failing,
            "example_failing_rows": json.dumps(examples),
        }

    rows = [
        _check("quarter_matches_month", expected_quarter, df["quarter"]),
        _check("season_matches_month", expected_season, df["season"]),
        _check("release_age_equals_max_year_minus_year", expected_age, df["release_age"]),
    ]
    return pd.DataFrame(rows, columns=["check_name", "rows_checked", "rows_failing", "example_failing_rows"])


def build_release_timing_feature_specification() -> pd.DataFrame:
    """Return the documented specification of every derived feature."""
    rows = [
        ("release_year", "released_year cast to nullable integer (source year)", "Int64",
         "Recency / trend modeling; year-level effects"),
        ("release_month", "released_month cast to nullable integer (1-12)", "Int64",
         "Seasonal modeling; base for cyclical encoding"),
        ("release_day", "released_day cast to nullable integer (1-31)", "Int64",
         "Day-of-month granularity where present"),
        ("quarter", "Calendar quarter from month: Q1=1-3, Q2=4-6, Q3=7-9, Q4=10-12", "object",
         "Coarse seasonal grouping / categorical feature"),
        ("season", "Meteorological season from month: Winter=Dec/Jan/Feb, Spring=Mar/Apr/May, Summer=Jun/Jul/Aug, Autumn=Sep/Oct/Nov", "object",
         "Interpretable seasonal categorical feature"),
        ("release_age", "max_observed_release_year - released_year (max computed from data, expected 2023)", "Int64",
         "Recency feature for modeling; NaN when year missing"),
        ("month_sin", "sin(2*pi*release_month/12)", "float64",
         "Cyclical month encoding (continuous, no wrap artifact)"),
        ("month_cos", "cos(2*pi*release_month/12)", "float64",
         "Cyclical month encoding (continuous, no wrap artifact)"),
    ]
    return pd.DataFrame(rows, columns=["feature", "definition", "dtype", "intended_use"])


def _range_discrepancies(series: pd.Series, lo: int, hi: int) -> dict:
    num = _to_numeric(series)
    present = num.dropna()
    out_of_range = present[(present < lo) | (present > hi)]
    return {
        "missing_count": int(num.isna().sum()),
        "out_of_range_count": int(out_of_range.shape[0]),
        "out_of_range_values": sorted({float(v) for v in out_of_range.unique()})[:20],
        "min": None if present.empty else float(present.min()),
        "max": None if present.empty else float(present.max()),
    }


def run_release_timing_features(
    run_id: str,
    responsibility_id: str = "R4",
    task_id: str = "T2",
) -> dict:
    """Orchestrate load -> derive -> validate -> write artifacts -> finding."""
    errors: list[str] = []
    limitations: list[str] = []
    files_created: list[str] = []

    raw = load_songs()

    # Source-field diagnostics (missingness + range discrepancies).
    source_diagnostics = {
        "released_year": _range_discrepancies(raw["released_year"], *EXPECTED_YEAR_RANGE),
        "released_month": _range_discrepancies(raw["released_month"], *EXPECTED_MONTH_RANGE),
        "released_day": _range_discrepancies(raw["released_day"], *EXPECTED_DAY_RANGE),
    }

    df = derive_release_calendar_features(raw)
    df = derive_release_age_and_cyclical_month(df)

    max_year = int(_to_numeric(df["released_year"]).max())

    validation = validate_release_timing_consistency(df)
    spec = build_release_timing_feature_specification()

    # Assemble processed dataset: identifying columns + derived features.
    id_cols = [c for c in ID_COLUMNS if c in df.columns]
    derived_cols = ["release_year", "release_month", "release_day", "quarter",
                    "season", "release_age", "month_sin", "month_cos"]
    processed = df[id_cols + derived_cols].copy()

    os.makedirs(PROCESSED_DIR, exist_ok=True)
    processed_path = os.path.join(PROCESSED_DIR, PROCESSED_FILENAME)
    processed.to_csv(processed_path, index=False)
    files_created.append(processed_path)

    evidence_dir = os.path.join("output", "runs", run_id, "evidence", f"{responsibility_id}_{task_id}")
    findings_dir = os.path.join("output", "runs", run_id, "findings")
    os.makedirs(evidence_dir, exist_ok=True)
    os.makedirs(findings_dir, exist_ok=True)

    spec_path = os.path.join(evidence_dir, "release_timing_feature_specification.csv")
    validation_path = os.path.join(evidence_dir, "consistency_validation.csv")
    spec.to_csv(spec_path, index=False)
    validation.to_csv(validation_path, index=False)
    files_created.extend([spec_path, validation_path])

    checks = []
    for _, r in validation.iterrows():
        checks.append({
            "name": r["check_name"],
            "passed": int(r["rows_failing"]) == 0,
            "details": {"rows_checked": int(r["rows_checked"]),
                        "rows_failing": int(r["rows_failing"])},
        })

    all_passed = all(c["passed"] for c in checks)
    status = "completed" if all_passed else "partial"
    if not all_passed:
        limitations.append("One or more consistency checks reported failing rows; see consistency_validation.csv.")

    # Missingness in derived features.
    derived_missing = {c: int(processed[c].isna().sum()) for c in derived_cols}

    evidence_artifacts = [
        {
            "artifact_id": "R4_T2_E01",
            "path": spec_path,
            "format": "csv",
            "description": "Full release-timing feature specification listing each derived feature, its definition, dtype, and intended modeling use.",
            "columns": ["feature", "definition", "dtype", "intended_use"],
            "record_count": int(spec.shape[0]),
            "purpose": "Detailed supporting evidence for the release-timing feature specification in the task finding.",
        },
        {
            "artifact_id": "R4_T2_E02",
            "path": validation_path,
            "format": "csv",
            "description": "Internal-consistency validation results per derived feature, including check name, rows checked, rows failing, and example failing rows.",
            "columns": ["check_name", "rows_checked", "rows_failing", "example_failing_rows"],
            "record_count": int(validation.shape[0]),
            "purpose": "Detailed supporting evidence for the consistency validation outcome in the task finding.",
        },
    ]

    finding = {
        "responsibility_id": responsibility_id,
        "task_id": task_id,
        "status": status,
        "derived_features": derived_cols,
        "max_observed_release_year": max_year,
        "max_year_matches_expected_2023": max_year == 2023,
        "row_count": int(processed.shape[0]),
        "source_field_diagnostics": source_diagnostics,
        "derived_feature_missing_counts": derived_missing,
        "consistency_checks": [
            {"check_name": r["check_name"], "rows_checked": int(r["rows_checked"]),
             "rows_failing": int(r["rows_failing"])}
            for _, r in validation.iterrows()
        ],
        "processed_dataset_path": processed_path,
        "evidence_artifacts": evidence_artifacts,
        "evidence_artifact_ids": [a["artifact_id"] for a in evidence_artifacts],
        "evidence_artifact_paths": [a["path"] for a in evidence_artifacts],
        "season_mapping": "Winter=Dec/Jan/Feb, Spring=Mar/Apr/May, Summer=Jun/Jul/Aug, Autumn=Sep/Oct/Nov",
        "quarter_mapping": "Q1=1-3, Q2=4-6, Q3=7-9, Q4=10-12",
        "limitations": limitations,
        "errors": errors,
    }

    finding_path = os.path.join(findings_dir, f"{responsibility_id}_{task_id}.json")
    with open(finding_path, "w", encoding="utf-8") as fh:
        json.dump(finding, fh, indent=2)
    files_created.append(finding_path)

    finding["execution"] = {
        "files_created": files_created,
        "functions_added": [
            "derive_release_calendar_features",
            "derive_release_age_and_cyclical_month",
            "validate_release_timing_consistency",
            "build_release_timing_feature_specification",
            "run_release_timing_features",
        ],
        "functions_reused": ["load_songs", "normalize_column_names"],
    }
    finding["checks"] = checks
    finding["evidence_artifacts"] = [spec_path, validation_path]
    finding["artifacts"] = files_created
    return finding
