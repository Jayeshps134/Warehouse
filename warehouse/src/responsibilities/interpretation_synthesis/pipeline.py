"""R9 interpretation and synthesis responsibility-level pipeline entry point.

Accepts --run-id, --responsibility-id and --task-id and dispatches to the
requested task module. Only T1 (limitation register) is implemented; other
task ids are reported as not implemented without running any unrelated logic.

Side effects: writes findings JSON under
output/runs/<run_id>/findings/<responsibility_id>_<task_id>.json and evidence
artifacts under output/runs/<run_id>/evidence/<responsibility_id>_<task_id>/.
"""

from __future__ import annotations

import argparse
import sys

from src.responsibilities.interpretation_synthesis import (
    association_narrative,
    limitation_register,
    predictive_insight_synthesis,
)


def _parse_args(argv=None):
    parser = argparse.ArgumentParser(
        description="R9 interpretation and synthesis responsibility pipeline."
    )
    parser.add_argument("--run-id", required=True, help="Run identifier, e.g. spotify_plan_01")
    parser.add_argument("--responsibility-id", default="R9", help="Responsibility identifier (default R9)")
    parser.add_argument("--task-id", default=None, help="Task identifier to run (T1)")
    return parser.parse_args(argv)


def main(argv=None) -> int:
    args = _parse_args(argv)
    task_id = (args.task_id or "T1").upper()

    if task_id == "T1":
        findings = limitation_register.run_limitation_register(args.run_id)
        print(
            f"R9 T1 completed: {len(findings['limitation_register'])} limitations, "
            f"status={findings['status']}"
        )
        return 0

    if task_id == "T2":
        findings = association_narrative.run_association_narrative(args.run_id)
        print(
            f"R9 T2 completed: {findings.get('counts', {}).get('total_relationships', 0)} relationships, "
            f"status={findings.get('status')}"
        )
        return 0

    if task_id == "T4":
        findings = predictive_insight_synthesis.run_predictive_insight_synthesis(args.run_id)
        print(
            f"R9 T4 completed: {findings.get('counts', {}).get('n_insights', 0)} insights, "
            f"{findings.get('counts', {}).get('n_withheld_claims', 0)} withheld claims, "
            f"status={findings.get('status')}"
        )
        return 0

    print(f"Task {task_id} is not implemented for R9; only T1, T2 and T4 are in scope.", file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
