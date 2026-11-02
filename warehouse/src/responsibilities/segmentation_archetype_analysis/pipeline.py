"""Responsibility-level entry point for R5 segmentation and archetype analysis.

Accepts --run-id, --responsibility-id, and --task-id. Dispatches to the
requested task. Only T1 is implemented; T2/T3/T4 are not yet available and
will report a clear error if requested.
"""
from __future__ import annotations

import argparse
import json
import sys

from src.responsibilities.segmentation_archetype_analysis import (
    artist_archetype_segmentation,
    audio_profile_segmentation,
    collaboration_segmentation,
    platform_presence_archetypes,
)


def _run_t1(run_id: str, responsibility_id: str) -> dict:
    return audio_profile_segmentation.run_audio_profile_segmentation(
        run_id=run_id,
        responsibility_id=responsibility_id,
        task_id="T1",
    )


def _run_t2(run_id: str, responsibility_id: str) -> dict:
    return platform_presence_archetypes.run_platform_presence_archetypes(
        run_id=run_id,
        responsibility_id=responsibility_id,
        task_id="T2",
    )


def _run_t3(run_id: str, responsibility_id: str) -> dict:
    return artist_archetype_segmentation.run_artist_archetype_segmentation(
        run_id=run_id,
        responsibility_id=responsibility_id,
        task_id="T3",
    )


def _run_t4(run_id: str, responsibility_id: str) -> dict:
    return collaboration_segmentation.run_collaboration_segmentation(
        run_id=run_id,
        responsibility_id=responsibility_id,
        task_id="T4",
    )


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        description="R5 segmentation and archetype analysis pipeline"
    )
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--responsibility-id", default="R5")
    parser.add_argument("--task-id", default=None)
    args = parser.parse_args(argv)

    task_id = (args.task_id or "T1").upper()

    if task_id == "T1":
        result = _run_t1(args.run_id, args.responsibility_id)
        print(json.dumps(result, indent=2))
        return 0

    if task_id == "T2":
        result = _run_t2(args.run_id, args.responsibility_id)
        print(json.dumps(result, indent=2))
        return 0

    if task_id == "T3":
        result = _run_t3(args.run_id, args.responsibility_id)
        print(json.dumps(result, indent=2))
        return 0

    if task_id == "T4":
        result = _run_t4(args.run_id, args.responsibility_id)
        print(json.dumps(result, indent=2))
        return 0

    print(
        f"Task {task_id} is not implemented in this build; only T1, T2, T3, and T4 are available.",
        file=sys.stderr,
    )
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
