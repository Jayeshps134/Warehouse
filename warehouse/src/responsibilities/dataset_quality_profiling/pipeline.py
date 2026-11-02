"""Responsibility-level entry point for R1 (dataset quality profiling).

Accepts --run-id, --responsibility-id, --task-id and dispatches to the
requested task module. Currently only T1 (structure inventory) is implemented;
T2-T4 are intentionally not implemented here.

Usage:
    python -m src.responsibilities.dataset_quality_profiling.pipeline \
        --run-id spotify_plan_01 --responsibility-id R1 --task-id T1
"""

from __future__ import annotations

import argparse
import json
import sys

try:
    from .structure_inventory import run_structure_inventory
    from .type_format_audit import run_type_format_audit
    from .missingness_coverage import run_missingness_coverage
    from .scale_reliability import run_scale_reliability
except ImportError:  # executed directly as a script (no package context)
    import os
    import sys

    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))))
    from src.responsibilities.dataset_quality_profiling.structure_inventory import (
        run_structure_inventory,
    )
    from src.responsibilities.dataset_quality_profiling.type_format_audit import (
        run_type_format_audit,
    )
    from src.responsibilities.dataset_quality_profiling.missingness_coverage import (
        run_missingness_coverage,
    )
    from src.responsibilities.dataset_quality_profiling.scale_reliability import (
        run_scale_reliability,
    )


def _dispatch(run_id: str, responsibility_id: str, task_id: str):
    """Dispatch to the requested task. Only T1 is implemented."""
    if task_id == "T1":
        return run_structure_inventory(
            run_id=run_id,
            responsibility_id=responsibility_id,
            task_id=task_id,
        )
    if task_id == "T2":
        return run_type_format_audit(
            run_id=run_id,
            responsibility_id=responsibility_id,
            task_id=task_id,
        )
    if task_id == "T3":
        return run_missingness_coverage(
            run_id=run_id,
            responsibility_id=responsibility_id,
            task_id=task_id,
        )
    if task_id == "T4":
        return run_scale_reliability(
            run_id=run_id,
            responsibility_id=responsibility_id,
            task_id=task_id,
        )
    raise NotImplementedError(
        f"Task {task_id} is not implemented in this responsibility pipeline "
        f"(only T1 and T2 are available)."
    )


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="R1 dataset quality profiling pipeline")
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--responsibility-id", required=True)
    parser.add_argument("--task-id", required=True)
    args = parser.parse_args(argv)

    try:
        result = _dispatch(args.run_id, args.responsibility_id, args.task_id)
    except NotImplementedError as exc:
        print(json.dumps({"status": "blocked", "error": str(exc)}))
        return 2

    summary = {
        "status": result["finding"]["status"],
        "finding_path": result["finding_path"],
        "evidence_paths": result["evidence_paths"],
        "errors": result["errors"],
    }
    print(json.dumps(summary, indent=2))
    return 0 if not result["errors"] else 1


if __name__ == "__main__":
    sys.exit(main())
