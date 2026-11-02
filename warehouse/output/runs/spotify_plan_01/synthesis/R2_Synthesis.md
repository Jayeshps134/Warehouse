# R2 — Exploratory Data Analysis Synthesis

## 1. Responsibility Overview

**Responsibility:** `R2` — Exploratory Data Analysis. The objective is to explore distributions and patterns in streaming, playlist inclusion, chart presence, release characteristics, artist participation, and audio features, and to identify preliminary cross-platform and bivariate patterns for later statistical, segmentation, and modeling work. The scope is descriptive EDA; formal inference, model fitting, and causal claims are out of scope.

- Source/run: `spotify_plan_01`; primary dataset `data/raw/spotify-songs-2023.csv` (953 rows × 24 columns, as reported by `R2_T1`).
- Planned tasks: `T1`, `T2`, `T3`, `T4`.
- Findings supplied: `R2_T1`, `R2_T2`, `R2_T3`, `R2_T4`. All four findings report status `completed`. Mapping is one-to-one: `T1` → `R2_T1`, `T2` → `R2_T2`, `T3` → `R2_T3`, `T4` → `R2_T4`. No unmatched planned tasks or findings were identified.
- Acceptance caveat: expected deliverables and acceptance criteria were not supplied in the task contexts, so formal deliverable acceptance cannot be assessed from the supplied evidence.

All four planned tasks have completed findings, but `T2` and `T4` contain material ambiguities or inconsistencies that require same-responsibility revision before `R2` is treated as final for artist-level and grouped-screening outputs.

## 2. Executive Summary

- **Established:** The eight platform popularity metrics are strongly right-skewed, with chart metrics showing substantial zero prevalence. `streams` and Spotify playlist inclusion are concentrated in top songs. Release years are heavily concentrated in 2020–2023. Audio features are mostly complete except `key` (95 missing, 9.97%); `instrumentalness_%` is extremely zero-inflated. Preliminary screening shows platform playlist indicators are the strongest correlates of `streams`, while audio features are mostly weak and inconsistent. `released_year` has a much stronger rank association with `streams` than its linear correlation suggests.
- **Incomplete or uncertain:** `T2` reports artist-level counts that conflict with supplied profile evidence (`698` unique artists vs `645`; different top-artist ordering and counts), and does not document how multi-artist strings were split. `T4` reports an artifact with `285` screening records but an inline array of `190`; grouped medians are referenced in an artifact but not surfaced inline; tautological self-correlations appear among “most pronounced” patterns. Platform metric definitions/time windows and whether rows represent unique songs are not documented.
- **Can the next stage proceed?** `R3` can use `T1`/`T3` and the main `T4` screening patterns, but should not rely on `T2` artist-level counts or `T4` grouped evidence until revised or verified. Platform engagement indicators must be treated as shared-popularity/leakage-prone measures, not causal drivers.
- **Most important task-plan changes:** Revise `T2` to reconcile artist counts and document parsing; revise `T4` to surface grouped evidence and reconcile record counts. Retain `T1` and `T3`.

## 3. Responsibility Completion and Coverage

| Task | Intended output | Findings supplied | Coverage assessment | Planning consequence |
|---|---|---|---|---|
| `T1` | Distributions, concentration, conversion outcomes, and cross-platform scale comparison for eight popularity metrics | `R2_T1` (`completed`) | All eight metric distributions supplied; top-k concentration only for `streams` and `in_spotify_playlists`; top-decile share for all eight; metric definitions and row uniqueness not documented | Retain core distribution work; downstream must verify metric definitions and avoid raw cross-platform ranking |
| `T2` | Release-timing and artist-participation distributions, artist frequency, timing comparisons | `R2_T2` (`completed`) | Timing and artist distributions supplied; `released_day` frequency table missing; artist counts conflict with profile evidence; multi-artist parsing undefined; 85/146 timing groups below n=5 | Revise before relying on artist-level patterns or detailed release-day segmentation |
| `T3` | Audio-feature marginals, key/mode frequencies, descriptive co-occurrence | `R2_T3` (`completed`) | Marginals, key/mode, missingness, and four extreme correlations supplied; full correlation matrix exists only in artifact, not inline | Retain; use `R2_T3_E03` for full co-occurrence structure |
| `T4` | Descriptive bivariate screening of candidate attributes against popularity outcomes | `R2_T4` (`completed`) | Main screening patterns supplied; grouped medians/binned trends not inline; artifact record count `285` vs inline `190`; identity pairs included among “most pronounced” patterns | Revise to surface grouped evidence and reconcile record counts before final reliance |

