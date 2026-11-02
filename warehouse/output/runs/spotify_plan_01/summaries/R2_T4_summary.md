# T4 — Preliminary Bivariate Screening of Candidate Attributes Against Popularity

## Task context

The task was to screen candidate explanatory attributes—audio features, release timing, `artist_count`, and available platform playlist/chart indicators—against popularity outcomes, especially `streams` and chart metrics, using descriptive bivariate summaries. The task required effect directions, tentative patterns, sample sizes, and missingness caveats, while explicitly excluding formal inferential tests, model fitting, and causal claims. Expected deliverables and acceptance criteria were not supplied in the task context.

## Status and scope

- `task_id`: `T4`; `responsibility_id`: `R2`; `run_id`: `spotify_plan_01`; `status`: `completed`; `row_count`: `953`; `errors`: `[]`.
- Outcomes screened: `streams`, `in_spotify_charts`, `in_apple_charts`, `in_deezer_charts`, `in_shazam_charts`.
- Attributes screened:
  - Audio features: `bpm`, `danceability_%`, `valence_%`, `energy_%`, `acousticness_%`, `instrumentalness_%`, `liveness_%`, `speechiness_%`.
  - Release timing: `released_year`, `released_month`, `released_day`.
  - Artist: `artist_count`.
  - Platform indicators: `in_spotify_playlists`, `in_spotify_charts`, `in_apple_playlists`, `in_apple_charts`, `in_deezer_playlists`, `in_deezer_charts`, `in_shazam_charts`.
- Methods used: Pearson and Spearman summaries with pairwise-complete observations. No formal inferential tests, model fitting, p-values, confidence intervals, or causal claims were reported; the finding includes an explicit no-inference statement.
- Checks passed: `screening_table_nonempty` (`table_rows=285`), `grouped_rows_nonempty` (`group_rows=400`), `streams_conversion_tracked` (`converted=952`, `failures=1`).

## Work completed and evidence consistency

- A descriptive screening table was produced; artifact `R2_T4_E01` has `285` records. The inline `screening_results` array enumerates `190` attribute–outcome–method records across the declared `19 attributes × 5 outcomes × 2 methods`. The difference between `285` and `190` is not explained in the finding; this summary does not assume the inline array is complete.
- Grouped medians/means were reportedly generated (`400` group rows; artifact `R2_T4_E02`), but the inline finding does not contain the grouped median/mean or binned-trend values. Grouped or binned conclusions therefore cannot be assessed from the inline finding alone.
- Temporary numeric conversion of `streams`: `952` converted, `1` failure, `0` missing. Example failure reported: `BPM110KeyAModeMajorDanceability53Valence75Energy69Acousticness7Instrumentalness0Liveness17Speechiness3`. `in_deezer_playlists` converted `953/953`; `in_shazam_charts` had `903` converted and `50` missing.
- `discrepancies_vs_profile_evidence` reports `streams` unique observed `948` vs profile `949`. The task context profile also stated `streams` had no missingness, but screening uses `n=952` for streams analyses because of the one conversion failure.

## Key findings: most pronounced preliminary patterns

Interpretation below is based on absolute descriptive correlation magnitudes in the supplied results. No significance threshold or effect-size threshold was supplied, and the finding’s `direction` labels should not be read as inferential significance.

### 1. Platform engagement indicators are the strongest correlates of `streams`

These are platform engagement measures, not audio attributes, and may partly reflect the same popularity construct as `streams`; they are descriptive associations only.

| Attribute | Outcome | Pearson | Spearman | n | Direction |
|---|---|---:|---:|---:|---|
| `in_spotify_playlists` | `streams` | 0.789822 | 0.831947 | 952 | positive |
| `in_apple_playlists` | `streams` | 0.772063 | 0.667857 | 952 | positive |
| `in_deezer_playlists` | `streams` | 0.598131 | 0.739411 | 952 | positive |
| `in_apple_charts` | `streams` | 0.320234 | 0.33466 | 952 | positive |
| `in_spotify_charts` | `streams` | 0.245821 | 0.255055 | 952 | positive |
| `in_deezer_charts` | `streams` | 0.228598 | 0.227719 | 952 | positive |
| `in_shazam_charts` | `streams` | 0.024981 | 0.200553 | 902 | Pearson none; Spearman positive |

`in_spotify_playlists` vs `streams` is the strongest substantive non-self association by both Pearson (`0.789822`) and Spearman (`0.831947`). `in_deezer_playlists` vs `streams` is stronger by Spearman (`0.739411`) than by Pearson (`0.598131`).

