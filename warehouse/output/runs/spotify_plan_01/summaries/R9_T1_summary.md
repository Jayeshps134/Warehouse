# T1 — Data-quality and coverage limitation register (R9)

**Task ID:** `T1`  
**Reported finding status:** `completed`  
**Responsibility / run:** `R9` / `spotify_plan_01`  
**Row count used for missingness denominators:** 953

## Task context

The task was intended to consolidate supplied dataset-profile evidence and upstream data-quality findings into a structured limitation register covering seven named issues, including missing `key` and `in_shazam_charts` values, text-typed `streams` and `in_deezer_playlists`, absence of a designated target column, wide release-year coverage, and unequal platform metric ranges. Expected deliverables and acceptance criteria were not supplied in the task context.

## Work completed

The finding reports a completed limitation register with seven entries, `L01`–`L07`, covering all seven issues named in the task. It also reports validation of seven profile-evidence claims against the actual data. Validation records `all_claims_checked: true`, all seven claims confirmed, `discrepancies: []`, and `errors: []`.

## Limitation register

- **L01 — Missing `key` values.** Affected variable: `key`. Observed: 95 missing of 953 rows (9.97%). Likely consequence: songs with unknown musical key are excluded from key-based comparisons, which can bias key-vs-popularity conclusions if missingness is non-random; treating missing as a numeric key value would distort key distributions and effect estimates. Required qualifying language: conclusions involving key must note ~9.97% missing and treat missing as a distinct category, not a value.

- **L02 — Missing `in_shazam_charts` values.** Affected variable: `in_shazam_charts`. Observed: 50 missing of 953 rows (5.25%). Likely consequence: cross-platform comparisons involving Shazam chart presence are based on a reduced sample; if missingness correlates with popularity, Shazam-based conclusions about cross-platform reach may be biased and not directly comparable to fully observed platform metrics. Required qualifying language: conclusions involving `in_shazam_charts` must note ~5.25% missing and be restricted to the observed subset; cross-platform comparisons must state the reduced Shazam coverage.

- **L03 — `streams` stored as text.** Affected variable: `streams`. Observed: `dtype=str`; `parse_failures=1`; numeric range 2762.0–3703895074.0. Likely consequence: any analysis treating streams as numeric requires explicit coercion; naive string handling would misorder or drop values, corrupting popularity rankings and stream-based comparisons. Required qualifying language: conclusions involving streams must state that streams were stored as text and explicitly coerced to numeric before analysis.

- **L04 — `in_deezer_playlists` stored as text.** Affected variable: `in_deezer_playlists`. Observed: `dtype=str`; `parse_failures=79`; numeric range 0.0–974.0. Likely consequence: Deezer playlist counts must be coerced before aggregation or correlation; otherwise Deezer-based engagement comparisons are unreliable and not comparable to numeric platform metrics. Required qualifying language: conclusions involving `in_deezer_playlists` must state that the field was stored as text and explicitly coerced to numeric before analysis.

- **L05 — Absence of a designated target column.** Affected variables: `target_column`, `target_type`. Observed: `target_column=None`, `target_type=None`; no designated outcome in the raw schema. Likely consequence: there is no single canonical popularity outcome; conclusions about “music popularity” depend on the chosen proxy—streams, playlist counts, or chart presence—and different proxies can yield different conclusions. Required qualifying language: conclusions about music popularity must name the specific proxy outcome used and must not imply a single canonical popularity target.

- **L06 — Wide release-year span.** Affected variable: `released_year`. Observed: minimum 1930, maximum 2023, standard deviation 11.12; the profile claim was approximately 11.1. Likely consequence: the wide span mixes eras with very different streaming and measurement regimes; pooled popularity conclusions may be dominated by recent releases and are not directly comparable across eras without cohort stratification. Required qualifying language: conclusions about popularity must acknowledge the 1930–2023 release-year span and avoid pooled era comparisons without cohort stratification.

- **L07 — Unequal platform metric ranges.** Affected variables: `in_spotify_playlists`, `in_spotify_charts`, `in_apple_playlists`, `in_apple_charts`, `in_deezer_playlists`, `in_deezer_charts`, `in_shazam_charts`. Observed example: `in_spotify_playlists` maximum 52898.0 versus `in_deezer_charts` maximum 58.0; platform metrics span very different scales. Likely consequence: raw platform metrics are not on a common scale, so direct cross-platform comparisons or unnormalized aggregation would over-weight high-range platforms; cross-platform conclusions require scale-aware normalization. Required qualifying language: cross-platform conclusions must note unequal metric ranges and must use scale-aware normalization rather than raw-value comparison.

All register entries cite raw dataset measurement (`data/raw/spotify-songs-2023.csv`) and upstream R1 findings available for tasks `T1`, `T2`, `T3`, `T4`; `L05` cites raw dataset schema inspection.

## Validation outcome

`all_claims_checked: true`; `discrepancies: []`; all listed claims confirmed.

| Evidence ID | Variable | Claim | Measured validation | Confirmed |
|---|---|---|---|---|
| `PE01` | `key` | Missing ~9.97% | Measured 9.97%, 95 missing rows | `true` |
| `PE02` | `in_shazam_charts` | Missing ~5.25% | Measured 5.25%, 50 missing rows | `true` |
| `PE03` | `streams` | Stored as text | Measured dtype `str`; `parse_failures=1` | `true` |
| `PE04` | `in_deezer_playlists` | Stored as text | Measured dtype `str`; `parse_failures=79` | `true` |
| `PE05` | `target_column` | No designated target (`None`, `None`) | Measured `target_column=None`; `target_type=None` | `true` |
| `PE06` | `released_year` | Span 1930–2023, std ~11.1 | Measured 1930–2023; std 11.12 | `true` |
| `PE07` | `platform_metrics` | Unequal ranges, e.g. 52,898 vs 58 | Measured `in_spotify_playlists` max 52898.0; `in_deezer_charts` max 58.0 | `true` |

Observed values and validation results are measurements. The “likely consequence” and “qualifying language” content is interpretation and recommended reporting language, not empirically tested outcomes.

## Limitations, caveats, and outstanding issues

- The finding reports a prompt-vs-contract conflict: the task prompt explicitly instructed validating profile evidence against `data/raw/spotify-songs-2023.csv`, while the responsibility’s global acceptance criteria reportedly state that no task reads `data/raw/` directly. The task followed the explicit task-prompt instruction on a read-only, needed-columns-only basis; the conflict is reported for responsibility-level resolution.
- Expected deliverables and acceptance criteria were not supplied, so formal deliverable satisfaction and acceptance cannot be verified from this input. The finding does not report an acceptance decision.
- No errors are reported. No discrepancies are reported between claimed and measured values.

## Detailed evidence

The following are separate files referenced by the finding; their contents were not inspected for this summary.

- `R9_T1_E01` — `output/runs/spotify_plan_01/evidence/R9_T1/limitation_register.csv` (CSV). Structured limitation register covering every material data-quality and coverage issue named in the task, with affected variables, observed values validated against the actual data, likely consequence, qualifying language, and evidence source. Purpose: detailed tabular evidence supporting the limitation register conclusions.
- `R9_T1_E02` — `output/runs/spotify_plan_01/evidence/R9_T1/limitation_register.md` (Markdown). Human-readable rendering of the limitation register with one section per limitation, including the qualifying language that must accompany conclusions depending on each limitation. Purpose: narrative evidence supporting the limitation register conclusions.
