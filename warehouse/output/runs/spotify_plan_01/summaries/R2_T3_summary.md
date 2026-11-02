# T3 — Audio Feature Distributions and Co-occurrence Profiles

## Task Context

Planned task: summarise marginal distributions of `bpm`, `key`, `mode`, `danceability_%`, `valence_%`, `energy_%`, `acousticness_%`, `instrumentalness_%`, `liveness_%`, `speechiness_%`; examine simple co-occurrence structure (descriptive pairwise summaries or correlation/rank-correlation matrices); flag commonly occurring ranges or profiles; report missingness for `key` and other relevant fields; explicitly avoid formal modelling or causal interpretation. No expected deliverables or acceptance criteria were supplied in the task context; the only stated coverage expectations were audio feature distributions, key and mode frequency patterns, and descriptive co-occurrence among audio features.

## Work Completed

The finding (responsibility `R2`, run `spotify_plan_01`) reports `status: "completed"` on `row_count = 953`. It contains, for all 953 rows:

- Full marginal descriptive statistics for the eight numeric audio features (count, missing, min, q1, median, q3, mean, max, std).
- Complete key and mode frequency tables with shares.
- A long-format pairwise correlation structure (Pearson and Spearman, with `pair_n`) among the audio features.
- Simple threshold-based range flags and multi-condition profile flags.
- Missingness reporting, three self-checks (all `passed: true`), a coercion report per numeric field, four limitations, an empty `errors` array, and `discrepancies_vs_profile_evidence: []`.

## Key Findings — Marginal Distributions (n = 953, 0 missing for all eight numeric features)

| Feature | Min | Q1 | Median | Q3 | Max | Mean | Std |
|---|---|---|---|---|---|---|---|
| `bpm` | 65.0 | 100.0 | 121.0 | 140.0 | 206.0 | 122.540399 | 28.057802 |
| `danceability_%` | 23.0 | 57.0 | 69.0 | 78.0 | 96.0 | 66.96957 | 14.63061 |
| `valence_%` | 4.0 | 32.0 | 51.0 | 70.0 | 97.0 | 51.43127 | 23.480632 |
| `energy_%` | 9.0 | 53.0 | 66.0 | 77.0 | 97.0 | 64.279119 | 16.550526 |
| `acousticness_%` | 0.0 | 6.0 | 18.0 | 43.0 | 97.0 | 27.057712 | 25.996077 |
| `instrumentalness_%` | 0.0 | 0.0 | 0.0 | 0.0 | 91.0 | 1.581322 | 8.4098 |
| `liveness_%` | 3.0 | 10.0 | 12.0 | 24.0 | 97.0 | 18.213012 | 13.711223 |
| `speechiness_%` | 2.0 | 4.0 | 6.0 | 11.0 | 64.0 | 10.131165 | 9.912888 |

Observations derivable from the reported statistics:

- `bpm` is roughly symmetric (mean 122.54 vs median 121), spread sd ≈ 28.06, IQR 100–140.
- `instrumentalness_%` is extremely zero-inflated: Q1 = median = Q3 = 0.0, mean 1.58, yet max 91 — a small set of highly instrumental tracks in an otherwise non-instrumental corpus.
- `acousticness_%`, `liveness_%`, and `speechiness_%` are strongly right-skewed (mean > median in each case; e.g. acousticness mean 27.06 vs median 18).
- `valence_%` is the most dispersed percentage feature (sd 23.48, near-symmetric mean 51.43 vs median 51, IQR 32–70).

## Key Findings — Key and Mode Frequencies

`key` missing: **95 of 953 (9.9685%)**. Among the 858 non-missing rows, key counts (shares are of all 953 rows):

| Key | Count | Share |
|---|---|---|
| C# | 120 | 0.125918 |
| G | 96 | 0.100735 |
| G# | 91 | 0.095488 |
| F | 89 | 0.093389 |
| B | 81 | 0.084995 |
| D | 81 | 0.084995 |
| A | 75 | 0.078699 |
| F# | 73 | 0.0766 |
| E | 62 | 0.065058 |
| A# | 57 | 0.059811 |
| D# | 33 | 0.034627 |
| (missing) | 95 | 0.099685 |

