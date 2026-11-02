"""R3 T1: audio-feature associations with Spotify popularity/engagement outcomes.

Quantifies which audio features (bpm, key, mode, danceability_%, valence_%,
energy_%, acousticness_%, instrumentalness_%, liveness_%, speechiness_%) are
systematically associated with streams and platform popularity/engagement
metrics, and how strong and consistent those associations are.

Methods:
- Continuous features vs outcomes: Spearman rank correlation (primary, robust
  to skewed/ordinal outcomes) with approximate Fisher-z CI; Pearson reported
  as a secondary sensitivity measure.
- Categorical features (key, mode): Kruskal-Wallis with epsilon-squared effect
  size plus Cliff's delta between extreme groups.
- Benjamini-Hochberg FDR flag per pair across the full family of tests.
- Missingness-aware pairwise-complete computation; missing key and
  in_shazam_charts counts are reported explicitly.

All results are observational associations only; no causal claims are made.

Outputs (side effects):
- output/runs/<run_id>/findings/<responsibility_id>_<task_id>.json
- output/runs/<run_id>/evidence/<responsibility_id>_<task_id>/audio_feature_outcome_associations.csv
- output/runs/<run_id>/evidence/<responsibility_id>_<task_id>/audio_feature_association_heatmap.png
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from src.responsibilities.association_analysis.association_metrics import (
    bh_fdr_flags,
    pairwise_association,
)
from src.responsibilities.association_analysis.data_loader import (
    load_prepared_songs,
)

# Audio features under analysis.
CONTINUOUS_FEATURES = (
    "bpm",
    "danceability_%",
    "valence_%",
    "energy_%",
    "acousticness_%",
    "instrumentalness_%",
    "liveness_%",
    "speechiness_%",
)
CATEGORICAL_FEATURES = ("key", "mode")
AUDIO_FEATURES = CONTINUOUS_FEATURES + CATEGORICAL_FEATURES

# Popularity / engagement outcomes.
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

# Profile-evidence expectations (verify, do not force).
PROFILE_KEY_MISSING = 95
PROFILE_KEY_MISSING_SHARE = 0.0997
PROFILE_SHAZAM_MISSING = 50
PROFILE_SHAZAM_MISSING_SHARE = 0.0525

# Non-triviality threshold on |effect size| and cross-outcome consistency rule.
NONTRIVIAL_ABS_EFFECT = 0.10
CONSISTENCY_MIN_OUTCOMES = 3
CONSISTENCY_SAME_SIGN_SHARE = 0.75
FDR_ALPHA = 0.05


def _to_numeric(series: pd.Series) -> pd.Series:
    return pd.to_numeric(series, errors="coerce")


def screen_audio_features_vs_popularity(
    df: pd.DataFrame,
    outcomes: dict[str, pd.Series] | None = None,
) -> list[dict[str, Any]]:
    """Compute association rows for every audio feature x outcome pair.

    Returns a list of dicts with keys: feature, feature_kind, outcome, method,
    effect_size, ci_low, ci_high, n, p_value, multiple_comparison_flag, plus
    auxiliary Pearson fields for continuous features and Cliff's delta for
    categorical features.
    """
    if outcomes is None:
        outcomes = {o: _to_numeric(df[o]) for o in OUTCOMES if o in df.columns}

    rows: list[dict[str, Any]] = []
    for feature in AUDIO_FEATURES:
        if feature not in df.columns:
            continue
        kind = "categorical" if feature in CATEGORICAL_FEATURES else "continuous"
        # Categorical features (key, mode) are stored as strings; keep them as
        # raw categorical values so group comparisons retain observations.
        feat_series = df[feature] if kind == "categorical" else _to_numeric(df[feature])
        for outcome, out_series in outcomes.items():
            res = pairwise_association(feat_series, out_series, feature_kind=kind)
            row: dict[str, Any] = {
                "feature": feature,
                "feature_kind": kind,
                "outcome": outcome,
                "method": res.get("method"),
                "effect_size": res.get("effect_size"),
                "ci_low": res.get("ci_low"),
                "ci_high": res.get("ci_high"),
                "n": res.get("n"),
                "p_value": res.get("p_value"),
                "multiple_comparison_flag": False,
            }
            if kind == "continuous":
                row["pearson_effect_size"] = res.get("pearson_effect_size")
                row["pearson_ci_low"] = res.get("pearson_ci_low")
                row["pearson_ci_high"] = res.get("pearson_ci_high")
            else:
                row["cliffs_delta"] = res.get("cliffs_delta")
                row["n_groups"] = res.get("n_groups")
            rows.append(row)

    # Benjamini-Hochberg FDR across the full family of tests.
    flags = bh_fdr_flags([r.get("p_value") for r in rows], alpha=FDR_ALPHA)
    for row, flag in zip(rows, flags):
        row["multiple_comparison_flag"] = bool(flag)
    return rows


def summarize_audio_feature_association_consistency(
    rows: list[dict[str, Any]],
    nontrivial_abs_effect: float = NONTRIVIAL_ABS_EFFECT,
    min_outcomes: int = CONSISTENCY_MIN_OUTCOMES,
    same_sign_share: float = CONSISTENCY_SAME_SIGN_SHARE,
) -> dict[str, Any]:
    """Classify each feature's associations as consistent/non-trivial vs weak.

    A feature is flagged *consistent and non-trivial* when at least
    ``min_outcomes`` of its outcome associations have |effect_size| >=
    ``nontrivial_abs_effect`` AND at least ``same_sign_share`` of those
    non-trivial associations share the same sign (direction consistency).
    """
    by_feature: dict[str, list[dict[str, Any]]] = {}
    for r in rows:
        by_feature.setdefault(r["feature"], []).append(r)

    summaries: list[dict[str, Any]] = []
    for feature, feats in by_feature.items():
        nontrivial = [
            r for r in feats
            if r.get("effect_size") is not None
            and abs(float(r["effect_size"])) >= nontrivial_abs_effect
        ]
        signs = [np.sign(float(r["effect_size"])) for r in nontrivial]
        n_pos = int(sum(1 for s in signs if s > 0))
        n_neg = int(sum(1 for s in signs if s < 0))
        dominant_share = (
            max(n_pos, n_neg) / len(signs) if signs else 0.0
        )
        consistent = (
            len(nontrivial) >= min_outcomes
            and dominant_share >= same_sign_share
        )
        direction = "positive" if n_pos >= n_neg else "negative"
        if not signs:
            direction = "none"
        summaries.append(
            {
                "feature": feature,
                "feature_kind": feats[0].get("feature_kind"),
                "n_outcomes_tested": len(feats),
                "n_nontrivial": len(nontrivial),
                "n_positive": n_pos,
                "n_negative": n_neg,
                "dominant_sign_share": round(float(dominant_share), 4),
                "dominant_direction": direction,
                "consistent_nontrivial": bool(consistent),
                "max_abs_effect": round(
                    max((abs(float(r["effect_size"])) for r in feats
                         if r.get("effect_size") is not None), default=0.0), 6
                ),
                "nontrivial_outcomes": [r["outcome"] for r in nontrivial],
            }
        )
    summaries.sort(key=lambda s: s["max_abs_effect"], reverse=True)
    consistent_features = [s["feature"] for s in summaries if s["consistent_nontrivial"]]
    weak_features = [s["feature"] for s in summaries if not s["consistent_nontrivial"]]
    return {
        "thresholds": {
            "nontrivial_abs_effect": nontrivial_abs_effect,
            "consistency_min_outcomes": min_outcomes,
            "consistency_same_sign_share": same_sign_share,
            "fdr_alpha": FDR_ALPHA,
        },
        "per_feature": summaries,
        "consistent_nontrivial_features": consistent_features,
        "weak_or_noise_like_features": weak_features,
    }


def _write_heatmap(rows: list[dict[str, Any]], path: Path) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    frame = pd.DataFrame(rows)
    frame["effect_size"] = pd.to_numeric(frame["effect_size"], errors="coerce")
    pivot = frame.pivot_table(
        index="feature", columns="outcome", values="effect_size", aggfunc="first"
    )
    pivot = pivot.reindex(index=list(AUDIO_FEATURES), columns=list(OUTCOMES))
    fig, ax = plt.subplots(figsize=(11, 6))
    im = ax.imshow(
        pivot.values.astype(float), cmap="coolwarm", vmin=-1, vmax=1, aspect="auto"
    )
    ax.set_xticks(range(pivot.shape[1]))
    ax.set_xticklabels(pivot.columns, rotation=45, ha="right", fontsize=8)
    ax.set_yticks(range(pivot.shape[0]))
    ax.set_yticklabels(pivot.index, fontsize=8)
    ax.set_title("Audio-feature x outcome association effect sizes (Spearman rho / epsilon^2)")
    fig.colorbar(im, ax=ax, label="effect size")
    fig.tight_layout()
    fig.savefig(path, dpi=110)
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


def run_audio_feature_associations(
    run_id: str,
    responsibility_id: str = "R3",
    task_id: str = "T1",
) -> dict[str, Any]:
    """Orchestrate T1, write findings JSON and evidence artifacts."""
    errors: list[str] = []
    limitations: list[str] = [
        "Observational associations only; no causal claims are made.",
        "Correlations use pairwise-complete observations; pairwise n varies by pair.",
        "Spearman CIs use a large-sample Fisher-z approximation on rho.",
        "Kruskal-Wallis epsilon-squared CIs are not provided (no closed-form CI).",
        "Platform indicators are engagement metrics, not causal drivers.",
        "String-typed numeric fields were coerced in-memory for analysis only; "
        "no cleaned dataset was persisted.",
    ]
    checks: list[dict[str, Any]] = []

    df, metadata = load_prepared_songs()
    total = int(len(df))

    outcomes: dict[str, pd.Series] = {}
    for outcome in OUTCOMES:
        if outcome in df.columns:
            outcomes[outcome] = _to_numeric(df[outcome])

    rows = screen_audio_features_vs_popularity(df, outcomes)
    consistency = summarize_audio_feature_association_consistency(rows)

    # Missingness for key and in_shazam_charts.
    key_missing = int(df["key"].isna().sum()) if "key" in df.columns else total
    key_missing_share = round(key_missing / total, 6) if total else None
    shazam_missing = (
        int(df["in_shazam_charts"].isna().sum())
        if "in_shazam_charts" in df.columns else total
    )
    shazam_missing_share = round(shazam_missing / total, 6) if total else None

    discrepancies: list[str] = []
    if key_missing != PROFILE_KEY_MISSING:
        discrepancies.append(
            f"key missing observed {key_missing} vs profile {PROFILE_KEY_MISSING}"
        )
    if shazam_missing != PROFILE_SHAZAM_MISSING:
        discrepancies.append(
            f"in_shazam_charts missing observed {shazam_missing} vs profile {PROFILE_SHAZAM_MISSING}"
        )

    missingness_effect = {
        "key": {
            "missing_count": key_missing,
            "missing_share": key_missing_share,
            "effect_on_estimates": (
                "Key group comparisons use pairwise-complete rows only; the "
                f"{key_missing} missing-key rows are excluded, reducing n for "
                "key x outcome tests and potentially biasing estimates if "
                "missingness is non-random with respect to popularity."
            ),
        },
        "in_shazam_charts": {
            "missing_count": shazam_missing,
            "missing_share": shazam_missing_share,
            "effect_on_estimates": (
                "in_shazam_charts associations use pairwise-complete rows only; "
                f"the {shazam_missing} missing rows are excluded, reducing n for "
                "all feature x in_shazam_charts tests and potentially biasing "
                "estimates if missingness is non-random."
            ),
        },
    }

    base = Path("output") / "runs" / run_id
    findings_dir = base / "findings"
    evidence_dir = base / "evidence" / f"{responsibility_id}_{task_id}"
    findings_dir.mkdir(parents=True, exist_ok=True)
    evidence_dir.mkdir(parents=True, exist_ok=True)

    e01 = evidence_dir / "audio_feature_outcome_associations.csv"
    e02 = evidence_dir / "audio_feature_association_heatmap.png"
    evidence_artifacts: list[dict[str, Any]] = []

    csv_cols = [
        "feature", "outcome", "method", "effect_size", "ci_low", "ci_high",
        "n", "multiple_comparison_flag",
    ]
    try:
        table = pd.DataFrame(rows)
        for c in csv_cols:
            if c not in table.columns:
                table[c] = None
        table = table.sort_values(["feature", "outcome"], kind="mergesort")
        table[csv_cols].to_csv(e01, index=False)
        evidence_artifacts.append(
            _artifact_ref(
                "R3_T1_E01", e01, "csv",
                "Complete audio-feature x popularity-outcome association table.",
                "Supports association conclusions.",
                columns=csv_cols, record_count=int(table.shape[0]),
            )
        )
    except Exception as exc:  # noqa: BLE001
        errors.append(f"E01 failed: {exc}")

    try:
        _write_heatmap(rows, e02)
        evidence_artifacts.append(
            _artifact_ref(
                "R3_T1_E02", e02, "png",
                "Heatmap of audio-feature x outcome association effect sizes.",
                "Visualizes consistency across related outcomes.",
            )
        )
    except Exception as exc:  # noqa: BLE001
        errors.append(f"E02 failed: {exc}")

    # Compact per-pair results for the finding JSON.
    pair_results = [
        {
            "feature": r["feature"],
            "outcome": r["outcome"],
            "method": r["method"],
            "effect_size": r["effect_size"],
            "ci_low": r["ci_low"],
            "ci_high": r["ci_high"],
            "n": r["n"],
            "multiple_comparison_flag": r["multiple_comparison_flag"],
        }
        for r in rows
    ]

    checks.append({
        "name": "all_pairs_covered",
        "passed": len(rows) == len(AUDIO_FEATURES) * len(outcomes),
        "details": f"rows={len(rows)} expected={len(AUDIO_FEATURES) * len(outcomes)}",
    })
    checks.append({
        "name": "evidence_csv_written",
        "passed": e01.exists(),
        "details": str(e01),
    })
    checks.append({
        "name": "heatmap_written",
        "passed": e02.exists(),
        "details": str(e02),
    })
    checks.append({
        "name": "numeric_conversion_tracked",
        "passed": metadata.get("total_failures", 0) >= 0
        and any(r.get("converted_count", 0) > 0 for r in metadata["conversion_reports"]),
        "details": f"total_failures={metadata.get('total_failures')}",
    })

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
            "that audio features cause popularity."
        ),
        "audio_features": list(AUDIO_FEATURES),
        "outcomes": list(outcomes.keys()),
        "association_results": pair_results,
        "consistency_summary": consistency,
        "missingness": missingness_effect,
        "numeric_conversion": {
            "coerced_fields": metadata.get("coerced_fields"),
            "total_failures": metadata.get("total_failures"),
            "conversion_reports": metadata.get("conversion_reports"),
        },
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
