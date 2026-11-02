"""R3 T2: release-timing and artist-participation associations with outcomes.

Quantifies how release timing (released_year, released_month, released_day)
and artist participation (artist_count) relate to streaming and platform
engagement outcomes (streams, in_spotify_playlists, in_spotify_charts,
in_apple_playlists, in_apple_charts, in_deezer_playlists, in_deezer_charts,
in_shazam_charts).

Methods:
- Continuous rank-based (Spearman) associations of released_year and
  artist_count with each outcome, with approximate CI and n.
- Group comparisons (Kruskal-Wallis with epsilon-squared effect size) of each
  outcome across release-year cohorts, release months, release days, and
  artist-count groups.
- Benjamini-Hochberg FDR flagging across the many comparisons.

All results are observational associations only; no causal claims are made.

Outputs (side effects):
- output/runs/<run_id>/findings/<responsibility_id>_<task_id>.json
- output/runs/<run_id>/evidence/<responsibility_id>_<task_id>/release_artist_group_comparisons.csv
- output/runs/<run_id>/evidence/<responsibility_id>_<task_id>/release_year_cohort_distribution.png
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from src.responsibilities.association_analysis.association_metrics import (
    bh_fdr_flags,
    cliffs_delta,
    group_comparison,
    spearman_with_ci,
)
from src.responsibilities.association_analysis.data_loader import load_prepared_songs

OUTCOMES = (
    "streams",
    "in_spotify_playlists",
    "in_spotify_charts",
    "in_apple_playlists",
    "in_apple_charts",
    "in_deezer_playlists",
    "in_deezer_charts",
    "in_shazam_charts",
)

# Minimum group size below which a group is flagged as sparse.
SPARSE_THRESHOLD = 30


def _finite(value: Any) -> float | None:
    try:
        f = float(value)
    except (TypeError, ValueError):
        return None
    if not math.isfinite(f):
        return None
    return round(f, 6)


def define_release_year_cohorts(df: pd.DataFrame) -> dict[str, Any]:
    """Derive defensible released_year cohorts from the observed distribution.

    Scheme: decade-based bins anchored on the observed min/max year, with the
    final (most recent) decade split into a pre-2020 and 2020+ cohort because
    the distribution is heavily concentrated in recent years. Cohorts with
    zero observations are dropped. Returns cohort labels, boundaries, and
    per-cohort sample sizes.
    """
    years = pd.to_numeric(df["released_year"], errors="coerce").dropna()
    if years.empty:
        return {"scheme": "decade", "cohorts": [], "cohort_sizes": {},
                "distribution": {}}

    ymin = int(years.min())
    ymax = int(years.max())

    # Decade boundaries from the decade containing ymin up to 2020, then 2020+.
    start_decade = (ymin // 10) * 10
    boundaries: list[tuple[int, int, str]] = []
    d = start_decade
    while d < 2020:
        lo = d
        hi = d + 9
        boundaries.append((lo, hi, f"{lo}-{hi}"))
        d += 10
    # Final cohort: 2020 through observed max.
    boundaries.append((2020, max(ymax, 2020), f"2020-{max(ymax, 2020)}"))

    cohorts: list[dict[str, Any]] = []
    cohort_sizes: dict[str, int] = {}
    labels = pd.Series([None] * len(df), index=df.index, dtype=object)
    for lo, hi, label in boundaries:
        mask = (years >= lo) & (years <= hi)
        n = int(mask.sum())
        if n == 0:
            continue
        cohorts.append({"label": label, "lower": lo, "upper": hi, "n": n})
        cohort_sizes[label] = n
        labels.loc[mask.index[mask]] = label

    distribution = {
        "min": ymin,
        "max": ymax,
        "median": _finite(years.median()),
        "mean": _finite(years.mean()),
        "n": int(years.shape[0]),
    }
    return {
        "scheme": "decade-based with 2020+ split",
        "cohorts": cohorts,
        "cohort_sizes": cohort_sizes,
        "distribution": distribution,
        "labels": labels,
    }


def _group_comparison_rows(
    df: pd.DataFrame,
    grouping_variable: str,
    group_series: pd.Series,
    outcomes: tuple[str, ...],
) -> list[dict[str, Any]]:
    """Emit one row per (grouping_variable, group, outcome).

    For each outcome the overall Kruskal-Wallis epsilon-squared effect size and
    p-value are computed across all group levels (shared by every per-group row
    of that grouping_variable x outcome). Each row additionally reports the
    per-group sample size (n) and a per-group effect size: Cliff's delta of that
    group's outcome values versus all other groups combined (rank-biserial
    style, positive = group tends higher). This yields a complete per-group
    table while retaining the omnibus test statistics.
    """
    rows: list[dict[str, Any]] = []
    for outcome in outcomes:
        if outcome not in df.columns:
            continue
        res = group_comparison(group_series, df[outcome])
        pair = pd.DataFrame({"g": group_series, "o": df[outcome]}).dropna()
        if pair.empty:
            continue
        overall_effect = res.get("effect_size")
        overall_p = res.get("p_value")
        for level in sorted(pair["g"].unique(), key=lambda v: (str(type(v)), str(v))):
            in_group = pair.loc[pair["g"] == level, "o"].to_numpy(float)
            out_group = pair.loc[pair["g"] != level, "o"].to_numpy(float)
            if len(in_group) > 0 and len(out_group) > 0:
                delta = cliffs_delta(in_group, out_group)
            else:
                delta = None
            rows.append(
                {
                    "grouping_variable": grouping_variable,
                    "group": str(level),
                    "outcome": outcome,
                    "n": int(len(in_group)),
                    "effect_size": _finite(delta),
                    "p_value": overall_p,
                    "overall_effect_size": overall_effect,
                    "n_groups": res.get("n_groups"),
                }
            )
    return rows


def screen_release_timing_vs_outcomes(df: pd.DataFrame) -> dict[str, Any]:
    """Screen release-timing fields against all outcomes.

    Continuous Spearman of released_year vs each outcome, plus group
    comparisons across release-year cohorts, release months, and release days.
    """
    cohort_info = define_release_year_cohorts(df)
    cohort_labels = cohort_info["labels"]

    # Continuous released_year associations.
    year_continuous: list[dict[str, Any]] = []
    for outcome in OUTCOMES:
        if outcome not in df.columns:
            continue
        res = spearman_with_ci(df["released_year"], df[outcome])
        year_continuous.append(
            {
                "outcome": outcome,
                "effect_size": res.get("effect_size"),
                "ci_low": res.get("ci_low"),
                "ci_high": res.get("ci_high"),
                "n": res.get("n"),
                "p_value": res.get("p_value"),
            }
        )

    # Group comparisons.
    rows: list[dict[str, Any]] = []
    rows.extend(_group_comparison_rows(df, "released_year_cohort", cohort_labels, OUTCOMES))

    month_series = pd.to_numeric(df["released_month"], errors="coerce")
    rows.extend(_group_comparison_rows(df, "released_month", month_series, OUTCOMES))

    day_series = pd.to_numeric(df["released_day"], errors="coerce")
    rows.extend(_group_comparison_rows(df, "released_day", day_series, OUTCOMES))

    # Group sizes for months and days.
    month_sizes = {int(k): int(v) for k, v in month_series.value_counts().sort_index().items()}
    day_sizes = {int(k): int(v) for k, v in day_series.value_counts().sort_index().items()}
    sparse_months = [m for m, n in month_sizes.items() if n < SPARSE_THRESHOLD]
    sparse_days = [d for d, n in day_sizes.items() if n < SPARSE_THRESHOLD]

    return {
        "cohort_info": {k: v for k, v in cohort_info.items() if k != "labels"},
        "year_continuous": year_continuous,
        "group_rows": rows,
        "month_sizes": month_sizes,
        "day_sizes": day_sizes,
        "sparse_months": sparse_months,
        "sparse_days": sparse_days,
    }


def screen_artist_count_vs_outcomes(df: pd.DataFrame) -> dict[str, Any]:
    """Screen artist_count against all outcomes.

    Continuous Spearman of artist_count vs each outcome, plus group comparisons
    across artist-count levels and a solo-vs-multi-artist split.
    """
    artist_count = pd.to_numeric(df["artist_count"], errors="coerce")

    continuous: list[dict[str, Any]] = []
    for outcome in OUTCOMES:
        if outcome not in df.columns:
            continue
        res = spearman_with_ci(artist_count, df[outcome])
        continuous.append(
            {
                "outcome": outcome,
                "effect_size": res.get("effect_size"),
                "ci_low": res.get("ci_low"),
                "ci_high": res.get("ci_high"),
                "n": res.get("n"),
                "p_value": res.get("p_value"),
            }
        )

    rows: list[dict[str, Any]] = []
    rows.extend(_group_comparison_rows(df, "artist_count", artist_count, OUTCOMES))

    solo_multi = pd.Series(
        np.where(artist_count == 1, "solo", np.where(artist_count > 1, "multi", None)),
        index=df.index,
        dtype=object,
    )
    rows.extend(_group_comparison_rows(df, "artist_count_solo_multi", solo_multi, OUTCOMES))

    artist_sizes = {int(k): int(v) for k, v in artist_count.value_counts().sort_index().items()}
    sparse_levels = [a for a, n in artist_sizes.items() if n < SPARSE_THRESHOLD]

    return {
        "continuous": continuous,
        "group_rows": rows,
        "artist_sizes": artist_sizes,
        "sparse_levels": sparse_levels,
    }


def _summarize_group_comparisons(group_df: pd.DataFrame) -> list[dict[str, Any]]:
    """Compact per-(grouping_variable, outcome) summary of group comparisons.

    Each row reports the Kruskal-Wallis epsilon-squared effect size, p-value,
    total n, number of groups, and the BH-FDR significance flag for one
    grouping_variable x outcome combination. Exhaustive per-group detail lives
    in the R3_T2_E01 CSV.
    """
    if group_df.empty:
        return []
    summary: list[dict[str, Any]] = []
    for (gv, outcome), sub in group_df.groupby(
        ["grouping_variable", "outcome"], sort=True
    ):
        row = sub.iloc[0]
        summary.append(
            {
                "grouping_variable": gv,
                "outcome": outcome,
                "n": _finite(sub["n"].sum()),
                "n_groups": _finite(row.get("n_groups")),
                "effect_size": _finite(row.get("overall_effect_size")),
                "p_value": _finite(row.get("p_value")),
                "bh_fdr_significant": bool(row.get("bh_fdr_significant"))
                if "bh_fdr_significant" in sub.columns
                else None,
            }
        )
    return summary


def _write_cohort_plot(df: pd.DataFrame, cohort_info: dict[str, Any], path: Path) -> bool:
    """Write a released_year distribution histogram with cohort boundaries."""
    try:
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except Exception:
        return False

    years = pd.to_numeric(df["released_year"], errors="coerce").dropna()
    fig, ax = plt.subplots(figsize=(10, 5))
    ax.hist(years, bins=range(int(years.min()), int(years.max()) + 2), color="#4c72b0", edgecolor="white")
    for cohort in cohort_info.get("cohorts", []):
        lo = cohort["lower"]
        ax.axvline(lo, color="#c44e52", linestyle="--", linewidth=1)
        ax.text(lo, ax.get_ylim()[1] * 0.9, f"{cohort['label']}\nn={cohort['n']}",
                rotation=90, fontsize=7, va="top", ha="right")
    ax.set_xlabel("released_year")
    ax.set_ylabel("count")
    ax.set_title("released_year distribution with cohort boundaries")
    fig.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=100)
    plt.close(fig)
    return True


def run_release_artist_associations(
    run_id: str,
    responsibility_id: str = "R3",
    task_id: str = "T2",
) -> dict[str, Any]:
    """Orchestrate T2: screen release timing and artist count vs outcomes."""
    errors: list[str] = []
    limitations: list[str] = []

    df, conversion_metadata = load_prepared_songs()

    timing = screen_release_timing_vs_outcomes(df)
    artist = screen_artist_count_vs_outcomes(df)

    # Assemble group comparison table.
    all_rows = timing["group_rows"] + artist["group_rows"]
    group_df = pd.DataFrame(all_rows)
    if not group_df.empty:
        group_df = group_df.sort_values(
            ["grouping_variable", "outcome"], kind="stable"
        ).reset_index(drop=True)

    # BH-FDR across all group-comparison p-values.
    pvals = group_df["p_value"].tolist() if not group_df.empty else []
    flags = bh_fdr_flags(pvals)
    if not group_df.empty:
        group_df["bh_fdr_significant"] = flags

    # BH-FDR across continuous associations (year + artist_count).
    cont_pvals = [r["p_value"] for r in timing["year_continuous"]] + [
        r["p_value"] for r in artist["continuous"]
    ]
    cont_flags = bh_fdr_flags(cont_pvals)
    n_year = len(timing["year_continuous"])
    for i, r in enumerate(timing["year_continuous"]):
        r["bh_fdr_significant"] = cont_flags[i]
    for j, r in enumerate(artist["continuous"]):
        r["bh_fdr_significant"] = cont_flags[n_year + j]

    # Write evidence artifacts.
    base = Path("output") / "runs" / run_id
    evidence_dir = base / "evidence" / f"{responsibility_id}_{task_id}"
    findings_dir = base / "findings"
    evidence_dir.mkdir(parents=True, exist_ok=True)
    findings_dir.mkdir(parents=True, exist_ok=True)

    e01_path = evidence_dir / "release_artist_group_comparisons.csv"
    e02_path = evidence_dir / "release_year_cohort_distribution.png"

    e01_ok = False
    try:
        out_cols = ["grouping_variable", "group", "outcome", "n", "effect_size", "p_value"]
        extra_cols = [c for c in group_df.columns if c not in out_cols]
        group_df[out_cols + extra_cols].to_csv(e01_path, index=False)
        e01_ok = True
    except Exception as exc:  # pragma: no cover
        errors.append(f"E01 write failed: {exc}")

    e02_ok = False
    try:
        e02_ok = _write_cohort_plot(df, timing["cohort_info"], e02_path)
        if not e02_ok:
            errors.append("E02 plot failed: matplotlib unavailable")
    except Exception as exc:  # pragma: no cover
        errors.append(f"E02 write failed: {exc}")

    # Determine relationship character.
    def _max_abs(rows: list[dict[str, Any]]) -> float:
        vals = [abs(r["effect_size"]) for r in rows if r.get("effect_size") is not None]
        return max(vals) if vals else 0.0

    year_max = _max_abs(timing["year_continuous"])
    artist_max = _max_abs(artist["continuous"])
    year_sig = any(r.get("bh_fdr_significant") for r in timing["year_continuous"])
    artist_sig = any(r.get("bh_fdr_significant") for r in artist["continuous"])

    def _characterize(max_abs: float, sig: bool) -> str:
        if max_abs < 0.1:
            return "weak"
        if sig:
            return "monotonic" if max_abs >= 0.2 else "weak-to-moderate"
        return "weak"

    limitations.append(
        "released_year is heavily concentrated in recent years; older cohorts are small."
    )
    if timing["sparse_months"]:
        limitations.append(f"Sparse release months (n<{SPARSE_THRESHOLD}): {timing['sparse_months']}")
    if timing["sparse_days"]:
        limitations.append(f"Sparse release days (n<{SPARSE_THRESHOLD}): {timing['sparse_days']}")
    if artist["sparse_levels"]:
        limitations.append(f"Sparse artist-count levels (n<{SPARSE_THRESHOLD}): {artist['sparse_levels']}")
    limitations.append("Observational associations only; no causal inference is implied.")

    status = "completed" if (e01_ok and e02_ok and not errors) else "partial"

    finding: dict[str, Any] = {
        "responsibility_id": responsibility_id,
        "task_id": task_id,
        "run_id": run_id,
        "status": status,
        "release_year_cohorts": timing["cohort_info"],
        "released_year_distribution": timing["cohort_info"].get("distribution"),
        "sample_sizes": {
            "cohort": timing["cohort_info"].get("cohort_sizes"),
            "month": timing["month_sizes"],
            "day": timing["day_sizes"],
            "artist_count": artist["artist_sizes"],
        },
        "release_year_continuous_associations": timing["year_continuous"],
        "artist_count_continuous_associations": artist["continuous"],
        "group_comparisons": _summarize_group_comparisons(group_df),
        "group_comparison_summary": {
            "n_rows": int(len(group_df)),
            "n_significant_bh_fdr": int(group_df["bh_fdr_significant"].sum())
            if (not group_df.empty and "bh_fdr_significant" in group_df.columns)
            else 0,
            "grouping_variables": sorted(group_df["grouping_variable"].unique().tolist())
            if not group_df.empty
            else [],
            "note": (
                "Each row is a Kruskal-Wallis group comparison (effect_size = "
                "epsilon-squared) of the outcome across the grouping variable's "
                "levels; bh_fdr_significant flags Benjamini-Hochberg FDR across all "
                "group comparisons. Exhaustive table in R3_T2_E01 CSV."
            ),
        },
        "relationship_character": {
            "released_year": _characterize(year_max, year_sig),
            "artist_count": _characterize(artist_max, artist_sig),
            "released_year_max_abs_effect": _finite(year_max),
            "artist_count_max_abs_effect": _finite(artist_max),
        },
        "multiple_comparison_handling": {
            "method": "Benjamini-Hochberg FDR (alpha=0.05)",
            "n_group_comparisons": int(len(group_df)),
            "n_continuous_comparisons": int(len(cont_pvals)),
        },
        "conversion_metadata": {
            "row_count": conversion_metadata.get("row_count"),
            "total_failures": conversion_metadata.get("total_failures"),
            "per_field": {
                r.get("field"): {
                    "converted_count": r.get("converted_count"),
                    "failure_count": r.get("failure_count"),
                    "missing_count": r.get("missing_count"),
                }
                for r in conversion_metadata.get("conversion_reports", [])
            },
        },
        "evidence_artifacts": [
            {
                "artifact_id": f"{responsibility_id}_{task_id}_E01",
                "path": str(e01_path),
                "format": "csv",
                "description": (
                    "Complete release-timing and artist-count group comparison "
                    "table covering release-year cohorts, release months, release "
                    "days, and artist-count groups against streams and platform outcomes."
                ),
                "columns": [
                    "grouping_variable", "group", "outcome", "n",
                    "effect_size", "p_value",
                ],
                "record_count": int(len(group_df)) if e01_ok else 0,
                "purpose": "Detailed supporting evidence for T2 group-comparison conclusions.",
                "exists": bool(e01_ok),
            },
            {
                "artifact_id": f"{responsibility_id}_{task_id}_E02",
                "path": str(e02_path),
                "format": "png",
                "description": (
                    "Distribution plot of released_year with cohort boundaries "
                    "overlaid to document cohort definitions and sample sizes."
                ),
                "columns": [],
                "record_count": None,
                "purpose": "Visual evidence supporting cohort definition and limitation reporting in T2.",
                "exists": bool(e02_ok),
            },
        ],
        "limitations": limitations,
        "caveats": "All results are observational associations; no causal claims are made.",
        "errors": errors,
    }

    finding_path = findings_dir / f"{responsibility_id}_{task_id}.json"
    with open(finding_path, "w", encoding="utf-8") as fh:
        json.dump(finding, fh, indent=2, default=str)

    return finding