- `C#` is the most frequent key (120); `D#` the least frequent among observed keys (33). Excluding missing, the observed-key counts sum to 858.
- `mode` has **no missing values**: Major 550 (0.577125), Minor 403 (0.422875).

## Key Findings — Co-occurrence Structure

Reported extremes of the long-format pairwise correlation matrix (64 records; diagonal self-correlations = 1.0):

| Relation | Pair | Coefficient | `pair_n` |
|---|---|---|---|
| Strongest positive Pearson | `danceability_%` × `valence_%` | 0.408451 | 953 |
| Strongest negative Pearson | `energy_%` × `acousticness_%` | −0.577344 | 953 |
| Strongest positive Spearman | `danceability_%` × `valence_%` | 0.399773 | 953 |
| Strongest negative Spearman | `energy_%` × `acousticness_%` | −0.475242 | 953 |

Interpretation: even the strongest associations are moderate; the energy–acousticness inverse relationship is the dominant one, and danceability–valence is the strongest positive association under both measures. The finding reports only these extremes — the full set of pairwise coefficients is only in the artifact below, whose contents were not inspected.

## Key Findings — Common Ranges and Profiles (denominators = 953)

Range flags:

| Flag | Definition | Count | Share |
|---|---|---|---|
| `bpm_lt_90` | bpm < 90 | 98 | 0.102833 |
| `bpm_90_to_120` | 90 ≤ bpm < 120 | 339 | 0.355719 |
| `bpm_120_to_140` | 120 ≤ bpm < 140 | 247 | 0.259182 |
| `bpm_ge_140` | bpm ≥ 140 | 269 | 0.282267 |
| `danceability_ge_60` | danceability_% ≥ 60 | 666 | 0.698846 |
| `energy_ge_60` | energy_% ≥ 60 | 612 | 0.642183 |
| `instrumentalness_lt_5` | instrumentalness_% < 5 | 903 | 0.947534 |
| `acousticness_lt_20` | acousticness_% < 20 | 503 | 0.527807 |
| `valence_ge_50` | valence_% ≥ 50 | 505 | 0.529906 |
| `speechiness_lt_10` | speechiness_% < 10 | 674 | 0.70724 |
| `liveness_lt_20` | liveness_% < 20 | 670 | 0.703043 |

Co-occurring profile flags:

| Profile | Definition | Count | Share |
|---|---|---|---|
| `high_danceability_and_high_energy` | danceability_% ≥ 60 **and** energy_% ≥ 60 | 456 | 0.478489 |
| `low_instrumentalness_and_high_speechiness` | instrumentalness_% < 5 **and** speechiness_% ≥ 10 | 272 | 0.285414 |
| `high_danceability_and_low_acousticness` | danceability_% ≥ 60 **and** acousticness_% < 20 | 372 | 0.390346 |
| `high_energy_and_low_acousticness` | energy_% ≥ 60 **and** acousticness_% < 20 | 401 | 0.420776 |

The modal profile supported by these flags is a low-instrumentalness, danceable, energetic, low-acousticness track; the most common bpm band is 90–120 (35.6%), and 54.1% of tracks sit at bpm ≥ 120 (0.259182 + 0.282267). These are descriptive threshold counts, not cluster assignments.

## Missingness

- `key`: 95 missing (share 0.099685).
- `mode`: 0 missing.
- All eight numeric features (`bpm`, `danceability_%`, `valence_%`, `energy_%`, `acousticness_%`, `instrumentalness_%`, `liveness_%`, `speechiness_%`): 0 missing.
- Coercion reports for each of the eight numeric fields show `total_rows = 953`, `converted_count = 953`, `failure_count = 0`, `missing_count = 0`, `example_failures = ""` — i.e. no conversion failures, values already numeric.
- No other fields' missingness is reported; the task's phrase "any other relevant field" is only satisfied for `mode` and the eight numeric features.

