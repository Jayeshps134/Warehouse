# T1 — Distribution and Concentration of Streaming, Playlist, and Chart Metrics (run `spotify_plan_01`, responsibility `R2`)

## Task Context

T1 asked for descriptive distribution summaries of eight Spotify/Apple/Deezer/Shazam popularity metrics in `data/raw/spotify-songs-2023.csv`: counts, missingness, min/quartiles/median/mean/max, dispersion, zero/low-end prevalence, skew/tail indicators, and top-song concentration, plus a cross-platform comparison that respects differing metric scales. String-typed numeric fields were to be converted on a documented, exploratory-only basis with failures recorded. Expected deliverables and acceptance criteria were **not supplied** in the task context.

## Work Completed

The finding reports status `completed` and contains a per-metric distribution table covering all eight requested metrics, a zero/low-end prevalence block, skew/tail indicators, top-k concentration for two metrics, a temporary-conversion outcome block for the three string-typed fields, a cross-platform scale comparison (explicitly without ranking), and four evidence artifacts. `limitations` and `errors` are both reported as empty arrays. No ranking, normalization, or inferential testing was performed.

- Dataset: `data/raw/spotify-songs-2023.csv`, 953 rows × 24 columns.
- `top_k_values` analysed: `1, 5, 10, 25, 50, 100`.

## Key Findings

### Metric distributions (as reported; no values recomputed)

| metric | count (missing) | min | q1 | median | q3 | mean | max | std |
|---|---|---|---|---|---|---|---|---|
| `streams` | 952 (1) | 2762.0 | 141636175.0 | 290530915.0 | 673869022.0 | 514137424.93907565 | 3703895074.0 | 566856949.038883 |
| `in_spotify_playlists` | 953 (0) | 31.0 | 875.0 | 2224.0 | 5542.0 | 5200.124868835257 | 52898.0 | 7897.608990375098 |
| `in_spotify_charts` | 953 (0) | 0.0 | 0.0 | 3.0 | 16.0 | 12.009443861490032 | 147.0 | 19.575991636055704 |
| `in_apple_playlists` | 953 (0) | 0.0 | 13.0 | 34.0 | 88.0 | 67.8121720881427 | 672.0 | 86.4414929326428 |
| `in_apple_charts` | 953 (0) | 0.0 | 7.0 | 38.0 | 87.0 | 51.9087093389297 | 275.0 | 50.630240756979966 |
| `in_deezer_playlists` | 953 (0) | 0.0 | 13.0 | 44.0 | 164.0 | 385.1878279118573 | 12367.0 | 1130.535561054878 |
| `in_deezer_charts` | 953 (0) | 0.0 | 0.0 | 0.0 | 2.0 | 2.666316894018888 | 58.0 | 6.035598942337869 |
| `in_shazam_charts` | 903 (50) | 0.0 | 0.0 | 2.0 | 37.0 | 59.99557032115172 | 1451.0 | 161.16109327251036 |

In every metric with a non-zero median, mean > median (right tail). `in_deezer_charts` has median 0.0 and mean 2.67, indicating a majority mass at zero.

### Zero and low-end prevalence

Low-end definition (reported verbatim): `low_end_count` = count of values `> 0` and `<= 10th percentile` of non-missing values (`LOW_END_QUANTILE=0.10`); zeros counted separately.

| metric | zero_count | low_end_count | low_end_threshold |
|---|---|---|---|
| `streams` | 0 | 96 | 71438325.5 |
| `in_spotify_playlists` | 0 | 96 | 406.2 |
| `in_spotify_charts` | 405 | 0 | 0.0 |
| `in_apple_playlists` | 23 | 86 | 5.0 |
| `in_apple_charts` | 100 | 0 | 0.0 |
| `in_deezer_playlists` | 24 | 85 | 5.0 |
| `in_deezer_charts` | 558 | 0 | 0.0 |
| `in_shazam_charts` | 344 | 0 | 0.0 |

