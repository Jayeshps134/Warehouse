# T4 — Alternative Platform Outcome Model Development (Responsibility R7, Run `spotify_plan_01`)

## Task Context

T4 required selecting a non-stream platform chart or playlist field as an alternative music-performance outcome, retaining its native count/rank/presence semantics, choosing an outcome-appropriate model family, fitting one interpretable baseline and one flexible alternative from metadata, release, audio, and non-leaking platform predictors, and documenting target semantics, assumptions, predictor list, and fitted artifacts. Final performance, robustness, and generalization assessment were explicitly to be deferred. No expected deliverables or acceptance criteria were supplied in the task context, so completion is assessed against the task description only.

## Work Completed (as reported)

- Profiled seven candidate platform outcome fields and selected `in_spotify_playlists` as the modeled outcome.
- Fitted two models on a leakage-filtered 40-predictor set: a Poisson GLM baseline and a random-forest alternative.
- Documented target semantics, model assumptions, predictor set by source group, leakage exclusions, hyperparameter grids, and artifact paths.
- Explicitly deferred final performance assessment (`final_performance_deferred: true`). No errors were reported (`errors: []`).

## Selected Outcome and Rationale

- **Outcome:** `in_spotify_playlists`
- **Target semantics:** count — non-negative integer playlist inclusion count; native count scale retained with no derived target.
- **Stated selection rationale:** alignment with T1's alternative recommendation, no missing values, wide non-negative integer range, interpretable as playlist reach.
- **Observed distribution:** n = 953 rows, 0 missing, 879 unique values, min = 31.0, max = 52,898.0.

Note: the modeled field is a playlist field, not one of the chart fields enumerated as examples in the task text; the task explicitly permitted "chart or playlist fields", so this is in scope as written.

## Candidate Outcome Profiles (observation)

All seven fields were present in the loaded frame. All are `float64` in the observed dtype despite integer-like content.

| Field | Native semantics | Non-missing | Missing (%) | Unique | Min | Max |
|---|---|---|---|---|---|---|
| `in_spotify_charts` | count/rank (bounded non-negative integer chart appearances) | 953 | 0 (0.0) | 82 | 0.0 | 147.0 |
| `in_apple_charts` | count/rank (bounded) | 953 | 0 (0.0) | 172 | 0.0 | 275.0 |
| `in_deezer_charts` | count/rank (bounded) | 953 | 0 (0.0) | 34 | 0.0 | 58.0 |
| `in_shazam_charts` | count/rank (unbounded) | 903 | 50 (5.2466) | 198 | 0.0 | 1451.0 |
| `in_spotify_playlists` | count (playlist inclusions) | 953 | 0 (0.0) | 879 | 31.0 | 52,898.0 |
| `in_apple_playlists` | count (playlist inclusions) | 953 | 0 (0.0) | 234 | 0.0 | 672.0 |
| `in_deezer_playlists` | count (playlist inclusions) | 953 | 0 (0.0) | 348 | 0.0 | 12,367.0 |

These observed values are consistent with the profile evidence supplied in task context (e.g., `in_spotify_charts` 82 unique / 0–147; `in_apple_charts` 172 unique / 0–275; `in_deezer_charts` 34 unique / 0–58; `in_shazam_charts` 50 missing = 5.25%). The finding's `profile_discrepancy_notes` states values were taken from the actual loaded analysis frame and that chart fields differ in range/cardinality "as expected"; no substantive discrepancy is reported.

## Fitted Models

| Model ID | Family (as labeled) | Role | Chosen hyperparameters | Artifact |
|---|---|---|---|---|
| `platform_outcome_poisson_baseline` | `regularized_count_regression_poisson_glm` | interpretable baseline | `alpha: 0.0` | `output/runs/spotify_plan_01/evidence/R7_T4/platform_outcome_poisson_baseline.joblib` |
| `platform_outcome_random_forest_alternative` | `tree_based_ensemble_random_forest` | flexible alternative | `max_depth: 12`, `min_samples_leaf: 2`, `n_estimators: 200` | `output/runs/spotify_plan_01/evidence/R7_T4/platform_outcome_random_forest_alternative.joblib` |

- The baseline is labeled "regularized" but the selected penalty is `alpha = 0.0`, i.e., the grid's no-penalty setting. Both the label and the selected value are reported as supplied; the summary does not resolve this labeling tension.
- No fitted coefficients, feature importances, predicted values, or fit statistics are reported in the finding.

## Predictor Set

