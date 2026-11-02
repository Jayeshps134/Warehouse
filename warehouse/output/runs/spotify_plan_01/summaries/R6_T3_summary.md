# T3 — Atypical Audio-Feature Profiles

## Task context

The task asked whether songs have atypical audio-feature profiles, which songs are most atypical, what distinguishes them, how they compare with the rest of the dataset on stream/platform metrics, and whether flagged profiles represent distinct musical profiles or data-quality issues. No expected deliverables or acceptance criteria were supplied, so formal acceptance cannot be verified against task-context criteria. The finding reports `status: completed`, `errors: []`, run `spotify_plan_01`, responsibility `R6`, and dataset `data/raw/spotify-songs-2023.csv` with 953 rows and 48 columns.

## Work completed

- Scored 953 songs on eight audio features: `bpm`, `danceability_%`, `valence_%`, `energy_%`, `acousticness_%`, `instrumentalness_%`, `liveness_%`, and `speechiness_%`.
- Used `compute_multivariate_anomaly_scores`, described as a robust per-feature z-score Euclidean norm, with a fixed anomaly threshold of `3.5`.
- Excluded 0 songs for missing numeric audio features.
- Flagged 648 anomalies and supplied a capped list of the 25 most atypical songs.
- Compared flagged versus non-flagged songs on median streams and platform playlist/chart metrics.
- Checked key/mode missingness and implausible percentage values for flagged songs.

## Key findings

### Anomaly volume and method

- `n_songs_scored`: 953; `n_songs_excluded_missing_audio`: 0.
- `n_flagged_anomalies`: 648 of 953 scored songs, or approximately 68.0% (derived from reported counts). The flagged set is therefore large relative to the 304–305 non-flagged songs used in comparisons.
- The method does not model feature covariance like a full Mahalanobis distance; it combines per-feature robust z-scores by Euclidean norm.
- The `3.5` threshold is a fixed cutoff; the finding reports no threshold-sensitivity analysis.

### Most atypical songs

The finding’s `most_atypical_songs` list is capped at 25. Scores are the reported anomaly scores; driver text reports robust z-scores.

| Rank | Track | Artist | Score | Distinguishing characteristics |
|---:|---|---|---:|---|
| 1 | Alien Blues | Vundabar | 57.654 | `instrumentalness_%` high (z=57.55); `danceability_%` low (z=-2.20); `bpm` low (z=-1.86) |
| 2 | METAMORPHOSIS | INTERWORLD | 57.072 | `instrumentalness_%` high (z=56.91); `bpm` high (z=2.57); `speechiness_%` high (z=2.00) |
| 3 | Poland | Lil Yachty | 52.533 | `instrumentalness_%` high (z=52.49); `bpm` high (z=1.38); `valence_%` low (z=-1.32) |
| 4 | Forever | Labrinth | 45.944 | `instrumentalness_%` high (z=45.53); `acousticness_%` high (z=4.93); `bpm` low (z=-1.95) |
| 5 | Static | Steve Lacy | 40.219 | `instrumentalness_%` high (z=39.84); `danceability_%` low (z=-3.50); `energy_%` low (z=-2.92) |
| 6 | Freaks | Surf Curse | 40.214 | `instrumentalness_%` high (z=39.84); `danceability_%` low (z=-3.40); `bpm` high (z=2.81) |
| 7 | WHERE SHE GOES | Bad Bunny | 39.903 | `instrumentalness_%` high (z=39.84); `valence_%` low (z=-1.47); `energy_%` high (z=1.17) |
| 8 | B.O.T.A. (Baddest Of Them All) - Edit | Interplanetary Criminal, Eliza Rose | 38.661 | `instrumentalness_%` high (z=38.58); `energy_%` high (z=1.92); `valence_%` high (z=1.05) |
| 9 | Link Up (Metro Boomin & Don Toliver, Wizkid feat. BEAM & Toian) - Spider-Verse Remix (Spider-Man: Across the Spider-Verse ) | WizKid, Toian, Metro Boomin, Don Toliver, Beam | 32.614 | `instrumentalness_%` high (z=32.25); `liveness_%` high (z=3.50); `danceability_%` high (z=2.30) |
| 10 | Makeba | Jain | 32.481 | `instrumentalness_%` high (z=32.25); `liveness_%` high (z=3.25); `acousticness_%` high (z=1.40) |
| 11 | I Know - PR1SVX Edit | Kanii, PR1ISVX | 30.164 | `instrumentalness_%` high (z=29.72); `liveness_%` high (z=4.50); `valence_%` low (z=-2.11) |
| 12 | Apocalypse | Cigarettes After Sex | 29.449 | `instrumentalness_%` high (z=29.09); `danceability_%` low (z=-3.20); `valence_%` low (z=-1.79) |
| 13 | Cartï¿½ï¿½o B | MC Caverinha, KayBlack | 29.163 | `speechiness_%` high (z=29.00); `liveness_%` high (z=2.00); `energy_%` low (z=-1.58) |
| 14 | Master of Puppets (Remastered) | Metallica | 28.030 | `instrumentalness_%` high (z=27.82); `liveness_%` high (z=2.00); `danceability_%` low (z=-1.50) |
| 15 | On BS | Drake, 21 Savage | 27.594 | `speechiness_%` high (z=26.50); `liveness_%` high (z=6.75); `energy_%` low (z=-2.50) |
| 16 | Something In The Way - Remastered 2021 | Nirvana | 27.354 | `instrumentalness_%` high (z=26.56); `energy_%` low (z=-3.83); `acousticness_%` high (z=3.73) |
| 17 | After Dark | Mr.Kitty | 26.162 | `instrumentalness_%` high (z=25.93); `valence_%` low (z=-2.47); `speechiness_%` low (z=-1.50) |
| 18 | Vai Lï¿½ï¿½ Em Casa  | Marï¿½ï¿½lia Mendonï¿½ï¿½a, George Henrique & | 24.264 | `liveness_%` high (z=21.25); `speechiness_%` high (z=11.00); `acousticness_%` high (z=2.33) |
| 19 | Heart To Heart | Mac DeMarco | 23.026 | `instrumentalness_%` high (z=22.13); `energy_%` low (z=-4.33); `acousticness_%` high (z=3.27) |
| 20 | Area Codes | Kaliii, Kaliii | 21.756 | `speechiness_%` high (z=21.50); `energy_%` low (z=-2.25); `bpm` high (z=1.62) |
| 21 | The Night We Met | Lord Huron | 21.687 | `instrumentalness_%` high (z=15.81); `liveness_%` high (z=13.00); `acousticness_%` high (z=5.27) |
| 22 | Con La Brisa | Ludwig Goransson, Foudeqush | 21.182 | `instrumentalness_%` high (z=20.87); `acousticness_%` high (z=2.20); `energy_%` low (z=-1.83) |
| 23 | Slut Me Out | NLE Choppa | 20.899 | `speechiness_%` high (z=18.00); `liveness_%` high (z=10.25); `danceability_%` high (z=2.50) |
| 24 | Savior | Kendrick Lamar, Sam Dew, Baby Keem | 20.782 | `speechiness_%` high (z=20.00); `liveness_%` high (z=5.00); `acousticness_%` high (z=2.33) |
| 25 | Limbo | Freddie Dredd | 20.534 | `speechiness_%` high (z=20.00); `instrumentalness_%` high (z=3.79); `bpm` low (z=-2.19) |

