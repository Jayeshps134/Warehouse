"""R6 task T1: song-level metric outlier detection and plausibility assessment.

Parses the string-typed platform fields (streams, in_deezer_playlists,
in_shazam_charts) into numeric values while preserving missing/parse-failure
flags, then computes robust univariate outlier flags (IQR and modified
z-score) for all eight song-level platform metrics. Identifies extreme songs,
inspects whether flags coincide with missingness, parse failures, or
release-year extremes, and summarizes whether outliers look like exceptional
performance versus data-quality/measurement artifacts.

Orchestrated by ``run_song_metric_outliers`` which writes the finding JSON and
two evidence CSVs under output/runs/<run_id>/.
"""

from __future__ import annotations

import json
import os
from typing import Any

import pandas as pd

from src.responsibilities.anomaly_outlier_analysis.data_loader import (
    PLATFORM_METRICS,
    STRING_NUMERIC_FIELDS,
    load_parsed_songs,
    parsing_summary,
)
from src.responsibilities.anomaly_outlier_analysis.robust_outlier_detection import (
    compute_univariate_outlier_flags as _robust_univariate_flags,
)

# Release-year extreme rule: year <= 1950 or year >= 2020, OR year in the
# bottom/top 1% of the released_year distribution.
RELEASE_YEAR_LOW = 1950
RELEASE_YEAR_HIGH = 2020
RELEASE_YEAR_QUANTILE = 0.01

TOP_N_EXTREME_SONGS = 25

FLAG_COLUMNS = [
    "track_name",
    "artist",
    "released_year",
    "metric",
    "parsed_value",
    "is_missing",
    "is_parse_failure",
    "iqr_flag",
    "modified_z_flag",
    "outlier_direction",
]

COINCIDENCE_COLUMNS = [
    "metric",
    "outlier_flag",
    "missing_count",
    "parse_failure_count",
    "release_year_extreme_count",
    "total_count",
    "share",
]


def parse_numeric_with_flags(
    df: pd.DataFrame, columns: list[str] | tuple[str, ...]
) -> pd.DataFrame:
    """Thin wrapper returning the parsed frame with flags for ``columns``.

    The loader already produces ``<col>_parsed``, ``<col>_is_missing`` and
    ``<col>_is_parse_failure`` for every platform metric. This wrapper simply
    validates that those columns exist and returns the frame unchanged so that
    downstream code has a single stable entry point.
    """
    out = df
    for col in columns:
        for suffix in ("_parsed", "_is_missing", "_is_parse_failure"):
            name = f"{col}{suffix}"
            if name not in out.columns:
                raise KeyError(f"missing parsed/flag column: {name}")
    return out


def _release_year_extreme_mask(df: pd.DataFrame) -> pd.Series:
    """Boolean mask of release-year extremes per the documented rule."""
    years = pd.to_numeric(df.get("released_year"), errors="coerce")
    if years.notna().sum() == 0:
        return pd.Series(False, index=df.index)
    low_q = years.quantile(RELEASE_YEAR_QUANTILE)
    high_q = years.quantile(1 - RELEASE_YEAR_QUANTILE)
    mask = (
        (years <= RELEASE_YEAR_LOW)
        | (years >= RELEASE_YEAR_HIGH)
        | (years <= low_q)
        | (years >= high_q)
    )
    return mask.fillna(False).astype(bool)


def compute_univariate_outlier_flags(
    df: pd.DataFrame, metrics: list[str] | tuple[str, ...]
) -> pd.DataFrame:
    """Apply the robust detector to each metric and return a long-format table.

    One row per song x metric with the required flag columns. Missing and
    parse-failure rows are retained with flags False and direction 'none'.
    """
    df = parse_numeric_with_flags(df, metrics)
    track = df.get("track_name", pd.Series([""] * len(df), index=df.index))
    artist = df.get("artist", pd.Series([""] * len(df), index=df.index))
    year = df.get("released_year", pd.Series([float("nan")] * len(df), index=df.index))

    frames: list[pd.DataFrame] = []
    for metric in metrics:
        values = df[f"{metric}_parsed"]
        is_missing = df[f"{metric}_is_missing"].astype(bool)
        is_failure = df[f"{metric}_is_parse_failure"].astype(bool)
        valid_mask = (~is_missing) & (~is_failure) & values.notna()
        flags = _robust_univariate_flags(values, valid_mask=valid_mask)
        block = pd.DataFrame(
            {
                "track_name": track.values,
                "artist": artist.values,
                "released_year": year.values,
                "metric": metric,
                "parsed_value": values.values,
                "is_missing": is_missing.values,
                "is_parse_failure": is_failure.values,
                "iqr_flag": flags["iqr_flag"].values,
                "modified_z_flag": flags["modified_z_flag"].values,
                "outlier_direction": flags["outlier_direction"].values,
            }
        )
        frames.append(block)

    long_df = pd.concat(frames, ignore_index=True)
    long_df = long_df[FLAG_COLUMNS]
    long_df = long_df.sort_values(
        by=["track_name", "artist", "metric"], kind="mergesort"
    ).reset_index(drop=True)
    return long_df


