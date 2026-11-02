"""R9 T1: structured limitation register for the Spotify songs dataset.

Consolidates the supplied dataset-profile evidence and any available upstream
data-quality findings into a structured limitation register. For each of the
seven named material data-quality / coverage issues this module:

  * verifies the profile_evidence claim against the ACTUAL dataset (measured
    values are used in the register; discrepancies are reported honestly),
  * records the affected variables, the observed value, the likely consequence
    for interpretation/comparability of conclusions about music popularity,
    and the evidence source,
  * attaches the exact qualifying language that must accompany any conclusion
    depending on the limitation.

Inputs (read-only):
  - data/raw/spotify-songs-2023.csv (only the needed columns)
  - output/runs/<run_id>/findings/R1_*.json (upstream quality findings, if any)

Outputs (side effects):
  - output/runs/<run_id>/findings/R9_T1.json
  - output/runs/<run_id>/evidence/R9_T1/limitation_register.csv  (R9_T1_E01)
  - output/runs/<run_id>/evidence/R9_T1/limitation_register.md   (R9_T1_E02)
"""

from __future__ import annotations

import csv
import os
from typing import Any, Dict, List, Optional

from src.responsibilities.interpretation_synthesis import data_loader

RESPONSIBILITY_ID = "R9"
TASK_ID = "T1"

# Columns needed from the raw dataset to validate the profile evidence.
NEEDED_COLUMNS = [
    "key",
    "in_shazam_charts",
    "streams",
    "in_deezer_playlists",
    "released_year",
    "in_spotify_playlists",
    "in_spotify_charts",
    "in_apple_playlists",
    "in_apple_charts",
    "in_deezer_charts",
]

PLATFORM_METRIC_COLUMNS = [
    "in_spotify_playlists",
    "in_spotify_charts",
    "in_apple_playlists",
    "in_apple_charts",
    "in_deezer_playlists",
    "in_deezer_charts",
    "in_shazam_charts",
]

# The supplied profile_evidence items (claims to VERIFY, not reproduce blindly).
PROFILE_EVIDENCE = [
    {
        "evidence_id": "PE01",
        "variable": "key",
        "claim": "missing 'key' values (~9.97%)",
        "claimed_missing_pct": 9.97,
        "claimed_missing_count": 95,
    },
    {
        "evidence_id": "PE02",
        "variable": "in_shazam_charts",
        "claim": "missing 'in_shazam_charts' values (~5.25%)",
        "claimed_missing_pct": 5.25,
        "claimed_missing_count": 50,
    },
    {
        "evidence_id": "PE03",
        "variable": "streams",
        "claim": "'streams' stored as text",
        "claimed_dtype": "text/object",
    },
    {
        "evidence_id": "PE04",
        "variable": "in_deezer_playlists",
        "claim": "'in_deezer_playlists' stored as text",
        "claimed_dtype": "text/object",
    },
    {
        "evidence_id": "PE05",
        "variable": "target_column",
        "claim": "absence of a designated target column (target_column = None, target_type = None)",
        "claimed_target_column": None,
        "claimed_target_type": None,
    },
    {
        "evidence_id": "PE06",
        "variable": "released_year",
        "claim": "wide release-year span (1930-2023, std ~11.1)",
        "claimed_min": 1930,
        "claimed_max": 2023,
        "claimed_std": 11.1,
    },
    {
        "evidence_id": "PE07",
        "variable": "platform_metrics",
        "claim": "unequal platform metric ranges (e.g., in_spotify_playlists max 52,898 vs in_deezer_charts max 58)",
        "claimed_in_spotify_playlists_max": 52898,
        "claimed_in_deezer_charts_max": 58,
    },
]

# Stable limitation ids, one per named issue (deterministic ordering).
LIMITATION_IDS = {
    "key_missing": "L01",
    "in_shazam_charts_missing": "L02",
    "streams_text": "L03",
    "in_deezer_playlists_text": "L04",
    "no_designated_target": "L05",
    "wide_release_year_span": "L06",
    "unequal_platform_ranges": "L07",
}


def _is_missing(value: Any) -> bool:
    """A value is missing if None, NaN, or an empty/whitespace-only string."""
    if value is None:
        return True
    try:
        import math

        if isinstance(value, float) and math.isnan(value):
            return True
    except Exception:  # pragma: no cover - defensive
        pass
    if isinstance(value, str) and value.strip() == "":
        return True
    return False


