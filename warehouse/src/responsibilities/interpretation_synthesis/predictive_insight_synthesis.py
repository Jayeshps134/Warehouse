"""R9 T4 predictive insight synthesis.

Interprets upstream predictive modeling (R7) and model evaluation/validation
(R8) findings in domain terms, derives prioritized actionable insights each
linked to supporting evidence and to limitation IDs from the R9 T1 limitation
register, and enumerates claims that must be withheld.

Inputs (read-only):
  - output/runs/<run_id>/findings/R9_T1.json (required limitation register)
  - upstream R7 (predictive_modeling) and R8 (model_evaluation_validation)
    findings, plus optional R9_T2/R9_T3 for cross-reference.

Outputs (side effects):
  - output/runs/<run_id>/findings/R9_T4.json
  - output/runs/<run_id>/evidence/R9_T4/actionable_insights.csv (R9_T4_E01)
  - output/runs/<run_id>/evidence/R9_T4/withheld_claims.csv (R9_T4_E02)
  - output/runs/<run_id>/evidence/R9_T4/predictive_insight_synthesis.md (R9_T4_E03)

No writes to data/raw/. All paths workspace-relative.
"""

from __future__ import annotations

import csv
import os
from typing import Any, Dict, List, Optional

from src.responsibilities.interpretation_synthesis import data_loader as dl

RESPONSIBILITY_ID = "R9"
TASK_ID = "T4"


# ---------------------------------------------------------------------------
# 1. Load upstream findings
# ---------------------------------------------------------------------------
def load_upstream_modeling_and_evaluation_findings(run_id: str) -> Dict[str, Any]:
    """Load R7 (modeling) and R8 (evaluation) findings plus optional R9 T2/T3.

    Returns a normalized structure keyed by source finding with the fields
    needed downstream. Missing sources are recorded, never fabricated.
    """
    modeling = dl.load_upstream_findings(run_id, "R7")
    evaluation = dl.load_upstream_findings(run_id, "R8")
    r9_t2 = dl.load_findings_by_task(run_id, "R9", "T2")
    r9_t3 = dl.load_findings_by_task(run_id, "R9", "T3")

    normalized: Dict[str, Any] = {
        "modeling_sources": sorted(modeling.keys()),
        "evaluation_sources": sorted(evaluation.keys()),
        "r9_t2_present": r9_t2 is not None,
        "r9_t3_present": r9_t3 is not None,
        "outcomes": [],
        "model_families": [],
        "evaluation_metrics": {},
        "robustness": {},
        "leakage": {},
        "subgroup_notes": [],
        "raw": {"modeling": modeling, "evaluation": evaluation},
    }

    # Outcomes / model families from R7 T2 (outcome specification) if present.
    r7_t2 = modeling.get("T2")
    if isinstance(r7_t2, dict):
        for spec in r7_t2.get("outcome_specifications", []) or []:
            outcome = spec.get("outcome")
            if outcome and outcome not in normalized["outcomes"]:
                normalized["outcomes"].append(outcome)
            for m in spec.get("candidate_models", []) or []:
                if m not in normalized["model_families"]:
                    normalized["model_families"].append(m)

    # Evaluation metrics summary from R8 T2.
    r8_t2 = evaluation.get("T2")
    if isinstance(r8_t2, dict):
        for spec in r8_t2.get("outcome_specifications", []) or []:
            outcome = spec.get("outcome")
            summary = spec.get("summary", {}) or {}
            per_model = {}
            for model_name, metrics in summary.items():
                per_model[model_name] = {}
                for metric_name, blocks in (metrics or {}).items():
                    val = (blocks or {}).get("validation", {}) or {}
                    per_model[model_name][metric_name] = {
                        "validation_mean": val.get("mean"),
                        "validation_std": val.get("std"),
                    }
            normalized["evaluation_metrics"][outcome] = per_model

    # Robustness / overfitting signals from R8 T2 conclusions.
    if isinstance(r8_t2, dict):
        normalized["robustness"]["overfitting_conclusions"] = r8_t2.get("conclusions", [])

    # Leakage audit from R8 T3.
    r8_t3 = evaluation.get("T3")
    if isinstance(r8_t3, dict):
        audit = r8_t3.get("feature_audit", []) or []
        high = [f.get("feature") for f in audit if f.get("leakage_risk") == "high"]
        high_in_pred = [f.get("feature") for f in audit
                        if f.get("leakage_risk") == "high" and f.get("in_r7_predictors")]
        normalized["leakage"] = {
            "high_risk_features": high,
            "high_risk_in_predictors": high_in_pred,
            "n_audited": len(audit),
        }

    # Subgroup generalization from R8 T4 if present.
    r8_t4 = evaluation.get("T4")
    if isinstance(r8_t4, dict):
        for key in ("subgroup_generalization", "subgroup_results", "subgroups"):
            if key in r8_t4:
                normalized["subgroup_notes"].append({key: r8_t4[key]})

    return normalized


