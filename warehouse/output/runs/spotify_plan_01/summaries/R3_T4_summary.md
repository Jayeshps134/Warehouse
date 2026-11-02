# T4 — Audio-Feature × Streams Association Consistency Across Release-Year and Artist-Count Strata

**Task ID:** `T4` · **Responsibility:** `R3` · **Run:** `spotify_plan_01` · **Status:** `completed` · **Rows analysed:** 953

## Task Context

The task asked whether associations between Spotify `streams` and ten audio features (`bpm`, `danceability_%`, `valence_%`, `energy_%`, `acousticness_%`, `instrumentalness_%`, `liveness_%`, `speechiness_%`, `key`, `mode`) remain consistent across release-year cohorts and `artist_count` groups, or are driven by specific subgroups — using correlation/rank measures and group comparisons, comparing effect sizes and directions, and flagging inconsistent, weak, or key-missingness-sensitive associations without causal interpretation. No expected deliverables or acceptance criteria were supplied in the task context.

## Work Completed

- Stratified the 953 rows into five era-based `released_year` cohorts and three `artist_count` groups, with zero unassigned rows in either scheme.
- Produced 80 stratum × feature associations (10 features × 8 strata), confirmed by check `all_strata_features_covered` (`rows=80 expected=80`, passed).
- Applied a documented consistency rule set (thresholds below) and classified each feature as `stable`, `direction_inconsistent`, or `weak_or_noise`; classified `key` as missingness-sensitive.
- Tabulated per-stratum missing-`key` counts and audited numeric-field coercion.
- Reported `status: completed` with `errors: []`.

## Key Findings

Per-feature consistency outcome. Each feature has `n_strata_usable = 5` of `n_strata_total = 8`; no feature was excluded for insufficient n (`insufficient_n_features: []`).

| Feature | Kind | Min effect | Max effect | Flag | Key-missingness sensitive |
|---|---|---|---|---|---|
| `instrumentalness_%` | continuous | −0.311408 | 0.015336 | stable | no |
| `acousticness_%` | continuous | −0.179523 | 0.024782 | stable | no |
| `bpm` | continuous | −0.164521 | 0.031690 | stable | no |
| `danceability_%` | continuous | −0.104603 | 0.169016 | **direction_inconsistent** | no |
| `liveness_%` | continuous | −0.109594 | −0.007014 | stable | no |
| `energy_%` | continuous | −0.048953 | 0.109576 | stable | no |
| `valence_%` | continuous | −0.051807 | 0.185766 | stable | no |
| `speechiness_%` | continuous | −0.099687 | 0.041037 | weak_or_noise | no |
| `key` | categorical | 0.000000 | 0.112642 | stable | **yes** |
| `mode` | categorical | 0.000000 | 0.000966 | weak_or_noise | no |

Roll-up lists as reported: `stable_features` = `bpm`, `valence_%`, `energy_%`, `acousticness_%`, `instrumentalness_%`, `liveness_%`, `key`; `subgroup_specific_features` = `danceability_%`; `weak_or_noise_features` = `speechiness_%`, `mode`; `key_missingness_sensitive_features` = `key`.

Interpretation supported by the finding: only `danceability_%` shows a direction reversal across strata, making it the sole candidate subgroup-driven association; `speechiness_%` and `mode` are too weak to interpret as non-noise; all other features are reported as directionally stable, though effect magnitudes are mostly small (max |effect| ≥ 0.1 in only five of ten features).

Reported effect-size vectors (5 entries per feature; **the finding does not state which stratum each entry corresponds to**, so entries cannot be attributed to a cohort):