## 4. Decision-Relevant Findings

### `T1` — Platform metric distributions and concentration

- Dataset reported as 953 rows × 24 columns. All eight platform metrics were summarised for count, missingness, quartiles, mean, max, standard deviation, zero prevalence, skew, and top-decile share.
- Zero prevalence is concentrated in chart metrics: `in_deezer_charts` 558/953 (58.6%), `in_spotify_charts` 405/953 (42.5%), `in_shazam_charts` 344/903 non-missing (38.1%), `in_apple_charts` 100/953 (10.5%). Playlist metrics and `streams` have near-zero or zero minima of this kind.
- Concentration is material: the top 100 songs hold 37.97% of total `streams` and 49.88% of total `in_spotify_playlists`; top-decile shares are 36.9% for `streams` and 48.8% for `in_spotify_playlists`.
- Temporary numeric conversion: `streams` 952 converted, 1 failure, 0 source missing; `in_deezer_playlists` 953 converted, 0 failures; `in_shazam_charts` 903 converted, 50 missing. The one `streams` failure has an example value that appears to be a concatenated record string rather than a numeric value.
- Cross-platform raw magnitudes are not comparable; the finding explicitly reports `ranking_performed: false`. Only within-metric comparisons or explicitly normalized comparisons are defensible.
- Evidence: `R2_T1_E01`–`R2_T1_E04` (contents not inspected).

### `T2` — Release timing and artist participation

- Release years are heavily concentrated in recent years: 2022 = 402/953 songs, 2023 = 175, 2021 = 119; the reported share of songs released 2020 or later is 0.76915. Every year at or before 2010 has at most 7 songs.
- Month counts: January 134, May 128, August 46, September 56; January and May are the peaks. No day-of-month frequency table is supplied, although `released_day` summary statistics are present.
- `artist_count` distribution: 1 artist = 587, 2 = 254, 3 = 85, 4 = 15, 5 = 5, 6 = 3, 7 = 2, 8 = 2. Single-artist songs dominate.
- Artist-level frequency reports 698 unique artists; top artists are Bad Bunny 40, Taylor Swift 38, The Weeknd 37, Kendrick Lamar 23, SZA 23. 473 of 698 artists appear exactly once.
- Artist counts conflict with the supplied profile evidence:

| Item | Profile evidence | `R2_T2` finding |
|---|---:|---:|
| Unique artists | 645 | 698 |
| Taylor Swift | 34 songs | 38 songs |
| The Weeknd | 22 songs | 37 songs |
| Bad Bunny | 19 songs | 40 songs |
| SZA | 19 songs | 23 songs |

- The top-artist ordering also differs: profile ranked Taylor Swift first; `R2_T2` ranks Bad Bunny first. The finding does not define how multi-artist `artist(s)_name` values were split for the artist-level table.
- Artist-count-by-release-timing comparisons cover 146 groups; 85 are flagged below `small_n_threshold = 5`. Whole-sample median release year is 2022 for most artist-count groups; mean release year is 2017.19 for one-artist songs vs 2020.39 for two-artist songs.
- Evidence: `R2_T2_E01`–`R2_T2_E04` (contents not inspected).

### `T3` — Audio-feature distributions and co-occurrence

