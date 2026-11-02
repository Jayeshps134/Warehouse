# T1 — Outcome Candidate Evaluation (Responsibility R7, run `spotify_plan_01`)

## Task Context

T1 asked which available music-performance measures are defensible primary and secondary predictive-modeling outcomes, comparing candidates (Spotify streams; Spotify/Apple/Deezer/Shazam chart metrics; platform playlist inclusion/count fields) on interpretability, coverage/missingness, measurement scale, definitional ambiguity, and overlap with likely predictors — then to recommend one primary outcome plus at least one alternative, assign each a modeling type (continuous, count/rank/ordinal, or pre-existing binary indicator only), and construct no derived targets. Expected deliverables and acceptance criteria were **not supplied** in the task context, so conformance can only be assessed against the task description itself. Task context additionally noted the profile had `target_column=None` and `target_type=None`, `streams` profiled as `str` with 949 unique values in 953 rows, and `in_shazam_charts` with 50 missing (5.25%).

## Work Completed

The finding reports evaluation of **8 candidate outcome fields** (`streams`, four chart metrics, three playlist-count metrics) with per-field coverage, missingness, unique counts, observed ranges, scale, ambiguity, and predictor-overlap flags. It names a primary outcome, two alternatives, and each one's modeling type, and asserts `no_derived_targets_constructed: true`. Three self-reported validation checks passed: `all_candidate_outcomes_evaluated`, `primary_and_alternative_selected`, `no_derived_targets` (self-reported; not independently verified here).

## Recommendation (analysis output, not an acceptance decision)

| Role | Outcome | Modeling type | Stated justification (condensed) |
|---|---|---|---|
| Primary | `streams` | Continuous | Most direct, interpretable measure of track consumption; full coverage with numeric analysis-ready representation (processed platform-engagement CSV); continuous magnitude suited to regression. |
| Alternative | `in_spotify_playlists` | Count/rank/ordinal | Full coverage, wide non-negative integer range, interpretable as playlist reach; must be excluded from predictors when used as target. |
| Alternative | `in_spotify_charts` | Count/rank/ordinal | Full coverage, interpretable as chart presence/count, bounded count/ordinal; appearance-vs-rank definition ambiguity is a limitation. |

Condition attached by the finding: `streams` is only a defensible candidate because a numeric analysis-ready representation exists from prior preparation; the **raw CSV stores `streams` as `str`**.

## Candidate Comparison (observed values, n = 953 rows)

| Field | Non-missing / missing (%) | Unique | Observed min–max | Scale | Predictor overlap |
|---|---|---|---|---|---|
| `streams` | 952 / 1 (0.1049%) | 948 | 2,762 – 3,703,895,074 | Continuous, non-negative count-like magnitude (large integers) | Yes |
| `in_spotify_charts` | 953 / 0 (0%) | 82 | 0 – 147 | Count/rank-like integer, bounded small range | Yes |
| `in_apple_charts` | 953 / 0 (0%) | 172 | 0 – 275 | Count/rank-like integer | Yes |
| `in_deezer_charts` | 953 / 0 (0%) | 34 | 0 – 58 | Count/rank-like integer, narrow range | Yes |
| `in_shazam_charts` | 903 / 50 (5.2466%) | 198 | 0 – 1,451 | Count/rank-like integer | Yes |
| `in_spotify_playlists` | 953 / 0 (0%) | 879 | 31 – 52,898 | Count, non-negative integer, wide range | Yes |
| `in_apple_playlists` | 953 / 0 (0%) | 234 | 0 – 672 | Count, non-negative integer | Yes |
| `in_deezer_playlists` | 953 / 0 (0%) | 348 | 0 – 12,367 | Count, non-negative integer | Yes |

Key reported counts: `n_rows` = 953; `streams_observed_dtype` = `float64`; `streams_unique_count` = 948.

## Interpretation Preserved from the Finding

- **Chart fields:** named with an `in_*` convention suggesting presence, but values are counts; whether they encode appearances, count of positions, or peak rank is unresolved. This ambiguity applies to all four chart fields.
- **`in_deezer_charts`:** narrow value range (0–58, 34 unique values) is stated to limit discriminative power.
- **`in_shazam_charts`:** incomplete coverage (50 missing, 5.2466%) plus definitional ambiguity weakens it as a primary target.
- **Playlist-count fields:** platform-engagement measures that are also plausible predictors; using them as targets creates leakage risk.
- **All 8 candidates** are flagged `predictor_overlap: true`.

## Exceptions and Discrepancies (reported, not resolved)

- **`streams` unique count:** profile reported 949 unique values among 953 rows; the finding observed **948** unique in the analysis-ready frame.
- **`streams` dtype:** profile reported `str`; observed `float64` in the analysis-ready frame (attributed to the processed platform-engagement CSV prepared earlier).
- The finding treats both differences as consequences of prior numeric preparation and does not reconcile them against the raw CSV.
- **`in_shazam_charts` missingness:** observed 50 (5.2466%), consistent with the profile's ~50 (5.25%).
- Minor internal tension: `in_spotify_playlists` is described as a "non-negative integer" count but the observed range starts at 31 (no observed zeros); the finding does not comment on this.

## Limitations

- Chart and playlist field definitions (appearances vs. rank vs. inclusion) are ambiguous.
- Platform-engagement fields overlap with the predictor space and must be excluded from predictors when used as targets.
- `in_shazam_charts` missing values limit its use as a primary target.
- `streams` usability as a continuous target depends on the external processed CSV; the raw field is textual.

## Outstanding Issues

- **Binary indicator candidate not evaluated:** the task description permitted an existing binary indicator only if already available; the finding's 8-field candidate set contains no binary indicator and does not state whether one exists in the dataset. Whether any was available is therefore **not reported**.
- Expected deliverables and acceptance criteria were not supplied, so completeness against them is **not assessed**.
- No downstream guidance is given on handled/complete-case treatment of the 1 missing `streams` value or the 50 missing `in_shazam_charts` values if those fields are used.
- The comparison gives no explicit statement on overlap *between* outcome candidates (e.g., streams vs. playlist counts), only overlap with predictors.

## Detailed Evidence

Separate files referenced by the finding; contents were **not** inspected.

- `R7_T1_E01` — `output/runs/spotify_plan_01/evidence/R7_T1/outcome_candidate_comparison.csv` (csv, 8 records). Per-candidate comparison with observed dtype, coverage, missingness, unique counts, ranges, interpretability/scale/ambiguity notes, predictor-overlap flag, and `recommended_role`. Columns: `outcome_field`, `observed_dtype`, `non_missing_count`, `missing_count`, `missing_pct`, `unique_count`, `observed_min`, `observed_max`, `interpretability_note`, `scale_note`, `ambiguity_note`, `predictor_overlap_flag`, `recommended_role`. Supports the outcome recommendation and modeling-type assignment.
- `R7_T1_E02` — `output/runs/spotify_plan_01/evidence/R7_T1/outcome_recommendation.json` (json). Structured recommendation with primary outcome, primary modeling type, primary justification, alternative outcomes, and a derived-targets-constructed statement. Columns: `primary_outcome`, `primary_modeling_type`, `primary_justification`, `alternative_outcomes`, `derived_targets_constructed`. Machine-readable record of the task conclusion.

## Source References

- Run: `spotify_plan_01`; responsibility `R7`; task `T1`.
- Referenced but not supplied as an artifact: the "processed platform-engagement CSV" from which the numeric `streams` representation and `float64` dtype were taken (no path given in the finding).
