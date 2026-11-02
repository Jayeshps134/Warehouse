# T4 — Subgroup and Data-Coverage Generalisation of the R7 Candidate Models

**Finding status:** `completed` · **Responsibility:** `R8` · **Task:** `T4` · **Run:** `spotify_plan_01` · `errors`: empty array (no errors reported)

## Task Context

The task asked whether model performance from R7 generalises across held-out subgroups defined by (a) release timing, (b) artist frequency, and (c) platform-data availability; it required outcome-appropriate metrics per subgroup, reported sample sizes, and identification of subgroups where performance or coverage is too limited for reliable conclusions. No expected deliverables or acceptance criteria were supplied in the task context, so satisfaction of formal acceptance criteria cannot be assessed.

## Work Completed

The finding reports evaluation of two R7 candidate models per outcome across 11 subgroups within 3 subgroup families, using repeated k-fold cross-validation. Reported content includes per-subgroup metric values (RMSE, MAE, R²), subgroup sample sizes, reliability flags against a stated minimum-n threshold, best/worst-subgroup degradation gaps, and an explicit list of insufficient subgroups for both outcomes.

### Validation protocol

- `repeated_k_fold_cross_validation`: `n_splits` = 5, `n_repeats` = 3, `random_state` = 42, `total_folds` = 15, `held_out_test_size` = 0.2.
- Stated rationale: modest sample (~953 rows); 5-fold × 3 repeats yields ~190 validation rows per fold and 15 fold-level metric values per model for variability estimation.
- Reported limitation: models were refit inside each CV training fold using R7 hyperparameters; subgroup metrics were computed on held-out fold rows only.
- `n_fold_records` = 1980. Derived observation: this equals 15 folds × 132 subgroup × model × metric combinations, and the supplied `per_subgroup_metrics` values match the 15-fold means in the per-outcome summaries.

### Subgroups and sample sizes

Metadata (`n_rows` = 953; `released_year` range 1930.0–2023.0; 645 unique artists; max artist song count 34; `key` missing 95 = 9.9685%; `in_shazam_charts` missing 50 = 5.2466%; complete records 817).

| Subgroup type | Subgroup | Full subgroup n | Held-out n per fold (mean) |
|---|---|---|---|
| release_timing | pre-2000 | 49 | 9.6 (streams) / 9.8 (playlists) |
| release_timing | 2000-2009 | 20 | 4.0 / 4.0 |
| release_timing | 2010-2019 | 151 | 30.2 / 30.2 |
| release_timing | 2020+ | 733 | 146.6 / 146.6 |
| artist_frequency | multi_song_artist | 412 | 82.4 / 82.4 |
| artist_frequency | single_appearance_artist | 541 | 108.0 / 108.2 |
| platform_data_availability | key_missing | 95 | 19.0 / 19.0 |
| platform_data_availability | key_present | 858 | 171.4 / 171.6 |
| platform_data_availability | shazam_missing | 50 | 10.0 / 10.0 |
| platform_data_availability | shazam_present | 903 | 180.4 / 180.6 |
| platform_data_availability | complete_records | 817 | 163.2 / 163.4 |

### Reliability screening

Threshold `min_n_threshold` = 30 applied to **full subgroup size**. All subgroups flagged `reliable: true` except `release_timing / 2000-2009` (n = 20, flagged `insufficient_sample`); the same subgroup appears in `insufficient_subgroups` for both models and both outcomes with `n` = 20.

## Key Findings

### Outcome `streams` — regression, target `streams` count, `log1p` transform for fitting, 40 predictors

Models: `streams_ridge_baseline`, `streams_random_forest_alternative`. R² across 15 folds (mean (std)), primary metric:

| Subgroup | ridge R² | random-forest R² |
|---|---|---|
| pre-2000 | -2.9915 (6.1374) | -0.0430 (0.4075) |
| 2000-2009 | -5.8057 (9.9243) — 14 folds | -1.8356 (2.8884) — 14 folds |
| 2010-2019 | -1.2126 (0.2927) | -0.1813 (0.1319) |
| 2020+ | -0.0547 (0.0456) | 0.3263 (0.1091) |
| multi_song_artist | -0.1272 (0.1203) | 0.3915 (0.0819) |
| single_appearance_artist | -0.1272 (0.2090) | 0.3470 (0.0639) |
| key_missing | -0.1449 (0.3063) | 0.3407 (0.2477) |
| key_present | -0.1284 (0.1227) | 0.3777 (0.0505) |
| shazam_missing | -2.4492 (1.4405) | -1.0626 (0.7933) |
| shazam_present | -0.1135 (0.1971) | 0.4081 (0.0601) |
| complete_records | -0.1224 (0.1917) | 0.4120 (0.0588) |

