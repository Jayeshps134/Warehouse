"""R3 T4: stratified audio-feature vs streams associations.

Stratifies songs by release-year cohorts and artist-count groups, then
quantifies associations between Spotify streams and audio features (bpm,
danceability_%, valence_%, energy_%, acousticness_%, instrumentalness_%,
liveness_%, speechiness_%, plus key and mode) within each stratum. Compares
effect-size direction and magnitude across strata to distinguish stable
associations from subgroup-specific or noise-like relationships, and flags
sensitivity to small subgroup sizes and missing key values.

Reuses the shared loader (load_prepared_songs), the shared metrics
(spearman_with_ci, group_comparison, bh_fdr_flags, pairwise_association), and
the T1 audio-feature list and consistency thresholds from
audio_feature_associations.py.

All results are observational associations only; no causal claims are made.

Outputs (side effects):
- output/runs/<run_id>/findings/<responsibility_id>_<task_id>.json
- output/runs/<run_id>/evidence/<responsibility_id>_<task_id>/stratified_audio_associations.csv
- output/runs/<run_id>/evidence/<responsibility_id>_<task_id>/stratum_sample_sizes.csv
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from src.responsibilities.association_analysis.association_metrics import (
    bh_fdr_flags,
    group_comparison,
    spearman_with_ci,
)
from src.responsibilities.association_analysis.audio_feature_associations import (
    AUDIO_FEATURES,
    CATEGORICAL_FEATURES,
    CONTINUOUS_FEATURES,
    NONTRIVIAL_ABS_EFFECT,
)
from src.responsibilities.association_analysis.data_loader import (
    load_prepared_songs,
)

# Minimum stratum size to compute associations; below this we flag insufficient_n.
MIN_STRATUM_N = 30
# Minimum pairwise n for a single feature association to be considered usable.
MIN_PAIR_N = 20
# Consistency thresholds across strata.
CONSISTENCY_SAME_SIGN_SHARE = 0.75
CONSISTENCY_MIN_STRATA = 2
FDR_ALPHA = 0.05

# Release-year cohort boundaries (era-based, documented).
YEAR_COHORT_BOUNDS = [
    (1930, 1979, "pre_1980"),
    (1980, 1999, "1980s_1990s"),
    (2000, 2009, "2000s"),
    (2010, 2019, "2010s"),
    (2020, 2023, "2020s"),
]

# Artist-count group boundaries (documented).
ARTIST_COUNT_BOUNDS = [
    (1, 1, "solo"),
    (2, 2, "duo"),
    (3, 8, "ensemble_3plus"),
]


def _to_numeric(series: pd.Series) -> pd.Series:
    return pd.to_numeric(series, errors="coerce")


def stratify_by_release_year_cohort(df: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Assign each row a release-year cohort label from era-based bins.

    Returns ``(df_with_cohort, summary)`` where ``summary`` documents the
    boundaries and per-cohort sample sizes.
    """
    out = df.copy()
    years = _to_numeric(out["released_year"]) if "released_year" in out.columns else pd.Series(np.nan, index=out.index)
    labels = pd.Series(pd.NA, index=out.index, dtype="object")
    for lo, hi, label in YEAR_COHORT_BOUNDS:
        mask = (years >= lo) & (years <= hi)
        labels[mask] = label
    out["release_year_cohort"] = labels

    cohorts: list[dict[str, Any]] = []
    for lo, hi, label in YEAR_COHORT_BOUNDS:
        n = int((labels == label).sum())
        cohorts.append({"label": label, "year_min": lo, "year_max": hi, "n": n})
    unassigned = int(labels.isna().sum())
    summary = {
        "definition": "era-based released_year bins",
        "boundaries": [{"label": l, "year_min": lo, "year_max": hi} for lo, hi, l in YEAR_COHORT_BOUNDS],
        "cohorts": cohorts,
        "unassigned_n": unassigned,
        "observed_year_min": float(years.min()) if years.notna().any() else None,
        "observed_year_max": float(years.max()) if years.notna().any() else None,
        "observed_year_median": float(years.median()) if years.notna().any() else None,
    }
    return out, summary


