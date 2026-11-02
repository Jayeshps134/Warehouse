# T4 — Scale Comparability and Reliability of Platform vs. Audio-Feature Variables

**Task:** T4 · **Responsibility:** R1 · **Run:** `spotify_plan_01` · **Reported status:** `completed`

## Task Context

The task asked for a descriptive (not relationship-analytic) profile of platform playlist/chart/streaming metrics and audio-feature variables — scale, central tendency, dispersion, zero frequency, and extremes — to judge whether the two families are on comparable/reliable scales, whether direct comparison, aggregation, or cross-platform modeling is appropriate, and which variables need normalization or robust handling. No expected deliverables or acceptance criteria were supplied in the task context.

## Work Completed

The finding reports per-variable distribution statistics (count, mean, median, std, min, max, zero count, skew) for 8 platform metrics and 8 audio features, plus an automated diagnostic layer applying fixed thresholds, a definition-consistency check per variable, an explicit comparability judgement, a normalization recommendation, and a verification of the task's prior profile evidence.

**Diagnostic thresholds used (as supplied by the finding):** skew `|x| > 1.0`; floor effect if `zero_fraction ≥ 0.25` **or** `median ≤ 5% of max`; ceiling effect if ceiling ratio `≥ 0.95`.

## Key Findings

**1. Platform metrics are unbounded counts on hugely different scales and are not directly comparable or aggregatable.** All 8 platform metrics exceed the skew threshold (range 1.035–4.212), and the family spans from `in_deezer_charts` (max 58) to `streams` (max 3,703,895,074 — reported `platform_combined_span` = 3,703,895,074). The finding's conclusion is that they "span orders of magnitude" and require normalization (log/rank transforms, robust scaling).

**2. Five platform metrics show floor effects**, concentrated in chart-appearance counts: `in_deezer_charts` (58.6% zeros), `in_spotify_charts` (42.5%), `in_shazam_charts` (38.4%), plus median-based floor flags for `in_spotify_playlists` (median 2224 vs max 52898) and `in_deezer_playlists` (median 36.5 vs max 974).

**3. Audio features are bounded percentages (0–100) plus `bpm`, on units incompatible with platform counts.** Six of eight audio variables are within the skew threshold; three are strongly right-skewed — `instrumentalness_%` (7.124), `liveness_%` (2.104), `speechiness_%` (1.935) — and `instrumentalness_%` also shows a severe floor (90.9% zeros, median 0). `acousticness_%` sits just under the threshold (0.952).

**4. Ceiling flags were raised for five percentage features** (`danceability_%`, `valence_%`, `energy_%`, `acousticness_%`, `liveness_%`) but — as recorded — on the basis "max near upper bound 100", not on a measured proportion-at-ceiling statistic.

**5. Definition consistency:** all 16 variables were flagged consistent with definitions (`definition_consistency_flag = true` for every variable), and no discrepancies or limitions-related errors were reported (`discrepancies: []`, `limitations: []`, `errors: []`).

**6. Verdict fields (interpretation by the finding, not raw observation):** `direct_comparison_appropriate = false`, `direct_aggregation_appropriate = false`, `direct_modeling_appropriate = false`, `normalization_needed = true`, `robust_handling_needed = true`.

## Supporting Evidence — Platform Metrics

Values rounded for display (2 dp; skew 3 dp); exact values as supplied are carried in the detailed artifact.

| Variable | n | Mean | Median | Std | Min | Max | Zeros n (%) | Skew |
|---|---|---|---|---|---|---|---|---|
| `in_spotify_playlists` | 953 | 5200.12 | 2224.0 | 7897.61 | 31 | 52898 | 0 (0.0%) | 2.929 |
| `in_spotify_charts` | 953 | 12.01 | 3.0 | 19.58 | 0 | 147 | 405 (42.5%) | 2.580 |
| `in_apple_playlists` | 953 | 67.81 | 34.0 | 86.44 | 0 | 672 | 23 (2.4%) | 2.474 |
| `in_apple_charts` | 953 | 51.91 | 38.0 | 50.63 | 0 | 275 | 100 (10.5%) | 1.035 |
| `in_deezer_playlists` | 874 | 109.74 | 36.5 | 178.81 | 0 | 974 | 24 (2.7%) | 2.620 |
| `in_deezer_charts` | 953 | 2.67 | 0.0 | 6.04 | 0 | 58 | 558 (58.6%) | 3.766 |
| `in_shazam_charts` | 896 | 51.18 | 2.0 | 126.49 | 0 | 953 | 344 (38.4%) | 4.212 |
| `streams` | 952 | 514,137,424.94 | 290,530,915.0 | 566,856,949.04 | 2,762 | 3,703,895,074 | 0 (0.0%) | 2.001 |

