# T3 — Missingness and Coverage of the Spotify Songs Dataset

**Responsibility:** `R1` · **Task:** `T3` · **Reported status:** `completed`
**Dataset analysed:** 953 rows × 24 columns (Spotify songs). Missing definition: a value is missing if `None`, `NaN`, or an empty/whitespace-only string (reusing `_is_missing` from the T2 module).

## Task Context

The task asked for (a) missingness quantification for every field, (b) co-missingness among key fields, especially `key` and `in_shazam_charts`, (c) a distinction between missing and zero values in platform chart/playlist metrics, (d) coverage assessment across release years, platforms, artists, and audio features, and (e) the downstream implications of incomplete or uneven coverage. No expected deliverables or acceptance criteria were supplied in the task context.

## Work Completed

- Profiled all 24 columns for missing count, missing percentage, zero count, and non-null count (check `all_24_columns_profiled` passed).
- Re-verified the two missingness figures supplied in profile evidence; both confirmed exactly.
- Built a pairwise co-missingness breakdown for `key` × `in_shazam_charts` (sums to 953 rows).
- Produced a zero-vs-missing contrast for the seven platform metrics plus an interpretive statement.
- Built a per-release-year coverage table (50 distinct release years) and platform-level, artist-level, and audio-feature coverage tables.
- Wrote two CSV evidence files (see **Detailed Evidence**).

## Key Findings

### 1. Missingness is confined to exactly two fields

Of 24 columns, only `key` and `in_shazam_charts` contain missing values; all 22 other columns have `missing_count = 0` and `missing_pct = 0.0` (953 non-null each).

| Field | Missing | Missing % | Non-null | Zero count |
|---|---|---|---|---|
| `key` | 95 | 9.97 | 858 | 0 |
| `in_shazam_charts` | 50 | 5.25 | 903 | 344 |

`profile_claim_verification` confirms both against the supplied profile evidence (`key`: claimed 95 / 9.97%, observed 95 / 9.97%, `confirmed: true`; `in_shazam_charts`: claimed 50 / 5.25%, observed 50 / 5.25%, `confirmed: true`), and reports `other_columns_with_missing: []`.

### 2. Co-missingness between `key` and `in_shazam_charts` is low-overlap, not structural

| Cell | Rows |
|---|---|
| Missing both | 9 |
| Missing `key` only | 86 |
| Missing `in_shazam_charts` only | 41 |
| Missing neither | 817 |
| Total | 953 |

The two missingness patterns are largely disjoint: only 9 of the 136 rows with any missingness carry both. No statistical test of association between the two missingness indicators was reported. (Derived arithmetic: 95 − 9 = 86 and 50 − 9 = 41 are internally consistent with the per-field totals.)

### 3. Zeros in platform metrics are reported as observed "no presence", but flagged as ambiguous for cross-platform comparison

Zero counts (all platform metrics have `missing_count = 0` except `in_shazam_charts` at 50):

| Metric | Zero | Non-zero | Non-null |
|---|---|---|---|
| `in_spotify_playlists` | 0 | 953 | 953 |
| `in_spotify_charts` | 405 | 548 | 953 |
| `in_apple_playlists` | 23 | 930 | 953 |
| `in_apple_charts` | 100 | 853 | 953 |
| `in_deezer_playlists` | 24 | 929 | 953 |
| `in_deezer_charts` | 558 | 395 | 953 |
| `in_shazam_charts` | 344 | 559 | 903 |

**Interpretation preserved verbatim in substance from the finding:** these fields are documented as counts of appearances on the respective platform, so `0` is a genuine observed count meaning the track had no presence, distinct from a missing value (`NaN`/blank) meaning the count is unavailable/unknown. Zeros should be treated as "no presence" rather than "unavailable". However, because a track absent from a platform's catalog could also be recorded as `0`, zeros are ambiguous for cross-platform presence comparisons and must not be conflated with missing.

