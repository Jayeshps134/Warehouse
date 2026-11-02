# T2 — Cross-Platform Playlist and Chart Presence Archetypes

**Responsibility:** `R5` · **Task ID:** `T2` · **Reported status:** `completed`

## Task Context

Form song segments from five numeric cross-platform engagement indicators (`in_spotify_playlists`, `in_spotify_charts`, `in_apple_playlists`, `in_apple_charts`, `in_deezer_charts`), standardize them, and cluster songs into platform-presence archetypes — explicitly excluding `streams` from cluster construction and excluding `in_deezer_playlists` / `in_shazam_charts` (profile reports string dtype and/or missingness). Each archetype was then to be characterized by segment size, median/mean platform indicators, numeric streams, median audio features, and release year/month.

No expected deliverables or acceptance criteria were supplied in the task context, so compliance cannot be certified against a declared checklist.

## Work Completed (as reported)

- Clustering performed on exactly the five permitted indicators; `streams` used only for post-cluster characterization; `in_deezer_playlists` and `in_shazam_charts` excluded, matching the task instruction.
- Songs: total `953`, included `953`, excluded `0`.
- Candidate cluster counts evaluated: `k = 2` through `k = 10` (9 values).
- Selected number of archetypes: **`2`**.
- Archetype sizes sum to `953`, consistent with the included song count.

## Model Selection Evidence

Silhouette scores for each candidate `k`:

| k | Silhouette |
|---|---|
| 2 | 0.5164 |
| 3 | 0.5058 |
| 4 | 0.3727 |
| 5 | 0.3683 |
| 6 | 0.3781 |
| 7 | 0.3856 |
| 8 | 0.3949 |
| 9 | 0.4000 |
| 10 | 0.4126 |

- `k = 2` has the highest reported silhouette (`0.5164467130079459`), followed by `k = 3` (`0.505762111230803`); the gap between them is approximately `0.0107` (derived arithmetic).
- Scores drop sharply at `k = 4` (`0.3727`) and then rise monotonically from `k = 5` (`0.3683`) to `k = 10` (`0.4126`), without exceeding the `k = 2`/`k = 3` values.
- The selected `k = 2` sits at the **lower bound** of the evaluated range, so cluster counts below 2 (i.e., solutions with fewer archetypes) were not evaluated. This is a constraint on the selection evidence, not a reported error.

## Key Findings — Two Archetypes

Two archetypes emerge, distinguishable primarily by overall level of cross-platform presence rather than by shape of the platform mix. Both are dominated by Spotify playlist presence in absolute magnitude.

| Metric (median unless noted) | Archetype `0` | Archetype `1` |
|---|---|---|
| Size | 764 | 189 |
| Share of 953 (derived) | ~80.2% | ~19.8% |
| `in_spotify_playlists` | 1,612.5 | 10,195.0 |
| `in_spotify_charts` | 1.0 | 28.0 |
| `in_apple_playlists` | 24.0 | 161.0 |
| `in_apple_charts` | 21.5 | 107.0 |
| `in_deezer_charts` | 0.0 | 6.0 |
| `streams` | 236,857,112.0 | 1,163,620,694.0 |
| `bpm` | 121.0 | 120.0 |
| `danceability_pct` | 69.0 | 70.0 |
| `valence_pct` | 51.0 | 53.0 |
| `energy_pct` | 65.0 | 67.0 |
| `acousticness_pct` | 18.0 | 15.0 |
| `instrumentalness_pct` | 0.0 | 0.0 |
| `liveness_pct` | 13.0 | 11.0 |
| `speechiness_pct` | 6.0 | 5.0 |
| `released_year` | 2022.0 | 2020.0 |
| `released_month` | 6.0 | 5.0 |

### Archetype 0 — lower / narrower platform presence (n = 764)

- Median playlist/chart counts are an order of magnitude below archetype 1 on every indicator; median `in_deezer_charts` is `0.0` (no Deezer chart presence in the typical song).
- Mean platform indicators: `in_spotify_playlists` `2801.76`, `in_spotify_charts` `6.96`, `in_apple_playlists` `39.24`, `in_apple_charts` `38.03`, `in_deezer_charts` `1.06`.
- Medians are far below means (e.g., Spotify playlists 1,612.5 vs 2,801.8), indicating a right-skewed distribution within the segment.
- Median `streams` ≈ 236.9 million; median release year `2022`, month `6`.

### Archetype 1 — high, broad cross-platform presence (n = 189)

