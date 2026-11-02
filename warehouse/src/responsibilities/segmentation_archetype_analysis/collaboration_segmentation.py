"""R5 T4: collaboration-group segmentation of songs by artist_count.

Segments songs into interpretable collaboration groups (solo = 1 artist,
two_artist = 2, three_or_more = >=3) and reports descriptive statistics per
group: song counts, streams (median/mean), platform indicator medians, release
year/month distributions, and audio-feature medians. This is a descriptive
segmentation task, not a clustering task.

Inputs: prepared songs DataFrame from data_loader.load_prepared_songs.
Outputs: findings JSON and evidence CSV/PNG under output/runs/<run_id>/.
"""
from __future__ import annotations

import json
import os

import pandas as pd

from src.responsibilities.segmentation_archetype_analysis.data_loader import (
    AUDIO_FEATURES,
    PLATFORM_INDICATORS,
    load_prepared_songs,
)

GROUP_ORDER = ["solo", "two_artist", "three_or_more"]

# Map audio-feature column names to the required evidence column names.
AUDIO_FEATURE_EVIDENCE_NAMES = {
    "bpm": "bpm_median",
    "danceability_%": "danceability_pct_median",
    "valence_%": "valence_pct_median",
    "energy_%": "energy_pct_median",
    "acousticness_%": "acousticness_pct_median",
    "instrumentalness_%": "instrumentalness_pct_median",
    "liveness_%": "liveness_pct_median",
    "speechiness_%": "speechiness_pct_median",
}

EVIDENCE_COLUMNS = [
    "collaboration_group",
    "song_count",
    "streams_median",
    "streams_mean",
    "in_spotify_playlists_median",
    "in_spotify_charts_median",
    "in_apple_playlists_median",
    "in_apple_charts_median",
    "in_deezer_charts_median",
    "released_year_median",
    "released_month_median",
    "bpm_median",
    "danceability_pct_median",
    "valence_pct_median",
    "energy_pct_median",
    "acousticness_pct_median",
    "instrumentalness_pct_median",
    "liveness_pct_median",
    "speechiness_pct_median",
]


def _coerce_artist_count(series: pd.Series) -> pd.Series:
    """Coerce artist_count to numeric, handling strings/commas defensively."""
    if series.dtype.kind in "ifu":
        return pd.to_numeric(series, errors="coerce")
    cleaned = (
        series.astype(str)
        .str.strip()
        .str.replace(",", "", regex=False)
        .replace({"": None, "nan": None, "None": None, "NaN": None})
    )
    return pd.to_numeric(cleaned, errors="coerce")


def define_collaboration_groups(df: pd.DataFrame) -> pd.DataFrame:
    """Add a collaboration_group column based on artist_count.

    Mapping: 1 -> 'solo', 2 -> 'two_artist', >=3 -> 'three_or_more'.
    Missing/non-numeric artist_count rows are labeled 'unknown' (not dropped).
    """
    out = df.copy()
    if "artist_count" not in out.columns:
        raise KeyError("artist_count column not found in prepared DataFrame")

    counts = _coerce_artist_count(out["artist_count"])
    out["artist_count_numeric"] = counts

    def _label(value):
        if pd.isna(value):
            return "unknown"
        if value == 1:
            return "solo"
        if value == 2:
            return "two_artist"
        if value >= 3:
            return "three_or_more"
        return "unknown"

    out["collaboration_group"] = counts.map(_label)
    return out


def _group_stats(group_df: pd.DataFrame) -> dict:
    """Compute the descriptive statistics for a single collaboration group."""
    stats = {"song_count": int(len(group_df))}

    streams = pd.to_numeric(group_df["streams"], errors="coerce")
    stats["streams_median"] = float(streams.median()) if streams.notna().any() else None
    stats["streams_mean"] = float(streams.mean()) if streams.notna().any() else None

    for col in PLATFORM_INDICATORS:
        vals = pd.to_numeric(group_df[col], errors="coerce")
        stats[f"{col}_median"] = float(vals.median()) if vals.notna().any() else None

    for col in ("released_year", "released_month"):
        vals = pd.to_numeric(group_df[col], errors="coerce")
        stats[f"{col}_median"] = float(vals.median()) if vals.notna().any() else None

    for col in AUDIO_FEATURES:
        vals = pd.to_numeric(group_df[col], errors="coerce")
        stats[AUDIO_FEATURE_EVIDENCE_NAMES[col]] = (
            float(vals.median()) if vals.notna().any() else None
        )
    return stats


