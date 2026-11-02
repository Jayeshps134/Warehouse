"""R6 T2: artist-level aggregate anomaly analysis.

Groups the parsed songs dataset by the full ``artist(s)_name`` string (treated
as an entity key, NOT a canonical artist identifier) and computes per-artist
catalog size, median/total streams and aggregate platform presence metrics.
Flags artists whose catalog size or aggregate/median performance is extreme
relative to the artist-level distribution, inspects whether each anomaly is
driven by one/few songs versus a broad catalog, checks for ambiguous or
duplicate artist naming, and summarizes plausibility.

Inputs: data/raw/spotify-songs-2023.csv (read-only, via data_loader).
Outputs (side effects):
  output/runs/<run_id>/evidence/<resp>_<task>/artist_level_summary.csv
  output/runs/<run_id>/evidence/<resp>_<task>/flagged_artist_drivers.csv
  output/runs/<run_id>/findings/<resp>_<task>.json
"""

from __future__ import annotations

import json
import os
import re
from typing import Any

import pandas as pd

from src.responsibilities.anomaly_outlier_analysis.data_loader import (
    load_parsed_songs,
    parsing_summary,
)
from src.responsibilities.anomaly_outlier_analysis.robust_outlier_detection import (
    compute_univariate_outlier_flags,
)

# Platform metrics aggregated per artist string (sums).
PLATFORM_SUM_FIELDS = (
    "in_spotify_playlists",
    "in_spotify_charts",
    "in_apple_playlists",
    "in_apple_charts",
    "in_deezer_charts",
    "in_shazam_charts",
)

# Output column names for the platform sums.
PLATFORM_SUM_OUTPUT = {
    "in_spotify_playlists": "spotify_playlists_sum",
    "in_spotify_charts": "spotify_charts_sum",
    "in_apple_playlists": "apple_playlists_sum",
    "in_apple_charts": "apple_charts_sum",
    "in_deezer_charts": "deezer_charts_sum",
    "in_shazam_charts": "shazam_charts_sum",
}

# Collaboration separators / markers used to detect multi-artist strings.
COLLAB_PATTERN = re.compile(
    r"(,|&|\bfeat\b|\bft\b|\bwith\b|\bx\b)", re.IGNORECASE
)

# Threshold for "one/few songs" vs "broad catalog" driver classification.
TOP_SONG_SHARE_THRESHOLD = 0.5


def _artist_key_series(df: pd.DataFrame) -> pd.Series:
    """Return the artist string column as a clean string series."""
    if "artist" in df.columns:
        col = df["artist"]
    elif "artist_s_name" in df.columns:
        col = df["artist_s_name"]
    else:
        raise KeyError("No artist column found in parsed songs frame")
    return col.astype("string").fillna("")


def build_artist_level_summary(df: pd.DataFrame | None = None) -> pd.DataFrame:
    """Build one row per distinct artist string with catalog/performance stats.

    Returns a DataFrame with columns: artist_string, song_count, median_streams,
    total_streams, spotify_playlists_sum, spotify_charts_sum,
    apple_playlists_sum, apple_charts_sum, deezer_charts_sum, shazam_charts_sum,
    catalog_size_flag, performance_flag, plus auxiliary columns
    (multi_artist_record_count, max_artist_count, streams_valid_count).
    """
    if df is None:
        df = load_parsed_songs()

    work = df.copy()
    work["artist_string"] = _artist_key_series(work)

    # artist_count (numeric, defensive).
    if "artist_count" in work.columns:
        work["artist_count_num"] = pd.to_numeric(
            work["artist_count"], errors="coerce"
        )
    else:
        work["artist_count_num"] = 1.0

    streams = work["streams_parsed"] if "streams_parsed" in work.columns else pd.Series(
        float("nan"), index=work.index
    )
    work["streams_parsed"] = streams

    rows: list[dict[str, Any]] = []
    for artist_string, group in work.groupby("artist_string", sort=True):
        g_streams = group["streams_parsed"]
        valid_streams = g_streams.dropna()
        song_count = int(group.shape[0])
        median_streams = float(valid_streams.median()) if not valid_streams.empty else float("nan")
        total_streams = float(valid_streams.sum()) if not valid_streams.empty else float("nan")

        row: dict[str, Any] = {
            "artist_string": artist_string,
            "song_count": song_count,
            "median_streams": median_streams,
            "total_streams": total_streams,
        }
        for metric in PLATFORM_SUM_FIELDS:
            parsed_col = f"{metric}_parsed"
            if parsed_col in group.columns:
                vals = pd.to_numeric(group[parsed_col], errors="coerce").dropna()
                row[PLATFORM_SUM_OUTPUT[metric]] = float(vals.sum()) if not vals.empty else 0.0
            else:
                row[PLATFORM_SUM_OUTPUT[metric]] = 0.0

        ac = group["artist_count_num"]
        row["multi_artist_record_count"] = int((ac > 1).sum())
        row["max_artist_count"] = float(ac.max()) if ac.notna().any() else 1.0
        row["streams_valid_count"] = int(valid_streams.shape[0])
        rows.append(row)

    summary = pd.DataFrame(rows)
    summary = summary.sort_values("artist_string", kind="mergesort").reset_index(drop=True)
    # Placeholder flags; filled by flag function.
    summary["catalog_size_flag"] = False
    summary["performance_flag"] = False
    return summary