## Supporting Evidence — Audio Features

| Variable | n | Mean | Median | Std | Min | Max | Zeros n (%) | Skew |
|---|---|---|---|---|---|---|---|---|
| `danceability_%` | 953 | 66.97 | 69.0 | 14.63 | 23 | 96 | 0 (0.0%) | −0.436 |
| `valence_%` | 953 | 51.43 | 51.0 | 23.48 | 4 | 97 | 0 (0.0%) | 0.008 |
| `energy_%` | 953 | 64.28 | 66.0 | 16.55 | 9 | 97 | 0 (0.0%) | −0.446 |
| `acousticness_%` | 953 | 27.06 | 18.0 | 26.00 | 0 | 97 | 60 (6.3%) | 0.952 |
| `instrumentalness_%` | 953 | 1.58 | 0.0 | 8.41 | 0 | 91 | 866 (90.9%) | 7.124 |
| `liveness_%` | 953 | 18.21 | 12.0 | 13.71 | 3 | 97 | 0 (0.0%) | 2.104 |
| `speechiness_%` | 953 | 10.13 | 6.0 | 9.91 | 2 | 64 | 0 (0.0%) | 1.935 |
| `bpm` | 953 | 122.54 | 121.0 | 28.06 | 65 | 206 | 0 (0.0%) | 0.413 |

## Diagnostic Flags (as reported)

| Variable | Skew > \|1\| | Floor effect | Ceiling effect | Definition-consistent |
|---|---|---|---|---|
| `in_spotify_playlists` | yes (2.929) | yes — median 2224 ≤ 5% of max 52898 | no | yes |
| `in_spotify_charts` | yes (2.580) | yes — 405/953 (42.5%) zeros; median 3 ≤ 5% of max 147 | no | yes |
| `in_apple_playlists` | yes (2.474) | no — 23/953 (2.4%) zeros; median 34 vs max 672 | no | yes |
| `in_apple_charts` | yes (1.035) | no — 100/953 (10.5%) zeros; median 38 vs max 275 | no | yes |
| `in_deezer_playlists` | yes (2.620) | yes — median 36.5 ≤ 5% of max 974 | no | yes |
| `in_deezer_charts` | yes (3.766) | yes — 558/953 (58.6%) zeros; median 0 ≤ 5% of max 58 | no | yes |
| `in_shazam_charts` | yes (4.212) | yes — 344/896 (38.4%) zeros; median 2 ≤ 5% of max 953 | no | yes |
| `streams` | yes (2.001) | no — 0/952 (0.0%) zeros; median 290,530,915 vs max 3,703,895,074 | no | yes |
| `danceability_%` | no (−0.436) | no | yes — max 96 "near upper bound 100" | yes (0–100) |
| `valence_%` | no (0.008) | no | yes — max 97 | yes (0–100) |
| `energy_%` | no (−0.446) | no | yes — max 97 | yes (0–100) |
| `acousticness_%` | no (0.952) | no — 60/953 (6.3%) zeros | yes — max 97 | yes (0–100) |
| `instrumentalness_%` | yes (7.124) | yes — 866/953 (90.9%) zeros; median 0 ≤ 5% of max 91 | no | yes (0–100) |
| `liveness_%` | yes (2.104) | no — 0 zeros; median 12 vs max 97 | yes — max 97 | yes (0–100) |
| `speechiness_%` | yes (1.935) | no — 0 zeros; median 6 vs max 64 | no — max 64 | yes (0–100) |
| `bpm` | no (0.413) | no | no | yes (within plausible 40–250; observed 65–206) |

The finding's `flagged_variables` list (15 entries) contains every platform metric plus `danceability_%`, `valence_%`, `energy_%`, `acousticness_%`, `instrumentalness_%`, `liveness_%`, `speechiness_%`; `bpm` is the only variable not listed. Note that this list is broader than "skew/floor flags" — it also captures ceiling flags for the four non-skewed percentage features.

## Important Relationships and Exceptions

- **Skew is near-universal among count metrics but not among percentages.** 8/8 platform metrics exceed the skew threshold, versus 3/8 audio features; all three skewed audio features are bounded at 0 and pile up at the low end.
- **Mean ≫ median for every platform metric** (e.g. `in_shazam_charts` mean 51.18 vs median 2.0; `in_deezer_charts` mean 2.67 vs median 0.0), consistent with the reported positive skew.
- **Exceptions to the floor pattern:** `in_apple_playlists` and `in_apple_charts` are skewed but *not* floor-flagged (low zero fractions, medians well above 5% of max); `streams` is skewed without any zeros and a median ~7.9% of its max.
- **`in_spotify_playlists` is floor-flagged despite having zero zeros** — the flag comes purely from the median-to-max ratio rule (2224 vs 52898).
- **Denominators differ by variable** because of parse failures (below), so counts are not interchangeable across columns: 953 (most), 952 (`streams`), 896 (`in_shazam_charts`), 874 (`in_deezer_playlists`).
- **Negative skew** appears only in `danceability_%` (−0.436) and `energy_%` (−0.446), both mild.

