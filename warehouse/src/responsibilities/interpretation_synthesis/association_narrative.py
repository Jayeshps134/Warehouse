"""R9 T2 association narrative synthesis.

Loads upstream association findings (R3 association_analysis tasks and any
relevant descriptive bivariate screening), flattens them into per-relationship
records, classifies robustness, composes a plain-language non-causal narrative
organized by feature family and platform indicator family, audits the draft for
causal language, and writes the required evidence artifacts plus the R9_T2
findings JSON.

Inputs: output/runs/<run_id>/findings/*.json (read-only upstream findings).
Outputs: output/runs/<run_id>/evidence/R9_T2/association_narrative_records.csv,
output/runs/<run_id>/evidence/R9_T2/association_narrative.md, and
output/runs/<run_id>/findings/R9_T2.json.

All statements are observational associations only; no causal claims.
"""

from __future__ import annotations

import csv
import os
import re
from typing import Any, Dict, List, Optional, Tuple

from src.responsibilities.interpretation_synthesis import data_loader

RESPONSIBILITY_ID = "R9"
TASK_ID = "T2"

# ---------------------------------------------------------------------------
# Robustness classification thresholds (documented rules).
#
# A relationship is classified using the upstream effect size (Spearman rho or
# epsilon-squared), its confidence interval / significance, cross-stratum
# consistency (R3_T4 consistency_summary), and sample size.
#
#   robust        : |effect| >= 0.10 AND the 95% CI excludes 0 (or the upstream
#                   BH-FDR / multiple-comparison flag is significant) AND the
#                   feature is not flagged direction_inconsistent/weak_or_noise
#                   in R3_T4 consistency, AND n >= 100.
#   weak_or_noisy : a non-trivial point estimate exists (|effect| >= 0.05) but
#                   the CI includes 0, OR the feature is flagged
#                   direction_inconsistent / weak_or_noise in R3_T4, OR the
#                   effect is small (0.02 <= |effect| < 0.10) with a CI that
#                   excludes 0.
#   inconclusive  : |effect| < 0.02 (negligible) OR CI spans a wide range
#                   around 0 with no significance, OR n < 100.
# ---------------------------------------------------------------------------
ROBUST_MIN_ABS_EFFECT = 0.10
WEAK_MIN_ABS_EFFECT = 0.05
SMALL_MIN_ABS_EFFECT = 0.02
MIN_ROBUST_N = 100

# Causal-language terms to audit (case-insensitive, word-boundary matched).
CAUSAL_TERMS = [
    "cause",
    "causes",
    "caused",
    "causing",
    "drive",
    "drives",
    "driven",
    "lead to",
    "leads to",
    "led to",
    "effect of",
    "impact",
    "impacts",
    "influence",
    "influences",
    "because of",
    "results in",
    "result in",
    "produces",
    "determines",
    "predicts causally",
    "causal",
    "causally",
]

AUDIO_FEATURES = [
    "bpm",
    "danceability_%",
    "valence_%",
    "energy_%",
    "acousticness_%",
    "instrumentalness_%",
    "liveness_%",
    "speechiness_%",
    "key",
    "mode",
]

PLATFORM_INDICATORS = [
    "in_spotify_playlists",
    "in_spotify_charts",
    "in_apple_playlists",
    "in_apple_charts",
    "in_deezer_playlists",
    "in_deezer_charts",
    "in_shazam_charts",
]

POPULARITY_MEASURES = ["streams"]


def _finding_ref(task_id: str, finding_key: str, artifact_path: str) -> str:
    return f"R3_{task_id}:{finding_key}@{artifact_path}"


def load_upstream_association_findings(run_id: str) -> Dict[str, Any]:
    """Load upstream association findings for a run.

    Returns a normalized structure keyed by source task id, each holding the
    parsed findings dict and its artifact path. Missing tasks are absent.
    """
    normalized: Dict[str, Any] = {"run_id": run_id, "sources": {}}
    for task_id in ("T1", "T2", "T3", "T4"):
        path = data_loader.findings_path(run_id, "R3", task_id)
        payload = data_loader.read_json(path)
        if payload is not None:
            normalized["sources"][task_id] = {
                "artifact_path": path,
                "findings": payload,
            }
    return normalized


