"""Descriptive distribution summaries for R2 task T1.

Computes per-metric distribution statistics, zero/low-end prevalence, skew and
tail indicators, top-song concentration, and a scale-aware cross-platform
comparison for the Spotify songs dataset. Orchestrated by
``run_distribution_summary`` which writes the compact finding JSON and the four
declared evidence artifacts.

This module performs descriptive summaries only: no formal inference, modeling,
or causal claims. String-typed numeric fields are coerced temporarily for
summaries only; no cleaned dataset is persisted.
"""

from __future__ import annotations

import json
import os
from typing import Any

import numpy as np
import pandas as pd

from src.responsibilities.descriptive_distribution_analysis.data_loader import (
    STRING_NUMERIC_FIELDS,
    coerce_string_numeric_fields,
    load_raw_songs,
)

# The eight platform metrics summarized by T1.
PLATFORM_METRICS = (
    "streams",
    "in_spotify_playlists",
    "in_spotify_charts",
    "in_apple_playlists",
    "in_apple_charts",
    "in_deezer_playlists",
    "in_deezer_charts",
    "in_shazam_charts",
)

# Low-end threshold: a value is "low-end" if it is <= the 10th percentile of the
# metric's non-missing values (and > 0). Zero values are counted separately.
LOW_END_QUANTILE = 0.10

# Top-k values used for concentration.
TOP_K_VALUES = (1, 5, 10, 25, 50, 100)

# Metrics for which top-song concentration is computed.
CONCENTRATION_METRICS = ("streams", "in_spotify_playlists")


def _numeric_frame(df: pd.DataFrame) -> tuple[pd.DataFrame, list[dict[str, Any]]]:
    """Return a copy of df with all platform metrics coerced to numeric.

    String-typed fields use the tracked coercion helper; other metrics are
    coerced with ``pd.to_numeric`` (errors -> NaN). Returns (frame, reports).
    """
    out = df.copy()
    reports: list[dict[str, Any]] = []
    for metric in PLATFORM_METRICS:
        if metric not in out.columns:
            out[metric] = np.nan
            continue
        if metric in STRING_NUMERIC_FIELDS:
            continue  # handled below with tracking
        out[metric] = pd.to_numeric(out[metric], errors="coerce")
    out, reports = coerce_string_numeric_fields(out, STRING_NUMERIC_FIELDS)
    return out, reports