def flag_artist_catalog_and_performance_anomalies(
    summary: pd.DataFrame,
) -> pd.DataFrame:
    """Flag artists with extreme catalog size or aggregate/median performance.

    Rule: an artist is flagged for a metric if EITHER the IQR (1.5*IQR) OR the
    modified z-score (|mz| > 3.5) test marks it as an outlier on that metric.
    catalog_size_flag = outlier on song_count.
    performance_flag = outlier on median_streams OR total_streams.
    """
    out = summary.copy()

    cat_flags = compute_univariate_outlier_flags(out["song_count"])
    out["catalog_size_flag"] = (
        cat_flags["iqr_flag"] | cat_flags["modified_z_flag"]
    ).to_numpy()

    med_flags = compute_univariate_outlier_flags(out["median_streams"])
    tot_flags = compute_univariate_outlier_flags(out["total_streams"])
    perf = (
        med_flags["iqr_flag"]
        | med_flags["modified_z_flag"]
        | tot_flags["iqr_flag"]
        | tot_flags["modified_z_flag"]
    )
    out["performance_flag"] = perf.to_numpy()
    return out


def inspect_artist_anomaly_drivers(
    df: pd.DataFrame,
    summary: pd.DataFrame,
) -> pd.DataFrame:
    """For each flagged artist, compute top-song share and driver classification.

    Returns one row per flagged artist per flag type with columns:
    artist_string, flag_type, top_song_share_of_total_streams, song_count,
    naming_artifact_note, driver_classification.
    """
    work = df.copy()
    work["artist_string"] = _artist_key_series(work)
    if "streams_parsed" not in work.columns:
        work["streams_parsed"] = float("nan")

    flagged = summary[(summary["catalog_size_flag"]) | (summary["performance_flag"])]
    rows: list[dict[str, Any]] = []
    for _, srow in flagged.iterrows():
        artist_string = srow["artist_string"]
        group = work[work["artist_string"] == artist_string]
        g_streams = pd.to_numeric(group["streams_parsed"], errors="coerce").dropna()
        total = float(g_streams.sum()) if not g_streams.empty else 0.0
        top = float(g_streams.max()) if not g_streams.empty else 0.0
        share = (top / total) if total > 0 else float("nan")
        song_count = int(srow["song_count"])

        if share != share:  # NaN
            driver = "undetermined (no valid streams)"
        elif share >= TOP_SONG_SHARE_THRESHOLD:
            driver = "one/few songs"
        else:
            driver = "broad catalog"

        flag_types: list[str] = []
        if bool(srow["catalog_size_flag"]):
            flag_types.append("catalog_size")
        if bool(srow["performance_flag"]):
            flag_types.append("performance")

        for ft in flag_types:
            rows.append(
                {
                    "artist_string": artist_string,
                    "flag_type": ft,
                    "top_song_share_of_total_streams": share,
                    "song_count": song_count,
                    "naming_artifact_note": "",
                    "driver_classification": driver,
                }
            )

    drivers = pd.DataFrame(
        rows,
        columns=[
            "artist_string",
            "flag_type",
            "top_song_share_of_total_streams",
            "song_count",
            "naming_artifact_note",
            "driver_classification",
        ],
    )
    if not drivers.empty:
        drivers = drivers.sort_values(
            ["artist_string", "flag_type"], kind="mergesort"
        ).reset_index(drop=True)
    return drivers


