"""T3: platform-indicator association analysis for R3.

Quantifies pairwise rank-based associations among the seven platform
indicators (Spotify/Apple/Deezer playlists & charts, Shazam charts) and each
indicator's association with Spotify streams. Numeric-coded string fields are
coerced by the shared loader; conversion counts and missingness are tracked.

Side effects: writes two evidence CSVs under
output/runs/<run_id>/evidence/<responsibility_id>_<task_id>/ and a findings
JSON under output/runs/<run_id>/findings/<responsibility_id>_<task_id>.json.
All results are observational/descriptive; no causal claims are implied.
"""

from __future__ import annotations

import itertools
import json
import os
from typing import Any

import pandas as pd

from src.responsibilities.association_analysis.association_metrics import (
    bh_fdr_flags,
    pairwise_association,
)
from src.responsibilities.association_analysis.data_loader import (
    PLATFORM_INDICATOR_FIELDS,
    load_prepared_songs,
)

STREAMS_FIELD = "streams"

# Minimum pairwise-complete sample size to report an association.
MIN_N = 10


def _conversion_lookup(metadata: dict[str, Any]) -> dict[str, dict[str, Any]]:
    """Map field name -> conversion report dict from loader metadata."""
    out: dict[str, dict[str, Any]] = {}
    for rep in metadata.get("conversion_reports", []):
        field = rep.get("field")
        if field is not None:
            out[field] = rep
    return out


def _missing_note(
    a: str,
    b: str,
    df: pd.DataFrame,
    conv: dict[str, dict[str, Any]],
    n: int,
) -> str:
    """Describe how missing values were handled for a pair."""
    total = int(len(df))
    na_a = int(df[a].isna().sum()) if a in df.columns else total
    na_b = int(df[b].isna().sum()) if b in df.columns else total
    dropped = total - n
    parts = [
        f"pairwise-complete; dropped {dropped} of {total} rows with missing "
        f"values in either field"
    ]
    parts.append(f"{a}: {na_a} missing")
    parts.append(f"{b}: {na_b} missing")
    for f in (a, b):
        rep = conv.get(f)
        if rep and rep.get("converted_count"):
            parts.append(
                f"{f} converted from string: {rep.get('converted_count')} "
                f"values, {rep.get('failure_count', 0)} unparseable"
            )
    return "; ".join(parts)


