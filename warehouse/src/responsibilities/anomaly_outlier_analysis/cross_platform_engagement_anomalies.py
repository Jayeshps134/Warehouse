"""R6 task T4: cross-platform engagement anomaly detection.

Builds within-platform percentile indicators for the seven platform
playlist/chart metrics (Spotify, Apple, Deezer, Shazam) plus a Spotify-streams
percentile, then detects songs whose cross-platform profiles are highly
inconsistent (e.g. high Spotify streams but low playlist/chart presence, or
large dispersion across platform percentiles). Flagged songs are listed with
raw/parsed values, percentiles and missingness, and the assessment quantifies
whether the inconsistencies coincide with known missingness (in_shazam_charts)
or parse failures (in_deezer_playlists) versus reflecting genuinely unusual
engagement.

Orchestrated by ``run_cross_platform_engagement_anomalies`` which writes the
finding JSON and two evidence CSVs under output/runs/<run_id>/.
"""

from __future__ import annotations

import json
import os
from typing import Any

import numpy as np
import pandas as pd

from src.responsibilities.anomaly_outlier_analysis.data_loader import (
    load_parsed_songs,
    parsing_summary,
)

# Platform metric -> within-platform percentile column name.
PLATFORM_PCT_MAP = {
    "in_spotify_playlists": "spotify_playlists_pct",
    "in_spotify_charts": "spotify_charts_pct",
    "in_apple_playlists": "apple_playlists_pct",
    "in_apple_charts": "apple_charts_pct",
    "in_deezer_playlists": "deezer_playlists_pct",
    "in_deezer_charts": "deezer_charts_pct",
    "in_shazam_charts": "shazam_charts_pct",
}

PCT_COLUMNS = list(PLATFORM_PCT_MAP.values())

# Platform label used in the long-format E02 evidence.
PLATFORM_LABELS = {
    "in_spotify_playlists": "spotify_playlists",
    "in_spotify_charts": "spotify_charts",
    "in_apple_playlists": "apple_playlists",
    "in_apple_charts": "apple_charts",
    "in_deezer_playlists": "deezer_playlists",
    "in_deezer_charts": "deezer_charts",
    "in_shazam_charts": "shazam_charts",
}

E01_COLUMNS = [
    "track_name",
    "artist",
    "spotify_playlists_pct",
    "spotify_charts_pct",
    "apple_playlists_pct",
    "apple_charts_pct",
    "deezer_playlists_pct",
    "deezer_charts_pct",
    "shazam_charts_pct",
    "inconsistency_score",
    "inconsistency_flag",
    "shazam_missing",
    "deezer_parse_failure",
]

E02_COLUMNS = [
    "track_name",
    "artist",
    "platform",
    "raw_value",
    "parsed_value",
    "is_missing",
    "is_parse_failure",
    "within_platform_pct",
    "platform_scale_min",
    "platform_scale_max",
]

# Robust threshold on the inconsistency score (modified z-score).
INCONSISTENCY_MZ_THRESHOLD = 3.5
# Minimum number of non-missing platform percentiles required to score a song.
MIN_PLATFORMS_FOR_SCORE = 4
# Spotify-streams-vs-presence gap threshold (percentile points).
STREAMS_GAP_THRESHOLD = 0.60


def _percentile_rank(series: pd.Series, valid_mask: pd.Series) -> pd.Series:
    """Within-platform percentile rank in [0, 1] over valid (non-missing) rows.

    Uses average-rank percentile: pct = (rank - 1) / (n_valid - 1) so the
    minimum valid value maps to 0.0 and the maximum to 1.0. Missing/invalid
    rows receive NaN (never 0).
    """
    out = pd.Series(np.nan, index=series.index, dtype="float64")
    valid = valid_mask & series.notna()
    n_valid = int(valid.sum())
    if n_valid == 0:
        return out
    if n_valid == 1:
        out.loc[valid] = 0.5
        return out
    ranks = series[valid].rank(method="average")
    out.loc[valid] = (ranks - 1.0) / (n_valid - 1.0)
    return out


