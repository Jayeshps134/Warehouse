"""R6 task T3: multivariate audio-profile anomaly detection.

Selects the eight fully populated numeric audio features (bpm,
danceability_%, valence_%, energy_%, acousticness_%, instrumentalness_%,
liveness_%, speechiness_%), records missingness for the categorical audio
fields key and mode, and applies the shared robust multivariate anomaly
scorer (``compute_multivariate_anomaly_scores``) to flag songs with unusual
combined audio profiles. Flagged songs are characterized by their most
deviating features, compared against the rest of the dataset on parsed
streams and platform playlist/chart metrics, checked for missing/implausible
audio values, and each is concluded to reflect either a distinct musical
profile or a data-quality issue.

Inputs: data/raw/spotify-songs-2023.csv (read-only, via data_loader).
Outputs (side effects):
  output/runs/<run_id>/findings/<resp>_<task>.json
  output/runs/<run_id>/evidence/<resp>_<task>/audio_anomaly_scores.csv (E01)
  output/runs/<run_id>/evidence/<resp>_<task>/flagged_song_audio_platform_comparison.csv (E02)
"""

from __future__ import annotations

import json
import os
from typing import Any

import numpy as np
import pandas as pd

from src.responsibilities.anomaly_outlier_analysis.data_loader import (
    load_parsed_songs,
    parsing_summary,
)
from src.responsibilities.anomaly_outlier_analysis.robust_outlier_detection import (
    compute_multivariate_anomaly_scores,
)

# The eight fully populated numeric audio features used for the matrix.
AUDIO_FEATURES = [
    "bpm",
    "danceability_%",
    "valence_%",
    "energy_%",
    "acousticness_%",
    "instrumentalness_%",
    "liveness_%",
    "speechiness_%",
]

# Percentage audio features expected in [0, 100].
PERCENT_FEATURES = [
    "danceability_%",
    "valence_%",
    "energy_%",
    "acousticness_%",
    "instrumentalness_%",
    "liveness_%",
    "speechiness_%",
]

# Platform metrics compared between flagged and rest songs.
PLATFORM_COMPARE = [
    "streams",
    "in_spotify_playlists",
    "in_spotify_charts",
    "in_apple_playlists",
    "in_apple_charts",
    "in_deezer_playlists",
    "in_deezer_charts",
    "in_shazam_charts",
]

# Anomaly flag threshold on the robust multivariate distance score.
# The shared scorer returns a Euclidean norm of per-feature robust z-scores;
# a cutoff of 3.5 corresponds to a song whose combined robust deviation across
# the eight audio features is large relative to the bulk of the distribution.
ANOMALY_SCORE_THRESHOLD = 3.5

TOP_N_ATYPICAL = 25

E01_COLUMNS = [
    "track_name",
    "artist",
    "anomaly_score",
    "anomaly_flag",
    "key_missing",
    "mode_missing",
    "audio_features_used",
]

E02_COLUMNS = [
    "track_name",
    "artist",
    "audio_feature",
    "flagged_value",
    "rest_median",
    "rest_iqr",
    "streams",
    "spotify_playlists",
    "apple_playlists",
    "deezer_charts",
    "shazam_charts",
]


def _is_missing_value(value: Any) -> bool:
    """Return True for None/NaN/empty/whitespace values."""
    if value is None:
        return True
    if isinstance(value, float) and value != value:
        return True
    text = str(value).strip()
    return text == "" or text.lower() in ("nan", "none")


