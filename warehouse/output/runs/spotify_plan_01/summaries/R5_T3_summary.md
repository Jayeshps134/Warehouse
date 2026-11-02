# T3 — Artist-Level Success and Style Archetypes (Finding Summary)

## Task Context

**Task ID:** T3 · **Responsibility:** R5 · **Run:** `spotify_plan_01` · **Reported status:** `completed`

Intended question: after aggregating songs by the full `artist(s)_name` string, what artist archetypes emerge from unsupervised clustering of artist-level output/platform/audio features (excluding streams), and how do those archetypes differ in output volume, streaming, platform presence, and musical attributes? Streams were to be excluded from cluster construction and used only for post-cluster characterization. No expected deliverables or acceptance criteria were supplied in the task context, so completion of deliverables cannot be verified against a stated list; the finding itself reports three evidence files and eight passed checks.

## Work Completed (as reported)

- Grouped 953 songs by full `artist(s)_name` string; multi-artist strings were explicitly **not** split. Result: **645 artist groups** from **645 unique artist strings**; `artist(s)_name` missingness **0.0%**.
- Built a 14-feature clustering matrix per group: `song_count`, and means of `in_spotify_playlists`, `in_spotify_charts`, `in_apple_playlists`, `in_apple_charts`, `in_deezer_charts`, `bpm`, `danceability_pct`, `valence_pct`, `energy_pct`, `acousticness_pct`, `instrumentalness_pct`, `liveness_pct`, `speechiness_pct`.
- Standardized with StandardScaler (zero mean, unit variance); KMeans with `n_init=10`, `random_state=42`; k chosen by highest silhouette score over candidate k = 2–10 (bounded by number of groups).
- `streams` explicitly excluded from cluster construction; used only for post-cluster characterization (stated explicitly in the method).
- Note: `in_deezer_playlists` and `in_shazam_charts` appear in neither the clustering feature list nor the characterization medians; `streams` was supplied as `str` per profile evidence, and the finding does not document a type conversion for it.

## Key Findings

**Selected model:** k = 2, silhouette = **0.22200932206690957**. Two archetypes, sizes summing to all 645 groups (132 + 513).

| Attribute (archetype-level) | Archetype 0 | Archetype 1 |
|---|---|---|
| Size (artist groups) | 132 | 513 |
| Representative artists (as listed) | Ed Sheeran; Eminem; Adele; Arctic Monkeys; Imagine Dragons | Taylor Swift; The Weeknd; Bad Bunny; SZA; Harry Styles |
| `song_count` median / mean | 1.0 / 1.3561 | 1.0 / 1.5088 |
| `streams` median / mean | 990,061,030.5 / 1,054,772,851.02 | 238,965,574.0 / 341,471,292.15 |
| `in_spotify_playlists` median | 8,723.0 | 1,561.0 |
| `in_spotify_charts` median | 27.25 | 2.0 |
| `in_apple_playlists` median | 138.0 | 27.0 |
| `in_apple_charts` median | 108.0 | 22.0 |
| `in_deezer_charts` median | 6.0 | 0.0 |
| `bpm` median | 120.5 | 120.0 |
| `danceability_pct` median | 70.0 | 70.0 |
| `valence_pct` median | 54.0 | 53.0 |
| `energy_pct` median | 66.0 | 67.0 |
| `acousticness_pct` median | 19.0 | 18.0 |
| `instrumentalness_pct` median | 0.0 | 0.0 |
| `liveness_pct` median | 11.5 | 13.0 |
| `speechiness_pct` median | 5.0 | 6.0 |

**Reported interpretation implied by the separation (derived from the values above, not stated as a named label in the finding):**