def build_within_platform_indicators(df: pd.DataFrame) -> dict[str, Any]:
    """Compute within-platform percentile indicators and scale metadata.

    Returns a dict with:
      - ``indicators``: DataFrame indexed like ``df`` with the seven platform
        percentile columns, ``streams_pct``, and the missingness flags
        ``shazam_missing`` and ``deezer_parse_failure``.
      - ``scale_summary``: per-platform raw min/max/median/count.
      - ``normalization_method``: documentation string.
    """
    indicators = pd.DataFrame(index=df.index)
    scale_summary: dict[str, Any] = {}

    for metric, pct_col in PLATFORM_PCT_MAP.items():
        parsed_col = f"{metric}_parsed"
        miss_col = f"{metric}_is_missing"
        fail_col = f"{metric}_is_parse_failure"
        values = df[parsed_col]
        is_missing = df[miss_col].astype(bool)
        is_failure = df[fail_col].astype(bool)
        valid_mask = (~is_missing) & (~is_failure) & values.notna()
        indicators[pct_col] = _percentile_rank(values, valid_mask)

        valid_values = values[valid_mask]
        scale_summary[metric] = {
            "pct_column": pct_col,
            "n_valid": int(valid_values.shape[0]),
            "n_missing": int(is_missing.sum()),
            "n_parse_failure": int(is_failure.sum()),
            "raw_min": float(valid_values.min()) if not valid_values.empty else None,
            "raw_max": float(valid_values.max()) if not valid_values.empty else None,
            "raw_median": float(valid_values.median()) if not valid_values.empty else None,
        }

    # Spotify-streams percentile for the high-streams/low-presence check.
    streams = df["streams_parsed"]
    streams_valid = (
        (~df["streams_is_missing"].astype(bool))
        & (~df["streams_is_parse_failure"].astype(bool))
        & streams.notna()
    )
    indicators["streams_pct"] = _percentile_rank(streams, streams_valid)
    sv = streams[streams_valid]
    scale_summary["streams"] = {
        "pct_column": "streams_pct",
        "n_valid": int(sv.shape[0]),
        "n_missing": int(df["streams_is_missing"].astype(bool).sum()),
        "n_parse_failure": int(df["streams_is_parse_failure"].astype(bool).sum()),
        "raw_min": float(sv.min()) if not sv.empty else None,
        "raw_max": float(sv.max()) if not sv.empty else None,
        "raw_median": float(sv.median()) if not sv.empty else None,
    }

    indicators["shazam_missing"] = df["in_shazam_charts_is_missing"].astype(bool)
    indicators["deezer_parse_failure"] = df[
        "in_deezer_playlists_is_parse_failure"
    ].astype(bool)

    normalization_method = (
        "Within-platform average-rank percentile: for each platform metric, "
        "valid (non-missing, non-parse-failure) values are ranked and mapped to "
        "pct = (rank - 1) / (n_valid - 1) in [0, 1]. Missing/invalid rows get "
        "NaN (never 0). A Spotify-streams percentile (streams_pct) is derived "
        "the same way. This makes platforms with very different raw scales "
        "comparable on a common 0-1 rank scale."
    )

    return {
        "indicators": indicators,
        "scale_summary": scale_summary,
        "normalization_method": normalization_method,
    }