### Distinguishing characteristics

- The highest-scoring anomalies are dominated by unusually high `instrumentalness_%`. The top eight ranks all have high `instrumentalness_%` as the leading driver, with z-scores ranging from about 38.6 to 57.6.
- Several other top anomalies are driven mainly by high `speechiness_%` or `liveness_%`, for example:
  - `Cartï¿½ï¿½o B` — `speechiness_%` z=29.00.
  - `On BS` — `speechiness_%` z=26.50, `liveness_%` z=6.75.
  - `Vai Lï¿½ï¿½ Em Casa` — `liveness_%` z=21.25, `speechiness_%` z=11.00.
  - `Area Codes` — `speechiness_%` z=21.50.
- Other notable multi-feature patterns include high `acousticness_%` plus low `energy_%` and low `danceability_%` for several singer-songwriter/alternative tracks, such as `Heart To Heart`, `Something In The Way - Remastered 2021`, and `The Night We Met`.
- The task context notes that `instrumentalness_%` has mean 1.58, median 0, and maximum 91. The very large robust z-scores for that feature are consistent with its zero-inflated distribution, but the finding does not report a separate robustness check for that issue.

### Per-song conclusions

- The supplied `per_song_conclusions` label every listed flagged song as `distinct_musical_profile`; no `data_quality_issue` conclusion appears in that list.
- The supplied rationales are templated into two forms: “Large robust deviations on specific audio features with plausible values indicate a genuinely atypical musical profile” and “Combined multivariate deviation across audio features indicates an atypical but plausible musical profile.”
- The finding does not report an independent manual audit or external validation of those per-song labels. The conclusions therefore reflect the reported rule-based classification, not independently verified musical judgments.

### Stream and platform comparisons

Medians for flagged versus rest-of-dataset songs:

| Metric | Flagged median | Rest median | Flagged count | Rest count |
|---|---:|---:|---:|---:|
| `streams` | 284,802,848.5 | 302,134,007.5 | 648 | 304 |
| `in_spotify_playlists` | 2,227.5 | 2,110.0 | 648 | 305 |
| `in_spotify_charts` | 2.0 | 5.0 | 648 | 305 |
| `in_apple_playlists` | 34.0 | 34.0 | 648 | 305 |
| `in_apple_charts` | 32.0 | 50.0 | 648 | 305 |
| `in_deezer_playlists` | 47.5 | 36.0 | 648 | 305 |
| `in_deezer_charts` | 0.0 | 0.0 | 648 | 305 |
| `in_shazam_charts` | 2.0 | 6.0 | 614 | 289 |

