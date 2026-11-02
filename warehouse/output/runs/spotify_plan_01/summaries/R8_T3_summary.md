# T3 — Target- and Group-Leakage Audit and Leakage-Mitigated Re-evaluation (R8, run `spotify_plan_01`)

## Task Context

The task asked R8 to: (a) audit every R7 model feature for target leakage, with specific attention to contemporaneous platform popularity/chart/playlist metrics when the outcome is streams or another popularity measure; (b) re-evaluate performance with and without potentially leaky features; and (c) compare standard random splits against group-aware splits (by `artist_name` or `track_name`). No expected deliverables or acceptance criteria were supplied in the task context, so deliverable-level compliance cannot be asserted. The finding reports status `completed` with `errors: []`.

## Work Completed (as reported)

- **Validation protocol:** repeated k-fold cross-validation, `n_splits=5`, `n_repeats=3`, `random_state=42`, 15 total random-CV folds, held-out test size 0.2; stated rationale is ~190 validation rows per fold and 15 fold-level metric values per model at ~953 rows.
- **Feature audit:** 47 features classified into leakage-risk tiers (high / low / none) with stated rationale and R7-inclusion flag.
- **Two outcomes evaluated:** `streams` (declared `outcome_type=regression`, `transform=log1p`) and `in_spotify_playlists` (`transform=none`), each with 40 full and 40 mitigated predictors.
- **Four candidate models:** `streams_ridge_baseline`, `streams_random_forest_alternative`, `platform_outcome_poisson_baseline`, `platform_outcome_random_forest_alternative`; metrics `rmse`, `mae`, `r2`.
- **Four evaluation conditions per model-metric:** random CV full, random CV "leakage_mitigated", `GroupKFold` by `artist_name` (5 folds), `GroupKFold` by `track_name` (5 folds). 480 fold-level metric records in total (`n_fold_records: 480`).

## Key Findings

### 1. Target-leakage audit — seven high-risk features, all already excluded from R7 predictors

All seven contemporaneous platform metrics were classified **high** leakage risk and **`in_r7_predictors: false`** (each with `outcomes: []`): `in_spotify_playlists`, `in_spotify_charts`, `in_apple_playlists`, `in_apple_charts`, `in_deezer_playlists`, `in_deezer_charts`, `in_shazam_charts`. The stated rationale (interpretation recorded in the finding) is that these are direct components or proxies of the popularity outcome `streams`, so inclusion would leak target information and inflate apparent performance; they were audited "for completeness" because R7 had already excluded them.

Remaining audit results:
- **`low` risk (3 features, all in R7 predictors):** `artist_count`, `artist_count_is_group` (structural descriptors of the artist listing), `release_age` (temporal covariate derived from release timing and observation date).
- **`none` risk (37 features, all in R7 predictors):** audio/metadata features (`acousticness_pct`, `bpm`, `danceability_pct`, `energy_pct`, `instrumentalness_pct`, `liveness_pct`, `speechiness_pct`, `valence_pct`, `key`, `mode` and their `_zscore` / `_log1p` / dummy / `_missing` variants) and release-timing features (`released_year`, `released_month`, `released_day`, `month_sin`, `month_cos`, `quarter`, `season`).

### 2. The "with vs. without leaky features" comparison is degenerate (no-op)

For both outcomes the specification records `n_predictors_full: 40`, `n_predictors_mitigated: 40`, and `removed_high_risk_features: []`. Every `leakage_mitigated_minus_full` delta is therefore `0.0` (or floating-point noise: `+5.96e-08` for `mae` and `+5.55e-17` for `r2` on `streams_random_forest_alternative`). **Consequence:** the finding does not empirically quantify how much apparent performance the leaky platform metrics would have inflated; it documents only that they were absent from the evaluated sets. The "re-evaluate with and without leaky features" element of the task is therefore addressed only in the trivial (already-excluded) direction, not by a fitted with-leakage contrast.

### 3. Group leakage: only two comparisons are flagged material, both degradations (ridge R², streams)

`main_conclusions` states: "2 model/metric comparisons degrade materially when leakage is addressed (leakage-mitigated feature set or grouped splits)." Both are the `streams_ridge_baseline` R² under grouped splits:

- `grouped_artist_name` − random: R² **−0.01020** (material: true, degraded)
- `grouped_track_name` − random: R² **−0.06308** (material: true, degraded)

Corresponding error-metric shifts for the same model are reported as non-material: RMSE −1,314,243.26 (artist grouping, improved) and +15,190,947.01 (track grouping, degraded); MAE +3,621,664.82 and +4,740,296.61.