def detect_cross_platform_inconsistencies(indicators: pd.DataFrame) -> pd.DataFrame:
    """Compute per-song inconsistency score and robust flag.

    The score combines:
      - dispersion (std) of the available platform percentiles, and
      - the Spotify-streams-vs-platform-presence gap: streams_pct minus the
        mean of available platform percentiles (positive = high streams but
        low playlist/chart presence).

    Missing platform percentiles are excluded from the dispersion/mean (not
    treated as zero). Songs with fewer than MIN_PLATFORMS_FOR_SCORE available
    platform percentiles are not scored (score NaN, flag False). The flag uses
    a modified z-score (MAD-based) threshold on the score.
    """
    out = indicators.copy()
    pct_matrix = out[PCT_COLUMNS]
    n_available = pct_matrix.notna().sum(axis=1)

    dispersion = pct_matrix.std(axis=1, skipna=True)
    presence_mean = pct_matrix.mean(axis=1, skipna=True)
    streams_gap = out["streams_pct"] - presence_mean

    score = dispersion.fillna(0.0) + streams_gap.abs().fillna(0.0)
    score = score.where(n_available >= MIN_PLATFORMS_FOR_SCORE, np.nan)

    # Robust modified z-score threshold on the score.
    valid_scores = score.dropna()
    flag = pd.Series(False, index=out.index)
    if not valid_scores.empty:
        median = float(valid_scores.median())
        mad = float((valid_scores - median).abs().median())
        if mad > 0:
            mz = 0.6745 * (score - median) / mad
        else:
            mean_abs_dev = float((valid_scores - median).abs().mean())
            if mean_abs_dev > 0:
                mz = 0.6745 * (score - median) / mean_abs_dev
            else:
                mz = pd.Series(0.0, index=out.index)
        flag = (mz > INCONSISTENCY_MZ_THRESHOLD).fillna(False)

    # Direction: high_streams_low_presence vs high_dispersion.
    direction = pd.Series("none", index=out.index, dtype=object)
    high_streams_low = (streams_gap > STREAMS_GAP_THRESHOLD) & flag
    high_disp = (dispersion > dispersion.median()) & flag & (~high_streams_low)
    direction[high_streams_low] = "high_streams_low_presence"
    direction[high_disp] = "high_cross_platform_dispersion"

    out["n_platforms_available"] = n_available
    out["platform_presence_mean"] = presence_mean
    out["platform_dispersion"] = dispersion
    out["streams_presence_gap"] = streams_gap
    out["inconsistency_score"] = score
    out["inconsistency_flag"] = flag.astype(bool)
    out["inconsistency_direction"] = direction
    return out


def list_cross_platform_anomalous_songs(
    scored: pd.DataFrame, df: pd.DataFrame
) -> pd.DataFrame:
    """Return flagged songs with raw/parsed values, percentiles, missingness.

    One row per flagged song, sorted by inconsistency_score descending.
    """
    flagged_idx = scored.index[scored["inconsistency_flag"].astype(bool)]
    rows: list[dict[str, Any]] = []
    for idx in flagged_idx:
        row: dict[str, Any] = {
            "track_name": df.at[idx, "track_name"],
            "artist": df.at[idx, "artist"],
            "inconsistency_score": float(scored.at[idx, "inconsistency_score"]),
            "inconsistency_direction": scored.at[idx, "inconsistency_direction"],
            "n_platforms_available": int(scored.at[idx, "n_platforms_available"]),
            "streams_presence_gap": (
                float(scored.at[idx, "streams_presence_gap"])
                if pd.notna(scored.at[idx, "streams_presence_gap"])
                else None
            ),
            "shazam_missing": bool(scored.at[idx, "shazam_missing"]),
            "deezer_parse_failure": bool(scored.at[idx, "deezer_parse_failure"]),
        }
        for metric, pct_col in PLATFORM_PCT_MAP.items():
            parsed = df.at[idx, f"{metric}_parsed"]
            row[f"{metric}_raw"] = df.at[idx, metric]
            row[f"{metric}_parsed"] = float(parsed) if pd.notna(parsed) else None
            pct = scored.at[idx, pct_col]
            row[f"{pct_col}"] = float(pct) if pd.notna(pct) else None
        rows.append(row)

    out = pd.DataFrame(rows)
    if not out.empty:
        out = out.sort_values(
            by=["inconsistency_score", "track_name", "artist"],
            ascending=[False, True, True],
            kind="mergesort",
        ).reset_index(drop=True)
    return out


