"""T4: scale and reliability profiling for platform metrics and audio features.

Summarizes scale, central tendency, dispersion, zero frequency and extremes for
platform playlist/chart/streaming metrics and audio-feature variables, then
diagnoses skew/floor/ceiling effects and assesses cross-platform comparability.

Outputs (run_id = spotify_plan_01):
- output/runs/<run_id>/findings/<responsibility_id>_T4.json
- output/runs/<run_id>/evidence/<responsibility_id>_T4/variable_distribution_summary.csv
- output/runs/<run_id>/evidence/<responsibility_id>_T4/distribution_plots.png

No correlations, regressions or hypothesis tests are performed.
"""

from __future__ import annotations

import json
import os

import pandas as pd

from .data_loader import load_spotify_songs

PLATFORM_METRICS = [
    "in_spotify_playlists",
    "in_spotify_charts",
    "in_apple_playlists",
    "in_apple_charts",
    "in_deezer_playlists",
    "in_deezer_charts",
    "in_shazam_charts",
    "streams",
]

AUDIO_FEATURES = [
    "danceability_%",
    "valence_%",
    "energy_%",
    "acousticness_%",
    "instrumentalness_%",
    "liveness_%",
    "speechiness_%",
    "bpm",
]

PERCENT_FEATURES = [
    "danceability_%",
    "valence_%",
    "energy_%",
    "acousticness_%",
    "instrumentalness_%",
    "liveness_%",
    "speechiness_%",
]

SKEW_THRESHOLD = 1.0
FLOOR_ZERO_FRACTION = 0.25
FLOOR_MEDIAN_RATIO = 0.05
CEILING_RATIO = 0.95
BPM_MIN = 40
BPM_MAX = 250


def _coerce_numeric(series: pd.Series):
    """Coerce a series to numeric, returning (numeric_series, n_failed)."""
    numeric = pd.to_numeric(series, errors="coerce")
    n_failed = int(numeric.isna().sum() - series.isna().sum())
    return numeric, n_failed


def _summarize(df: pd.DataFrame, variables: list) -> tuple:
    """Compute distribution summary rows for the given variables.

    Returns (summary_df, parse_failures dict).
    """
    rows = []
    parse_failures = {}
    for var in variables:
        if var not in df.columns:
            parse_failures[var] = "column_missing"
            continue
        numeric, n_failed = _coerce_numeric(df[var])
        parse_failures[var] = n_failed
        valid = numeric.dropna()
        rows.append(
            {
                "variable": var,
                "count": int(valid.count()),
                "mean": float(valid.mean()) if len(valid) else None,
                "median": float(valid.median()) if len(valid) else None,
                "std": float(valid.std()) if len(valid) > 1 else None,
                "min": float(valid.min()) if len(valid) else None,
                "max": float(valid.max()) if len(valid) else None,
                "zero_count": int((valid == 0).sum()),
                "skew": float(valid.skew()) if len(valid) > 2 else None,
            }
        )
    summary_df = pd.DataFrame(
        rows,
        columns=["variable", "count", "mean", "median", "std", "min", "max", "zero_count", "skew"],
    )
    return summary_df, parse_failures


def summarize_platform_metrics(df: pd.DataFrame) -> dict:
    """Summarize platform playlist/chart/streaming metrics."""
    summary_df, parse_failures = _summarize(df, PLATFORM_METRICS)
    return {
        "summary": summary_df,
        "parse_failures": parse_failures,
        "variables": PLATFORM_METRICS,
    }


def summarize_audio_features(df: pd.DataFrame) -> dict:
    """Summarize audio-feature variables."""
    summary_df, parse_failures = _summarize(df, AUDIO_FEATURES)
    return {
        "summary": summary_df,
        "parse_failures": parse_failures,
        "variables": AUDIO_FEATURES,
    }