The main_conclusions list does **not** mention the two material *improvements* reported in the `in_spotify_playlists` Poisson baseline R² (see below), so the finding's headline summary is degradation-only while its per-comparison conclusions include material improvements. This asymmetry should be retained when interpreting R8's conclusion.

## Supporting Evidence

### Model performance by split strategy

Random-CV "full" and "leakage_mitigated" columns are numerically identical (same mean, std, min, max, 15 folds) for every model and metric, as implied by the empty removal lists.

**Outcome `streams`** (`transform: log1p` as declared; 15 random-CV folds, 5 grouped folds)

| Model | Split | RMSE mean (std) | MAE mean (std) | R² mean (std) |
|---|---|---|---|---|
| `streams_ridge_baseline` | random CV (full = mitigated) | 596,750,354.51 (49,988,271.50) | 363,155,808.13 (24,593,209.69) | −0.1243 (0.1281) |
| | grouped `artist_name` | 595,436,111.24 (98,457,644.82) | 366,777,472.95 (58,428,011.81) | −0.1345 (0.1696) |
| | grouped `track_name` | 611,941,301.51 (61,975,665.82) | 367,896,104.73 (26,294,141.26) | −0.1873 (0.2544) |
| `streams_random_forest_alternative` | random CV (full = mitigated) | 445,300,717.51 (38,409,945.78) | 262,414,644.36 (23,778,982.55) | 0.3755 (0.0518) |
| | grouped `artist_name` | 447,113,499.35 (80,218,366.17) | 265,501,750.84 (52,120,506.97) | 0.3646 (0.0777) |
| | grouped `track_name` | 447,603,469.49 (34,071,049.02) | 265,887,112.87 (8,352,508.57) | 0.3704 (0.0607) |

**Outcome `in_spotify_playlists`** (`transform: none`)

| Model | Split | RMSE mean (std) | MAE mean (std) | R² mean (std) |
|---|---|---|---|---|
| `platform_outcome_poisson_baseline` | random CV (full = mitigated) | 8,308.48 (2,076.92) | 4,671.53 (355.47) | −0.2999 (0.9941) |
| | grouped `artist_name` | 8,082.17 (1,880.15) | 4,660.08 (402.63) | −0.1049 (0.5735) |
| | grouped `track_name` | 7,929.30 (2,214.57) | 4,611.36 (628.28) | −0.0377 (0.4216) |
| `platform_outcome_random_forest_alternative` | random CV (full = mitigated) | 5,840.84 (720.10) | 3,399.59 (412.61) | 0.4330 (0.0681) |
| | grouped `artist_name` | 5,960.90 (294.90) | 3,419.36 (318.97) | 0.4219 (0.0748) |
| | grouped `track_name` | 5,879.28 (778.01) | 3,391.30 (443.08) | 0.4257 (0.1030) |

Note: reported mean R² is **negative** for both `streams_ridge_baseline` (all splits) and `platform_outcome_poisson_baseline` (all splits); the finding reports these values without interpreting them.

### Grouped-minus-random deltas (derived in the finding)

| Outcome / model | Metric | Δ grouped `artist_name` − random | Δ grouped `track_name` − random |
|---|---|---|---|
| `streams` / ridge | RMSE | −1,314,243.26 (non-material) | +15,190,947.01 (non-material) |
| | MAE | +3,621,664.82 | +4,740,296.61 |
| | R² | **−0.01020 (material)** | **−0.06308 (material)** |
| `streams` / random forest | RMSE | +1,812,781.84 | +2,302,751.98 |
| | MAE | +3,087,106.48 | +3,472,468.51 |
| | R² | −0.01095 | −0.00514 |
| `in_spotify_playlists` / Poisson | RMSE | −226.31 | −379.18 |
| | MAE | −11.46 | −60.18 |
| | R² | **+0.19500 (material, improved)** | **+0.26220 (material, improved)** |
| `in_spotify_playlists` / random forest | RMSE | +120.06 | +38.44 |
| | MAE | +19.78 | −8.29 |
| | R² | −0.01115 | −0.00729 |

Sign convention in the source: for error metrics a positive delta means degraded; for R² a positive delta means improved. Magnitudes reflect the very different scales of the two outcomes (raw streams counts vs. playlist counts), so cross-outcome magnitude comparison is not meaningful.

### Data and group structure used

- `streams`: 953 rows; target `float64`, 1 missing, 948 unique, `parse_attempted: false`. Group definitions on 952 rows (one row lost to the missing target): `artist_name` 644 groups, max group size 34; `track_name` 942 groups, max group size 2.
- `in_spotify_playlists`: 953 rows; target `float64`, 0 missing, 879 unique, `parse_attempted: false`. Group definitions on 953 rows: `artist_name` 645 groups, max group size 34; `track_name` 943 groups, max group size 2.
- Both outcomes use `artist_column: "artist_name"`, 943 unique `track_name` values, 645 unique artists. The small max `track_name` group size (2) and large max artist group size (34) indicate the group-leakage exposure is concentrated in repeated artists, not repeated track names.

