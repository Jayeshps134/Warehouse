# T4 — Collaboration-Based Song Segmentation (R5, run `spotify_plan_01`)

## Task Context

The task asked for songs to be segmented by `artist_count` into interpretable collaboration groups (solo = 1 artist, two-artist, three-or-more), with per-group song counts, median/mean numeric streams, median/mean numeric platform playlist/chart indicators, release year/month distributions, and median audio-feature values, plus a descriptive characterization of the most distinct segments (no significance testing). No expected deliverables or acceptance criteria were supplied in the task context.

## Work Completed (as reported)

A descriptive segmentation of the full song set was performed, with no clustering and no significance testing. Streams and platform indicators were coerced to numeric via a shared loader; medians/means were computed per group; audio-profile distinctiveness was computed by averaging min-max-normalized audio-feature medians per group (per the reported methodology). The finding reports `total_songs = 953` and `unknown_artist_count_songs = 0`, so the four defined groups collapse to three observed groups whose counts sum to 953.

Group definitions as stated: `solo` = `artist_count == 1`; `two_artist` = `artist_count == 2`; `three_or_more` = `artist_count >= 3`; `unknown` = `artist_count` missing or non-numeric, "retained, not dropped" (observed count 0).

## Group Sizes

| Group | Songs | Share of 953 (derived) |
|---|---|---|
| solo | 587 | 61.6% |
| two_artist | 254 | 26.7% |
| three_or_more | 112 | 11.8% |
| **Total** | **953** | 100% |

The reported `group_song_counts_sum` (953) matches `total_songs`.

## Key Findings — Popularity and Platform Presence (all values are group medians unless labelled mean)

| Group | n | Streams median | Streams mean | Spotify playlists | Spotify charts | Apple playlists | Apple charts | Deezer charts |
|---|---|---|---|---|---|---|---|---|
| solo | 587 | 333,619,963.0 | 568,211,662.21 | 2,483.0 | 3.0 | 36.0 | 41.0 | 0.0 |
| two_artist | 254 | 249,408,543.5 | 462,480,785.79 | 1,679.5 | 4.0 | 28.5 | 43.0 | 1.0 |
| three_or_more | 112 | 201,274,938.5 | 348,363,168.71 | 1,660.0 | 1.0 | 34.0 | 18.0 | 0.0 |

- **Monotone decline in streams with group size (observation):** median streams fall 333.6M → 249.4M → 201.3M and mean streams fall 568.2M → 462.5M → 348.4M from solo to three-or-more. Mean exceeds median in every group, indicating right-skewed stream distributions within all three segments.
- **Spotify playlist presence declines with group size** (2,483 → 1,679.5 → 1,660), but the two-artist and three-or-more medians are close (difference 19.5).
- **Platform chart medians do not follow a single trend:** Spotify charts median is highest for two-artist (4.0) and lowest for three-or-more (1.0); Apple charts median is highest for two-artist (43.0) and markedly lowest for three-or-more (18.0); Deezer charts medians are 0/1/0.
- **Apple playlist presence is non-monotone:** solo 36.0, two-artist 28.5 (lowest), three-or-more 34.0.
- The finding names `solo` as the segment with the highest median streams and highest platform presence, and `three_or_more` as the lowest on both.

## Key Findings — Release Characteristics

Release year medians are identical across groups (2022.0); release month medians are 5.0 (solo), 5.0 (two-artist), 6.0 (three-or-more).

Release-year counts are heavily concentrated in recent years in all groups (derived shares below are computed from the supplied count distributions):

| Group | 2021 | 2022 | 2023 | 2021–2023 combined | Earliest year present |
|---|---|---|---|---|---|
| solo | 65 | 243 | 80 | 388 / 587 (66.1%) | 1946 (1 song) |
| two_artist | 32 | 107 | 70 | 209 / 254 (82.3%) | 1950 (1 song) |
| three_or_more | 22 | 52 | 25 | 99 / 112 (88.4%) | 1930 (1 song) |

Recent-release concentration increases with collaboration group size (66.1% → 82.3% → 88.4% in 2021–2023). Older releases are sparse in every group but span further back for solo (1946–1999 entries) and include isolated 1930/1942/1958/1971 entries for three-or-more and a 1950/1995/1996/1999 group for two-artist.

Release-month counts (all 12 months present in every group):

- **solo** peaks sharply in January (98 of 587, 16.7%) and May (81); February is the lowest (32).
- **two_artist** peaks in May (34) and March (29); lowest in July and August (10 each).
- **three_or_more** peaks in June (18) and January (14); lowest in February and April (4 each).

## Key Findings — Musical Attributes (group medians)