- **Total predictors:** 40 (`n_predictors: 40`).
- **Selected outcome excluded from predictors:** `true`.
- **Groups as reported:**
  - `track/artist metadata` (1): `artist_count_is_group`
  - `artist_count` (1): `artist_count`
  - `release timing` (8): `released_year`, `released_month`, `released_day`, `quarter`, `season`, `release_age`, `month_sin`, `month_cos`
  - `audio features` (30): `bpm`, `key`, `mode`, plus percent-scaled features `danceability_pct`, `valence_pct`, `energy_pct`, `acousticness_pct`, `instrumentalness_pct`, `liveness_pct`, `speechiness_pct`; z-scores of `bpm` and all seven percent features; `log1p` transforms of `instrumentalness_pct`, `liveness_pct`, `speechiness_pct`; `mode_is_major`; one-hot key indicators `key_a`…`key_g`; and `key_missing`
  - `non-leaking platform indicators` (0): empty list
- `artist_count_is_group` and `artist_count` appear in separate source groups, so the grouping is not a strict partition of unique variables.

## Leakage Handling

All seven platform engagement fields were excluded from predictors: `in_spotify_charts`, `in_apple_charts`, `in_deezer_charts`, `in_shazam_charts`, `in_spotify_playlists`, `in_apple_playlists`, `in_deezer_playlists`. Stated rationale: all platform engagement fields are direct components or contemporaneous proxies of the selected platform outcome. `retained_platform_indicators` is empty.

## Train/Validation and Selection Procedure

- Split: `test_size = 0.2`, `random_state = 42`, `n_train = 762`, `n_val = 191` (sums to 953, matching the observed row count).
- Poisson alpha grid: `[0.0, 0.001, 0.01, 0.1]`; best `alpha = 0.0`.
- Random-forest grid (2 candidates): `{n_estimators: 200, max_depth: null, min_samples_leaf: 1}` and `{n_estimators: 200, max_depth: 12, min_samples_leaf: 2}`; best = the second.
- Explicit note: "Validation metrics used only for hyperparameter selection; not reported as final performance." No validation metric values are disclosed in the finding.

## Model Assumptions (as stated)

- Count outcome modeled on the native non-negative integer scale via a log link (Poisson GLM baseline).
- Poisson mean–variance structure; overdispersion may be present (flagged as a limitation).
- The tree ensemble relaxes linearity and distributional assumptions.
- Observations are independent songs; predictors measured without material error.
- No causal interpretation implied.

## Limitations and Caveats

- Analysis frame contained duplicate one-hot key columns; these were deduplicated in the predictor set.
- No non-leaking platform indicators remain after excluding all platform engagement fields — the task's "non-leaking platform indicators" predictor category is therefore unrepresented in the fitted models.
- Poisson GLM assumes mean–variance equality; overdispersion may be present and was not tested or corrected (e.g., no negative-binomial variant reported).
- Final performance, robustness, overfitting, and generalization were not assessed: "DEFERRED to the evaluation responsibility."
- Ordinal/rank modeling was not pursued; the selected outcome is a count. No rationale is given in the finding for not modeling any chart rank field ordinally, though chart fields were documented as candidates.

## Outstanding Issues

- No acceptance criteria were supplied, so criteria-level compliance cannot be assessed.
- No performance, goodness-of-fit, or comparison evidence is provided for either model; model selection quality rests entirely on the documented procedure, not on reported metrics.
- The finding does not report whether predictor scaling/encoding was fit only on training data, so leakage-safe preprocessing is not demonstrated.
- Whether the two fitted artifacts actually load or reproduce is not evidenced here.

## Detailed Evidence (separate files; contents not inspected)

- `R7_T4_E01` — `output/runs/spotify_plan_01/evidence/R7_T4/platform_outcome_predictor_set.csv` (csv). Full predictor list with role/source_group/rationale including excluded-leakage platform fields; columns: `predictor`, `source_group`, `role`, `rationale`. Purpose: detailed supporting evidence for leakage-aware predictor use.
- `R7_T4_E02` — `output/runs/spotify_plan_01/evidence/R7_T4/platform_outcome_model_artifacts.json` (json). Manifest of fitted model artifacts with selection procedure and split; columns: `selected_outcome`, `target_semantics`, `model_id`, `model_family`, `artifact_path`, `final_performance_deferred`. Purpose: machine-readable manifest supporting artifact documentation and reproducibility.

These are references to files on disk; they were not opened or parsed for this summary.

## Artifacts and Source References

- Fitted model artifacts: `platform_outcome_poisson_baseline` → `output/runs/spotify_plan_01/evidence/R7_T4/platform_outcome_poisson_baseline.joblib`; `platform_outcome_random_forest_alternative` → `output/runs/spotify_plan_01/evidence/R7_T4/platform_outcome_random_forest_alternative.joblib`.
- Dependency findings read: `output/runs/spotify_plan_01/findings/R7_T1.json` (status `read`) and `output/runs/spotify_plan_01/findings/R7_T2.json` (status `read`). The finding does not state what those dependencies concluded beyond the reference to "T1's alternative recommendation" in the selection rationale.
- Run identifier: `spotify_plan_01`; responsibility `R7`.
