"""R8 model evaluation and validation responsibility entry point.

Accepts --run-id, --responsibility-id, --task-id and dispatches to the
requested task. Currently implements T1 (baseline comparison). T2/T3/T4 are
not implemented here and will be reported as unsupported rather than silently
run.

Side effects: writes output/runs/<run_id>/findings/<resp>_<task>.json and
associated evidence artifacts under output/runs/<run_id>/evidence/<resp>_<task>/.
"""
from __future__ import annotations

import argparse
import json
import sys

from src.responsibilities.model_evaluation_validation.baseline_comparison import (
    run_baseline_comparison,
)
from src.responsibilities.model_evaluation_validation.overfitting_stability import (
    run_overfitting_stability,
)
from src.responsibilities.model_evaluation_validation.leakage_audit import (
    run_leakage_audit,
)
from src.responsibilities.model_evaluation_validation.subgroup_generalization import (
    run_subgroup_generalization,
)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="R8 model evaluation and validation pipeline")
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--responsibility-id", required=True)
    parser.add_argument("--task-id", required=True)
    args = parser.parse_args(argv)

    task_id = args.task_id.upper()
    if task_id == "T1":
        result = run_baseline_comparison(args.run_id, args.responsibility_id, task_id)
    elif task_id == "T2":
        result = run_overfitting_stability(args.run_id, args.responsibility_id, task_id)
    elif task_id == "T3":
        result = run_leakage_audit(args.run_id, args.responsibility_id, task_id)
    elif task_id == "T4":
        result = run_subgroup_generalization(args.run_id, args.responsibility_id, task_id)
    else:
        print(f"Task {task_id} is not implemented in this pipeline (only T1, T2, T3, T4).", file=sys.stderr)
        return 2

    print(json.dumps({
        "status": result.get("status"),
        "findings_path": result.get("findings_path"),
        "evidence_artifacts": result.get("evidence_artifacts"),
        "n_fold_records": result.get("n_fold_records"),
        "errors": result.get("errors", []),
    }, indent=2))
    return 0 if result.get("status") in ("completed", "partial") else 1


if __name__ == "__main__":
    raise SystemExit(main())