## Checks, Discrepancies, Errors

- Checks all passed: `marginal_features_present` (features=8), `key_missing_reported` (key_missing=95, share=0.099685), `mode_categories_present` (Major 550, Minor 403).
- `discrepancies_vs_profile_evidence`: empty — no conflict reported against the supplied profile evidence (which quotes the same key-missing count/share and the same bpm/danceability/valence/energy/acousticness/instrumentalness/liveness/speechiness means and medians, and mode counts 550/403).
- `errors`: empty array.

## Exceptions and Anomalies

- `instrumentalness_%` is the only feature with a degenerate IQR (0–0) and a long right tail (max 91, mean 1.58); its distribution should not be summarised as a normal-ish spread.
- `key` missingness (9.97%) is large relative to every other field and is a material limitation for any key-based analysis; `key_counts` includes `missing` as a category alongside the 11 observed pitch classes.
- `liveness_%` and `speechiness_%` max values (97 and 64) sit far from their medians (12 and 6), signalling a small number of extreme tracks; no count of these extremes is reported.
- Some shares are not exact multiples of 1/953 (e.g. `key_missing_share` 0.099685, which equals 95/953 = 0.099685), and `bpm_ge_140` (269) plus the other bpm bands sum to 953, consistent.

## Limitations and Caveats (as reported)

- Descriptive only; no inferential tests, model fitting, or causal claims.
- Correlations use pairwise-complete observations; pairwise n varies by feature pair (though the four reported extremes all have `pair_n = 953`).
- Numeric coercion of audio features treated as exploratory.
- Range/profile flags are simple descriptive thresholds, not clusters or models.
- Additional caveat from the reviewer's reading of the finding (not stated by the finding itself): the finding supplies only the four extreme correlation pairs, not the full coefficient list; conclusions about the overall co-occurrence structure beyond those pairs should not be drawn from the compact JSON alone.

## Detailed Evidence

The finding supplies four evidence artifacts. These are separate files on disk; their contents were **not** inspected by this summary and are described only from the supplied metadata.

| Artifact ID | Path | Format | Description | Purpose | Columns | Records |
|---|---|---|---|---|---|---|
| `R2_T3_E01` | `output/runs/spotify_plan_01/evidence/R2_T3/audio_feature_marginal_table.csv` | csv | Full marginal distribution summary for the eight numeric audio features | Supports marginal-distribution conclusions | `feature`, `count`, `missing`, `min`, `q1`, `median`, `q3`, `mean`, `max`, `std` | 8 |
| `R2_T3_E02` | `output/runs/spotify_plan_01/evidence/R2_T3/key_mode_frequencies.csv` | csv | Complete frequency table for key (including missing) and mode | Supports key/mode frequency conclusions | `field`, `category`, `count`, `share` | 14 |
| `R2_T3_E03` | `output/runs/spotify_plan_01/evidence/R2_T3/audio_feature_correlation_matrix.csv` | csv | Full pairwise Pearson and Spearman correlation matrix (long format) among audio features | Supports co-occurrence conclusions | `feature`, `other_feature`, `pearson`, `spearman`, `pair_n` | 64 |
| `R2_T3_E04` | `output/runs/spotify_plan_01/evidence/R2_T3/audio_feature_correlation_heatmap.png` | png | Heatmap of the Pearson correlation matrix among audio features | Supports co-occurrence conclusions | — | — |

## Outstanding Issues

- No expected deliverables or acceptance criteria were supplied, so compliance with formal deliverables cannot be assessed; the finding satisfies the stated coverage items (marginal distributions, key/mode frequencies, descriptive co-occurrence, missingness, no formal modelling/causal claims) by its own account and self-checks.
- The compact finding does not report the full 64-row correlation matrix or coefficients beyond the four extremes; if downstream work needs the complete co-occurrence picture, `R2_T3_E03` would be the intended reference (contents unverified here).
- No counts are reported for the extreme tails of `liveness_%` / `speechiness_%`, and `key` missingness is not further characterised (e.g., whether missingness correlates with other features).
