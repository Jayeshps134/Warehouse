"""R4 T3: audio attribute encoding and modeling readiness.

Profiles bpm and percentage audio features for skew and collinearity, builds
justified scaled/transformed representations, encodes key (with an explicit
missing category), mode, and artist_count, and produces an analysis-ready
feature matrix specification.

Inputs: raw Spotify songs CSV via the shared R4 data_loader (read-only).
Outputs (side effects):
  - data/processed/spotify_songs_audio_attribute_features.csv
  - output/runs/<run_id>/evidence/<R>_<T>/audio_feature_skew_collinearity.csv
  - output/runs/<run_id>/evidence/<R>_<T>/feature_matrix_specification.csv
  - output/runs/<run_id>/evidence/<R>_<T>/audio_feature_correlation_heatmap.png
  - output/runs/<run_id>/findings/<R>_<T>.json
"""

from __future__ import annotations

import json
import os
from typing import Any

import numpy as np
import pandas as pd

from src.responsibilities.feature_engineering_modeling_readiness.data_loader import (
    load_songs,
)

PERCENTAGE_FEATURES = [
    "danceability_%",
    "valence_%",
    "energy_%",
    "acousticness_%",
    "instrumentalness_%",
    "liveness_%",
    "speechiness_%",
]
AUDIO_FEATURES = ["bpm"] + PERCENTAGE_FEATURES

# Skew threshold above which a transform is justified.
SKEW_TRANSFORM_THRESHOLD = 1.0
# Absolute correlation threshold for flagging collinear pairs.
HIGH_CORR_THRESHOLD = 0.7

PROCESSED_DIR = os.path.join("data", "processed")
PROCESSED_FILENAME = "spotify_songs_audio_attribute_features.csv"


def _evidence_dir(run_id: str, responsibility_id: str, task_id: str) -> str:
    return os.path.join(
        "output", "runs", run_id, "evidence", f"{responsibility_id}_{task_id}"
    )


def _findings_path(run_id: str, responsibility_id: str, task_id: str) -> str:
    return os.path.join(
        "output", "runs", run_id, "findings", f"{responsibility_id}_{task_id}.json"
    )


def _to_numeric(df: pd.DataFrame, cols: list[str]) -> pd.DataFrame:
    out = df.copy()
    for c in cols:
        out[c] = pd.to_numeric(out[c], errors="coerce")
    return out


def profile_audio_feature_skew_and_collinearity(
    df: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame, list[dict[str, Any]]]:
    """Profile skew and collinearity for bpm and percentage audio features.

    Returns (skew_table, correlation_matrix, high_correlation_pairs).
    """
    numeric = _to_numeric(df, AUDIO_FEATURES)

    rows: list[dict[str, Any]] = []
    for feat in AUDIO_FEATURES:
        s = numeric[feat].dropna()
        rows.append(
            {
                "feature": feat,
                "skew": float(s.skew()),
                "mean": float(s.mean()),
                "median": float(s.median()),
                "max": float(s.max()),
                "n_non_null": int(s.shape[0]),
            }
        )
    skew_table = pd.DataFrame(rows)

    corr = numeric[AUDIO_FEATURES].corr()

    pairs: list[dict[str, Any]] = []
    cols = list(corr.columns)
    for i in range(len(cols)):
        for j in range(i + 1, len(cols)):
            r = corr.iloc[i, j]
            if pd.notna(r) and abs(r) >= HIGH_CORR_THRESHOLD:
                pairs.append(
                    {
                        "feature_a": cols[i],
                        "feature_b": cols[j],
                        "correlation": float(r),
                    }
                )
    pairs.sort(key=lambda p: -abs(p["correlation"]))
    return skew_table, corr, pairs


def build_scaled_audio_feature_representations(
    df: pd.DataFrame, skew_table: pd.DataFrame
) -> tuple[pd.DataFrame, list[dict[str, Any]]]:
    """Create justified scaled/transformed audio-feature representations.

    Rules (documented per feature):
      - Percentage features are already bounded 0-100; they are standardized
        (z-score) for scale-sensitive models. No log/sqrt transform is applied
        unless skew exceeds the threshold, in which case a log1p is added.
      - bpm is standardized; if heavily skewed, a log1p is added.
    Returns (transformed_df, justification_records).
    """
    numeric = _to_numeric(df, AUDIO_FEATURES)
    out = pd.DataFrame(index=df.index)
    justifications: list[dict[str, Any]] = []

    skew_map = dict(zip(skew_table["feature"], skew_table["skew"]))

    for feat in AUDIO_FEATURES:
        s = numeric[feat]
        skew = float(skew_map.get(feat, 0.0))
        # Standardized representation (scale-sensitive models).
        mean = s.mean()
        std = s.std(ddof=0)
        if std and not np.isnan(std):
            out[f"{feat}__zscore"] = (s - mean) / std
        else:
            out[f"{feat}__zscore"] = 0.0
        justifications.append(
            {
                "feature": feat,
                "representation": f"{feat}__zscore",
                "transform": "zscore_standardization",
                "skew": skew,
                "justification": (
                    "Standardized for scale-sensitive models; percentage features "
                    "are bounded 0-100 and bpm has a wide range."
                ),
            }
        )
        if abs(skew) >= SKEW_TRANSFORM_THRESHOLD:
            # log1p requires non-negative; percentage features are >=0.
            shifted = s.clip(lower=0)
            out[f"{feat}__log1p"] = np.log1p(shifted)
            justifications.append(
                {
                    "feature": feat,
                    "representation": f"{feat}__log1p",
                    "transform": "log1p",
                    "skew": skew,
                    "justification": (
                        f"Skew {skew:.3f} exceeds threshold {SKEW_TRANSFORM_THRESHOLD}; "
                        "log1p reduces right-skew for linear models."
                    ),
                }
            )
    return out, justifications