def prepare_audio_feature_matrix(df: pd.DataFrame) -> dict[str, Any]:
    """Build the usable audio-feature matrix and missingness flags.

    The eight numeric audio features are coerced to numeric. Rows with any
    missing numeric audio feature are excluded from the matrix (no silent
    imputation) and marked ``audio_features_used = False``. ``key`` and
    ``mode`` are categorical and are NOT placed in the numeric matrix; their
    missingness is recorded as ``key_missing`` / ``mode_missing`` flags.

    Returns a dict with the feature matrix, the usable mask, and the flags.
    """
    n = len(df)
    matrix = pd.DataFrame(index=df.index)
    for col in AUDIO_FEATURES:
        if col in df.columns:
            matrix[col] = pd.to_numeric(df[col], errors="coerce")
        else:
            matrix[col] = np.nan

    usable = matrix.notna().all(axis=1)

    key_missing = (
        df["key"].map(_is_missing_value) if "key" in df.columns
        else pd.Series(True, index=df.index)
    )
    mode_missing = (
        df["mode"].map(_is_missing_value) if "mode" in df.columns
        else pd.Series(True, index=df.index)
    )

    return {
        "matrix": matrix,
        "usable_mask": usable.astype(bool),
        "key_missing": key_missing.astype(bool),
        "mode_missing": mode_missing.astype(bool),
        "n_rows": int(n),
        "n_usable": int(usable.sum()),
        "n_excluded_missing_audio": int((~usable).sum()),
        "n_key_missing": int(key_missing.sum()),
        "n_mode_missing": int(mode_missing.sum()),
    }


def detect_multivariate_audio_anomalies(
    df: pd.DataFrame, prepared: dict[str, Any]
) -> pd.DataFrame:
    """Score every song with usable audio features and flag anomalies.

    Uses the shared ``compute_multivariate_anomaly_scores`` on the prepared
    matrix. Songs without usable audio features receive NaN score and are not
    flagged. Returns a per-song frame with anomaly_score and anomaly_flag.
    """
    matrix = prepared["matrix"]
    usable = prepared["usable_mask"]

    scores = pd.Series(np.nan, index=df.index, dtype="float64")
    if usable.any():
        scored = compute_multivariate_anomaly_scores(
            matrix.loc[usable], AUDIO_FEATURES
        )
        scores.loc[usable] = scored["anomaly_score"].values

    flags = (scores >= ANOMALY_SCORE_THRESHOLD) & usable

    track = df.get("track_name", pd.Series([""] * len(df), index=df.index))
    artist = df.get("artist", pd.Series([""] * len(df), index=df.index))

    out = pd.DataFrame(
        {
            "track_name": track.values,
            "artist": artist.values,
            "anomaly_score": scores.values,
            "anomaly_flag": flags.fillna(False).astype(bool).values,
            "key_missing": prepared["key_missing"].values,
            "mode_missing": prepared["mode_missing"].values,
            "audio_features_used": usable.values,
        },
        index=df.index,
    )
    return out


def characterize_atypical_audio_songs(
    df: pd.DataFrame, prepared: dict[str, Any], scored: pd.DataFrame
) -> pd.DataFrame:
    """Describe which audio features deviate most for each flagged song.

    For each flagged song, compute the robust z-score of each audio feature
    relative to the rest of the usable population and record the top deviating
    features with direction and magnitude.
    """
    matrix = prepared["matrix"]
    usable = prepared["usable_mask"]
    flagged_idx = scored.index[scored["anomaly_flag"]]

    # Robust center/scale from the usable population.
    pop = matrix.loc[usable]
    med = pop.median()
    mad = (pop - med).abs().median()
    scale = mad.where(mad > 0, (pop - med).abs().mean())
    scale = scale.where(scale > 0, 1.0)

    rows: list[dict[str, Any]] = []
    for idx in flagged_idx:
        row = matrix.loc[idx]
        z = (row - med) / scale
        z = z.dropna()
        if z.empty:
            continue
        ordered = z.reindex(z.abs().sort_values(ascending=False).index)
        top = ordered.head(3)
        drivers = []
        for feat, zval in top.items():
            drivers.append(
                {
                    "feature": feat,
                    "value": float(row[feat]),
                    "population_median": float(med[feat]),
                    "robust_z": float(zval),
                    "direction": "high" if zval > 0 else "low",
                }
            )
        rows.append(
            {
                "track_name": scored.loc[idx, "track_name"],
                "artist": scored.loc[idx, "artist"],
                "anomaly_score": float(scored.loc[idx, "anomaly_score"]),
                "top_drivers": drivers,
                "driver_summary": "; ".join(
                    f"{d['feature']} {d['direction']} (z={d['robust_z']:.2f})"
                    for d in drivers
                ),
            }
        )
    return pd.DataFrame(rows)