def identify_extreme_songs(flags_df: pd.DataFrame) -> pd.DataFrame:
    """Return songs flagged by either method on at least one metric.

    Output is one row per song with per-metric parsed values and directions,
    plus a count of flagged metrics, sorted by that count descending.
    """
    flagged = flags_df[(flags_df["iqr_flag"]) | (flags_df["modified_z_flag"])]
    if flagged.empty:
        return pd.DataFrame(
            columns=[
                "track_name",
                "artist",
                "released_year",
                "n_flagged_metrics",
                "flagged_metrics",
                "directions",
            ]
        )

    rows: list[dict[str, Any]] = []
    for (track, artist), group in flagged.groupby(["track_name", "artist"], sort=False):
        year = group["released_year"].iloc[0]
        metrics = sorted(group["metric"].unique().tolist())
        directions = {
            m: group.loc[group["metric"] == m, "outlier_direction"].iloc[0]
            for m in metrics
        }
        row: dict[str, Any] = {
            "track_name": track,
            "artist": artist,
            "released_year": year,
            "n_flagged_metrics": len(metrics),
            "flagged_metrics": ";".join(metrics),
            "directions": ";".join(f"{m}:{directions[m]}" for m in metrics),
        }
        for m in metrics:
            row[f"{m}_value"] = group.loc[group["metric"] == m, "parsed_value"].iloc[0]
            row[f"{m}_direction"] = directions[m]
        rows.append(row)

    out = pd.DataFrame(rows)
    out = out.sort_values(
        by=["n_flagged_metrics", "track_name", "artist"],
        ascending=[False, True, True],
        kind="mergesort",
    ).reset_index(drop=True)
    return out


def inspect_outlier_coincidence_with_quality(
    flags_df: pd.DataFrame, df: pd.DataFrame
) -> pd.DataFrame:
    """Cross-tabulate outlier flags against missingness, parse failures, and
    release-year extremes for each metric.

    Release-year extreme rule: year <= 1950 or year >= 2020, OR year in the
    bottom/top 1% of the released_year distribution.
    """
    year_mask = _release_year_extreme_mask(df)
    year_by_index = year_mask

    # Map each long row back to the source row via track/artist/year is fragile;
    # instead recompute the year-extreme flag directly on the long frame.
    years = pd.to_numeric(flags_df["released_year"], errors="coerce")
    if years.notna().sum() > 0:
        low_q = years.quantile(RELEASE_YEAR_QUANTILE)
        high_q = years.quantile(1 - RELEASE_YEAR_QUANTILE)
        long_year_extreme = (
            (years <= RELEASE_YEAR_LOW)
            | (years >= RELEASE_YEAR_HIGH)
            | (years <= low_q)
            | (years >= high_q)
        ).fillna(False).astype(bool)
    else:
        long_year_extreme = pd.Series(False, index=flags_df.index)

    rows: list[dict[str, Any]] = []
    for metric in PLATFORM_METRICS:
        sub = flags_df[flags_df["metric"] == metric]
        if sub.empty:
            continue
        sub_year_extreme = long_year_extreme.loc[sub.index]
        total = int(len(sub))
        for flag_value in (True, False):
            if flag_value:
                mask = sub["iqr_flag"] | sub["modified_z_flag"]
            else:
                mask = ~(sub["iqr_flag"] | sub["modified_z_flag"])
            sel = sub[mask]
            sel_year = sub_year_extreme[mask]
            count = int(len(sel))
            rows.append(
                {
                    "metric": metric,
                    "outlier_flag": bool(flag_value),
                    "missing_count": int(sel["is_missing"].sum()),
                    "parse_failure_count": int(sel["is_parse_failure"].sum()),
                    "release_year_extreme_count": int(sel_year.sum()),
                    "total_count": count,
                    "share": (count / total) if total else 0.0,
                }
            )
    return pd.DataFrame(rows, columns=COINCIDENCE_COLUMNS)


