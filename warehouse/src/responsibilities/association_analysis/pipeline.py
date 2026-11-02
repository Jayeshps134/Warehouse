"""R3 association analysis responsibility-level pipeline entry point.

Accepts --run-id, --responsibility-id, --task-id and dispatches to the
requested task module. Currently only T1 (audio-feature associations) is
implemented; other task ids are reported as not implemented without running
any unrelated logic.

Side effects: writes findings JSON under
output/runs/<run_id>/findings/<responsibility_id>_<task_id>.json and evidence
artifacts under output/runs/<run_id>/evidence/<responsibility_id>_<task_id>/.
"""

from __future__ import annotations

import argparse
import json
import sys
from typing import Any


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="R3 association analysis pipeline (task dispatcher)."
    )
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--responsibility-id", default="R3")
    parser.add_argument("--task-id", required=True)
    args = parser.parse_args(argv)

    task_id = args.task_id.upper()
    if task_id == "T1":
        from src.responsibilities.association_analysis.audio_feature_associations import (
            run_audio_feature_associations,
        )

        finding = run_audio_feature_associations(
            run_id=args.run_id,
            responsibility_id=args.responsibility_id,
            task_id=task_id,
        )
        print(json.dumps({"status": finding.get("status"), "task_id": task_id}))
        return 0 if finding.get("status") in ("completed", "partial") else 1

    if task_id == "T2":
        from src.responsibilities.association_analysis.release_artist_associations import (
            run_release_artist_associations,
        )

        finding = run_release_artist_associations(
            run_id=args.run_id,
            responsibility_id=args.responsibility_id,
            task_id=task_id,
        )
        print(json.dumps({"status": finding.get("status"), "task_id": task_id}))
        return 0 if finding.get("status") in ("completed", "partial") else 1

    if task_id == "T3":
        from src.responsibilities.association_analysis.platform_indicator_associations import (
            run_platform_indicator_associations,
        )

        finding = run_platform_indicator_associations(
            run_id=args.run_id,
            responsibility_id=args.responsibility_id,
            task_id=task_id,
        )
        print(json.dumps({"status": finding.get("status"), "task_id": task_id}))
        return 0 if finding.get("status") in ("completed", "partial") else 1

    if task_id == "T4":
        from src.responsibilities.association_analysis.stratified_audio_associations import (
            run_stratified_audio_associations,
        )

        finding = run_stratified_audio_associations(
            run_id=args.run_id,
            responsibility_id=args.responsibility_id,
            task_id=task_id,
        )
        print(json.dumps({"status": finding.get("status"), "task_id": task_id}))
        return 0 if finding.get("status") in ("completed", "partial") else 1

    print(
        json.dumps(
            {
                "status": "not_implemented",
                "task_id": task_id,
                "message": "Only T1, T2, T3 and T4 are implemented in this pipeline.",
            }
        )
    )
    return 2


if __name__ == "__main__":
    sys.exit(main())