def _to_numeric(series):
    """Coerce a string series to numeric, returning (numeric_series, failures)."""
    import pandas as pd

    numeric = pd.to_numeric(series, errors="coerce")
    # A value fails parsing if it is non-missing in the source but NaN after coercion.
    failures = []
    for raw, parsed in zip(series.tolist(), numeric.tolist()):
        if _is_missing(raw):
            continue
        if parsed is None or (isinstance(parsed, float) and parsed != parsed):
            failures.append(raw)
    return numeric, failures


def load_profile_evidence() -> List[Dict[str, Any]]:
    """Return the supplied profile_evidence items as structured records."""
    return [dict(item) for item in PROFILE_EVIDENCE]


def load_upstream_quality_findings(run_id: str) -> Dict[str, Any]:
    """Read available upstream dataset-quality findings via the shared loader.

    Returns a mapping of task_id -> findings dict for R1 tasks that exist.
    Missing tasks are simply absent (never fabricated).
    """
    return data_loader.load_upstream_findings(run_id, "R1")


def _measure_dataset() -> Dict[str, Any]:
    """Measure the actual dataset values needed to validate the profile evidence."""
    df = data_loader.load_raw_songs_columns(NEEDED_COLUMNS)
    n_rows = int(len(df))

    measurements: Dict[str, Any] = {"row_count": n_rows, "columns_present": list(df.columns)}

    # Missingness for key and in_shazam_charts.
    for col in ("key", "in_shazam_charts"):
        if col in df.columns:
            missing = int(df[col].map(_is_missing).sum())
            pct = round(100.0 * missing / n_rows, 2) if n_rows else 0.0
            measurements[f"{col}_missing_count"] = missing
            measurements[f"{col}_missing_pct"] = pct

    # Text-typed numeric fields: dtype + parseability.
    for col in ("streams", "in_deezer_playlists"):
        if col in df.columns:
            measurements[f"{col}_dtype"] = str(df[col].dtype)
            numeric, failures = _to_numeric(df[col])
            measurements[f"{col}_parse_failures"] = len(failures)
            measurements[f"{col}_parse_failure_examples"] = failures[:5]
            measurements[f"{col}_numeric_min"] = float(numeric.min()) if numeric.notna().any() else None
            measurements[f"{col}_numeric_max"] = float(numeric.max()) if numeric.notna().any() else None

    # Designated target column: none exists in the raw schema.
    measurements["target_column"] = None
    measurements["target_type"] = None

    # released_year span and std.
    if "released_year" in df.columns:
        numeric, _ = _to_numeric(df["released_year"])
        valid = numeric.dropna()
        measurements["released_year_min"] = int(valid.min()) if len(valid) else None
        measurements["released_year_max"] = int(valid.max()) if len(valid) else None
        measurements["released_year_std"] = round(float(valid.std()), 2) if len(valid) > 1 else None

    # Platform metric ranges.
    platform_ranges: Dict[str, Dict[str, Any]] = {}
    for col in PLATFORM_METRIC_COLUMNS:
        if col in df.columns:
            numeric, _ = _to_numeric(df[col])
            valid = numeric.dropna()
            platform_ranges[col] = {
                "min": float(valid.min()) if len(valid) else None,
                "max": float(valid.max()) if len(valid) else None,
            }
    measurements["platform_ranges"] = platform_ranges

    return measurements