- The dominant axis of separation is **platform presence and streaming**, not sound. Archetype 0 (132 groups, ~20.5% of groups) has roughly 5.6× the median Spotify playlist count (8,723 vs 1,561), ~13.6× the median Spotify chart count (27.25 vs 2.0), ~5.1× Apple playlists (138 vs 27), ~4.9× Apple charts (108 vs 22), and 6 vs 0 median Deezer chart entries of archetype 1. Median streams are ~4.1× higher (990.1M vs 239.0M); mean streams ~3.1× higher (1,054.8M vs 341.5M).
- **Audio-feature profiles are nearly indistinguishable between archetypes**, with medians differing by ≤1.5 percentage points on every attribute (largest gaps: liveness 11.5 vs 13.0, valence 54 vs 53, energy 66 vs 67, speechiness 5 vs 6, bpm 120.5 vs 120.0; acousticness 19 vs 18; instrumentalness 0.0 in both).
- **Output volume does not track success in the expected direction.** Archetype 1 has slightly higher mean song count (1.5088 vs 1.3561) and holds the most prolific artists from the profile evidence (Taylor Swift 34 songs, The Weeknd 22, Bad Bunny 19, SZA 19, Harry Styles 17 — all listed as archetype 1 representatives), yet has markedly lower median/mean streams and platform medians. Conversely, archetype 0's representatives (Ed Sheeran, Eminem, Adele, Arctic Monkeys, Imagine Dragons) have higher per-group streaming and platform footprint.
- Median `song_count` is 1.0 in **both** archetypes, so `song_count` separates groups only weakly at the median; the finding gives no distribution beyond mean/median.

## Validation Checks (all reported as passed)

| Check | Reported detail |
|---|---|
| `total_songs_953` | `total_songs=953` |
| `artist_groups_formed` | `n_artist_groups=645`, `n_unique_artists=645` |
| `archetype_sizes_sum_to_groups` | sum = 645, groups = 645 |
| `selected_k_in_range` | `selected_k=2` |
| `e01_written` | `.../R5_T3/artist_archetype_characterization.csv` |
| `e02_written` | `.../R5_T3/silhouette_scores.csv` |
| `e03_written` | `.../R5_T3/artist_group_assignments.csv` |
| `e03_row_count_matches_groups` | `e03_rows=645`, `groups=645` |

## Model-Selection Evidence

Silhouette scores by k (all nine candidates reported): k=2 **0.22201** (selected), k=3 0.15107, k=4 0.15811, k=5 0.16434, k=6 0.14276, k=7 0.14370, k=8 0.14858, k=9 0.13466, k=10 0.13671. k=2 is the global maximum per the stated selection rule, but the absolute separation is modest (0.222); silhouette drops ~0.06 to the next best (k=5, 0.164) and the score curve is non-monotonic thereafter. The finding reports no interpretation of cluster quality and lists `limitations: []`.

## Limitations and Caveats

- `limitations` and `errors` are both reported as **empty arrays** in the finding; no limitations were self-declared.
- Archetype-level **means** for platform indicators and audio features are **not reported** in this finding (only medians), although the clustering inputs are named as `*_mean` group-level features — group-level means exist but are not surfaced in the compact finding.
- Archetypes are identified only by numeric IDs `0` and `1`; the finding assigns no descriptive names/labels.
- No cluster-level song totals (only group counts), no share-of-streams or share-of-songs figures, and no per-artist assignments are included in the compact finding (assignments are in the separate `R5_T3_E03` file, not inspected).
- Because multi-artist strings are kept whole, an artist appearing only in collaborations is a distinct group; the finding does not quantify how many of the 645 groups are multi-artist.
- Statistical evidence is limited to silhouette scores; no cluster stability checks, alternative-k comparisons beyond silhouette, or feature-importance/centroid tables are reported.

## Detailed Evidence (referenced files — not opened or inspected)

| Artifact ID | Path | Reported status |
|---|---|---|
| `R5_T3_E01` | `output/runs/spotify_plan_01/evidence/R5_T3/artist_archetype_characterization.csv` | Written (check `e01_written` passed) |
| `R5_T3_E02` | `output/runs/spotify_plan_01/evidence/R5_T3/silhouette_scores.csv` | Written (check `e02_written` passed) |
| `R5_T3_E03` | `output/runs/spotify_plan_01/evidence/R5_T3/artist_group_assignments.csv` | Written; 645 rows matching 645 groups |

The finding supplies no column lists, formats, record counts beyond E03's 645 rows, or descriptions for these artifacts. Their contents remain on disk and were **not** inspected; the characterization values above come from the compact finding JSON.

## Outstanding Issues for Downstream Use

- Expected deliverables and acceptance criteria were **not supplied**, so mapping of these outputs to a formal deliverable set cannot be confirmed here.
- Archetype naming/interpretation ("high platform reach, lower output" vs "high output, lower reach") is an inference from the reported values, not a labelled conclusion in the finding; downstream synthesis should treat the two archetypes' *semantic* labels as unassigned.
- The absence of audio-feature differences between archetypes means any downstream narrative about "style archetypes" is **not supported** by this finding as reported — the separation is a reach/streaming split.