- Zero prevalence is concentrated in the chart metrics: `in_deezer_charts` 558/953 (58.6%), `in_spotify_charts` 405/953 (42.5%), `in_shazam_charts` 344/903 non-missing (38.1%), `in_apple_charts` 100/953 (10.5%). Playlist metrics and `streams` have near-zero or zero minima of this kind (23 for `in_apple_playlists`, 24 for `in_deezer_playlists`, 0 for both Spotify metrics and `streams`).
- For the four chart metrics the 10th percentile is 0.0, so `low_end_count = 0` follows from the stated definition (zeros excluded by construction) rather than from an absence of low values. This is a definitional outcome, not a separate empirical finding.

### Skew, tails, and concentration

`skew_indicator` is defined as Fisher–Pearson skewness; `max_over_median` and `top_decile_share` (share of the metric total held by the top 10% of songs) are reported alongside.

| metric | skew_indicator | max_over_median | top_decile_share |
|---|---|---|---|
| `streams` | 2.000591411894878 | 12.748712384016 | 0.36912989354016024 |
| `in_spotify_playlists` | 2.9291262419553714 | 23.78507194244604 | 0.4877284204370748 |
| `in_spotify_charts` | 2.5804820731727247 | 49.0 | 0.4927916120576671 |
| `in_apple_playlists` | 2.47398745357611 | 19.764705882352942 | 0.41166731141199225 |
| `in_apple_charts` | 1.035249172459153 | 7.2368421052631575 | 0.2985910368109321 |
| `in_deezer_playlists` | 4.964298600102482 | 281.0681818181818 | 0.7790859857689248 |
| `in_deezer_charts` | 3.766095003201424 | null (median = 0) | 0.6713892168437623 |
| `in_shazam_charts` | 4.702459181866509 | 725.5 | 0.725985676314235 |

- Most extreme right tails: `in_deezer_playlists` (skew 4.96, max/median 281.1, top-decile share 0.779), `in_shazam_charts` (skew 4.70, max/median 725.5, top-decile share 0.726), and `in_deezer_charts` (skew 3.77, top-decile share 0.671).
- Least skewed: `in_apple_charts` (skew 1.04, max/median 7.24, top-decile share 0.299) and `streams` (skew 2.00, top-decile share 0.369).
- `max_over_median` for `in_deezer_charts` is reported as `null` because the median is 0; the ratio is undefined, not zero.

### Top-k song concentration (computed only for `streams` and `in_spotify_playlists`)

| metric | totals (`total_sum`) | k=1 | k=5 | k=10 | k=25 | k=50 | k=100 |
|---|---|---|---|---|---|---|---|
| `streams` | 489458828542.0 | 0.00756733 | 0.03233483 | 0.05916050 | 0.13100810 | 0.22793548 | 0.37967869 |
| `in_spotify_playlists` | 4955719.0 | 0.01067413 | 0.05058439 | 0.09355212 | 0.19589166 | 0.32426274 | 0.49875144 |

Values are cumulative `share` of `total_sum`. Interpretation (as reported by the analysis): the top 100 songs hold 37.97% of total streams and 49.88% of total Spotify playlist inclusions; the top single song holds 0.76% of streams and 1.07% of playlist inclusions.

### Temporary numeric conversion outcomes (exploratory only; not final cleaning)

| field | total_rows | converted_count | failure_count | missing_count |
|---|---|---|---|---|
| `streams` | 953 | 952 | 1 | 0 |
| `in_deezer_playlists` | 953 | 953 | 0 | 0 |
| `in_shazam_charts` | 953 | 903 | 0 | 50 |

- The single `streams` failure has the recorded example value `BPM110KeyAModeMajorDanceability53Valence75Energy69Acousticness7Instrumentalness0Liveness17Speechiness3` — i.e. the field appears to contain a concatenated record string rather than a numeric value for that row.
- Because `streams` had `missing_count = 0` and `failure_count = 1`, the `missing = 1` reported in the `streams` distribution is attributable to that conversion failure, not to a null in the source column. This association is stated explicitly here because the finding reports the two figures in different blocks.

### Cross-platform scale comparison

The finding supplies an explicit caveat: playlist counts, chart counts, and stream counts are on different scales; raw magnitudes are **not** comparable across platforms, no ranking is implied, and only within-metric comparisons or comparisons after explicit normalization are valid. `ranking_performed: false`.