- `bpm`: −0.036745, 0.031690, 0.018880, −0.018750, −0.164521
- `danceability_%`: 0.169016, 0.062755, −0.053374, −0.027768, −0.104603
- `valence_%`: 0.185766, 0.038619, −0.030869, 0.009694, −0.051807
- `energy_%`: −0.048953, −0.015650, −0.041234, 0.109576, −0.014580
- `acousticness_%`: 0.024782, −0.046275, −0.027919, −0.179523, −0.050803
- `instrumentalness_%`: −0.311408, −0.019175, 0.015336, −0.090538, −0.104999
- `liveness_%`: −0.008674, −0.054184, −0.042242, −0.109594, −0.007014
- `speechiness_%`: 0.041037, −0.011678, −0.088104, −0.058438, −0.099687
- `key`: 0.007058, 0.000000, 0.000000, 0.021435, 0.112642
- `mode`: 0.000000, 0.000000, 0.000966, 0.000000, 0.000000

## Supporting Evidence

**Strata definitions and sizes**

| Release-year cohort | Years | n |
|---|---|---|
| `pre_1980` | 1930–1979 | 23 |
| `1980s_1990s` | 1980–1999 | 26 |
| `2000s` | 2000–2009 | 20 |
| `2010s` | 2010–2019 | 151 |
| `2020s` | 2020–2023 | 733 |

| Artist-count group | Range | n |
|---|---|---|
| `solo` | 1 | 587 |
| `duo` | 2 | 254 |
| `ensemble_3plus` | 3–8 | 112 |

Observed `released_year`: min 1930, max 2023, median 2022. Observed `artist_count`: min 1, max 8, median 1. `unassigned_n = 0` for both schemes.

**Consistency rule thresholds as reported:** `nontrivial_abs_effect` 0.1; `consistency_same_sign_share` 0.75; `consistency_min_strata` 2; `magnitude_range_threshold` 0.3; `min_stratum_n` 30; `min_pair_n` 20; `fdr_alpha` 0.05.

**Sample-size constraint (derived):** three release-year cohorts (`pre_1980` n=23, `1980s_1990s` n=26, `2000s` n=20) fall below the stated `min_stratum_n` of 30, while the remaining five strata (`2010s` 151, `2020s` 733, `solo` 587, `duo` 254, `ensemble_3plus` 112) meet it. This is consistent with `n_strata_usable = 5`, but the finding does not explicitly name which five strata were used.

**Missing `key`:** 95 of 953 (`missing_share` 0.099685). Per stratum: `pre_1980` 3/23; `1980s_1990s` 1/26; `2000s` 3/20; `2010s` 12/151; `2020s` 76/733; `solo` 60/587; `duo` 23/254; `ensemble_3plus` 12/112.

**Methods (inferred from the limitations text, not tabulated per row in the finding):** continuous features appear to use Spearman rank correlation with large-sample Fisher-z confidence intervals; categorical features (`key`, `mode`) appear to use Kruskal-Wallis epsilon-squared, with no confidence intervals (no closed form). The finding does not report per-feature p-values, FDR results, or CI bounds in the summary object, although the artifact schema lists `ci_low`, `ci_high`, `p_value`, and `multiple_comparison_flag`.

**Data preparation:** string-typed numeric fields were coerced in-memory for analysis only. `streams` converted 952/953 with 1 failure (example failure string: `BPM110KeyAModeMajorDanceability53Valence75Energy69Acousticness7Instrumentalness0Liveness17Speechiness3`, resembling a header row). `in_shazam_charts` had 50 missing of 953 (903 converted); the other listed count fields converted fully (953/953). `total_failures: 1`.

## Exceptions and Anomalies

