# Task T3 Finding Summary

**Identifiers:** `task_id=T3`, `responsibility_id=R7`, `run_id=spotify_plan_01`, `outcome=streams`.

## Task Context

The task asked for development and fitting of candidate predictive models for Spotify `streams` as a continuous outcome: an interpretable regularized linear regression baseline plus at least one nonlinear tree-based alternative, using a leakage-aware predictor set from track/artist metadata, `artist_count`, release timing, audio features, and only platform indicators that are not direct components or contemporaneous proxies of `streams`. It required documented train/validation and hyperparameter selection, with final performance, robustness, overfitting, and generalization assessment deferred to evaluation, and asked for fitted model specifications or artifacts plus the predictor list.

The supplied task context did not include separate Expected Deliverables or Acceptance Criteria fields. The finding reports two fitted candidate models, a 40-predictor set, leakage exclusions, a train/validation split, hyperparameter grids, and artifact paths; it supplies no final performance metrics.

## Reported Work

- Outcome was `streams`; model fitting used `log1p(streams)` (`outcome_transform`).
- Two fitted candidate models were reported with selected hyperparameters and `.joblib` artifact paths.
- Predictor set contains `40` predictors; `streams_excluded: true`.
- Train/validation split: `test_size=0.2`, `random_state=42`, `n_train=761`, `n_val=191`.
- Validation `R^2` was used for hyperparameter selection; the finding states it was not reported as final performance. No numeric `R^2` values are supplied.

## Fitted Models

| Model ID | Family / role | Selected hyperparameters | Artifact path |
|---|---|---|---|
| `streams_ridge_baseline` | `regularized_linear_regression_ridge` / `interpretable_baseline` | `alpha=10.0` | `output/runs/spotify_plan_01/evidence/R7_T3/streams_ridge_baseline.joblib` |
| `streams_random_forest_alternative` | `tree_based_ensemble_random_forest` / `nonlinear_alternative` | `max_depth=12`, `min_samples_leaf=2`, `n_estimators=200` | `output/runs/spotify_plan_01/evidence/R7_T3/streams_random_forest_alternative.joblib` |

No single model is designated as the final selected model. The finding reports a baseline and a nonlinear alternative and defers comparative assessment.

## Predictor Set

`n_predictors = 40`; grouped source counts sum to 40.

- **track/artist metadata (1):** `artist_count_is_group`
- **artist_count (1):** `artist_count`
- **release timing (8):** `released_year`, `released_month`, `released_day`, `quarter`, `season`, `release_age`, `month_sin`, `month_cos`
- **audio features (30):** `bpm`, `key`, `mode`, `danceability_pct`, `valence_pct`, `energy_pct`, `acousticness_pct`, `instrumentalness_pct`, `liveness_pct`, `speechiness_pct`, `bpm_zscore`, `danceability_pct_zscore`, `valence_pct_zscore`, `energy_pct_zscore`, `acousticness_pct_zscore`, `instrumentalness_pct_zscore`, `liveness_pct_zscore`, `speechiness_pct_zscore`, `instrumentalness_pct_log1p`, `liveness_pct_log1p`, `speechiness_pct_log1p`, `mode_is_major`, `key_a`, `key_b`, `key_c`, `key_d`, `key_e`, `key_f`, `key_g`, `key_missing`
- **non-leaking platform indicators (0):** none

## Leakage Handling

Excluded leakage fields:

`in_spotify_playlists`, `in_spotify_charts`, `in_apple_playlists`, `in_apple_charts`, `in_deezer_playlists`, `in_deezer_charts`, `in_shazam_charts`.

Reported rationale: all platform engagement fields (Spotify/Apple/Deezer/Shazam chart and playlist counts) are direct components or contemporaneous proxies of Spotify streams and were excluded from predictors.

`retained_platform_indicators` was empty. The finding reports that no non-leaking platform indicators remain after excluding all platform engagement fields. `streams` itself was excluded as a predictor.

## Train/Validation and Hyperparameter Selection

- Split: `test_size=0.2`, `random_state=42`, `n_train=761`, `n_val=191`.
- Ridge grid: `[0.1, 1.0, 10.0]`; selected `alpha=10.0`.
- Random-forest grid:
  - `n_estimators=200`, `max_depth=null`, `min_samples_leaf=1`
  - `n_estimators=200`, `max_depth=12`, `min_samples_leaf=2`
- Selected random-forest parameters: `max_depth=12`, `min_samples_leaf=2`, `n_estimators=200`.
- The finding notes validation `R^2` was used only for hyperparameter selection, not as final performance.

## Data Observations and Discrepancies

- `n_rows=953`; `streams_missing_count=1`; `streams_unique_count=948`; `in_shazam_charts_missing_count=50`.
- Profile discrepancy reported: `streams` observed unique count is `948` among 953 rows, whereas the profile reported `949`.
- Profile discrepancy reported: `streams` observed dtype is `float64` in the analysis-ready frame, whereas the profile reported `str`.
- The reported split sizes sum to `952` (`761 + 191`), one fewer than `n_rows=953`; the finding separately reports `streams_missing_count=1` but does not explicitly state that this accounts for the difference.
- The analysis frame contained duplicate one-hot key columns, e.g. `key_a` repeated; these were deduplicated in the predictor set.
- `errors: []`.

## Limitations and Outstanding Issues

- Final performance, robustness, overfitting, and generalization were not assessed here: “Final performance, robustness, overfitting, and generalization assessment are DEFERRED to the evaluation responsibility (T4).”
- No final performance metrics, validation `R^2` values, or model-comparison results are supplied; the finding cannot support a final model choice.
- No non-leaking platform indicators were retained, leaving the platform-indicator component of the predictor scope empty.
- The exact deduplication handling for repeated one-hot key columns is only summarized as “deduplicated in predictor set.”
- Separate Expected Deliverables and Acceptance Criteria were not supplied in the task context, so explicit criterion-by-criterion mapping is not possible from the given inputs.

## Detailed Evidence

These are separate files referenced by the finding; their contents were not opened or inspected.

- `R7_T3_E01` — `output/runs/spotify_plan_01/evidence/R7_T3/streams_predictor_set.csv` (`csv`). Description: “Full predictor list with role/source_group/rationale including excluded-leakage platform fields.” Columns: `predictor`, `source_group`, `role`, `rationale`. Purpose: detailed supporting evidence for leakage-aware predictor use.
- `R7_T3_E02` — `output/runs/spotify_plan_01/evidence/R7_T3/streams_model_artifacts.json` (`json`). Description: “Manifest of fitted model artifacts with selection procedure and split.” Columns: `model_id`, `model_family`, `artifact_path`, `hyperparameter_selection_procedure`, `train_validation_split`, `final_performance_deferred`. Purpose: machine-readable manifest supporting model artifact documentation and reproducibility.

## Source References

- Dependency finding `T1`: `output/runs/spotify_plan_01/findings/R7_T1.json` — status `read`.
- Dependency finding `T2`: `output/runs/spotify_plan_01/findings/R7_T2.json` — status `read`.