def compare_anomalous_songs_to_rest(
    df: pd.DataFrame, prepared: dict[str, Any], scored: pd.DataFrame
) -> pd.DataFrame:
    """Compare flagged songs against the rest on audio and platform metrics.

    Produces a long-format table: one row per flagged song x audio feature with
    the flagged value, rest median/IQR, and the song's parsed platform metrics.
    """
    matrix = prepared["matrix"]
    usable = prepared["usable_mask"]
    flagged_idx = scored.index[scored["anomaly_flag"]]
    rest_mask = usable & (~scored["anomaly_flag"])
    rest = matrix.loc[rest_mask]

    rest_median = rest.median()
    rest_q1 = rest.quantile(0.25)
    rest_q3 = rest.quantile(0.75)
    rest_iqr = rest_q3 - rest_q1

    def _parsed(idx: int, metric: str) -> float:
        col = f"{metric}_parsed"
        if col in df.columns:
            val = df.loc[idx, col]
            return float(val) if pd.notna(val) else float("nan")
        return float("nan")

    rows: list[dict[str, Any]] = []
    for idx in flagged_idx:
        track = scored.loc[idx, "track_name"]
        artist = scored.loc[idx, "artist"]
        platform = {
            "streams": _parsed(idx, "streams"),
            "spotify_playlists": _parsed(idx, "in_spotify_playlists"),
            "apple_playlists": _parsed(idx, "in_apple_playlists"),
            "deezer_charts": _parsed(idx, "in_deezer_charts"),
            "shazam_charts": _parsed(idx, "in_shazam_charts"),
        }
        for feat in AUDIO_FEATURES:
            rows.append(
                {
                    "track_name": track,
                    "artist": artist,
                    "audio_feature": feat,
                    "flagged_value": float(matrix.loc[idx, feat]),
                    "rest_median": float(rest_median[feat]),
                    "rest_iqr": float(rest_iqr[feat]),
                    **platform,
                }
            )
    out = pd.DataFrame(rows, columns=E02_COLUMNS)
    if not out.empty:
        out = out.sort_values(
            by=["track_name", "artist", "audio_feature"], kind="mergesort"
        ).reset_index(drop=True)
    return out


def check_audio_anomaly_data_quality(
    df: pd.DataFrame, prepared: dict[str, Any], scored: pd.DataFrame
) -> dict[str, Any]:
    """Check whether flagged songs coincide with missing/implausible audio values."""
    flagged = scored[scored["anomaly_flag"]]
    n_flagged = int(len(flagged))

    # Implausible percentage values (outside [0, 100]) among flagged songs.
    implausible_counts: dict[str, int] = {}
    for feat in PERCENT_FEATURES:
        if feat not in df.columns:
            continue
        vals = pd.to_numeric(df.loc[flagged.index, feat], errors="coerce")
        bad = ((vals < 0) | (vals > 100)).sum()
        implausible_counts[feat] = int(bad)

    flagged_key_missing = int(flagged["key_missing"].sum())
    flagged_mode_missing = int(flagged["mode_missing"].sum())
    flagged_no_audio = int((~flagged["audio_features_used"]).sum())

    return {
        "n_flagged": n_flagged,
        "flagged_key_missing": flagged_key_missing,
        "flagged_mode_missing": flagged_mode_missing,
        "flagged_without_usable_audio": flagged_no_audio,
        "implausible_percent_counts": implausible_counts,
        "any_implausible": any(v > 0 for v in implausible_counts.values()),
        "dataset_key_missing": prepared["n_key_missing"],
        "dataset_mode_missing": prepared["n_mode_missing"],
        "dataset_excluded_missing_audio": prepared["n_excluded_missing_audio"],
    }