Observations: the ridge baseline has negative R² in every subgroup; the random forest is positive in 7 of 11 subgroups and negative for all four release-timing subgroups except 2020+, and for `shazam_missing`. Best random-forest R² is `complete_records` (0.4120) and `shazam_present` (0.4081); worst is `2000-2009` (-1.8356) and `shazam_missing` (-1.0626).

Representative random-forest error magnitudes (hundreds of millions, streams scale): MAE 171,054,854.8 / RMSE 292,657,875.5 (`2020+`); MAE 281,143,209.6 / RMSE 472,175,784.2 (`multi_song_artist`); MAE 247,254,284.9 / RMSE 415,980,180.5 (`single_appearance_artist`); MAE 238,576,598.9 / RMSE 399,059,270.9 (`complete_records`); MAE 725,462,641.9 / RMSE 940,252,543.7 (`shazam_missing`). Worst reported cell overall: `shazam_missing` ridge RMSE 1,206,013,078.7 and MAE 988,876,646.8.

### Outcome `in_spotify_playlists` — regression, count target, no transform, 40 predictors

Models: `platform_outcome_poisson_baseline`, `platform_outcome_random_forest_alternative`. R² across 15 folds (mean (std)):

| Subgroup | poisson R² | random-forest R² |
|---|---|---|
| pre-2000 | -11.1814 (36.5330) | -0.0492 (0.8021) |
| 2000-2009 | -14.5248 (47.0704) — 14 folds | -4.9994 (14.2848) — 14 folds |
| 2010-2019 | -0.3827 (0.1822) | 0.0475 (0.1889) |
| 2020+ | -0.6588 (0.3431) | 0.1468 (0.1350) |
| multi_song_artist | 0.1132 (0.1928) | 0.5170 (0.1113) |
| single_appearance_artist | -0.7564 (1.7376) | 0.3238 (0.1723) |
| key_missing | -0.2457 (0.8416) | -0.1147 (1.7677) |
| key_present | -0.3102 (1.0208) | 0.4348 (0.0647) |
| shazam_missing | -1.2636 (1.2800) | -0.4815 (0.6904) |
| shazam_present | -0.3825 (1.2148) | 0.4504 (0.0660) |
| complete_records | -0.3996 (1.2468) | 0.4597 (0.0532) |

Observations: the Poisson baseline is positive only for `multi_song_artist` (0.1132); the random forest is positive in 7 of 11 subgroups, best in `multi_song_artist` (0.5170), `complete_records` (0.4597) and `shazam_present` (0.4504), and negative for `2000-2009`, `shazam_missing`, `key_missing`, and `pre-2000`.

Representative random-forest values: MAE 3,220.6 / RMSE 5,580.8 (`complete_records`); MAE 3,219.97 / RMSE 5,388.9 (`multi_song_artist`); MAE 3,540.7 / RMSE 6,095.3 (`single_appearance_artist`); MAE 1,802.7 / RMSE 2,720.3 (`2020+`); MAE 7,077.5 / RMSE 9,266.0 (`shazam_missing`). Worst reported MAE: pre-2000 Poisson 17,367.4 (RMSE 22,997.1).

### Degradation gaps (best vs worst subgroup, R²)

- `streams` / `streams_ridge_baseline` / release_timing: 2020+ (-0.0547) vs pre-2000 (-2.9915), gap 2.9368 (largest reported for this outcome).
- `streams` / `streams_random_forest_alternative` / release_timing: 2020+ (0.3263) vs 2010-2019 (-0.1813), gap 0.5076.
- `streams` / RF / artist_frequency: multi_song (0.3915) vs single_appearance (0.3470), gap 0.0444; ridge artist gap ≈ 1.79e-06 (essentially none).
- `streams` / RF / platform_data_availability: complete_records (0.4120) vs shazam_missing (-1.0626), gap 1.4746; ridge gap 2.3357 (shazam_present -0.1135 vs shazam_missing -2.4492).
- `in_spotify_playlists` / `platform_outcome_poisson_baseline` / release_timing: 2010-2019 (-0.3827) vs pre-2000 (-11.1814), gap 10.7988 (largest reported overall).
- `in_spotify_playlists` / RF / release_timing gap 0.1959; artist_frequency gap 0.1932 (Poisson 0.8696, multi 0.1132 vs single -0.7564); platform_data_availability gap 0.9412 (complete 0.4597 vs shazam_missing -0.4815; Poisson gap 1.0180).

The finding's own `conclusions` entries repeat the largest-gap statements above and name `release_timing / 2000-2009` as the only insufficient-sample subgroup.

