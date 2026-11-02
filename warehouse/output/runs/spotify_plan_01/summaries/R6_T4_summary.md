# T4 — Cross-Platform Engagement Anomalies (Responsibility R6)

**Task ID:** T4 · **Run:** `spotify_plan_01` · **Status reported:** `completed` · **Responsibility:** R6
**Dataset:** `data/raw/spotify-songs-2023.csv` — 953 rows × 48 columns.

## Task context

Intended question: which songs show anomalous cross-platform engagement profiles (e.g., high Spotify streams but low playlist/chart presence, or large discrepancies between platform-specific metrics), and are such patterns attributable to platform coverage/measurement differences (scale ranges, `in_shazam_charts` missingness, `in_deezer_playlists` string storage) or to genuinely exceptional engagement? The task asked for extraction/parsing of numeric-like string fields, construction of comparable within-platform indicators, a listing of anomalous songs with their platform values and missingness, and an assessment of which explanation the evidence supports. No expected deliverables or acceptance criteria were supplied in the task context, so completeness cannot be checked against a stated specification.

## Work completed (as reported)

- Parsed `streams`, `in_deezer_playlists`, `in_shazam_charts`. Reported outcome: `streams` — 1 parse failure, 0 missing (n=953); `in_deezer_playlists` — 0 parse failures, 0 missing (n=953); `in_shazam_charts` — 50 missing, 0 parse failures (n=953).
- Built within-platform percentile indicators for seven platform metrics plus `streams`.
- Scored songs on a composite cross-platform inconsistency score, flagged those above a modified z-score threshold of 3.5, and compared missing/parse-failure rates between flagged and full data.
- **Normalization method (reported verbatim in substance):** "Within-platform average-rank percentile: for each platform metric, valid (non-missing, non-parse-failure) values are ranked and mapped to `pct = (rank - 1) / (n_valid - 1)` in [0, 1]. Missing/invalid rows get NaN (never 0)." `streams_pct` derived the same way. Platforms with very different raw scales are thus made comparable on a common 0–1 rank scale.

## Key finding

7 of 953 songs (0.73%; `flagged_share` = 0.007345225603357817) were flagged as having inconsistent cross-platform profiles. All 7 carry the same direction label: `high_cross_platform_dispersion`. **Stated conclusion / verdict:** `genuinely_unusual_engagement` — flagged songs are *not* over-represented among missing or parse-failure rows, so the inconsistencies are reported as more consistent with genuinely unusual cross-platform engagement than with measurement artifacts.

Supporting missingness comparison (reported values):

| Measure | Flagged (n=7) | All songs (n=953) |
|---|---|---|
| Shazam missing count / share | 0 / 0.0 | 50 / 0.05246589716684155 |
| Deezer parse-failure count / share | 0 / 0.0 | 0 / 0.0 |

Every flagged song has `n_platforms_available` = 7, `shazam_missing` = false, `deezer_parse_failure` = false — i.e., no flagged song is affected by the known missingness or parsing issues.

## Flagged songs — scores and missingness

Values shown to 4 dp for display; the source finding carries full floating-point precision.

| Track | Artist | Inconsistency score | `streams_presence_gap` | Platforms available | Shazam missing | Deezer parse failure |
|---|---|---|---|---|---|---|
| What Was I Made For? [From The Motion Picture "Barbie"] | Billie Eilish | 1.0730 | −0.7903 | 7 | false | false |
| Rush | Troye Sivan | 0.9772 | −0.7067 | 7 | false | false |
| S91 | Karol G | 0.9756 | −0.6655 | 7 | false | false |
| Barbie World (with Aqua) [From Barbie The Album] | Nicki Minaj, Aqua, Ice Spice | 0.9647 | −0.7064 | 7 | false | false |
| TULUM | Peso Pluma, Grupo Frontera | 0.9533 | −0.5666 | 7 | false | false |
| Super Shy | NewJeans | 0.9402 | −0.5944 | 7 | false | false |
| New Jeans | NewJeans | 0.9374 | −0.5164 | 7 | false | false |