- All eight numeric audio features have 0 missing values. `key` has 95 missing values (9.9685%); `mode` is complete: Major 550 (57.7125%), Minor 403 (42.2875%). Among observed keys, C# is most frequent (120) and D# least frequent (33).
- Key distributions: `bpm` is roughly symmetric (mean 122.54, median 121, sd 28.06); `danceability_%` mean 66.97, median 69; `valence_%` mean 51.43, median 51, sd 23.48; `energy_%` mean 64.28; `acousticness_%` mean 27.06, median 18; `instrumentalness_%` is extremely zero-inflated (Q1 = median = Q3 = 0, mean 1.58, max 91); `liveness_%` mean 18.21, median 12; `speechiness_%` mean 10.13, median 6.
- Strongest reported Pearson/Spearman extremes: `danceability_%` × `valence_%` 0.408/0.400; `energy_%` × `acousticness_%` −0.577/−0.475. Even the strongest associations are moderate. The full 64-record pairwise matrix is in `R2_T3_E03`, not inline.
- Descriptive threshold profiles: `high_danceability_and_high_energy` 456/953 (47.8%); `high_energy_and_low_acousticness` 401/953 (42.1%); bpm 90–120 35.6%; bpm ≥ 120 54.1%. These are descriptive flags, not clusters.
- Evidence: `R2_T3_E01`–`R2_T3_E04` (contents not inspected).

### `T4` — Preliminary bivariate screening

- Platform playlist indicators are the strongest correlates of `streams`: `in_spotify_playlists` Pearson 0.789822 / Spearman 0.831947 (n=952); `in_apple_playlists` 0.772063 / 0.667857; `in_deezer_playlists` 0.598131 / 0.739411. These are engagement indicators, not established explanatory drivers.
- Chart metrics are weaker correlates of `streams`: `in_apple_charts` 0.320234 / 0.334660; `in_spotify_charts` 0.245821 / 0.255055; `in_deezer_charts` 0.228598 / 0.227719; `in_shazam_charts` 0.024981 / 0.200553 (n=902).
- `released_year` vs `streams`: Pearson −0.230803, Spearman −0.681517 (n=952). The large gap indicates a much stronger monotonic/rank pattern than linear pattern; this should be examined for nonlinearity or influential structure in later work.
- Audio features are mostly weak and inconsistent. `speechiness_%` shows the most consistent negative pattern across streams and charts (e.g. `streams` −0.112333 / −0.107816, n=952). `energy_%` is near zero with `streams` (−0.026051 / −0.032472) but weakly positive with chart outcomes. `danceability_%` is weakly negative with `streams` (−0.105457 / −0.081668).
- `artist_count` is negatively associated with `streams` (−0.136463 / −0.155424, n=952) and weakly negative with `in_apple_charts`; other chart outcomes are near zero.
- Cross-platform chart indicators co-vary strongly: `in_spotify_charts` × `in_shazam_charts` 0.603075 / 0.572814 (n=903); `in_spotify_charts` × `in_deezer_charts` 0.600205 / 0.588921 (n=953); `in_apple_charts` × `in_spotify_charts` 0.552232 / 0.521190 (n=953).
- Caveats: `R2_T4_E01` has 285 records while the inline `screening_results` array enumerates 190; the difference is unexplained. Grouped medians/means are referenced in `R2_T4_E02` (400 records) but not present inline. The “most pronounced” list includes identity pairs at 1.0 and mirrored cross-pairs, which are tautological and should not be interpreted as effects.
- Evidence: `R2_T4_E01`–`R2_T4_E04` (contents not inspected).

## 5. Cross-Task Synthesis

| Integrated finding | Supporting tasks | What can be concluded | Planning implication |
|---|---|---|---|
| Popularity and engagement metrics are strongly right-skewed and vary in zero inflation by metric family | `R2_T1`, `R2_T4` | Means and raw cross-platform magnitudes are poor comparison bases; chart metrics require zero-aware treatment | `R3`/`R4` should use rank/robust summaries and preserve metric-family distinctions |
| Platform playlist indicators are the strongest correlates of `streams` | `R2_T4` | These measures likely share the popularity construct rather than acting as independent explanatory attributes | `R3`/`R7` must treat them as leakage-prone/shared-outcome indicators, not causal drivers |
| Release timing shows recent-year concentration and a strong rank association with `streams` | `R2_T2`, `R2_T4` | The `released_year`–`streams` pattern is nonlinear or outlier-sensitive; linear correlation understates it | `R3` should add explicit nonlinear/rank and cohort checks rather than assuming linearity |
| Audio features are weakly associated with popularity and moderately inter-correlated | `R2_T3`, `R2_T4` | Audio attributes are unlikely to yield strong simple bivariate signals; energy–acousticness and danceability–valence are the main co-occurrence axes | `R3`/`R5` should avoid overinterpreting weak correlations and account for collinearity or profile structure |
| Chart presence co-varies across platforms | `R2_T4` | Cross-platform chart indicators form a related presence pattern, not isolated platform signals | `R3`/`R6` can use chart co-occurrence for relationship and anomaly work, but not as evidence of audio drivers |
| Data-definition and artist-count inconsistencies affect interpretation | `R2_T1`, `R2_T2`, `R2_T4` | Some inputs are not yet stable enough for downstream artist-level or grouped-screening reliance | Reconcile `T2` artist counts and `T4` evidence before treating `R2` as final |