# ---------------------------------------------------------------------------
# 2. Model scope and limits summary
# ---------------------------------------------------------------------------
def summarize_model_scope_and_limits(upstream: Dict[str, Any]) -> Dict[str, Any]:
    """Domain-terms summary of what the models do and do not establish."""
    outcomes = list(upstream.get("outcomes", []))
    metrics = upstream.get("evaluation_metrics", {})

    # Reconcile outcomes/model families with what the evaluation metrics
    # actually reference, so the summary is internally consistent even when
    # the R7 outcome-specification finding is absent.
    for outcome in metrics.keys():
        if outcome not in outcomes:
            outcomes.append(outcome)
    model_families = list(upstream.get("model_families", []))
    for per_model in metrics.values():
        for model_name in per_model.keys():
            if model_name not in model_families:
                model_families.append(model_name)

    establishes: List[str] = []
    does_not: List[str] = []

    # Report performance only as characterized upstream.
    perf_lines: List[str] = []
    for outcome, per_model in metrics.items():
        for model_name, mvals in per_model.items():
            r2 = mvals.get("r2", {}).get("validation_mean")
            if r2 is not None:
                perf_lines.append(
                    f"{model_name} on {outcome}: validation R2 mean={r2:.4f}"
                )
    if perf_lines:
        establishes.append(
            "Models were fit and evaluated for outcomes: " + ", ".join(outcomes)
            + ". Upstream validation performance: " + "; ".join(perf_lines) + "."
        )
    else:
        establishes.append(
            "Models were specified for outcomes: " + (", ".join(outcomes) or "none reported")
            + "; no validation metric summary was available to report."
        )

    does_not.append(
        "The models do not establish causal effects of audio features on streams; "
        "they characterize predictive association only."
    )
    does_not.append(
        "The models do not establish that platform presence (playlists/charts) causes "
        "popularity; platform metrics are observational indicators."
    )
    does_not.append(
        "Because target_column = None in the profile, no canonical popularity outcome "
        "exists; the outcome(s) used were selected upstream ("
        + (", ".join(outcomes) or "none reported") + ") and conclusions are proxy-specific."
    )

    leakage = upstream.get("leakage", {})
    if leakage.get("high_risk_in_predictors"):
        does_not.append(
            "Leakage audit flagged high-risk features inside predictors: "
            + ", ".join(leakage["high_risk_in_predictors"])
        )
    elif leakage:
        establishes.append(
            "Leakage audit reviewed " + str(leakage.get("n_audited", 0))
            + " features; high-risk platform metrics were excluded from R7 predictors."
        )

    return {
        "outcomes_used": outcomes,
        "model_families": model_families,
        "target_column_note": (
            "Profile reports target_column = None; the predictive outcome was "
            "explicitly selected upstream and is proxy-specific."
        ),
        "what_models_establish": establishes,
        "what_models_do_not_establish": does_not,
        "performance_as_characterized_upstream": perf_lines,
    }


