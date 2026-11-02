# T1 — Audio-Profile Segmentation Finding Summary

**Task ID:** T1  
**Responsibility:** R5  
**Run:** `spotify_plan_01`  
**Status:** `completed`

## Task context

The task asked for unsupervised clustering of songs using the eight fully populated audio features `bpm`, `danceability_%`, `valence_%`, `energy_%`, `acousticness_%`, `instrumentalness_%`, `liveness_%`, and `speechiness_%`; selection of the number of clusters using an internal criterion such as silhouette score; and post-cluster characterization by segment size, centroid/median audio features, numeric streams, numeric platform playlist/chart indicators, and release year/month. Streams and platform indicators were to be excluded from cluster formation.

No expected deliverables or acceptance criteria were supplied in the task context.

## Key findings

The finding reports a two-segment solution (`selected_k = 2`) covering all 953 songs. Segment 0 contains 689 songs; segment 1 contains 264 songs. Segment sizes sum to 953.

On the reported medians and centroids, segment 0 is the larger, higher-danceability / higher-valence / higher-energy / lower-acousticness group. Segment 1 is smaller, more acoustic, and lower on danceability, valence, and energy. BPM and liveness are similar across the two segments.

### Segment characterization

| Segment | Size | Share of 953, derived | Median streams | Spotify playlists median | Spotify charts median | Apple playlists median | Apple charts median | Deezer charts median | Release year median | Release month median |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0 | 689 | 72.3% | 275,086,756.5 | 2,096.0 | 4.0 | 34.0 | 40.0 | 0.0 | 2022.0 | 5.0 |
| 1 | 264 | 27.7% | 342,346,410.5 | 2,483.5 | 2.0 | 33.0 | 36.0 | 0.0 | 2022.0 | 6.0 |

Segment 1 has higher median streams and slightly higher median Spotify playlist presence, while segment 0 has higher median Spotify chart and Apple chart presence. Apple playlist presence is nearly identical, and Deezer chart presence is `0.0` in both segments. Release timing medians are nearly identical: both segments have median release year `2022.0`, with median release months of `5.0` and `6.0`.

### Audio-feature medians

| Feature | Segment 0 median | Segment 1 median |
|---|---:|---:|
| `bpm` | 121.0 | 120.0 |
| `danceability_%` | 73.0 | 56.0 |
| `valence_%` | 59.0 | 31.0 |
| `energy_%` | 72.0 | 47.0 |
| `acousticness_%` | 11.0 | 57.0 |
| `instrumentalness_%` | 0.0 | 0.0 |
| `liveness_%` | 12.0 | 12.0 |
| `speechiness_%` | 7.0 | 4.0 |

Instrumentalness is right-skewed in both segments: the medians are `0.0`, while the centroids are `0.5007256894049328` for segment 0 and `4.4015151515151505` for segment 1.

### Audio-feature centroids

| Feature | Segment 0 centroid | Segment 1 centroid |
|---|---:|---:|
| `bpm` | 123.01306240928882 | 121.30681818181819 |
| `danceability_%` | 71.60522496371553 | 54.87121212121212 |
| `valence_%` | 58.15965166908563 | 33.871212121212125 |
| `energy_%` | 70.82728592162555 | 47.18939393939394 |
| `acousticness_%` | 17.24383164005805 | 52.67045454545455 |
| `instrumentalness_%` | 0.5007256894049328 | 4.4015151515151505 |
| `liveness_%` | 18.664731494920176 | 17.03409090909091 |
| `speechiness_%` | 11.258345428156751 | 7.189393939393938 |

## Cluster selection

The finding states that silhouette score was evaluated over `k = 2..10`, and `k = 2` was selected because it had the highest score. The `k = 3` score was a close second.

| k | Silhouette score |
|---:|---:|
| 2 | 0.22560216409667647 |
| 3 | 0.22055740632318166 |
| 4 | 0.16725971422594846 |
| 5 | 0.18591871297448462 |
| 6 | 0.1836325245926606 |
| 7 | 0.1702822612402602 |
| 8 | 0.16883429146628834 |
| 9 | 0.1711960487854046 |
| 10 | 0.1674048530494823 |

The selected silhouette score is `0.22560216409667647`; the finding does not provide an interpretation of separation strength.

## Method and execution checks

Reported method:

- Clustering features: `bpm`, `danceability_%`, `valence_%`, `energy_%`, `acousticness_%`, `instrumentalness_%`, `liveness_%`, `speechiness_%`.
- Standardization: `StandardScaler` (zero mean, unit variance).
- Algorithm: KMeans with `n_init=10`, `random_state=42`.
- k selection: highest silhouette score over candidate `k = 2..10`.
- Excluded from clustering: `streams`, `in_spotify_playlists`, `in_spotify_charts`, `in_apple_playlists`, `in_apple_charts`, `in_deezer_charts`.
- The finding states these excluded variables were used only for post-cluster characterization.

All reported checks passed:

| Check | Details |
|---|---|
| `total_songs_953` | `total_songs=953` |
| `audio_features_complete` | `complete=953, total=953` |
| `streams_numeric` | `streams dtype numeric=True` |
| `platform_indicators_numeric` | all five numeric=True |
| `segment_sizes_sum_to_complete` | `sum=953, complete=953` |
| `selected_k_in_range` | `selected_k=2` |
| `e01_written` | `output/runs/spotify_plan_01/evidence/R5_T1/audio_segment_characterization.csv` |
| `e02_written` | `output/runs/spotify_plan_01/evidence/R5_T1/silhouette_scores.csv` |

The finding’s `limitations` and `errors` arrays are empty.

## Limitations and caveats

- The finding reports aggregate centroids and medians, not per-song cluster assignments or within-segment distributions.
- No statistical tests, confidence intervals, or significance assessments for segment differences are reported.
- The task asked for release year/month; the finding reports medians only, not distributions or cross-tabulations.
- The conversion procedure for `streams` is not described, although the `streams_numeric` check reports `streams dtype numeric=True`.
- Segments are identified only as numeric IDs `0` and `1`; no descriptive labels are supplied.
- The task context supplied no expected deliverables or acceptance criteria, so acceptance of the task cannot be assessed from the finding alone.

## Detailed evidence

The finding supplies these artifact references. They are separate files on disk; their contents were not inspected, and no artifact descriptions, column schemas, or record counts were supplied beyond the paths.

- `R5_T1_E01` — `output/runs/spotify_plan_01/evidence/R5_T1/audio_segment_characterization.csv`
- `R5_T1_E02` — `output/runs/spotify_plan_01/evidence/R5_T1/silhouette_scores.csv`
- `R5_T1_E03` — `output/runs/spotify_plan_01/evidence/R5_T1/audio_segment_sizes.png`

`E01` and `E02` have corresponding `e01_written` / `e02_written` checks; the finding does not include a corresponding written check for `E03`.