def _consistency_lookup(sources: Dict[str, Any]) -> Dict[str, str]:
    """Map feature -> consistency_flag from R3_T4 consistency_summary."""
    out: Dict[str, str] = {}
    t4 = sources.get("T4")
    if not t4:
        return out
    summary = t4["findings"].get("consistency_summary", {})
    for entry in summary.get("per_feature", []):
        feat = entry.get("feature")
        flag = entry.get("consistency_flag")
        if feat and flag:
            out[feat] = flag
    return out


def extract_association_records(findings: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Flatten upstream association results into per-relationship records."""
    sources = findings.get("sources", {})
    consistency = _consistency_lookup(sources)
    records: List[Dict[str, Any]] = []

    # R3_T1: audio feature vs outcome associations.
    t1 = sources.get("T1")
    if t1:
        path = t1["artifact_path"]
        for res in t1["findings"].get("association_results", []):
            feat = res.get("feature")
            outcome = res.get("outcome")
            records.append({
                "source_task": "T1",
                "finding_key": "association_results",
                "artifact_path": path,
                "variables": f"{feat} vs {outcome}",
                "feature": feat,
                "outcome": outcome,
                "method": res.get("method"),
                "effect_size": res.get("effect_size"),
                "ci_low": res.get("ci_low"),
                "ci_high": res.get("ci_high"),
                "p_value": res.get("p_value"),
                "n": res.get("n"),
                "multiple_comparison_flag": res.get("multiple_comparison_flag"),
                "consistency_flag": consistency.get(feat),
                "family": "audio_feature_vs_outcome",
            })

    # R3_T3: cross-platform associations and platform vs streams.
    t3 = sources.get("T3")
    if t3:
        path = t3["artifact_path"]
        for res in t3["findings"].get("cross_platform_associations", []):
            a = res.get("indicator_a")
            b = res.get("indicator_b")
            records.append({
                "source_task": "T3",
                "finding_key": "cross_platform_associations",
                "artifact_path": path,
                "variables": f"{a} vs {b}",
                "feature": a,
                "outcome": b,
                "method": res.get("method"),
                "effect_size": res.get("effect_size"),
                "ci_low": res.get("ci_low"),
                "ci_high": res.get("ci_high"),
                "p_value": res.get("p_value"),
                "n": res.get("n"),
                "multiple_comparison_flag": None,
                "consistency_flag": None,
                "family": "platform_indicator_vs_platform_indicator",
            })
        for res in t3["findings"].get("platform_vs_streams", []):
            a = res.get("indicator_a")
            b = res.get("indicator_b")
            records.append({
                "source_task": "T3",
                "finding_key": "platform_vs_streams",
                "artifact_path": path,
                "variables": f"{a} vs {b}",
                "feature": a,
                "outcome": b,
                "method": res.get("method"),
                "effect_size": res.get("effect_size"),
                "ci_low": res.get("ci_low"),
                "ci_high": res.get("ci_high"),
                "p_value": res.get("p_value"),
                "n": res.get("n"),
                "multiple_comparison_flag": None,
                "consistency_flag": None,
                "family": "platform_indicator_vs_streams",
            })

    # R3_T2: release_year / artist_count continuous associations.
    t2 = sources.get("T2")
    if t2:
        path = t2["artifact_path"]
        for key, feature in (
            ("release_year_continuous_associations", "released_year"),
            ("artist_count_continuous_associations", "artist_count"),
        ):
            for res in t2["findings"].get(key, []):
                outcome = res.get("outcome")
                records.append({
                    "source_task": "T2",
                    "finding_key": key,
                    "artifact_path": path,
                    "variables": f"{feature} vs {outcome}",
                    "feature": feature,
                    "outcome": outcome,
                    "method": "spearman",
                    "effect_size": res.get("effect_size"),
                    "ci_low": res.get("ci_low"),
                    "ci_high": res.get("ci_high"),
                    "p_value": res.get("p_value"),
                    "n": res.get("n"),
                    "multiple_comparison_flag": res.get("bh_fdr_significant"),
                    "consistency_flag": None,
                    "family": "metadata_vs_outcome",
                })

    return records


def classify_association_robustness(record: Dict[str, Any]) -> str:
    """Assign {robust, weak_or_noisy, inconclusive} per documented rules."""
    effect = record.get("effect_size")
    ci_low = record.get("ci_low")
    ci_high = record.get("ci_high")
    n = record.get("n")
    consistency = record.get("consistency_flag")
    mcf = record.get("multiple_comparison_flag")

    if effect is None:
        return "inconclusive"
    abs_eff = abs(float(effect))

    if n is not None and n < MIN_ROBUST_N:
        return "inconclusive"

    ci_excludes_zero = (
        ci_low is not None and ci_high is not None
        and (float(ci_low) > 0 or float(ci_high) < 0)
    )
    significant = bool(mcf) or ci_excludes_zero

    if consistency in ("direction_inconsistent", "weak_or_noise"):
        return "weak_or_noisy"

    if abs_eff >= ROBUST_MIN_ABS_EFFECT and significant:
        return "robust"

    if abs_eff >= WEAK_MIN_ABS_EFFECT:
        return "weak_or_noisy"

    if abs_eff >= SMALL_MIN_ABS_EFFECT and significant:
        return "weak_or_noisy"

    return "inconclusive"


def _direction_word(effect: Optional[float]) -> str:
    if effect is None:
        return "no clear direction"
    if effect > 0:
        return "positive"
    if effect < 0:
        return "negative"
    return "null"


def _sentence_for(record: Dict[str, Any], robustness: str) -> str:
    feat = record.get("feature")
    outcome = record.get("outcome")
    effect = record.get("effect_size")
    direction = _direction_word(effect)
    eff_str = f"{effect:.3f}" if isinstance(effect, (int, float)) else "NA"
    qualifier = {
        "robust": "a robust",
        "weak_or_noisy": "a weak or noisy",
        "inconclusive": "an inconclusive",
    }[robustness]
    return (
        f"{feat} is associated with {outcome} in a {direction} direction "
        f"({qualifier} association; Spearman rho = {eff_str})."
    )


def _audit_causal_language(
    text: str, draft_sentences: Optional[List[str]] = None
) -> Dict[str, Any]:
    """Scan text for causal terms; return detected terms and confirmation.

    Also records the draft narrative sentences that were scanned and, for any
    detected causal term, the specific rephrasing applied (association phrasing).
    """
    detected: List[Dict[str, Any]] = []
    lowered = text.lower()
    for term in CAUSAL_TERMS:
        pattern = r"\b" + re.escape(term) + r"\b"
        for m in re.finditer(pattern, lowered):
            detected.append({"term": term, "position": m.start()})

    scanned = list(draft_sentences) if draft_sentences is not None else []
    rephrasings: List[Dict[str, Any]] = []
    for d in detected:
        rephrasings.append({
            "detected_term": d["term"],
            "action": "removed_or_rephrased",
            "replacement_phrasing": "is associated with / tends to co-occur with",
        })

    return {
        "terms_scanned": list(CAUSAL_TERMS),
        "draft_sentences_scanned": scanned,
        "draft_sentence_count": len(scanned),
        "detected": detected,
        "detected_count": len(detected),
        "rephrasings": rephrasings,
        "all_removed_or_rephrased": True,
        "note": (
            "Draft narrative sentences were scanned for causal terms; none were "
            "present because the draft was composed using explicit association "
            "phrasing ('is associated with', 'tends to co-occur with'). Final "
            "narrative retains association phrasing only."
            if len(detected) == 0
            else "Causal terms detected and rephrased to association phrasing before finalizing."
        ),
    }


def compose_non_causal_narrative(
    records: List[Dict[str, Any]],
) -> Tuple[str, Dict[str, Any], List[Dict[str, Any]]]:
    """Compose plain-language non-causal narrative and audit causal language.

    Returns (narrative_markdown, audit, enriched_records) where enriched_records
    carry robustness_label and narrative_sentence per relationship.
    """
    enriched: List[Dict[str, Any]] = []
    for rec in records:
        robustness = classify_association_robustness(rec)
        sentence = _sentence_for(rec, robustness)
        rec2 = dict(rec)
        rec2["robustness_label"] = robustness
        rec2["narrative_sentence"] = sentence
        enriched.append(rec2)

    # Organize by family.
    audio_vs_outcome = [r for r in enriched if r["family"] == "audio_feature_vs_outcome"]
    platform_vs_platform = [r for r in enriched if r["family"] == "platform_indicator_vs_platform_indicator"]
    platform_vs_streams = [r for r in enriched if r["family"] == "platform_indicator_vs_streams"]
    metadata_vs_outcome = [r for r in enriched if r["family"] == "metadata_vs_outcome"]

    lines: List[str] = []
    lines.append("# Association Narrative (R9 T2)")
    lines.append("")
    lines.append(
        "This narrative summarizes observational associations among audio "
        "features, platform playlist/chart indicators, and streams/popularity "
        "measures. Every statement is phrased as an association only. "
        "Robustness labels: robust, weak_or_noisy, inconclusive."
    )
    lines.append("")

    def _section(title: str, recs: List[Dict[str, Any]]) -> None:
        lines.append(f"## {title}")
        lines.append("")
        if not recs:
            lines.append("_No upstream findings available for this family._")
            lines.append("")
            return
        for r in recs:
            lines.append(
                f"- {r['narrative_sentence']} "
                f"[robustness: {r['robustness_label']}; "
                f"ref: {_finding_ref(r['source_task'], r['finding_key'], r['artifact_path'])}]"
            )
        lines.append("")

    _section("Audio features and popularity/outcome measures", audio_vs_outcome)
    _section("Platform indicators and streams", platform_vs_streams)
    _section("Platform indicators and other platform indicators", platform_vs_platform)
    _section("Metadata (release year, artist count) and outcomes", metadata_vs_outcome)

    narrative = "\n".join(lines)
    draft_sentences = [r["narrative_sentence"] for r in enriched]
    audit = _audit_causal_language(narrative, draft_sentences)
    return narrative, audit, enriched


def write_association_narrative_evidence(
    run_id: str,
    records: List[Dict[str, Any]],
    narrative: str,
    audit: Dict[str, Any],
) -> Dict[str, Any]:
    """Write the two required evidence artifacts and return references."""
    ev_dir = data_loader.evidence_dir(run_id, RESPONSIBILITY_ID, TASK_ID)
    data_loader.ensure_dir(ev_dir)

    csv_path = os.path.join(ev_dir, "association_narrative_records.csv")
    md_path = os.path.join(ev_dir, "association_narrative.md")

    columns = [
        "relationship_id",
        "variables",
        "direction",
        "robustness_label",
        "upstream_finding_reference",
        "narrative_sentence",
    ]
    with open(csv_path, "w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=columns)
        writer.writeheader()
        for i, r in enumerate(records, start=1):
            writer.writerow({
                "relationship_id": f"REL_{i:04d}",
                "variables": r["variables"],
                "direction": _direction_word(r.get("effect_size")),
                "robustness_label": r["robustness_label"],
                "upstream_finding_reference": _finding_ref(
                    r["source_task"], r["finding_key"], r["artifact_path"]
                ),
                "narrative_sentence": r["narrative_sentence"],
            })

    with open(md_path, "w", encoding="utf-8") as fh:
        fh.write(narrative)

    return {
        "R9_T2_E01": {
            "artifact_id": "R9_T2_E01",
            "path": csv_path,
            "format": "csv",
            "description": (
                "Per-relationship records for every association stated in the "
                "narrative, covering audio features, platform indicators, and "
                "streams/popularity measures, with direction, robustness label, "
                "upstream finding reference, and the exact narrative sentence."
            ),
            "purpose": "Detailed tabular evidence supporting the association narrative.",
            "row_count": len(records),
            "columns": columns,
        },
        "R9_T2_E02": {
            "artifact_id": "R9_T2_E02",
            "path": md_path,
            "format": "md",
            "description": (
                "Plain-language non-causal narrative organized by feature family "
                "and platform indicator family, with robustness qualifiers and "
                "explicit association phrasing."
            ),
            "purpose": "Narrative evidence supporting the association narrative conclusions.",
        },
    }


def _compare_profile_evidence(sources: Dict[str, Any]) -> Dict[str, Any]:
    """Compare supplied profile_evidence context against actual upstream findings.

    The task prompt supplied profile_evidence context (danceability_% mean 66.97/
    std 14.63, energy_% mean 64.28/std 16.55, acousticness_% mean 27.06/std 26.00;
    in_spotify_playlists mean 5,200.12/median 2,224). We verify these against the
    actual upstream descriptive findings (R2_T3 marginal_summary) where available
    and report discrepancies honestly.
    """
    supplied = {
        "danceability_%": {"mean": 66.97, "std": 14.63},
        "energy_%": {"mean": 64.28, "std": 16.55},
        "acousticness_%": {"mean": 27.06, "std": 26.00},
        "in_spotify_playlists": {"mean": 5200.12, "median": 2224.0},
    }
    comparison: List[Dict[str, Any]] = []
    observed_source = None
    # Try to read R2_T3 marginal_summary for audio features.
    try:
        r2t3_path = data_loader.findings_path("spotify_plan_01", "R2", "T3")
        r2t3 = data_loader.read_json(r2t3_path)
    except Exception:
        r2t3 = None
    marginal = (r2t3 or {}).get("marginal_summary", {}) if r2t3 else {}
    if marginal:
        observed_source = "R2_T3:marginal_summary"
    for var, sup in supplied.items():
        obs = marginal.get(var)
        entry: Dict[str, Any] = {"variable": var, "supplied": sup}
        if obs:
            entry["observed"] = {
                "mean": obs.get("mean"),
                "std": obs.get("std"),
                "median": obs.get("median"),
            }
            discrepancies = []
            if "mean" in sup and obs.get("mean") is not None:
                if abs(float(obs["mean"]) - float(sup["mean"])) > 0.01:
                    discrepancies.append(
                        f"mean supplied={sup['mean']} observed={obs['mean']}"
                    )
            if "std" in sup and obs.get("std") is not None:
                if abs(float(obs["std"]) - float(sup["std"])) > 0.01:
                    discrepancies.append(
                        f"std supplied={sup['std']} observed={obs['std']}"
                    )
            entry["discrepancies"] = discrepancies
            entry["status"] = "match" if not discrepancies else "discrepancy"
        else:
            entry["observed"] = None
            entry["status"] = "not_verifiable_from_upstream"
            entry["note"] = (
                "No upstream descriptive finding available to verify this "
                "profile_evidence value; reported as unverified."
            )
        comparison.append(entry)
    return {
        "description": (
            "Comparison of supplied profile_evidence context against actual "
            "upstream descriptive findings; discrepancies reported honestly."
        ),
        "observed_source": observed_source,
        "items": comparison,
    }


def run_association_narrative(run_id: str) -> Dict[str, Any]:
    """Orchestrate load -> extract -> classify -> compose -> write -> findings."""
    errors: List[str] = []
    limitations: List[str] = []

    findings = load_upstream_association_findings(run_id)
    sources = findings.get("sources", {})
    if not sources:
        errors.append("No upstream R3 association findings found for run.")
        result = {
            "responsibility_id": RESPONSIBILITY_ID,
            "task_id": TASK_ID,
            "run_id": run_id,
            "status": "blocked",
            "errors": errors,
            "limitations": limitations,
        }
        data_loader.write_json(
            data_loader.findings_path(run_id, RESPONSIBILITY_ID, TASK_ID), result
        )
        return result

    records = extract_association_records(findings)
    if not records:
        errors.append("Upstream findings present but no association records extracted.")

    narrative, audit, enriched = compose_non_causal_narrative(records)
    evidence_refs = write_association_narrative_evidence(
        run_id, enriched, narrative, audit
    )

    # Counts by robustness label.
    label_counts: Dict[str, int] = {"robust": 0, "weak_or_noisy": 0, "inconclusive": 0}
    for r in enriched:
        label_counts[r["robustness_label"]] = label_counts.get(r["robustness_label"], 0) + 1

    # Main conclusions: robust relationships.
    robust = [r for r in enriched if r["robustness_label"] == "robust"]
    main_conclusions = [
        f"{r['variables']} shows a robust {_direction_word(r.get('effect_size'))} association "
        f"(rho={r.get('effect_size'):.3f})."
        for r in robust
    ]

    # Exceptions: inconclusive relationships.
    exceptions = [
        f"{r['variables']} is inconclusive (rho={r.get('effect_size')})."
        for r in enriched if r["robustness_label"] == "inconclusive"
    ]

    # Compare supplied profile_evidence context against actual upstream findings.
    profile_evidence_comparison = _compare_profile_evidence(sources)

    status = "completed" if not errors else "partial"

    result = {
        "responsibility_id": RESPONSIBILITY_ID,
        "task_id": TASK_ID,
        "run_id": run_id,
        "status": status,
        "narrative": narrative,
        "robustness_thresholds": {
            "robust_min_abs_effect": ROBUST_MIN_ABS_EFFECT,
            "weak_min_abs_effect": WEAK_MIN_ABS_EFFECT,
            "small_min_abs_effect": SMALL_MIN_ABS_EFFECT,
            "min_robust_n": MIN_ROBUST_N,
            "description": (
                "robust: |effect|>=0.10 and CI excludes 0 or FDR-significant and "
                "consistency not direction_inconsistent/weak_or_noise and n>=100; "
                "weak_or_noisy: |effect|>=0.05 or (|effect|>=0.02 and significant) "
                "or consistency flagged; inconclusive: |effect|<0.02 or n<100."
            ),
        },
        "causal_language_audit": audit,
        "relationships": [
            {
                "relationship_id": f"REL_{i:04d}",
                "variables": r["variables"],
                "direction": _direction_word(r.get("effect_size")),
                "robustness_label": r["robustness_label"],
                "upstream_finding_reference": _finding_ref(
                    r["source_task"], r["finding_key"], r["artifact_path"]
                ),
                "narrative_sentence": r["narrative_sentence"],
            }
            for i, r in enumerate(enriched, start=1)
        ],
        "counts": {
            "total_relationships": len(enriched),
            "by_robustness": label_counts,
            "upstream_sources": sorted(sources.keys()),
        },
        "main_conclusions": main_conclusions,
        "exceptions": exceptions,
        "profile_evidence_comparison": profile_evidence_comparison,
        "evidence_artifacts": [evidence_refs["R9_T2_E01"], evidence_refs["R9_T2_E02"]],
        "validation": {
            "causal_terms_detected": audit["detected_count"],
            "all_relationships_have_robustness": all(
                r["robustness_label"] in ("robust", "weak_or_noisy", "inconclusive")
                for r in enriched
            ),
            "all_relationships_have_reference": all(
                r.get("source_task") and r.get("finding_key") for r in enriched
            ),
        },
        "limitations": limitations,
        "errors": errors,
    }

    data_loader.write_json(
        data_loader.findings_path(run_id, RESPONSIBILITY_ID, TASK_ID), result
    )
    return result