# ---------------------------------------------------------------------------
# 3. Prioritized actionable insights
# ---------------------------------------------------------------------------
def derive_prioritized_actionable_insights(
    upstream: Dict[str, Any], scope: Dict[str, Any]
) -> List[Dict[str, Any]]:
    """Derive prioritized actionable insights grounded in upstream evidence."""
    metrics = upstream.get("evaluation_metrics", {})
    insights: List[Dict[str, Any]] = []

    # Insight 1: streams predictability is limited -> treat as weak signal.
    streams_r2 = None
    for model_name, mvals in metrics.get("streams", {}).items():
        r2 = mvals.get("r2", {}).get("validation_mean")
        if r2 is not None and (streams_r2 is None or r2 > streams_r2):
            streams_r2 = r2
    if streams_r2 is not None:
        insights.append({
            "insight_text": (
                "Treat audio/metadata-based prediction of streams as a weak ranking "
                f"signal (best validation R2={streams_r2:.4f}); do not use it for "
                "individual-track stream forecasts."
            ),
            "supporting_evidence_reference": "R8_T2 evaluation_metrics[streams]",
            "qualifying_limitation_reference": ["L05", "L03"],
            "priority_basis": "lowest predictive power among outcomes",
        })

    # Insight 2: playlist outcome more predictable -> use for playlist targeting.
    pl_r2 = None
    for model_name, mvals in metrics.get("in_spotify_playlists", {}).items():
        r2 = mvals.get("r2", {}).get("validation_mean")
        if r2 is not None and (pl_r2 is None or r2 > pl_r2):
            pl_r2 = r2
    if pl_r2 is not None:
        insights.append({
            "insight_text": (
                "Prioritize playlist-inclusion modeling over stream forecasting: "
                f"in_spotify_playlists validation R2={pl_r2:.4f} is the stronger "
                "predictive target for playlist-oriented decisions."
            ),
            "supporting_evidence_reference": "R8_T2 evaluation_metrics[in_spotify_playlists]",
            "qualifying_limitation_reference": ["L05", "L07"],
            "priority_basis": "higher predictive power than streams",
        })

    # Insight 3: leakage discipline -> keep platform metrics out of predictors.
    leakage = upstream.get("leakage", {})
    insights.append({
        "insight_text": (
            "Keep contemporaneous platform metrics (charts/playlists) out of "
            "predictor sets; they are target proxies and inflate apparent performance."
        ),
        "supporting_evidence_reference": "R8_T3 leakage_audit",
        "qualifying_limitation_reference": ["L07"],
        "priority_basis": "validity safeguard for all model conclusions",
    })

    # Insight 4: overfitting on flexible models -> prefer regularized models.
    overfit = upstream.get("robustness", {}).get("overfitting_conclusions", [])
    flagged = [c for c in overfit if c.get("overfitting_signal")]
    if flagged:
        insights.append({
            "insight_text": (
                "Prefer regularized/linear models over flexible ensembles for these "
                "outcomes; upstream flagged overfitting signals in "
                + str(len(flagged)) + " model-metric combinations."
            ),
            "supporting_evidence_reference": "R8_T2 overfitting_stability conclusions",
            "qualifying_limitation_reference": ["L05"],
            "priority_basis": "robustness of generalization",
        })

    # Insight 5: era stratification.
    insights.append({
        "insight_text": (
            "Stratify popularity analyses by release era; the 1930-2023 span mixes "
            "different streaming regimes and pooled conclusions are not era-comparable."
        ),
        "supporting_evidence_reference": "R9_T1 limitation L06 (release-year span)",
        "qualifying_limitation_reference": ["L06"],
        "priority_basis": "confounding by era",
    })

    # Deterministic priority ranking.
    for i, ins in enumerate(insights, start=1):
        ins["priority_rank"] = i
        ins["insight_id"] = f"I{i:02d}"
    return insights