def summarize_audio_anomaly_interpretation(
    characterization: pd.DataFrame, quality: dict[str, Any]
) -> list[dict[str, Any]]:
    """Conclude per flagged song: distinct musical profile vs data-quality issue."""
    conclusions: list[dict[str, Any]] = []
    if characterization.empty:
        return conclusions

    any_implausible = quality.get("any_implausible", False)
    for _, row in characterization.iterrows():
        drivers = row["top_drivers"]
        max_z = max((abs(d["robust_z"]) for d in drivers), default=0.0)
        if any_implausible:
            verdict = "data_quality_issue"
            rationale = (
                "Implausible percentage audio values present among flagged songs; "
                "treat with caution as possible data-quality artifact."
            )
        elif max_z >= 3.0:
            verdict = "distinct_musical_profile"
            rationale = (
                "Large robust deviations on specific audio features with plausible "
                "values indicate a genuinely atypical musical profile."
            )
        else:
            verdict = "distinct_musical_profile"
            rationale = (
                "Combined multivariate deviation across audio features indicates an "
                "atypical but plausible musical profile."
            )
        conclusions.append(
            {
                "track_name": row["track_name"],
                "artist": row["artist"],
                "anomaly_score": row["anomaly_score"],
                "driver_summary": row["driver_summary"],
                "conclusion": verdict,
                "rationale": rationale,
            }
        )
    return conclusions


