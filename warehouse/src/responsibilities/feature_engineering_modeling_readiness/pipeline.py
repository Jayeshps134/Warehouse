"""R4 feature engineering and modeling readiness responsibility-level pipeline.

Accepts --run-id, --responsibility-id, --task-id and dispatches to the
requested task module. Currently only T1 (platform engagement conversion) is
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


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="R4 feature engineering and modeling readiness pipeline (task dispatcher)."
    )
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--responsibility-id", default="R4")
    parser.add_argument("--task-id", required=True)
    args = parser.parse_args(argv)

    task_id = args.task_id.upper()
    if task_id == "T1":
        from src.responsibilities.feature_engineering_modeling_readiness.platform_engagement_conversion import (
            run_platform_engagement_conversion,
        )

        finding = run_platform_engagement_conversion(
            run_id=args.run_id,
            responsibility_id=args.responsibility_id,
            task_id=task_id,
        )
        print(json.dumps({"status": finding.get("status"), "task_id": task_id}))
        return 0 if finding.get("status") in ("completed", "partial") else 1

    if task_id == "T2":
        from src.responsibilities.feature_engineering_modeling_readiness.release_timing_features import (
            run_release_timing_features,
        )

        finding = run_release_timing_features(
            run_id=args.run_id,
            responsibility_id=args.responsibility_id,
            task_id=task_id,
        )
        print(json.dumps({"status": finding.get("status"), "task_id": task_id}))
        return 0 if finding.get("status") in ("completed", "partial") else 1

    if task_id == "T3":
        from src.responsibilities.feature_engineering_modeling_readiness.audio_attribute_encoding import (
            run_audio_attribute_encoding,
        )

        finding = run_audio_attribute_encoding(
            run_id=args.run_id,
            responsibility_id=args.responsibility_id,
            task_id=task_id,
        )
        print(json.dumps({"status": finding.get("status"), "task_id": task_id}))
        return 0 if finding.get("status") in ("completed", "partial") else 1

    if task_id == "T4":
        from src.responsibilities.feature_engineering_modeling_readiness.modeling_variable_specification import (
            run_modeling_variable_specification,
        )

        finding = run_modeling_variable_specification(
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