# ---------------------------------------------------------------------------
# 4. Link insights to evidence and limitations (validate)
# ---------------------------------------------------------------------------
def link_insights_to_evidence_and_limitations(
    insights: List[Dict[str, Any]], limitation_ids: List[str]
) -> List[Dict[str, Any]]:
    """Validate every qualifying_limitation_reference resolves to R9_T1."""
    valid = set(limitation_ids)
    for ins in insights:
        refs = ins.get("qualifying_limitation_reference", [])
        if isinstance(refs, str):
            refs = [refs]
        if not refs:
            raise ValueError(f"Insight {ins.get('insight_id')} has no limitation reference")
        for ref in refs:
            if ref not in valid:
                raise ValueError(
                    f"Insight {ins.get('insight_id')} references unknown limitation_id {ref!r}; "
                    f"valid ids: {sorted(valid)}"
                )
        ins["qualifying_limitation_reference"] = refs
        if not ins.get("supporting_evidence_reference"):
            raise ValueError(f"Insight {ins.get('insight_id')} has no evidence reference")
    return insights


# ---------------------------------------------------------------------------
# 5. Withheld claims
# ---------------------------------------------------------------------------
def enumerate_withheld_claims(limitation_ids: List[str]) -> List[Dict[str, Any]]:
    """Build the withheld-claims list covering the three required categories."""
    valid = set(limitation_ids)

    def _check(lid: str) -> str:
        if lid not in valid:
            raise ValueError(f"Withheld claim references unknown limitation_id {lid!r}")
        return lid

    claims = [
        {
            "claim_id": "W01",
            "withheld_claim": (
                "Audio features (e.g., danceability, energy, bpm) cause higher streams."
            ),
            "reason_unsupported": (
                "Models estimate predictive association, not causal effects; no "
                "experimental or quasi-experimental identification was performed, "
                "and streams is a proxy outcome (target_column = None)."
            ),
            "related_limitation_id": _check("L05"),
        },
        {
            "claim_id": "W02",
            "withheld_claim": (
                "Platform presence (playlist/chart inclusion) causes popularity."
            ),
            "reason_unsupported": (
                "Platform metrics are observational indicators and contemporaneous "
                "proxies of popularity; they are not controlled or experimental "
                "outcomes, and their unequal ranges preclude raw cross-platform "
                "causal comparison."
            ),
            "related_limitation_id": _check("L07"),
        },
        {
            "claim_id": "W03",
            "withheld_claim": (
                "The models can confidently predict individual-track popularity."
            ),
            "reason_unsupported": (
                "target_column = None means the outcome was selected upstream and is "
                "proxy-specific; documented missingness (key 9.97%, in_shazam_charts "
                "5.25%) and text-typed numeric fields (streams, in_deezer_playlists) "
                "limit precision, and validation performance is modest."
            ),
            "related_limitation_id": _check("L05"),
        },
        {
            "claim_id": "W04",
            "withheld_claim": (
                "Key-based or Shazam-based conclusions generalize to the full catalog."
            ),
            "reason_unsupported": (
                "key has ~9.97% missing and in_shazam_charts ~5.25% missing; "
                "conclusions are restricted to the observed subset and may be biased "
                "if missingness is non-random."
            ),
            "related_limitation_id": _check("L01"),
        },
    ]
    return claims