## Exceptions and Anomalies

1. **Degenerate mitigation arm.** `removed_high_risk_features: []` with identical full/mitigated predictor counts (40/40) means the feature-set sensitivity experiment tests nothing; the "leakage-mitigated" results are the full-feature results.
2. **Possible target-scale inconsistency.** `streams` is declared with `transform: log1p`, yet reported RMSE/MAE values (~2.6e8–6.7e8) are on the scale of raw stream counts, not of a log1p-transformed target (which would be on the order of ~20). Whether metrics were computed after back-transformation is **not reported**. This is an unresolved inconsistency in the supplied finding and should not be silently reconciled.
3. **Direction labels on zero deltas.** For `leakage_mitigated_minus_full` comparisons with delta `0.0`, the `direction` field is variously `improved` or `degraded` (e.g., `streams_ridge_baseline` `rmse` = "improved", `r2` = "degraded"), which is inconsistent labelling rather than an observed change. Similarly a delta of `5.96e-08` (MAE) and `5.55e-17` (R²) are floating-point noise, not changes.
4. **Discrepancy with supplied task-context profile evidence.** The profile evidence states `streams` was a **string** dtype with **949** unique values and refers to the artist field as `artist(s)_name`; the finding reports `streams` as **`float64`**, **948** unique values, **1 missing**, and uses the column name **`artist_name`**. Both are preserved here as reported; the conflict is not resolved by this summary. (`parse_attempted: false` is recorded despite the float dtype.)
5. **Fold-count asymmetry.** Random CV uses 15 folds (5×3 repeats); grouped CV uses `GroupKFold` with 5 folds and a single repeat. Grouped-split deltas therefore compare estimates with different fold counts and different variance structure.
6. **Materiality assessment is asymmetric in the headline.** Per-comparison `material: true` flags include two improvements (`in_spotify_playlists` Poisson R²), but `main_conclusions` reports only the two material degradations.

## Limitations and Caveats (as reported)

- Models were refit inside each CV training fold using R7 hyperparameters; R7 persisted artifacts were **not** re-scored on a single held-out set.
- Group-aware CV uses `GroupKFold` (single repeat) versus repeated random CV; fold counts differ.
- Modest sample (~953 rows) limits precision of fold-level estimates.
- Additional caveat from this summary, not stated in the finding: no empirical with-leakage benchmark exists, so the magnitude of inflation attributable to the seven high-risk platform metrics is **not assessed** (distinct from "no leakage").

## Outstanding Issues

- **Empirical target-leakage sensitivity not delivered:** the task's "re-evaluate performance with and without potentially leaky features" is supported only by the fact that high-risk features were already excluded; no model was fit with those features to measure the inflation.
- **Streams metric scale unverified** against the declared `log1p` transform (see Anomaly 2).
- **`streams` target dtype/parse provenance unresolved** relative to the profile evidence (`string`/949 unique vs `float64`/948 unique).
- No acceptance criteria or expected deliverables were supplied, so the adequacy of the evidence against planned thresholds cannot be judged from the task context.

## Detailed Evidence

The following are separate files on disk, referenced by the finding; their contents were **not** inspected for this summary.

- `R8_T3_E01` — `output/runs/spotify_plan_01/evidence/R8_T3/leakage_feature_audit.csv` (csv, 47 records; columns `feature`, `leakage_risk`, `rationale`, extra `outcomes`) — detailed per-feature leakage classification supporting the target-leakage assessment. Record count matches the 47 audited features.
- `R8_T3_E02` — `output/runs/spotify_plan_01/evidence/R8_T3/leakage_sensitivity_metrics.csv` (csv, 480 records; columns `model`, `metric`, `split_strategy`, `feature_set`, `value`; extra `fold`, `outcome`, `outcome_type`) — fold-level values supporting the leakage-mitigating re-evaluation and grouped-split comparison. Record count matches `n_fold_records: 480`.
- `R8_T3_E03` — `output/runs/spotify_plan_01/evidence/R8_T3/leakage_sensitivity_plot.png` (png) — visual of performance differences across feature sets and split strategies.

## Artifacts and Source References

- Responsibility `R8`, task `T3`, run `spotify_plan_01`; status `completed`; `errors: []`.
- Validation protocol identifiers: `repeated_k_fold_cross_validation`, 5 splits × 3 repeats, `random_state=42`, 15 folds, test size 0.2.
- Group definitions: `artist_name` and `track_name`, both `available: true`, 5 splits each.
