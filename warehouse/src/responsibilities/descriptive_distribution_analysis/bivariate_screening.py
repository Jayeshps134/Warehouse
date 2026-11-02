"""R2 T4: preliminary descriptive bivariate screening of candidate attributes.

Screens candidate explanatory attributes (audio features, release timing,
artist_count, and platform playlist/chart indicators) against popularity
outcomes (streams and chart metrics) using descriptive bivariate summaries
only: Pearson/Spearman correlations, binned trends, and grouped medians/means.

This module performs NO formal inferential tests, NO model fitting, and makes
NO causal claims. Results are intended only to prioritize later formal
relationship analysis. String-typed numeric fields are coerced temporarily
for screening only; no cleaned dataset is persisted.

Outputs (side effects):
- output/runs/<run_id>/findings/<responsibility_id>_<task_id>.json
- output/runs/<run_id>/evidence/<responsibility_id>_<task_id>/bivariate_screening_table.csv
- output/runs/<run_id>/evidence/<responsibility_id>_<task_id>/grouped_medians_by_attribute.csv
- output/runs/<run_id>/evidence/<responsibility_id>_<task_id>/streams_conversion_failures.csv
- output/runs/<run_id>/evidence/<responsibility_id>_<task_id>/screening_effect_direction_summary.png
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from src.responsibilities.descriptive_distribution_analysis.data_loader import (
    STRING_NUMERIC_FIELDS,
    coerce_numeric_with_tracking,
    load_raw_songs,
)

# Candidate audio features (numeric).
AUDIO_FEATURES = (
    "bpm",
    "danceability_%",
    "valence_%",
    "energy_%",
    "acousticness_%",
    "instrumentalness_%",
    "liveness_%",
    "speechiness_%",
)

# Release timing attributes.
RELEASE_YEAR = "released_year"
RELEASE_MONTH = "released_month"
RELEASE_DAY = "released_day"

ARTIST_COUNT = "artist_count"

# Platform playlist/chart indicators (candidate attributes).
PLATFORM_INDICATORS = (
    "in_spotify_playlists",
    "in_spotify_charts",
    "in_apple_playlists",
    "in_apple_charts",
    "in_deezer_playlists",
    "in_deezer_charts",
    "in_shazam_charts",
)

# Popularity outcomes.
STREAMS = "streams"
OUTCOMES = (
    "streams",
    "in_spotify_charts",
    "in_apple_charts",
    "in_deezer_charts",
    "in_shazam_charts",
)

# Profile-evidence expectations (verify, do not force).
PROFILE_STREAMS_UNIQUE = 949
PROFILE_SHazam_MISSING = 50
PROFILE_SHazam_MISSING_SHARE = 0.0525

# Direction thresholds (descriptive only).
DIRECTION_NONE_THRESHOLD = 0.05


def _to_numeric(series: pd.Series) -> pd.Series:
    """Coerce a series to numeric, treating blanks as NaN (no tracking)."""
    return pd.to_numeric(series, errors="coerce")


def _direction(stat: float | None) -> str:
    """Descriptive direction from a correlation-like statistic."""
    if stat is None or stat != stat:
        return "none"
    if stat >= DIRECTION_NONE_THRESHOLD:
        return "positive"
    if stat <= -DIRECTION_NONE_THRESHOLD:
        return "negative"
    return "none"


def _r(value: float | None) -> float | None:
    if value is None or value != value:
        return None
    return round(float(value), 6)


def _missing_note(attr_missing: int, out_missing: int, n: int, total: int) -> str:
    return (
        f"n={n} of {total} rows with both attribute and outcome present; "
        f"attribute missing={attr_missing}, outcome missing={out_missing}"
    )


def _corr_rows(
    attr: str,
    attr_series: pd.Series,
    outcomes: dict[str, pd.Series],
    total: int,
) -> list[dict[str, Any]]:
    """Pearson and Spearman rows for one numeric attribute vs each outcome."""
    rows: list[dict[str, Any]] = []
    attr_missing = int(attr_series.isna().sum())
    for outcome, out_series in outcomes.items():
        out_missing = int(out_series.isna().sum())
        pair = pd.DataFrame({"a": attr_series, "o": out_series}).dropna()
        n = int(pair.shape[0])
        note = _missing_note(attr_missing, out_missing, n, total)
        if n >= 3:
            pearson = pair["a"].corr(pair["o"], method="pearson")
            # Spearman via rank-then-Pearson to avoid a scipy dependency.
            spearman = pair["a"].rank().corr(pair["o"].rank(), method="pearson")
        else:
            pearson = float("nan")
            spearman = float("nan")
        rows.append(
            {
                "attribute": attr,
                "outcome": outcome,
                "method": "pearson",
                "statistic": _r(pearson),
                "direction": _direction(pearson),
                "n": n,
                "missing_note": note,
            }
        )
        rows.append(
            {
                "attribute": attr,
                "outcome": outcome,
                "method": "spearman",
                "statistic": _r(spearman),
                "direction": _direction(spearman),
                "n": n,
                "missing_note": note,
            }
        )
    return rows


def _binned_group_rows(
    attr: str,
    attr_series: pd.Series,
    outcomes: dict[str, pd.Series],
    n_bins: int = 4,
) -> list[dict[str, Any]]:
    """Grouped medians/means of outcomes by quantile bins of a numeric attribute."""
    rows: list[dict[str, Any]] = []
    valid = attr_series.dropna()
    if valid.shape[0] < n_bins:
        return rows
    try:
        bins = pd.qcut(valid, q=n_bins, duplicates="drop")
    except (ValueError, IndexError):
        return rows
    labels = bins.astype(str)
    for outcome, out_series in outcomes.items():
        frame = pd.DataFrame({"group": labels, "o": out_series}).dropna()
        for group, sub in frame.groupby("group", observed=True):
            rows.append(
                {
                    "attribute": attr,
                    "group": str(group),
                    "outcome": outcome,
                    "n": int(sub.shape[0]),
                    "median": _r(sub["o"].median()),
                    "mean": _r(sub["o"].mean()),
                }
            )
    return rows


def _categorical_group_rows(
    attr: str,
    attr_series: pd.Series,
    outcomes: dict[str, pd.Series],
) -> list[dict[str, Any]]:
    """Grouped medians/means of outcomes by categorical attribute values."""
    rows: list[dict[str, Any]] = []
    for outcome, out_series in outcomes.items():
        frame = pd.DataFrame({"group": attr_series, "o": out_series}).dropna()
        for group, sub in frame.groupby("group", observed=True):
            rows.append(
                {
                    "attribute": attr,
                    "group": str(group),
                    "outcome": outcome,
                    "n": int(sub.shape[0]),
                    "median": _r(sub["o"].median()),
                    "mean": _r(sub["o"].mean()),
                }
            )
    return rows


def _grouped_summary_rows(
    attr: str,
    attr_series: pd.Series,
    outcomes: dict[str, pd.Series],
    total: int,
) -> list[dict[str, Any]]:
    """One grouped-summary row per outcome (spread of group medians)."""
    rows: list[dict[str, Any]] = []
    attr_missing = int(attr_series.isna().sum())
    for outcome, out_series in outcomes.items():
        out_missing = int(out_series.isna().sum())
        frame = pd.DataFrame({"g": attr_series, "o": out_series}).dropna()
        n = int(frame.shape[0])
        note = _missing_note(attr_missing, out_missing, n, total)
        if n > 0 and frame["g"].nunique() > 1:
            medians = frame.groupby("g", observed=True)["o"].median()
            spread = float(medians.max() - medians.min())
            # Direction from monotonic trend of group medians vs group order.
            ordered = medians.sort_index()
            if len(ordered) >= 2:
                diffs = np.diff(ordered.values.astype(float))
                net = float(ordered.values[-1] - ordered.values[0])
                direction = _direction(np.sign(net) * min(1.0, abs(net) / (abs(net) + 1e-9)))
                if net == 0:
                    direction = "none"
            else:
                direction = "none"
        else:
            spread = float("nan")
            direction = "none"
        rows.append(
            {
                "attribute": attr,
                "outcome": outcome,
                "method": "grouped_median_spread",
                "statistic": _r(spread),
                "direction": direction,
                "n": n,
                "missing_note": note,
            }
        )
    return rows


def screen_audio_features_vs_popularity(
    df: pd.DataFrame,
    outcomes: dict[str, pd.Series],
) -> dict[str, Any]:
    """Screen audio features against popularity outcomes (descriptive only)."""
    total = int(len(df))
    table_rows: list[dict[str, Any]] = []
    group_rows: list[dict[str, Any]] = []
    for feature in AUDIO_FEATURES:
        if feature not in df.columns:
            continue
        series = _to_numeric(df[feature])
        table_rows.extend(_corr_rows(feature, series, outcomes, total))
        table_rows.extend(_grouped_summary_rows(feature, series, outcomes, total))
        group_rows.extend(_binned_group_rows(feature, series, outcomes))
    return {"table_rows": table_rows, "group_rows": group_rows}


def screen_release_timing_vs_popularity(
    df: pd.DataFrame,
    outcomes: dict[str, pd.Series],
) -> dict[str, Any]:
    """Screen release timing attributes against popularity outcomes."""
    total = int(len(df))
    table_rows: list[dict[str, Any]] = []
    group_rows: list[dict[str, Any]] = []
    for attr in (RELEASE_YEAR, RELEASE_MONTH, RELEASE_DAY):
        if attr not in df.columns:
            continue
        series = _to_numeric(df[attr])
        table_rows.extend(_corr_rows(attr, series, outcomes, total))
        table_rows.extend(_grouped_summary_rows(attr, series, outcomes, total))
        if attr == RELEASE_MONTH:
            # Categorical grouping by month value.
            group_rows.extend(_categorical_group_rows(attr, series, outcomes))
        else:
            group_rows.extend(_binned_group_rows(attr, series, outcomes))
    return {"table_rows": table_rows, "group_rows": group_rows}


def screen_artist_count_vs_popularity(
    df: pd.DataFrame,
    outcomes: dict[str, pd.Series],
) -> dict[str, Any]:
    """Screen artist_count (discrete) against popularity outcomes."""
    total = int(len(df))
    table_rows: list[dict[str, Any]] = []
    group_rows: list[dict[str, Any]] = []
    if ARTIST_COUNT not in df.columns:
        return {"table_rows": table_rows, "group_rows": group_rows}
    series = _to_numeric(df[ARTIST_COUNT])
    table_rows.extend(_corr_rows(ARTIST_COUNT, series, outcomes, total))
    table_rows.extend(_grouped_summary_rows(ARTIST_COUNT, series, outcomes, total))
    group_rows.extend(_categorical_group_rows(ARTIST_COUNT, series, outcomes))
    return {"table_rows": table_rows, "group_rows": group_rows}


def screen_platform_indicators_vs_popularity(
    df: pd.DataFrame,
    outcomes: dict[str, pd.Series],
) -> dict[str, Any]:
    """Screen platform playlist/chart indicators against popularity outcomes.

    These are engagement indicators, not causal drivers.
    """
    total = int(len(df))
    table_rows: list[dict[str, Any]] = []
    group_rows: list[dict[str, Any]] = []
    for indicator in PLATFORM_INDICATORS:
        if indicator not in df.columns:
            continue
        series = _to_numeric(df[indicator])
        table_rows.extend(_corr_rows(indicator, series, outcomes, total))
        table_rows.extend(_grouped_summary_rows(indicator, series, outcomes, total))
        group_rows.extend(_binned_group_rows(indicator, series, outcomes))
    return {"table_rows": table_rows, "group_rows": group_rows}


def _write_effect_direction_png(table_rows: list[dict[str, Any]], path: Path) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    corr_rows = [r for r in table_rows if r["method"] in ("pearson", "spearman")]
    if not corr_rows:
        fig, ax = plt.subplots(figsize=(6, 4))
        ax.text(0.5, 0.5, "no correlation rows", ha="center")
        fig.savefig(path, dpi=100)
        plt.close(fig)
        return

    frame = pd.DataFrame(corr_rows)
    frame["statistic"] = pd.to_numeric(frame["statistic"], errors="coerce")
    pivot = frame.pivot_table(
        index=["attribute", "outcome"],
        columns="method",
        values="statistic",
        aggfunc="first",
    )
    pivot = pivot.reindex(columns=["pearson", "spearman"])
    labels = [f"{a} | {o}" for a, o in pivot.index]
    fig, ax = plt.subplots(figsize=(8, max(4, 0.28 * len(labels))))
    im = ax.imshow(pivot.values.astype(float), cmap="coolwarm", vmin=-1, vmax=1, aspect="auto")
    ax.set_xticks(range(pivot.shape[1]))
    ax.set_xticklabels(pivot.columns)
    ax.set_yticks(range(len(labels)))
    ax.set_yticklabels(labels, fontsize=7)
    ax.set_title("Screening effect direction (correlation sign/magnitude)")
    fig.colorbar(im, ax=ax, label="correlation")
    fig.tight_layout()
    fig.savefig(path, dpi=100)
    plt.close(fig)


def _artifact_ref(
    artifact_id: str,
    path: Path,
    fmt: str,
    description: str,
    purpose: str,
    columns: list[str] | None = None,
    record_count: int | None = None,
) -> dict[str, Any]:
    ref: dict[str, Any] = {
        "artifact_id": artifact_id,
        "path": str(path),
        "format": fmt,
        "description": description,
        "purpose": purpose,
    }
    if columns is not None:
        ref["columns"] = columns
    if record_count is not None:
        ref["record_count"] = record_count
    return ref


def run_bivariate_screening(
    run_id: str,
    responsibility_id: str = "R2",
    task_id: str = "T4",
) -> dict[str, Any]:
    """Orchestrate T4 screening, write finding JSON and four evidence artifacts."""
    errors: list[str] = []
    limitations: list[str] = [
        "Descriptive bivariate summaries only; NO formal inferential tests, "
        "model fitting, or causal claims were performed.",
        "Results are intended only to prioritize later formal relationship analysis.",
        "Correlations use pairwise-complete observations; pairwise n varies by pair.",
        "Platform indicators are engagement indicators, not causal drivers.",
        "String-typed numeric fields were coerced temporarily for screening only; "
        "no cleaned dataset was persisted.",
    ]
    checks: list[dict[str, Any]] = []

    df = load_raw_songs()
    total = int(len(df))

    # Temporary numeric coercion with tracking for string-typed numeric fields.
    coerced = df.copy()
    conversion_reports: list[dict[str, Any]] = []
    for field in STRING_NUMERIC_FIELDS:
        if field not in coerced.columns:
            continue
        series, report = coerce_numeric_with_tracking(coerced[field], field)
        coerced[field] = series
        conversion_reports.append(report)

    # Build outcome series (numeric).
    outcomes: dict[str, pd.Series] = {}
    for outcome in OUTCOMES:
        if outcome in coerced.columns:
            outcomes[outcome] = _to_numeric(coerced[outcome])

    audio = screen_audio_features_vs_popularity(coerced, outcomes)
    release = screen_release_timing_vs_popularity(coerced, outcomes)
    artist = screen_artist_count_vs_popularity(coerced, outcomes)
    platform = screen_platform_indicators_vs_popularity(coerced, outcomes)

    table_rows = (
        audio["table_rows"]
        + release["table_rows"]
        + artist["table_rows"]
        + platform["table_rows"]
    )
    group_rows = (
        audio["group_rows"]
        + release["group_rows"]
        + artist["group_rows"]
        + platform["group_rows"]
    )

    base = Path("output") / "runs" / run_id
    findings_dir = base / "findings"
    evidence_dir = base / "evidence" / f"{responsibility_id}_{task_id}"
    findings_dir.mkdir(parents=True, exist_ok=True)
    evidence_dir.mkdir(parents=True, exist_ok=True)

    e01 = evidence_dir / "bivariate_screening_table.csv"
    e02 = evidence_dir / "grouped_medians_by_attribute.csv"
    e03 = evidence_dir / "streams_conversion_failures.csv"
    e04 = evidence_dir / "screening_effect_direction_summary.png"

    evidence_artifacts: list[dict[str, Any]] = []

    try:
        table = pd.DataFrame(
            table_rows,
            columns=["attribute", "outcome", "method", "statistic", "direction", "n", "missing_note"],
        )
        table.to_csv(e01, index=False)
        evidence_artifacts.append(
            _artifact_ref(
                "R2_T4_E01",
                e01,
                "csv",
                "Full descriptive bivariate screening table for each candidate attribute against each popularity outcome.",
                "Supports the screening conclusions.",
                columns=["attribute", "outcome", "method", "statistic", "direction", "n", "missing_note"],
                record_count=int(table.shape[0]),
            )
        )
    except Exception as exc:  # noqa: BLE001
        errors.append(f"E01 failed: {exc}")

    try:
        grouped = pd.DataFrame(
            group_rows,
            columns=["attribute", "group", "outcome", "n", "median", "mean"],
        )
        grouped.to_csv(e02, index=False)
        evidence_artifacts.append(
            _artifact_ref(
                "R2_T4_E02",
                e02,
                "csv",
                "Grouped medians and means of popularity outcomes by binned or categorical candidate attributes, with group sample sizes.",
                "Supports grouped-summary conclusions.",
                columns=["attribute", "group", "outcome", "n", "median", "mean"],
                record_count=int(grouped.shape[0]),
            )
        )
    except Exception as exc:  # noqa: BLE001
        errors.append(f"E02 failed: {exc}")

    try:
        conv_cols = ["field", "total_rows", "converted_count", "failure_count", "example_failures"]
        conv_df = pd.DataFrame(conversion_reports)
        for c in conv_cols:
            if c not in conv_df.columns:
                conv_df[c] = ""
        conv_df[conv_cols].to_csv(e03, index=False)
        evidence_artifacts.append(
            _artifact_ref(
                "R2_T4_E03",
                e03,
                "csv",
                "Record of temporary numeric conversion outcomes for streams (and other string-typed numeric fields) used in T4 screening.",
                "Supports the documented conversion requirement.",
                columns=conv_cols,
                record_count=int(conv_df.shape[0]),
            )
        )
    except Exception as exc:  # noqa: BLE001
        errors.append(f"E03 failed: {exc}")

    try:
        _write_effect_direction_png(table_rows, e04)
        evidence_artifacts.append(
            _artifact_ref(
                "R2_T4_E04",
                e04,
                "png",
                "Visual summary of effect directions and relative magnitudes across screened attribute-outcome pairs.",
                "Supports prioritization conclusions.",
            )
        )
    except Exception as exc:  # noqa: BLE001
        errors.append(f"E04 failed: {exc}")

    # Streams conversion summary.
    streams_report = next(
        (r for r in conversion_reports if r["field"] == STREAMS),
        {
            "field": STREAMS,
            "total_rows": total,
            "converted_count": 0,
            "failure_count": 0,
            "example_failures": "",
        },
    )

    # Most pronounced preliminary patterns: top |pearson| pairs.
    corr_rows = [r for r in table_rows if r["method"] == "pearson" and r["statistic"] is not None]
    ranked = sorted(corr_rows, key=lambda r: abs(r["statistic"]), reverse=True)
    top_patterns = [
        {
            "attribute": r["attribute"],
            "outcome": r["outcome"],
            "pearson": r["statistic"],
            "direction": r["direction"],
            "n": r["n"],
        }
        for r in ranked[:10]
    ]

    # Compact per-pair screening results (pearson + spearman).
    pair_results: list[dict[str, Any]] = []
    for r in table_rows:
        if r["method"] in ("pearson", "spearman"):
            pair_results.append(
                {
                    "attribute": r["attribute"],
                    "outcome": r["outcome"],
                    "method": r["method"],
                    "statistic": r["statistic"],
                    "direction": r["direction"],
                    "n": r["n"],
                    "missing_note": r["missing_note"],
                }
            )

    # Discrepancy notes vs profile evidence (report, do not force).
    discrepancies: list[str] = []
    if STREAMS in coerced.columns:
        streams_unique = int(coerced[STREAMS].dropna().nunique())
        if streams_unique != PROFILE_STREAMS_UNIQUE:
            discrepancies.append(
                f"streams unique observed {streams_unique} vs profile {PROFILE_STREAMS_UNIQUE}"
            )
    if "in_shazam_charts" in coerced.columns:
        shazam_missing = int(coerced["in_shazam_charts"].isna().sum())
        if shazam_missing != PROFILE_SHazam_MISSING:
            discrepancies.append(
                f"in_shazam_charts missing observed {shazam_missing} vs profile {PROFILE_SHazam_MISSING}"
            )

    checks.append(
        {
            "name": "screening_table_nonempty",
            "passed": len(table_rows) > 0,
            "details": f"table_rows={len(table_rows)}",
        }
    )
    checks.append(
        {
            "name": "grouped_rows_nonempty",
            "passed": len(group_rows) > 0,
            "details": f"group_rows={len(group_rows)}",
        }
    )
    checks.append(
        {
            "name": "streams_conversion_tracked",
            "passed": streams_report.get("converted_count", 0) > 0,
            "details": (
                f"converted={streams_report.get('converted_count')}, "
                f"failures={streams_report.get('failure_count')}"
            ),
        }
    )

    status = "completed" if not errors and len(evidence_artifacts) == 4 else "partial"

    finding: dict[str, Any] = {
        "responsibility_id": responsibility_id,
        "task_id": task_id,
        "run_id": run_id,
        "status": status,
        "row_count": total,
        "no_inference_statement": (
            "No formal inferential tests, model fitting, or causal claims were "
            "performed. All results are descriptive bivariate summaries only and "
            "are intended solely to prioritize later formal relationship analysis."
        ),
        "outcomes_screened": list(outcomes.keys()),
        "attributes_screened": {
            "audio_features": list(AUDIO_FEATURES),
            "release_timing": [RELEASE_YEAR, RELEASE_MONTH, RELEASE_DAY],
            "artist_count": [ARTIST_COUNT],
            "platform_indicators": list(PLATFORM_INDICATORS),
        },
        "screening_results": pair_results,
        "most_pronounced_patterns": top_patterns,
        "streams_conversion_outcomes": {
            "converted_count": streams_report.get("converted_count"),
            "failure_count": streams_report.get("failure_count"),
            "example_failures": streams_report.get("example_failures", ""),
        },
        "all_conversion_reports": conversion_reports,
        "discrepancies_vs_profile_evidence": discrepancies,
        "checks": checks,
        "limitations": limitations,
        "errors": errors,
        "evidence_artifacts": evidence_artifacts,
    }

    finding_path = findings_dir / f"{responsibility_id}_{task_id}.json"
    with finding_path.open("w", encoding="utf-8") as fh:
        json.dump(finding, fh, indent=2, default=str)

    return finding