Zero prevalence is strongly platform-dependent: `in_deezer_charts` (58.6% zeros) and `in_spotify_charts` (42.5%) versus `in_spotify_playlists` (0%), `in_apple_playlists` (2.4%) and `in_deezer_playlists` (2.5%).

### 4. Release-year coverage is heavily concentrated in recent years

The per-year table covers 50 distinct years from 1930 to 2023, summing to 953 rows (derived from the supplied per-year `row_count` values).

- 2022: 402 rows (42.2%); 2023: 175 (18.4%); 2021: 119 (12.5%) — these three years alone account for 696 rows (73.0%).
- 2019–2023 combined: 769 rows (80.7%).
- All years before 2000 combined: 49 rows (5.1%), spread over 29 sparsely populated years (mostly 1–3 rows each; 1999 is the largest pre-2000 year at 5 rows). Several decades are represented by isolated single-year entries (e.g. 1930, 1942, 1946, 1950, 1952 with 1 row each).

Missingness by year is concentrated in the dominant recent years and is proportionally similar across them:

- `key` missing: 2022 = 40, 2023 = 16, 2021 = 12, 2020 = 8, 2019 = 3, plus single-row occurrences in 1952, 1968, 1975, 1984, 2000, 2004, 2007, 2010, 2011, 2012 and 2 in each of 2013, 2015, 2017.
- `in_shazam_charts` missing: 2021 = 16, 2019 = 7, 2020 = 7, 2022 = 4, 2012 = 3, 2017 = 2, and 1 in each of 1957, 1958, 1984, 1994, 1995, 2011, 2013, 2014, 2015, 2016, 2018; 2023 = 0.
- Within-year rates (derived): `key` missing ≈ 9.95% (2022), 9.14% (2023), 10.08% (2021); `in_shazam_charts` missing ≈ 13.4% (2021), 19.4% (2019), 18.9% (2020).
- `platform_metric_zero_count` rises with row volume (2022 = 737, 2021 = 201, 2023 = 141, 2019 = 43, 2020 = 43), consistent with more rows accumulating more zero-coded platform entries.

### 5. Audio-feature coverage is complete except `key`

`danceability_%`, `valence_%`, `energy_%`, `acousticness_%`, `instrumentalness_%`, `liveness_%`, `speechiness_%`, `bpm`, and `mode` each report 953 non-null / 0 missing / 100.0% coverage. `key` reports 858 non-null / 95 missing / 90.03% coverage — the only audio-feature field below 100%.

### 6. Artist coverage — top-10 artists only

`artist(s)_name` has 0 missing values; record counts and missingness for the ten most frequent artist labels:

| Artist | Records | `key` missing | `in_shazam_charts` missing |
|---|---|---|---|
| Taylor Swift | 34 | 5 | 0 |
| The Weeknd | 22 | 5 | 3 |
| Bad Bunny | 19 | 3 | 0 |
| SZA | 19 | 2 | 0 |
| Harry Styles | 17 | 4 | 2 |
| Kendrick Lamar | 12 | 0 | 0 |
| Morgan Wallen | 11 | 2 | 0 |
| Ed Sheeran | 9 | 0 | 2 |
| BTS | 8 | 0 | 1 |
| Feid | 8 | 0 | 0 |

Missingness is uneven across artists (e.g. `key` missing in 5 of 22 Weeknd records and 5 of 34 Taylor Swift records, but 0 of 12 Kendrick Lamar and 0 of 8 Feid records), so artist-level subgroup analyses lose different fractions of each artist's rows.

### 7. Stated downstream implications

The finding's `downstream_implications` states: `key` and `in_shazam_charts` have incomplete coverage, so subgroup analyses involving these fields (e.g. by musical key or Shazam presence) will have reduced sample sizes and potential selection bias; and platform metrics contain zeros meaning "no presence" rather than "unavailable", so cross-platform comparisons must treat zeros and missing distinctly. `fields_with_incomplete_coverage` lists exactly `in_shazam_charts` (50 / 5.25%) and `key` (95 / 9.97%), each with the identical implication text "Missing values reduce usable sample size for subgroup and cross-platform comparisons involving this field."

