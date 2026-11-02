"""Responsibility-local shared clustering helpers for R5 segmentation analysis.

Provides reusable helpers for feature standardization, silhouette-based
cluster-count selection, KMeans fitting, and segment-size/centroid summarization.
Reused by T1, T2, and T3. Clustering is performed only on audio features;
streams and platform indicators are never passed to these helpers for fitting.
"""
from __future__ import annotations

from typing import Dict, List, Sequence, Tuple

import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score
from sklearn.preprocessing import StandardScaler

DEFAULT_CANDIDATE_K: List[int] = list(range(2, 11))
DEFAULT_RANDOM_STATE = 42


def standardize_features(
    df: pd.DataFrame, feature_columns: Sequence[str]
) -> Tuple[np.ndarray, StandardScaler]:
    """Standardize the given feature columns (zero mean, unit variance).

    Returns the standardized matrix and the fitted scaler.
    """
    scaler = StandardScaler()
    matrix = scaler.fit_transform(df[list(feature_columns)].to_numpy(dtype=float))
    return matrix, scaler


def evaluate_silhouette_scores(
    matrix: np.ndarray,
    candidate_k: Sequence[int] = DEFAULT_CANDIDATE_K,
    random_state: int = DEFAULT_RANDOM_STATE,
) -> List[Dict[str, float]]:
    """Fit KMeans for each candidate k and compute the silhouette score.

    Returns a list of {k, silhouette_score} dicts in ascending k order.
    """
    n_samples = matrix.shape[0]
    results: List[Dict[str, float]] = []
    for k in candidate_k:
        if k < 2 or k >= n_samples:
            continue
        model = KMeans(n_clusters=k, random_state=random_state, n_init=10)
        labels = model.fit_predict(matrix)
        if len(set(labels)) < 2:
            continue
        score = float(silhouette_score(matrix, labels))
        results.append({"k": int(k), "silhouette_score": score})
    return results


def select_best_k(scores: Sequence[Dict[str, float]]) -> int:
    """Select the k with the highest silhouette score."""
    if not scores:
        raise ValueError("No silhouette scores available to select k.")
    best = max(scores, key=lambda row: row["silhouette_score"])
    return int(best["k"])


def fit_kmeans(
    matrix: np.ndarray,
    k: int,
    random_state: int = DEFAULT_RANDOM_STATE,
) -> Tuple[KMeans, np.ndarray]:
    """Fit KMeans with k clusters and return the model and labels."""
    model = KMeans(n_clusters=k, random_state=random_state, n_init=10)
    labels = model.fit_predict(matrix)
    return model, labels


def summarize_segments(
    df: pd.DataFrame,
    labels: np.ndarray,
    feature_columns: Sequence[str],
    centroid_matrix: np.ndarray,
) -> pd.DataFrame:
    """Build a per-segment summary with size, centroid, and median values.

    Centroid values come from the fitted KMeans centroids (in standardized
    space, inverse-transformed by the caller if needed). Median values are
    computed from the original feature columns. Segment ids are sorted.
    """
    work = df.copy()
    work["segment_id"] = labels
    rows = []
    for seg_id in sorted(work["segment_id"].unique()):
        subset = work[work["segment_id"] == seg_id]
        row = {"segment_id": int(seg_id), "segment_size": int(len(subset))}
        for idx, col in enumerate(feature_columns):
            row[f"{col}_centroid"] = float(centroid_matrix[seg_id][idx])
            row[f"{col}_median"] = float(subset[col].median())
        rows.append(row)
    return pd.DataFrame(rows)