def diagnose_skew_and_floor_effects(summaries: dict) -> dict:
    """Per-variable skew, floor, ceiling and definition-consistency diagnostics."""
    combined = pd.concat(
        [summaries["platform"]["summary"], summaries["audio"]["summary"]],
        ignore_index=True,
    )
    diagnostics = []
    for _, row in combined.iterrows():
        var = row["variable"]
        skew = row["skew"]
        zero_count = int(row["zero_count"]) if not pd.isna(row["zero_count"]) else 0
        count = int(row["count"]) if not pd.isna(row["count"]) else 0
        median = row["median"]
        maxv = row["max"]
        minv = row["min"]

        # Skew flag
        skew_val = None if (skew is None or pd.isna(skew)) else float(skew)
        skew_flag = bool(skew_val is not None and abs(skew_val) > SKEW_THRESHOLD)
        skew_rationale = (
            f"skew={skew_val:.3f} exceeds |{SKEW_THRESHOLD}|"
            if skew_flag
            else f"skew={skew_val} within |{SKEW_THRESHOLD}|"
            if skew_val is not None
            else "skew not computable"
        )

        # Floor effect: high zero fraction OR median very low relative to max
        zero_frac = (zero_count / count) if count else 0.0
        floor_zero = bool(count and zero_frac >= FLOOR_ZERO_FRACTION)
        floor_low_median = bool(
            median is not None
            and not pd.isna(median)
            and maxv is not None
            and not pd.isna(maxv)
            and maxv > 0
            and median <= FLOOR_MEDIAN_RATIO * maxv
        )
        floor_effect_flag = bool(floor_zero or floor_low_median)
        floor_parts = []
        if floor_zero:
            floor_parts.append(
                f"zero_count={zero_count}/{count} ({zero_frac:.1%}) >= {FLOOR_ZERO_FRACTION:.0%}"
            )
        if floor_low_median:
            floor_parts.append(
                f"median={median} <= {FLOOR_MEDIAN_RATIO:.0%} of max={maxv}"
            )
        floor_rationale = "; ".join(floor_parts) if floor_parts else (
            f"zero_count={zero_count}/{count} ({zero_frac:.1%}); median={median} vs max={maxv}"
        )

        # Ceiling effect: max near documented upper bound (percentages) or median near max
        ceiling_effect_flag = False
        ceiling_parts = []
        if var in PERCENT_FEATURES and maxv is not None and not pd.isna(maxv):
            if maxv >= CEILING_RATIO * 100:
                ceiling_effect_flag = True
                ceiling_parts.append(f"max={maxv} near upper bound 100")
        if (
            median is not None
            and not pd.isna(median)
            and maxv is not None
            and not pd.isna(maxv)
            and maxv > 0
            and median >= CEILING_RATIO * maxv
        ):
            ceiling_effect_flag = True
            ceiling_parts.append(f"median={median} >= {CEILING_RATIO:.0%} of max={maxv}")
        ceiling_rationale = "; ".join(ceiling_parts) if ceiling_parts else "no ceiling effect detected"

        # Definition consistency
        definition_consistency_flag = True
        definition_check = ""
        if var in PERCENT_FEATURES:
            definition_check = f"percentage within 0-100 (min={minv}, max={maxv})"
            if minv is not None and maxv is not None and not pd.isna(minv) and not pd.isna(maxv):
                if minv < 0 or maxv > 100:
                    definition_consistency_flag = False
        elif var == "bpm":
            definition_check = f"bpm within plausible range {BPM_MIN}-{BPM_MAX} (min={minv}, max={maxv})"
            if minv is not None and maxv is not None and not pd.isna(minv) and not pd.isna(maxv):
                if minv < BPM_MIN or maxv > BPM_MAX:
                    definition_consistency_flag = False
        else:
            definition_check = "non-negative count metric (min>=0)"
            if minv is not None and not pd.isna(minv) and minv < 0:
                definition_consistency_flag = False

        diagnostics.append(
            {
                "variable": var,
                "skew": skew_val,
                "skew_flag": skew_flag,
                "skew_rationale": skew_rationale,
                "floor_effect_flag": floor_effect_flag,
                "floor_effect_rationale": floor_rationale,
                "ceiling_effect_flag": ceiling_effect_flag,
                "ceiling_effect_rationale": ceiling_rationale,
                "definition_consistency_flag": definition_consistency_flag,
                "definition_check": definition_check,
            }
        )

    flagged = [d["variable"] for d in diagnostics if d["skew_flag"] or d["floor_effect_flag"] or d["ceiling_effect_flag"] or not d["definition_consistency_flag"]]
    return {
        "diagnostics": diagnostics,
        "skew_threshold": SKEW_THRESHOLD,
        "floor_zero_fraction_threshold": FLOOR_ZERO_FRACTION,
        "floor_median_ratio_threshold": FLOOR_MEDIAN_RATIO,
        "ceiling_ratio_threshold": CEILING_RATIO,
        "flagged_variables": sorted(set(flagged)),
    }


