"""T1: structural inventory and name-duplication analysis for the Spotify songs dataset.

Implements the R1/T1 owned functions:
  - inventory_structure: rows, columns, dtype counts, per-column stats, profile comparison
  - detect_exact_duplicates: full-row duplicate records
  - analyze_name_duplication: unique/repeated track_name and artist(s)_name, duplicate combos
  - assess_aggregation_keys: uniqueness conclusion and aggregation-key guidance
  - run_structure_inventory: orchestration, writes finding JSON + two evidence CSVs

Inputs: data/raw/spotify-songs-2023.csv via the responsibility-local loader.
Outputs: output/runs/<run_id>/findings/<resp>_<task>.json and evidence CSVs.
"""

from __future__ import annotations

import json
import os
from typing import Any, Dict, List

import pandas as pd

from .data_loader import load_spotify_songs

# Profile evidence claims to verify (not to reproduce blindly).
PROFILE_EVIDENCE = {"rows": 953, "columns": 24, "duplicate_rows": 0}

TRACK_COL = "track_name"
ARTIST_COL = "artist(s)_name"


def _resolve_columns(df: pd.DataFrame) -> Dict[str, str]:
    """Resolve the actual track/artist column names present in the dataframe."""
    cols = list(df.columns)
    track = TRACK_COL if TRACK_COL in cols else next(
        (c for c in cols if c.strip().lower() == "track_name"), None
    )
    artist = ARTIST_COL if ARTIST_COL in cols else next(
        (c for c in cols if "artist" in c.strip().lower()), None
    )
    return {"track": track, "artist": artist}


def inventory_structure(df: pd.DataFrame) -> Dict[str, Any]:
    """Compute structural composition and compare to profile evidence."""
    rows, cols = df.shape
    dtype_counts = df.dtypes.astype(str).value_counts().to_dict()

    per_column: List[Dict[str, Any]] = []
    for col in df.columns:
        series = df[col]
        non_null = int(series.notna().sum())
        unique = int(series.nunique(dropna=True))
        vc = series.dropna().value_counts()
        top_value = vc.index[0] if len(vc) else None
        top_count = int(vc.iloc[0]) if len(vc) else 0
        per_column.append({
            "column": col,
            "dtype": str(series.dtype),
            "non_null_count": non_null,
            "unique_count": unique,
            "top_value": top_value,
            "top_count": top_count,
        })

    n_dup_records = int(df.duplicated(keep="first").sum())
    comparison = {
        "rows": {
            "observed": int(rows),
            "profile": PROFILE_EVIDENCE["rows"],
            "match": int(rows) == PROFILE_EVIDENCE["rows"],
        },
        "columns": {
            "observed": int(cols),
            "profile": PROFILE_EVIDENCE["columns"],
            "match": int(cols) == PROFILE_EVIDENCE["columns"],
        },
        "duplicate_rows": {
            "observed": n_dup_records,
            "profile": PROFILE_EVIDENCE["duplicate_rows"],
            "match": n_dup_records == PROFILE_EVIDENCE["duplicate_rows"],
        },
    }

    return {
        "row_count": int(rows),
        "column_count": int(cols),
        "dtype_counts": dtype_counts,
        "per_column": per_column,
        "profile_comparison": comparison,
    }


def detect_exact_duplicates(df: pd.DataFrame) -> Dict[str, Any]:
    """Count and identify exact full-row duplicate records."""
    dup_mask = df.duplicated(keep=False)
    dup_rows = df[dup_mask]
    n_dup_records = int(df.duplicated(keep="first").sum())
    n_dup_rows_involved = int(dup_mask.sum())

    groups: List[Dict[str, Any]] = []
    if n_dup_rows_involved > 0:
        grouped = dup_rows.groupby(list(df.columns), dropna=False).size()
        for key, count in grouped.items():
            if count > 1:
                key_tuple = key if isinstance(key, tuple) else (key,)
                record = {col: (None if pd.isna(v) else v) for col, v in zip(df.columns, key_tuple)}
                record["occurrence_count"] = int(count)
                groups.append(record)

    return {
        "exact_duplicate_record_count": n_dup_records,
        "rows_involved_in_duplicates": n_dup_rows_involved,
        "duplicate_groups": groups,
        "profile_duplicate_rows": PROFILE_EVIDENCE["duplicate_rows"],
        "matches_profile": n_dup_records == PROFILE_EVIDENCE["duplicate_rows"],
    }