### 2. `released_year` is the standout non-platform attribute for `streams`

- `released_year` vs `streams`: Pearson `-0.230803`, Spearman `-0.681517`, `n=952`, negative in both.
- The large Pearson–Spearman gap indicates a much stronger monotonic/rank pattern than linear pattern; this is a descriptive observation and should be examined for nonlinearity or influential structure in later work.
- Other release-timing variables are close to zero with `streams`: `released_month` Pearson `-0.024938`, Spearman `0.005326`; `released_day` Pearson `0.010598`, Spearman `0.009800`; both `n=952`.

### 3. Chart indicators co-vary strongly across platforms

| Attribute | Outcome | Pearson | Spearman | n | Direction |
|---|---|---:|---:|---:|---|
| `in_spotify_charts` | `in_shazam_charts` | 0.603075 | 0.572814 | 903 | positive |
| `in_spotify_charts` | `in_deezer_charts` | 0.600205 | 0.588921 | 953 | positive |
| `in_apple_charts` | `in_spotify_charts` | 0.552232 | 0.52119 | 953 | positive |
| `in_deezer_charts` | `in_shazam_charts` | 0.437729 | 0.458766 | 903 | positive |
| `in_apple_charts` | `in_shazam_charts` | 0.434533 | 0.559935 | 903 | positive |
| `in_apple_playlists` | `in_apple_charts` | 0.414523 | 0.446512 | 953 | positive |
| `in_deezer_charts` | `in_apple_charts` | 0.383668 | 0.41016 | 953 | positive |
| `in_apple_playlists` | `in_deezer_charts` | 0.369032 | 0.345093 | 953 | positive |

These are cross-platform chart co-occurrence patterns, not evidence that a song-level audio attribute drives chart performance.

### 4. Audio, release, and artist attributes are weak and often inconsistent

- `speechiness_%` shows the most consistent negative pattern across streams and charts:
  - `streams`: Pearson `-0.112333`, Spearman `-0.107816`, `n=952`.
  - `in_apple_charts`: Pearson `-0.151539`, Spearman `-0.118533`, `n=953`.
  - `in_spotify_charts`: Pearson `-0.081765`, Spearman `-0.087791`, `n=953`.
  - `in_shazam_charts`: Pearson `-0.055500`, Spearman `-0.098079`, `n=903`.
  - `in_deezer_charts`: Pearson `-0.080555`, Spearman `-0.030255` (Spearman direction `none`).
- `energy_%` is weakly positive with chart outcomes but near zero with `streams`:
  - `in_deezer_charts`: Pearson `0.094627`, Spearman `0.137138`, `n=953`.
  - `in_apple_charts`: Pearson `0.104828`, Spearman `0.108353`, `n=953`.
  - `in_spotify_charts`: Pearson `0.081920`, Spearman `0.101403`, `n=953`.
  - `in_shazam_charts`: Pearson `0.050490`, Spearman `0.072595`, `n=903`.
  - `streams`: Pearson `-0.026051`, Spearman `-0.032472`, `n=952`.
- `danceability_%` shows weak negative association with `streams` (`-0.105457` Pearson, `-0.081668` Spearman, `n=952`) but weak positive association with `in_deezer_charts` (`0.070913` Pearson, `0.108498` Spearman, `n=953`). Other chart outcomes are near zero.
- `valence_%` is near zero for `streams` (`-0.040831` Pearson, `-0.037821` Spearman) and most charts; its largest reported association is with `in_deezer_charts` (`0.076196` Pearson, `0.126060` Spearman, `n=953`).
- `acousticness_%` shows weak negative chart associations, strongest with `in_apple_charts` (`-0.076793` Pearson, `-0.080583` Spearman, `n=953`) and `in_spotify_charts` (`-0.054987`, `-0.059154`). With `streams`, Pearson is `-0.004485` but Spearman is `-0.060358`.
- `artist_count` is negatively associated with `streams` (`-0.136463` Pearson, `-0.155424` Spearman, `n=952`) and weakly negatively with `in_apple_charts` (`-0.088597`, `-0.066119`, `n=953`); other chart outcomes are near zero. For `in_deezer_charts`, Pearson `-0.003732` (`none`) conflicts in sign with Spearman `0.061636` (`positive`).
- `bpm`, `instrumentalness_%`, and `liveness_%` are mostly negligible. Largest reported magnitudes: `bpm` Spearman `0.056102` with `in_spotify_charts`; `instrumentalness_%` Pearson `-0.044902` with `streams`; `liveness_%` Spearman `-0.059693` with `streams` and Pearson `-0.053146` with `in_shazam_charts`.
- `released_month` and `released_day` are mostly near zero. Exceptions: `released_month` vs `in_shazam_charts` Pearson `-0.091419`, Spearman `-0.058997`, `n=903`; `released_day` vs `in_deezer_charts` Pearson `0.073288`, Spearman `0.057932`, `n=953`.
- `released_year` is positive but weak with some chart outcomes: `in_spotify_charts` `0.069678` Pearson / `0.146231` Spearman; `in_deezer_charts` `0.095389` / `0.155247`; `in_shazam_charts` `0.019447` / `0.149836`; `in_apple_charts` `-0.035842` / `-0.022250`.