## Data-Quality / Parsing Caveats

Parse failures (non-numeric or unparseable values, as reported): `in_deezer_playlists` 79, `in_shazam_charts` 7, `streams` 1; zero parse failures for all other platform metrics and for all 8 audio features. The largest loss is `in_deezer_playlists` (79 records, denominator reduced to 874). The finding's `limitations` array is empty, so the effect of these exclusions on distributions was **not assessed** in the finding itself.

## Limitations and Caveats

- **Ceiling flags are heuristic, not measured.** The stated `ceiling_ratio_threshold = 0.95` implies a proportion-at-ceiling statistic, but the reported rationales for all five ceiling flags cite only "max near upper bound 100". No proportion of records at or near 100 is supplied, so the ceiling findings are weaker evidence than the skew and floor findings.
- **Definition-consistency checks are generic.** Each variable's check is a plausibility rule (non-negative counts; percentages within 0–100; `bpm` within a plausible 40–250 range), not a comparison against external or documented dataset definitions, which were not supplied in the finding.
- **No cross-platform relationship, correlation, or modeling analysis was performed or reported** — consistent with the task's instruction to avoid substantive relationship analysis.
- Floor/ceiling/skew judgments are the finding's own derived interpretations of the summary statistics; the underlying statistics are the observations.
- `limitations` and `errors` are reported as empty arrays, i.e. the finding declares no limitations; the caveats above are drawn from the reported methodology, not from a self-declared limitation.

## Recommendations Stated by the Finding (not verified here)

- Apply log/rank transforms or robust scaling to all platform count metrics: `in_spotify_playlists`, `in_spotify_charts`, `in_apple_playlists`, `in_apple_charts`, `in_deezer_playlists`, `in_deezer_charts`, `in_shazam_charts`, `streams`.
- Keep audio percentage features on the 0–100 scale and `bpm` as-is.
- Do not directly compare or aggregate across platforms without normalization; robust handling (log transforms, rank-based or robust scaling) is recommended before cross-platform aggregation or modeling.

## Verification of Prior Profile Evidence

All 25 supplied profile-evidence claims were re-checked against the observed statistics and **all 25 matched** (e.g. `in_spotify_playlists` mean 5200.12 / median 2224 / max 52898; `in_spotify_charts` median 3 / max 147; `in_apple_charts` min 0 / median 38 / max 275; `in_deezer_charts` median 0 / max 58; `danceability_%` 66.97 / 69 / 23 / 96; `acousticness_%` 27.06 / 18 / 0 / 97; `instrumentalness_%` 1.58 / 0 / 91; `bpm` 65 / 206 / 122.54 / 121). `discrepancies` is empty. Several additional profile claims (e.g. std for `in_spotify_playlists`, zero counts) were not part of the comparison list and are therefore verified only by the primary statistics, not by the profile cross-check.

## Detailed Evidence

Separate files referenced by the finding; contents were **not** inspected for this summary.

- `R1_T4_E01` — `output/runs/spotify_plan_01/evidence/R1_T4/variable_distribution_summary.csv` (CSV, 16 records; columns `variable`, `count`, `mean`, `median`, `std`, `min`, `max`, `zero_count`, `skew`). Purpose: complete per-variable distribution summary supporting the scale, skew, and floor-effect conclusions.
- `R1_T4_E02` — `output/runs/spotify_plan_01/evidence/R1_T4/distribution_plots.png` (PNG). Purpose: distribution histograms for platform and audio-feature variables, visual evidence for the skew, floor-effect, and comparability conclusions.

## Outstanding Issues

- Task asked to flag values "inconsistent with the documented variable definitions"; the finding reports zero inconsistencies, but the underlying documented definitions are not reproduced, so this criterion can only be taken as satisfied under the finding's own plausibility rules.
- The ceiling-effect conclusions lack a supporting proportion-at-ceiling statistic and rest on max proximity to 100.
- Impact of the 87 total parse-failed platform values (79 + 7 + 1) on the reported distributions is not discussed.
- No expected deliverables or acceptance criteria were supplied, so deliverable-level completeness cannot be assessed beyond the statistics, flags, comparability verdict, and recommendation actually reported.