| Group | BPM | Danceability % | Valence % | Energy % | Acousticness % | Instrumentalness % | Liveness % | Speechiness % |
|---|---|---|---|---|---|---|---|---|
| solo | 121.0 | 65.0 | 49.0 | 63.0 | 18.0 | 0.0 | 12.0 | 5.0 |
| two_artist | 120.0 | 73.0 | 55.0 | 69.0 | 17.5 | 0.0 | 12.0 | 7.0 |
| three_or_more | 116.0 | 75.5 | 59.0 | 69.5 | 15.5 | 0.0 | 14.0 | 7.5 |

Gradients with increasing group size (observations from medians): danceability 65 → 73 → 75.5, valence 49 → 55 → 59, energy 63 → 69 → 69.5, and speechiness 5 → 7 → 7.5 all rise; acousticness falls 18 → 17.5 → 15.5 and BPM falls 121 → 120 → 116. Instrumentalness median is 0.0 in all groups (non-discriminating). Liveness is essentially flat (12 → 12 → 14).

Audio-profile distinctiveness as reported: `three_or_more` = 0.625 (most distinct), `solo` = 0.25 (least distinct). This score is an average of min-max-normalized audio-feature medians, so it is a relative index rather than a substantive measurement; the finding does not report per-feature normalized contributions.

## Exceptions and Internal Inconsistencies (preserved as reported)

1. **"Newest" and "oldest" release timing are both assigned to `solo` with the identical value 2022.0.** All three groups share `released_year_median = 2022.0`, so this pair of labels carries no discriminating information. Separately, the release-year distributions show a 1930 release in `three_or_more`, i.e. an earlier year than the 1946 minimum present in `solo`; the "oldest_release_timing = solo" label therefore conflicts with the year distributions if "oldest" refers to calendar coverage rather than medians. The finding does not state which quantity the label measures.
2. **The platform-presence values in `most_distinct_segments` (solo 2563.0, three_or_more 1713.0) are not defined in the finding** and match no individual platform indicator median (all individual medians are far smaller). Analyst observation, not stated in the finding: each value equals the sum of the four reported median platform indicators for that group (solo: 2,483 + 36 + 3 + 41 = 2,563; three_or_more: 1,660 + 34 + 1 + 18 = 1,713). Summing heterogeneous platform medians is not described in the reported methodology, so these composites should be treated as an unexplained derived index rather than as a validated measure.
3. **No limitations were declared** — `limitations` is an explicit empty array in the finding, i.e. the analysis reports none, not that limitations are unknown.

## Limitations and Coverage Gaps

- The task asked for **median/mean** numeric platform playlist/chart indicators; the finding reports **only medians** for all platform indicators (means are supplied for streams only). Mean platform presence is therefore not reported.
- The task asked for **median** audio-feature values; those are reported. Mean audio features are not reported (not required).
- The task asked for release **year/month distributions**; full month-by-month and year-by-year counts are supplied for all three groups, but no normalization (share per group) is included in the finding; the shares above are derived here.
- Group-level statistics are not accompanied by sample-size caveats, spread measures (IQR, SD), or quantiles beyond the median; no significance testing was performed, consistent with the task instruction.
- The `unknown` group was defined but empty (0 songs), so no comparison involving it is possible.
- No expected deliverables or acceptance criteria were supplied, so completeness can only be judged against the task description itself.

## Detailed Evidence (separate files; contents not inspected)

- `R5_T4_E01` — `output/runs/spotify_plan_01/evidence/R5_T4/collaboration_segment_characterization.csv` (CSV, 3 records). Per-group characterization table covering every collaboration segment: size, median/mean numeric streams, median numeric platform indicators, release year/month medians, and median audio-feature values. Columns: `collaboration_group`, `song_count`, `streams_median`, `streams_mean`, `in_spotify_playlists_median`, `in_spotify_charts_median`, `in_apple_playlists_median`, `in_apple_charts_median`, `in_deezer_charts_median`, `released_year_median`, `released_month_median`, `bpm_median`, `danceability_pct_median`, `valence_pct_median`, `energy_pct_median`, `acousticness_pct_median`, `instrumentalness_pct_median`, `liveness_pct_median`, `speechiness_pct_median`. Purpose: detailed per-group evidence supporting the collaboration segmentation conclusions.
- `R5_T4_E02` — `output/runs/spotify_plan_01/evidence/R5_T4/collaboration_group_sizes.png` (PNG, 3 records). Bar chart of song counts per collaboration group. Purpose: visual evidence of collaboration group balance.

## Provenance

- `task_id`: `T4`; `responsibility_id`: `R5`; `run_id`: `spotify_plan_01`.
- Segmentation basis: `artist_count`; streams and platform indicators coerced to numeric via a shared loader (loader not named in the finding).
- Reported methodology: descriptive segmentation only; no clustering; no significance testing; medians/means per group; audio distinctiveness via averaged min-max-normalized audio-feature medians.