def summarize_song_outlier_plausibility(
    flags_df: pd.DataFrame,
    coincidence_df: pd.DataFrame,
    extreme_songs: pd.DataFrame,
) -> dict[str, Any]:
    """Produce a compact plausibility conclusion per metric and overall."""
    per_metric: dict[str, Any] = {}
    for metric in PLATFORM_METRICS:
        sub = flags_df[flags_df["metric"] == metric]
        if sub.empty:
            continue
        combined = sub["iqr_flag"] | sub["modified_z_flag"]
        n_flagged = int(combined.sum())
        n_high = int((combined & (sub["outlier_direction"] == "high")).sum())
        n_low = int((combined & (sub["outlier_direction"] == "low")).sum())
        miss = int((combined & sub["is_missing"]).sum())
        fail = int((combined & sub["is_parse_failure"]).sum())
        co = coincidence_df[
            (coincidence_df["metric"] == metric)
            & (coincidence_df["outlier_flag"] == True)
        ]
        year_extreme = int(co["release_year_extreme_count"].iloc[0]) if not co.empty else 0

        if n_flagged == 0:
            verdict = "no_outliers_detected"
        elif fail > 0 or miss > 0:
            verdict = "data_quality_artifact"
        elif n_high > 0 and n_low == 0:
            verdict = "exceptional_performance"
        elif n_low > 0 and n_high == 0:
            verdict = "low_tail_measurement_artifact"
        else:
            verdict = "mixed"

        per_metric[metric] = {
            "n_flagged": n_flagged,
            "n_high": n_high,
            "n_low": n_low,
            "flagged_missing": miss,
            "flagged_parse_failure": fail,
            "flagged_release_year_extreme": year_extreme,
            "verdict": verdict,
        }

    total_flagged_songs = int(extreme_songs.shape[0]) if not extreme_songs.empty else 0
    multi_metric = (
        int((extreme_songs["n_flagged_metrics"] >= 2).sum())
        if not extreme_songs.empty and "n_flagged_metrics" in extreme_songs
        else 0
    )
    any_fail = any(v["flagged_parse_failure"] > 0 for v in per_metric.values())
    any_miss = any(v["flagged_missing"] > 0 for v in per_metric.values())

    if any_fail or any_miss:
        overall = (
            "Some outlier flags coincide with missing or non-parseable values, "
            "indicating data-quality/measurement artifacts for those metrics; "
            "remaining high-direction flags on multiple metrics are consistent "
            "with exceptional performance."
        )
    elif multi_metric > 0:
        overall = (
            "Outliers are predominantly high-direction and several songs are "
            "extreme on multiple metrics, consistent with exceptional performance "
            "rather than data-quality artifacts."
        )
    else:
        overall = (
            "Outliers are sparse and mostly single-metric; treat as plausible "
            "but weakly corroborated exceptional performance."
        )

    return {
        "per_metric": per_metric,
        "total_flagged_songs": total_flagged_songs,
        "multi_metric_flagged_songs": multi_metric,
        "overall_conclusion": overall,
    }


def _flag_counts(flags_df: pd.DataFrame) -> dict[str, Any]:
    """Compute per-metric IQR / modified-z / combined flag counts and shares."""
    n_total = int(flags_df["track_name"].nunique()) if not flags_df.empty else 0
    per_metric: dict[str, Any] = {}
    for metric in PLATFORM_METRICS:
        sub = flags_df[flags_df["metric"] == metric]
        if sub.empty:
            continue
        n = int(len(sub))
        iqr_n = int(sub["iqr_flag"].sum())
        mz_n = int(sub["modified_z_flag"].sum())
        comb_n = int((sub["iqr_flag"] | sub["modified_z_flag"]).sum())
        per_metric[metric] = {
            "n": n,
            "iqr_count": iqr_n,
            "iqr_pct": (100.0 * iqr_n / n) if n else 0.0,
            "modified_z_count": mz_n,
            "modified_z_pct": (100.0 * mz_n / n) if n else 0.0,
            "combined_count": comb_n,
            "combined_pct": (100.0 * comb_n / n) if n else 0.0,
        }
    return {"n_songs": n_total, "per_metric": per_metric}