def assess_cross_platform_comparability(platform_summaries: dict, audio_summaries: dict) -> dict:
    """Assess whether direct comparison/aggregation/modeling is appropriate."""
    plat = platform_summaries["summary"]
    audio = audio_summaries["summary"]

    plat_ranges = {}
    for _, row in plat.iterrows():
        plat_ranges[row["variable"]] = {
            "min": None if pd.isna(row["min"]) else row["min"],
            "max": None if pd.isna(row["max"]) else row["max"],
            "mean": None if pd.isna(row["mean"]) else row["mean"],
            "median": None if pd.isna(row["median"]) else row["median"],
        }
    audio_ranges = {}
    for _, row in audio.iterrows():
        audio_ranges[row["variable"]] = {
            "min": None if pd.isna(row["min"]) else row["min"],
            "max": None if pd.isna(row["max"]) else row["max"],
            "mean": None if pd.isna(row["mean"]) else row["mean"],
            "median": None if pd.isna(row["median"]) else row["median"],
        }

    plat_maxes = [r["max"] for r in plat_ranges.values() if r["max"] is not None]
    plat_mins = [r["min"] for r in plat_ranges.values() if r["min"] is not None]
    plat_span = (max(plat_maxes) - min(plat_mins)) if plat_maxes and plat_mins else None

    return {
        "platform_units": "counts (playlist/chart appearances, streams) on very different magnitudes",
        "audio_units": "percentages (0-100) and bpm (beats per minute)",
        "platform_ranges": plat_ranges,
        "audio_ranges": audio_ranges,
        "platform_combined_span": plat_span,
        "direct_comparison_appropriate": False,
        "direct_aggregation_appropriate": False,
        "direct_modeling_appropriate": False,
        "normalization_needed": True,
        "robust_handling_needed": True,
        "conclusion": (
            "Platform metrics are unbounded counts spanning orders of magnitude and are not "
            "directly comparable or aggregatable across platforms without normalization "
            "(e.g., log/rank transforms). Audio features are bounded percentages and bpm on "
            "different units and cannot be directly compared to platform counts. Robust "
            "handling (log transforms, rank-based or robust scaling) is recommended before "
            "any cross-platform aggregation or modeling."
        ),
    }


def _make_plots(df: pd.DataFrame, out_path: str) -> tuple:
    """Generate distribution plots; return (success, error_message)."""
    try:
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except Exception as exc:  # pragma: no cover
        return False, f"matplotlib unavailable: {exc}"

    variables = PLATFORM_METRICS + AUDIO_FEATURES
    n = len(variables)
    ncols = 4
    nrows = (n + ncols - 1) // ncols
    fig, axes = plt.subplots(nrows, ncols, figsize=(4 * ncols, 3 * nrows))
    axes = axes.flatten()
    for i, var in enumerate(variables):
        ax = axes[i]
        if var in df.columns:
            numeric, _ = _coerce_numeric(df[var])
            valid = numeric.dropna()
            if len(valid):
                ax.hist(valid, bins=30, color="steelblue")
        ax.set_title(var, fontsize=9)
        ax.tick_params(labelsize=7)
    for j in range(n, len(axes)):
        axes[j].axis("off")
    fig.tight_layout()
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    fig.savefig(out_path, dpi=100)
    plt.close(fig)
    return True, None


