"""R6 anomaly/outlier analysis responsibility-level pipeline entry point.

Accepts --run-id, --responsibility-id and --task-id and dispatches to the
requested task module. Only T1 (song-level metric outliers) is implemented;
other task IDs exit with a clear error. Writes findings to
output/runs/<run_id>/findings/<responsibility_id>_<task_id>.json plus the
task's declared evidence artifacts.
"""

from __future__ import annotations

import argparse
import sys

from src.responsibilities.anomaly_outlier_analysis.song_metric_outliers import (
    run_song_metric_outliers,
)
from src.responsibilities.anomaly_outlier_analysis.artist_aggregate_anomalies import (
    run_artist_aggregate_anomalies,
)
from src.responsibilities.anomaly_outlier_analysis.audio_profile_anomalies import (
    run_audio_profile_anomalies,
)
from src.responsibilities.anomaly_outlier_analysis.cross_platform_engagement_anomalies import (
    run_cross_platform_engagement_anomalies,
)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="R6 anomaly/outlier analysis pipeline (T1 only)."
    )
    parser.add_argument("--run-id", default="spotify_plan_01")
    parser.add_argument("--responsibility-id", default="R6")
    parser.add_argument("--task-id", default="T1")
    args = parser.parse_args(argv)

    if args.task_id == "T1":
        finding = run_song_metric_outliers(
            run_id=args.run_id,
            responsibility_id=args.responsibility_id,
            task_id=args.task_id,
        )
        print(
            f"R6 {args.task_id} status={finding.get('status')} "
            f"rows={finding.get('dataset', {}).get('n_rows')} "
            f"extreme_songs={finding.get('extreme_songs_total')}"
        )
        return 0 if finding.get("status") in ("completed", "partial") else 1

    if args.task_id == "T2":
        finding = run_artist_aggregate_anomalies(
            run_id=args.run_id,
            responsibility_id=args.responsibility_id,
            task_id=args.task_id,
        )
        print(
            f"R6 {args.task_id} status={finding.get('status')} "
            f"artists={finding.get('dataset', {}).get('n_distinct_artist_strings')} "
            f"flagged={finding.get('n_flagged_artists')}"
        )
        return 0 if finding.get("status") in ("completed", "partial") else 1

    if args.task_id == "T3":
        finding = run_audio_profile_anomalies(
            run_id=args.run_id,
            responsibility_id=args.responsibility_id,
            task_id=args.task_id,
        )
        print(
            f"R6 {args.task_id} status={finding.get('status')} "
            f"scored={finding.get('n_songs_scored')} "
            f"flagged={finding.get('n_flagged_anomalies')}"
        )
        return 0 if finding.get("status") in ("completed", "partial") else 1

    if args.task_id == "T4":
        finding = run_cross_platform_engagement_anomalies(
            run_id=args.run_id,
            responsibility_id=args.responsibility_id,
            task_id=args.task_id,
        )
        print(
            f"R6 {args.task_id} status={finding.get('status')} "
            f"flagged={finding.get('n_flagged_inconsistent_songs')}"
        )
        return 0 if finding.get("status") in ("completed", "partial") else 1

    print(
        f"ERROR: task {args.task_id!r} is not implemented by this pipeline; "
        "only T1, T2, T3 and T4 are available.",
        file=sys.stderr,
    )
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