All seven `streams_presence_gap` values are negative, i.e., the Spotify-streams percentile sits below the presence indicators for every flagged song (direction as reported; the exact formula for `streams_presence_gap` is **not** stated in the finding).

## Flagged songs — within-platform percentiles

| Track | Spotify playlists | Spotify charts | Apple playlists | Apple charts | Deezer playlists | Deezer charts | Shazam charts |
|---|---|---|---|---|---|---|---|
| What Was I Made For? | 0.2489 | 0.9947 | 0.7216 | 0.9968 | 0.6607 | 0.9853 | 0.9978 |
| Rush | 0.2437 | 0.9816 | 0.6912 | 0.9443 | 0.5257 | 0.6576 | 0.9468 |
| S91 | 0.1271 | 0.9196 | 0.4984 | 0.8834 | 0.4722 | 0.8598 | 0.9346 |
| Barbie World | 0.3204 | 0.9848 | 0.7332 | 0.9548 | 0.5877 | 0.9575 | 0.9956 |
| TULUM | 0.0478 | 0.8797 | 0.3493 | 0.9811 | 0.2421 | 0.8808 | 0.9169 |
| Super Shy | 0.1050 | 0.9596 | 0.5194 | 0.9874 | 0.3372 | 0.8409 | 0.8969 |
| New Jeans | 0.0042 | 0.8892 | 0.1633 | 0.9732 | 0.0840 | 0.8220 | 0.7378 |

**Pattern visible in the supplied percentiles (derived observation, not a claim stated in the finding):** all seven songs sit high on chart percentiles (≈0.66–0.998 across Spotify/Apple/Deezer/Shazam charts, except Deezer charts for "Rush" and Shazam charts for "New Jeans") while sitting comparatively low on playlist percentiles, most sharply on Spotify playlists (0.004–0.320) and Deezer playlists (0.084–0.661). This is the "high chart presence / low playlist inclusion" shape the task named as an inconsistency type; the finding itself reports only the aggregate dispersion score and the direction label.

## Flagged songs — raw platform metric values

| Track | in_spotify_playlists | in_spotify_charts | in_apple_playlists | in_apple_charts | in_deezer_playlists | in_deezer_charts | in_shazam_charts |
|---|---|---|---|---|---|---|---|
| What Was I Made For? | 873 | 104 | 80 | 227 | 95 | 24 | 1173 |
| Rush | 864 | 78 | 71 | 135 | 50 | 1 | 294 |
| S91 | 525 | 41 | 34 | 115 | 39 | 6 | 216 |
| Barbie World | 1117 | 80 | 82 | 145 | 65 | 16 | 1133 |
| TULUM | 266 | 34 | 20 | 185 | 13 | 8 | 197 |
| Super Shy | 422 | 55 | 37 | 202 | 21 | 5 | 168 |
| New Jeans | 77 | 35 | 8 | 166 | 4 | 4 | 34 |

## Scale and missingness summary (basis for the measurement-artifact assessment)

| Metric | Percentile column | n valid | n missing | n parse failure | Raw min | Raw median | Raw max |
|---|---|---|---|---|---|---|---|
| `in_spotify_playlists` | `spotify_playlists_pct` | 953 | 0 | 0 | 31 | 2,224 | 52,898 |
| `in_spotify_charts` | `spotify_charts_pct` | 953 | 0 | 0 | 0 | 3 | 147 |
| `in_apple_playlists` | `apple_playlists_pct` | 953 | 0 | 0 | 0 | 34 | 672 |
| `in_apple_charts` | `apple_charts_pct` | 953 | 0 | 0 | 0 | 38 | 275 |
| `in_deezer_playlists` | `deezer_playlists_pct` | 953 | 0 | 0 | 0 | 44 | 12,367 |
| `in_deezer_charts` | `deezer_charts_pct` | 953 | 0 | 0 | 0 | 0 | 58 |
| `in_shazam_charts` | `shazam_charts_pct` | 903 | 50 | 0 | 0 | 2 | 1,451 |
| `streams` | `streams_pct` | 952 | 0 | 1 | 2,762 | 290,530,915 | 3,703,895,074 |