def summarize_platform_metric_distributions(
    df: pd.DataFrame,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Compute count/missing/min/quartiles/mean/max/std per platform metric.

    Returns (rows, conversion_reports). ``rows`` is a list of dicts with keys:
    metric, count, missing, min, q1, median, q3, mean, max, std.
    """
    num, reports = _numeric_frame(df)
    rows: list[dict[str, Any]] = []
    for metric in PLATFORM_METRICS:
        series = num[metric]
        valid = series.dropna()
        count = int(valid.shape[0])
        missing = int(series.isna().sum())
        if count > 0:
            row = {
                "metric": metric,
                "count": count,
                "missing": missing,
                "min": float(valid.min()),
                "q1": float(valid.quantile(0.25)),
                "median": float(valid.median()),
                "q3": float(valid.quantile(0.75)),
                "mean": float(valid.mean()),
                "max": float(valid.max()),
                "std": float(valid.std(ddof=1)) if count > 1 else 0.0,
            }
        else:
            row = {
                "metric": metric,
                "count": 0,
                "missing": missing,
                "min": None,
                "q1": None,
                "median": None,
                "q3": None,
                "mean": None,
                "max": None,
                "std": None,
            }
        rows.append(row)
    return rows, reports


def assess_zero_and_low_end_prevalence(
    df: pd.DataFrame,
) -> list[dict[str, Any]]:
    """Count zeros and low-end values per metric.

    Low-end threshold: values > 0 and <= the 10th percentile of non-missing
    values (LOW_END_QUANTILE = 0.10). Returns list of dicts with keys:
    metric, zero_count, low_end_count, low_end_threshold.
    """
    num, _ = _numeric_frame(df)
    rows: list[dict[str, Any]] = []
    for metric in PLATFORM_METRICS:
        series = num[metric]
        valid = series.dropna()
        zero_count = int((valid == 0).sum())
        if valid.shape[0] > 0:
            threshold = float(valid.quantile(LOW_END_QUANTILE))
            low_end_count = int(((valid > 0) & (valid <= threshold)).sum())
        else:
            threshold = None
            low_end_count = 0
        rows.append(
            {
                "metric": metric,
                "zero_count": zero_count,
                "low_end_count": low_end_count,
                "low_end_threshold": threshold,
            }
        )
    return rows


def compute_skew_and_tail_indicators(
    df: pd.DataFrame,
) -> list[dict[str, Any]]:
    """Compute skewness and tail indicators per metric.

    Indicators:
      - skew_indicator: Fisher-Pearson skewness of non-missing values.
      - max_over_median: max / median (tail heaviness; None if median == 0).
      - top_decile_share: share of total metric held by the top 10% of songs.
    Returns list of dicts with keys: metric, skew_indicator, max_over_median,
    top_decile_share.
    """
    num, _ = _numeric_frame(df)
    rows: list[dict[str, Any]] = []
    for metric in PLATFORM_METRICS:
        valid = num[metric].dropna()
        n = valid.shape[0]
        if n == 0:
            rows.append(
                {
                    "metric": metric,
                    "skew_indicator": None,
                    "max_over_median": None,
                    "top_decile_share": None,
                }
            )
            continue
        skew = float(valid.skew()) if n > 2 else None
        median = float(valid.median())
        max_over_median = float(valid.max() / median) if median != 0 else None
        total = float(valid.sum())
        if total > 0:
            k = max(1, int(np.ceil(n * 0.10)))
            top_sum = float(valid.nlargest(k).sum())
            top_decile_share = top_sum / total
        else:
            top_decile_share = None
        rows.append(
            {
                "metric": metric,
                "skew_indicator": skew,
                "max_over_median": max_over_median,
                "top_decile_share": top_decile_share,
            }
        )
    return rows


def compute_top_song_concentration(
    df: pd.DataFrame,
    metrics: tuple[str, ...] = CONCENTRATION_METRICS,
    ks: tuple[int, ...] = TOP_K_VALUES,
) -> list[dict[str, Any]]:
    """Compute top-k cumulative share of total metric for given metrics.

    Returns list of dicts with keys: metric, k, top_k_sum, total_sum, share.
    """
    num, _ = _numeric_frame(df)
    rows: list[dict[str, Any]] = []
    for metric in metrics:
        valid = num[metric].dropna()
        total = float(valid.sum())
        for k in ks:
            top_sum = float(valid.nlargest(k).sum()) if valid.shape[0] > 0 else 0.0
            share = (top_sum / total) if total > 0 else None
            rows.append(
                {
                    "metric": metric,
                    "k": int(k),
                    "top_k_sum": top_sum,
                    "total_sum": total,
                    "share": share,
                }
            )
    return rows


def compare_cross_platform_scales(
    distribution_rows: list[dict[str, Any]],
) -> dict[str, Any]:
    """Scale-aware cross-platform comparison.

    Explicitly notes that metrics have differing scales and does NOT rank
    platforms on raw magnitudes without scale caveats. Reports per-metric
    scale descriptors (median, mean, max) and a scale-ratio summary relative
    to the smallest median, plus a caveat string.
    """
    medians = {
        r["metric"]: r["median"]
        for r in distribution_rows
        if r.get("median") is not None
    }
    positive_medians = {m: v for m, v in medians.items() if v and v > 0}
    scale_ratios: dict[str, Any] = {}
    if positive_medians:
        smallest = min(positive_medians.values())
        for m, v in positive_medians.items():
            scale_ratios[m] = float(v / smallest)
    per_metric = {
        r["metric"]: {
            "median": r.get("median"),
            "mean": r.get("mean"),
            "max": r.get("max"),
        }
        for r in distribution_rows
    }
    return {
        "caveat": (
            "Platform metrics are on different scales (e.g. playlist counts vs "
            "chart counts vs stream counts). Raw magnitudes are NOT comparable "
            "across platforms and no platform ranking is implied. Compare only "
            "within-metric distributions or after explicit normalization."
        ),
        "per_metric_scale": per_metric,
        "median_scale_ratio_vs_smallest": scale_ratios,
        "ranking_performed": False,
    }


def run_distribution_summary(
    run_id: str = "spotify_plan_01",
    responsibility_id: str = "R2",
    task_id: str = "T1",
    data_path: str | None = None,
) -> dict[str, Any]:
    """Orchestrate T1: compute summaries, write finding JSON and evidence.

    Writes:
      output/runs/<run_id>/findings/<responsibility_id>_<task_id>.json
      output/runs/<run_id>/evidence/<responsibility_id>_<task_id>/platform_metric_distribution_table.csv
      output/runs/<run_id>/evidence/<responsibility_id>_<task_id>/numeric_conversion_failures.csv
      output/runs/<run_id>/evidence/<responsibility_id>_<task_id>/top_song_concentration.csv
      output/runs/<run_id>/evidence/<responsibility_id>_<task_id>/platform_metric_distributions.png
    Returns the finding dict.
    """
    errors: list[str] = []
    limitations: list[str] = []

    if data_path is None:
        df = load_raw_songs()
    else:
        df = load_raw_songs(path=data_path)

    dist_rows, conversion_reports = summarize_platform_metric_distributions(df)
    zero_rows = assess_zero_and_low_end_prevalence(df)
    skew_rows = compute_skew_and_tail_indicators(df)
    concentration_rows = compute_top_song_concentration(df)
    cross_platform = compare_cross_platform_scales(dist_rows)

    # Merge zero/low-end and skew indicators into the distribution table.
    zero_by_metric = {r["metric"]: r for r in zero_rows}
    skew_by_metric = {r["metric"]: r for r in skew_rows}
    table_rows: list[dict[str, Any]] = []
    for r in dist_rows:
        m = r["metric"]
        z = zero_by_metric.get(m, {})
        s = skew_by_metric.get(m, {})
        table_rows.append(
            {
                "metric": m,
                "count": r["count"],
                "missing": r["missing"],
                "min": r["min"],
                "q1": r["q1"],
                "median": r["median"],
                "q3": r["q3"],
                "mean": r["mean"],
                "max": r["max"],
                "std": r["std"],
                "zero_count": z.get("zero_count"),
                "low_end_count": z.get("low_end_count"),
                "skew_indicator": s.get("skew_indicator"),
            }
        )

    # Output directories.
    findings_dir = os.path.join("output", "runs", run_id, "findings")
    evidence_dir = os.path.join(
        "output", "runs", run_id, "evidence", f"{responsibility_id}_{task_id}"
    )
    os.makedirs(findings_dir, exist_ok=True)
    os.makedirs(evidence_dir, exist_ok=True)

    artifacts: list[str] = []
    evidence_artifacts: list[dict[str, Any]] = []

    # E01: distribution table.
    e01_path = os.path.join(evidence_dir, "platform_metric_distribution_table.csv")
    try:
        pd.DataFrame(table_rows).to_csv(e01_path, index=False)
        artifacts.append(e01_path)
        evidence_artifacts.append(
            {
                "artifact_id": "R2_T1_E01",
                "path": e01_path,
                "format": "csv",
                "description": (
                    "Full per-metric distribution summary for the eight platform "
                    "metrics with count, missingness, min, quartiles, median, "
                    "mean, max, std, zero/low-end prevalence, and skew indicator."
                ),
                "columns": [
                    "metric",
                    "count",
                    "missing",
                    "min",
                    "q1",
                    "median",
                    "q3",
                    "mean",
                    "max",
                    "std",
                    "zero_count",
                    "low_end_count",
                    "skew_indicator",
                ],
                "record_count": len(table_rows),
                "purpose": "Detailed supporting evidence for T1 distribution conclusions.",
            }
        )
    except Exception as exc:  # pragma: no cover
        errors.append(f"E01 write failed: {exc}")

    # E02: numeric conversion failures.
    e02_path = os.path.join(evidence_dir, "numeric_conversion_failures.csv")
    try:
        conv_cols = [
            "field",
            "total_rows",
            "converted_count",
            "failure_count",
            "example_failures",
        ]
        conv_df = pd.DataFrame(conversion_reports)
        for c in conv_cols:
            if c not in conv_df.columns:
                conv_df[c] = ""
        conv_df[conv_cols].to_csv(e02_path, index=False)
        artifacts.append(e02_path)
        evidence_artifacts.append(
            {
                "artifact_id": "R2_T1_E02",
                "path": e02_path,
                "format": "csv",
                "description": (
                    "Temporary numeric conversion outcomes for string-typed "
                    "fields streams, in_deezer_playlists, in_shazam_charts with "
                    "per-field converted and failure counts and example failures."
                ),
                "columns": conv_cols,
                "record_count": len(conversion_reports),
                "purpose": "Documents conversion failures required by the T1 task.",
            }
        )
    except Exception as exc:  # pragma: no cover
        errors.append(f"E02 write failed: {exc}")

    # E03: top-song concentration.
    e03_path = os.path.join(evidence_dir, "top_song_concentration.csv")
    try:
        pd.DataFrame(concentration_rows).to_csv(e03_path, index=False)
        artifacts.append(e03_path)
        evidence_artifacts.append(
            {
                "artifact_id": "R2_T1_E03",
                "path": e03_path,
                "format": "csv",
                "description": (
                    "Top-k song concentration for streams and in_spotify_playlists "
                    "showing cumulative share of total metric held by top-k songs."
                ),
                "columns": ["metric", "k", "top_k_sum", "total_sum", "share"],
                "record_count": len(concentration_rows),
                "purpose": "Detailed concentration evidence supporting T1 tail/concentration conclusions.",
            }
        )
    except Exception as exc:  # pragma: no cover
        errors.append(f"E03 write failed: {exc}")

    # E04: scale-aware distribution plot.
    e04_path = os.path.join(evidence_dir, "platform_metric_distributions.png")
    try:
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt

        num, _ = _numeric_frame(df)
        fig, axes = plt.subplots(4, 2, figsize=(14, 16))
        axes = axes.flatten()
        for i, metric in enumerate(PLATFORM_METRICS):
            ax = axes[i]
            valid = num[metric].dropna()
            if valid.shape[0] > 0:
                ax.hist(valid, bins=40, color="#1f77b4", alpha=0.8)
                ax.set_title(f"{metric} (n={valid.shape[0]})")
                ax.set_xlabel(metric)
                ax.set_ylabel("count")
            else:
                ax.set_title(f"{metric} (no data)")
        fig.suptitle(
            "Platform metric distributions (independent per-metric scales; "
            "not comparable across panels)",
            fontsize=12,
        )
        fig.tight_layout(rect=[0, 0, 1, 0.97])
        fig.savefig(e04_path, dpi=100)
        plt.close(fig)
        artifacts.append(e04_path)
        evidence_artifacts.append(
            {
                "artifact_id": "R2_T1_E04",
                "path": e04_path,
                "format": "png",
                "description": (
                    "Visual comparison of the eight platform metric "
                    "distributions using independent per-metric scale panels."
                ),
                "columns": [],
                "purpose": "Visual evidence supporting cross-platform scale comparison in T1.",
            }
        )
    except Exception as exc:  # pragma: no cover
        errors.append(f"E04 write failed: {exc}")

    # Build finding JSON.
    conversion_summary = {
        r["field"]: {
            "total_rows": r["total_rows"],
            "converted_count": r["converted_count"],
            "failure_count": r["failure_count"],
            "missing_count": r.get("missing_count"),
            "example_failures": r.get("example_failures", ""),
        }
        for r in conversion_reports
    }

    total_missing = {r["metric"]: r["missing"] for r in dist_rows}

    exceptions: list[str] = []
    for r in conversion_reports:
        if r.get("failure_count"):
            exceptions.append(
                f"{r['field']}: {r['failure_count']} value(s) failed temporary "
                f"numeric conversion (examples: {r.get('example_failures', '')})"
            )
        if r.get("missing_count"):
            exceptions.append(
                f"{r['field']}: {r['missing_count']} missing value(s) excluded from summaries"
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
        "metric_distributions": table_rows,
        "zero_and_low_end_prevalence": zero_rows,
        "skew_and_tail_indicators": skew_rows,
        "numeric_conversion_outcomes": conversion_summary,
        "cross_platform_scale_comparison": cross_platform,
        "top_song_concentration": concentration_rows,
        "missing_value_totals": total_missing,
        "low_end_threshold_definition": (
            "low_end_count = count of values > 0 and <= 10th percentile of "
            "non-missing values (LOW_END_QUANTILE=0.10); zero_count counted separately"
        ),
        "skew_indicator_definition": (
            "skew_indicator = Fisher-Pearson skewness; max_over_median and "
            "top_decile_share (top 10% of songs' share of total) also reported"
        ),
        "top_k_values": list(TOP_K_VALUES),
        "exceptions": exceptions,
        "evidence_artifacts": evidence_artifacts,
        "limitations": limitations,
        "errors": errors,
    }

    finding_path = os.path.join(
        findings_dir, f"{responsibility_id}_{task_id}.json"
    )
    with open(finding_path, "w", encoding="utf-8") as fh:
        json.dump(finding, fh, indent=2, default=str)

    return finding