## 6. Task-Plan Recommendations for the Current Responsibility

| Action | Existing task ID(s) | Recommended change | Reason/evidence | Expected task output |
|---|---|---|---|---|
| `Retain` | `T1` | No change to the core distribution work; retain the caveat that top-k concentration is only for `streams` and `in_spotify_playlists`, and metric definitions are undocumented | `R2_T1` covers all eight distributions and top-decile shares; top-k is partial but the main distribution/tail evidence is usable | Distribution and concentration evidence remains available for non-artist analyses |
| `Revise` | `T2` | Reconcile unique-artist and top-artist counts against profile evidence; document how multi-artist `artist(s)_name` values were split; add day-of-month frequencies if release-day coverage is required | `R2_T2` reports 698 unique artists vs profile 645; top-artist counts and ordering differ; `released_day` frequency table is absent; artist parsing is undefined | Reconciled artist-frequency table with explicit counting unit and release-day frequencies |
| `Retain` | `T3` | No change; use `R2_T3_E03` for the full correlation matrix rather than relying only on the four inline extremes | Marginals, key/mode, missingness, and correlation extremes are supplied; the full matrix exists as an artifact | Audio-feature evidence remains usable without rerunning the analysis |
| `Revise` | `T4` | Surface grouped medians/binned trends or cite `R2_T4_E02` explicitly; remove tautological self/mirrored pairs from “most pronounced”; reconcile `285` artifact records vs `190` inline records; document Pearson–Spearman divergences | `R2_T4` inline finding is incomplete/ambiguous; grouped rows are not inline; identity pairs at 1.0 are mechanical; record-count mismatch is unexplained | Clean screening summary with grouped evidence, non-tautological patterns, and method caveats |

No new task is recommended; the gaps are best handled by revising `T2` and `T4` rather than adding duplicative analysis.

## 7. Handoff to Subsequent Responsibilities

### Ready to reuse

| Recipient responsibility | Reusable finding or prerequisite | Required Task Agent action | Priority | Source |
|---|---|---|---|---|
| `R3` | `T1` distributions/tails/zero-inflation and scale incomparability; `T3` audio co-occurrence; `T4` preliminary screening | Reuse to prioritize formal relationship analysis; use rank/robust methods for skewed or zero-inflated outcomes; do not repeat descriptive screening | High | `R2_T1`, `R2_T3`, `R2_T4` |
| `R3` | `released_year` vs `streams`: Pearson −0.230803, Spearman −0.681517, n=952 | Add explicit nonlinear/rank and cohort checks; do not assume a linear relationship | High | `R2_T4` |
| `R3` | Platform playlist indicators are the strongest correlates of `streams` | Treat as engagement/shared-popularity indicators; analyze with leakage caveats; do not present as causal drivers | High | `R2_T4` |
| `R4` | `T1`/`T3` missingness and conversion: `streams` 1 conversion failure, `in_shazam_charts` 50 missing, `key` 95 missing; zero-inflated metrics | Build analysis-ready representations with documented coercion, missingness handling, and robust transforms; preserve denominators | High | `R2_T1`, `R2_T3` |
| `R4` | `T4` platform indicators and cross-platform chart co-variation | Address leakage/comparability before deriving features; avoid using engagement indicators as outcome predictors without explicit treatment | High | `R2_T4` |
| `R5` | `T3` descriptive audio thresholds and correlation extremes; `T4` chart co-occurrence | Use as inputs for segmentation, not as cluster assignments; retrieve `R2_T3_E03` for the full matrix | Medium | `R2_T3`, `R2_T4` |
| `R6` | `T1` zero-inflated chart metrics and extreme tails; `T1`/`T4` streams conversion failure | Target anomaly review at zero-inflated metrics, top-tail songs, and the malformed `streams` row | Medium | `R2_T1`, `R2_T4` |
| `R7` | `T4` platform engagement/streams overlap | Avoid leakage; do not use platform engagement indicators as predictors of `streams` without explicit treatment | High | `R2_T4` |
| `R8` | `T1`/`T4` observational, skewed, and missingness caveats | Account for sample concentration, zero inflation, and missingness in validation and model comparison | Medium | `R2_T1`, `R2_T4` |
| `R9` | `R2` descriptive and non-causal caveats | Interpret relationships as descriptive; avoid causal claims; carry forward limitations | Medium | `R2_T1`, `R2_T2`, `R2_T3`, `R2_T4` |