def analyze_name_duplication(df: pd.DataFrame) -> Dict[str, Any]:
    """Analyze uniqueness and repetition of track_name and artist(s)_name."""
    cols = _resolve_columns(df)
    track, artist = cols["track"], cols["artist"]

    result: Dict[str, Any] = {"track_column": track, "artist_column": artist}

    if track is not None:
        track_series = df[track].dropna()
        track_vc = track_series.value_counts()
        result["unique_track_name_count"] = int(track_series.nunique())
        result["top_repeated_track_names"] = [
            {"track_name": str(k), "count": int(v)}
            for k, v in track_vc[track_vc > 1].head(20).items()
        ]
        result["repeated_track_name_count"] = int((track_vc > 1).sum())

    if artist is not None:
        artist_series = df[artist].dropna()
        artist_vc = artist_series.value_counts()
        result["unique_artist_name_count"] = int(artist_series.nunique())
        result["top_repeated_artist_names"] = [
            {"artist_name": str(k), "count": int(v)}
            for k, v in artist_vc[artist_vc > 1].head(20).items()
        ]
        result["repeated_artist_name_count"] = int((artist_vc > 1).sum())

    # Duplicate (track_name, artist(s)_name) combinations.
    combo_groups: List[Dict[str, Any]] = []
    if track is not None and artist is not None:
        combo = df[[track, artist]].dropna()
        combo_counts = combo.groupby([track, artist], dropna=False).size()
        dup_combos = combo_counts[combo_counts > 1]
        result["duplicate_combination_count"] = int(len(dup_combos))
        result["rows_in_duplicate_combinations"] = int(dup_combos.sum())
        for (t, a), count in dup_combos.sort_index().items():
            combo_groups.append({
                "track_name": str(t),
                "artist_name": str(a),
                "occurrence_count": int(count),
            })
    else:
        result["duplicate_combination_count"] = None
        result["rows_in_duplicate_combinations"] = None

    result["duplicate_combinations"] = combo_groups

    # Distinguish exact duplicates from repeated titles by different artists.
    if track is not None and artist is not None:
        titles_by_multiple_artists = []
        for title, grp in df.dropna(subset=[track, artist]).groupby(track):
            artists = grp[artist].unique()
            if len(artists) > 1:
                titles_by_multiple_artists.append({
                    "track_name": str(title),
                    "distinct_artist_count": int(len(artists)),
                    "artists": [str(a) for a in artists],
                })
        result["titles_by_multiple_artists"] = titles_by_multiple_artists
        result["titles_by_multiple_artists_count"] = len(titles_by_multiple_artists)

    return result


def assess_aggregation_keys(
    structure: Dict[str, Any],
    exact_dups: Dict[str, Any],
    name_dups: Dict[str, Any],
) -> Dict[str, Any]:
    """State uniqueness conclusion and appropriate aggregation keys with caveats."""
    n_exact = exact_dups.get("exact_duplicate_record_count", 0)
    dup_combos = name_dups.get("duplicate_combination_count")
    multi_artist_titles = name_dups.get("titles_by_multiple_artists_count", 0)

    records_unique = (n_exact == 0)
    combo_unique = (dup_combos == 0) if dup_combos is not None else None

    caveats: List[str] = []
    if n_exact > 0:
        caveats.append(
            f"{n_exact} exact duplicate record(s) present; deduplicate before song-level aggregation."
        )
    if dup_combos:
        caveats.append(
            f"{dup_combos} (track_name, artist(s)_name) combination(s) repeat; "
            "these are not unique song keys without further disambiguation."
        )
    if multi_artist_titles:
        caveats.append(
            f"{multi_artist_titles} track title(s) appear under multiple artists; "
            "track_name alone is ambiguous for song identification."
        )
    caveats.append(
        "artist(s)_name may contain multi-artist strings (e.g., comma-separated); "
        "artist-level aggregation on the raw string treats collaborations as distinct entities."
    )
    caveats.append(
        "No dedicated song/artist identifier column is present; identification relies on text fields."
    )

    return {
        "records_treated_as_unique_songs": bool(records_unique and (combo_unique is not False)),
        "exact_duplicates_absent": records_unique,
        "composite_key_unique": combo_unique,
        "song_level_key": "(track_name, artist(s)_name)" if combo_unique else "(track_name, artist(s)_name) + disambiguation",
        "artist_level_key": "artist(s)_name (raw string; split multi-artist strings for true artist-level analysis)",
        "caveats": caveats,
    }