def assess_platform_measurement_alignment(
    scored: pd.DataFrame,
    scale_summary: dict[str, Any],
) -> dict[str, Any]:
    """Quantify scale differences and coincidence of flags with missingness."""
    flagged = scored[scored["inconsistency_flag"].astype(bool)]
    n_flagged = int(len(flagged))
    n_total = int(len(scored))

    shazam_missing_flagged = int(flagged["shazam_missing"].sum())
    deezer_fail_flagged = int(flagged["deezer_parse_failure"].sum())
    shazam_missing_all = int(scored["shazam_missing"].sum())
    deezer_fail_all = int(scored["deezer_parse_failure"].sum())

    # Baseline shares among all songs.
    shazam_missing_share_all = (shazam_missing_all / n_total) if n_total else 0.0
    deezer_fail_share_all = (deezer_fail_all / n_total) if n_total else 0.0
    shazam_missing_share_flagged = (
        shazam_missing_flagged / n_flagged if n_flagged else 0.0
    )
    deezer_fail_share_flagged = (
        deezer_fail_flagged / n_flagged if n_flagged else 0.0
    )

    # Scale spread across platforms (raw max ratio).
    raw_maxes = {
        m: s.get("raw_max")
        for m, s in scale_summary.items()
        if s.get("raw_max") is not None
    }
    max_ratio = None
    if raw_maxes:
        vals = [v for v in raw_maxes.values() if v and v > 0]
        if vals:
            max_ratio = float(max(vals) / min(vals))

    # Verdict.
    if n_flagged == 0:
        verdict = "no_inconsistencies_detected"
    elif (
        shazam_missing_share_flagged > shazam_missing_share_all * 1.5
        or deezer_fail_share_flagged > deezer_fail_share_all * 1.5
    ):
        verdict = "measurement_coverage_artifact"
    else:
        verdict = "genuinely_unusual_engagement"

    return {
        "n_total": n_total,
        "n_flagged": n_flagged,
        "flagged_share": (n_flagged / n_total) if n_total else 0.0,
        "shazam_missing_all": shazam_missing_all,
        "shazam_missing_share_all": shazam_missing_share_all,
        "shazam_missing_flagged": shazam_missing_flagged,
        "shazam_missing_share_flagged": shazam_missing_share_flagged,
        "deezer_fail_all": deezer_fail_all,
        "deezer_fail_share_all": deezer_fail_share_all,
        "deezer_fail_flagged": deezer_fail_flagged,
        "deezer_fail_share_flagged": deezer_fail_share_flagged,
        "raw_max_ratio_across_platforms": max_ratio,
        "scale_summary": scale_summary,
        "verdict": verdict,
    }


def summarize_cross_platform_anomaly_interpretation(
    assessment: dict[str, Any],
    anomalous_songs: pd.DataFrame,
) -> dict[str, Any]:
    """Produce a compact conclusion distinguishing measurement vs engagement."""
    n_flagged = assessment["n_flagged"]
    n_total = assessment["n_total"]
    verdict = assessment["verdict"]

    if verdict == "no_inconsistencies_detected":
        conclusion = (
            "No songs were flagged with inconsistent cross-platform profiles "
            "under the robust threshold."
        )
    elif verdict == "measurement_coverage_artifact":
        conclusion = (
            f"{n_flagged} of {n_total} songs ({100.0 * n_flagged / n_total:.2f}%) "
            "show inconsistent cross-platform profiles. Flagged songs are "
            "over-represented among songs with missing in_shazam_charts or "
            "non-parseable in_deezer_playlists values, so the inconsistencies "
            "are substantially attributable to platform coverage/measurement "
            "differences rather than exceptional engagement."
        )
    else:
        conclusion = (
            f"{n_flagged} of {n_total} songs ({100.0 * n_flagged / n_total:.2f}%) "
            "show inconsistent cross-platform profiles. Flagged songs are not "
            "over-represented among missing/parse-failure rows, so the "
            "inconsistencies are more consistent with genuinely unusual "
            "cross-platform engagement than with measurement artifacts."
        )

    directions: dict[str, int] = {}
    if not anomalous_songs.empty and "inconsistency_direction" in anomalous_songs:
        directions = (
            anomalous_songs["inconsistency_direction"]
            .value_counts()
            .to_dict()
        )

    return {
        "conclusion": conclusion,
        "verdict": verdict,
        "n_flagged": n_flagged,
        "n_total": n_total,
        "flagged_share_pct": (100.0 * n_flagged / n_total) if n_total else 0.0,
        "direction_counts": {str(k): int(v) for k, v in directions.items()},
        "shazam_missing_share_flagged": assessment["shazam_missing_share_flagged"],
        "shazam_missing_share_all": assessment["shazam_missing_share_all"],
        "deezer_fail_share_flagged": assessment["deezer_fail_share_flagged"],
        "deezer_fail_share_all": assessment["deezer_fail_share_all"],
    }