- Raw medians of 0 for `in_deezer_charts` and 2 for `in_shazam_charts` show the pipeline/heavy ties at the bottom of those fields — relevant to interpreting rank-based percentiles on those platforms.
- The finding reports `raw_max_ratio_across_platforms` = 63,860,259.89655172 and uses it as the scale-difference justification for normalization. **The formula is not stated**; the value is numerically consistent with `streams` raw_max ÷ `in_deezer_charts` raw_max (3,703,895,074 ÷ 58), but this derivation is mine, not the finding's.
- Missingness handling (reported): Shazam missing values are flagged and excluded from the Shazam percentile and from dispersion/mean, "never treated as zero"; non-parseable Deezer values would be flagged and excluded likewise (no such values occurred); "never coerced to zero."

## Limitations and caveats (as reported)

- Within-platform percentiles are rank-based and comparable in [0, 1] but do **not** reflect absolute magnitude differences across platforms.
- Playlist inclusion counts and chart appearance counts measure different underlying quantities and are not directly equivalent even after normalization.
- Songs with fewer than 4 available platform percentiles are not scored; missingness is excluded from dispersion rather than imputed (all 7 flagged songs had 7 platforms).
- The inconsistency flag uses a modified z-score threshold of **3.5** on a composite score and is **descriptive, not a formal statistical test**.
- `errors`: empty array (no errors reported).

## Outstanding issues and unverified points

- No expected deliverables or acceptance criteria were supplied, so the finding's coverage of them cannot be verified. The finding does address the two stated coverage items (anomaly detection; measurement-vs-engagement assessment).
- The construction of `inconsistency_score` (which components, weights, and whether it is a mean absolute deviation or similar) and the formula for `streams_presence_gap` are **not reported**; only the normalization of inputs and the 3.5 threshold are documented.
- The finding lists only the 7 songs above threshold; scores/flags for the remaining 946 songs are not in the compact finding (they exist per the artifact metadata below, contents not inspected).
- The verdict rests on the absence of missing/parse-failure rows among flagged songs (a negative-association argument). No alternative explanation is tested — e.g., whether the flagged tracks' low playlist percentiles reflect editorial/playlist-population coverage differences by genre or region. That remains an untested hypothesis, not a finding.

## Detailed evidence (separate files, contents not inspected)

- `R6_T4_E01` — `output/runs/spotify_plan_01/evidence/R6_T4/cross_platform_indicators.csv` (csv, 953 records). "Per-song within-platform percentile indicators, inconsistency score/flag and missingness flags for all songs." Columns: `track_name`, `artist`, `spotify_playlists_pct`, `spotify_charts_pct`, `apple_playlists_pct`, `apple_charts_pct`, `deezer_playlists_pct`, `deezer_charts_pct`, `shazam_charts_pct`, `inconsistency_score`, `inconsistency_flag`, `shazam_missing`, `deezer_parse_failure`. Purpose: exhaustive supporting evidence for cross-platform inconsistency detection.
- `R6_T4_E02` — `output/runs/spotify_plan_01/evidence/R6_T4/flagged_song_platform_metrics.csv` (csv, 49 records). "Long-format per-platform raw/parsed values, percentiles and scale bounds for each flagged song." Columns: `track_name`, `artist`, `platform`, `raw_value`, `parsed_value`, `is_missing`, `is_parse_failure`, `within_platform_pct`, `platform_scale_min`, `platform_scale_max` (49 records = 7 flagged songs × 7 platform metrics). Purpose: supports the assessment of whether inconsistencies reflect measurement/coverage differences or exceptional engagement.

## Sources and identifiers

- Dataset: `data/raw/spotify-songs-2023.csv` (953 × 48).
- Run: `spotify_plan_01`; responsibility `R6`; task `T4`.