Reported `median_scale_ratio_vs_smallest` (each metric's median divided by the smallest median, `in_shazam_charts` = 2.0): `streams` 145265457.5, `in_spotify_playlists` 1112.0, `in_spotify_charts` 1.5, `in_apple_playlists` 17.0, `in_apple_charts` 19.0, `in_deezer_playlists` 22.0, `in_shazam_charts` 1.0. `in_deezer_charts` is absent from this ratio map because its median is 0. These ratios are the analysis's own derived figures and are not a defensible cross-platform ordering given the caveat above.

## Exceptions and Anomalies

Reported exceptions (verbatim in substance from the finding's `exceptions` array):
- `streams`: 1 value failed temporary numeric conversion (example value quoted above).
- `in_shazam_charts`: 50 missing values excluded from summaries.

Additional observations from the data:
- `in_deezer_charts` has median 0.0 and a `null` `max_over_median`; any ratio-based dispersion comparison involving this metric is undefined.
- Within-metric mean/median gaps persist alongside the reported zero counts, so "zero-inflated and right-tailed" characteristics differ by metric family (chart metrics vs playlist/stream metrics).

## Limitations and Coverage Gaps

Reported by the finding: none (`limitations: []`, `errors: []`).

Not supported by the supplied evidence, relative to the task description:
- Concentration (`top_k`, `top_decile_share` for non-stream/non-playlist metrics) was computed for only 2 of 8 metrics: `streams` and `in_spotify_playlists`. No top-k concentration tables exist for `in_spotify_charts`, `in_apple_playlists`, `in_apple_charts`, `in_deezer_playlists`, `in_deezer_charts`, or `in_shazam_charts`, although `top_decile_share` is reported for all eight.
- No acceptance criteria or expected deliverables were supplied, so satisfaction of any acceptance standard cannot be assessed from this finding.
- No normalization beyond `median_scale_ratio_vs_smallest` was performed; cross-platform statements remain limited to the caveat above.
- Metric definitions themselves (what `in_spotify_playlists` etc. count, and over what time window) are not documented in the finding.
- No evidence is supplied about duplicate songs, per-song aggregation, or whether the 953 rows represent unique songs.

## Detailed Evidence

The following artifacts are separate files referenced by the finding. Their contents were **not** inspected for this summary; details are as supplied.

- `R2_T1_E01` — `output/runs/spotify_plan_01/evidence/R2_T1/platform_metric_distribution_table.csv` (csv, 8 records). Full per-metric distribution summary for the eight metrics. Columns: `metric, count, missing, min, q1, median, q3, mean, max, std, zero_count, low_end_count, skew_indicator`. Purpose: detailed supporting evidence for T1 distribution conclusions.
- `R2_T1_E02` — `output/runs/spotify_plan_01/evidence/R2_T1/numeric_conversion_failures.csv` (csv, 3 records). Conversion outcomes for the string-typed fields. Columns: `field, total_rows, converted_count, failure_count, example_failures`. Purpose: documents the conversion failures required by T1.
- `R2_T1_E03` — `output/runs/spotify_plan_01/evidence/R2_T1/top_song_concentration.csv` (csv, 12 records). Top-k concentration for `streams` and `in_spotify_playlists`. Columns: `metric, k, top_k_sum, total_sum, share`. Purpose: detailed concentration/tail evidence.
- `R2_T1_E04` — `output/runs/spotify_plan_01/evidence/R2_T1/platform_metric_distributions.png` (png). Visual comparison of the eight metric distributions using independent per-metric scale panels. Purpose: visual evidence for the cross-platform scale comparison.

## Artifacts and Source References

- Dataset: `data/raw/spotify-songs-2023.csv` (953 rows, 24 columns).
- Run identifier: `spotify_plan_01`; responsibility `R2`; task `T1`.
- No analysis script path, query, or filter specification was supplied in the finding.
- The task context's `profile_evidence` is consistent with the finding on: 953×24 shape, string dtype for `streams`/`in_deezer_playlists`/`in_shazam_charts`, and 50 missing `in_shazam_charts` values. The finding's own numbers should be treated as the authoritative execution evidence.