def _build_e02(anomalous_songs: pd.DataFrame, df: pd.DataFrame, scale_summary: dict[str, Any]) -> pd.DataFrame:
    """Build long-format (flagged song x platform) evidence table."""
    rows: list[dict[str, Any]] = []
    for _, song in anomalous_songs.iterrows():
        track = song["track_name"]
        artist = song["artist"]
        # Locate the source row(s) matching track+artist.
        mask = (df["track_name"] == track) & (df["artist"] == artist)
        if not mask.any():
            continue
        idx = df.index[mask][0]
        for metric, pct_col in PLATFORM_PCT_MAP.items():
            parsed = df.at[idx, f"{metric}_parsed"]
            is_missing = bool(df.at[idx, f"{metric}_is_missing"])
            is_failure = bool(df.at[idx, f"{metric}_is_parse_failure"])
            pct = song.get(pct_col)
            scale = scale_summary.get(metric, {})
            rows.append(
                {
                    "track_name": track,
                    "artist": artist,
                    "platform": PLATFORM_LABELS[metric],
                    "raw_value": df.at[idx, metric],
                    "parsed_value": float(parsed) if pd.notna(parsed) else None,
                    "is_missing": is_missing,
                    "is_parse_failure": is_failure,
                    "within_platform_pct": (
                        float(pct) if pct is not None and pd.notna(pct) else None
                    ),
                    "platform_scale_min": scale.get("raw_min"),
                    "platform_scale_max": scale.get("raw_max"),
                }
            )
    out = pd.DataFrame(rows, columns=E02_COLUMNS)
    if not out.empty:
        out = out.sort_values(
            by=["track_name", "artist", "platform"], kind="mergesort"
        ).reset_index(drop=True)
    return out