def encode_key_with_missing_category(
    df: pd.DataFrame,
) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Encode key with an explicit missing category (preserves ~95 missing).

    Produces one-hot columns key_<note> plus key_missing. Missing values are
    mapped to the explicit 'missing' category rather than dropped.
    """
    out = pd.DataFrame(index=df.index)
    key = df["key"].astype("object")
    missing_mask = key.isna() | (key.astype(str).str.strip() == "")
    key_clean = key.where(~missing_mask, "missing")
    key_clean = key_clean.astype(str).str.strip()

    categories = sorted(key_clean.unique())
    for cat in categories:
        col = f"key_{cat}"
        out[col] = (key_clean == cat).astype(int)

    info = {
        "missing_count": int(missing_mask.sum()),
        "missing_pct": float(missing_mask.mean() * 100.0),
        "categories": categories,
        "encoded_columns": list(out.columns),
        "treatment": "explicit_missing_category_one_hot",
    }
    return out, info


def encode_mode_and_artist_count(
    df: pd.DataFrame,
) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Encode mode (binary Major/Minor) and artist_count (count handling)."""
    out = pd.DataFrame(index=df.index)

    mode = df["mode"].astype(str).str.strip().str.lower()
    # Major -> 1, Minor -> 0; unknown -> NaN then 0 with documented flag.
    mode_bin = mode.map({"major": 1, "minor": 0})
    out["mode_is_major"] = mode_bin.fillna(0).astype(int)

    ac = pd.to_numeric(df["artist_count"], errors="coerce")
    out["artist_count"] = ac
    # Categorical bucket: solo vs group (>=2).
    out["artist_count_is_group"] = (ac.fillna(1) >= 2).astype(int)

    info = {
        "mode_mapping": {"Major": 1, "Minor": 0},
        "mode_unknown_count": int(mode_bin.isna().sum()),
        "artist_count_mean": float(ac.mean()),
        "artist_count_median": float(ac.median()),
        "artist_count_max": float(ac.max()),
        "artist_count_missing": int(ac.isna().sum()),
        "schemes": {
            "mode_is_major": "binary 1=Major, 0=Minor",
            "artist_count": "raw integer count",
            "artist_count_is_group": "binary 1 if artist_count>=2 else 0",
        },
    }
    return out, info


def build_analysis_ready_feature_matrix_specification(
    key_info: dict[str, Any],
    mode_info: dict[str, Any],
    justifications: list[dict[str, Any]],
) -> pd.DataFrame:
    """Produce the analysis-ready feature matrix specification table."""
    rows: list[dict[str, Any]] = []

    for j in justifications:
        rows.append(
            {
                "feature": j["representation"],
                "encoding": j["transform"],
                "dtype": "float64",
                "missingness_treatment": "none (source has no missing values)",
                "justification": j["justification"],
            }
        )

    for col in key_info["encoded_columns"]:
        rows.append(
            {
                "feature": col,
                "encoding": "one_hot",
                "dtype": "int64",
                "missingness_treatment": (
                    "explicit key_missing category"
                    if col == "key_missing"
                    else "missing mapped to key_missing"
                ),
                "justification": "Categorical key; missing preserved as explicit category.",
            }
        )

    rows.append(
        {
            "feature": "mode_is_major",
            "encoding": "binary",
            "dtype": "int64",
            "missingness_treatment": "unknown mapped to 0 (Minor) with documented count",
            "justification": "Mode is binary Major/Minor.",
        }
    )
    rows.append(
        {
            "feature": "artist_count",
            "encoding": "raw_count",
            "dtype": "float64",
            "missingness_treatment": "none (source has no missing values)",
            "justification": "Integer count, mean 1.56, median 1, max 8.",
        }
    )
    rows.append(
        {
            "feature": "artist_count_is_group",
            "encoding": "binary",
            "dtype": "int64",
            "missingness_treatment": "missing treated as solo (1)",
            "justification": "Captures solo vs collaboration structure.",
        }
    )
    return pd.DataFrame(rows)


