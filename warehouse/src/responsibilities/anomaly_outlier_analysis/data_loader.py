"""Responsibility-local data loader for R6 anomaly/outlier analysis.

Reads data/raw/spotify-songs-2023.csv (read-only) via the existing R1 loader,
normalizes column names, and exposes a numeric-parsed frame with parse/missing
flags for the string-typed fields ``streams``, ``in_deezer_playlists`` and
``in_shazam_charts``. The other five platform metrics are coerced defensively
and any parse failures are recorded.

This module is shared by R6 tasks T1-T4 and must remain general and stable.
Raw files are never modified.
"""

from __future__ import annotations

from typing import Any

import pandas as pd

from src.responsibilities.dataset_quality_profiling.data_loader import (
    load_spotify_songs,
)
from src.responsibilities.feature_engineering_modeling_readiness.platform_engagement_conversion import (
    _parse_value,
)

DATA_PATH = "data/raw/spotify-songs-2023.csv"

# String-typed fields that require explicit parsing with flags.
STRING_NUMERIC_FIELDS = ("streams", "in_deezer_playlists", "in_shazam_charts")

# The other five platform metrics (already numeric in the raw file).
OTHER_PLATFORM_FIELDS = (
    "in_spotify_playlists",
    "in_spotify_charts",
    "in_apple_playlists",
    "in_apple_charts",
    "in_deezer_charts",
)

# All eight song-level platform performance metrics.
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

# Stable mapping from normalized name -> raw column name.
COLUMN_MAP = {
    "track_name": "track_name",
    "artist": "artist(s)_name",
    "released_year": "released_year",
    "streams": "streams",
    "in_spotify_playlists": "in_spotify_playlists",
    "in_spotify_charts": "in_spotify_charts",
    "in_apple_playlists": "in_apple_playlists",
    "in_apple_charts": "in_apple_charts",
    "in_deezer_playlists": "in_deezer_playlists",
    "in_deezer_charts": "in_deezer_charts",
    "in_shazam_charts": "in_shazam_charts",
}


def _normalize_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Normalize column names: strip, lowercase, spaces/parens -> underscores."""
    out = df.copy()
    new_cols = []
    for col in out.columns:
        name = str(col).strip().lower()
        name = name.replace("(", "_").replace(")", "")
        name = name.replace(" ", "_").replace("-", "_")
        while "__" in name:
            name = name.replace("__", "_")
        new_cols.append(name.strip("_"))
    out.columns = new_cols
    return out


def _parse_column(series: pd.Series) -> tuple[pd.Series, pd.Series, pd.Series]:
    """Parse a raw column into (numeric, is_missing, is_parse_failure).

    Missing (None/NaN/empty/whitespace) -> numeric NaN, is_missing True,
    is_parse_failure False. Present but unparseable -> numeric NaN,
    is_missing False, is_parse_failure True. Parse failures are never
    silently coerced to 0.
    """
    numbers: list[float] = []
    missing_flags: list[bool] = []
    failure_flags: list[bool] = []
    for value in series:
        if value is None:
            numbers.append(float("nan"))
            missing_flags.append(True)
            failure_flags.append(False)
            continue
        if isinstance(value, float) and value != value:  # NaN
            numbers.append(float("nan"))
            missing_flags.append(True)
            failure_flags.append(False)
            continue
        text = str(value).strip()
        if text == "":
            numbers.append(float("nan"))
            missing_flags.append(True)
            failure_flags.append(False)
            continue
        num, ok = _parse_value(value)
        numbers.append(num)
        missing_flags.append(False)
        failure_flags.append(not ok)
    idx = series.index
    return (
        pd.Series(numbers, index=idx, dtype="float64"),
        pd.Series(missing_flags, index=idx, dtype=bool),
        pd.Series(failure_flags, index=idx, dtype=bool),
    )


def load_parsed_songs(path: str = DATA_PATH) -> pd.DataFrame:
    """Load the songs dataset with normalized columns and parsed numeric fields.

    Returns a DataFrame containing the original (normalized) columns plus, for
    each of the eight platform metrics, a parsed numeric column named
    ``<metric>_parsed`` and, for the three string-typed fields, the flags
    ``<metric>_is_missing`` and ``<metric>_is_parse_failure``. For the other
    five metrics the same flags are also produced (defensive coercion).
    """
    raw = load_spotify_songs(path=path)
    df = _normalize_columns(raw)

    # Rename artist(s)_name -> artist for a stable downstream name.
    if "artist_s_name" in df.columns and "artist" not in df.columns:
        df = df.rename(columns={"artist_s_name": "artist"})
    elif "artist(s)_name" in df.columns and "artist" not in df.columns:
        df = df.rename(columns={"artist(s)_name": "artist"})

    for metric in PLATFORM_METRICS:
        if metric not in df.columns:
            df[f"{metric}_parsed"] = float("nan")
            df[f"{metric}_is_missing"] = True
            df[f"{metric}_is_parse_failure"] = False
            continue
        numeric, is_missing, is_failure = _parse_column(df[metric])
        df[f"{metric}_parsed"] = numeric
        df[f"{metric}_is_missing"] = is_missing
        df[f"{metric}_is_parse_failure"] = is_failure

    # Coerce released_year defensively to numeric (no flags required).
    if "released_year" in df.columns:
        df["released_year"] = pd.to_numeric(
            df["released_year"], errors="coerce"
        )

    return df


def parsing_summary(df: pd.DataFrame) -> dict[str, dict[str, Any]]:
    """Summarize missing/parse-failure counts for the three string fields."""
    summary: dict[str, dict[str, Any]] = {}
    for metric in STRING_NUMERIC_FIELDS:
        miss_col = f"{metric}_is_missing"
        fail_col = f"{metric}_is_parse_failure"
        summary[metric] = {
            "missing_count": int(df[miss_col].sum()) if miss_col in df else 0,
            "parse_failure_count": int(df[fail_col].sum()) if fail_col in df else 0,
            "n_rows": int(df.shape[0]),
        }
    return summary