### Verify before relying

| Recipient responsibility | Reusable finding or prerequisite | Required Task Agent action | Priority | Source |
|---|---|---|---|---|
| `R3`, `R4`, `R5` | Artist-level counts conflict (`698` vs `645`; top-artist differences) and multi-artist parsing is undefined | Verify parsing and reconciled counts before artist-participation, segmentation, or artist-based relationship analysis | High | `R2_T2` |
| `R3`, `R4` | Platform metric definitions/time windows and row-level song uniqueness are not documented | Verify before cross-platform normalization, feature derivation, or modeling | High | `R2_T1` |
| `R3`, `R4` | `R2_T4_E01` has 285 records vs 190 inline; `R2_T4_E02` has 400 grouped records not surfaced inline | Retrieve or verify artifact completeness before using full screening or grouped/binned conclusions | High | `R2_T4` |
| `R3`, `R4`, `R6` | One `streams` conversion failure row with concatenated-record-like value; `streams` analyses use n=952 | Confirm exclusion/handling; do not treat the missing value as a source null | High | `R2_T1`, `R2_T4` |
| `R5`, `R6` | `released_day` frequency table is not reported | Compute or retrieve day-of-month frequencies if release-day segmentation is needed | Medium | `R2_T2` |
| `R6` | `liveness_%` and `speechiness_%` extreme tails are not characterised | Retrieve targeted tail counts if anomaly analysis requires them | Low | `R2_T3` |

### Do not assume / avoid duplicating

| Recipient responsibility | Reusable finding or prerequisite | Required Task Agent action | Priority | Source |
|---|---|---|---|---|
| `R3` | `T4` platform-indicator/`streams` correlations as causal or independent explanatory effects | Do not repeat descriptive screening; formal relationship testing belongs in `R3` | High | `R2_T4` |
| `R5` | `T3` threshold profile counts as cluster assignments | Derive clusters/segments in `R5`; use `T3` only as descriptive input | High | `R2_T3` |
| `R6` | Zero values in chart metrics as missing or erroneous | Treat them as observed zeros per `T1`; investigate separately | High | `R2_T1` |
| `R3`, `R5`, `R7` | Audio features strongly predict popularity | `T4` shows weak and inconsistent bivariate correlations; do not overinterpret | High | `R2_T4` |
| `R7` | Platform engagement indicators as predictors of `streams` | Avoid leakage; treat as same-construct/shared-popularity measures unless explicitly modeled | High | `R2_T4` |

## 8. Open Actions and Unresolved Questions

| ID | Open question/action | Why it matters to planning | Recommended owner/responsibility | Priority |
|---|---|---|---|---|
| `OA1` | Reconcile artist-level counts and multi-artist parsing; see `T2` revision | Artist participation, segmentation, and anomaly interpretation depend on the counting unit | `R2`/`T2` revision; otherwise `R3` verification | High |
| `OA2` | Verify platform metric definitions/time windows and whether rows represent unique songs | Cross-platform comparability and leakage control before `R4`/modeling | `R4` | High |
| `OA3` | Confirm treatment of the malformed `streams` row and n=952 vs 953 | Denominators, outlier handling, and reproducibility | `R4` | High |
| `OA4` | Reconcile `T4` record counts and surface grouped medians; see `T4` revision | Grouped/binned screening evidence is not fully available inline | `R2`/`T4` revision; `R3` if artifact-only | High |
| `OA5` | Characterize `key` missingness and extreme audio tails if required | Key-based analysis and anomaly review need this detail | `R3`/`R6` | Medium |
| `OA6` | Compute `released_day` frequencies if day-of-month patterns are needed | Completes `T2` release-timing coverage | `R2`/`T2` revision or `R5` | Low |