## Important anomalies and method-sensitive results

- The finding’s `most_pronounced_patterns` list includes four identity pairs at `1.0` (`in_spotify_charts` vs itself, `in_apple_charts` vs itself, `in_deezer_charts` vs itself, `in_shazam_charts` vs itself) and duplicated mirrored cross-pairs. These are mechanical/tautological and should not be interpreted as attribute effects.
- Several pairs show materially different Pearson and Spearman results:
  - `released_year` vs `streams`: `-0.230803` Pearson vs `-0.681517` Spearman.
  - `in_shazam_charts` vs `streams`: `0.024981` Pearson (`none`) vs `0.200553` Spearman (`positive`), `n=902`.
  - `in_apple_playlists` vs `in_shazam_charts`: `0.155180` Pearson vs `0.355872` Spearman, `n=903`.
  - `in_deezer_playlists` vs `in_deezer_charts`: `0.066593` Pearson vs `0.335219` Spearman, `n=953`.
- Direction labels sometimes differ by method or are near zero, for example `artist_count` vs `in_deezer_charts` (Pearson negative/none, Spearman positive) and `liveness_%` vs `in_shazam_charts` (Pearson negative, Spearman none).

## Sample size and missingness

- Most chart-outcome analyses use `n=953`, except analyses involving `in_shazam_charts` as an outcome, which use `n=903` because `in_shazam_charts` has `50` missing observations.
- `streams` analyses generally use `n=952` because of one failed `streams` numeric conversion among `953` rows.
- `in_shazam_charts` vs `streams` uses `n=902` because both the 50 missing `in_shazam_charts` values and the one failed `streams` conversion reduce the pairwise-complete sample.
- Correlations are pairwise-complete; sample size varies by pair, and no imputation was reported.

## Limitations and caveats

- Descriptive bivariate summaries only; no formal inferential tests, model fitting, or causal claims were performed.
- Platform indicators are engagement indicators, not established causal drivers. Associations between platform indicators and `streams` may reflect shared popularity or mechanical overlap.
- No effect-size thresholds or direction-label thresholds are documented.
- String-typed numeric fields were coerced temporarily for screening only; no cleaned dataset was persisted.
- Grouped medians/means and binned trends were reportedly generated, but their values are not present in the inline finding; only the artifact metadata is available.
- Expected deliverables and acceptance criteria were not supplied, so formal acceptance cannot be verified from the provided context.

## Detailed evidence

These are separate files referenced by the finding. Their contents were not opened or inspected.

- `R2_T4_E01` — `output/runs/spotify_plan_01/evidence/R2_T4/bivariate_screening_table.csv` — CSV, `285` records. Description: full descriptive bivariate screening table for each candidate attribute against each popularity outcome. Columns: `attribute`, `outcome`, `method`, `statistic`, `direction`, `n`, `missing_note`. Purpose: supports screening conclusions.
- `R2_T4_E02` — `output/runs/spotify_plan_01/evidence/R2_T4/grouped_medians_by_attribute.csv` — CSV, `400` records. Description: grouped medians and means of popularity outcomes by binned or categorical candidate attributes, with group sample sizes. Columns: `attribute`, `group`, `outcome`, `n`, `median`, `mean`. Purpose: supports grouped-summary conclusions.
- `R2_T4_E03` — `output/runs/spotify_plan_01/evidence/R2_T4/streams_conversion_failures.csv` — CSV, `3` records. Description: record of temporary numeric conversion outcomes for `streams` and other string-typed numeric fields used in T4 screening. Columns: `field`, `total_rows`, `converted_count`, `failure_count`, `example_failures`. Purpose: supports the documented conversion requirement.
- `R2_T4_E04` — `output/runs/spotify_plan_01/evidence/R2_T4/screening_effect_direction_summary.png` — PNG. Description: visual summary of effect directions and relative magnitudes across screened attribute–outcome pairs. Purpose: supports prioritization conclusions. No columns or record count supplied.
