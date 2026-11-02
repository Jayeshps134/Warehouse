"""R2 T2: release-timing and artist-participation descriptive summaries.

Loads the raw Spotify songs dataset via the responsibility-local loader and
produces descriptive (non-inferential) summaries of released_year,
released_month, released_day, and artist_count, plus artist-level song
frequency and artist-count-by-release-timing comparisons.

Outputs (side effects):
- output/runs/<run_id>/findings/<responsibility_id>_<task_id>.json
- output/runs/<run_id>/evidence/<responsibility_id>_<task_id>/release_timing_distribution_table.csv
- output/runs/<run_id>/evidence/<responsibility_id>_<task_id>/artist_song_frequency.csv
- output/runs/<run_id>/evidence/<responsibility_id>_<task_id>/artist_count_by_release_timing.csv
- output/runs/<run_id>/evidence/<responsibility_id>_<task_id>/release_year_distribution.png
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pandas as pd

from src.responsibilities.descriptive_distribution_analysis.data_loader import (
    load_raw_songs,
)

ARTIST_COL = "artist(s)_name"
ARTIST_COUNT_COL = "artist_count"
YEAR_COL = "released_year"
MONTH_COL = "released_month"
DAY_COL = "released_day"
ARTIST_DELIMITER = ","
SMALL_N_THRESHOLD = 5

DIST_FIELDS = (YEAR_COL, MONTH_COL, DAY_COL, ARTIST_COUNT_COL)


def _numeric(series: pd.Series) -> pd.Series:
    """Exploratory numeric coercion of a string-typed field (commas stripped)."""
    return pd.to_numeric(
        series.astype("object").where(series.notna(), None).map(
            lambda v: None if v is None else str(v).strip().replace(",", "")
        ),
        errors="coerce",
    )


def _distribution_stats(series: pd.Series) -> dict[str, Any]:
    """Compute count/missing/min/q1/median/q3/mean/max/std for a numeric series."""
    numeric = _numeric(series)
    valid = numeric.dropna()
    count = int(valid.shape[0])
    missing = int(numeric.isna().sum())

    def _r(value: float) -> float | None:
        if value is None or value != value:  # NaN
            return None
        return round(float(value), 6)

    if count == 0:
        return {
            "count": 0,
            "missing": missing,
            "min": None,
            "q1": None,
            "median": None,
            "q3": None,
            "mean": None,
            "max": None,
            "std": None,
        }
    return {
        "count": count,
        "missing": missing,
        "min": _r(valid.min()),
        "q1": _r(valid.quantile(0.25)),
        "median": _r(valid.median()),
        "q3": _r(valid.quantile(0.75)),
        "mean": _r(valid.mean()),
        "max": _r(valid.max()),
        "std": _r(valid.std(ddof=1)) if count > 1 else None,
    }


def summarize_release_timing(df: pd.DataFrame) -> dict[str, Any]:
    """Distribution stats for released_year/month/day plus per-year and per-month counts."""
    stats: dict[str, Any] = {}
    for field in (YEAR_COL, MONTH_COL, DAY_COL):
        stats[field] = _distribution_stats(df[field])

    year_numeric = _numeric(df[YEAR_COL]).dropna().astype(int)
    year_counts = year_numeric.value_counts().sort_index()
    year_freq = [
        {"released_year": int(y), "song_count": int(c)}
        for y, c in year_counts.items()
    ]

    month_numeric = _numeric(df[MONTH_COL]).dropna().astype(int)
    month_counts = month_numeric.value_counts().sort_index()
    month_freq = [
        {"released_month": int(m), "song_count": int(c)}
        for m, c in month_counts.items()
    ]

    # Concentration / sparse periods.
    if len(year_counts) > 0:
        top_year = int(year_counts.idxmax())
        top_year_count = int(year_counts.max())
        sparse_years = [int(y) for y, c in year_counts.items() if c <= 2]
        year_range = [int(year_counts.index.min()), int(year_counts.index.max())]
    else:
        top_year = None
        top_year_count = 0
        sparse_years = []
        year_range = [None, None]

    if len(month_counts) > 0:
        top_month = int(month_counts.idxmax())
        top_month_count = int(month_counts.max())
    else:
        top_month = None
        top_month_count = 0

    return {
        "distributions": stats,
        "year_frequency": year_freq,
        "month_frequency": month_freq,
        "year_range": year_range,
        "most_common_year": {"year": top_year, "song_count": top_year_count},
        "most_common_month": {"month": top_month, "song_count": top_month_count},
        "sparse_years_le_2_songs": sparse_years,
    }


def summarize_artist_count(df: pd.DataFrame) -> dict[str, Any]:
    """Distribution stats for artist_count plus frequency per distinct value."""
    stats = _distribution_stats(df[ARTIST_COUNT_COL])
    numeric = _numeric(df[ARTIST_COUNT_COL]).dropna().astype(int)
    counts = numeric.value_counts().sort_index()
    freq = [
        {"artist_count": int(v), "song_count": int(c)} for v, c in counts.items()
    ]
    return {"distribution": stats, "value_frequency": freq}


def compute_artist_song_frequency(df: pd.DataFrame) -> dict[str, Any]:
    """Split artist(s)_name on comma, count songs per artist, return full table + distribution."""
    counter: dict[str, int] = {}
    missing_artist_rows = int(df[ARTIST_COL].isna().sum())
    for value in df[ARTIST_COL]:
        if value is None or (isinstance(value, float) and value != value):
            continue
        text = str(value)
        if text.strip() == "":
            continue
        for part in text.split(ARTIST_DELIMITER):
            name = part.strip()
            if name == "":
                continue
            counter[name] = counter.get(name, 0) + 1

    # Deterministic ordering: song_count desc, then artist asc.
    ordered = sorted(counter.items(), key=lambda kv: (-kv[1], kv[0]))
    full_table = [{"artist": a, "song_count": int(c)} for a, c in ordered]

    # Distribution of songs-per-artist.
    songs_per_artist_counts: dict[int, int] = {}
    for _, c in ordered:
        songs_per_artist_counts[c] = songs_per_artist_counts.get(c, 0) + 1
    songs_per_artist_distribution = [
        {"song_count": int(k), "artist_count": int(v)}
        for k, v in sorted(songs_per_artist_counts.items())
    ]

    top_artists = full_table[:10]
    return {
        "unique_artist_count": len(full_table),
        "missing_artist_rows": missing_artist_rows,
        "full_table": full_table,
        "songs_per_artist_distribution": songs_per_artist_distribution,
        "top_artists": top_artists,
    }


def compare_artist_count_by_release_timing(df: pd.DataFrame) -> dict[str, Any]:
    """Group by artist_count and release period (year, month); compute n and year stats."""
    work = pd.DataFrame(
        {
            "artist_count": _numeric(df[ARTIST_COUNT_COL]),
            "released_year": _numeric(df[YEAR_COL]),
            "released_month": _numeric(df[MONTH_COL]),
        }
    )

    rows: list[dict[str, Any]] = []

    # By artist_count overall (release_period = 'all').
    sub_all = work.dropna(subset=["artist_count"])
    for ac, grp in sub_all.groupby("artist_count"):
        years = grp["released_year"].dropna()
        n = int(grp.shape[0])
        rows.append(
            {
                "artist_count": int(ac),
                "release_period": "all",
                "n": n,
                "median_release_year": round(float(years.median()), 6)
                if len(years) > 0
                else None,
                "mean_release_year": round(float(years.mean()), 6)
                if len(years) > 0
                else None,
                "insufficient_sample": n < SMALL_N_THRESHOLD,
            }
        )

    # By artist_count x released_year.
    sub_year = work.dropna(subset=["artist_count", "released_year"])
    for (ac, yr), grp in sub_year.groupby(["artist_count", "released_year"]):
        n = int(grp.shape[0])
        rows.append(
            {
                "artist_count": int(ac),
                "release_period": f"year={int(yr)}",
                "n": n,
                "median_release_year": round(float(grp["released_year"].median()), 6),
                "mean_release_year": round(float(grp["released_year"].mean()), 6),
                "insufficient_sample": n < SMALL_N_THRESHOLD,
            }
        )

    # By artist_count x released_month.
    sub_month = work.dropna(subset=["artist_count", "released_month"])
    for (ac, mo), grp in sub_month.groupby(["artist_count", "released_month"]):
        n = int(grp.shape[0])
        years = grp["released_year"].dropna()
        rows.append(
            {
                "artist_count": int(ac),
                "release_period": f"month={int(mo)}",
                "n": n,
                "median_release_year": round(float(years.median()), 6)
                if len(years) > 0
                else None,
                "mean_release_year": round(float(years.mean()), 6)
                if len(years) > 0
                else None,
                "insufficient_sample": n < SMALL_N_THRESHOLD,
            }
        )

    rows.sort(key=lambda r: (r["artist_count"], r["release_period"]))
    insufficient = [r for r in rows if r["insufficient_sample"]]
    return {
        "small_n_threshold": SMALL_N_THRESHOLD,
        "rows": rows,
        "insufficient_group_count": len(insufficient),
        "total_group_count": len(rows),
    }


def _write_distribution_table(df: pd.DataFrame, path: Path) -> None:
    records = []
    for field in DIST_FIELDS:
        stats = _distribution_stats(df[field])
        records.append({"field": field, **stats})
    table = pd.DataFrame(
        records,
        columns=[
            "field",
            "count",
            "missing",
            "min",
            "q1",
            "median",
            "q3",
            "mean",
            "max",
            "std",
        ],
    )
    table.to_csv(path, index=False)


def _write_year_histogram(df: pd.DataFrame, path: Path) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    years = _numeric(df[YEAR_COL]).dropna().astype(int)
    fig, ax = plt.subplots(figsize=(12, 6))
    if len(years) > 0:
        bins = range(int(years.min()), int(years.max()) + 2)
        ax.hist(years, bins=list(bins), edgecolor="black")
    ax.set_xlabel("released_year")
    ax.set_ylabel("song_count")
    ax.set_title("Distribution of released_year (full range)")
    fig.tight_layout()
    fig.savefig(path, dpi=100)
    plt.close(fig)


def _artifact_ref(
    artifact_id: str,
    path: Path,
    fmt: str,
    description: str,
    purpose: str,
    columns: list[str] | None = None,
    record_count: int | None = None,
) -> dict[str, Any]:
    ref: dict[str, Any] = {
        "artifact_id": artifact_id,
        "path": str(path),
        "format": fmt,
        "description": description,
        "purpose": purpose,
    }
    if columns is not None:
        ref["columns"] = columns
    if record_count is not None:
        ref["record_count"] = record_count
    return ref


def run_release_artist_summary(
    run_id: str,
    responsibility_id: str = "R2",
    task_id: str = "T2",
) -> dict[str, Any]:
    """Orchestrate T2 summaries, write finding JSON and four evidence artifacts."""
    errors: list[str] = []
    limitations: list[str] = [
        "Descriptive only; no inferential tests, model fitting, or causal claims.",
        "Numeric coercion of release fields treated as exploratory.",
        f"Artist-count-by-release-timing groups with n < {SMALL_N_THRESHOLD} are flagged as insufficient sample size.",
    ]
    checks: list[dict[str, Any]] = []

    df = load_raw_songs()

    release_timing = summarize_release_timing(df)
    artist_count_summary = summarize_artist_count(df)
    artist_freq = compute_artist_song_frequency(df)
    comparison = compare_artist_count_by_release_timing(df)

    base = Path("output") / "runs" / run_id
    findings_dir = base / "findings"
    evidence_dir = base / "evidence" / f"{responsibility_id}_{task_id}"
    findings_dir.mkdir(parents=True, exist_ok=True)
    evidence_dir.mkdir(parents=True, exist_ok=True)

    e01 = evidence_dir / "release_timing_distribution_table.csv"
    e02 = evidence_dir / "artist_song_frequency.csv"
    e03 = evidence_dir / "artist_count_by_release_timing.csv"
    e04 = evidence_dir / "release_year_distribution.png"

    evidence_artifacts: list[dict[str, Any]] = []

    try:
        _write_distribution_table(df, e01)
        evidence_artifacts.append(
            _artifact_ref(
                "R2_T2_E01",
                e01,
                "csv",
                "Full distribution summary for released_year, released_month, released_day, and artist_count.",
                "Supports release-timing and artist-count conclusions.",
                columns=[
                    "field",
                    "count",
                    "missing",
                    "min",
                    "q1",
                    "median",
                    "q3",
                    "mean",
                    "max",
                    "std",
                ],
                record_count=len(DIST_FIELDS),
            )
        )
    except Exception as exc:  # noqa: BLE001
        errors.append(f"E01 failed: {exc}")

    try:
        pd.DataFrame(
            artist_freq["full_table"], columns=["artist", "song_count"]
        ).to_csv(e02, index=False)
        evidence_artifacts.append(
            _artifact_ref(
                "R2_T2_E02",
                e02,
                "csv",
                "Complete artist-level song frequency table for all artists in artist(s)_name, sorted by song count descending.",
                "Supports artist concentration conclusions.",
                columns=["artist", "song_count"],
                record_count=artist_freq["unique_artist_count"],
            )
        )
    except Exception as exc:  # noqa: BLE001
        errors.append(f"E02 failed: {exc}")

    try:
        pd.DataFrame(
            comparison["rows"],
            columns=[
                "artist_count",
                "release_period",
                "n",
                "median_release_year",
                "mean_release_year",
                "insufficient_sample",
            ],
        ).to_csv(e03, index=False)
        evidence_artifacts.append(
            _artifact_ref(
                "R2_T2_E03",
                e03,
                "csv",
                "Descriptive comparison of artist-count groups by release timing (year and month) with group sample sizes.",
                "Supports artist-count-by-release-timing comparisons.",
                columns=[
                    "artist_count",
                    "release_period",
                    "n",
                    "median_release_year",
                    "mean_release_year",
                ],
                record_count=comparison["total_group_count"],
            )
        )
    except Exception as exc:  # noqa: BLE001
        errors.append(f"E03 failed: {exc}")

    try:
        _write_year_histogram(df, e04)
        evidence_artifacts.append(
            _artifact_ref(
                "R2_T2_E04",
                e04,
                "png",
                "Histogram of released_year across the full range showing concentration in recent years.",
                "Supports temporal concentration conclusions.",
            )
        )
    except Exception as exc:  # noqa: BLE001
        errors.append(f"E04 failed: {exc}")

    # Validation checks against actual data.
    year_stats = release_timing["distributions"][YEAR_COL]
    checks.append(
        {
            "name": "released_year_range_observed",
            "passed": year_stats["min"] is not None and year_stats["max"] is not None,
            "details": f"min={year_stats['min']}, max={year_stats['max']}",
        }
    )
    checks.append(
        {
            "name": "artist_count_max_observed",
            "passed": artist_count_summary["distribution"]["max"] is not None,
            "details": f"max={artist_count_summary['distribution']['max']}",
        }
    )
    checks.append(
        {
            "name": "unique_artist_count",
            "passed": artist_freq["unique_artist_count"] > 0,
            "details": f"unique_artists={artist_freq['unique_artist_count']}",
        }
    )

    # Discrepancy notes vs profile_evidence (report, do not force).
    discrepancies: list[str] = []
    if year_stats["min"] is not None and year_stats["min"] != 1930:
        discrepancies.append(
            f"released_year min observed {year_stats['min']} vs profile 1930"
        )
    if year_stats["max"] is not None and year_stats["max"] != 2023:
        discrepancies.append(
            f"released_year max observed {year_stats['max']} vs profile 2023"
        )
    if year_stats["mean"] is not None and abs(year_stats["mean"] - 2018.24) > 0.01:
        discrepancies.append(
            f"released_year mean observed {year_stats['mean']} vs profile 2018.24"
        )
    if year_stats["median"] is not None and year_stats["median"] != 2022:
        discrepancies.append(
            f"released_year median observed {year_stats['median']} vs profile 2022"
        )
    ac_stats = artist_count_summary["distribution"]
    if ac_stats["mean"] is not None and abs(ac_stats["mean"] - 1.56) > 0.01:
        discrepancies.append(
            f"artist_count mean observed {ac_stats['mean']} vs profile 1.56"
        )
    if ac_stats["median"] is not None and ac_stats["median"] != 1:
        discrepancies.append(
            f"artist_count median observed {ac_stats['median']} vs profile 1"
        )
    if ac_stats["max"] is not None and ac_stats["max"] != 8:
        discrepancies.append(
            f"artist_count max observed {ac_stats['max']} vs profile 8"
        )
    if artist_freq["unique_artist_count"] != 645:
        discrepancies.append(
            f"unique artists observed {artist_freq['unique_artist_count']} vs profile 645"
        )
    top_map = {a["artist"]: a["song_count"] for a in artist_freq["top_artists"]}
    for name, expected in (
        ("Taylor Swift", 34),
        ("The Weeknd", 22),
        ("Bad Bunny", 19),
        ("SZA", 19),
    ):
        observed = top_map.get(name)
        if observed is None:
            discrepancies.append(
                f"top artist {name} not in top-10 observed list (profile {expected})"
            )
        elif observed != expected:
            discrepancies.append(
                f"top artist {name} observed {observed} vs profile {expected}"
            )

    missing_totals = {
        YEAR_COL: release_timing["distributions"][YEAR_COL]["missing"],
        MONTH_COL: release_timing["distributions"][MONTH_COL]["missing"],
        DAY_COL: release_timing["distributions"][DAY_COL]["missing"],
        ARTIST_COUNT_COL: artist_count_summary["distribution"]["missing"],
        ARTIST_COL: artist_freq["missing_artist_rows"],
    }

    # Notable concentration / sparse periods (descriptive only).
    year_freq = release_timing["year_frequency"]
    total_year_songs = sum(r["song_count"] for r in year_freq)
    recent_years = [r for r in year_freq if r["released_year"] >= 2020]
    recent_share = (
        round(sum(r["song_count"] for r in recent_years) / total_year_songs, 6)
        if total_year_songs
        else None
    )
    concentration = {
        "most_common_year": release_timing["most_common_year"],
        "most_common_month": release_timing["most_common_month"],
        "share_songs_released_2020_or_later": recent_share,
        "sparse_years_le_2_songs": release_timing["sparse_years_le_2_songs"],
        "note": (
            "Release years are heavily concentrated in recent years; "
            "pre-2000 years are sparse. Descriptive only."
        ),
    }

    status = "completed" if not errors and len(evidence_artifacts) == 4 else "partial"

    finding: dict[str, Any] = {
        "responsibility_id": responsibility_id,
        "task_id": task_id,
        "run_id": run_id,
        "status": status,
        "row_count": int(df.shape[0]),
        "release_timing": release_timing,
        "artist_count": artist_count_summary,
        "artist_frequency": {
            "unique_artist_count": artist_freq["unique_artist_count"],
            "top_artists": artist_freq["top_artists"],
            "songs_per_artist_distribution": artist_freq[
                "songs_per_artist_distribution"
            ],
        },
        "artist_count_by_release_timing": {
            "small_n_threshold": comparison["small_n_threshold"],
            "total_group_count": comparison["total_group_count"],
            "insufficient_group_count": comparison["insufficient_group_count"],
            "insufficient_groups": [
                r for r in comparison["rows"] if r["insufficient_sample"]
            ],
            "all_groups": comparison["rows"],
        },
        "concentration_and_sparse_periods": concentration,
        "missing_value_totals": missing_totals,
        "discrepancies_vs_profile_evidence": discrepancies,
        "checks": checks,
        "limitations": limitations,
        "errors": errors,
        "evidence_artifacts": evidence_artifacts,
    }

    finding_path = findings_dir / f"{responsibility_id}_{task_id}.json"
    with finding_path.open("w", encoding="utf-8") as fh:
        json.dump(finding, fh, indent=2, default=str)

    return finding
