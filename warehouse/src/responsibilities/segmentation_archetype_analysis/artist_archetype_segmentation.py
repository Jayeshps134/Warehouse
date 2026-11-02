"""T3: Artist-level archetype segmentation of Spotify songs (R5).

Aggregates songs by the full artist(s)_name string (each full string is one
group; multi-artist strings are NOT split), computes per-artist song counts,
mean/median platform indicators, and mean/median audio features, standardizes
the clustering features, selects k via silhouette score over k=2..10, fits
KMeans, and characterizes each archetype by size, representative artists,
output volume, numeric streams, platform performance, and audio profile.

Streams are EXCLUDED from cluster construction and used ONLY for post-cluster
characterization.

Outputs:
- output/runs/<run_id>/findings/R5_T3.json
- output/runs/<run_id>/evidence/R5_T3/artist_archetype_characterization.csv (E01)
- output/runs/<run_id>/evidence/R5_T3/silhouette_scores.csv (E02)
- output/runs/<run_id>/evidence/R5_T3/artist_group_assignments.csv (E03)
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
    _coerce_numeric,
    load_prepared_songs,
)

ARTIST_COLUMN = "artist(s)_name"

# Clustering features: song_count + platform indicator means + audio feature means.
PLATFORM_MEAN_COLUMNS = [f"{c}_mean" for c in PLATFORM_INDICATORS]
AUDIO_MEAN_COLUMNS = [f"{c.replace('%', 'pct')}_mean" for c in AUDIO_FEATURES]
CLUSTERING_FEATURES = ["song_count"] + PLATFORM_MEAN_COLUMNS + AUDIO_MEAN_COLUMNS

# Mapping raw audio-feature column -> required E01/E03 median/mean column name.
AUDIO_MEDIAN_MAP = {
    "bpm": "bpm_median",
    "danceability_%": "danceability_pct_median",
    "valence_%": "valence_pct_median",
    "energy_%": "energy_pct_median",
    "acousticness_%": "acousticness_pct_median",
    "instrumentalness_%": "instrumentalness_pct_median",
    "liveness_%": "liveness_pct_median",
    "speechiness_%": "speechiness_pct_median",
}

PLATFORM_MEDIAN_MAP = {
    "in_spotify_playlists": "in_spotify_playlists_median",
    "in_spotify_charts": "in_spotify_charts_median",
    "in_apple_playlists": "in_apple_playlists_median",
    "in_apple_charts": "in_apple_charts_median",
    "in_deezer_charts": "in_deezer_charts_median",
}

E01_COLUMNS = [
    "archetype_id",
    "archetype_size",
    "representative_artists",
    "song_count_median",
    "streams_median",
    "in_spotify_playlists_median",
    "in_spotify_charts_median",
    "in_apple_playlists_median",
    "in_apple_charts_median",
    "in_deezer_charts_median",
    "bpm_median",
    "danceability_pct_median",
    "valence_pct_median",
    "energy_pct_median",
    "acousticness_pct_median",
    "instrumentalness_pct_median",
    "liveness_pct_median",
    "speechiness_pct_median",
]

E03_COLUMNS = [
    "artist_name",
    "archetype_id",
    "song_count",
    "in_spotify_playlists_mean",
    "in_spotify_charts_mean",
    "in_apple_playlists_mean",
    "in_apple_charts_mean",
    "in_deezer_charts_mean",
    "bpm_mean",
    "danceability_pct_mean",
    "valence_pct_mean",
    "energy_pct_mean",
    "acousticness_pct_mean",
    "instrumentalness_pct_mean",
    "liveness_pct_mean",
    "speechiness_pct_mean",
]


def aggregate_songs_by_artist(df: pd.DataFrame) -> pd.DataFrame:
    """Aggregate songs by the full artist(s)_name string.

    Produces one row per artist group with song_count, mean/median of the five
    platform indicators, mean/median of the eight audio features, and
    mean/median numeric streams (streams used only for characterization).
    """
    work = df.copy()
    # Coerce streams to numeric (strip commas/whitespace) for characterization.
    work["streams"] = _coerce_numeric(work["streams"])

    grouped = work.groupby(ARTIST_COLUMN, dropna=False, sort=True)

    agg_spec: Dict[str, List[str]] = {"streams": ["mean", "median"]}
    for col in PLATFORM_INDICATORS:
        agg_spec[col] = ["mean", "median"]
    for col in AUDIO_FEATURES:
        agg_spec[col] = ["mean", "median"]

    agg = grouped.agg(agg_spec)
    # Flatten MultiIndex columns to <col>_mean / <col>_median.
    agg.columns = [f"{col}_{stat}" for col, stat in agg.columns]
    agg = agg.reset_index().rename(columns={ARTIST_COLUMN: "artist_name"})

    counts = grouped.size().reset_index(name="song_count")
    counts = counts.rename(columns={ARTIST_COLUMN: "artist_name"})

    result = counts.merge(agg, on="artist_name", how="left")
    # Rename %-based audio columns to pct-based names for E01/E03 contracts.
    rename_map = {}
    for col in AUDIO_FEATURES:
        if "%" in col:
            pct = col.replace("%", "pct")
            rename_map[f"{col}_mean"] = f"{pct}_mean"
            rename_map[f"{col}_median"] = f"{pct}_median"
    result = result.rename(columns=rename_map)
    result = result.sort_values("artist_name").reset_index(drop=True)
    return result


def select_artist_cluster_count(
    features: pd.DataFrame,
    candidate_k: List[int] | None = None,
) -> Tuple[int, List[Dict[str, float]]]:
    """Standardize clustering features and select k by highest silhouette score."""
    if candidate_k is None:
        candidate_k = clustering_utils.DEFAULT_CANDIDATE_K
    n_groups = len(features)
    bounded = [k for k in candidate_k if 2 <= k < n_groups]
    matrix, _ = clustering_utils.standardize_features(features, CLUSTERING_FEATURES)
    scores = clustering_utils.evaluate_silhouette_scores(matrix, bounded)
    best_k = clustering_utils.select_best_k(scores)
    return best_k, scores


def assign_artist_archetypes(
    features: pd.DataFrame,
    k: int,
) -> pd.DataFrame:
    """Fit KMeans on standardized clustering features and attach archetype_id."""
    matrix, _ = clustering_utils.standardize_features(features, CLUSTERING_FEATURES)
    model, labels = clustering_utils.fit_kmeans(matrix, k)
    assigned = features.copy()
    assigned["archetype_id"] = labels
    return assigned


def characterize_artist_archetypes(
    assignments: pd.DataFrame,
    top_n_artists: int = 5,
) -> pd.DataFrame:
    """Build per-archetype characterization (E01 columns)."""
    rows = []
    for arch_id in sorted(assignments["archetype_id"].unique()):
        subset = assignments[assignments["archetype_id"] == arch_id]
        # Representative artists: top by song_count then streams_median.
        reps = subset.sort_values(
            ["song_count", "streams_median"], ascending=[False, False]
        ).head(top_n_artists)["artist_name"].tolist()
        row: Dict[str, object] = {
            "archetype_id": int(arch_id),
            "archetype_size": int(len(subset)),
            "representative_artists": "; ".join(str(a) for a in reps),
            "song_count_median": float(subset["song_count"].median()),
            "streams_median": float(subset["streams_median"].median()),
        }
        for col, out_name in PLATFORM_MEDIAN_MAP.items():
            row[out_name] = float(subset[f"{col}_median"].median())
        for col, out_name in AUDIO_MEDIAN_MAP.items():
            pct_col = col.replace("%", "pct")
            row[out_name] = float(subset[f"{pct_col}_median"].median())
        rows.append(row)
    return pd.DataFrame(rows, columns=E01_COLUMNS)


def run_artist_archetype_segmentation(
    run_id: str = "spotify_plan_01",
    responsibility_id: str = "R5",
    task_id: str = "T3",
) -> Dict[str, object]:
    """Orchestrate T3: aggregate, cluster, characterize, write findings + evidence."""
    errors: List[str] = []
    limitations: List[str] = []

    df = load_prepared_songs()
    total_songs = int(len(df))
    n_unique_artists = int(df[ARTIST_COLUMN].nunique(dropna=False))
    artist_missing_pct = float(df[ARTIST_COLUMN].isna().mean() * 100.0)

    aggregated = aggregate_songs_by_artist(df)
    n_artist_groups = int(len(aggregated))

    best_k, scores = select_artist_cluster_count(aggregated)
    assigned = assign_artist_archetypes(aggregated, best_k)
    characterization = characterize_artist_archetypes(assigned)

    # Output paths.
    findings_dir = os.path.join("output", "runs", run_id, "findings")
    evidence_dir = os.path.join(
        "output", "runs", run_id, "evidence", f"{responsibility_id}_{task_id}"
    )
    os.makedirs(findings_dir, exist_ok=True)
    os.makedirs(evidence_dir, exist_ok=True)

    e01_path = os.path.join(evidence_dir, "artist_archetype_characterization.csv")
    e02_path = os.path.join(evidence_dir, "silhouette_scores.csv")
    e03_path = os.path.join(evidence_dir, "artist_group_assignments.csv")

    characterization.to_csv(e01_path, index=False)
    pd.DataFrame(scores, columns=["k", "silhouette_score"]).to_csv(e02_path, index=False)

    # E03: full artist-to-archetype assignment mapping.
    e03 = assigned.copy()
    e03["archetype_id"] = e03["archetype_id"].astype(int)
    e03 = e03.sort_values(["archetype_id", "artist_name"]).reset_index(drop=True)
    e03_out = e03[E03_COLUMNS]
    e03_out.to_csv(e03_path, index=False)

    archetype_sizes = {
        str(int(r["archetype_id"])): int(r["archetype_size"])
        for _, r in characterization.iterrows()
    }
    size_sum = int(characterization["archetype_size"].sum())

    # Per-archetype detail for the finding JSON.
    per_archetype = []
    for _, r in characterization.iterrows():
        arch_id = int(r["archetype_id"])
        subset = assigned[assigned["archetype_id"] == arch_id]
        per_archetype.append({
            "archetype_id": arch_id,
            "archetype_size": int(r["archetype_size"]),
            "representative_artists": r["representative_artists"],
            "song_count_median": float(r["song_count_median"]),
            "song_count_mean": float(subset["song_count"].mean()),
            "streams_median": float(r["streams_median"]),
            "streams_mean": float(subset["streams_mean"].mean()),
            "platform_medians": {
                out: float(r[out]) for out in PLATFORM_MEDIAN_MAP.values()
            },
            "audio_feature_medians": {
                out: float(r[out]) for out in AUDIO_MEDIAN_MAP.values()
            },
        })

    checks = [
        {"name": "total_songs_953", "passed": total_songs == 953, "details": f"total_songs={total_songs}"},
        {"name": "artist_groups_formed", "passed": n_artist_groups > 0, "details": f"n_artist_groups={n_artist_groups}, n_unique_artists={n_unique_artists}"},
        {"name": "archetype_sizes_sum_to_groups", "passed": size_sum == n_artist_groups, "details": f"sum={size_sum}, groups={n_artist_groups}"},
        {"name": "selected_k_in_range", "passed": 2 <= best_k <= 10, "details": f"selected_k={best_k}"},
        {"name": "e01_written", "passed": os.path.exists(e01_path), "details": e01_path},
        {"name": "e02_written", "passed": os.path.exists(e02_path), "details": e02_path},
        {"name": "e03_written", "passed": os.path.exists(e03_path), "details": e03_path},
        {"name": "e03_row_count_matches_groups", "passed": len(e03_out) == n_artist_groups, "details": f"e03_rows={len(e03_out)}, groups={n_artist_groups}"},
    ]

    finding = {
        "responsibility_id": responsibility_id,
        "task_id": task_id,
        "run_id": run_id,
        "status": "completed" if all(c["passed"] for c in checks) else "partial",
        "objective": "Identify artist-level success and style archetypes by aggregating songs by full artist(s)_name string and clustering artist-level features.",
        "method": {
            "grouping_key": ARTIST_COLUMN,
            "grouping_note": "Each full artist(s)_name string is one group; multi-artist strings are NOT split.",
            "features_used_for_clustering": CLUSTERING_FEATURES,
            "standardization": "StandardScaler (zero mean, unit variance)",
            "algorithm": "KMeans (n_init=10, random_state=42)",
            "k_selection": "silhouette score over candidate k=2..10 (bounded by number of artist groups); highest score selected",
            "excluded_from_clustering": ["streams"],
            "exclusion_statement": "Streams were EXCLUDED from cluster construction and used ONLY for post-cluster characterization.",
        },
        "n_songs_total": total_songs,
        "n_unique_artist_strings": n_unique_artists,
        "artist_missing_pct": artist_missing_pct,
        "n_artist_groups": n_artist_groups,
        "selected_k": best_k,
        "silhouette_scores": scores,
        "archetype_sizes": archetype_sizes,
        "archetype_size_sum": size_sum,
        "archetypes": per_archetype,
        "checks": checks,
        "limitations": limitations,
        "errors": errors,
        "evidence_artifacts": {
            "R5_T3_E01": e01_path,
            "R5_T3_E02": e02_path,
            "R5_T3_E03": e03_path,
        },
    }

    finding_path = os.path.join(findings_dir, f"{responsibility_id}_{task_id}.json")
    with open(finding_path, "w", encoding="utf-8") as fh:
        json.dump(finding, fh, indent=2)

    return {
        "finding_path": finding_path,
        "e01_path": e01_path,
        "e02_path": e02_path,
        "e03_path": e03_path,
        "selected_k": best_k,
        "n_artist_groups": n_artist_groups,
        "status": finding["status"],
    }
