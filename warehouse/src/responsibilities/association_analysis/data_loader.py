"""Responsibility-local data loader for R3 association analysis.

Reads the raw Spotify songs CSV and coerces numeric-coded string fields
(streams, in_deezer_playlists, in_shazam_charts, and other platform
indicators stored as strings) to numeric, tracking per-column conversion
counts and failures. Reuses the R2 descriptive-distribution helpers so that
raw-file reading and coercion behavior stay consistent across responsibilities.

Exposes ``load_prepared_songs`` returning ``(df, conversion_metadata)``.
"""

from __future__ import annotations

from typing import Any

import pandas as pd

from src.responsibilities.descriptive_distribution_analysis.data_loader import (
    STRING_NUMERIC_FIELDS,
    coerce_numeric_with_tracking,
    load_raw_songs,
)

# Platform indicators that may be stored as strings and need coercion.
PLATFORM_INDICATOR_FIELDS = (
    "in_spotify_playlists",
    "in_spotify_charts",
    "in_apple_playlists",
    "in_apple_charts",
    "in_deezer_playlists",
    "in_deezer_charts",
    "in_shazam_charts",
)

# All fields that must be numeric for association analysis.
NUMERIC_COERCE_FIELDS = tuple(
    dict.fromkeys(tuple(STRING_NUMERIC_FIELDS) + PLATFORM_INDICATOR_FIELDS)
)


def load_prepared_songs(
    path: str | None = None,
) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Load raw songs and coerce numeric-coded string fields to numeric.

    Returns
    -------
    (df, metadata)
        ``df`` is a copy of the raw data with the numeric-coded string fields
        coerced to float (NaN where missing/unparseable). ``metadata`` contains
        ``row_count``, ``conversion_reports`` (per-field dicts with
        converted_count, failure_count, missing_count, example_failures), and
        ``total_failures``.
    """
    if path is None:
        raw = load_raw_songs()
    else:
        raw = load_raw_songs(path=path)

    out = raw.copy()
    reports: list[dict[str, Any]] = []
    for field in NUMERIC_COERCE_FIELDS:
        if field not in out.columns:
            reports.append(
                {
                    "field": field,
                    "total_rows": int(len(out)),
                    "converted_count": 0,
                    "failure_count": 0,
                    "missing_count": int(len(out)),
                    "example_failures": "",
                    "note": "field not present in dataset",
                }
            )
            continue
        coerced, report = coerce_numeric_with_tracking(out[field], field)
        out[field] = coerced
        reports.append(report)

    total_failures = int(sum(r.get("failure_count", 0) for r in reports))
    metadata: dict[str, Any] = {
        "row_count": int(len(out)),
        "coerced_fields": list(NUMERIC_COERCE_FIELDS),
        "conversion_reports": reports,
        "total_failures": total_failures,
    }
    return out, metadata