def _validate_evidence(profile_evidence: List[Dict[str, Any]], measurements: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Compare each profile_evidence claim against measured values."""
    outcomes: List[Dict[str, Any]] = []
    for item in profile_evidence:
        eid = item["evidence_id"]
        var = item["variable"]
        outcome: Dict[str, Any] = {"evidence_id": eid, "variable": var, "claim": item["claim"]}

        if eid == "PE01":
            measured = measurements.get("key_missing_pct")
            outcome.update({
                "claimed_missing_pct": item["claimed_missing_pct"],
                "measured_missing_pct": measured,
                "measured_missing_count": measurements.get("key_missing_count"),
                "confirmed": measured is not None and abs(measured - item["claimed_missing_pct"]) < 0.05,
            })
        elif eid == "PE02":
            measured = measurements.get("in_shazam_charts_missing_pct")
            outcome.update({
                "claimed_missing_pct": item["claimed_missing_pct"],
                "measured_missing_pct": measured,
                "measured_missing_count": measurements.get("in_shazam_charts_missing_count"),
                "confirmed": measured is not None and abs(measured - item["claimed_missing_pct"]) < 0.05,
            })
        elif eid == "PE03":
            dtype = measurements.get("streams_dtype")
            outcome.update({
                "claimed_dtype": item["claimed_dtype"],
                "measured_dtype": dtype,
                "parse_failures": measurements.get("streams_parse_failures"),
                "confirmed": dtype is not None and ("object" in dtype or "str" in dtype),
            })
        elif eid == "PE04":
            dtype = measurements.get("in_deezer_playlists_dtype")
            outcome.update({
                "claimed_dtype": item["claimed_dtype"],
                "measured_dtype": dtype,
                "parse_failures": measurements.get("in_deezer_playlists_parse_failures"),
                "confirmed": dtype is not None and ("object" in dtype or "str" in dtype),
            })
        elif eid == "PE05":
            outcome.update({
                "claimed_target_column": item["claimed_target_column"],
                "measured_target_column": measurements.get("target_column"),
                "measured_target_type": measurements.get("target_type"),
                "confirmed": measurements.get("target_column") is None and measurements.get("target_type") is None,
            })
        elif eid == "PE06":
            measured_min = measurements.get("released_year_min")
            measured_max = measurements.get("released_year_max")
            measured_std = measurements.get("released_year_std")
            outcome.update({
                "claimed_min": item["claimed_min"],
                "claimed_max": item["claimed_max"],
                "claimed_std": item["claimed_std"],
                "measured_min": measured_min,
                "measured_max": measured_max,
                "measured_std": measured_std,
                "confirmed": (
                    measured_min == item["claimed_min"]
                    and measured_max == item["claimed_max"]
                    and measured_std is not None
                    and abs(measured_std - item["claimed_std"]) < 0.5
                ),
            })
        elif eid == "PE07":
            ranges = measurements.get("platform_ranges", {})
            sp_max = ranges.get("in_spotify_playlists", {}).get("max")
            dz_max = ranges.get("in_deezer_charts", {}).get("max")
            outcome.update({
                "claimed_in_spotify_playlists_max": item["claimed_in_spotify_playlists_max"],
                "claimed_in_deezer_charts_max": item["claimed_in_deezer_charts_max"],
                "measured_in_spotify_playlists_max": sp_max,
                "measured_in_deezer_charts_max": dz_max,
                "confirmed": (
                    sp_max is not None
                    and dz_max is not None
                    and abs(sp_max - item["claimed_in_spotify_playlists_max"]) < 1
                    and abs(dz_max - item["claimed_in_deezer_charts_max"]) < 1
                ),
            })
        outcomes.append(outcome)
    return outcomes


def build_limitation_register(
    profile_evidence: List[Dict[str, Any]],
    upstream_findings: Dict[str, Any],
    measurements: Optional[Dict[str, Any]] = None,
) -> List[Dict[str, Any]]:
    """Build the structured limitation register from measured dataset values."""
    if measurements is None:
        measurements = _measure_dataset()

    upstream_available = bool(upstream_findings)
    upstream_tasks = sorted(upstream_findings.keys())
    upstream_note = (
        f"Upstream R1 findings available for tasks: {', '.join(upstream_tasks)}."
        if upstream_available
        else "Upstream R1 findings were unavailable; register relies on raw-data validation and supplied profile_evidence."
    )

    key_pct = measurements.get("key_missing_pct")
    key_cnt = measurements.get("key_missing_count")
    shazam_pct = measurements.get("in_shazam_charts_missing_pct")
    shazam_cnt = measurements.get("in_shazam_charts_missing_count")
    streams_dtype = measurements.get("streams_dtype")
    deezer_dtype = measurements.get("in_deezer_playlists_dtype")
    ry_min = measurements.get("released_year_min")
    ry_max = measurements.get("released_year_max")
    ry_std = measurements.get("released_year_std")
    ranges = measurements.get("platform_ranges", {})
    sp_max = ranges.get("in_spotify_playlists", {}).get("max")
    dz_max = ranges.get("in_deezer_charts", {}).get("max")

    register: List[Dict[str, Any]] = []

    register.append({
        "limitation_id": LIMITATION_IDS["key_missing"],
        "issue": "missing 'key' values",
        "affected_variables": ["key"],
        "observed_value": f"{key_cnt} missing of {measurements.get('row_count')} rows ({key_pct}%)",
        "likely_consequence": (
            "Songs with unknown musical key are excluded from any key-based comparison, "
            "which can bias key-vs-popularity conclusions if missingness is non-random; "
            "treating missing as a numeric key value would distort key distributions and "
            "any key effect estimates."
        ),
        "evidence_source": f"raw dataset measurement (data/raw/spotify-songs-2023.csv); {upstream_note}",
    })

    register.append({
        "limitation_id": LIMITATION_IDS["in_shazam_charts_missing"],
        "issue": "missing 'in_shazam_charts' values",
        "affected_variables": ["in_shazam_charts"],
        "observed_value": f"{shazam_cnt} missing of {measurements.get('row_count')} rows ({shazam_pct}%)",
        "likely_consequence": (
            "Cross-platform comparisons involving Shazam chart presence are based on a "
            "reduced sample; if missingness correlates with popularity, Shazam-based "
            "conclusions about cross-platform reach may be biased and not directly "
            "comparable to fully observed platform metrics."
        ),
        "evidence_source": f"raw dataset measurement (data/raw/spotify-songs-2023.csv); {upstream_note}",
    })

    register.append({
        "limitation_id": LIMITATION_IDS["streams_text"],
        "issue": "'streams' stored as text",
        "affected_variables": ["streams"],
        "observed_value": (
            f"dtype={streams_dtype}; parse_failures={measurements.get('streams_parse_failures')}; "
            f"numeric range {measurements.get('streams_numeric_min')}-{measurements.get('streams_numeric_max')}"
        ),
        "likely_consequence": (
            "Any analysis treating streams as numeric requires explicit coercion; naive "
            "string handling would misorder or drop values, corrupting popularity rankings "
            "and stream-based comparisons."
        ),
        "evidence_source": f"raw dataset measurement (data/raw/spotify-songs-2023.csv); {upstream_note}",
    })

    register.append({
        "limitation_id": LIMITATION_IDS["in_deezer_playlists_text"],
        "issue": "'in_deezer_playlists' stored as text",
        "affected_variables": ["in_deezer_playlists"],
        "observed_value": (
            f"dtype={deezer_dtype}; parse_failures={measurements.get('in_deezer_playlists_parse_failures')}; "
            f"numeric range {measurements.get('in_deezer_playlists_numeric_min')}-{measurements.get('in_deezer_playlists_numeric_max')}"
        ),
        "likely_consequence": (
            "Deezer playlist counts must be coerced before aggregation or correlation; "
            "otherwise Deezer-based engagement comparisons are unreliable and not "
            "comparable to numeric platform metrics."
        ),
        "evidence_source": f"raw dataset measurement (data/raw/spotify-songs-2023.csv); {upstream_note}",
    })

    register.append({
        "limitation_id": LIMITATION_IDS["no_designated_target"],
        "issue": "absence of a designated target column",
        "affected_variables": ["target_column", "target_type"],
        "observed_value": "target_column=None, target_type=None (no designated outcome in the raw schema)",
        "likely_consequence": (
            "There is no single canonical popularity outcome; conclusions about 'music "
            "popularity' depend on which proxy (streams, playlist counts, chart presence) "
            "is chosen, and different proxies can yield different conclusions."
        ),
        "evidence_source": f"raw dataset schema inspection; {upstream_note}",
    })

    register.append({
        "limitation_id": LIMITATION_IDS["wide_release_year_span"],
        "issue": "wide release-year span",
        "affected_variables": ["released_year"],
        "observed_value": f"min={ry_min}, max={ry_max}, std={ry_std}",
        "likely_consequence": (
            "The wide span mixes eras with very different streaming/measurement regimes; "
            "pooled popularity conclusions may be dominated by recent releases and are "
            "not directly comparable across eras without cohort stratification."
        ),
        "evidence_source": f"raw dataset measurement (data/raw/spotify-songs-2023.csv); {upstream_note}",
    })

    register.append({
        "limitation_id": LIMITATION_IDS["unequal_platform_ranges"],
        "issue": "unequal platform metric ranges",
        "affected_variables": list(PLATFORM_METRIC_COLUMNS),
        "observed_value": (
            f"in_spotify_playlists max={sp_max} vs in_deezer_charts max={dz_max}; "
            "platform metrics span very different scales"
        ),
        "likely_consequence": (
            "Raw platform metrics are not on a common scale, so direct cross-platform "
            "comparisons or unnormalized aggregation would over-weight high-range "
            "platforms; cross-platform conclusions require scale-aware normalization."
        ),
        "evidence_source": f"raw dataset measurement (data/raw/spotify-songs-2023.csv); {upstream_note}",
    })

    register.sort(key=lambda r: r["limitation_id"])
    return register


def attach_qualifying_language(register: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Attach the exact qualifying language required for each limitation."""
    language = {
        LIMITATION_IDS["key_missing"]: (
            "Conclusions involving key must note ~{pct}% missing and treat missing as a "
            "distinct category, not a value."
        ),
        LIMITATION_IDS["in_shazam_charts_missing"]: (
            "Conclusions involving in_shazam_charts must note ~{pct}% missing and be "
            "restricted to the observed subset; cross-platform comparisons must state "
            "the reduced Shazam coverage."
        ),
        LIMITATION_IDS["streams_text"]: (
            "Conclusions involving streams must state that streams were stored as text and "
            "explicitly coerced to numeric before analysis."
        ),
        LIMITATION_IDS["in_deezer_playlists_text"]: (
            "Conclusions involving in_deezer_playlists must state that the field was stored "
            "as text and explicitly coerced to numeric before analysis."
        ),
        LIMITATION_IDS["no_designated_target"]: (
            "Conclusions about music popularity must name the specific proxy outcome used "
            "(e.g., streams or a platform metric) and must not imply a single canonical "
            "popularity target."
        ),
        LIMITATION_IDS["wide_release_year_span"]: (
            "Conclusions about popularity must acknowledge the {min}-{max} release-year "
            "span and avoid pooled era comparisons without cohort stratification."
        ),
        LIMITATION_IDS["unequal_platform_ranges"]: (
            "Cross-platform conclusions must note that platform metrics have unequal ranges "
            "and must use scale-aware normalization rather than raw-value comparison."
        ),
    }

    for entry in register:
        lid = entry["limitation_id"]
        template = language.get(lid, "")
        if lid == LIMITATION_IDS["key_missing"]:
            pct = _extract_pct(entry["observed_value"])
            entry["qualifying_language"] = template.format(pct=pct)
        elif lid == LIMITATION_IDS["in_shazam_charts_missing"]:
            pct = _extract_pct(entry["observed_value"])
            entry["qualifying_language"] = template.format(pct=pct)
        elif lid == LIMITATION_IDS["wide_release_year_span"]:
            obs = entry["observed_value"]
            mn = obs.split("min=")[1].split(",")[0] if "min=" in obs else "?"
            mx = obs.split("max=")[1].split(",")[0] if "max=" in obs else "?"
            entry["qualifying_language"] = template.format(min=mn, max=mx)
        else:
            entry["qualifying_language"] = template
    return register


def _extract_pct(observed_value: str) -> str:
    """Extract the percentage token from an observed_value string."""
    if "(" in observed_value and "%" in observed_value:
        return observed_value.split("(")[1].split("%")[0]
    return "?"


def write_limitation_register_evidence(
    run_id: str, register: List[Dict[str, Any]]
) -> Dict[str, str]:
    """Write the two required evidence artifacts from the actual register."""
    ev_dir = data_loader.evidence_dir(run_id, RESPONSIBILITY_ID, TASK_ID)
    data_loader.ensure_dir(ev_dir)

    csv_path = os.path.join(ev_dir, "limitation_register.csv")
    columns = [
        "limitation_id",
        "affected_variables",
        "observed_value",
        "likely_consequence",
        "qualifying_language",
        "evidence_source",
    ]
    with open(csv_path, "w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=columns)
        writer.writeheader()
        for entry in sorted(register, key=lambda r: r["limitation_id"]):
            writer.writerow({
                "limitation_id": entry["limitation_id"],
                "affected_variables": ";".join(entry["affected_variables"]),
                "observed_value": entry["observed_value"],
                "likely_consequence": entry["likely_consequence"],
                "qualifying_language": entry["qualifying_language"],
                "evidence_source": entry["evidence_source"],
            })

    md_path = os.path.join(ev_dir, "limitation_register.md")
    lines = [
        "# R9 T1 — Limitation Register (Spotify songs dataset)",
        "",
        "Structured limitation register consolidating dataset-profile evidence and "
        "upstream data-quality findings. Each section records the affected variables, "
        "the observed value measured against the actual dataset, the likely consequence "
        "for interpretation/comparability, and the qualifying language required.",
        "",
    ]
    for entry in sorted(register, key=lambda r: r["limitation_id"]):
        lines.append(f"## {entry['limitation_id']} — {entry['issue']}")
        lines.append("")
        lines.append(f"- **Affected variables:** {', '.join(entry['affected_variables'])}")
        lines.append(f"- **Observed value:** {entry['observed_value']}")
        lines.append(f"- **Likely consequence:** {entry['likely_consequence']}")
        lines.append(f"- **Evidence source:** {entry['evidence_source']}")
        lines.append(f"- **Qualifying language:** {entry['qualifying_language']}")
        lines.append("")
    with open(md_path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines))

    return {"R9_T1_E01": csv_path, "R9_T1_E02": md_path}


def run_limitation_register(run_id: str) -> Dict[str, Any]:
    """Orchestrate T1: load evidence, build register, attach language, write evidence."""
    errors: List[str] = []
    limitations: List[str] = []

    profile_evidence = load_profile_evidence()
    upstream_findings = load_upstream_quality_findings(run_id)
    if not upstream_findings:
        limitations.append(
            "Upstream R1 data-quality findings were unavailable; register relies on "
            "raw-data validation and the supplied profile_evidence."
        )
    limitations.append(
        "Prompt-vs-contract conflict: the task prompt explicitly instructs validating "
        "profile evidence against data/raw/spotify-songs-2023.csv, while the responsibility "
        "global acceptance criteria state no task reads data/raw/ directly. This task follows "
        "the explicit task-prompt instruction (read-only, needed columns only) to verify the "
        "claims; the conflict is reported here for resolution at the responsibility level."
    )

    measurements = _measure_dataset()
    validation = _validate_evidence(profile_evidence, measurements)

    register = build_limitation_register(profile_evidence, upstream_findings, measurements)
    register = attach_qualifying_language(register)

    evidence_paths = write_limitation_register_evidence(run_id, register)

    evidence_artifacts = [
        {
            "artifact_id": "R9_T1_E01",
            "path": evidence_paths["R9_T1_E01"],
            "format": "csv",
            "description": (
                "Structured limitation register covering every material data-quality and "
                "coverage issue named in the task, with affected variables, observed values "
                "validated against the actual data, likely consequence, qualifying language, "
                "and evidence source."
            ),
            "purpose": "Detailed tabular evidence supporting the limitation register conclusions.",
        },
        {
            "artifact_id": "R9_T1_E02",
            "path": evidence_paths["R9_T1_E02"],
            "format": "md",
            "description": (
                "Human-readable rendering of the limitation register with one section per "
                "limitation, including the qualifying language that must accompany "
                "conclusions depending on each limitation."
            ),
            "purpose": "Narrative evidence supporting the limitation register conclusions.",
        },
    ]

    discrepancies = [v for v in validation if not v.get("confirmed")]

    findings = {
        "responsibility_id": RESPONSIBILITY_ID,
        "task_id": TASK_ID,
        "run_id": run_id,
        "status": "completed" if not errors else "partial",
        "row_count": measurements.get("row_count"),
        "limitation_register": [
            {
                "limitation_id": e["limitation_id"],
                "issue": e["issue"],
                "affected_variables": e["affected_variables"],
                "observed_value": e["observed_value"],
                "likely_consequence": e["likely_consequence"],
                "qualifying_language": e["qualifying_language"],
                "evidence_source": e["evidence_source"],
            }
            for e in register
        ],
        "validation_outcome": {
            "all_claims_checked": len(validation) == len(profile_evidence),
            "items": validation,
            "discrepancies": discrepancies,
        },
        "evidence_artifacts": evidence_artifacts,
        "limitations": limitations,
        "errors": errors,
    }

    findings_path = data_loader.findings_path(run_id, RESPONSIBILITY_ID, TASK_ID)
    data_loader.write_json(findings_path, findings)
    return findings