## Exceptions and Anomalies

- **Audio-feature zeros are reported but not interpreted.** `instrumentalness_%` has 866 zeros (90.9% of 953 rows) and `acousticness_%` has 60 zeros, drawn from the per-field table and platform-independent `zero_counts`. The finding's zero-vs-missing interpretation is scoped explicitly to platform chart/playlist metrics and says nothing about whether these audio-feature zeros are true measurements or placeholders — a gap relative to the task's zero-vs-missing discussion, though not one the task explicitly asked about.
- **`in_shazam_charts` combines both conditions:** it is the only column with missing values *and* a large zero count (50 missing, 344 zeros among 903 non-null), so "no Shazam presence" and "Shazam count unavailable" coexist in the same field.
- **Sparsity and zero-count concentration overlap in time:** 2022 alone contributes 737 of the platform-metric zero counts and 402 of 953 rows and 40 of 95 `key` missing values, so records from any single sparse year cannot support stable per-year missingness estimates.

## Limitations and Caveats

- `limitations` and `errors` are both reported as empty arrays; the finding records no self-declared limitations.
- The finding does not state which platform metrics are aggregated into `platform_metric_zero_count` in the release-year table (seven platform-metric fields exist, but membership of the aggregate is unspecified). Interpret that column as a within-year total of zero-coded platform entries, not a per-field count.
- Artist coverage is reported only for the top 10 artist labels by record count; coverage for the remaining artist population is not reported.
- Coverage for audio features is reported only as non-null proportion (100% except `key`); no value-range, distributional, or per-year audio-feature coverage is reported, so "evenness" of audio-feature values across time is not assessed.
- The finding reports no statistical test of co-missingness association and no selection-bias quantification; the bias statement in `downstream_implications` is an interpretation, not a measured result.
- No explicitness about how multi-artist strings in `artist(s)_name` are counted toward per-artist record totals.

## Detailed Evidence

Two CSV artifacts remain on disk; their contents were **not** inspected for this summary.

- `R1_T3_E01` — `output/runs/spotify_plan_01/evidence/R1_T3/per_field_missingness.csv` (csv, 24 records). Columns: `column`, `missing_count`, `missing_pct`, `zero_count`, `non_null_count`. Described as the complete per-field missingness table for all 24 columns including zero counts for platform metrics; supports completeness and zero-vs-missing conclusions.
- `R1_T3_E02` — `output/runs/spotify_plan_01/evidence/R1_T3/coverage_by_release_year.csv` (csv, 50 records). Columns: `released_year`, `row_count`, `key_missing_count`, `in_shazam_charts_missing_count`, `platform_metric_zero_count`. Described as the complete coverage table by release year for key fields, platform metrics, and audio features; supports coverage-across-release-periods conclusions.

## Artifacts and Source References

- Created files (per `execution.files_created`, also listed in `artifacts`): the two CSVs above. `files_modified`: none. `exit_code`: 0.
- Functions added: `quantify_missingness`, `analyze_co_missingness`, `distinguish_zero_vs_missing`, `assess_coverage_by_group`, `run_missingness_coverage`. Functions reused: `load_spotify_songs`, `_is_missing`.
- Checks all passed: `all_24_columns_profiled`, `key_missingness_claim`, `in_shazam_charts_missingness_claim`, `co_missingness_breakdown_present` (breakdown sums to 953 rows), `evidence_e01_written`, `evidence_e02_written`.

## Outstanding Issues

- The task's request to "assess coverage across … platforms … and audio features" is only partially evidenced: platform coverage is reported as non-null/zero/non-zero counts without per-platform distributional detail, and audio-feature coverage is non-null proportion only.
- The zero-vs-missing discussion is limited to platform metrics; audio-feature zeros (`instrumentalness_%` 866, `acousticness_%` 60) remain unclassified as genuine measurements or placeholders.
- No expected deliverables or acceptance criteria were supplied, so deliverable-level completeness cannot be verified from the task context; the finding's own `checks` are the only self-reported verification available.
