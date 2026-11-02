"""Verify R8 T3 deliverables: finding JSON + 3 evidence artifacts with required columns."""
import json, os
import pandas as pd

base = "output/runs/spotify_plan_01"
fpath = os.path.join(base, "findings", "R8_T3.json")
ev = os.path.join(base, "evidence", "R8_T3")

e01 = os.path.join(ev, "leakage_feature_audit.csv")
e02 = os.path.join(ev, "leakage_sensitivity_metrics.csv")
e03 = os.path.join(ev, "leakage_sensitivity_plot.png")

out = {}
out["finding_exists"] = os.path.exists(fpath)
out["e01_exists"] = os.path.exists(e01)
out["e02_exists"] = os.path.exists(e02)
out["e03_exists"] = os.path.exists(e03)
out["e03_size"] = os.path.getsize(e03) if os.path.exists(e03) else 0

with open(fpath) as f:
    finding = json.load(f)
out["finding_status"] = finding.get("status")
out["n_feature_audit"] = len(finding.get("feature_audit", []))
out["n_outcome_specs"] = len(finding.get("outcome_specifications", []))
out["main_conclusions"] = finding.get("main_conclusions")
out["n_fold_records"] = finding.get("n_fold_records")
out["target_prep"] = finding.get("target_preparation_and_profile")
out["errors"] = finding.get("errors")
out["limitations"] = finding.get("limitations")
out["finding_evidence_artifacts"] = finding.get("evidence_artifacts")

# high risk features
hr = [r["feature"] for r in finding.get("feature_audit", []) if r.get("leakage_risk") == "high"]
out["high_risk_features"] = hr

# E01 columns
if out["e01_exists"]:
    d1 = pd.read_csv(e01)
    out["e01_columns"] = list(d1.columns)
    out["e01_rows"] = int(len(d1))
    out["e01_has_required"] = all(c in d1.columns for c in ["feature","leakage_risk","rationale"])

# E02 columns
if out["e02_exists"]:
    d2 = pd.read_csv(e02)
    out["e02_columns"] = list(d2.columns)
    out["e02_rows"] = int(len(d2))
    out["e02_has_required"] = all(c in d2.columns for c in ["model","metric","split_strategy","feature_set","value"])
    out["e02_split_strategies"] = sorted(d2["split_strategy"].dropna().unique().tolist())
    out["e02_feature_sets"] = sorted(d2["feature_set"].dropna().unique().tolist())
    out["e02_models"] = sorted(d2["model"].dropna().unique().tolist())
    out["e02_metrics"] = sorted(d2["metric"].dropna().unique().tolist())

# per-outcome summary compact
specs_summary = []
for s in finding.get("outcome_specifications", []):
    specs_summary.append({
        "outcome": s.get("outcome"),
        "outcome_type": s.get("outcome_type"),
        "n_predictors_full": s.get("n_predictors_full"),
        "n_predictors_mitigated": s.get("n_predictors_mitigated"),
        "removed_high_risk_features": s.get("removed_high_risk_features"),
        "candidate_models": s.get("candidate_models"),
        "metrics": s.get("metrics"),
        "group_definitions": s.get("group_definitions"),
        "deltas": s.get("deltas"),
        "conclusions": s.get("conclusions"),
        "summary": s.get("summary"),
    })
out["outcome_specs_summary"] = specs_summary

with open("verify_t3_final_out.json", "w") as f:
    json.dump(out, f, indent=2, default=str)
print(json.dumps({k: out[k] for k in ["finding_exists","e01_exists","e02_exists","e03_exists","e03_size","finding_status","n_feature_audit","n_outcome_specs","n_fold_records","high_risk_features","e01_has_required","e02_has_required","e02_rows","e02_split_strategies","e02_feature_sets","e02_models","e02_metrics"]}, indent=2, default=str))