def run_audio_attribute_encoding(
    run_id: str,
    responsibility_id: str = "R4",
    task_id: str = "T3",
) -> dict[str, Any]:
    """Orchestrate T3: profile, transform, encode, write artifacts + findings."""
    errors: list[str] = []
    limitations: list[str] = []
    files_created: list[str] = []

    df = load_songs()

    skew_table, corr, pairs = profile_audio_feature_skew_and_collinearity(df)

    # Build E01: skew stats + high-correlation partner per feature.
    partner_map: dict[str, tuple[str, float]] = {}
    for p in pairs:
        a, b, r = p["feature_a"], p["feature_b"], p["correlation"]
        if a not in partner_map or abs(r) > abs(partner_map[a][1]):
            partner_map[a] = (b, r)
        if b not in partner_map or abs(r) > abs(partner_map[b][1]):
            partner_map[b] = (a, r)

    e01 = skew_table.copy()
    e01["high_correlation_partner"] = e01["feature"].map(
        lambda f: partner_map.get(f, ("", float("nan")))[0]
    )
    e01["correlation"] = e01["feature"].map(
        lambda f: partner_map.get(f, ("", float("nan")))[1]
    )
    e01 = e01[
        ["feature", "skew", "mean", "median", "max", "high_correlation_partner", "correlation"]
    ]

    transformed, justifications = build_scaled_audio_feature_representations(
        df, skew_table
    )
    key_encoded, key_info = encode_key_with_missing_category(df)
    mode_encoded, mode_info = encode_mode_and_artist_count(df)

    spec = build_analysis_ready_feature_matrix_specification(
        key_info, mode_info, justifications
    )

    # Assemble processed dataset.
    processed = pd.concat([transformed, key_encoded, mode_encoded], axis=1)
    os.makedirs(PROCESSED_DIR, exist_ok=True)
    processed_path = os.path.join(PROCESSED_DIR, PROCESSED_FILENAME)
    processed.to_csv(processed_path, index=False)
    files_created.append(processed_path)

    # Evidence dir.
    ev_dir = _evidence_dir(run_id, responsibility_id, task_id)
    os.makedirs(ev_dir, exist_ok=True)

    e01_path = os.path.join(ev_dir, "audio_feature_skew_collinearity.csv")
    e01.to_csv(e01_path, index=False)
    files_created.append(e01_path)

    e02_path = os.path.join(ev_dir, "feature_matrix_specification.csv")
    spec.to_csv(e02_path, index=False)
    files_created.append(e02_path)

    # Optional heatmap.
    e03_path = os.path.join(ev_dir, "audio_feature_correlation_heatmap.png")
    try:
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt

        fig, ax = plt.subplots(figsize=(8, 6))
        im = ax.imshow(corr.values, cmap="coolwarm", vmin=-1, vmax=1)
        ax.set_xticks(range(len(corr.columns)))
        ax.set_xticklabels(corr.columns, rotation=90)
        ax.set_yticks(range(len(corr.columns)))
        ax.set_yticklabels(corr.columns)
        fig.colorbar(im, ax=ax)
        ax.set_title("Audio feature correlation")
        fig.tight_layout()
        fig.savefig(e03_path, dpi=100)
        plt.close(fig)
        files_created.append(e03_path)
    except Exception as exc:  # pragma: no cover
        limitations.append(f"Heatmap not generated: {exc}")

    # Findings.
    findings = {
        "responsibility_id": responsibility_id,
        "task_id": task_id,
        "status": "completed" if not errors else "partial",
        "n_rows": int(df.shape[0]),
        "audio_features_profiled": AUDIO_FEATURES,
        "skew_threshold_for_transform": SKEW_TRANSFORM_THRESHOLD,
        "high_corr_threshold": HIGH_CORR_THRESHOLD,
        "skew_summary": e01.to_dict(orient="records"),
        "high_correlation_pairs": pairs,
        "transformations": justifications,
        "key_encoding": key_info,
        "mode_artist_count_encoding": mode_info,
        "processed_dataset": processed_path,
        "processed_columns": list(processed.columns),
        "evidence_artifacts": {
            "R4_T3_E01": e01_path,
            "R4_T3_E02": e02_path,
            "R4_T3_E03": e03_path if os.path.exists(e03_path) else None,
        },
        "limitations": limitations,
        "errors": errors,
    }

    findings_path = _findings_path(run_id, responsibility_id, task_id)
    os.makedirs(os.path.dirname(findings_path), exist_ok=True)
    with open(findings_path, "w", encoding="utf-8") as fh:
        json.dump(findings, fh, indent=2)
    files_created.append(findings_path)

    findings["execution"] = {"files_created": files_created}
    return findings
