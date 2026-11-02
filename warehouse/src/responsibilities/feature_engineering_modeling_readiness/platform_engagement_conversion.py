"""R4 task T1: platform engagement field numeric conversion and comparability.

Converts the string-typed numeric fields ``streams``, ``in_deezer_playlists``
and ``in_shazam_charts`` to numeric while preserving missing values (missing is
NOT coerced to zero) and documenting every value that fails parsing. Retains
all eight platform-specific playlist/chart fields as separate engagement
measures (no composite) and builds a candidate outcome/engagement variable
table with unit, observed min/max, zero count, missing count and a
comparability note per variable.

Orchestrated by ``run_platform_engagement_conversion`` which writes the
processed dataset to data/processed/ and the declared evidence artifacts under
output/runs/<run_id>/evidence/<responsibility_id>_<task_id>/ plus the compact
finding JSON under output/runs/<run_id>/findings/.
"""

from __future__ import annotations

import json
import os
from typing import Any

import pandas as pd

from src.responsibilities.feature_engineering_modeling_readiness.data_loader import (
    load_songs,
)

# String-typed fields that must be converted to numeric by this task.
CONVERT_FIELDS = ("streams", "in_deezer_playlists", "in_shazam_charts")

# All eight platform engagement fields retained as separate measures.
ENGAGEMENT_FIELDS = (
    "streams",
    "in_spotify_playlists",
    "in_spotify_charts",
    "in_apple_playlists",
    "in_apple_charts",
    "in_deezer_playlists",
    "in_deezer_charts",
    "in_shazam_charts",
)

# Human-readable unit per field.
FIELD_UNITS = {
    "streams": "stream count (Spotify)",
    "in_spotify_playlists": "playlist count (Spotify)",
    "in_spotify_charts": "chart count (Spotify)",
    "in_apple_playlists": "playlist count (Apple)",
    "in_apple_charts": "chart count (Apple)",
    "in_deezer_playlists": "playlist count (Deezer)",
    "in_deezer_charts": "chart count (Deezer)",
    "in_shazam_charts": "chart count (Shazam)",
}

PROCESSED_FILENAME = "spotify_songs_platform_engagement_numeric.csv"


def _parse_value(value: Any) -> tuple[float, bool]:
    """Parse a single raw value to float.

    Returns (number, ok). Missing (None/NaN/empty) returns (nan, True) so that
    missing values are preserved as missing rather than treated as failures.
    Commas are stripped before parsing. Unparseable values return (nan, False).
    """
    if value is None:
        return float("nan"), True
    if isinstance(value, float) and value != value:  # NaN
        return float("nan"), True
    text = str(value).strip().replace(",", "")
    if text == "":
        return float("nan"), True
    try:
        return float(text), True
    except (ValueError, TypeError):
        return float("nan"), False


def convert_platform_engagement_fields(
    df: pd.DataFrame,
) -> tuple[pd.DataFrame, dict[str, list[dict[str, Any]]]]:
    """Convert the three string-typed fields to numeric, preserving missing.

    Returns (converted_df, failures) where ``failures`` maps each converted
    column to a list of {raw_value, occurrence_count} records for values that
    failed parsing. Missing values are preserved as NaN (not zero).
    """
    out = df.copy()
    failures: dict[str, list[dict[str, Any]]] = {}
    for field in CONVERT_FIELDS:
        if field not in out.columns:
            failures[field] = []
            continue
        numbers: list[float] = []
        fail_counts: dict[str, int] = {}
        for value in out[field]:
            num, ok = _parse_value(value)
            numbers.append(num)
            if not ok:
                raw = str(value)
                fail_counts[raw] = fail_counts.get(raw, 0) + 1
        out[field] = pd.Series(numbers, index=out.index, dtype="float64")
        failures[field] = [
            {"raw_value": raw, "occurrence_count": cnt}
            for raw, cnt in sorted(fail_counts.items())
        ]
    return out, failures


def document_conversion_failures(
    failures: dict[str, list[dict[str, Any]]],
) -> list[dict[str, Any]]:
    """Flatten per-column failures into a complete (column, raw_value, count) list.

    Deterministic ordering: by column (CONVERT_FIELDS order) then raw_value.
    """
    rows: list[dict[str, Any]] = []
    for field in CONVERT_FIELDS:
        for rec in failures.get(field, []):
            rows.append(
                {
                    "column": field,
                    "raw_value": rec["raw_value"],
                    "occurrence_count": int(rec["occurrence_count"]),
                }
            )
    return rows


def _comparability_note(
    field: str,
    observed_max: float | None,
    maxima: dict[str, float | None],
) -> str:
    """Build a comparability note referencing observed cross-platform scales."""
    sp = maxima.get("in_spotify_playlists")
    ap = maxima.get("in_apple_playlists")
    dz = maxima.get("in_deezer_charts")
    base = (
        "Platform-specific measure retained separately (no composite). "
        "Scales differ sharply across platforms: "
        f"in_spotify_playlists max={sp}, in_apple_playlists max={ap}, "
        f"in_deezer_charts max={dz}. "
        "Raw magnitudes are not directly comparable across platforms; "
        "compare within-field or after explicit normalization."
    )
    if field == "streams":
        return (
            "Stream count on a much larger scale than playlist/chart counts; "
            f"observed max={observed_max}. " + base
        )
    return base