def compute_cross_platform_associations(
    df: pd.DataFrame,
    metadata: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    """Pairwise rank-based associations among all seven platform indicators.

    Returns a list of row dicts with keys: indicator_a, indicator_b, method,
    effect_size, ci_low, ci_high, n, missing_note, p_value.
    """
    metadata = metadata or {}
    conv = _conversion_lookup(metadata)
    indicators = [f for f in PLATFORM_INDICATOR_FIELDS if f in df.columns]
    rows: list[dict[str, Any]] = []
    for a, b in itertools.combinations(indicators, 2):
        res = pairwise_association(df[a], df[b], feature_kind="continuous")
        n = int(res.get("n") or 0)
        note = _missing_note(a, b, df, conv, n)
        if n < MIN_N or res.get("effect_size") is None:
            note = "insufficient overlap (n<" + str(MIN_N) + "); " + note
        rows.append(
            {
                "indicator_a": a,
                "indicator_b": b,
                "method": res.get("method", "spearman"),
                "effect_size": res.get("effect_size"),
                "ci_low": res.get("ci_low"),
                "ci_high": res.get("ci_high"),
                "n": n,
                "missing_note": note,
                "p_value": res.get("p_value"),
            }
        )
    return rows


def compare_platform_indicators_vs_streams(
    df: pd.DataFrame,
    metadata: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Each platform indicator's association with Spotify streams.

    Returns dict with 'rows' (list of row dicts, indicator_b='streams') and
    'ranking' (indicators ordered by |effect_size| descending, with direction).
    """
    metadata = metadata or {}
    conv = _conversion_lookup(metadata)
    indicators = [f for f in PLATFORM_INDICATOR_FIELDS if f in df.columns]
    rows: list[dict[str, Any]] = []
    for ind in indicators:
        res = pairwise_association(df[ind], df[STREAMS_FIELD], feature_kind="continuous")
        n = int(res.get("n") or 0)
        note = _missing_note(ind, STREAMS_FIELD, df, conv, n)
        if n < MIN_N or res.get("effect_size") is None:
            note = "insufficient overlap (n<" + str(MIN_N) + "); " + note
        rows.append(
            {
                "indicator_a": ind,
                "indicator_b": STREAMS_FIELD,
                "method": res.get("method", "spearman"),
                "effect_size": res.get("effect_size"),
                "ci_low": res.get("ci_low"),
                "ci_high": res.get("ci_high"),
                "n": n,
                "missing_note": note,
                "p_value": res.get("p_value"),
                "pearson_effect_size": res.get("pearson_effect_size"),
                "pearson_ci_low": res.get("pearson_ci_low"),
                "pearson_ci_high": res.get("pearson_ci_high"),
            }
        )

    # FDR flags across the vs-streams hypotheses.
    flags = bh_fdr_flags([r.get("p_value") for r in rows])
    for r, flag in zip(rows, flags):
        r["fdr_significant"] = bool(flag)

    ranked = sorted(
        [r for r in rows if r.get("effect_size") is not None],
        key=lambda r: abs(r["effect_size"]),
        reverse=True,
    )
    ranking = [
        {
            "rank": i + 1,
            "indicator": r["indicator_a"],
            "effect_size": r["effect_size"],
            "direction": "positive" if r["effect_size"] >= 0 else "negative",
            "strength": (
                "strong" if abs(r["effect_size"]) >= 0.5
                else "moderate" if abs(r["effect_size"]) >= 0.3
                else "weak" if abs(r["effect_size"]) >= 0.1
                else "negligible"
            ),
            "ci_low": r["ci_low"],
            "ci_high": r["ci_high"],
            "n": r["n"],
            "fdr_significant": r["fdr_significant"],
        }
        for i, r in enumerate(ranked)
    ]
    return {"rows": rows, "ranking": ranking}


def _scale_summary(
    df: pd.DataFrame, metadata: dict[str, Any]
) -> list[dict[str, Any]]:
    """Per-indicator scale/coding summary from data + conversion metadata."""
    conv = _conversion_lookup(metadata)
    out: list[dict[str, Any]] = []
    for ind in PLATFORM_INDICATOR_FIELDS:
        if ind not in df.columns:
            out.append(
                {
                    "indicator": ind,
                    "min": None,
                    "max": None,
                    "unique_count": 0,
                    "converted_count": 0,
                    "missing_count": int(len(df)),
                }
            )
            continue
        col = df[ind]
        rep = conv.get(ind, {})
        out.append(
            {
                "indicator": ind,
                "min": None if col.dropna().empty else float(col.min()),
                "max": None if col.dropna().empty else float(col.max()),
                "unique_count": int(col.nunique(dropna=True)),
                "converted_count": int(rep.get("converted_count", 0)),
                "missing_count": int(col.isna().sum()),
            }
        )
    return out


def run_platform_indicator_associations(
    run_id: str,
    responsibility_id: str = "R3",
    task_id: str = "T3",
) -> dict[str, Any]:
    """Orchestrate T3: load data, compute associations, write artifacts."""
    df, metadata = load_prepared_songs()

    cross = compute_cross_platform_associations(df, metadata)
    vs_streams = compare_platform_indicators_vs_streams(df, metadata)
    scale = _scale_summary(df, metadata)

    evidence_dir = os.path.join(
        "output", "runs", run_id, "evidence", f"{responsibility_id}_{task_id}"
    )
    findings_dir = os.path.join("output", "runs", run_id, "findings")
    os.makedirs(evidence_dir, exist_ok=True)
    os.makedirs(findings_dir, exist_ok=True)

    assoc_path = os.path.join(evidence_dir, "platform_indicator_associations.csv")
    scale_path = os.path.join(evidence_dir, "platform_indicator_scale_summary.csv")
    findings_path = os.path.join(findings_dir, f"{responsibility_id}_{task_id}.json")

    assoc_cols = [
        "indicator_a", "indicator_b", "method", "effect_size",
        "ci_low", "ci_high", "n", "missing_note",
    ]
    assoc_rows = cross + vs_streams["rows"]
    assoc_df = pd.DataFrame(assoc_rows)
    for c in assoc_cols:
        if c not in assoc_df.columns:
            assoc_df[c] = None
    assoc_df = assoc_df[assoc_cols]
    assoc_df.to_csv(assoc_path, index=False)

    scale_cols = [
        "indicator", "min", "max", "unique_count", "converted_count",
        "missing_count",
    ]
    scale_df = pd.DataFrame(scale)
    for c in scale_cols:
        if c not in scale_df.columns:
            scale_df[c] = None
    scale_df = scale_df[scale_cols]
    scale_df.to_csv(scale_path, index=False)

    conv = _conversion_lookup(metadata)
    missingness = {
        ind: {
            "missing_count": int(df[ind].isna().sum()) if ind in df.columns else int(len(df)),
            "converted_count": int(conv.get(ind, {}).get("converted_count", 0)),
            "failure_count": int(conv.get(ind, {}).get("failure_count", 0)),
            "handling": "pairwise-complete deletion (rows with missing values in either field dropped per pair)",
        }
        for ind in PLATFORM_INDICATOR_FIELDS
    }

    top = vs_streams["ranking"][:3] if vs_streams["ranking"] else []
    finding = {
        "responsibility_id": responsibility_id,
        "task_id": task_id,
        "run_id": run_id,
        "status": "completed",
        "row_count": int(len(df)),
        "cross_platform_associations": cross,
        "platform_vs_streams": vs_streams["rows"],
        "streams_ranking": vs_streams["ranking"],
        "scale_coding_summary": scale,
        "missingness_handling": missingness,
        "key_conclusions": {
            "most_consistently_associated_with_streams": [r["indicator"] for r in top],
            "summary": (
                "Rank-based (Spearman) associations computed on pairwise-complete "
                "data. Indicators ranked by absolute effect size vs streams; "
                "direction and strength reported per indicator."
            ),
        },
        "limitations": [
            "Observational/descriptive associations only; no causal inference.",
            "Chart fields may encode rank/presence semantics, so rank-based measures are primary.",
            "Pairwise-complete deletion may bias estimates if missingness is non-random.",
            "Numeric-coded string fields were coerced; unparseable values become missing.",
        ],
        "evidence_artifacts": [
            {
                "artifact_id": "R3_T3_E01",
                "path": assoc_path,
                "format": "csv",
                "description": (
                    "Complete pairwise cross-platform indicator association "
                    "table and each platform indicator's association with "
                    "streams, including scale/coding and missingness notes."
                ),
                "columns": assoc_cols,
                "record_count": int(len(assoc_df)),
                "purpose": (
                    "Detailed supporting evidence for T3 cross-platform "
                    "association conclusions."
                ),
            },
            {
                "artifact_id": "R3_T3_E02",
                "path": scale_path,
                "format": "csv",
                "description": (
                    "Scale and coding summary for each platform indicator: "
                    "range, cardinality, string-to-numeric conversion counts, "
                    "and missing counts."
                ),
                "columns": scale_cols,
                "record_count": int(len(scale_df)),
                "purpose": (
                    "Supporting evidence for scale and coding caveats in T3."
                ),
            },
        ],
    }
    with open(findings_path, "w", encoding="utf-8") as fh:
        json.dump(finding, fh, indent=2, default=str)

    return finding
