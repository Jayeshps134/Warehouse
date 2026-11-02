"""Responsibility-local shared data loader for R4 feature engineering and modeling readiness.

Provides a single ``load_songs`` function reused by all four R4 tasks (T1-T4).
It reads the raw Spotify songs CSV read-only via the existing R1 loader and
applies consistent column-name normalization (strip whitespace, lowercase,
spaces/hyphens -> underscores). Raw files are never modified.

Also exposes ``load_processed`` for reading prior data/processed/ inputs written
by earlier R4 tasks, applying the same column normalization.
"""

from __future__ import annotations

import os
import re

import pandas as pd

from src.responsibilities.dataset_quality_profiling.data_loader import (
    DATA_PATH,
    load_spotify_songs,
)

PROCESSED_DIR = os.path.join("data", "processed")


def normalize_column_names(df: pd.DataFrame) -> pd.DataFrame:
    """Return a copy of ``df`` with consistently normalized column names.

    Names are stripped, lowercased, and internal whitespace/hyphens are
    collapsed to single underscores. Duplicate names are made unique by
    appending a numeric suffix.
    """
    out = df.copy()
    seen: dict[str, int] = {}
    new_cols: list[str] = []
    for col in out.columns:
        name = str(col).strip().lower()
        name = re.sub(r"[\s\-]+", "_", name)
        name = re.sub(r"_+", "_", name).strip("_")
        if name in seen:
            seen[name] += 1
            name = f"{name}_{seen[name]}"
        else:
            seen[name] = 0
        new_cols.append(name)
    out.columns = new_cols
    return out


def load_songs(path: str = DATA_PATH) -> pd.DataFrame:
    """Load the raw Spotify songs CSV read-only with normalized column names.

    All columns are read as strings (missing values as NaN) so that raw dtypes
    are preserved for downstream conversion tracking. The raw file is never
    modified.
    """
    df = load_spotify_songs(path=path)
    return normalize_column_names(df)


def load_processed(filename: str) -> pd.DataFrame:
    """Load a prior data/processed/ CSV with normalized column names.

    ``filename`` is a bare filename inside data/processed/ (no path traversal).
    """
    if os.path.basename(filename) != filename:
        raise ValueError("filename must be a bare filename inside data/processed/")
    path = os.path.join(PROCESSED_DIR, filename)
    df = pd.read_csv(path)
    return normalize_column_names(df)