def build_candidate_engagement_variable_table(
    df: pd.DataFrame,
) -> list[dict[str, Any]]:
    """Build the candidate outcome/engagement variable table for all 8 fields.

    Each row: variable, unit, observed_min, observed_max, zero_count,
    missing_count, comparability_note. Fields are kept separate (no composite).
    """
    maxima: dict[str, float | None] = {}
    for field in ENGAGEMENT_FIELDS:
        if field in df.columns:
            valid = df[field].dropna()
            maxima[field] = float(valid.max()) if valid.shape[0] > 0 else None
        else:
            maxima[field] = None

    rows: list[dict[str, Any]] = []
    for field in ENGAGEMENT_FIELDS:
        if field not in df.columns:
            rows.append(
                {
                    "variable": field,
                    "unit": FIELD_UNITS.get(field, "unknown"),
                    "observed_min": None,
                    "observed_max": None,
                    "zero_count": 0,
                    "missing_count": int(len(df)),
                    "comparability_note": "field not present in dataset",
                }
            )
            continue
        series = df[field]
        valid = series.dropna()
        observed_min = float(valid.min()) if valid.shape[0] > 0 else None
        observed_max = float(valid.max()) if valid.shape[0] > 0 else None
        zero_count = int((valid == 0).sum())
        missing_count = int(series.isna().sum())
        rows.append(
            {
                "variable": field,
                "unit": FIELD_UNITS.get(field, "unknown"),
                "observed_min": observed_min,
                "observed_max": observed_max,
                "zero_count": zero_count,
                "missing_count": missing_count,
                "comparability_note": _comparability_note(
                    field, observed_max, maxima
                ),
            }
        )
    return rows


def assess_platform_scale_comparability(
    variable_table: list[dict[str, Any]],
) -> dict[str, Any]:
    """Derive the comparability conclusion citing observed scale differences."""
    by_var = {r["variable"]: r for r in variable_table}

    def _max(v: str) -> float | None:
        return by_var.get(v, {}).get("observed_max")

    sp = _max("in_spotify_playlists")
    ap = _max("in_apple_playlists")
    dz = _max("in_deezer_charts")
    sh = _max("in_shazam_charts")
    st = _max("streams")

    ratios: dict[str, Any] = {}
    if sp and ap and ap > 0:
        ratios["spotify_playlists_over_apple_playlists"] = float(sp / ap)
    if sp and dz and dz > 0:
        ratios["spotify_playlists_over_deezer_charts"] = float(sp / dz)

    conclusion = (
        "Platform engagement fields are on very different scales and are NOT "
        "directly comparable in raw magnitude. Observed maxima: "
        f"in_spotify_playlists={sp}, in_apple_playlists={ap}, "
        f"in_deezer_charts={dz}, in_shazam_charts={sh}, streams={st}. "
        "Spotify playlist counts reach far higher than Apple playlist counts "
        "and Deezer chart counts. Each field must be modeled separately or "
        "normalized before cross-platform comparison; no composite is built."
    )
    return {
        "conclusion": conclusion,
        "observed_maxima": {
            "in_spotify_playlists": sp,
            "in_apple_playlists": ap,
            "in_deezer_charts": dz,
            "in_shazam_charts": sh,
            "streams": st,
        },
        "scale_ratios": ratios,
        "composite_built": False,
    }