def characterize_collaboration_segments(df: pd.DataFrame):
    """Compute per-group statistics plus release year/month distributions.

    Returns (summary_df, distributions) where summary_df has one row per
    collaboration group (deterministic order) and distributions is a dict with
    'by_year' and 'by_month' nested per-group count tables.
    """
    if "collaboration_group" not in df.columns:
        df = define_collaboration_groups(df)

    present_groups = [g for g in GROUP_ORDER if g in set(df["collaboration_group"])]
    extra_groups = sorted(
        set(df["collaboration_group"].dropna().unique()) - set(GROUP_ORDER)
    )
    ordered_groups = present_groups + extra_groups

    rows = []
    by_year = {}
    by_month = {}
    for group in ordered_groups:
        group_df = df[df["collaboration_group"] == group]
        rows.append({"collaboration_group": group, **_group_stats(group_df)})

        years = pd.to_numeric(group_df["released_year"], errors="coerce").dropna()
        months = pd.to_numeric(group_df["released_month"], errors="coerce").dropna()
        by_year[group] = {str(int(k)): int(v) for k, v in years.value_counts().sort_index().items()}
        by_month[group] = {str(int(k)): int(v) for k, v in months.value_counts().sort_index().items()}

    summary_df = pd.DataFrame(rows)
    for col in EVIDENCE_COLUMNS:
        if col not in summary_df.columns:
            summary_df[col] = None
    summary_df = summary_df[EVIDENCE_COLUMNS]

    distributions = {"by_year": by_year, "by_month": by_month}
    return summary_df, distributions


def _characterize_distinct_segments(summary_df: pd.DataFrame) -> dict:
    """Descriptively identify the most distinct collaboration segments."""
    if summary_df.empty:
        return {}

    def _argmax(col):
        sub = summary_df.dropna(subset=[col])
        if sub.empty:
            return None
        idx = sub[col].idxmax()
        return {"collaboration_group": sub.loc[idx, "collaboration_group"], "value": float(sub.loc[idx, col])}

    def _argmin(col):
        sub = summary_df.dropna(subset=[col])
        if sub.empty:
            return None
        idx = sub[col].idxmin()
        return {"collaboration_group": sub.loc[idx, "collaboration_group"], "value": float(sub.loc[idx, col])}

    platform_cols = [f"{c}_median" for c in PLATFORM_INDICATORS]
    summary_df = summary_df.copy()
    summary_df["platform_presence_sum"] = summary_df[platform_cols].sum(axis=1, skipna=True)

    audio_cols = list(AUDIO_FEATURE_EVIDENCE_NAMES.values())
    # Normalize audio features to compare profiles across groups.
    audio_norm = summary_df[audio_cols].copy()
    for c in audio_cols:
        col_min = audio_norm[c].min()
        col_max = audio_norm[c].max()
        span = (col_max - col_min) if pd.notna(col_max) and pd.notna(col_min) else 0
        if span and span != 0:
            audio_norm[c] = (audio_norm[c] - col_min) / span
        else:
            audio_norm[c] = 0.0
    summary_df["audio_profile_mean_norm"] = audio_norm.mean(axis=1, skipna=True)

    return {
        "highest_median_streams": _argmax("streams_median"),
        "lowest_median_streams": _argmin("streams_median"),
        "highest_platform_presence": _argmax("platform_presence_sum"),
        "lowest_platform_presence": _argmin("platform_presence_sum"),
        "newest_release_timing": _argmax("released_year_median"),
        "oldest_release_timing": _argmin("released_year_median"),
        "most_distinct_audio_profile": _argmax("audio_profile_mean_norm"),
        "least_distinct_audio_profile": _argmin("audio_profile_mean_norm"),
    }