def _write_evidence_csvs(
    structure: Dict[str, Any],
    name_dups: Dict[str, Any],
    exact_dups: Dict[str, Any],
    evidence_dir: str,
) -> Dict[str, str]:
    """Write the two mandatory evidence CSVs and return their paths."""
    os.makedirs(evidence_dir, exist_ok=True)

    # E01: per-column dtype inventory + repeated name counts.
    e01_rows: List[Dict[str, Any]] = []
    for rec in structure["per_column"]:
        e01_rows.append({
            "column": rec["column"],
            "dtype": rec["dtype"],
            "non_null_count": rec["non_null_count"],
            "unique_count": rec["unique_count"],
            "top_value": rec["top_value"],
            "top_count": rec["top_count"],
        })
    for rec in name_dups.get("top_repeated_track_names", []):
        e01_rows.append({
            "column": f"{name_dups.get('track_column')} (repeated)",
            "dtype": "object",
            "non_null_count": "",
            "unique_count": "",
            "top_value": rec["track_name"],
            "top_count": rec["count"],
        })
    for rec in name_dups.get("top_repeated_artist_names", []):
        e01_rows.append({
            "column": f"{name_dups.get('artist_column')} (repeated)",
            "dtype": "object",
            "non_null_count": "",
            "unique_count": "",
            "top_value": rec["artist_name"],
            "top_count": rec["count"],
        })
    e01_path = os.path.join(evidence_dir, "column_dtype_and_repeated_name_counts.csv")
    pd.DataFrame(e01_rows, columns=[
        "column", "dtype", "non_null_count", "unique_count", "top_value", "top_count"
    ]).to_csv(e01_path, index=False)

    # E02: duplicate (track_name, artist(s)_name) combinations + exact duplicate records.
    e02_rows: List[Dict[str, Any]] = []
    for rec in name_dups.get("duplicate_combinations", []):
        e02_rows.append({
            "track_name": rec["track_name"],
            "artist_name": rec["artist_name"],
            "occurrence_count": rec["occurrence_count"],
            "is_exact_duplicate": False,
        })
    for rec in exact_dups.get("duplicate_groups", []):
        e02_rows.append({
            "track_name": rec.get(name_dups.get("track_column"), ""),
            "artist_name": rec.get(name_dups.get("artist_column"), ""),
            "occurrence_count": rec["occurrence_count"],
            "is_exact_duplicate": True,
        })
    e02_path = os.path.join(evidence_dir, "duplicate_combination_listing.csv")
    pd.DataFrame(e02_rows, columns=[
        "track_name", "artist_name", "occurrence_count", "is_exact_duplicate"
    ]).to_csv(e02_path, index=False)

    return {"E01": e01_path, "E02": e02_path}