# ---------------------------------------------------------------------------
# 6. Write evidence artifacts
# ---------------------------------------------------------------------------
def write_predictive_insight_evidence(
    run_id: str,
    insights: List[Dict[str, Any]],
    withheld: List[Dict[str, Any]],
    scope: Dict[str, Any],
) -> List[Dict[str, Any]]:
    """Write E01 (CSV), E02 (CSV), E03 (MD). Return artifact references."""
    ev_dir = dl.evidence_dir(run_id, RESPONSIBILITY_ID, TASK_ID)
    dl.ensure_dir(ev_dir)

    e01_path = os.path.join(ev_dir, "actionable_insights.csv")
    with open(e01_path, "w", encoding="utf-8", newline="") as fh:
        writer = csv.writer(fh)
        writer.writerow([
            "insight_id", "priority_rank", "insight_text",
            "supporting_evidence_reference", "qualifying_limitation_reference",
        ])
        for ins in sorted(insights, key=lambda x: x["priority_rank"]):
            writer.writerow([
                ins["insight_id"],
                ins["priority_rank"],
                ins["insight_text"],
                ins["supporting_evidence_reference"],
                ";".join(ins["qualifying_limitation_reference"]),
            ])

    e02_path = os.path.join(ev_dir, "withheld_claims.csv")
    with open(e02_path, "w", encoding="utf-8", newline="") as fh:
        writer = csv.writer(fh)
        writer.writerow([
            "claim_id", "withheld_claim", "reason_unsupported", "related_limitation_id",
        ])
        for c in withheld:
            writer.writerow([
                c["claim_id"], c["withheld_claim"],
                c["reason_unsupported"], c["related_limitation_id"],
            ])

    e03_path = os.path.join(ev_dir, "predictive_insight_synthesis.md")
    lines: List[str] = []
    lines.append("# Predictive Insight Synthesis (R9 T4)")
    lines.append("")
    lines.append(
        "Domain-terms interpretation of upstream predictive modeling and "
        "evaluation findings, with prioritized actionable insights and withheld claims."
    )
    lines.append("")
    lines.append("## Model Scope and Limits")
    lines.append("")
    lines.append(f"- Outcomes used: {', '.join(scope.get('outcomes_used', [])) or 'none'}")
    lines.append(f"- Model families: {', '.join(scope.get('model_families', [])) or 'none'}")
    lines.append(f"- Note: {scope.get('target_column_note')}")
    lines.append("")
    lines.append("### What the models establish")
    for s in scope.get("what_models_establish", []):
        lines.append(f"- {s}")
    lines.append("")
    lines.append("### What the models do NOT establish")
    for s in scope.get("what_models_do_not_establish", []):
        lines.append(f"- {s}")
    lines.append("")
    lines.append("## Prioritized Actionable Insights")
    lines.append("")
    for ins in sorted(insights, key=lambda x: x["priority_rank"]):
        lines.append(f"### {ins['insight_id']} (priority {ins['priority_rank']})")
        lines.append("")
        lines.append(ins["insight_text"])
        lines.append("")
        lines.append(f"- Supporting evidence: {ins['supporting_evidence_reference']}")
        lines.append(
            "- Qualifying limitations: "
            + ", ".join(ins["qualifying_limitation_reference"])
        )
        lines.append("")
    lines.append("## Withheld Claims")
    lines.append("")
    for c in withheld:
        lines.append(f"### {c['claim_id']}")
        lines.append("")
        lines.append(f"- Withheld claim: {c['withheld_claim']}")
        lines.append(f"- Reason unsupported: {c['reason_unsupported']}")
        lines.append(f"- Related limitation: {c['related_limitation_id']}")
        lines.append("")
    with open(e03_path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines))

    return [
        {
            "artifact_id": "R9_T4_E01",
            "path": e01_path,
            "format": "csv",
            "description": (
                "Prioritized actionable insights, each linked to supporting analytical "
                "evidence and to the limitation(s) that qualify it."
            ),
            "columns": [
                "insight_id", "priority_rank", "insight_text",
                "supporting_evidence_reference", "qualifying_limitation_reference",
            ],
            "purpose": "Detailed tabular evidence supporting the actionable-insight synthesis.",
        },
        {
            "artifact_id": "R9_T4_E02",
            "path": e02_path,
            "format": "csv",
            "description": (
                "Explicit list of causal or overconfident predictive claims that must be "
                "withheld, with the reason each is unsupported and the related limitation."
            ),
            "columns": [
                "claim_id", "withheld_claim", "reason_unsupported", "related_limitation_id",
            ],
            "purpose": "Detailed tabular evidence supporting the withheld-claims list.",
        },
        {
            "artifact_id": "R9_T4_E03",
            "path": e03_path,
            "format": "md",
            "description": (
                "Human-readable synthesis presenting the model-scope summary, prioritized "
                "actionable insights with evidence and limitation links, and the "
                "withheld-claims list."
            ),
            "columns": [],
            "purpose": "Narrative evidence supporting the predictive insight synthesis.",
        },
    ]