def run_collaboration_segmentation(
    run_id: str,
    responsibility_id: str = "R5",
    task_id: str = "T4",
) -> dict:
    """Orchestrate T4: segment, characterize, write findings and evidence."""
    df = load_prepared_songs()
    total_songs = int(len(df))

    labeled = define_collaboration_groups(df)
    unknown_count = int((labeled["collaboration_group"] == "unknown").sum())

    summary_df, distributions = characterize_collaboration_segments(labeled)
    distinct = _characterize_distinct_segments(summary_df)

    evidence_dir = os.path.join("output", "runs", run_id, "evidence", f"{responsibility_id}_{task_id}")
    findings_dir = os.path.join("output", "runs", run_id, "findings")
    os.makedirs(evidence_dir, exist_ok=True)
    os.makedirs(findings_dir, exist_ok=True)

    csv_path = os.path.join(evidence_dir, "collaboration_segment_characterization.csv")
    summary_df.to_csv(csv_path, index=False)

    png_path = os.path.join(evidence_dir, "collaboration_group_sizes.png")
    png_created = False
    try:
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt

        fig, ax = plt.subplots(figsize=(6, 4))
        ax.bar(summary_df["collaboration_group"], summary_df["song_count"], color="#4C72B0")
        ax.set_xlabel("Collaboration group")
        ax.set_ylabel("Song count")
        ax.set_title("Song counts by collaboration group")
        fig.tight_layout()
        fig.savefig(png_path, dpi=100)
        plt.close(fig)
        png_created = True
    except Exception:  # pragma: no cover - plotting optional
        png_created = False

    group_counts = {
        row["collaboration_group"]: int(row["song_count"])
        for _, row in summary_df.iterrows()
    }

    def _clean(value):
        if value is None:
            return None
        if isinstance(value, float) and pd.isna(value):
            return None
        return value

    per_group = []
    for _, row in summary_df.iterrows():
        per_group.append({k: _clean(v) for k, v in row.to_dict().items()})

    csv_rel = f"output/runs/{run_id}/evidence/{responsibility_id}_{task_id}/collaboration_segment_characterization.csv"
    png_rel = f"output/runs/{run_id}/evidence/{responsibility_id}_{task_id}/collaboration_group_sizes.png"
    evidence_artifacts = [
        {
            "artifact_id": f"{responsibility_id}_{task_id}_E01",
            "path": csv_rel,
            "format": "csv",
            "description": (
                "Per-group characterization table covering every collaboration segment: "
                "size, median/mean numeric streams, median numeric platform indicators, "
                "release year/month medians, and median audio-feature values."
            ),
            "columns": list(EVIDENCE_COLUMNS),
            "record_count": int(len(summary_df)),
            "purpose": "Detailed per-group evidence supporting the collaboration segmentation conclusions.",
        }
    ]
    if png_created:
        evidence_artifacts.append(
            {
                "artifact_id": f"{responsibility_id}_{task_id}_E02",
                "path": png_rel,
                "format": "png",
                "description": "Bar chart of song counts per collaboration group.",
                "columns": [],
                "record_count": int(len(summary_df)),
                "purpose": "Visual evidence of collaboration group balance.",
            }
        )
    evidence_refs = [a["path"] for a in evidence_artifacts]

    findings = {
        "responsibility_id": responsibility_id,
        "task_id": task_id,
        "run_id": run_id,
        "objective": (
            "Descriptively segment songs into collaboration groups by artist_count "
            "and characterize each group's streams, platform presence, release "
            "timing, and audio profile."
        ),
        "collaboration_group_definitions": {
            "solo": "artist_count == 1",
            "two_artist": "artist_count == 2",
            "three_or_more": "artist_count >= 3",
            "unknown": "artist_count missing or non-numeric (retained, not dropped)",
        },
        "total_songs": total_songs,
        "unknown_artist_count_songs": unknown_count,
        "group_song_counts": group_counts,
        "group_song_counts_sum": int(sum(group_counts.values())),
        "per_group_statistics": per_group,
        "release_year_distributions": distributions["by_year"],
        "release_month_distributions": distributions["by_month"],
        "most_distinct_segments": distinct,
        "methodology": (
            "Descriptive segmentation only; no clustering, no significance testing. "
            "Streams and platform indicators coerced to numeric via shared loader. "
            "Medians/means computed per group; audio profile distinctiveness uses "
            "min-max normalized audio-feature medians averaged per group."
        ),
        "evidence_artifacts": evidence_artifacts,
        "limitations": (
            [] if png_created else ["Plotting unavailable; collaboration_group_sizes.png not created."]
        ),
    }

    findings_path = os.path.join(findings_dir, f"{responsibility_id}_{task_id}.json")
    with open(findings_path, "w", encoding="utf-8") as fh:
        json.dump(findings, fh, indent=2)

    return {
        "status": "completed",
        "findings_path": findings_path,
        "evidence_artifacts": evidence_refs,
        "group_song_counts": group_counts,
        "total_songs": total_songs,
    }