- In these descriptive medians, flagged songs have lower median streams, lower Spotify-chart and Apple-chart medians, and lower Shazam-chart medians, while having higher Spotify-playlist and Deezer-playlist medians. Apple-playlist medians and Deezer-chart medians are equal.
- No p-values, confidence intervals, effect sizes, or significance tests are reported for these comparisons. They are descriptive median comparisons only.
- `streams` has 1 parse failure, so the stream comparison covers 952 songs rather than 953: 648 flagged and 304 rest.
- `in_shazam_charts` has 50 missing values, so its comparison covers 903 songs: 614 flagged and 289 rest.

## Data quality and key/mode handling

- `flagged_without_usable_audio`: 0; `n_songs_excluded_missing_audio`: 0.
- `flagged_key_missing`: 60 of 648 flagged songs; `flagged_mode_missing`: 0.
- Dataset-level `key` missingness: 95 of 953; `mode` missingness: 0.
- `key` and `mode` are categorical and were excluded from the numeric scoring matrix. Their missingness was recorded as `key_missing` / `mode_missing` flags rather than used in scoring.
- `implausible_percent_counts` are 0 for `danceability_%`, `valence_%`, `energy_%`, `acousticness_%`, `instrumentalness_%`, `liveness_%`, and `speechiness_%`; `any_implausible` is `false`. The finding does not report an equivalent implausibility check for `bpm`.
- Some track and artist strings show apparent encoding corruption, such as `Cartï¿½ï¿½o B`, `Vai Lï¿½ï¿½ Em Casa `, and `Marï¿½ï¿½lia Mendonï¿½ï¿½a`. These are not classified as anomaly drivers or data-quality findings in the supplied analysis, but they are visible text-field quality issues outside the audio-value checks.

## Limitations and caveats

- The scorer uses independent per-feature robust z-scores, not a full covariance-aware Mahalanobis distance; correlated-feature structure is not modeled.
- The fixed `3.5` cutoff produces 648 flagged songs, about 68% of the scored dataset. The finding does not report sensitivity to alternative thresholds or a smaller “most atypical” cutoff.
- `key` and `mode` were not used in scoring; missingness was recorded but not imputed or incorporated.
- Rows with any missing numeric audio features would be excluded rather than imputed; in this run, 0 rows were excluded.
- Implausibility checks cover percentage audio fields only; `bpm` plausibility is not reported.
- Parsing summaries are supplied only for `streams`, `in_deezer_playlists`, and `in_shazam_charts`; parse status for the other platform fields is not reported.
- Platform/stream comparisons are median summaries without statistical testing.
- The per-song “distinct musical profile” labels are rule-based/templated and are not independently validated in the finding.

## Coverage against the task

- Detection of atypical audio-feature profiles: covered for 953 songs using eight numeric audio features and a reported anomaly score.
- Listing the most atypical songs: partially covered by a capped top-25 list, not an exhaustive ranked list of all 648 flagged songs.
- Characterizing distinguishing audio features: covered through per-song driver summaries with robust z-scores.
- Comparing platform/stream metrics: covered as descriptive medians, with counts and parsing caveats.
- Checking missing or implausible audio values: covered for missing usable audio, key/mode missingness, and percentage-field implausibility; `bpm` implausibility is not assessed.
- Summarizing whether anomalies are distinct musical profiles or data-quality issues: the finding labels all supplied per-song conclusions as `distinct_musical_profile` and reports no implausible percentage values or missing usable audio among flagged songs.

## Detailed evidence

The finding supplies two separate evidence artifacts. Their contents were not inspected.

| Artifact ID | Path | Format | Record count | Purpose |
|---|---|---|---:|---|
| `R6_T3_E01` | `output/runs/spotify_plan_01/evidence/R6_T3/audio_anomaly_scores.csv` | CSV | 953 | Complete per-song multivariate audio anomaly score and flag table covering all songs with usable audio features, with key/mode missingness flags. |
| `R6_T3_E02` | `output/runs/spotify_plan_01/evidence/R6_T3/flagged_song_audio_platform_comparison.csv` | CSV | 5,184 | Comparison of flagged atypical songs against the rest of the dataset on audio features, parsed streams, and platform playlist/chart metrics. |

`R6_T3_E01` columns: `track_name`, `artist`, `anomaly_score`, `anomaly_flag`, `key_missing`, `mode_missing`, `audio_features_used`.

`R6_T3_E02` columns: `track_name`, `artist`, `audio_feature`, `flagged_value`, `rest_median`, `rest_iqr`, `streams`, `spotify_playlists`, `apple_playlists`, `deezer_charts`, `shazam_charts`.
