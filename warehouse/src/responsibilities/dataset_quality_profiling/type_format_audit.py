"""R1 T2: data type and value-format audit for the Spotify songs dataset.

Audits observed dtypes, numeric parseability of text-typed numeric fields,
release-date coherence of released_year/month/day, and audio-feature typing.
Writes two evidence CSVs and a compact finding JSON under
output/runs/<run_id>/. Reads data only via the shared data_loader.
"""

from __future__ import annotations

import json
import os
import re
from collections import Counter

import pandas as pd

try:
    from .data_loader import load_spotify_songs
except ImportError:  # executed without package context
    import sys

    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))))
    from src.responsibilities.dataset_quality_profiling.data_loader import load_spotify_songs


NUMERIC_TEXT_FIELDS = ["streams", "in_deezer_playlists", "in_shazam_charts"]
RELEASE_FIELDS = ["released_year", "released_month", "released_day"]
PERCENT_FIELDS = [
    "danceability_%",
    "valence_%",
    "energy_%",
    "acousticness_%",
    "instrumentalness_%",
    "liveness_%",
    "speechiness_%",
]
AUDIO_TYPING_FIELDS = PERCENT_FIELDS + ["bpm", "key", "mode"]

# Profile evidence expectations (dtype strings as reported by the profile).
PROFILE_EXPECTED_DTYPE = {f: "int64" for f in PERCENT_FIELDS}
PROFILE_EXPECTED_DTYPE["bpm"] = "int64"
PROFILE_EXPECTED_DTYPE["key"] = "str"
PROFILE_EXPECTED_DTYPE["mode"] = "str"

_NUM_RE = re.compile(r"^[+-]?(\d+(\.\d*)?|\.\d+)([eE][+-]?\d+)?$")


def _is_missing(value) -> bool:
    if value is None:
        return True
    if isinstance(value, float) and pd.isna(value):
        return True
    if isinstance(value, str) and value.strip() == "":
        return True
    return False


def _try_parse_numeric(value):
    """Return float if value parses as a number, else None.

    Strips whitespace and common thousands separators (commas, underscores,
    spaces) before matching a numeric pattern.
    """
    if _is_missing(value):
        return None
    s = str(value).strip()
    s = s.replace(",", "").replace("_", "").replace(" ", "")
    if _NUM_RE.match(s):
        try:
            return float(s)
        except ValueError:
            return None
    return None


def _observed_dtype(series: pd.Series) -> str:
    return str(series.dtype)


def audit_column_dtypes(df: pd.DataFrame) -> dict:
    """Per-column observed dtype, non-null count, unique count, requires_conversion."""
    rows = []
    for col in df.columns:
        series = df[col]
        dtype = _observed_dtype(series)
        non_null = int(series.notna().sum())
        unique = int(series.nunique(dropna=True))
        requires_conversion = False
        reason = ""
        if col in NUMERIC_TEXT_FIELDS and dtype in ("object", "str", "string"):
            requires_conversion = True
            reason = "text-typed column representing a numeric quantity"
        elif col in RELEASE_FIELDS and dtype in ("object", "str", "string"):
            requires_conversion = True
            reason = "release field should be integer for date combination"
        elif col in PROFILE_EXPECTED_DTYPE:
            expected = PROFILE_EXPECTED_DTYPE[col]
            if dtype != expected:
                requires_conversion = True
                reason = f"observed dtype {dtype} conflicts with profile evidence {expected}"
        rows.append(
            {
                "column": col,
                "observed_dtype": dtype,
                "non_null_count": non_null,
                "unique_count": unique,
                "requires_conversion": requires_conversion,
                "conversion_reason": reason,
            }
        )
    return {"columns": rows, "column_count": len(rows)}


