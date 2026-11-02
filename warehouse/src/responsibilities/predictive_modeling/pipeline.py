"""Responsibility-level reproducible entry point for R7 predictive modeling.

Accepts --run-id, --responsibility-id, --task-id and dispatches to the requested
task module, executing only that task for task-scoped runs. For T1 it runs the
outcome selection and writes findings to
output/runs/<run_id>/findings/<responsibility_id>_<task_id>.json.
"""
from __future__ import annotations

import argparse
import json
import sys

from src.responsibilities.predictive_modeling import outcome_selection
from src.responsibilities.predictive_modeling import model_family_specification
from src.responsibilities.predictive_modeling import streams_model_development
from src.responsibilities.predictive_modeling import platform_outcome_model_development


def _dispatch(run_id: str, responsibility_id: str, task_id: str):
    if task_id == "T1":
        return outcome_selection.run_outcome_selection(run_id, responsibility_id, task_id)
    if task_id == "T2":
        return model_family_specification.run_model_family_specification(
            run_id, responsibility_id, task_id
        )
    if task_id == "T3":
        return streams_model_development.run_streams_model_development(
            run_id, responsibility_id, task_id
        )
    if task_id == "T4":
        return platform_outcome_model_development.run_platform_outcome_model_development(
            run_id, responsibility_id, task_id
        )
    raise NotImplementedError(
        f"Task {task_id} is not implemented in this responsibility pipeline; "
        "only T1, T2, T3 and T4 are available for task-scoped runs."
    )


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="R7 predictive modeling pipeline")
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--responsibility-id", required=True)
    parser.add_argument("--task-id", required=True)
    args = parser.parse_args(argv)

    result = _dispatch(args.run_id, args.responsibility_id, args.task_id)
    print(json.dumps({
        "status": "completed",
        "findings_path": result["findings_path"],
        "evidence_artifacts": result["evidence_artifacts"],
    }, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