def _normalize_artist_name(name: str) -> str:
    """Lowercase, strip punctuation/whitespace for near-duplicate detection."""
    text = str(name).lower()
    text = re.sub(r"[^a-z0-9 ]", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def check_artist_naming_artifacts(
    summary: pd.DataFrame,
    flagged_artists: list[str] | None = None,
) -> dict[str, str]:
    """Detect ambiguous/duplicate artist naming and return a note per artist.

    Checks: collaboration separators, substring containment in other artist
    strings, and near-duplicate normalized forms. Returns a dict mapping
    artist_string -> naming_artifact_note (empty string if no issue).
    """
    all_names = [str(x) for x in summary["artist_string"].tolist()]
    if flagged_artists is None:
        flagged_artists = all_names

    normalized: dict[str, list[str]] = {}
    for name in all_names:
        normalized.setdefault(_normalize_artist_name(name), []).append(name)

    notes: dict[str, str] = {}
    for name in flagged_artists:
        issues: list[str] = []
        if COLLAB_PATTERN.search(name):
            issues.append("contains collaboration separator/marker")

        # Substring containment (name is a proper substring of another).
        sub_matches = [
            other
            for other in all_names
            if other != name and name and name in other
        ]
        if sub_matches:
            issues.append(
                "substring of other artist string(s): "
                + "; ".join(sorted(sub_matches)[:5])
            )

        # Near-duplicate normalized forms.
        norm = _normalize_artist_name(name)
        dupes = [other for other in normalized.get(norm, []) if other != name]
        if dupes:
            issues.append(
                "near-duplicate normalized form of: " + "; ".join(sorted(dupes)[:5])
            )

        notes[name] = "; ".join(issues)
    return notes


def summarize_artist_anomaly_plausibility(
    summary: pd.DataFrame,
    drivers: pd.DataFrame,
    naming_notes: dict[str, str],
) -> list[dict[str, Any]]:
    """Produce a compact plausibility conclusion per flagged artist."""
    conclusions: list[dict[str, Any]] = []
    if drivers.empty:
        return conclusions

    summary_idx = summary.set_index("artist_string")
    for artist_string, group in drivers.groupby("artist_string", sort=True):
        srow = summary_idx.loc[artist_string]
        flag_types = sorted(group["flag_type"].unique().tolist())
        driver_classes = sorted(group["driver_classification"].unique().tolist())
        note = naming_notes.get(artist_string, "")

        has_naming_issue = bool(note)
        broad = "broad catalog" in driver_classes
        one_few = "one/few songs" in driver_classes

        if has_naming_issue and not broad:
            verdict = "aggregation/naming artifact"
            reason = (
                "Artist string has ambiguous/duplicate naming and the anomaly is "
                "concentrated in one/few songs; grouping likely mixes entities."
            )
        elif has_naming_issue and broad:
            verdict = "mixed (possible artifact, broad catalog)"
            reason = (
                "Artist string has ambiguous/duplicate naming but the anomaly is "
                "broad-based; may reflect a genuine multi-artist entity."
            )
        elif broad:
            verdict = "plausible exceptional catalog/performance"
            reason = (
                "Anomaly is broad-based across the catalog with no naming "
                "ambiguity detected."
            )
        elif one_few:
            verdict = "plausible but concentrated (one/few songs)"
            reason = (
                "Anomaly is driven by one/few songs; plausible exceptional hit "
                "rather than a broad catalog effect."
            )
        else:
            verdict = "undetermined"
            reason = "Insufficient valid stream data to classify the driver."

        conclusions.append(
            {
                "artist_string": artist_string,
                "flag_types": flag_types,
                "song_count": int(srow["song_count"]),
                "median_streams": _safe_float(srow["median_streams"]),
                "total_streams": _safe_float(srow["total_streams"]),
                "driver_classification": driver_classes,
                "naming_artifact_note": note,
                "verdict": verdict,
                "reason": reason,
            }
        )
    return conclusions


def _safe_float(value: Any) -> float | None:
    try:
        f = float(value)
    except (TypeError, ValueError):
        return None
    if f != f:  # NaN
        return None
    return f


def run_artist_aggregate_anomalies(
    run_id: str = "spotify_plan_01",
    responsibility_id: str = "R6",
    task_id: str = "T2",
) -> dict[str, Any]:
    """Orchestrate T2: build summary, flag, inspect drivers, write artifacts."""
    errors: list[str] = []
    limitations: list[str] = []

    df = load_parsed_songs()
    parse_summary = parsing_summary(df)

    summary = build_artist_level_summary(df)
    summary = flag_artist_catalog_and_performance_anomalies(summary)

    drivers = inspect_artist_anomaly_drivers(df, summary)

    flagged_artists = sorted(
        set(summary.loc[summary["catalog_size_flag"] | summary["performance_flag"], "artist_string"])
    )
    naming_notes = check_artist_naming_artifacts(summary, flagged_artists)

    # Attach naming notes to drivers.
    if not drivers.empty:
        drivers["naming_artifact_note"] = drivers["artist_string"].map(
            lambda a: naming_notes.get(a, "")
        )

    conclusions = summarize_artist_anomaly_plausibility(summary, drivers, naming_notes)

    # ---- Write evidence artifacts ----
    evidence_dir = os.path.join(
        "output", "runs", run_id, "evidence", f"{responsibility_id}_{task_id}"
    )
    findings_dir = os.path.join("output", "runs", run_id, "findings")
    os.makedirs(evidence_dir, exist_ok=True)
    os.makedirs(findings_dir, exist_ok=True)

    e01_path = os.path.join(evidence_dir, "artist_level_summary.csv")
    e02_path = os.path.join(evidence_dir, "flagged_artist_drivers.csv")

    e01_cols = [
        "artist_string",
        "song_count",
        "median_streams",
        "total_streams",
        "spotify_playlists_sum",
        "spotify_charts_sum",
        "apple_playlists_sum",
        "apple_charts_sum",
        "deezer_charts_sum",
        "shazam_charts_sum",
        "catalog_size_flag",
        "performance_flag",
    ]
    e02_cols = [
        "artist_string",
        "flag_type",
        "top_song_share_of_total_streams",
        "song_count",
        "naming_artifact_note",
    ]

    try:
        summary[e01_cols].to_csv(e01_path, index=False)
    except Exception as exc:  # pragma: no cover
        errors.append(f"Failed to write E01: {exc}")

    try:
        drivers_out = drivers[e02_cols] if not drivers.empty else pd.DataFrame(columns=e02_cols)
        drivers_out.to_csv(e02_path, index=False)
    except Exception as exc:  # pragma: no cover
        errors.append(f"Failed to write E02: {exc}")

    # ---- Build findings ----
    n_distinct = int(summary.shape[0])
    n_rows = int(df.shape[0])
    multi_artist_records = int((pd.to_numeric(df.get("artist_count"), errors="coerce") > 1).sum()) if "artist_count" in df.columns else 0

    flagged_details: list[dict[str, Any]] = []
    summary_idx = summary.set_index("artist_string")
    for artist_string in flagged_artists:
        srow = summary_idx.loc[artist_string]
        flag_types = []
        if bool(srow["catalog_size_flag"]):
            flag_types.append("catalog_size")
        if bool(srow["performance_flag"]):
            flag_types.append("performance")
        flagged_details.append(
            {
                "artist_string": artist_string,
                "song_count": int(srow["song_count"]),
                "median_streams": _safe_float(srow["median_streams"]),
                "total_streams": _safe_float(srow["total_streams"]),
                "spotify_playlists_sum": _safe_float(srow["spotify_playlists_sum"]),
                "spotify_charts_sum": _safe_float(srow["spotify_charts_sum"]),
                "apple_playlists_sum": _safe_float(srow["apple_playlists_sum"]),
                "apple_charts_sum": _safe_float(srow["apple_charts_sum"]),
                "deezer_charts_sum": _safe_float(srow["deezer_charts_sum"]),
                "shazam_charts_sum": _safe_float(srow["shazam_charts_sum"]),
                "flag_types": flag_types,
            }
        )

    ambiguous_cases = {a: n for a, n in naming_notes.items() if n}

    finding: dict[str, Any] = {
        "responsibility_id": responsibility_id,
        "task_id": task_id,
        "status": "completed" if not errors else "partial",
        "dataset": {"n_rows": n_rows, "n_distinct_artist_strings": n_distinct},
        "multi_artist_records": multi_artist_records,
        "flag_rule": (
            "catalog_size_flag = IQR(1.5) OR modified-z(>3.5) outlier on song_count; "
            "performance_flag = IQR OR modified-z outlier on median_streams OR total_streams."
        ),
        "n_flagged_artists": len(flagged_artists),
        "flagged_artists": flagged_details,
        "driver_classifications": conclusions,
        "ambiguous_naming_cases": ambiguous_cases,
        "conclusion": (
            "Artist-string grouping is not a canonical identifier; multi-artist "
            "strings and collaboration separators can inflate catalog size and "
            "aggregate metrics. Flagged artists with broad catalogs and no naming "
            "ambiguity are plausible exceptional cases; those with naming issues "
            "and one/few-song concentration are likely aggregation/naming artifacts."
        ),
        "evidence_artifacts": [e01_path, e02_path],
        "parsing_summary": parse_summary,
        "limitations": [
            "artist(s)_name is treated as an entity key, not a canonical artist ID; "
            "multi-artist strings are not split.",
            "Aggregate platform metrics are sums over the artist string and are "
            "sensitive to catalog size.",
            "Univariate IQR/modified-z flags are sensitive to skew and heavy tails.",
        ],
        "errors": errors,
    }

    findings_path = os.path.join(findings_dir, f"{responsibility_id}_{task_id}.json")
    try:
        with open(findings_path, "w", encoding="utf-8") as fh:
            json.dump(finding, fh, indent=2, default=str)
    except Exception as exc:  # pragma: no cover
        errors.append(f"Failed to write findings JSON: {exc}")
        finding["status"] = "partial"

    return finding