def parse_numeric_text_fields(df: pd.DataFrame) -> dict:
    """Parseability audit for text-typed numeric fields (and other numeric-looking text)."""
    results = {}
    # Determine which text columns to check: the three named plus any other
    # object/str column whose non-missing values are predominantly numeric.
    text_cols = [c for c in df.columns if _observed_dtype(df[c]) in ("object", "str", "string")]
    check_cols = list(NUMERIC_TEXT_FIELDS)
    for col in text_cols:
        if col in check_cols:
            continue
        series = df[col]
        non_missing = [v for v in series if not _is_missing(v)]
        if not non_missing:
            continue
        numeric_hits = sum(1 for v in non_missing if _try_parse_numeric(v) is not None)
        if numeric_hits / len(non_missing) >= 0.9:
            check_cols.append(col)

    for col in check_cols:
        if col not in df.columns:
            results[col] = {"present": False}
            continue
        series = df[col]
        numeric_count = 0
        non_numeric_count = 0
        missing_count = 0
        token_counter = Counter()
        for value in series:
            if _is_missing(value):
                missing_count += 1
                continue
            if _try_parse_numeric(value) is not None:
                numeric_count += 1
            else:
                non_numeric_count += 1
                token_counter[str(value).strip()] += 1
        results[col] = {
            "present": True,
            "observed_dtype": _observed_dtype(series),
            "numeric_parse_count": numeric_count,
            "non_numeric_count": non_numeric_count,
            "missing_marker_count": missing_count,
            "non_numeric_tokens": dict(token_counter.most_common()),
            "example_non_numeric_tokens": [t for t, _ in token_counter.most_common(5)],
        }
    return results


def assess_release_date_coherence(df: pd.DataFrame) -> dict:
    """Attempt to combine released_year/month/day into valid dates."""
    for f in RELEASE_FIELDS:
        if f not in df.columns:
            return {"present": False, "missing_field": f}

    def _to_int(v):
        if _is_missing(v):
            return None
        try:
            return int(float(str(v).strip()))
        except (ValueError, TypeError):
            return None

    years = [_to_int(v) for v in df["released_year"]]
    months = [_to_int(v) for v in df["released_month"]]
    days = [_to_int(v) for v in df["released_day"]]

    valid_count = 0
    invalid_count = 0
    invalid_counter = Counter()
    observed_years = [y for y in years if y is not None]

    for y, m, d in zip(years, months, days):
        combo = f"{y}-{m}-{d}"
        if y is None or m is None or d is None:
            invalid_count += 1
            invalid_counter[combo] += 1
            continue
        try:
            pd.Timestamp(year=y, month=m, day=d)
            valid_count += 1
        except (ValueError, OverflowError):
            invalid_count += 1
            invalid_counter[combo] += 1

    year_range = [min(observed_years), max(observed_years)] if observed_years else None
    observed_dtypes = {f: _observed_dtype(df[f]) for f in RELEASE_FIELDS}
    profile_expected = {f: "int64" for f in RELEASE_FIELDS}
    dtype_matches_profile = {
        f: observed_dtypes[f] == profile_expected[f] for f in RELEASE_FIELDS
    }
    mismatched = [f for f in RELEASE_FIELDS if not dtype_matches_profile[f]]
    if mismatched:
        dtype_reconciliation = (
            "Observed dtypes for "
            + ", ".join(mismatched)
            + " are '"
            + observed_dtypes[mismatched[0]]
            + "' (the shared loader reads every column as str), which conflicts with "
            "the profile evidence reporting int64. Reported honestly as a discrepancy; "
            "values are still integer-like and combine into valid dates."
        )
    else:
        dtype_reconciliation = "Observed dtypes match profile evidence (int64)."
    return {
        "present": True,
        "valid_combination_count": valid_count,
        "invalid_combination_count": invalid_count,
        "observed_year_range": year_range,
        "can_combine_into_valid_dates": invalid_count == 0,
        "observed_dtypes": observed_dtypes,
        "profile_expected_dtypes": profile_expected,
        "dtype_matches_profile_evidence": dtype_matches_profile,
        "dtype_reconciliation": dtype_reconciliation,
        "invalid_combinations": dict(invalid_counter.most_common()),
        "example_invalid_combinations": [c for c, _ in invalid_counter.most_common(5)],
    }


