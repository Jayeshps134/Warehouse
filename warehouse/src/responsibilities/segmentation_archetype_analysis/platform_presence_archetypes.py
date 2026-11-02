"""R5 T2: platform-presence archetypes from the five numeric cross-platform indicators.

Standardizes the five numeric platform indicators (in_spotify_playlists,
in_spotify_charts, in_apple_playlists, in_apple_charts, in_deezer_charts),
selects a KMeans cluster count via silhouette score over a documented candidate
k range, assigns each song to a platform-presence archetype, and characterizes
each archetype by size, platform indicators, numeric streams, audio features,
and release year/month.

Streams are used ONLY for post-cluster characterization, never for clustering.
in_deezer_playlists and in_shazam_charts are excluded (string dtype / missingness).

Outputs (side effects):
- output/runs/<run_id>/evidence/R5_T2/platform_archetype_characterization.csv
- output/runs/<run_id>/evidence/R5_T2/silhouette_scores.csv
- output/runs/<run_id>/findings/R5_T2.json
"""
from __future__ import annotations

import json
import os
from typing import Dict, List, Sequence, Tuple

import numpy as np
import pandas as pd

from src.responsibilities.segmentation_archetype_analysis import clustering_utils
from src.responsibilities.segmentation_archetype_analysis.data_loader import (
    AUDIO_FEATURES,
    PLATFORM_INDICATORS,
    _coerce_numeric,
    load_prepared_songs,
)

# The five numeric platform indicators used for clustering.
CLUSTER_INDICATORS: List[str] = list(PLATFORM_INDICATORS)

# Candidate k range for silhouette-based selection.
CANDIDATE_K: List[int] = list(range(2, 11))

# Audio features characterized per archetype (same eight as T1).
CHARACTERIZATION_AUDIO_FEATURES: List[str] = list(AUDIO_FEATURES)

# Required evidence column names (exact).
CHARACTERIZATION_COLUMNS: List[str] = [
    "archetype_id",
    "archetype_size",
    "in_spotify_playlists_median",
    "in_spotify_charts_median",
    "in_apple_playlists_median",
    "in_apple_charts_median",
    "in_deezer_charts_median",
    "streams_median",
    "bpm_median",
    "danceability_pct_median",
    "valence_pct_median",
    "energy_pct_median",
    "acousticness_pct_median",
    "instrumentalness_pct_median",
    "liveness_pct_median",
    "speechiness_pct_median",
    "released_year_median",
    "released_month_median",
]


def _complete_indicator_mask(df: pd.DataFrame) -> pd.Series:
    """Boolean mask of rows with complete numeric values for all five indicators."""
    return df[CLUSTER_INDICATORS].notna().all(axis=1)


def select_platform_indicator_cluster_count(
    df: pd.DataFrame,
    candidate_k: Sequence[int] = CANDIDATE_K,
) -> Tuple[int, pd.DataFrame]:
    """Standardize the five indicators and select k via silhouette score.

    Returns (selected_k, silhouette_table) where silhouette_table has columns
    [k, silhouette_score] sorted by k ascending.
    """
    complete = df.loc[_complete_indicator_mask(df)].copy()
    matrix, _ = clustering_utils.standardize_features(complete, CLUSTER_INDICATORS)
    scores = clustering_utils.evaluate_silhouette_scores(matrix, candidate_k)
    if not scores:
        raise ValueError("No silhouette scores could be computed for candidate k range.")
    selected_k = clustering_utils.select_best_k(scores)
    table = pd.DataFrame(scores, columns=["k", "silhouette_score"]).sort_values(
        "k"
    ).reset_index(drop=True)
    return int(selected_k), table


def assign_platform_presence_archetypes(
    df: pd.DataFrame,
    k: int,
) -> Tuple[pd.DataFrame, Dict[str, int]]:
    """Fit KMeans on the standardized five indicators and assign archetype_id.

    Restricts to rows with complete numeric values for all five indicators.
    Returns (assigned_frame, counts) where counts has included/excluded/total.
    """
    mask = _complete_indicator_mask(df)
    included = df.loc[mask].copy()
    excluded_count = int((~mask).sum())
    matrix, _ = clustering_utils.standardize_features(included, CLUSTER_INDICATORS)
    _, labels = clustering_utils.fit_kmeans(matrix, k)
    included["archetype_id"] = labels.astype(int)
    counts = {
        "total": int(len(df)),
        "included": int(len(included)),
        "excluded": excluded_count,
    }
    return included, counts


