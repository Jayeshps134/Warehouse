"""R2 T3: audio-feature distribution and co-occurrence descriptive summaries.

Loads the raw Spotify songs dataset via the responsibility-local loader and
produces descriptive (non-inferential) summaries of the audio features bpm,
key, mode, danceability_%, valence_%, energy_%, acousticness_%,
instrumentalness_%, liveness_%, and speechiness_%.

Outputs (side effects):
- output/runs/<run_id>/findings/<responsibility_id>_<task_id>.json
- output/runs/<run_id>/evidence/<responsibility_id>_<task_id>/audio_feature_marginal_table.csv
- output/runs/<run_id>/evidence/<responsibility_id>_<task_id>/key_mode_frequencies.csv
- output/runs/<run_id>/evidence/<responsibility_id>_<task_id>/audio_feature_correlation_matrix.csv
- output/runs/<run_id>/evidence/<responsibility_id>_<task_id>/audio_feature_correlation_heatmap.png
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pandas as pd

from src.responsibilities.descriptive_distribution_analysis.data_loader import (
    coerce_numeric_with_tracking,
    load_raw_songs,
)

BPM_COL = "bpm"
KEY_COL = "key"
MODE_COL = "mode"
DANCEABILITY_COL = "danceability_%"
VALENCE_COL = "valence_%"
ENERGY_COL = "energy_%"
ACOUSTICNESS_COL = "acousticness_%"
INSTRUMENTALNESS_COL = "instrumentalness_%"
LIVENESS_COL = "liveness_%"
SPEECHINESS_COL = "speechiness_%"

NUMERIC_FEATURES = (
    BPM_COL,
    DANCEABILITY_COL,
    VALENCE_COL,
    ENERGY_COL,
    ACOUSTICNESS_COL,
    INSTRUMENTALNESS_COL,
    LIVENESS_COL,
    SPEECHINESS_COL,
)

# Profile-evidence expectations (verify, do not force).
PROFILE_KEY_MISSING = 95
PROFILE_KEY_MISSING_SHARE = 0.0997
PROFILE_MODE_MAJOR = 550
PROFILE_MODE_MINOR = 403


def _coerce_feature(df: pd.DataFrame, field: str) -> tuple[pd.Series, dict[str, Any]]:
    """Coerce a feature column to numeric, tracking failures via the shared helper."""
    if field not in df.columns:
        return pd.Series([float("nan")] * len(df), index=df.index), {
            "field": field,
            "total_rows": int(len(df)),
            "converted_count": 0,
            "failure_count": 0,
            "missing_count": int(len(df)),
            "example_failures": "",
            "note": "field not present in dataset",
        }
    return coerce_numeric_with_tracking(df[field], field)


def _stats_from_numeric(numeric: pd.Series) -> dict[str, Any]:
    """Compute count/missing/min/q1/median/q3/mean/max/std for a numeric series."""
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


def summarize_audio_feature_marginals(df: pd.DataFrame) -> dict[str, Any]:
    """Marginal distribution stats for the eight numeric audio features.

    Returns a dict with ``features`` (per-feature stats), ``coercion_reports``
    (per-field coercion tracking), and ``coerced`` (the in-memory numeric
    DataFrame used downstream; never persisted).
    """
    features: dict[str, Any] = {}
    reports: list[dict[str, Any]] = []
    coerced_cols: dict[str, pd.Series] = {}
    for field in NUMERIC_FEATURES:
        numeric, report = _coerce_feature(df, field)
        coerced_cols[field] = numeric
        features[field] = _stats_from_numeric(numeric)
        reports.append(report)
    coerced = pd.DataFrame(coerced_cols, index=df.index)
    return {
        "features": features,
        "coercion_reports": reports,
        "coerced": coerced,
    }


def summarize_key_mode_frequencies(df: pd.DataFrame) -> dict[str, Any]:
    """Category counts and shares for key (with explicit missing) and mode."""
    total_rows = int(len(df))

    # Key: treat missing/blank as an explicit 'missing' category.
    key_counts: dict[str, int] = {}
    if KEY_COL in df.columns:
        for value in df[KEY_COL]:
            if value is None or (isinstance(value, float) and value != value):
                cat = "missing"
            else:
                text = str(value).strip()
                cat = "missing" if text == "" else text
            key_counts[cat] = key_counts.get(cat, 0) + 1
    else:
        key_counts["missing"] = total_rows

    # Deterministic ordering: numeric-like keys ascending, then 'missing' last.
    def _key_sort(item: tuple[str, int]) -> tuple[int, float, str]:
        cat = item[0]
        if cat == "missing":
            return (1, 0.0, cat)
        try:
            return (0, float(cat), cat)
        except ValueError:
            return (0, float("inf"), cat)

    key_rows = [
        {
            "field": KEY_COL,
            "category": cat,
            "count": int(cnt),
            "share": round(cnt / total_rows, 6) if total_rows else None,
        }
        for cat, cnt in sorted(key_counts.items(), key=_key_sort)
    ]

    # Mode: Major/Minor categories.
    mode_counts: dict[str, int] = {}
    if MODE_COL in df.columns:
        for value in df[MODE_COL]:
            if value is None or (isinstance(value, float) and value != value):
                cat = "missing"
            else:
                text = str(value).strip()
                cat = "missing" if text == "" else text
            mode_counts[cat] = mode_counts.get(cat, 0) + 1
    else:
        mode_counts["missing"] = total_rows

    mode_order = {"Major": 0, "Minor": 1, "missing": 2}
    mode_rows = [
        {
            "field": MODE_COL,
            "category": cat,
            "count": int(cnt),
            "share": round(cnt / total_rows, 6) if total_rows else None,
        }
        for cat, cnt in sorted(
            mode_counts.items(), key=lambda kv: (mode_order.get(kv[0], 3), kv[0])
        )
    ]

    key_missing = int(key_counts.get("missing", 0))
    key_missing_share = round(key_missing / total_rows, 6) if total_rows else None

    return {
        "total_rows": total_rows,
        "key": {
            "counts": {k: int(v) for k, v in key_counts.items()},
            "rows": key_rows,
            "missing_count": key_missing,
            "missing_share": key_missing_share,
        },
        "mode": {
            "counts": {k: int(v) for k, v in mode_counts.items()},
            "rows": mode_rows,
        },
    }


def compute_audio_feature_cooccurrence(
    coerced: pd.DataFrame,
) -> dict[str, Any]:
    """Pairwise Pearson and Spearman correlations across the eight audio features.

    Uses pairwise-complete observations. Returns both matrices, pairwise n, and
    the strongest positive/negative pairs for each coefficient.
    """
    features = list(NUMERIC_FEATURES)
    pearson = coerced[features].corr(method="pearson", min_periods=2)
    spearman = coerced[features].corr(method="spearman", min_periods=2)

    # Pairwise n (non-null co-observations).
    notna = coerced[features].notna().astype(int)
    pair_n = notna.T.dot(notna)

    def _r(value: float) -> float | None:
        if value is None or value != value:
            return None
        return round(float(value), 6)

    # Long-format rows: one row per ordered (feature, other_feature) pair.
    rows: list[dict[str, Any]] = []
    for f in features:
        for g in features:
            rows.append(
                {
                    "feature": f,
                    "other_feature": g,
                    "pearson": _r(pearson.loc[f, g]),
                    "spearman": _r(spearman.loc[f, g]),
                    "pair_n": int(pair_n.loc[f, g]),
                }
            )

    # Strongest pairs (unordered, off-diagonal).
    def _strongest(matrix: pd.DataFrame, positive: bool) -> dict[str, Any] | None:
        best: dict[str, Any] | None = None
        for i, f in enumerate(features):
            for g in features[i + 1 :]:
                val = matrix.loc[f, g]
                if val is None or val != val:
                    continue
                if best is None:
                    best = {"feature_a": f, "feature_b": g, "coefficient": _r(val),
                            "pair_n": int(pair_n.loc[f, g])}
                    continue
                cur = best["coefficient"]
                if positive and val > cur:
                    best = {"feature_a": f, "feature_b": g, "coefficient": _r(val),
                            "pair_n": int(pair_n.loc[f, g])}
                if not positive and val < cur:
                    best = {"feature_a": f, "feature_b": g, "coefficient": _r(val),
                            "pair_n": int(pair_n.loc[f, g])}
        return best

    return {
        "features": features,
        "pearson_matrix": pearson,
        "spearman_matrix": spearman,
        "pair_n": pair_n,
        "rows": rows,
        "strongest_positive_pearson": _strongest(pearson, True),
        "strongest_negative_pearson": _strongest(pearson, False),
        "strongest_positive_spearman": _strongest(spearman, True),
        "strongest_negative_spearman": _strongest(spearman, False),
        "layout": (
            "Long format: one row per ordered (feature, other_feature) pair; "
            "columns feature, other_feature, pearson, spearman, pair_n. "
            "Diagonal entries are self-correlations (1.0)."
        ),
    }


def flag_common_feature_ranges(coerced: pd.DataFrame) -> dict[str, Any]:
    """Descriptive range/profile flags and simple co-occurrence profiles."""
    total = int(len(coerced))

    def _share(count: int) -> float | None:
        return round(count / total, 6) if total else None

    def _flag(name: str, mask: pd.Series, description: str) -> dict[str, Any]:
        count = int(mask.fillna(False).sum())
        return {
            "name": name,
            "description": description,
            "count": count,
            "share": _share(count),
        }

    bpm = coerced[BPM_COL]
    dance = coerced[DANCEABILITY_COL]
    energy = coerced[ENERGY_COL]
    acoustic = coerced[ACOUSTICNESS_COL]
    instr = coerced[INSTRUMENTALNESS_COL]
    speech = coerced[SPEECHINESS_COL]
    valence = coerced[VALENCE_COL]
    liveness = coerced[LIVENESS_COL]

    flags: list[dict[str, Any]] = [
        _flag("bpm_lt_90", bpm < 90, "share of songs with bpm < 90"),
        _flag("bpm_90_to_120", (bpm >= 90) & (bpm < 120), "share of songs with 90 <= bpm < 120"),
        _flag("bpm_120_to_140", (bpm >= 120) & (bpm < 140), "share of songs with 120 <= bpm < 140"),
        _flag("bpm_ge_140", bpm >= 140, "share of songs with bpm >= 140"),
        _flag("danceability_ge_60", dance >= 60, "share of songs with danceability_% >= 60"),
        _flag("energy_ge_60", energy >= 60, "share of songs with energy_% >= 60"),
        _flag("instrumentalness_lt_5", instr < 5, "share of songs with instrumentalness_% < 5"),
        _flag("acousticness_lt_20", acoustic < 20, "share of songs with acousticness_% < 20"),
        _flag("valence_ge_50", valence >= 50, "share of songs with valence_% >= 50"),
        _flag("speechiness_lt_10", speech < 10, "share of songs with speechiness_% < 10"),
        _flag("liveness_lt_20", liveness < 20, "share of songs with liveness_% < 20"),
    ]

    profiles: list[dict[str, Any]] = [
        _flag(
            "high_danceability_and_high_energy",
            (dance >= 60) & (energy >= 60),
            "share of songs with danceability_% >= 60 and energy_% >= 60",
        ),
        _flag(
            "low_instrumentalness_and_high_speechiness",
            (instr < 5) & (speech >= 10),
            "share of songs with instrumentalness_% < 5 and speechiness_% >= 10",
        ),
        _flag(
            "high_danceability_and_low_acousticness",
            (dance >= 60) & (acoustic < 20),
            "share of songs with danceability_% >= 60 and acousticness_% < 20",
        ),
        _flag(
            "high_energy_and_low_acousticness",
            (energy >= 60) & (acoustic < 20),
            "share of songs with energy_% >= 60 and acousticness_% < 20",
        ),
    ]

    return {"total_rows": total, "range_flags": flags, "profile_flags": profiles}


def _write_marginal_table(marginals: dict[str, Any], path: Path) -> int:
    records = []
    for field in NUMERIC_FEATURES:
        stats = marginals["features"][field]
        records.append({"feature": field, **stats})
    table = pd.DataFrame(
        records,
        columns=[
            "feature",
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
    return int(table.shape[0])


def _write_key_mode_table(key_mode: dict[str, Any], path: Path) -> int:
    rows = list(key_mode["key"]["rows"]) + list(key_mode["mode"]["rows"])
    table = pd.DataFrame(rows, columns=["field", "category", "count", "share"])
    table.to_csv(path, index=False)
    return int(table.shape[0])


def _write_correlation_table(cooccurrence: dict[str, Any], path: Path) -> int:
    table = pd.DataFrame(
        cooccurrence["rows"],
        columns=["feature", "other_feature", "pearson", "spearman", "pair_n"],
    )
    table.to_csv(path, index=False)
    return int(table.shape[0])


def _write_correlation_heatmap(cooccurrence: dict[str, Any], path: Path) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    matrix = cooccurrence["pearson_matrix"]
    features = cooccurrence["features"]
    fig, ax = plt.subplots(figsize=(10, 8))
    im = ax.imshow(matrix.values, cmap="coolwarm", vmin=-1, vmax=1)
    ax.set_xticks(range(len(features)))
    ax.set_yticks(range(len(features)))
    ax.set_xticklabels(features, rotation=45, ha="right")
    ax.set_yticklabels(features)
    ax.set_title("Pearson correlation matrix of audio features")
    fig.colorbar(im, ax=ax, label="Pearson r")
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


def run_audio_feature_summary(
    run_id: str,
    responsibility_id: str = "R2",
    task_id: str = "T3",
) -> dict[str, Any]:
    """Orchestrate T3 summaries, write finding JSON and four evidence artifacts."""
    errors: list[str] = []
    limitations: list[str] = [
        "Descriptive only; no inferential tests, model fitting, or causal claims.",
        "Correlations use pairwise-complete observations; pairwise n varies by feature pair.",
        "Numeric coercion of audio features treated as exploratory.",
        "Range/profile flags are simple descriptive thresholds, not clusters or models.",
    ]
    checks: list[dict[str, Any]] = []

    df = load_raw_songs()

    marginals = summarize_audio_feature_marginals(df)
    key_mode = summarize_key_mode_frequencies(df)
    cooccurrence = compute_audio_feature_cooccurrence(marginals["coerced"])
    common_ranges = flag_common_feature_ranges(marginals["coerced"])

    base = Path("output") / "runs" / run_id
    findings_dir = base / "findings"
    evidence_dir = base / "evidence" / f"{responsibility_id}_{task_id}"
    findings_dir.mkdir(parents=True, exist_ok=True)
    evidence_dir.mkdir(parents=True, exist_ok=True)

    e01 = evidence_dir / "audio_feature_marginal_table.csv"
    e02 = evidence_dir / "key_mode_frequencies.csv"
    e03 = evidence_dir / "audio_feature_correlation_matrix.csv"
    e04 = evidence_dir / "audio_feature_correlation_heatmap.png"

    evidence_artifacts: list[dict[str, Any]] = []

    try:
        n = _write_marginal_table(marginals, e01)
        evidence_artifacts.append(
            _artifact_ref(
                "R2_T3_E01",
                e01,
                "csv",
                "Full marginal distribution summary for the eight numeric audio features.",
                "Supports marginal-distribution conclusions.",
                columns=[
                    "feature",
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
                record_count=n,
            )
        )
    except Exception as exc:  # noqa: BLE001
        errors.append(f"E01 failed: {exc}")

    try:
        n = _write_key_mode_table(key_mode, e02)
        evidence_artifacts.append(
            _artifact_ref(
                "R2_T3_E02",
                e02,
                "csv",
                "Complete frequency table for key (including missing) and mode.",
                "Supports key/mode frequency conclusions.",
                columns=["field", "category", "count", "share"],
                record_count=n,
            )
        )
    except Exception as exc:  # noqa: BLE001
        errors.append(f"E02 failed: {exc}")

    try:
        n = _write_correlation_table(cooccurrence, e03)
        evidence_artifacts.append(
            _artifact_ref(
                "R2_T3_E03",
                e03,
                "csv",
                "Full pairwise Pearson and Spearman correlation matrix (long format) among audio features.",
                "Supports co-occurrence conclusions.",
                columns=["feature", "other_feature", "pearson", "spearman", "pair_n"],
                record_count=n,
            )
        )
    except Exception as exc:  # noqa: BLE001
        errors.append(f"E03 failed: {exc}")

    try:
        _write_correlation_heatmap(cooccurrence, e04)
        evidence_artifacts.append(
            _artifact_ref(
                "R2_T3_E04",
                e04,
                "png",
                "Heatmap of the Pearson correlation matrix among audio features.",
                "Supports co-occurrence conclusions.",
            )
        )
    except Exception as exc:  # noqa: BLE001
        errors.append(f"E04 failed: {exc}")

    # Validation checks against actual data.
    checks.append(
        {
            "name": "marginal_features_present",
            "passed": all(
                marginals["features"][f]["count"] > 0 for f in NUMERIC_FEATURES
            ),
            "details": f"features={len(NUMERIC_FEATURES)}",
        }
    )
    checks.append(
        {
            "name": "key_missing_reported",
            "passed": key_mode["key"]["missing_count"] >= 0,
            "details": (
                f"key_missing={key_mode['key']['missing_count']}, "
                f"share={key_mode['key']['missing_share']}"
            ),
        }
    )
    checks.append(
        {
            "name": "mode_categories_present",
            "passed": len(key_mode["mode"]["counts"]) > 0,
            "details": f"mode_counts={key_mode['mode']['counts']}",
        }
    )

    # Discrepancy notes vs profile evidence (report, do not force).
    discrepancies: list[str] = []
    key_missing = key_mode["key"]["missing_count"]
    if key_missing != PROFILE_KEY_MISSING:
        discrepancies.append(
            f"key missing observed {key_missing} vs profile {PROFILE_KEY_MISSING}"
        )
    key_missing_share = key_mode["key"]["missing_share"]
    if key_missing_share is not None and abs(key_missing_share - PROFILE_KEY_MISSING_SHARE) > 0.001:
        discrepancies.append(
            f"key missing share observed {key_missing_share} vs profile {PROFILE_KEY_MISSING_SHARE}"
        )
    mode_counts = key_mode["mode"]["counts"]
    if mode_counts.get("Major") != PROFILE_MODE_MAJOR:
        discrepancies.append(
            f"mode Major observed {mode_counts.get('Major')} vs profile {PROFILE_MODE_MAJOR}"
        )
    if mode_counts.get("Minor") != PROFILE_MODE_MINOR:
        discrepancies.append(
            f"mode Minor observed {mode_counts.get('Minor')} vs profile {PROFILE_MODE_MINOR}"
        )

    missingness = {
        "key_missing_count": key_missing,
        "key_missing_share": key_missing_share,
        "mode_missing_count": int(key_mode["mode"]["counts"].get("missing", 0)),
        "numeric_feature_missing": {
            f: marginals["features"][f]["missing"] for f in NUMERIC_FEATURES
        },
    }

    status = "completed" if not errors and len(evidence_artifacts) == 4 else "partial"

    finding: dict[str, Any] = {
        "responsibility_id": responsibility_id,
        "task_id": task_id,
        "run_id": run_id,
        "status": status,
        "row_count": int(df.shape[0]),
        "marginal_summary": marginals["features"],
        "coercion_reports": marginals["coercion_reports"],
        "key_mode": {
            "key_missing_count": key_missing,
            "key_missing_share": key_missing_share,
            "key_counts": key_mode["key"]["counts"],
            "key_rows": key_mode["key"]["rows"],
            "mode_counts": mode_counts,
            "mode_rows": key_mode["mode"]["rows"],
        },
        "cooccurrence": {
            "matrix_layout": cooccurrence["layout"],
            "strongest_positive_pearson": cooccurrence["strongest_positive_pearson"],
            "strongest_negative_pearson": cooccurrence["strongest_negative_pearson"],
            "strongest_positive_spearman": cooccurrence["strongest_positive_spearman"],
            "strongest_negative_spearman": cooccurrence["strongest_negative_spearman"],
        },
        "common_ranges": common_ranges,
        "missingness": missingness,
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
