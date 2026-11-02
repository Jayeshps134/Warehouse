"""Responsibility-local data loader for R8 model evaluation and validation.

Resolves the R7 outcome definition, predictor specification, and persisted model
artifact references from R7 findings JSON files, and assembles the evaluation
frame by reusing R7's ``load_analysis_frame``. Shared by T1-T4.

No transformed datasets are written to disk here.
"""
from __future__ import annotations

import json
import os
from typing import Dict, List, Optional

import pandas as pd

from src.responsibilities.predictive_modeling.data_loader import (
    load_analysis_frame as _r7_load_analysis_frame,
)

# R7 findings that define candidate models and outcomes.
R7_STREAMS_FINDING = "R7_T3.json"
R7_PLATFORM_FINDING = "R7_T4.json"


def findings_dir(run_id: str) -> str:
    return os.path.join("output", "runs", run_id, "findings")


def load_analysis_frame() -> pd.DataFrame:
    """Reuse R7's analysis-ready frame (raw + processed feature merge)."""
    return _r7_load_analysis_frame()


def _read_finding(run_id: str, filename: str) -> Optional[Dict]:
    path = os.path.join(findings_dir(run_id), filename)
    if not os.path.exists(path):
        return None
    with open(path) as f:
        return json.load(f)


def _flatten_predictors(predictor_set: Dict) -> List[str]:
    grouped = predictor_set.get("grouped_by_source", {}) if predictor_set else {}
    cols: List[str] = []
    seen = set()
    for group in grouped.values():
        for c in group:
            if c not in seen:
                seen.add(c)
                cols.append(c)
    return cols


def resolve_r7_outcomes(run_id: str) -> List[Dict]:
    """Resolve each R7 candidate-model outcome specification.

    Returns a list of dicts, one per R7 model-development task that produced
    candidate models, each with: outcome, outcome_type, transform, predictors,
    models (list of {model_id, model_family, role, hyperparameters,
    artifact_path}), source_finding.

    Outcome type is inferred from the R7 target semantics: streams is a
    continuous regression target (log1p transform); platform count outcomes are
    non-negative count regression targets. Both are treated as regression.
    """
    specs: List[Dict] = []

    streams = _read_finding(run_id, R7_STREAMS_FINDING)
    if streams is not None:
        predictors = _flatten_predictors(streams.get("predictor_set", {}))
        models = []
        for m in streams.get("fitted_models", []):
            models.append({
                "model_id": m["model_id"],
                "model_family": m.get("model_family"),
                "role": m.get("role"),
                "hyperparameters": m.get("chosen_hyperparameters", {}),
                "artifact_path": m.get("artifact_path"),
            })
        specs.append({
            "outcome": streams.get("outcome", "streams"),
            "outcome_type": "regression",
            "target_semantics": "continuous (streams count, log1p-transformed for fitting)",
            "transform": "log1p",
            "predictors": predictors,
            "models": models,
            "source_finding": os.path.join(findings_dir(run_id), R7_STREAMS_FINDING),
        })

    platform = _read_finding(run_id, R7_PLATFORM_FINDING)
    if platform is not None:
        predictors = _flatten_predictors(platform.get("predictor_set", {}))
        models = []
        for m in platform.get("fitted_models", []):
            models.append({
                "model_id": m["model_id"],
                "model_family": m.get("model_family"),
                "role": m.get("role"),
                "hyperparameters": m.get("chosen_hyperparameters", {}),
                "artifact_path": m.get("artifact_path"),
            })
        specs.append({
            "outcome": platform.get("selected_outcome"),
            "outcome_type": "regression",
            "target_semantics": platform.get("target_semantics", "count"),
            "transform": "none",
            "predictors": predictors,
            "models": models,
            "source_finding": os.path.join(findings_dir(run_id), R7_PLATFORM_FINDING),
        })

    return specs


def resolve_model_artifact_references(run_id: str) -> List[Dict]:
    """Return flat list of model artifact references across R7 outcomes."""
    refs: List[Dict] = []
    for spec in resolve_r7_outcomes(run_id):
        for m in spec["models"]:
            refs.append({
                "outcome": spec["outcome"],
                "outcome_type": spec["outcome_type"],
                "model_id": m["model_id"],
                "model_family": m["model_family"],
                "role": m["role"],
                "hyperparameters": m["hyperparameters"],
                "artifact_path": m["artifact_path"],
                "artifact_exists": bool(m["artifact_path"]) and os.path.exists(m["artifact_path"]),
            })
    return refs