def characterize_platform_presence_archetypes(
    assigned: pd.DataFrame,
) -> pd.DataFrame:
    """Build the per-archetype characterization table (required columns).

    Streams are coerced to numeric here (post-cluster characterization only).
    """
    work = assigned.copy()
    work["streams"] = _coerce_numeric(work["streams"])

    rows = []
    for archetype_id in sorted(work["archetype_id"].unique()):
        subset = work[work["archetype_id"] == archetype_id]
        row = {
            "archetype_id": int(archetype_id),
            "archetype_size": int(len(subset)),
        }
        for col in CLUSTER_INDICATORS:
            row[f"{col}_median"] = float(subset[col].median())
        row["streams_median"] = float(subset["streams"].median())
        for col in CHARACTERIZATION_AUDIO_FEATURES:
            safe = col.replace("%", "pct")
            row[f"{safe}_median"] = float(subset[col].median())
        row["released_year_median"] = float(subset["released_year"].median())
        row["released_month_median"] = float(subset["released_month"].median())
        rows.append(row)

    table = pd.DataFrame(rows)
    # Enforce exact required column order.
    table = table[CHARACTERIZATION_COLUMNS].sort_values("archetype_id").reset_index(
        drop=True
    )
    return table


def run_platform_presence_archetypes(
    run_id: str,
    responsibility_id: str = "R5",
    task_id: str = "T2",
) -> dict:
    """Orchestrate T2: select k, assign archetypes, characterize, write artifacts."""
    df = load_prepared_songs()

    selected_k, silhouette_table = select_platform_indicator_cluster_count(df)
    assigned, counts = assign_platform_presence_archetypes(df, selected_k)
    characterization = characterize_platform_presence_archetypes(assigned)

    evidence_dir = os.path.join(
        "output", "runs", run_id, "evidence", f"{responsibility_id}_{task_id}"
    )
    findings_dir = os.path.join("output", "runs", run_id, "findings")
    os.makedirs(evidence_dir, exist_ok=True)
    os.makedirs(findings_dir, exist_ok=True)

    char_path = os.path.join(evidence_dir, "platform_archetype_characterization.csv")
    sil_path = os.path.join(evidence_dir, "silhouette_scores.csv")
    characterization.to_csv(char_path, index=False)
    silhouette_table.to_csv(sil_path, index=False)

    # Per-archetype median/mean platform indicators for the finding JSON.
    per_archetype = []
    for archetype_id in sorted(assigned["archetype_id"].unique()):
        subset = assigned[assigned["archetype_id"] == archetype_id]
        per_archetype.append(
            {
                "archetype_id": int(archetype_id),
                "size": int(len(subset)),
                "platform_indicators_median": {
                    col: float(subset[col].median()) for col in CLUSTER_INDICATORS
                },
                "platform_indicators_mean": {
                    col: float(subset[col].mean()) for col in CLUSTER_INDICATORS
                },
            }
        )

    finding = {
        "responsibility_id": responsibility_id,
        "task_id": task_id,
        "status": "completed",
        "selected_number_of_archetypes": int(selected_k),
        "candidate_k_range": [int(min(CANDIDATE_K)), int(max(CANDIDATE_K))],
        "silhouette_scores": [
            {"k": int(r["k"]), "silhouette_score": float(r["silhouette_score"])}
            for _, r in silhouette_table.iterrows()
        ],
        "clustering_columns_used": list(CLUSTER_INDICATORS),
        "clustering_columns_excluded": ["in_deezer_playlists", "in_shazam_charts"],
        "streams_usage": "streams used only for post-cluster characterization, not clustering",
        "song_counts": counts,
        "per_archetype": per_archetype,
        "archetype_sizes_sum": int(characterization["archetype_size"].sum()),
        "characterization": characterization.to_dict(orient="records"),
        "evidence_artifacts": [
            {
                "artifact_id": "R5_T2_E01",
                "path": char_path,
                "format": "csv",
                "description": (
                    "Per-archetype characterization table covering every "
                    "platform-presence archetype: size, median platform "
                    "indicators, numeric streams summary, median audio "
                    "features, and release year/month summaries."
                ),
                "columns": list(CHARACTERIZATION_COLUMNS),
                "record_count": int(len(characterization)),
                "purpose": (
                    "Detailed per-archetype evidence supporting the "
                    "platform-presence archetype conclusions."
                ),
            },
            {
                "artifact_id": "R5_T2_E02",
                "path": sil_path,
                "format": "csv",
                "description": (
                    "Silhouette score for each candidate cluster count "
                    "evaluated during k selection."
                ),
                "columns": ["k", "silhouette_score"],
                "record_count": int(len(silhouette_table)),
                "purpose": (
                    "Documents the internal criterion used to select the "
                    "number of platform-presence archetypes."
                ),
            },
        ],
    }

    finding_path = os.path.join(findings_dir, f"{responsibility_id}_{task_id}.json")
    with open(finding_path, "w", encoding="utf-8") as fh:
        json.dump(finding, fh, indent=2)

    return finding