def run_platform_engagement_conversion(
    run_id: str = "spotify_plan_01",
    responsibility_id: str = "R4",
    task_id: str = "T1",
    data_path: str | None = None,
) -> dict[str, Any]:
    """Orchestrate T1: convert, document, tabulate, assess, write artifacts."""
    errors: list[str] = []
    limitations: list[str] = []

    if data_path is None:
        df = load_songs()
    else:
        df = load_songs(path=data_path)

    converted, failures = convert_platform_engagement_fields(df)
    failure_rows = document_conversion_failures(failures)
    variable_table = build_candidate_engagement_variable_table(converted)
    comparability = assess_platform_scale_comparability(variable_table)

    findings_dir = os.path.join("output", "runs", run_id, "findings")
    evidence_dir = os.path.join(
        "output", "runs", run_id, "evidence", f"{responsibility_id}_{task_id}"
    )
    os.makedirs(findings_dir, exist_ok=True)
    os.makedirs(evidence_dir, exist_ok=True)
    os.makedirs(os.path.join("data", "processed"), exist_ok=True)

    artifacts: list[str] = []
    evidence_artifacts: list[dict[str, Any]] = []

    # Processed dataset.
    processed_path = os.path.join("data", "processed", PROCESSED_FILENAME)
    try:
        converted.to_csv(processed_path, index=False)
        artifacts.append(processed_path)
    except Exception as exc:  # pragma: no cover
        errors.append(f"processed dataset write failed: {exc}")

    # E01: conversion failures.
    e01_path = os.path.join(evidence_dir, "conversion_failures.csv")
    try:
        pd.DataFrame(
            failure_rows, columns=["column", "raw_value", "occurrence_count"]
        ).to_csv(e01_path, index=False)
        artifacts.append(e01_path)
        evidence_artifacts.append(
            {
                "artifact_id": "R4_T1_E01",
                "path": e01_path,
                "format": "csv",
                "description": (
                    "Complete list of every value that failed numeric conversion "
                    "for streams, in_deezer_playlists and in_shazam_charts."
                ),
                "columns": ["column", "raw_value", "occurrence_count"],
                "record_count": len(failure_rows),
                "purpose": (
                    "Detailed supporting evidence for the conversion-failure "
                    "documentation in the task finding."
                ),
            }
        )
    except Exception as exc:  # pragma: no cover
        errors.append(f"E01 write failed: {exc}")

    # E02: candidate engagement variable table.
    e02_path = os.path.join(evidence_dir, "candidate_engagement_variable_table.csv")
    try:
        pd.DataFrame(
            variable_table,
            columns=[
                "variable",
                "unit",
                "observed_min",
                "observed_max",
                "zero_count",
                "missing_count",
                "comparability_note",
            ],
        ).to_csv(e02_path, index=False)
        artifacts.append(e02_path)
        evidence_artifacts.append(
            {
                "artifact_id": "R4_T1_E02",
                "path": e02_path,
                "format": "csv",
                "description": (
                    "Full candidate outcome/engagement variable table covering "
                    "all eight platform fields with unit, observed min/max, zero "
                    "count, missing count and comparability note."
                ),
                "columns": [
                    "variable",
                    "unit",
                    "observed_min",
                    "observed_max",
                    "zero_count",
                    "missing_count",
                    "comparability_note",
                ],
                "record_count": len(variable_table),
                "purpose": (
                    "Detailed supporting evidence for the comparability "
                    "assessment and variable table in the task finding."
                ),
            }
        )
    except Exception as exc:  # pragma: no cover
        errors.append(f"E02 write failed: {exc}")

    # E03 (optional): scale comparison plot.
    e03_path = os.path.join(evidence_dir, "platform_scale_comparison.png")
    try:
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt

        fig, ax = plt.subplots(figsize=(12, 6))
        labels = [r["variable"] for r in variable_table]
        maxima = [r["observed_max"] if r["observed_max"] is not None else 0 for r in variable_table]
        ax.barh(labels, maxima, color="#1f77b4")
        ax.set_xlabel("observed max (independent per-field scale)")
        ax.set_title("Observed max across platform engagement fields (scales differ)")
        fig.tight_layout()
        fig.savefig(e03_path, dpi=100)
        plt.close(fig)
        artifacts.append(e03_path)
        evidence_artifacts.append(
            {
                "artifact_id": "R4_T1_E03",
                "path": e03_path,
                "format": "png",
                "description": "Visual comparison of observed ranges across the eight platform engagement fields.",
                "columns": [],
                "purpose": (
                    "Visual evidence supporting the comparability note."
                ),
            }
        )
    except Exception as exc:  # pragma: no cover
        limitations.append(f"E03 plot skipped: {exc}")

    # Conversion summary.
    conversion_summary: dict[str, Any] = {}
    for field in CONVERT_FIELDS:
        if field in converted.columns:
            series = converted[field]
            conversion_summary[field] = {
                "dtype": str(series.dtype),
                "missing_count": int(series.isna().sum()),
                "failure_count": int(
                    sum(r["occurrence_count"] for r in failures.get(field, []))
                ),
                "distinct_failure_values": len(failures.get(field, [])),
            }

    exceptions: list[str] = []
    for field in CONVERT_FIELDS:
        if failures.get(field):
            exceptions.append(
                f"{field}: {len(failures[field])} distinct value(s) failed parsing"
            )

    finding = {
        "responsibility_id": responsibility_id,
        "task_id": task_id,
        "run_id": run_id,
        "status": "completed" if not errors else "partial",
        "dataset": {
            "path": data_path or "data/raw/spotify-songs-2023.csv",
            "n_rows": int(df.shape[0]),
            "n_columns": int(df.shape[1]),
        },
        "converted_fields": list(CONVERT_FIELDS),
        "conversion_summary": conversion_summary,
        "conversion_failure_total": len(failure_rows),
        "candidate_engagement_variable_table": variable_table,
        "platform_scale_comparability": comparability,
        "composite_built": False,
        "processed_dataset": processed_path,
        "exceptions": exceptions,
        "evidence_artifacts": evidence_artifacts,
        "limitations": limitations,
        "errors": errors,
    }

    finding_path = os.path.join(findings_dir, f"{responsibility_id}_{task_id}.json")
    with open(finding_path, "w", encoding="utf-8") as fh:
        json.dump(finding, fh, indent=2, default=str)
    artifacts.append(finding_path)

    return finding
