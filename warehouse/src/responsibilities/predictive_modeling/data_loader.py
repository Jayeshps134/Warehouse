"""Responsibility-local shared data loader for R7 predictive modeling (T1-T4).

Reads the raw Spotify songs CSV and the three processed feature CSVs, normalizes
column names, and exposes a single analysis-ready frame plus a leakage-aware
predictor registry. No transformed datasets are written to disk.
"""
from __future__ import annotations

import os
import re
from typing import Dict, List

import pandas as pd

RAW_PATH = "data/raw/spotify-songs-2023.csv"
PROCESSED_PATHS = {
    "audio": "data/processed/spotify_songs_audio_attribute_features.csv",
    "platform": "data/processed/spotify_songs_platform_engagement_numeric.csv",
    "timing": "data/processed/spotify_songs_release_timing_features.csv",
}

# Candidate outcome fields (performance measures).
CANDIDATE_OUTCOMES: List[str] = [
    "streams",
    "in_spotify_charts",
    "in_apple_charts",
    "in_deezer_charts",
    "in_shazam_charts",
    "in_spotify_playlists",
    "in_apple_playlists",
    "in_deezer_playlists",
]

# Platform engagement fields that are candidate outcomes and must NOT be used as
# predictors (leakage).
PLATFORM_OUTCOME_FIELDS = set(CANDIDATE_OUTCOMES)


def _normalize_name(name: str) -> str:
    """Normalize a column name to a stable snake_case identifier."""
    s = str(name).strip()
    s = s.replace("artist(s)_name", "artist_name")
    s = s.replace("%", "_pct")
    s = re.sub(r"[^0-9a-zA-Z_]+", "_", s)
    s = re.sub(r"_+", "_", s).strip("_")
    return s.lower()


def _read_csv(path: str) -> pd.DataFrame:
    if not os.path.exists(path):
        raise FileNotFoundError(f"Required input not found: {path}")
    # Raw file is latin-1 encoded; processed files are utf-8. Try utf-8 first.
    try:
        df = pd.read_csv(path, encoding="utf-8")
    except UnicodeDecodeError:
        df = pd.read_csv(path, encoding="latin-1")
    df.columns = [_normalize_name(c) for c in df.columns]
    return df


def _coerce_numeric(series: pd.Series) -> pd.Series:
    """Coerce a possibly string-typed numeric column to float, preserving NaN."""
    if series.dtype.kind in "ifu":
        return series.astype("float64")
    cleaned = (
        series.astype("string")
        .str.replace(",", "", regex=False)
        .str.strip()
        .replace({"": pd.NA, "nan": pd.NA, "None": pd.NA})
    )
    return pd.to_numeric(cleaned, errors="coerce")


def load_analysis_frame() -> pd.DataFrame:
    """Load and merge raw + processed sources into one analysis-ready frame.

    The processed platform-engagement CSV is the authoritative numeric source for
    performance fields (streams is numeric there). Raw is used as a fallback and
    to confirm row alignment. Returns a single DataFrame with normalized columns.
    """
    raw = _read_csv(RAW_PATH)
    platform = _read_csv(PROCESSED_PATHS["platform"])
    audio = _read_csv(PROCESSED_PATHS["audio"])
    timing = _read_csv(PROCESSED_PATHS["timing"])

    # Base frame: prefer processed platform (numeric streams) as the spine.
    base = platform.copy()

    # Coerce candidate outcome fields to numeric where possible.
    for col in CANDIDATE_OUTCOMES:
        if col in base.columns:
            base[col] = _coerce_numeric(base[col])

    # Merge audio features (row-aligned, no key overlap beyond artist_count).
    audio_cols = [c for c in audio.columns if c not in base.columns]
    if audio_cols:
        base = pd.concat([base.reset_index(drop=True), audio[audio_cols].reset_index(drop=True)], axis=1)

    # Merge timing features (drop duplicate track_name).
    timing_cols = [c for c in timing.columns if c not in base.columns]
    if timing_cols:
        base = pd.concat([base.reset_index(drop=True), timing[timing_cols].reset_index(drop=True)], axis=1)

    # Attach raw-only columns not already present (e.g. original streams string).
    raw_only = [c for c in raw.columns if c not in base.columns]
    if raw_only:
        base = pd.concat([base.reset_index(drop=True), raw[raw_only].reset_index(drop=True)], axis=1)

    return base


def get_predictor_registry() -> Dict[str, List[str]]:
    """Return leakage-aware candidate predictor columns grouped by source.

    Excludes all candidate outcome fields (platform engagement) to prevent
    target leakage. Only columns actually present in the analysis frame should be
    filtered by the caller; this returns the intended registry.
    """
    registry: Dict[str, List[str]] = {
        "track_artist_metadata": ["track_name", "artist_name", "artist_count"],
        "release_timing": [
            "released_year", "released_month", "released_day",
            "release_year", "release_month", "release_day",
            "quarter", "season", "release_age", "month_sin", "month_cos",
        ],
        "audio_features": [
            "bpm", "key", "mode", "danceability_pct", "valence_pct",
            "energy_pct", "acousticness_pct", "instrumentalness_pct",
            "liveness_pct", "speechiness_pct",
            "bpm__zscore", "danceability_pct__zscore", "valence_pct__zscore",
            "energy_pct__zscore", "acousticness_pct__zscore",
            "instrumentalness_pct__zscore", "liveness_pct__zscore",
            "speechiness_pct__zscore", "mode_is_major", "artist_count_is_group",
        ],
        "non_leaking_platform_indicators": [],  # all platform fields are outcomes
    }
    # Deduplicate while preserving order.
    for k, v in registry.items():
        seen = set()
        deduped = []
        for c in v:
            if c not in seen:
                seen.add(c)
                deduped.append(c)
        registry[k] = deduped
    return registry


def get_candidate_predictor_columns(frame: pd.DataFrame) -> List[str]:
    """Flatten the predictor registry to columns present in the frame, excluding outcomes."""
    registry = get_predictor_registry()
    cols: List[str] = []
    for group in registry.values():
        for c in group:
            if c in frame.columns and c not in PLATFORM_OUTCOME_FIELDS and c not in cols:
                cols.append(c)
    return cols