# ---------------------------------------------------------------------------
# 7. Orchestration
# ---------------------------------------------------------------------------
def run_predictive_insight_synthesis(run_id: str) -> Dict[str, Any]:
    """Orchestrate T4: load, summarize, derive, link, withhold, write."""
    errors: List[str] = []
    limitations: List[str] = []

    # Required dependency: R9 T1 limitation register.
    r9_t1 = dl.load_findings_by_task(run_id, "R9", "T1")
    if not r9_t1 or not r9_t1.get("limitation_register"):
        return {
            "responsibility_id": RESPONSIBILITY_ID,
            "task_id": TASK_ID,
            "run_id": run_id,
            "status": "blocked",
            "errors": ["R9_T1.json limitation register missing; cannot resolve limitation IDs."],
            "limitations": [],
            "findings": {},
            "evidence_artifacts": [],
        }
    limitation_ids = [r["limitation_id"] for r in r9_t1["limitation_register"]]

    upstream = load_upstream_modeling_and_evaluation_findings(run_id)
    if not upstream["modeling_sources"]:
        limitations.append("No R7 predictive modeling findings found.")
    if not upstream["evaluation_sources"]:
        limitations.append("No R8 model evaluation findings found.")
    if not upstream["r9_t2_present"]:
        limitations.append("R9_T2 not present; statistical cross-reference omitted.")
    if not upstream["r9_t3_present"]:
        limitations.append("R9_T3 not present; segment cross-reference omitted.")

    scope = summarize_model_scope_and_limits(upstream)
    insights = derive_prioritized_actionable_insights(upstream, scope)

    # Validate limitation references (fail loudly on unresolved).
    limitation_check_passed = True
    limitation_check_details = ""
    try:
        insights = link_insights_to_evidence_and_limitations(insights, limitation_ids)
        limitation_check_details = (
            f"All {len(insights)} insights reference limitation IDs within "
            f"{sorted(limitation_ids)}."
        )
    except ValueError as exc:
        limitation_check_passed = False
        limitation_check_details = str(exc)
        errors.append(str(exc))

    withheld = enumerate_withheld_claims(limitation_ids)

    artifacts = write_predictive_insight_evidence(run_id, insights, withheld, scope)

    status = "completed" if not errors else "partial"

    findings_payload: Dict[str, Any] = {
        "responsibility_id": RESPONSIBILITY_ID,
        "task_id": TASK_ID,
        "run_id": run_id,
        "status": status,
        "model_scope_summary": scope,
        "prioritized_actionable_insights": [
            {
                "insight_id": ins["insight_id"],
                "priority_rank": ins["priority_rank"],
                "insight_text": ins["insight_text"],
                "supporting_evidence_reference": ins["supporting_evidence_reference"],
                "qualifying_limitation_reference": ins["qualifying_limitation_reference"],
            }
            for ins in sorted(insights, key=lambda x: x["priority_rank"])
        ],
        "withheld_claims": withheld,
        "counts": {
            "n_insights": len(insights),
            "n_withheld_claims": len(withheld),
            "n_limitations_available": len(limitation_ids),
        },
        "validation_outcome": {
            "limitation_reference_check": {
                "passed": limitation_check_passed,
                "details": limitation_check_details,
            },
            "withheld_claim_categories_covered": {
                "audio_features_causal": any(c["claim_id"] == "W01" for c in withheld),
                "platform_presence_causal": any(c["claim_id"] == "W02" for c in withheld),
                "overconfident_predictive": any(c["claim_id"] == "W03" for c in withheld),
            },
        },
        "upstream_sources": {
            "modeling": upstream["modeling_sources"],
            "evaluation": upstream["evaluation_sources"],
            "r9_t2_present": upstream["r9_t2_present"],
            "r9_t3_present": upstream["r9_t3_present"],
        },
        "evidence_artifacts": artifacts,
        "limitations": limitations,
        "errors": errors,
    }

    out_path = dl.findings_path(run_id, RESPONSIBILITY_ID, TASK_ID)
    dl.write_json(out_path, findings_payload)
    findings_payload["findings_path"] = out_path
    return findings_payload