def run_scale_reliability(run_id: str, responsibility_id: str, task_id: str) -> dict:
    """Orchestrate T4 scale/reliability profiling and write outputs."""
    errors = []
    limitations = []

    df = load_spotify_songs()

    platform = summarize_platform_metrics(df)
    audio = summarize_audio_features(df)
    summaries = {"platform": platform, "audio": audio}

    diagnostics = diagnose_skew_and_floor_effects(summaries)
    comparability = assess_cross_platform_comparability(platform, audio)

    combined = pd.concat([platform["summary"], audio["summary"]], ignore_index=True)
    combined = combined.sort_values("variable").reset_index(drop=True)

    base = os.path.join("output", "runs", run_id)
    findings_dir = os.path.join(base, "findings")
    evidence_dir = os.path.join(base, "evidence", f"{responsibility_id}_{task_id}")
    os.makedirs(findings_dir, exist_ok=True)
    os.makedirs(evidence_dir, exist_ok=True)

    csv_path = os.path.join(evidence_dir, "variable_distribution_summary.csv")
    combined.to_csv(csv_path, index=False)

    png_path = os.path.join(evidence_dir, "distribution_plots.png")
    plot_ok, plot_err = _make_plots(df, png_path)
    if not plot_ok:
        errors.append(plot_err)
        limitations.append("distribution_plots.png could not be generated")

    evidence_paths = [csv_path]
    if plot_ok:
        evidence_paths.append(png_path)

    def _rows_to_dicts(frame):
        out = []
        for _, row in frame.iterrows():
            out.append({k: (None if pd.isna(v) else v) for k, v in row.items()})
        return out

    def _lookup(frame, var):
        sub = frame[frame["variable"] == var]
        if sub.empty:
            return None
        row = sub.iloc[0]
        return {k: (None if pd.isna(v) else v) for k, v in row.items()}

    profile_claims = [
        ("in_spotify_playlists", "mean", 5200.12),
        ("in_spotify_playlists", "median", 2224),
        ("in_spotify_playlists", "max", 52898),
        ("in_spotify_charts", "median", 3),
        ("in_spotify_charts", "max", 147),
        ("in_apple_charts", "median", 38),
        ("in_apple_charts", "min", 0),
        ("in_apple_charts", "max", 275),
        ("in_deezer_charts", "median", 0),
        ("in_deezer_charts", "max", 58),
        ("danceability_%", "mean", 66.97),
        ("danceability_%", "median", 69),
        ("danceability_%", "min", 23),
        ("danceability_%", "max", 96),
        ("acousticness_%", "mean", 27.06),
        ("acousticness_%", "median", 18),
        ("acousticness_%", "min", 0),
        ("acousticness_%", "max", 97),
        ("instrumentalness_%", "mean", 1.58),
        ("instrumentalness_%", "median", 0),
        ("instrumentalness_%", "max", 91),
        ("bpm", "min", 65),
        ("bpm", "max", 206),
        ("bpm", "mean", 122.54),
        ("bpm", "median", 121),
    ]
    comparison = []
    discrepancies = []
    for var, stat, claimed in profile_claims:
        row = _lookup(combined, var)
        observed = row.get(stat) if row else None
        if observed is None:
            match = "missing"
        else:
            match = "match" if abs(float(observed) - float(claimed)) <= 0.01 else "discrepancy"
        entry = {
            "variable": var,
            "statistic": stat,
            "profile_claim": claimed,
            "observed": observed,
            "match": match,
        }
        comparison.append(entry)
        if match == "discrepancy":
            discrepancies.append(entry)

    evidence_artifacts = [
        {
            "artifact_id": "R1_T4_E01",
            "path": csv_path,
            "format": "csv",
            "description": (
                "Complete per-variable distribution summary (count, mean, median, std, "
                "min, max, zero_count, skew) for platform metrics and audio-feature variables."
            ),
            "columns": ["variable", "count", "mean", "median", "std", "min", "max", "zero_count", "skew"],
            "record_count": int(len(combined)),
            "purpose": "Detailed evidence for scale, skew, and floor-effect conclusions.",
        }
    ]
    if plot_ok:
        evidence_artifacts.append(
            {
                "artifact_id": "R1_T4_E02",
                "path": png_path,
                "format": "png",
                "description": (
                    "Distribution histograms for platform playlist/chart/streaming metrics "
                    "and audio-feature variables."
                ),
                "columns": [],
                "purpose": "Visual evidence supporting skew, floor-effect, and comparability conclusions.",
            }
        )

    finding = {
        "responsibility_id": responsibility_id,
        "task_id": task_id,
        "run_id": run_id,
        "status": "completed" if not errors else "partial",
        "platform_metric_summaries": _rows_to_dicts(platform["summary"]),
        "audio_feature_summaries": _rows_to_dicts(audio["summary"]),
        "parse_failures": {
            "platform": platform["parse_failures"],
            "audio": audio["parse_failures"],
        },
        "skew_threshold": diagnostics["skew_threshold"],
        "floor_zero_fraction_threshold": diagnostics["floor_zero_fraction_threshold"],
        "floor_median_ratio_threshold": diagnostics["floor_median_ratio_threshold"],
        "ceiling_ratio_threshold": diagnostics["ceiling_ratio_threshold"],
        "skew_floor_ceiling_diagnostics": diagnostics["diagnostics"],
        "flagged_variables": diagnostics["flagged_variables"],
        "comparability": comparability,
        "normalization_recommendation": (
            "Apply log/rank transforms or robust scaling to platform count metrics "
            "(in_spotify_playlists, in_spotify_charts, in_apple_playlists, in_apple_charts, "
            "in_deezer_playlists, in_deezer_charts, in_shazam_charts, streams); keep audio "
            "percentages on 0-100 scale and bpm as-is; do not directly compare or aggregate "
            "across platforms without normalization."
        ),
        "profile_evidence_comparison": comparison,
        "discrepancies": discrepancies,
        "limitations": limitations,
        "errors": errors,
        "evidence_artifacts": evidence_artifacts,
    }

    finding_path = os.path.join(findings_dir, f"{responsibility_id}_{task_id}.json")
    with open(finding_path, "w", encoding="utf-8") as fh:
        json.dump(finding, fh, indent=2)

    return {
        "finding": finding,
        "finding_path": finding_path,
        "evidence_paths": evidence_paths,
        "errors": errors,
    }
