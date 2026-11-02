"""T1: Audio-profile segmentation of Spotify songs (R5).

Standardizes the eight fully populated audio features, selects k via silhouette
score over k=2..10, fits KMeans on audio features only, and characterizes each
segment by size, centroid/median audio features, numeric streams, platform
indicators, and release year/month summaries. Streams and platform indicators
are NEVER used to form clusters; they are used only for post-cluster
characterization.

Outputs:
- output/runs/<run_id>/findings/R5_T1.json
- output/runs/<run_id>/evidence/R5_T1/audio_segment_characterization.csv (E01)
- output/runs/<run_id>/evidence/R5_T1/silhouette_scores.csv (E02)
- output/runs/<run_id>/evidence/R5_T1/audio_segment_sizes.png (E03, optional)
"""
from __future__ import annotations

import json
import os
from typing import Dict, List, Tuple

import numpy as np
import pandas as pd

from src.responsibilities.segmentation_archetype_analysis import clustering_utils
from src.responsibilities.segmentation_archetype_analysis.data_loader import (
    AUDIO_FEATURES,
    PLATFORM_INDICATORS,
    get_complete_audio_feature_frame,
    load_prepared_songs,
)

# Mapping from raw audio-feature column to the required centroid column name.
CENTROID_COLUMN_MAP = {
    "bpm": "bpm_centroid",
    "danceability_%": "danceability_pct_centroid",
    "valence_%": "valence_pct_centroid",
    "energy_%": "energy_pct_centroid",
    "acousticness_%": "acousticness_pct_centroid",
    "instrumentalness_%": "instrumentalness_pct_centroid",
    "liveness_%": "liveness_pct_centroid",
    "speechiness_%": "speechiness_pct_centroid",
}

PLATFORM_MEDIAN_MAP = {
    "in_spotify_playlists": "in_spotify_playlists_median",
    "in_spotify_charts": "in_spotify_charts_median",
    "in_apple_playlists": "in_apple_playlists_median",
    "in_apple_charts": "in_apple_charts_median",
    "in_deezer_charts": "in_deezer_charts_median",
}

E01_COLUMNS = [
    "segment_id",
    "segment_size",
    "bpm_centroid",
    "danceability_pct_centroid",
    "valence_pct_centroid",
    "energy_pct_centroid",
    "acousticness_pct_centroid",
    "instrumentalness_pct_centroid",
    "liveness_pct_centroid",
    "speechiness_pct_centroid",
    "streams_median",
    "in_spotify_playlists_median",
    "in_spotify_charts_median",
    "in_apple_playlists_median",
    "in_apple_charts_median",
    "in_deezer_charts_median",
    "released_year_median",
    "released_month_median",
]


def select_audio_feature_cluster_count(
    df: pd.DataFrame,
    candidate_k: List[int] | None = None,
) -> Tuple[int, List[Dict[str, float]]]:
    """Standardize audio features and select k by highest silhouette score."""
    if candidate_k is None:
        candidate_k = clustering_utils.DEFAULT_CANDIDATE_K
    matrix, _ = clustering_utils.standardize_features(df, AUDIO_FEATURES)
    scores = clustering_utils.evaluate_silhouette_scores(matrix, candidate_k)
    best_k = clustering_utils.select_best_k(scores)
    return best_k, scores


def assign_audio_profile_segments(
    df: pd.DataFrame,
    k: int,
) -> Tuple[pd.DataFrame, object, np.ndarray]:
    """Fit KMeans on standardized audio features only and assign segment_id."""
    matrix, scaler = clustering_utils.standardize_features(df, AUDIO_FEATURES)
    model, labels = clustering_utils.fit_kmeans(matrix, k)
    # Inverse-transform centroids back to original feature space.
    centroids_original = scaler.inverse_transform(model.cluster_centers_)
    assigned = df.copy()
    assigned["segment_id"] = labels
    return assigned, model, centroids_original


def characterize_audio_profile_segments(
    assigned: pd.DataFrame,
    centroids_original: np.ndarray,
) -> pd.DataFrame:
    """Build per-segment characterization (E01 columns)."""
    rows = []
    for seg_id in sorted(assigned["segment_id"].unique()):
        subset = assigned[assigned["segment_id"] == seg_id]
        row: Dict[str, object] = {
            "segment_id": int(seg_id),
            "segment_size": int(len(subset)),
        }
        for idx, col in enumerate(AUDIO_FEATURES):
            row[CENTROID_COLUMN_MAP[col]] = float(centroids_original[seg_id][idx])
        row["streams_median"] = float(subset["streams"].median())
        for col, out_name in PLATFORM_MEDIAN_MAP.items():
            row[out_name] = float(subset[col].median())
        row["released_year_median"] = float(subset["released_year"].median())
        row["released_month_median"] = float(subset["released_month"].median())
        rows.append(row)
    return pd.DataFrame(rows, columns=E01_COLUMNS)


def _median_audio_features(assigned: pd.DataFrame) -> Dict[str, Dict[str, float]]:
    """Per-segment median audio-feature values keyed by segment id."""
    out: Dict[str, Dict[str, float]] = {}
    for seg_id in sorted(assigned["segment_id"].unique()):
        subset = assigned[assigned["segment_id"] == seg_id]
        out[str(int(seg_id))] = {
            col: float(subset[col].median()) for col in AUDIO_FEATURES
        }
    return out


