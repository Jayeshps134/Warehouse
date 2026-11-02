"""Responsibility-local data loader for R2 descriptive distribution analysis.

Reuses the existing ``load_spotify_songs`` loader from the dataset quality
profiling responsibility so that raw-file reading behavior stays consistent.
Also exposes a documented *temporary* numeric coercion helper for the
string-typed numeric fields (streams, in_deezer_playlists, in_shazam_charts).
The coercion is for exploratory summaries only; it does not persist a cleaned
dataset and does not constitute final cleaning.
"""

from __future__ import annotations

from typing import Any

import pandas as pd

from src.responsibilities.dataset_quality_profiling.data_loader import (
    DATA_PATH,
    load_spotify_songs,
)

# String-typed numeric fields that require temporary coercion for summaries.
STRING_NUMERIC_FIELDS = ("streams", "in_deezer_playlists", "in_shazam_charts")


def load_raw_songs(path: str = DATA_PATH) -> pd.DataFrame:
    """Load the raw Spotify songs CSV via the shared R1 loader.

    Returns a DataFrame with every column as ``str`` dtype (missing values as
    NaN). No cleaning or transformation is applied.
    """
    return load_spotify_songs(path=path)


def coerce_numeric_with_tracking(
    series: pd.Series,
    field: str,
    max_examples: int = 5,
) -> tuple[pd.Series, dict[str, Any]]:
    """Temporarily coerce a string-typed numeric series to float, tracking failures.

    Commas are stripped before conversion (e.g. ``"1,234"`` -> ``1234``).
    Values that are missing (NaN) are treated as missing, not as failures.
    Values that cannot be parsed are set to NaN in the returned series and
    recorded as conversion failures.

    Parameters
    ----------
    series:
        The raw string series to coerce.
    field:
        The column name, used only for reporting.
    max_examples:
        Maximum number of example failing values to retain.

    Returns
    -------
    (coerced_series, report)
        ``coerced_series`` is a float Series (NaN where missing/unparseable).
        ``report`` is a dict with keys: field, total_rows, converted_count,
        failure_count, missing_count, example_failures.
    """
    total_rows = int(len(series))
    cleaned = series.astype("object").where(series.notna(), None)

    def _parse(value: Any) -> float:
        if value is None:
            return float("nan")
        text = str(value).strip().replace(",", "")
        if text == "":
            return float("nan")
        return float(text)

    converted: list[float] = []
    failures: list[str] = []
    missing_count = 0
    converted_count = 0
    for value in cleaned:
        if value is None:
            missing_count += 1
            converted.append(float("nan"))
            continue
        try:
            num = _parse(value)
        except (ValueError, TypeError):
            failures.append(str(value))
            converted.append(float("nan"))
            continue
        if num != num:  # NaN
            missing_count += 1
        else:
            converted_count += 1
        converted.append(num)

    coerced = pd.Series(converted, index=series.index, dtype="float64")
    report = {
        "field": field,
        "total_rows": total_rows,
        "converted_count": converted_count,
        "failure_count": len(failures),
        "missing_count": missing_count,
        "example_failures": ";".join(failures[:max_examples]),
    }
    return coerced, report


def coerce_string_numeric_fields(
    df: pd.DataFrame,
    fields: tuple[str, ...] = STRING_NUMERIC_FIELDS,
) -> tuple[pd.DataFrame, list[dict[str, Any]]]:
    """Return a copy of ``df`` with the given string-numeric fields coerced.

    The returned DataFrame is an in-memory exploratory view only; it is never
    persisted. Returns ``(coerced_df, reports)`` where ``reports`` is a list of
    per-field conversion reports (see ``coerce_numeric_with_tracking``).
    """
    out = df.copy()
    reports: list[dict[str, Any]] = []
    for field in fields:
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
    return out, reports