def stratify_by_artist_count_group(df: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Assign each row an artist-count group label from documented bins."""
    out = df.copy()
    counts = _to_numeric(out["artist_count"]) if "artist_count" in out.columns else pd.Series(np.nan, index=out.index)
    labels = pd.Series(pd.NA, index=out.index, dtype="object")
    for lo, hi, label in ARTIST_COUNT_BOUNDS:
        mask = (counts >= lo) & (counts <= hi)
        labels[mask] = label
    out["artist_count_group"] = labels

    groups: list[dict[str, Any]] = []
    for lo, hi, label in ARTIST_COUNT_BOUNDS:
        n = int((labels == label).sum())
        groups.append({"label": label, "artist_count_min": lo, "artist_count_max": hi, "n": n})
    unassigned = int(labels.isna().sum())
    summary = {
        "definition": "artist_count bins",
        "boundaries": [{"label": l, "artist_count_min": lo, "artist_count_max": hi} for lo, hi, l in ARTIST_COUNT_BOUNDS],
        "groups": groups,
        "unassigned_n": unassigned,
        "observed_artist_count_min": float(counts.min()) if counts.notna().any() else None,
        "observed_artist_count_max": float(counts.max()) if counts.notna().any() else None,
        "observed_artist_count_median": float(counts.median()) if counts.notna().any() else None,
    }
    return out, summary


def _feature_association(feature: str, feat_series: pd.Series, streams: pd.Series) -> dict[str, Any]:
    """Compute one feature-vs-streams association row (rank-based or group)."""
    kind = "categorical" if feature in CATEGORICAL_FEATURES else "continuous"
    if kind == "categorical":
        res = group_comparison(feat_series, streams)
        return {
            "feature": feature,
            "feature_kind": kind,
            "method": res.get("method"),
            "effect_size": res.get("effect_size"),
            "ci_low": res.get("ci_low"),
            "ci_high": res.get("ci_high"),
            "n": res.get("n"),
            "p_value": res.get("p_value"),
            "cliffs_delta": res.get("cliffs_delta"),
            "n_groups": res.get("n_groups"),
        }
    res = spearman_with_ci(feat_series, streams)
    return {
        "feature": feature,
        "feature_kind": kind,
        "method": res.get("method"),
        "effect_size": res.get("effect_size"),
        "ci_low": res.get("ci_low"),
        "ci_high": res.get("ci_high"),
        "n": res.get("n"),
        "p_value": res.get("p_value"),
    }


def screen_audio_features_vs_streams_by_stratum(
    df: pd.DataFrame,
    strata: dict[str, tuple[str, list[str]]],
) -> list[dict[str, Any]]:
    """Compute per-stratum, per-feature association with streams.

    ``strata`` maps stratum_type -> (column_name, ordered_labels). Returns a
    flat list of rows with stratum_type, stratum, feature, method, effect_size,
    ci_low, ci_high, n, missing_count, and a preliminary consistency_flag.
    """
    streams = _to_numeric(df["streams"]) if "streams" in df.columns else pd.Series(np.nan, index=df.index)
    rows: list[dict[str, Any]] = []
    for stratum_type, (col, labels) in strata.items():
        if col not in df.columns:
            continue
        for label in labels:
            sub = df[df[col] == label]
            stratum_n = int(len(sub))
            for feature in AUDIO_FEATURES:
                if feature not in sub.columns:
                    continue
                kind = "categorical" if feature in CATEGORICAL_FEATURES else "continuous"
                feat_series = sub[feature] if kind == "categorical" else _to_numeric(sub[feature])
                sub_streams = streams.loc[sub.index]
                missing_count = int(feat_series.isna().sum())
                if stratum_n < MIN_STRATUM_N:
                    rows.append({
                        "stratum_type": stratum_type,
                        "stratum": label,
                        "feature": feature,
                        "feature_kind": kind,
                        "method": "skipped_insufficient_n",
                        "effect_size": None,
                        "ci_low": None,
                        "ci_high": None,
                        "n": 0,
                        "missing_count": missing_count,
                        "p_value": None,
                        "consistency_flag": "insufficient_n",
                    })
                    continue
                res = _feature_association(feature, feat_series, sub_streams)
                pair_n = int(res.get("n") or 0)
                flag = "insufficient_n" if pair_n < MIN_PAIR_N else "pending"
                row = {
                    "stratum_type": stratum_type,
                    "stratum": label,
                    "feature": feature,
                    "feature_kind": kind,
                    "method": res.get("method"),
                    "effect_size": res.get("effect_size"),
                    "ci_low": res.get("ci_low"),
                    "ci_high": res.get("ci_high"),
                    "n": pair_n,
                    "missing_count": missing_count,
                    "p_value": res.get("p_value"),
                    "consistency_flag": flag,
                }
                if kind == "categorical":
                    row["cliffs_delta"] = res.get("cliffs_delta")
                    row["n_groups"] = res.get("n_groups")
                rows.append(row)

    # BH-FDR across all computed (non-skipped) tests.
    pvals = [r.get("p_value") for r in rows]
    flags = bh_fdr_flags(pvals, alpha=FDR_ALPHA)
    for row, flag in zip(rows, flags):
        row["multiple_comparison_flag"] = bool(flag)
    return rows


def assess_association_consistency_across_strata(rows: list[dict[str, Any]]) -> dict[str, Any]:
    """Classify each feature's cross-stratum association consistency.

    For each feature, gathers effect sizes across strata (per stratum_type),
    then assigns a consistency_flag:
    - insufficient_n: fewer than CONSISTENCY_MIN_STRATA usable strata.
    - weak_or_noise: all usable |effect| < NONTRIVIAL_ABS_EFFECT.
    - direction_inconsistent: non-trivial effects disagree in sign beyond
      (1 - CONSISTENCY_SAME_SIGN_SHARE).
    - magnitude_inconsistent: same sign but effect sizes vary widely
      (max-min |effect| > 0.30).
    - stable: otherwise.
    Also flags key-missingness sensitivity.
    """
    by_feature: dict[str, list[dict[str, Any]]] = {}
    for r in rows:
        by_feature.setdefault(r["feature"], []).append(r)

    per_feature: list[dict[str, Any]] = []
    for feature, feats in by_feature.items():
        usable = [
            r for r in feats
            if r.get("effect_size") is not None
            and r.get("consistency_flag") != "insufficient_n"
        ]
        effects = [float(r["effect_size"]) for r in usable]
        n_usable = len(usable)
        if n_usable < CONSISTENCY_MIN_STRATA:
            flag = "insufficient_n"
        else:
            nontrivial = [e for e in effects if abs(e) >= NONTRIVIAL_ABS_EFFECT]
            if not nontrivial:
                flag = "weak_or_noise"
            else:
                signs = [np.sign(e) for e in nontrivial]
                n_pos = int(sum(1 for s in signs if s > 0))
                n_neg = int(sum(1 for s in signs if s < 0))
                dominant_share = max(n_pos, n_neg) / len(signs)
                if dominant_share < CONSISTENCY_SAME_SIGN_SHARE:
                    flag = "direction_inconsistent"
                else:
                    abs_effects = [abs(e) for e in nontrivial]
                    if (max(abs_effects) - min(abs_effects)) > 0.30:
                        flag = "magnitude_inconsistent"
                    else:
                        flag = "stable"
        # Key-missingness sensitivity: key feature with high missing share.
        key_sensitive = False
        if feature == "key":
            for r in feats:
                if r.get("missing_count") and r.get("n"):
                    share = r["missing_count"] / (r["missing_count"] + r["n"])
                    if share > 0.05:
                        key_sensitive = True
                        break
        per_feature.append({
            "feature": feature,
            "feature_kind": feats[0].get("feature_kind"),
            "n_strata_usable": n_usable,
            "n_strata_total": len(feats),
            "effect_sizes": [round(e, 6) for e in effects],
            "min_effect": round(min(effects), 6) if effects else None,
            "max_effect": round(max(effects), 6) if effects else None,
            "consistency_flag": flag,
            "key_missingness_sensitive": key_sensitive,
        })

    # Propagate per-feature flag back onto rows.
    flag_map = {p["feature"]: p["consistency_flag"] for p in per_feature}
    for r in rows:
        if r.get("consistency_flag") == "pending":
            r["consistency_flag"] = flag_map.get(r["feature"], "pending")

    stable = [p["feature"] for p in per_feature if p["consistency_flag"] == "stable"]
    subgroup = [p["feature"] for p in per_feature if p["consistency_flag"] in ("direction_inconsistent", "magnitude_inconsistent")]
    weak = [p["feature"] for p in per_feature if p["consistency_flag"] == "weak_or_noise"]
    insufficient = [p["feature"] for p in per_feature if p["consistency_flag"] == "insufficient_n"]
    key_sensitive = [p["feature"] for p in per_feature if p["key_missingness_sensitive"]]
    return {
        "thresholds": {
            "nontrivial_abs_effect": NONTRIVIAL_ABS_EFFECT,
            "consistency_same_sign_share": CONSISTENCY_SAME_SIGN_SHARE,
            "consistency_min_strata": CONSISTENCY_MIN_STRATA,
            "magnitude_range_threshold": 0.30,
            "min_stratum_n": MIN_STRATUM_N,
            "min_pair_n": MIN_PAIR_N,
            "fdr_alpha": FDR_ALPHA,
        },
        "per_feature": per_feature,
        "stable_features": stable,
        "subgroup_specific_features": subgroup,
        "weak_or_noise_features": weak,
        "insufficient_n_features": insufficient,
        "key_missingness_sensitive_features": key_sensitive,
    }


def _artifact_ref(artifact_id: str, path: Path, fmt: str, description: str,
                  purpose: str, columns: list[str] | None = None,
                  record_count: int | None = None) -> dict[str, Any]:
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


def run_stratified_audio_associations(
    run_id: str,
    responsibility_id: str = "R3",
    task_id: str = "T4",
) -> dict[str, Any]:
    """Orchestrate T4: stratify, screen, assess consistency, write artifacts."""
    errors: list[str] = []
    limitations: list[str] = [
        "Observational associations only; no causal claims are made.",
        "Correlations use pairwise-complete observations; pairwise n varies by pair.",
        "Spearman CIs use a large-sample Fisher-z approximation on rho.",
        "Kruskal-Wallis epsilon-squared CIs are not provided (no closed-form CI).",
        "Release-year distribution is highly imbalanced (median ~2022); older cohorts are small.",
        "Key has substantial missingness; key associations are sensitive to missing values.",
        "String-typed numeric fields were coerced in-memory for analysis only.",
    ]
    checks: list[dict[str, Any]] = []

    df, metadata = load_prepared_songs()
    total = int(len(df))

    df, year_summary = stratify_by_release_year_cohort(df)
    df, artist_summary = stratify_by_artist_count_group(df)

    year_labels = [c["label"] for c in year_summary["cohorts"]]
    artist_labels = [g["label"] for g in artist_summary["groups"]]
    strata = {
        "release_year_cohort": ("release_year_cohort", year_labels),
        "artist_count_group": ("artist_count_group", artist_labels),
    }

    rows = screen_audio_features_vs_streams_by_stratum(df, strata)
    consistency = assess_association_consistency_across_strata(rows)

    # Sample-size / missing-key table.
    sample_rows: list[dict[str, Any]] = []
    for stratum_type, (col, labels) in strata.items():
        for label in labels:
            sub = df[df[col] == label]
            missing_key = int(sub["key"].isna().sum()) if "key" in sub.columns else int(len(sub))
            sample_rows.append({
                "stratum_type": stratum_type,
                "stratum": label,
                "n": int(len(sub)),
                "missing_key_count": missing_key,
            })

    key_missing_total = int(df["key"].isna().sum()) if "key" in df.columns else total
    key_missing_share = round(key_missing_total / total, 6) if total else None

    base = Path("output") / "runs" / run_id
    findings_dir = base / "findings"
    evidence_dir = base / "evidence" / f"{responsibility_id}_{task_id}"
    findings_dir.mkdir(parents=True, exist_ok=True)
    evidence_dir.mkdir(parents=True, exist_ok=True)

    e01 = evidence_dir / "stratified_audio_associations.csv"
    e02 = evidence_dir / "stratum_sample_sizes.csv"
    evidence_artifacts: list[dict[str, Any]] = []

    e01_cols = [
        "stratum_type", "stratum", "feature", "feature_kind", "method",
        "effect_size", "ci_low", "ci_high", "n", "missing_count",
        "p_value", "multiple_comparison_flag", "consistency_flag",
    ]
    try:
        table = pd.DataFrame(rows)
        for c in e01_cols:
            if c not in table.columns:
                table[c] = None
        table = table.sort_values(
            ["stratum_type", "stratum", "feature"], kind="mergesort"
        )
        table[e01_cols].to_csv(e01, index=False)
        evidence_artifacts.append(_artifact_ref(
            "R3_T4_E01", e01, "csv",
            "Complete stratum x audio-feature association table.",
            "Supports consistency and subgroup conclusions.",
            columns=e01_cols, record_count=int(table.shape[0]),
        ))
    except Exception as exc:  # noqa: BLE001
        errors.append(f"E01 failed: {exc}")

    e02_cols = ["stratum_type", "stratum", "n", "missing_key_count"]
    try:
        sample_table = pd.DataFrame(sample_rows)
        for c in e02_cols:
            if c not in sample_table.columns:
                sample_table[c] = None
        sample_table = sample_table.sort_values(
            ["stratum_type", "stratum"], kind="mergesort"
        )
        sample_table[e02_cols].to_csv(e02, index=False)
        evidence_artifacts.append(_artifact_ref(
            "R3_T4_E02", e02, "csv",
            "Sample sizes and missing-key counts per stratum.",
            "Supports sample-size and missingness limitation reporting.",
            columns=e02_cols, record_count=int(sample_table.shape[0]),
        ))
    except Exception as exc:  # noqa: BLE001
        errors.append(f"E02 failed: {exc}")

    checks.append({
        "name": "all_strata_features_covered",
        "passed": len(rows) == (len(year_labels) + len(artist_labels)) * len(AUDIO_FEATURES),
        "details": f"rows={len(rows)} expected={(len(year_labels) + len(artist_labels)) * len(AUDIO_FEATURES)}",
    })
    checks.append({"name": "evidence_e01_written", "passed": e01.exists(), "details": str(e01)})
    checks.append({"name": "evidence_e02_written", "passed": e02.exists(), "details": str(e02)})

    status = "completed" if not errors and len(evidence_artifacts) == 2 else "partial"

    finding: dict[str, Any] = {
        "responsibility_id": responsibility_id,
        "task_id": task_id,
        "run_id": run_id,
        "status": status,
        "row_count": total,
        "observational_statement": (
            "All results are observational associations only; no causal claims "
            "are made. Associations may reflect confounding and do not imply "
            "that audio features cause streams."
        ),
        "audio_features": list(AUDIO_FEATURES),
        "release_year_cohorts": year_summary,
        "artist_count_groups": artist_summary,
        "consistency_summary": consistency,
        "missing_key": {
            "total_missing": key_missing_total,
            "missing_share": key_missing_share,
            "per_stratum": sample_rows,
        },
        "numeric_conversion": {
            "coerced_fields": metadata.get("coerced_fields"),
            "total_failures": metadata.get("total_failures"),
            "conversion_reports": metadata.get("conversion_reports"),
        },
        "checks": checks,
        "limitations": limitations,
        "errors": errors,
        "evidence_artifacts": evidence_artifacts,
    }

    finding_path = findings_dir / f"{responsibility_id}_{task_id}.json"
    with finding_path.open("w", encoding="utf-8") as fh:
        json.dump(finding, fh, indent=2, default=str)

    return finding