- Median counts exceed archetype 0 by roughly 6.3× (`in_spotify_playlists`), 28× (`in_spotify_charts`), 6.7× (`in_apple_playlists`), 5.0× (`in_apple_charts`) and — from a zero base — `6.0` vs `0.0` on `in_deezer_charts` (ratios derived from the reported medians).
- Mean platform indicators: `in_spotify_playlists` `14895.10`, `in_spotify_charts` `32.40`, `in_apple_playlists` `183.31`, `in_apple_charts` `108.02`, `in_deezer_charts` `9.17`; means again exceed medians, especially on Spotify playlists.
- Median `streams` ≈ 1.164 billion — approximately 4.9× the archetype 0 median (derived ratio).
- Median release year `2020` and month `5`, i.e., slightly earlier than archetype 0 (`2022` / month `6`).

## Important Relationships and Non-Differences

- **Streaming tracks platform presence:** the high-presence archetype has a much higher median stream count, consistent with (but not proof of) a monotone association between cross-platform presence and streams.
- **Audio features barely differ:** all audio-feature medians are within `2–3` percentage points (or `1` BPM) between archetypes; `instrumentalness_pct` is `0.0` in both. No substantive audio-profile separation is evidenced at the median level.
- **Release timing differs modestly:** archetype 1 is centered about 2 years earlier (median `2020` vs `2022`) and one month earlier (median month `5` vs `6`). The magnitude of this difference and its statistical meaningfulness were not assessed.
- Indicators move together across archetypes (same directional ordering on all five clustering columns), suggesting the segmentation captures a general presence-intensity gradient rather than distinct platform-specific archetypes.

## Limitations and Caveats

- **Method details not reported:** the clustering algorithm, distance metric, scaling implementation details, random seed/initialization, and the data on which silhouette was computed (standardized feature space) are not stated in the finding; the characterization confirms the five indicators were the clustering inputs and `streams` was excluded.
- **Only medians for audio features, streams, and release timing:** no means, standard deviations, IQRs, or ranges are reported for these characterization variables, so within-archetype dispersion and skew cannot be assessed.
- **Mean streams not reported**, although the task requested both median and mean platform indicators (satisfied) — the mean/median requirement was specified for platform indicators only, and means for the non-platform characterization variables are simply absent.
- **Streams conversion not described:** values appear numeric (e.g., `236857112.0`) despite the profile reporting `streams` as `str`, but the finding does not document the conversion method used.
- **No per-song archetype labels** are supplied in the finding or as an evidence artifact, so assignment reproducibility and any song-level inspection are not supported by the supplied material.
- `in_deezer_playlists` and `in_shazam_charts` were excluded as instructed; consequently the archetypes contain no information from those channels.
- Percent-unit audio features (`*_pct_median`) are reported in percentage points; the finding does not redefine these scales.
- No expected-deliverables or acceptance-criteria checklist was available against which to verify completeness; the statements above reflect what the finding reports, not a certification of correctness.

## Detailed Evidence

The following are separate files referenced by the finding; they were **not opened or inspected** for this summary.

- `R5_T2_E01` — `output/runs/spotify_plan_01/evidence/R5_T2/platform_archetype_characterization.csv` (CSV, 2 records). Per-archetype characterization: size, median platform indicators, numeric streams summary, median audio features, and release year/month summaries. Columns: `archetype_id`, `archetype_size`, `in_spotify_playlists_median`, `in_spotify_charts_median`, `in_apple_playlists_median`, `in_apple_charts_median`, `in_deezer_charts_median`, `streams_median`, `bpm_median`, `danceability_pct_median`, `valence_pct_median`, `energy_pct_median`, `acousticness_pct_median`, `instrumentalness_pct_median`, `liveness_pct_median`, `speechiness_pct_median`, `released_year_median`, `released_month_median`. Purpose: detailed per-archetype evidence supporting the archetype conclusions.
- `R5_T2_E02` — `output/runs/spotify_plan_01/evidence/R5_T2/silhouette_scores.csv` (CSV, 9 records). Silhouette score for each candidate cluster count. Columns: `k`, `silhouette_score`. Purpose: documents the internal criterion used to select the number of archetypes.

## Outstanding Issues

- Justification for `k = 2` beyond the highest silhouette score is not documented; notably, `k = 3` scores nearly as well (`0.5058`) and would yield a finer three-archetype segmentation. Whether the near-tie was considered, and whether a stability or domain-interpretability check was applied, is not reported.
- The task's characterization request is addressed for segment size, platform-indicator medians/means, median audio features, and median release year/month, but spread statistics, mean streams, and the release-timing distribution are not reported.
- No sensitivity check on the exclusion of `in_deezer_playlists` and `in_shazam_charts` is reported (not required by the task, but relevant to how complete the "cross-platform" archetype definition is).
