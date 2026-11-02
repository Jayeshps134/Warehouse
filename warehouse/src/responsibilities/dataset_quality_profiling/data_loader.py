"""Responsibility-local data loader for the Spotify songs dataset (R1).

Reads data/raw/spotify-songs-2023.csv with all columns as strings so that
structural/dtype reporting reflects the raw file faithfully. The file is not
valid UTF-8, so decoding falls back to latin-1. This loader is shared by all
R1 tasks (T1-T4) and must remain minimal and behavior-stable.
"""

from __future__ import annotations

import pandas as pd

DATA_PATH = "data/raw/spotify-songs-2023.csv"


def load_spotify_songs(path: str = DATA_PATH) -> pd.DataFrame:
    """Load the Spotify songs CSV with all columns as strings.

    Tries UTF-8 first, then falls back to latin-1 (the file is not valid UTF-8).
    Returns a DataFrame with every column read as ``str`` dtype.
    """
    try:
        df = pd.read_csv(path, dtype=str, keep_default_na=False, na_values=[""], encoding="utf-8")
    except UnicodeDecodeError:
        df = pd.read_csv(path, dtype=str, keep_default_na=False, na_values=[""], encoding="latin-1")
    return df
