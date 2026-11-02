# T1 — Candidate vs Baseline Model Evaluation (Responsibility R8)

**Finding status:** reported `completed`; `responsibility_id`: `R8`; `run_id`: `spotify_plan_01`; `errors`: `[]`.

## Task Context

The task asked how candidate predictive models compare with appropriate baseline models on the chosen R7 outcome under a consistent validation protocol, using outcome-appropriate metrics and reporting fold-level or resampling variability.

Expected deliverables and acceptance criteria were not supplied in the task context. The finding evaluates **two** R7 outcomes, both regression, rather than designating a single “chosen” outcome: `streams` and `in_spotify_playlists`.

## Validation Protocol and Work Completed

- Reported protocol: repeated k-fold cross-validation, `n_splits=5`, `n_repeats=3`, `random_state=42`, `total_folds=15`; `held_out_test_size=0.2` is also recorded.
- Rationale reported: modest sample size (~953 rows) yields ~190 validation rows per fold and 15 fold-level metric values per model for variability estimation.
- Models were refit inside each CV training fold using R7 hyperparameters; R7 persisted artifacts were not re-scored on a single held-out set.
- Metrics were RMSE, MAE, and R². `primary_metric` was R².
- `n_fold_records`: 360.
- Both outcomes used 40 predictors.

| Outcome | Type | Transform | Candidate models | Simple baselines |
|---|---|---|---|---|
| `streams` | regression; continuous streams count | `log1p` for fitting | `streams_ridge_baseline`, `streams_random_forest_alternative` | `baseline_mean`, `baseline_median` |
| `in_spotify_playlists` | regression; non-negative integer playlist inclusion count | `none` | `platform_outcome_poisson_baseline`, `platform_outcome_random_forest_alternative` | `baseline_mean`, `baseline_median` |

Model names are preserved as supplied. The candidates whose names contain `baseline` are distinct from the simple `baseline_mean` and `baseline_median` predictors.

## Key Findings

- **`streams`:** The best candidate was `streams_random_forest_alternative`. Its primary-metric R² mean was `0.3755001919334757` versus `-0.1513728126201064` for the best baseline, `baseline_mean`. The finding reports `candidate_beats_baseline: true` for RMSE, MAE, and R².
  - RMSE: candidate `445300717.5068969` vs baseline `605306149.6559622`.
  - MAE: candidate `262414644.35616153` vs baseline `368044383.7255563` (`baseline_median`).
- **`in_spotify_playlists`:** The best candidate was `platform_outcome_random_forest_alternative`. Its R² mean was `0.43301021065269957` versus `-0.008763052939544203` for `baseline_mean`. The finding reports `candidate_beats_baseline: true` for RMSE, MAE, and R².
  - RMSE: candidate `5840.837776736536` vs baseline `7833.303026627353`.
  - MAE: candidate `3399.5853944285054` vs baseline `4239.99592908974` (`baseline_median`).
- The best simple baseline depends on the metric: `baseline_mean` is best for RMSE and R² in both outcomes, while `baseline_median` is best for MAE in both outcomes.
- **`streams_ridge_baseline`** is only slightly better than the simple baselines on mean RMSE/MAE, and its mean R² remains negative (`-0.12427273269688627`). Its R² fold range includes a positive value (`0.004630157935967882`), but the average does not exceed zero.
- **`platform_outcome_poisson_baseline`** does **not** beat the simple baselines overall. Its mean R² is `-0.2999384237353066`, mean RMSE is `8308.479150662806` (worse than `baseline_mean` RMSE `7833.303026627353`), and mean MAE is `4671.534035401902` (better than `baseline_mean` MAE `5089.683637319509` but worse than `baseline_median` MAE `4239.99592908974`).

## Fold-Level Metric Summaries

Each cell is `mean (SD) [min, max]` across `15` folds.

### `streams`