## Exceptions and Anomalies

- **Fold-level sample sizes versus reliability threshold:** reliability flags compare **full subgroup n** to the threshold of 30, while per-fold held-out n is roughly 20% of subgroup size. Several subgroups flagged `reliable` were evaluated on ~10–19 held-out rows per fold (`shazam_missing` 10, `pre-2000` 9, `key_missing` 19). The finding does not flag this; the wide fold-level spreads in exactly those subgroups are consistent with instability (e.g., `pre-2000` ridge streams R² std 6.1374, range -24.2416 to 0.0208; `key_missing` RF playlists R² std 1.7677, range -6.3815 to 0.6469; `shazam_missing` RF streams std 0.7933).
- **Extreme fold-level outliers** in the smallest/release-timing subgroups: playlists `pre-2000` Poisson R² min -142.5694 (max 0.1545); playlists `2000-2009` Poisson R² min -177.7781 (max 0.0876); streams `2000-2009` ridge R² min -30.3347 (max 0.2303).
- **R² computed on 14 folds, not 15**, for the `2000-2009` subgroup in both outcomes and both models (RMSE/MAE retain `n_folds` = 15). The finding does not state the reason.
- **`key_missing` is a relative bright spot for the streams random forest** (R² 0.3407, min 0.0145, max 0.8697) but negative for the playlists random forest (R² -0.1147), so coverage-limited subgroups do not degrade uniformly across outcomes.
- **`key_missing` is listed as a best subgroup for the playlists Poisson baseline** (-0.2457) despite a negative R², showing "best" here means least-bad among negative values.
- Per-fold `n_mean` differs slightly between the two outcome summaries (e.g., 9.6 vs 9.8 for `pre-2000`), as reported; no explanation given.

## Limitations and Caveats

As stated in the finding:

- Models refit inside each CV training fold using R7 hyperparameters; subgroup metrics computed on held-out fold rows only.
- Subgroup sample sizes in the metric records are per-fold held-out counts; small subgroups yield unstable metrics.
- Modest overall sample (~953 rows) limits precision of subgroup estimates.

Additional boundaries evident from the input:

- The outcome summaries do not document inverse transformation of the `log1p`-fitted streams target, although reported streams errors are on the order of 10⁸–10⁹ (raw count scale). The transformation handling is not evidenced here.
- No confidence intervals or formal significance tests are reported; variability is conveyed only as fold-level mean/std/min/max.
- The finding names the two candidate models per outcome but does not restate the R7 model-selection evidence.

## Outstanding Issues

- No expected deliverables or acceptance criteria were supplied, so completeness against them is **not assessed**.
- The task asked for identification of subgroups where performance or coverage is too limited for reliable conclusions: the finding identifies `release_timing / 2000-2009` only via a full-sample threshold of 30; it does not explicitly designate low-fold-n subgroups (`shazam_missing`, `pre-2000`, `key_missing`) as limited, which the fold-level evidence suggests is a gap in the reliability framing rather than a reported conclusion.
- No per-subgroup results exist for combinations of coverage conditions (e.g., missing `key` **and** missing `in_shazam_charts`); only single-condition strata and `complete_records` are reported. Whether such combined strata were out of scope is not stated.

## Detailed Evidence

Separate files on disk, referenced by the finding; their contents were **not** inspected.

- `R8_T4_E01` — `output/runs/spotify_plan_01/evidence/R8_T4/subgroup_performance.csv`, format `csv`, 1980 records, columns `subgroup_type`, `subgroup`, `model`, `metric`, `n`, `value`. Purpose: supports the subgroup generalisation conclusion.
- `R8_T4_E02` — `output/runs/spotify_plan_01/evidence/R8_T4/subgroup_performance_plot.png`, format `png`. Plot of metric values across subgroups with sample-size annotation; visual evidence for the same conclusion. (No columns or record count supplied.)

## Artifacts and Source References

- Validation design: 5-fold × 3 repeats, `random_state` 42, 15 folds, 20% held-out per fold; 1980 fold-level metric records.
- Subgroup boundaries: release timing `pre-2000`, `2000-2009`, `2010-2019`, `2020+`; artist frequency `multi_song_artist` (412) / `single_appearance_artist` (541); platform data availability `key_missing` (95) / `key_present` (858), `shazam_missing` (50) / `shazam_present` (903), `complete_records` (817).
- Models by outcome: `streams` → `streams_ridge_baseline`, `streams_random_forest_alternative`; `in_spotify_playlists` → `platform_outcome_poisson_baseline`, `platform_outcome_random_forest_alternative`.
- Metric set: `rmse`, `mae`, `r2` (R² designated primary metric for both outcomes).
