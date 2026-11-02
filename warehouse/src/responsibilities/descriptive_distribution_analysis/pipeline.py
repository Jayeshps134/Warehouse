"""Responsibility-level entry point for R2 descriptive distribution analysis.

Accepts --run-id, --responsibility-id, and --task-id. When --task-id is T1 it
dispatches to ``run_distribution_summary``; when --task-id is T2 it dispatches
to ``run_release_artist_summary``. Each task writes its own finding JSON plus
the declared evidence artifacts. It does not execute other tasks.
"""

from __future__ import annotations

import argparse
import sys

from src.responsibilities.descriptive_distribution_analysis.distribution_summary import (
    run_distribution_summary,
)
from src.responsibilities.descriptive_distribution_analysis.release_artist_summary import (
    run_release_artist_summary,
)
from src.responsibilities.descriptive_distribution_analysis.audio_feature_summary import (
    run_audio_feature_summary,
)
from src.responsibilities.descriptive_distribution_analysis.bivariate_screening import (
    run_bivariate_screening,
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="R2 descriptive distribution analysis pipeline (T1, T2)."
    )
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--responsibility-id", required=True)
    parser.add_argument("--task-id", required=True)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.task_id == "T1":
        finding = run_distribution_summary(
            run_id=args.run_id,
            responsibility_id=args.responsibility_id,
            task_id=args.task_id,
        )
    elif args.task_id == "T2":
        finding = run_release_artist_summary(
            run_id=args.run_id,
            responsibility_id=args.responsibility_id,
            task_id=args.task_id,
        )
    elif args.task_id == "T3":
        finding = run_audio_feature_summary(
            run_id=args.run_id,
            responsibility_id=args.responsibility_id,
            task_id=args.task_id,
        )
    elif args.task_id == "T4":
        finding = run_bivariate_screening(
            run_id=args.run_id,
            responsibility_id=args.responsibility_id,
            task_id=args.task_id,
        )
    else:
        print(
            f"Task {args.task_id} is not owned by this pipeline; only T1, T2, T3 "
            "and T4 are implemented. No action taken.",
            file=sys.stderr,
        )
        return 2
    print(
        f"Wrote finding for {args.responsibility_id}_{args.task_id} "
        f"(status={finding.get('status')}, "
        f"artifacts={len(finding.get('evidence_artifacts', []))})"
    )
    return 0 if finding.get("status") == "completed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
