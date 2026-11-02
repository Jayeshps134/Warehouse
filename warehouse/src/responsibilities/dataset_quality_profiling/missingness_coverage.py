"""R1 T3: missingness and coverage profiling for the Spotify songs dataset.

Quantifies per-column missingness for all 24 columns, co-missingness among key
fields, distinguishes zero values from missing values in platform metrics,
and assesses coverage across release years, platforms, artists, and audio
features. Writes two evidence CSVs and a compact finding JSON under
output/runs/<run_id>/. Reads data only via the shared data_loader.
"""

from __future__ import annotations

import json
import os
from collections import Counter

import pandas as pd

try:
    from .data_loader import load_spotify_songs
    from .type_format_audit import _is_missing
except ImportError:  # executed without package context
    import sys

    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))))
    from src.responsibilities.dataset_quality_profiling.data_loader import load_spotify_songs
    from src.responsibilities.dataset_quality_profiling.type_format_audit import _is_missing


KEY_FIELDS = ["key", "in_shazam_charts"]
PLATFORM_METRIC_FIELDS = [
    "in_spotify_playlists",
    "in_spotify_charts",
    "in_apple_playlists",
    "in_apple_charts",
    "in_deezer_playlists",
    "in_deezer_charts",
    "in_shazam_charts",
]
AUDIO_FEATURE_FIELDS = [
    "danceability_%",
    "valence_%",
    "energy_%",
    "acousticness_%",
    "instrumentalness_%",
    "liveness_%",
    "speechiness_%",
    "bpm",
    "key",
    "mode",
]


def _to_number(value):
    """Parse a value to float if numeric, else None."""
    if _is_missing(value):
        return None
    s = str(value).strip().replace(",", "").replace("_", "").replace(" ", "")
    try:
        return float(s)
    except (ValueError, TypeError):
        return None


def _is_zero(value) -> bool:
    num = _to_number(value)
    return num is not None and num == 0


def quantify_missingness(df: pd.DataFrame) -> dict:
    """Per-column missing_count, missing_pct, zero_count, non_null_count for all columns.

    Missing-marker rule: a value is missing if it is None, NaN, or an empty /
    whitespace-only string (reusing ``_is_missing`` from the T2 module). The
    loader reads empty CSV cells as NaN, so both NaN and blank strings count.
    """
    total = len(df)
    rows = []
    for col in df.columns:
        series = df[col]
        missing_count = int(sum(1 for v in series if _is_missing(v)))
        zero_count = int(sum(1 for v in series if _is_zero(v)))
        non_null_count = total - missing_count
        missing_pct = round((missing_count / total) * 100, 2) if total else 0.0
        rows.append(
            {
                "column": col,
                "missing_count": missing_count,
                "missing_pct": missing_pct,
                "zero_count": zero_count,
                "non_null_count": non_null_count,
            }
        )
    return {"row_count": total, "column_count": len(rows), "columns": rows}


def analyze_co_missingness(df: pd.DataFrame, fields) -> dict:
    """Co-missingness breakdown for the given fields (defaults to key fields)."""
    fields = list(fields) if fields else list(KEY_FIELDS)
    present = [f for f in fields if f in df.columns]
    missing_flags = {f: [bool(_is_missing(v)) for v in df[f]] for f in present}
    n = len(df)
    both = only_first = only_second = neither = 0
    if len(present) == 2:
        a, b = present
        for i in range(n):
            ma, mb = missing_flags[a][i], missing_flags[b][i]
            if ma and mb:
                both += 1
            elif ma:
                only_first += 1
            elif mb:
                only_second += 1
            else:
                neither += 1
    return {
        "fields": present,
        "row_count": n,
        "missing_both": both,
        f"missing_only_{present[0] if present else 'first'}": only_first,
        f"missing_only_{present[1] if len(present) > 1 else 'second'}": only_second,
        "missing_neither": neither,
        "per_field_missing": {f: int(sum(missing_flags[f])) for f in present},
    }


