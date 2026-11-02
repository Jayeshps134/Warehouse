"""Responsibility-local shared data loader for R5 segmentation and archetype analysis.

Reads the raw Spotify songs CSV, normalizes column names, coerces streams and the
five numeric platform indicators to numeric, and exposes a single prepared
DataFrame reused by all R5 tasks (T1-T4). Raw inputs are never modified.
"""
from __future__ import annotations

import os

import pandas as pd

RAW_CSV_PATH = os.path.join("data", "raw", "spotify-songs-2023.csv")

# Eight fully populated audio-feature variables used for clustering.
AUDIO_FEATURES = [
    "bpm",
    "danceability_%",
    "valence_%",
    "energy_%",
    "acousticness_%",
    "instrumentalness_%",
    "liveness_%",
    "speechiness_%",
]

# Numeric platform indicators used only for post-cluster characterization.
PLATFORM_INDICATORS = [
    "in_spotify_playlists",
    "in_spotify_charts",
    "in_apple_playlists",
    "in_apple_charts",
    "in_deezer_charts",
]

# Columns that must be coerced to numeric (streams is stored as str in raw CSV).
NUMERIC_COLUMNS = ["streams"] + PLATFORM_INDICATORS + AUDIO_FEATURES + [
    "released_year",
    "released_month",
    "released_day",
]


def _normalize_column_names(df: pd.DataFrame) -> pd.DataFrame:
    """Strip surrounding whitespace from column names."""
    df = df.copy()
    df.columns = [str(c).strip() for c in df.columns]
    return df


def _coerce_numeric(series: pd.Series) -> pd.Series:
    """Coerce a possibly string-typed series to numeric, handling commas/whitespace."""
    if series.dtype.kind in "ifu":
        return pd.to_numeric(series, errors="coerce")
    cleaned = (
        series.astype(str)
        .str.strip()
        .str.replace(",", "", regex=False)
        .replace({"": None, "nan": None, "None": None, "NaN": None})
    )
    return pd.to_numeric(cleaned, errors="coerce")


def load_prepared_songs(path: str = RAW_CSV_PATH) -> pd.DataFrame:
    """Load the raw CSV and return a prepared DataFrame for all R5 tasks.

    - Column names are normalized (whitespace stripped).
    - streams and the five platform indicators are coerced to numeric.
    - released_year/month/day are coerced to numeric.
    - Raw file on disk is left untouched.
    """
    df = pd.read_csv(
        path,
        dtype=str,
        keep_default_na=False,
        na_values=[""],
        encoding="latin-1",
    )
    df = _normalize_column_names(df)
    for col in NUMERIC_COLUMNS:
        if col in df.columns:
            df[col] = _coerce_numeric(df[col])
    return df


def get_complete_audio_feature_frame(df: pd.DataFrame) -> pd.DataFrame:
    """Return rows with all eight audio features present (non-null)."""
    mask = df[AUDIO_FEATURES].notna().all(axis=1)
    return df.loc[mask].copy()