def run_cross_platform_engagement_anomalies(
    run_id: str = "spotify_plan_01",
    responsibility_id: str = "R6",
    task_id: str = "T4",
    data_path: str | None = None,
) -> dict[str, Any]:
    """Orchestrate T4: build indicators, detect, list, assess, summarize, write."""
    errors: list[str] = []
    limitations: list[str] = [
        "Within-platform percentiles are rank-based and comparable in [0,1] "
        "but do not reflect absolute magnitude differences across platforms.",
        "Platform playlist/chart counts measure different underlying quantities "
        "(playlist inclusions vs chart appearances) and are not directly "
        "equivalent even after normalization.",
        "Songs with fewer than 4 available platform percentiles are not scored; "
        "missingness is excluded from dispersion rather than imputed.",
        "The inconsistency flag uses a modified z-score threshold (3.5) on a "
        "composite score and is descriptive, not a formal statistical test.",
    ]

    if data_path is None:
        df = load_parsed_songs()
    else:
        df = load_parsed_songs(path=data_path)

    built = build_within_platform_indicators(df)
    indicators = built["indicators"]
    scale_summary = built["scale_summary"]

    scored = detect_cross_platform_inconsistencies(indicators)
    anomalous_songs = list_cross_platform_anomalous_songs(scored, df)
    assessment = assess_platform_measurement_alignment(scored, scale_summary)
    interpretation = summarize_cross_platform_anomaly_interpretation(
        assessment, anomalous_songs
    )
    parse_summary = parsing_summary(df)

    findings_dir = os.path.join("output", "runs", run_id, "findings")
    evidence_dir = os.path.join(
        "output", "runs", run_id, "evidence", f"{responsibility_id}_{task_id}"
    )
    os.makedirs(findings_dir, exist_ok=True)
    os.makedirs(evidence_dir, exist_ok=True)

    artifacts: list[str] = []
    evidence_artifacts: list[dict[str, Any]] = []

    # E01: exhaustive per-song indicator table.
    e01 = pd.DataFrame(
        {
            "track_name": df["track_name"].values,
            "artist": df["artist"].values,
            "spotify_playlists_pct": indicators["spotify_playlists_pct"].values,
            "spotify_charts_pct": indicators["spotify_charts_pct"].values,
            "apple_playlists_pct": indicators["apple_playlists_pct"].values,
            "apple_charts_pct": indicators["apple_charts_pct"].values,
            "deezer_playlists_pct": indicators["deezer_playlists_pct"].values,
            "deezer_charts_pct": indicators["deezer_charts_pct"].values,
            "shazam_charts_pct": indicators["shazam_charts_pct"].values,
            "inconsistency_score": scored["inconsistency_score"].values,
            "inconsistency_flag": scored["inconsistency_flag"].astype(bool).values,
            "shazam_missing": indicators["shazam_missing"].astype(bool).values,
            "deezer_parse_failure": indicators["deezer_parse_failure"].astype(bool).values,
        }
    )[E01_COLUMNS]
    e01 = e01.sort_values(
        by=["track_name", "artist"], kind="mergesort"
    ).reset_index(drop=True)

    e01_path = os.path.join(evidence_dir, "cross_platform_indicators.csv")
    try:
        e01.to_csv(e01_path, index=False)
        artifacts.append(e01_path)
        evidence_artifacts.append(
            {
                "artifact_id": "R6_T4_E01",
                "path": e01_path,
                "format": "csv",
                "description": (
                    "Per-song within-platform percentile indicators, "
                    "inconsistency score/flag and missingness flags for all songs."
                ),
                "columns": E01_COLUMNS,
                "record_count": int(len(e01)),
                "purpose": (
                    "Exhaustive supporting evidence for cross-platform "
                    "inconsistency detection."
                ),
            }
        )
    except Exception as exc:  # pragma: no cover
        errors.append(f"E01 write failed: {exc}")

    # E02: long-format flagged song x platform metrics.
    e02 = _build_e02(anomalous_songs, df, scale_summary)
    e02_path = os.path.join(evidence_dir, "flagged_song_platform_metrics.csv")
    try:
        e02.to_csv(e02_path, index=False)
        artifacts.append(e02_path)
        evidence_artifacts.append(
            {
                "artifact_id": "R6_T4_E02",
                "path": e02_path,
                "format": "csv",
                "description": (
                    "Long-format per-platform raw/parsed values, percentiles "
                    "and scale bounds for each flagged song."
                ),
                "columns": E02_COLUMNS,
                "record_count": int(len(e02)),
                "purpose": (
                    "Supports the assessment of whether inconsistencies reflect "
                    "measurement/coverage differences or exceptional engagement."
                ),
            }
        )
    except Exception as exc:  # pragma: no cover
        errors.append(f"E02 write failed: {exc}")

    # Anomalous song list for the finding JSON.
    anomalous_list: list[dict[str, Any]] = []
    if not anomalous_songs.empty:
        for _, row in anomalous_songs.iterrows():
            metric_values: dict[str, Any] = {}
            pct_values: dict[str, Any] = {}
            for metric, pct_col in PLATFORM_PCT_MAP.items():
                metric_values[metric] = row.get(f"{metric}_parsed")
                pct_values[pct_col] = row.get(pct_col)
            anomalous_list.append(
                {
                    "track_name": row["track_name"],
                    "artist": row["artist"],
                    "inconsistency_score": row["inconsistency_score"],
                    "inconsistency_direction": row["inconsistency_direction"],
                    "n_platforms_available": row["n_platforms_available"],
                    "streams_presence_gap": row["streams_presence_gap"],
                    "shazam_missing": row["shazam_missing"],
                    "deezer_parse_failure": row["deezer_parse_failure"],
                    "platform_metric_values": metric_values,
                    "within_platform_pct": pct_values,
                }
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
        "n_flagged_inconsistent_songs": int(len(anomalous_songs)),
        "anomalous_songs": anomalous_list,
        "conclusion": interpretation["conclusion"],
        "interpretation": interpretation,
        "normalization_method": built["normalization_method"],
        "scale_summary": scale_summary,
        "assessment": assessment,
        "parsing_summary": parse_summary,
        "missingness_handling": {
            "in_shazam_charts": (
                "Missing values are flagged (shazam_missing) and excluded from "
                "the Shazam percentile and from dispersion/mean; never treated "
                "as zero."
            ),
            "in_deezer_playlists": (
                "Non-parseable values are flagged (deezer_parse_failure) and "
                "excluded from the Deezer percentile and from dispersion/mean; "
                "never coerced to zero."
            ),
            "flagged_alignment": {
                "shazam_missing_share_flagged": assessment[
                    "shazam_missing_share_flagged"
                ],
                "shazam_missing_share_all": assessment["shazam_missing_share_all"],
                "deezer_fail_share_flagged": assessment[
                    "deezer_fail_share_flagged"
                ],
                "deezer_fail_share_all": assessment["deezer_fail_share_all"],
            },
        },
        "evidence_artifacts": evidence_artifacts,
        "limitations": limitations,
        "errors": errors,
    }

    finding_path = os.path.join(findings_dir, f"{responsibility_id}_{task_id}.json")
    with open(finding_path, "w", encoding="utf-8") as fh:
        json.dump(finding, fh, indent=2, default=str)
    artifacts.append(finding_path)

    return finding