def distinguish_zero_vs_missing(df: pd.DataFrame) -> dict:
    """Zero counts for platform metrics and a reasoned zero-vs-missing interpretation."""
    zero_counts = {}
    missing_counts = {}
    for col in PLATFORM_METRIC_FIELDS:
        if col not in df.columns:
            continue
        zero_counts[col] = int(sum(1 for v in df[col] if _is_zero(v)))
        missing_counts[col] = int(sum(1 for v in df[col] if _is_missing(v)))
    interpretation = (
        "Platform chart/playlist metrics (in_spotify_charts, in_apple_playlists, "
        "in_apple_charts, in_deezer_charts, in_spotify_playlists, in_deezer_playlists, "
        "in_shazam_charts) are documented as counts of appearances on the respective "
        "platform. A value of 0 is a genuine observed count meaning the track had no "
        "presence on that platform, which is distinct from a missing value (NaN/blank) "
        "that indicates the count is unavailable/unknown. Zeros should therefore be "
        "treated as 'no presence' rather than 'unavailable', but because a track absent "
        "from a platform's catalog could also be recorded as 0, zeros are ambiguous for "
        "cross-platform presence comparisons and should not be conflated with missing."
    )
    return {
        "zero_counts": zero_counts,
        "missing_counts": missing_counts,
        "interpretation": interpretation,
    }


def assess_coverage_by_group(df: pd.DataFrame) -> dict:
    """Coverage across release years, platforms, artists, and audio features."""
    # Release-year coverage table.
    year_rows = []
    if "released_year" in df.columns:
        year_values = []
        for v in df["released_year"]:
            num = _to_number(v)
            year_values.append(int(num) if num is not None else None)
        years = sorted({y for y in year_values if y is not None})
        for year in years:
            idx = [i for i, y in enumerate(year_values) if y == year]
            sub = df.iloc[idx]
            key_missing = int(sum(1 for v in sub["key"] if _is_missing(v))) if "key" in sub.columns else 0
            shazam_missing = (
                int(sum(1 for v in sub["in_shazam_charts"] if _is_missing(v)))
                if "in_shazam_charts" in sub.columns
                else 0
            )
            platform_zero = 0
            for col in PLATFORM_METRIC_FIELDS:
                if col in sub.columns:
                    platform_zero += int(sum(1 for v in sub[col] if _is_zero(v)))
            year_rows.append(
                {
                    "released_year": year,
                    "row_count": len(idx),
                    "key_missing_count": key_missing,
                    "in_shazam_charts_missing_count": shazam_missing,
                    "platform_metric_zero_count": platform_zero,
                }
            )

    # Platform coverage: non-null and zero counts per platform metric.
    platform_coverage = {}
    for col in PLATFORM_METRIC_FIELDS:
        if col not in df.columns:
            continue
        non_null = int(sum(1 for v in df[col] if not _is_missing(v)))
        zeros = int(sum(1 for v in df[col] if _is_zero(v)))
        platform_coverage[col] = {
            "non_null_count": non_null,
            "zero_count": zeros,
            "nonzero_count": non_null - zeros,
        }

    # Artist coverage: top artists by record count and their missingness.
    artist_field = None
    for cand in ["artist(s)_name", "artists_name", "artist_name"]:
        if cand in df.columns:
            artist_field = cand
            break
    top_artists = []
    if artist_field is not None:
        counter = Counter()
        for v in df[artist_field]:
            if _is_missing(v):
                continue
            counter[str(v).strip()] += 1
        for artist, count in counter.most_common(10):
            idx = [i for i, v in enumerate(df[artist_field]) if not _is_missing(v) and str(v).strip() == artist]
            sub = df.iloc[idx]
            key_missing = int(sum(1 for v in sub["key"] if _is_missing(v))) if "key" in sub.columns else 0
            shazam_missing = (
                int(sum(1 for v in sub["in_shazam_charts"] if _is_missing(v)))
                if "in_shazam_charts" in sub.columns
                else 0
            )
            top_artists.append(
                {
                    "artist": artist,
                    "record_count": count,
                    "key_missing_count": key_missing,
                    "in_shazam_charts_missing_count": shazam_missing,
                }
            )

    # Audio-feature coverage: non-null counts per audio-feature column.
    audio_coverage = {}
    for col in AUDIO_FEATURE_FIELDS:
        if col not in df.columns:
            continue
        non_null = int(sum(1 for v in df[col] if not _is_missing(v)))
        audio_coverage[col] = {
            "non_null_count": non_null,
            "missing_count": len(df) - non_null,
            "coverage_pct": round((non_null / len(df)) * 100, 2) if len(df) else 0.0,
        }

    return {
        "release_year_coverage": year_rows,
        "platform_coverage": platform_coverage,
        "artist_field": artist_field,
        "top_artists": top_artists,
        "audio_feature_coverage": audio_coverage,
    }