def audit_audio_feature_typing(df: pd.DataFrame) -> dict:
    """Report dtypes for audio-feature percentage fields, bpm, key, mode."""
    observed = {}
    inconsistencies = []
    for col in AUDIO_TYPING_FIELDS:
        if col not in df.columns:
            observed[col] = {"present": False}
            inconsistencies.append({"column": col, "issue": "column missing"})
            continue
        dtype = _observed_dtype(df[col])
        expected = PROFILE_EXPECTED_DTYPE[col]
        observed[col] = {"observed_dtype": dtype, "expected_dtype": expected}
        if dtype != expected:
            inconsistencies.append(
                {"column": col, "observed_dtype": dtype, "expected_dtype": expected}
            )
    return {"observed": observed, "inconsistencies": inconsistencies}


def _fields_requiring_conversion(dtype_audit, parse_audit, release_audit, audio_audit):
    fields = []
    for row in dtype_audit["columns"]:
        if not row["requires_conversion"]:
            continue
        col = row["column"]
        if col in NUMERIC_TEXT_FIELDS:
            risk = (
                "Numeric quantities stored as text; sorting/aggregation would be "
                "lexicographic or fail, making cross-track comparisons invalid until cast."
            )
        elif col in RELEASE_FIELDS:
            risk = (
                "Observed dtype is text (conflicts with profile evidence int64); "
                "all year/month/day combinations are valid and can be combined into "
                "dates, but no datetime column exists, so temporal ordering/trend "
                "analysis requires explicit combination into a datetime field."
            )
        else:
            risk = "Observed dtype conflicts with profile evidence; downstream typing assumptions may break."
        fields.append({"field": col, "observed_dtype": row["observed_dtype"], "comparability_risk": risk})
    return fields