- **Flag rule vs. reported effect vectors:** `bpm` and `valence_%` both contain mixed-sign effect vectors (3 of 5 entries sharing a sign = 0.60 same-sign share), which is below the stated `consistency_same_sign_share` of 0.75, yet both are flagged `stable`. `danceability_%` has the same 0.60 same-sign share and is flagged `direction_inconsistent`. The finding does not document the classification logic or the stratum ordering, so these flags cannot be reconciled from the supplied JSON.
- **`instrumentalness_%` magnitude range:** min −0.311408 to max 0.015336 spans 0.326744, marginally above the stated `magnitude_range_threshold` of 0.3, yet the feature is flagged `stable`.
- **`valence_%` vs. `danceability_%`:** both have maximum positive effects of similar size (0.185766 vs. 0.169016) but receive different consistency flags.
- **`key`:** flagged `stable` but with effect sizes of exactly 0.0 in two strata and a max of 0.112642, and flagged missingness-sensitive — the finding does not isolate how much of the `key` result is attributable to the 95 missing values.
- **`mode`:** all effects ≤ 0.000966, effectively no measurable association in any reported stratum.
- **`streams` conversion failure:** one row's `streams` value could not be coerced (apparent malformed/header row); the finding does not state how that row was handled in the stratified analyses (it appears in `row_count: 953` and in per-stratum n, which sum to 953).

## Limitations and Caveats

As reported in the finding:

- Observational associations only; no causal claims. Associations may reflect confounding.
- Correlations use pairwise-complete observations, so pairwise n varies by feature/stratum pair.
- Spearman CIs use a large-sample Fisher-z approximation on rho.
- Kruskal-Wallis epsilon-squared CIs are not provided.
- Release-year distribution is highly imbalanced (median ~2022); older cohorts are small.
- `key` has substantial missingness; `key` associations are sensitive to missing values.
- String-typed numeric fields were coerced in-memory for analysis only.

Additional interpretation boundaries from this summary: total effect magnitudes are small for most features (7 of 10 have max |effect| < 0.2), effect vectors are unlabeled by stratum, and no p-values, CI bounds, or FDR-adjusted significance outcomes appear in the finding body despite being listed as artifact columns.

## Outstanding Issues

- Which five of the eight strata were "usable" is not explicitly stated; only inferable from the `min_stratum_n = 30` threshold and stratum sizes.
- The per-stratum effect-size table with method, CI, p-value, and multiple-comparison flags is not summarised in the finding — only min/max and flags are given. Whether FDR correction changed any conclusion is not reported.
- The classification of `bpm`, `valence_%`, and `instrumentalness_%` as `stable` cannot be verified against the stated thresholds (see Exceptions).
- Task-context coverage items (robustness across release-year cohorts, consistency across artist-count groups, distinguishing stable from subgroup/noise associations, reporting sensitivity to small subgroups and missing metadata) are all addressed at least at summary level, but the cohort-level and artist-group-level robustness are not separately reported — the 5-value vectors and aggregate flags do not distinguish year-stratum from artist-group results.
- No expected deliverables or acceptance criteria were supplied, so none can be confirmed as met.

## Detailed Evidence

Separate files referenced by the finding (contents not inspected):

- `R3_T4_E01` — `output/runs/spotify_plan_01/evidence/R3_T4/stratified_audio_associations.csv` (csv, 80 records). "Complete stratum x audio-feature association table." Supports consistency and subgroup conclusions. Columns: `stratum_type`, `stratum`, `feature`, `feature_kind`, `method`, `effect_size`, `ci_low`, `ci_high`, `n`, `missing_count`, `p_value`, `multiple_comparison_flag`, `consistency_flag`. This is the file that would resolve the stratum-attribution and p-value/CI gaps noted above.
- `R3_T4_E02` — `output/runs/spotify_plan_01/evidence/R3_T4/stratum_sample_sizes.csv` (csv, 8 records). "Sample sizes and missing-key counts per stratum." Supports sample-size and missingness limitation reporting. Columns: `stratum_type`, `stratum`, `n`, `missing_key_count`.

## Artifacts and Source References

- Evidence paths: `output/runs/spotify_plan_01/evidence/R3_T4/stratified_audio_associations.csv`, `output/runs/spotify_plan_01/evidence/R3_T4/stratum_sample_sizes.csv` (both confirmed written by passing checks `evidence_e01_written` and `evidence_e02_written`).
- Observation scope: 953 rows; run `spotify_plan_01`; responsibility `R3`.