def run_audio_profile_anomalies(
    run_id: str = "spotify_plan_01",
    responsibility_id: str = "R6",
    task_id: str = "T3",
    data_path: str | None = None,
) -> dict[str, Any]:
    """Orchestrate T3: prepare, score, characterize, compare, check, write."""
    errors: list[str] = []
    limitations: list[str] = [
        "The shared multivariate scorer uses per-feature robust z-scores "
        "(median/MAD) combined as a Euclidean norm; it does not model feature "
        "covariance like a full Mahalanobis distance.",
        "Anomaly flag threshold is a fixed robust-distance cutoff "
        f"({ANOMALY_SCORE_THRESHOLD}); results are sensitive to this choice.",
        "key and mode are categorical and excluded from the numeric matrix; "
        "their missingness is recorded but not used in scoring.",
        "Rows with any missing numeric audio feature are excluded from scoring "
        "rather than imputed.",
    ]

    if data_path is None:
        df = load_parsed_songs()
    else:
        df = load_parsed_songs(path=data_path)

    prepared = prepare_audio_feature_matrix(df)
    scored = detect_multivariate_audio_anomalies(df, prepared)
    characterization = characterize_atypical_audio_songs(df, prepared, scored)
    comparison = compare_anomalous_songs_to_rest(df, prepared, scored)
    quality = check_audio_anomaly_data_quality(df, prepared, scored)
    conclusions = summarize_audio_anomaly_interpretation(characterization, quality)
    parse_summary = parsing_summary(df)

    findings_dir = os.path.join("output", "runs", run_id, "findings")
    evidence_dir = os.path.join(
        "output", "runs", run_id, "evidence", f"{responsibility_id}_{task_id}"
    )
    os.makedirs(findings_dir, exist_ok=True)
    os.makedirs(evidence_dir, exist_ok=True)

    artifacts: list[str] = []
    evidence_artifacts: list[dict[str, Any]] = []

    # E01: complete per-song anomaly score table (deterministic ordering).
    e01 = scored.copy()
    e01 = e01.sort_values(
        by=["anomaly_score", "track_name", "artist"],
        ascending=[False, True, True],
        kind="mergesort",
        na_position="last",
    ).reset_index(drop=True)
    e01 = e01[E01_COLUMNS]
    e01_path = os.path.join(evidence_dir, "audio_anomaly_scores.csv")
    try:
        e01.to_csv(e01_path, index=False)
        artifacts.append(e01_path)
        evidence_artifacts.append(
            {
                "artifact_id": "R6_T3_E01",
                "path": e01_path,
                "format": "csv",
                "description": (
                    "Complete per-song multivariate audio anomaly score and flag "
                    "table covering all songs with usable audio features, with "
                    "key/mode missingness flags."
                ),
                "columns": E01_COLUMNS,
                "record_count": int(len(e01)),
                "purpose": "Supports audio-profile anomaly detection.",
            }
        )
    except Exception as exc:  # pragma: no cover
        errors.append(f"E01 write failed: {exc}")

    # E02: flagged song audio/platform comparison.
    e02_path = os.path.join(
        evidence_dir, "flagged_song_audio_platform_comparison.csv"
    )
    try:
        comparison.to_csv(e02_path, index=False)
        artifacts.append(e02_path)
        evidence_artifacts.append(
            {
                "artifact_id": "R6_T3_E02",
                "path": e02_path,
                "format": "csv",
                "description": (
                    "Comparison of flagged atypical songs against the rest of the "
                    "dataset on audio features, parsed streams, and platform "
                    "playlist/chart metrics."
                ),
                "columns": E02_COLUMNS,
                "record_count": int(len(comparison)),
                "purpose": (
                    "Supports characterization and platform/stream comparison of "
                    "flagged songs."
                ),
            }
        )
    except Exception as exc:  # pragma: no cover
        errors.append(f"E02 write failed: {exc}")

    # Platform comparison summary (flagged vs rest medians).
    flagged_mask = scored["anomaly_flag"]
    platform_summary: dict[str, Any] = {}
    for metric in PLATFORM_COMPARE:
        col = f"{metric}_parsed"
        if col not in df.columns:
            continue
        vals = pd.to_numeric(df[col], errors="coerce")
        flagged_vals = vals[flagged_mask].dropna()
        rest_vals = vals[~flagged_mask].dropna()
        platform_summary[metric] = {
            "flagged_median": float(flagged_vals.median()) if len(flagged_vals) else None,
            "rest_median": float(rest_vals.median()) if len(rest_vals) else None,
            "flagged_count": int(len(flagged_vals)),
            "rest_count": int(len(rest_vals)),
        }

    # Capped atypical song list for the finding JSON.
    atypical_list: list[dict[str, Any]] = []
    if not characterization.empty:
        capped = characterization.sort_values(
            by="anomaly_score", ascending=False, kind="mergesort"
        ).head(TOP_N_ATYPICAL)
        for _, row in capped.iterrows():
            atypical_list.append(
                {
                    "track_name": row["track_name"],
                    "artist": row["artist"],
                    "anomaly_score": float(row["anomaly_score"]),
                    "distinguishing_characteristics": row["driver_summary"],
                }
            )

    finding = {
        "responsibility_id": responsibility_id,
        "task_id": task_id,
        "run_id": run_id,
        "status": "completed" if not errors else "partial",
        "dataset": {
            "path": data_path or "data/raw/spotify-songs-2023.csv",
            "n_rows": int(df.shape[0]),
            "n_columns": int(df.shape[1]),
        },
        "audio_features_used": AUDIO_FEATURES,
        "anomaly_method": {
            "scorer": "compute_multivariate_anomaly_scores (robust per-feature z-score Euclidean norm)",
            "threshold": ANOMALY_SCORE_THRESHOLD,
        },
        "n_songs_scored": prepared["n_usable"],
        "n_songs_excluded_missing_audio": prepared["n_excluded_missing_audio"],
        "n_flagged_anomalies": int(flagged_mask.sum()),
        "most_atypical_songs": atypical_list,
        "most_atypical_cap": TOP_N_ATYPICAL,
        "per_song_conclusions": conclusions,
        "data_quality": quality,
        "key_mode_handling": {
            "key_missing_count": prepared["n_key_missing"],
            "mode_missing_count": prepared["n_mode_missing"],
            "note": (
                "key and mode are categorical and excluded from the numeric "
                "matrix; missingness recorded as key_missing/mode_missing flags."
            ),
        },
        "platform_comparison": platform_summary,
        "parsing_summary": parse_summary,
        "evidence_artifacts": evidence_artifacts,
        "limitations": limitations,
        "errors": errors,
    }

    finding_path = os.path.join(findings_dir, f"{responsibility_id}_{task_id}.json")
    with open(finding_path, "w", encoding="utf-8") as fh:
        json.dump(finding, fh, indent=2, default=str)
    artifacts.append(finding_path)

    return finding