def run_audio_profile_segmentation(
    run_id: str = "spotify_plan_01",
    responsibility_id: str = "R5",
    task_id: str = "T1",
) -> Dict[str, object]:
    """Orchestrate T1: load, cluster, characterize, write findings + evidence."""
    errors: List[str] = []
    limitations: List[str] = []

    df = load_prepared_songs()
    total_songs = int(len(df))
    complete = get_complete_audio_feature_frame(df)
    n_complete = int(len(complete))

    # Confirm streams/platform numeric coercion.
    streams_numeric = bool(pd.api.types.is_numeric_dtype(df["streams"]))
    platform_numeric = all(
        pd.api.types.is_numeric_dtype(df[c]) for c in PLATFORM_INDICATORS
    )

    best_k, scores = select_audio_feature_cluster_count(complete)
    assigned, model, centroids_original = assign_audio_profile_segments(complete, best_k)
    characterization = characterize_audio_profile_segments(assigned, centroids_original)
    medians = _median_audio_features(assigned)

    # Output paths.
    findings_dir = os.path.join("output", "runs", run_id, "findings")
    evidence_dir = os.path.join("output", "runs", run_id, "evidence", f"{responsibility_id}_{task_id}")
    os.makedirs(findings_dir, exist_ok=True)
    os.makedirs(evidence_dir, exist_ok=True)

    e01_path = os.path.join(evidence_dir, "audio_segment_characterization.csv")
    e02_path = os.path.join(evidence_dir, "silhouette_scores.csv")
    characterization.to_csv(e01_path, index=False)
    pd.DataFrame(scores, columns=["k", "silhouette_score"]).to_csv(e02_path, index=False)

    # Optional E03 bar chart.
    e03_path = os.path.join(evidence_dir, "audio_segment_sizes.png")
    e03_created = False
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt

        fig, ax = plt.subplots(figsize=(8, 5))
        ax.bar(
            characterization["segment_id"].astype(str),
            characterization["segment_size"],
            color="#4C72B0",
        )
        ax.set_xlabel("Audio-profile segment")
        ax.set_ylabel("Number of songs")
        ax.set_title("Audio-profile segment sizes")
        fig.tight_layout()
        fig.savefig(e03_path, dpi=120)
        plt.close(fig)
        e03_created = True
    except Exception as exc:  # pragma: no cover - optional artifact
        limitations.append(f"E03 bar chart not created: {exc}")

    segment_sizes = {
        str(int(r["segment_id"])): int(r["segment_size"])
        for _, r in characterization.iterrows()
    }
    size_sum = int(characterization["segment_size"].sum())

    # Per-segment streams/platform/release summaries for the finding JSON.
    per_segment = []
    for _, r in characterization.iterrows():
        per_segment.append({
            "segment_id": int(r["segment_id"]),
            "segment_size": int(r["segment_size"]),
            "centroids": {CENTROID_COLUMN_MAP[c]: float(r[CENTROID_COLUMN_MAP[c]]) for c in AUDIO_FEATURES},
            "medians": medians[str(int(r["segment_id"]))],
            "streams_median": float(r["streams_median"]),
            "platform_medians": {out: float(r[out]) for out in PLATFORM_MEDIAN_MAP.values()},
            "released_year_median": float(r["released_year_median"]),
            "released_month_median": float(r["released_month_median"]),
        })

    checks = [
        {"name": "total_songs_953", "passed": total_songs == 953, "details": f"total_songs={total_songs}"},
        {"name": "audio_features_complete", "passed": n_complete == total_songs, "details": f"complete={n_complete}, total={total_songs}"},
        {"name": "streams_numeric", "passed": streams_numeric, "details": f"streams dtype numeric={streams_numeric}"},
        {"name": "platform_indicators_numeric", "passed": platform_numeric, "details": f"all five numeric={platform_numeric}"},
        {"name": "segment_sizes_sum_to_complete", "passed": size_sum == n_complete, "details": f"sum={size_sum}, complete={n_complete}"},
        {"name": "selected_k_in_range", "passed": 2 <= best_k <= 10, "details": f"selected_k={best_k}"},
        {"name": "e01_written", "passed": os.path.exists(e01_path), "details": e01_path},
        {"name": "e02_written", "passed": os.path.exists(e02_path), "details": e02_path},
    ]

    finding = {
        "responsibility_id": responsibility_id,
        "task_id": task_id,
        "run_id": run_id,
        "status": "completed" if all(c["passed"] for c in checks) else "partial",
        "objective": "Identify distinct audio-profile segments and characterize them by popularity, platform presence, and release characteristics.",
        "method": {
            "features_used_for_clustering": AUDIO_FEATURES,
            "standardization": "StandardScaler (zero mean, unit variance)",
            "algorithm": "KMeans (n_init=10, random_state=42)",
            "k_selection": "silhouette score over candidate k=2..10; highest score selected",
            "excluded_from_clustering": ["streams"] + PLATFORM_INDICATORS,
            "exclusion_statement": "Streams and platform indicators (in_spotify_playlists, in_spotify_charts, in_apple_playlists, in_apple_charts, in_deezer_charts) were EXCLUDED from cluster construction and used ONLY for post-cluster characterization.",
        },
        "selected_k": best_k,
        "silhouette_scores": scores,
        "n_songs_total": total_songs,
        "n_songs_complete_audio_features": n_complete,
        "segment_sizes": segment_sizes,
        "segment_size_sum": size_sum,
        "segments": per_segment,
        "checks": checks,
        "limitations": limitations,
        "errors": errors,
        "evidence_artifacts": {
            "R5_T1_E01": e01_path,
            "R5_T1_E02": e02_path,
            "R5_T1_E03": e03_path if e03_created else None,
        },
    }

    finding_path = os.path.join(findings_dir, f"{responsibility_id}_{task_id}.json")
    with open(finding_path, "w", encoding="utf-8") as fh:
        json.dump(finding, fh, indent=2)

    return {
        "finding_path": finding_path,
        "e01_path": e01_path,
        "e02_path": e02_path,
        "e03_path": e03_path if e03_created else None,
        "selected_k": best_k,
        "status": finding["status"],
    }