def run_song_metric_outliers(
    run_id: str = "spotify_plan_01",
    responsibility_id: str = "R6",
    task_id: str = "T1",
    data_path: str | None = None,
) -> dict[str, Any]:
    """Orchestrate T1: parse, flag, identify, inspect, summarize, write."""
    errors: list[str] = []
    limitations: list[str] = [
        "IQR and modified z-score are univariate and sensitive to skew and "
        "heavy tails; they do not capture multivariate anomalies.",
        "Modified z-score uses a mean-absolute-deviation fallback when MAD == 0.",
        "Release-year extreme rule: year <= 1950 or >= 2020, or in the bottom/top "
        "1% of the released_year distribution.",
    ]

    if data_path is None:
        df = load_parsed_songs()
    else:
        df = load_parsed_songs(path=data_path)

    metrics = list(PLATFORM_METRICS)
    flags_df = compute_univariate_outlier_flags(df, metrics)
    extreme_songs = identify_extreme_songs(flags_df)
    coincidence_df = inspect_outlier_coincidence_with_quality(flags_df, df)
    plausibility = summarize_song_outlier_plausibility(
        flags_df, coincidence_df, extreme_songs
    )
    flag_counts = _flag_counts(flags_df)
    parse_summary = parsing_summary(df)

    findings_dir = os.path.join("output", "runs", run_id, "findings")
    evidence_dir = os.path.join(
        "output", "runs", run_id, "evidence", f"{responsibility_id}_{task_id}"
    )
    os.makedirs(findings_dir, exist_ok=True)
    os.makedirs(evidence_dir, exist_ok=True)

    artifacts: list[str] = []
    evidence_artifacts: list[dict[str, Any]] = []

    e01_path = os.path.join(evidence_dir, "song_outlier_flags.csv")
    try:
        flags_df.to_csv(e01_path, index=False)
        artifacts.append(e01_path)
        evidence_artifacts.append(
            {
                "artifact_id": "R6_T1_E01",
                "path": e01_path,
                "format": "csv",
                "description": (
                    "Complete per-song outlier flag table covering all songs and "
                    "all eight platform metrics (long format)."
                ),
                "columns": FLAG_COLUMNS,
                "record_count": int(len(flags_df)),
                "purpose": (
                    "Supports song-level outlier detection and coincidence checks."
                ),
            }
        )
    except Exception as exc:  # pragma: no cover
        errors.append(f"E01 write failed: {exc}")

    e02_path = os.path.join(evidence_dir, "outlier_quality_coincidence.csv")
    try:
        coincidence_df.to_csv(e02_path, index=False)
        artifacts.append(e02_path)
        evidence_artifacts.append(
            {
                "artifact_id": "R6_T1_E02",
                "path": e02_path,
                "format": "csv",
                "description": (
                    "Cross-tabulation of outlier flags against missingness, "
                    "parsing failures, and release-year extremes per metric."
                ),
                "columns": COINCIDENCE_COLUMNS,
                "record_count": int(len(coincidence_df)),
                "purpose": (
                    "Supports the conclusion on exceptional performance versus "
                    "data-quality/measurement artifacts."
                ),
            }
        )
    except Exception as exc:  # pragma: no cover
        errors.append(f"E02 write failed: {exc}")

    # Build capped extreme-song list for the finding JSON.
    extreme_list: list[dict[str, Any]] = []
    if not extreme_songs.empty:
        capped = extreme_songs.head(TOP_N_EXTREME_SONGS)
        for _, row in capped.iterrows():
            metric_values: dict[str, Any] = {}
            directions: dict[str, Any] = {}
            for m in PLATFORM_METRICS:
                vcol = f"{m}_value"
                dcol = f"{m}_direction"
                if vcol in row and pd.notna(row[vcol]):
                    metric_values[m] = float(row[vcol])
                    directions[m] = row[dcol]
            extreme_list.append(
                {
                    "track_name": row["track_name"],
                    "artist": row["artist"],
                    "released_year": (
                        int(row["released_year"])
                        if pd.notna(row["released_year"])
                        else None
                    ),
                    "n_flagged_metrics": int(row["n_flagged_metrics"]),
                    "metric_values": metric_values,
                    "outlier_directions": directions,
                }
            )

    coincidence_summary = coincidence_df.to_dict(orient="records")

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
        "metrics": metrics,
        "flag_counts": flag_counts,
        "extreme_songs": extreme_list,
        "extreme_songs_cap": TOP_N_EXTREME_SONGS,
        "extreme_songs_total": int(extreme_songs.shape[0]) if not extreme_songs.empty else 0,
        "parsing_summary": parse_summary,
        "coincidence_summary": coincidence_summary,
        "plausibility": plausibility,
        "evidence_artifacts": evidence_artifacts,
        "limitations": limitations,
        "errors": errors,
    }

    finding_path = os.path.join(findings_dir, f"{responsibility_id}_{task_id}.json")
    with open(finding_path, "w", encoding="utf-8") as fh:
        json.dump(finding, fh, indent=2, default=str)
    artifacts.append(finding_path)

    return finding