def run_structure_inventory(
    run_id: str,
    responsibility_id: str = "R1",
    task_id: str = "T1",
    output_root: str = "output/runs",
) -> Dict[str, Any]:
    """Orchestrate T1: compute findings, write JSON + evidence CSVs, return result."""
    errors: List[str] = []
    df = load_spotify_songs()

    structure = inventory_structure(df)
    exact_dups = detect_exact_duplicates(df)
    name_dups = analyze_name_duplication(df)
    aggregation = assess_aggregation_keys(structure, exact_dups, name_dups)

    run_dir = os.path.join(output_root, run_id)
    findings_dir = os.path.join(run_dir, "findings")
    evidence_dir = os.path.join(run_dir, "evidence", f"{responsibility_id}_{task_id}")
    os.makedirs(findings_dir, exist_ok=True)

    evidence_paths: Dict[str, str] = {}
    evidence_record_counts: Dict[str, int] = {}
    try:
        evidence_paths = _write_evidence_csvs(structure, name_dups, exact_dups, evidence_dir)
        for key, path in evidence_paths.items():
            try:
                evidence_record_counts[key] = int(len(pd.read_csv(path)))
            except Exception:  # noqa: BLE001
                evidence_record_counts[key] = 0
    except Exception as exc:  # noqa: BLE001
        errors.append(f"Evidence CSV generation failed: {exc}")

    checks = [
        {
            "name": "row_count_matches_profile",
            "passed": structure["profile_comparison"]["rows"]["match"],
            "details": structure["profile_comparison"]["rows"],
        },
        {
            "name": "column_count_matches_profile",
            "passed": structure["profile_comparison"]["columns"]["match"],
            "details": structure["profile_comparison"]["columns"],
        },
        {
            "name": "duplicate_rows_match_profile",
            "passed": exact_dups["matches_profile"],
            "details": {
                "observed": exact_dups["exact_duplicate_record_count"],
                "profile": exact_dups["profile_duplicate_rows"],
            },
        },
    ]

    finding = {
        "responsibility_id": responsibility_id,
        "task_id": task_id,
        "run_id": run_id,
        "status": "completed" if not errors else "partial",
        "structure": {
            "row_count": structure["row_count"],
            "column_count": structure["column_count"],
            "dtype_counts": structure["dtype_counts"],
            "per_column": structure["per_column"],
            "profile_comparison": structure["profile_comparison"],
        },
        "exact_duplicates": {
            "exact_duplicate_record_count": exact_dups["exact_duplicate_record_count"],
            "rows_involved_in_duplicates": exact_dups["rows_involved_in_duplicates"],
            "matches_profile": exact_dups["matches_profile"],
        },
        "name_duplication": {
            "track_column": name_dups.get("track_column"),
            "artist_column": name_dups.get("artist_column"),
            "unique_track_name_count": name_dups.get("unique_track_name_count"),
            "unique_artist_name_count": name_dups.get("unique_artist_name_count"),
            "repeated_track_name_count": name_dups.get("repeated_track_name_count"),
            "repeated_artist_name_count": name_dups.get("repeated_artist_name_count"),
            "top_repeated_track_names": name_dups.get("top_repeated_track_names"),
            "top_repeated_artist_names": name_dups.get("top_repeated_artist_names"),
            "duplicate_combination_count": name_dups.get("duplicate_combination_count"),
            "rows_in_duplicate_combinations": name_dups.get("rows_in_duplicate_combinations"),
            "titles_by_multiple_artists_count": name_dups.get("titles_by_multiple_artists_count"),
            "titles_by_multiple_artists": name_dups.get("titles_by_multiple_artists"),
        },
        "aggregation_assessment": aggregation,
        "checks": checks,
        "limitations": [
            "All columns read as strings; numeric/temporal typing is out of scope for T1.",
            "Name-based identification cannot resolve same-title/same-artist distinct recordings.",
        ],
        "errors": errors,
        "evidence_artifacts": [
            {
                "artifact_id": "R1_T1_E01",
                "path": evidence_paths.get("E01"),
                "format": "csv",
                "description": (
                    "Complete per-column dtype inventory (column, dtype, non_null_count, "
                    "unique_count) plus complete repeated track_name and artist(s)_name counts."
                ),
                "columns": [
                    "column", "dtype", "non_null_count", "unique_count", "top_value", "top_count"
                ],
                "record_count": evidence_record_counts.get("E01"),
                "purpose": (
                    "Detailed supporting evidence for structural composition and name "
                    "duplication conclusions."
                ),
            },
            {
                "artifact_id": "R1_T1_E02",
                "path": evidence_paths.get("E02"),
                "format": "csv",
                "description": (
                    "Complete listing of duplicate (track_name, artist(s)_name) combinations "
                    "and exact duplicate records, with occurrence counts."
                ),
                "columns": [
                    "track_name", "artist_name", "occurrence_count", "is_exact_duplicate"
                ],
                "record_count": evidence_record_counts.get("E02"),
                "purpose": (
                    "Detailed evidence for aggregation-key suitability and ambiguity assessment."
                ),
            },
        ],
    }

    finding_path = os.path.join(findings_dir, f"{responsibility_id}_{task_id}.json")
    with open(finding_path, "w", encoding="utf-8") as fh:
        json.dump(finding, fh, indent=2, ensure_ascii=False)

    return {
        "finding_path": finding_path,
        "evidence_paths": evidence_paths,
        "finding": finding,
        "errors": errors,
    }