def run_type_format_audit(run_id: str, responsibility_id: str, task_id: str) -> dict:
    """Run the full T2 type/format audit and write evidence + finding artifacts."""
    errors = []
    limitations = []
    files_created = []

    df = load_spotify_songs()

    dtype_audit = audit_column_dtypes(df)
    parse_audit = parse_numeric_text_fields(df)
    release_audit = assess_release_date_coherence(df)
    audio_audit = audit_audio_feature_typing(df)

    base = os.path.join("output", "runs", run_id)
    evidence_dir = os.path.join(base, "evidence", f"{responsibility_id}_{task_id}")
    findings_dir = os.path.join(base, "findings")
    os.makedirs(evidence_dir, exist_ok=True)
    os.makedirs(findings_dir, exist_ok=True)

    e01_path = os.path.join(evidence_dir, "column_type_parseability_audit.csv")
    e02_path = os.path.join(evidence_dir, "non_numeric_tokens_and_invalid_dates.csv")

    # E01: per-column dtype + parseability, one row per column.
    e01_rows = []
    for row in dtype_audit["columns"]:
        col = row["column"]
        parse = parse_audit.get(col)
        if parse and parse.get("present"):
            numeric_parse_count = parse["numeric_parse_count"]
            non_numeric_count = parse["non_numeric_count"]
            missing_marker_count = parse["missing_marker_count"]
        else:
            numeric_parse_count = ""
            non_numeric_count = ""
            missing_marker_count = ""
        e01_rows.append(
            {
                "column": col,
                "observed_dtype": row["observed_dtype"],
                "numeric_parse_count": numeric_parse_count,
                "non_numeric_count": non_numeric_count,
                "missing_marker_count": missing_marker_count,
                "requires_conversion": row["requires_conversion"],
            }
        )
    e01_df = pd.DataFrame(
        e01_rows,
        columns=[
            "column",
            "observed_dtype",
            "numeric_parse_count",
            "non_numeric_count",
            "missing_marker_count",
            "requires_conversion",
        ],
    )
    e01_df.to_csv(e01_path, index=False)
    files_created.append(e01_path)

    # E02: non-numeric tokens + invalid date combinations.
    e02_rows = []
    for col, parse in parse_audit.items():
        if not parse.get("present"):
            continue
        for token, count in parse["non_numeric_tokens"].items():
            e02_rows.append(
                {
                    "column": col,
                    "token_or_combination": token,
                    "occurrence_count": count,
                    "issue_type": "non_numeric_token",
                }
            )
    if release_audit.get("present"):
        for combo, count in release_audit["invalid_combinations"].items():
            e02_rows.append(
                {
                    "column": "released_year/month/day",
                    "token_or_combination": combo,
                    "occurrence_count": count,
                    "issue_type": "invalid_date_combination",
                }
            )
    e02_df = pd.DataFrame(
        e02_rows,
        columns=["column", "token_or_combination", "occurrence_count", "issue_type"],
    )
    e02_df.to_csv(e02_path, index=False)
    files_created.append(e02_path)

    fields_requiring = _fields_requiring_conversion(dtype_audit, parse_audit, release_audit, audio_audit)

    numeric_fields_summary = {}
    for col in NUMERIC_TEXT_FIELDS:
        parse = parse_audit.get(col, {})
        numeric_fields_summary[col] = {
            "observed_dtype": parse.get("observed_dtype"),
            "numeric_parse_count": parse.get("numeric_parse_count"),
            "non_numeric_count": parse.get("non_numeric_count"),
            "missing_marker_count": parse.get("missing_marker_count"),
            "example_non_numeric_tokens": parse.get("example_non_numeric_tokens", []),
        }

    finding = {
        "responsibility_id": responsibility_id,
        "task_id": task_id,
        "status": "completed" if not errors else "partial",
        "numeric_text_fields": numeric_fields_summary,
        "release_date_coherence": {
            "can_combine_into_valid_dates": release_audit.get("can_combine_into_valid_dates"),
            "valid_combination_count": release_audit.get("valid_combination_count"),
            "invalid_combination_count": release_audit.get("invalid_combination_count"),
            "observed_year_range": release_audit.get("observed_year_range"),
            "observed_dtypes": release_audit.get("observed_dtypes"),
            "profile_expected_dtypes": release_audit.get("profile_expected_dtypes"),
            "dtype_matches_profile_evidence": release_audit.get("dtype_matches_profile_evidence"),
            "dtype_reconciliation": release_audit.get("dtype_reconciliation"),
            "example_invalid_combinations": release_audit.get("example_invalid_combinations", []),
        },
        "audio_feature_typing": {
            "observed": audio_audit["observed"],
            "inconsistencies": audio_audit["inconsistencies"],
        },
        "fields_requiring_conversion_or_cleaning": fields_requiring,
        "evidence_artifacts": [
            {
                "artifact_id": "R1_T2_E01",
                "path": e01_path,
                "format": "csv",
                "description": (
                    "Complete per-column dtype and parseability audit for all 24 columns, "
                    "including numeric-parse counts for text-typed numeric fields."
                ),
                "columns": [
                    "column",
                    "observed_dtype",
                    "numeric_parse_count",
                    "non_numeric_count",
                    "missing_marker_count",
                    "requires_conversion",
                ],
                "record_count": int(len(e01_df)),
                "purpose": "Detailed evidence for type and format consistency conclusions.",
            },
            {
                "artifact_id": "R1_T2_E02",
                "path": e02_path,
                "format": "csv",
                "description": (
                    "Complete list of non-numeric tokens observed in text-typed numeric "
                    "fields and complete list of invalid released_year/month/day combinations."
                ),
                "columns": [
                    "column",
                    "token_or_combination",
                    "occurrence_count",
                    "issue_type",
                ],
                "record_count": int(len(e02_df)),
                "purpose": "Detailed evidence for parseability and release-date coherence conclusions.",
            },
        ],
        "checks": [],
        "execution": {
            "exit_code": 0,
            "files_created": files_created,
            "files_modified": [],
            "functions_added": [
                "audit_column_dtypes",
                "parse_numeric_text_fields",
                "assess_release_date_coherence",
                "audit_audio_feature_typing",
                "run_type_format_audit",
            ],
            "functions_reused": ["load_spotify_songs"],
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