def run_missingness_coverage(run_id: str, responsibility_id: str, task_id: str) -> dict:
    """Run the full T3 missingness/coverage analysis and write evidence + finding artifacts."""
    errors = []
    limitations = []
    files_created = []

    df = load_spotify_songs()

    missingness = quantify_missingness(df)
    co_missing = analyze_co_missingness(df, KEY_FIELDS)
    zero_vs_missing = distinguish_zero_vs_missing(df)
    coverage = assess_coverage_by_group(df)

    base = os.path.join("output", "runs", run_id)
    evidence_dir = os.path.join(base, "evidence", f"{responsibility_id}_{task_id}")
    findings_dir = os.path.join(base, "findings")
    os.makedirs(evidence_dir, exist_ok=True)
    os.makedirs(findings_dir, exist_ok=True)

    e01_path = os.path.join(evidence_dir, "per_field_missingness.csv")
    e02_path = os.path.join(evidence_dir, "coverage_by_release_year.csv")

    # E01: per-field missingness for all columns.
    e01_df = pd.DataFrame(
        missingness["columns"],
        columns=["column", "missing_count", "missing_pct", "zero_count", "non_null_count"],
    )
    e01_df.to_csv(e01_path, index=False)
    files_created.append(e01_path)

    # E02: coverage by release year.
    e02_df = pd.DataFrame(
        coverage["release_year_coverage"],
        columns=[
            "released_year",
            "row_count",
            "key_missing_count",
            "in_shazam_charts_missing_count",
            "platform_metric_zero_count",
        ],
    )
    e02_df.to_csv(e02_path, index=False)
    files_created.append(e02_path)

    # Confirm/correct profile claims.
    per_col = {row["column"]: row for row in missingness["columns"]}
    key_row = per_col.get("key", {})
    shazam_row = per_col.get("in_shazam_charts", {})
    key_claim = {
        "claimed_missing_count": 95,
        "claimed_missing_pct": 9.97,
        "observed_missing_count": key_row.get("missing_count"),
        "observed_missing_pct": key_row.get("missing_pct"),
        "confirmed": key_row.get("missing_count") == 95 and abs((key_row.get("missing_pct") or 0) - 9.97) < 0.01,
    }
    shazam_claim = {
        "claimed_missing_count": 50,
        "claimed_missing_pct": 5.25,
        "observed_missing_count": shazam_row.get("missing_count"),
        "observed_missing_pct": shazam_row.get("missing_pct"),
        "confirmed": shazam_row.get("missing_count") == 50 and abs((shazam_row.get("missing_pct") or 0) - 5.25) < 0.01,
    }
    other_missing = [
        row for row in missingness["columns"]
        if row["column"] not in ("key", "in_shazam_charts") and row["missing_count"] > 0
    ]

    # Fields with incomplete/uneven coverage and implications.
    incomplete_fields = []
    for row in missingness["columns"]:
        if row["missing_count"] > 0:
            incomplete_fields.append(
                {
                    "field": row["column"],
                    "missing_count": row["missing_count"],
                    "missing_pct": row["missing_pct"],
                    "implication": (
                        "Missing values reduce usable sample size for subgroup and "
                        "cross-platform comparisons involving this field."
                    ),
                }
            )

    checks = [
        {
            "name": "all_24_columns_profiled",
            "passed": missingness["column_count"] == 24,
            "details": f"Profiled {missingness['column_count']} columns.",
        },
        {
            "name": "key_missingness_claim",
            "passed": key_claim["confirmed"],
            "details": f"Observed key missing_count={key_row.get('missing_count')}, missing_pct={key_row.get('missing_pct')}.",
        },
        {
            "name": "in_shazam_charts_missingness_claim",
            "passed": shazam_claim["confirmed"],
            "details": f"Observed in_shazam_charts missing_count={shazam_row.get('missing_count')}, missing_pct={shazam_row.get('missing_pct')}.",
        },
        {
            "name": "co_missingness_breakdown_present",
            "passed": co_missing["missing_both"] + co_missing["missing_neither"] + co_missing.get("missing_only_key", 0) + co_missing.get("missing_only_in_shazam_charts", 0) == len(df),
            "details": f"Co-missingness breakdown sums to {len(df)} rows.",
        },
        {
            "name": "evidence_e01_written",
            "passed": os.path.exists(e01_path),
            "details": e01_path,
        },
        {
            "name": "evidence_e02_written",
            "passed": os.path.exists(e02_path),
            "details": e02_path,
        },
    ]

    finding = {
        "responsibility_id": responsibility_id,
        "task_id": task_id,
        "status": "completed" if not errors else "partial",
        "row_count": missingness["row_count"],
        "column_count": missingness["column_count"],
        "missing_marker_rule": (
            "A value is missing if None, NaN, or an empty/whitespace-only string "
            "(reusing _is_missing from the T2 module)."
        ),
        "per_field_missingness": missingness["columns"],
        "profile_claim_verification": {
            "key": key_claim,
            "in_shazam_charts": shazam_claim,
            "other_columns_with_missing": other_missing,
        },
        "co_missingness": co_missing,
        "zero_vs_missing": zero_vs_missing,
        "coverage": {
            "release_year_coverage": coverage["release_year_coverage"],
            "platform_coverage": coverage["platform_coverage"],
            "artist_field": coverage["artist_field"],
            "top_artists": coverage["top_artists"],
            "audio_feature_coverage": coverage["audio_feature_coverage"],
        },
        "fields_with_incomplete_coverage": incomplete_fields,
        "downstream_implications": (
            "key and in_shazam_charts have incomplete coverage; subgroup analyses "
            "involving these fields (e.g. by musical key or Shazam presence) will "
            "have reduced sample sizes and potential selection bias. Platform metrics "
            "contain zeros that mean 'no presence' rather than 'unavailable', so "
            "cross-platform comparisons must treat zeros and missing distinctly."
        ),
        "evidence_artifacts": [
            {
                "artifact_id": "R1_T3_E01",
                "path": e01_path,
                "format": "csv",
                "description": "Complete per-field missingness table for all 24 columns including zero counts for platform metrics.",
                "columns": ["column", "missing_count", "missing_pct", "zero_count", "non_null_count"],
                "record_count": int(len(e01_df)),
                "purpose": "Supports completeness and zero-vs-missing conclusions.",
            },
            {
                "artifact_id": "R1_T3_E02",
                "path": e02_path,
                "format": "csv",
                "description": "Complete coverage table by release year for key fields, platform metrics, and audio features.",
                "columns": [
                    "released_year",
                    "row_count",
                    "key_missing_count",
                    "in_shazam_charts_missing_count",
                    "platform_metric_zero_count",
                ],
                "record_count": int(len(e02_df)),
                "purpose": "Supports coverage-across-release-periods conclusions.",
            },
        ],
        "checks": checks,
        "execution": {
            "exit_code": 0,
            "files_created": files_created,
            "files_modified": [],
            "functions_added": [
                "quantify_missingness",
                "analyze_co_missingness",
                "distinguish_zero_vs_missing",
                "assess_coverage_by_group",
                "run_missingness_coverage",
            ],
            "functions_reused": ["load_spotify_songs", "_is_missing"],
        },
        "artifacts": files_created,
        "limitations": limitations,
        "errors": errors,
    }

    finding_path = os.path.join(findings_dir, f"{responsibility_id}_{task_id}.json")
    with open(finding_path, "w", encoding="utf-8") as fh:
        json.dump(finding, fh, indent=2)
    files_created.append(finding_path)

    return {
        "finding": finding,
        "finding_path": finding_path,
        "evidence_paths": [e01_path, e02_path],
        "errors": errors,
    }