## 9. Artifacts and Reusable Context

Artifact contents were not inspected; paths and descriptions are as supplied. Dataset: `data/raw/spotify-songs-2023.csv` (953 × 24); run `spotify_plan_01`.

| Artifact | Path | Purpose |
|---|---|---|
| `R2_T1_E01` | `output/runs/spotify_plan_01/evidence/R2_T1/platform_metric_distribution_table.csv` | Per-metric distribution summary for eight metrics (8 records) |
| `R2_T1_E02` | `output/runs/spotify_plan_01/evidence/R2_T1/numeric_conversion_failures.csv` | Conversion outcomes for string-typed fields (3 records) |
| `R2_T1_E03` | `output/runs/spotify_plan_01/evidence/R2_T1/top_song_concentration.csv` | Top-k concentration for `streams` and `in_spotify_playlists` (12 records) |
| `R2_T1_E04` | `output/runs/spotify_plan_01/evidence/R2_T1/platform_metric_distributions.png` | Visual comparison of eight metric distributions |
| `R2_T2_E01` | `output/runs/spotify_plan_01/evidence/R2_T2/release_timing_distribution_table.csv` | Release-timing and artist-count distributions (4 records) |
| `R2_T2_E02` | `output/runs/spotify_plan_01/evidence/R2_T2/artist_song_frequency.csv` | Artist-level song frequency (698 records) |
| `R2_T2_E03` | `output/runs/spotify_plan_01/evidence/R2_T2/artist_count_by_release_timing.csv` | Artist-count by release-timing comparisons (146 records) |
| `R2_T2_E04` | `output/runs/spotify_plan_01/evidence/R2_T2/release_year_distribution.png` | Histogram of release years |
| `R2_T3_E01` | `output/runs/spotify_plan_01/evidence/R2_T3/audio_feature_marginal_table.csv` | Audio-feature marginal distributions (8 records) |
| `R2_T3_E02` | `output/runs/spotify_plan_01/evidence/R2_T3/key_mode_frequencies.csv` | Key and mode frequencies (14 records) |
| `R2_T3_E03` | `output/runs/spotify_plan_01/evidence/R2_T3/audio_feature_correlation_matrix.csv` | Full pairwise Pearson/Spearman matrix (64 records) |
| `R2_T3_E04` | `output/runs/spotify_plan_01/evidence/R2_T3/audio_feature_correlation_heatmap.png` | Pearson correlation heatmap |
| `R2_T4_E01` | `output/runs/spotify_plan_01/evidence/R2_T4/bivariate_screening_table.csv` | Full descriptive bivariate screening table (285 records; inline summary 190) |
| `R2_T4_E02` | `output/runs/spotify_plan_01/evidence/R2_T4/grouped_medians_by_attribute.csv` | Grouped medians/means by attribute (400 records) |
| `R2_T4_E03` | `output/runs/spotify_plan_01/evidence/R2_T4/streams_conversion_failures.csv` | Conversion outcomes used in screening (3 records) |
| `R2_T4_E04` | `output/runs/spotify_plan_01/evidence/R2_T4/screening_effect_direction_summary.png` | Visual summary of screening effect directions |

## 10. Final Assessment

- **Objective attainment:** Descriptive EDA was substantially executed across all four planned tasks: platform metric distributions, release timing, artist participation, audio-feature distributions, and preliminary bivariate screening. All findings report `completed`.
- **Remaining coverage gap:** Artist-level counts and multi-artist parsing require reconciliation; `T4` grouped evidence and record counts require clarification; platform metric definitions and row-level song uniqueness remain undocumented. Some concentration and tail details are partial but not necessarily blocking for the main EDA patterns.
- **Readiness:** `Needs same-responsibility replanning` — `T1` and `T3` are usable, but `T2` and `T4` require revision before `R2` is treated as final for artist-level and grouped-screening reliance.
- **Next planning action:** Replan `R2` by revising `T2` first to reconcile artist counts and document multi-artist parsing, then revising `T4` to surface grouped evidence and resolve the record-count and tautological-pattern issues.