| Model | RMSE | MAE | R² |
|---|---|---|---|
| `baseline_mean` | 605306149.6559622 (50239980.34240574) [524477929.8016998, 689801392.8409503] | 368056675.94341815 (28405105.557897992) [327405733.4036216, 416625577.89233] | -0.1513728126201064 (0.04068038744077233) [-0.21353806269003472, -0.07545877612182705] |
| `baseline_median` | 607276681.7119666 (50081605.10163985) [525657917.04358774, 691698249.9878551] | 368044383.7255563 (28551713.51714611) [326396771.405427, 416531549.19895285] | -0.15895128511314177 (0.040175080196922515) [-0.22370712246659075, -0.0841808760039009] |
| `streams_ridge_baseline` | 596750354.505161 (49988271.50260216) [516011319.75752807, 673159550.5018743] | 363155808.12674814 (24593209.69481464) [326001703.0099755, 399104796.61437476] | -0.12427273269688627 (0.12805552714570495) [-0.4938963408813839, 0.004630157935967882] |
| `streams_random_forest_alternative` | 445300717.5068969 (38409945.78218777) [395131407.0337117, 501992038.35982823] | 262414644.35616153 (23778982.547211617) [222760588.86149445, 312417176.92013764] | 0.3755001919334757 (0.051803745584629364) [0.2623224413047548, 0.4751173950840675] |

### `in_spotify_playlists`

| Model | RMSE | MAE | R² |
|---|---|---|---|
| `baseline_mean` | 7833.303026627353 (1091.262174437216) [6381.388096400727, 9462.35197483445] | 5089.683637319509 (427.2804032364315) [4375.197565013451, 5665.397213216526] | -0.008763052939544203 (0.00973126095070668) [-0.03729302759014419, -3.205455402222057e-06] |
| `baseline_median` | 8360.332823944527 (1221.4489652109917) [6555.368155384683, 10154.155275612864] | 4239.99592908974 (539.940122240476) [3477.410994764398, 4933.685863874345] | -0.14721020164020462 (0.03394012776244898) [-0.20981244765902285, -0.0946248850087994] |
| `platform_outcome_poisson_baseline` | 8308.479150662806 (2076.9183711998485) [6328.417478275203, 13044.247172793286] | 4671.534035401902 (355.47422897486865) [4142.69170600595, 5255.982604068103] | -0.2999384237353066 (0.9940727675839277) [-2.8105509532645128, 0.24004698697639704] |
| `platform_outcome_random_forest_alternative` | 5840.837776736536 (720.104111264684) [4734.224224105707, 7239.811742121157] | 3399.5853944285054 (412.6116057010398) [2820.150612388715, 4077.0048881556336] | 0.43301021065269957 (0.06807987928957777) [0.2582146160163875, 0.5219499999077968] |

## Exceptions and Anomalies

- `platform_outcome_poisson_baseline` has a large R² standard deviation (`0.9940727675839277`) and an R² minimum of `-2.8105509532645128`, with RMSE ranging up to `13044.247172793286`; this indicates one or more poorly performing folds.
- `streams_ridge_baseline` has a negative mean R² despite fold-level R² reaching `0.004630157935967882`.
- The random-forest candidates are the only evaluated models with positive mean R² for both outcomes.

## Limitations and Caveats

- Reported limitation: models were refit inside each CV training fold using R7 hyperparameters; persisted R7 artifacts were not re-scored on a single held-out set.
- Reported limitation: the modest sample (~953 rows) limits precision of fold-level estimates.
- No confidence intervals or statistical significance tests are reported; uncertainty is represented by fold-level SD and min/max.
- The finding does not state whether `streams` metrics were computed on the original count scale or the `log1p` scale. The reported RMSE/MAE magnitudes are large absolute values.
- Task context did not supply expected deliverables or acceptance criteria, so formal acceptance cannot be determined from the supplied finding alone.
- The task question refers to “the chosen outcome,” but the finding reports two outcomes and does not identify a single primary outcome.

## Detailed Evidence

These are separate files referenced by the finding; their contents were not inspected.

- `R8_T1_E01` — `output/runs/spotify_plan_01/evidence/R8_T1/candidate_vs_baseline_metrics.csv`; format `csv`; description: per-model, per-baseline, per-metric, per-fold metric values under repeated CV; columns: `model`, `baseline`, `metric`, `fold`, `value`, `repeat`, `outcome`, `outcome_type`; record count: `360`; purpose: detailed supporting evidence for candidate-versus-baseline comparison.
- `R8_T1_E02` — `output/runs/spotify_plan_01/evidence/R8_T1/candidate_vs_baseline_plot.png`; format `png`; description: plot of candidate-versus-baseline metric distributions across folds; purpose: visual evidence supporting the baseline comparison conclusion.
