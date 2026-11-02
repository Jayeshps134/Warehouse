# T1 — Song-level extreme outliers in streaming and platform metrics (R6)

## Task context

Intended work: parse the numeric-like string columns (`streams`, `in_deezer_playlists`, `in_shazam_charts`) with missing/unparseable flags, compute robust outlier flags (IQR and/or modified z-score) for `streams` and the seven platform playlist/chart metrics, report which songs are extreme (track, artist, release year, metric values, direction), test whether those flags coincide with missingness, parsing failures, or release-year extremes, and judge whether the extremes look like exceptional performance or data-quality/measurement artifacts. No expected deliverables or acceptance criteria were supplied in the task context, so completion against them cannot be certified here.

## Execution summary

- Status: `completed`; responsibility `R6`, run `spotify_plan_01`; `errors: []`.
- Dataset: `data/raw/spotify-songs-2023.csv`, 953 rows × 48 columns.
- Metrics analysed (8): `streams`, `in_spotify_playlists`, `in_spotify_charts`, `in_apple_playlists`, `in_apple_charts`, `in_deezer_playlists`, `in_deezer_charts`, `in_shazam_charts`.

## Method as reported

- Three string-stored fields were parsed to numeric with separate `is_missing` and `is_parse_failure` indicators.
- Two univariate robust rules per metric: IQR-based flag and modified z-score flag; the "combined" count equals the larger of the two for every metric, consistent with a union (OR) rule (derived observation).
- IQR multiplier, modified z-score cutoff, and MAD details beyond the fallback below are **not reported**, so flag thresholds are not fully reproducible from the finding.
- Release-year "extreme" definition (given in limitations): `released_year <= 1950` or `>= 2020`, **or** in the bottom/top 1% of the `released_year` distribution.

## Parsing results (denominator 953 rows for all three fields)

| Field | Missing | Parse failures |
|---|---|---|
| `streams` | 0 | 1 |
| `in_deezer_playlists` | 0 | 0 |
| `in_shazam_charts` | 50 (5.25%) | 0 |

All other six platform metrics were used as already numeric; no parsing statistics were reported for them. The single `streams` parse failure is not identified by track name anywhere in the finding.

## Flag counts and plausibility, by metric

Percentages use 953 as denominator for every metric (including `in_shazam_charts`, whose 50 missing values cannot receive a flag). All flagged records are high-direction; no low-direction flag was produced for any metric; no flagged record is missing or a parse failure.

| Metric | IQR flags | IQR % | Mod-z flags | Mod-z % | Combined flags | Combined % | High | Low | Flagged missing | Flagged parse fail | Flagged release-year extreme | Verdict |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `streams` | 74 | 7.76 | 102 | 10.70 | 102 | 10.70 | 102 | 0 | 0 | 0 | 23 | exceptional_performance |
| `in_spotify_playlists` | 109 | 11.44 | 128 | 13.43 | 128 | 13.43 | 128 | 0 | 0 | 0 | 27 | exceptional_performance |
| `in_spotify_charts` | 78 | 8.18 | 216 | 22.67 | 216 | 22.67 | 216 | 0 | 0 | 0 | 160 | exceptional_performance |
| `in_apple_playlists` | 78 | 8.18 | 100 | 10.49 | 100 | 10.49 | 100 | 0 | 0 | 0 | 44 | exceptional_performance |
| `in_apple_charts` | 9 | 0.94 | 5 | 0.52 | 9 | 0.94 | 9 | 0 | 0 | 0 | 8 | exceptional_performance |
| `in_deezer_playlists` | 154 | 16.16 | 204 | 21.41 | 204 | 21.41 | 204 | 0 | 0 | 0 | 61 | exceptional_performance |
| `in_deezer_charts` | 143 | 15.01 | 61 | 6.40 | 143 | 15.01 | 143 | 0 | 0 | 0 | 122 | exceptional_performance |
| `in_shazam_charts` | 139 | 14.59 | 330 | 34.63 | 330 | 34.63 | 330 | 0 | 0 | 0 | 248 | exceptional_performance |

Non-flagged group sizes (from the 16-row coincidence cross-tab): 851 (`streams`), 825 (`in_spotify_playlists`), 737 (`in_spotify_charts`), 853 (`in_apple_playlists`), 944 (`in_apple_charts`), 749 (`in_deezer_playlists`), 810 (`in_deezer_charts`), 623 (`in_shazam_charts`). Within those non-flagged groups the only non-zero quality counts are `streams` parse failures = 1 and `in_shazam_charts` missing = 50 — i.e., all missing/unparseable records fall outside every outlier set. Note the `share` field in the cross-tab is each group's share of all 953 rows (e.g. 102/953 = 0.1070 for flagged `streams`), not a within-group rate.

## Extreme songs

- `extreme_songs_total` = 515 songs flagged on at least one metric; 308 flagged on more than one metric; the finding lists the top 25 (`extreme_songs_cap` = 25), all high-direction, ordered by number of flagged metrics (8 down to 5).
- Top of the ranking: "Flowers" (Miley Cyrus, 2023) is extreme on **all 8** metrics; "Believer", "Cold Heart - PNAU Remix", "Counting Stars" and "Dakiti" are extreme on 7 of 8 (the only gap for each is a metric value not listed, see caveat).
- Release years of the 25 listed songs span 1975–2023; several pre-2010 catalogue titles appear (Bohemian Rhapsody 1975, Every Breath You Take 1983, Lose Yourself 2002, Viva La Vida 2008).

Metric values for the 25 listed songs (all directions "high"; `—` = metric not listed for that song):

| Track | Artist | Year | n flags | streams | spotify_pl | spotify_ch | apple_pl | apple_ch | deezer_pl | deezer_ch | shazam_ch |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Flowers | Miley Cyrus | 2023 | 8 | 1316855716 | 12211 | 115 | 300 | 215 | 745 | 58 | 1021 |
| Believer | Imagine Dragons | 2017 | 7 | 2594040133 | 18986 | 23 | 250 | — | 2969 | 10 | 31 |
| Cold Heart - PNAU Remix | Dua Lipa, Elton John, Pnau | 2017 | 7 | 1605224506 | 21097 | 52 | 384 | — | 1034 | 37 | 312 |
| Counting Stars | OneRepublic | 2013 | 7 | 2011464183 | 29215 | 43 | 179 | — | 3394 | 11 | 153 |
| Dakiti | Bad Bunny, Jhay Cortez | 2020 | 7 | 1763363713 | 11215 | 21 | 189 | — | 525 | 9 | 25 |
| Another Love | Tom Odell | 2012 | 6 | 1813673666 | 18371 | 83 | 250 | — | 3394 | 19 | — |
| As It Was | Harry Styles | 2022 | 6 | 2513188493 | 23575 | 130 | 403 | — | 863 | 46 | — |
| Blinding Lights | The Weeknd | 2019 | 6 | 3703895074 | 43899 | 69 | 672 | — | 3421 | 20 | — |
| Bohemian Rhapsody - Remastered 2011 | Queen | 1975 | 6 | 2197010679 | 40112 | — | 321 | — | 5691 | 8 | 17 |
| Every Breath You Take - Remastered 2003 | The Police | 1983 | 6 | 1593270737 | 22439 | 19 | 211 | — | 929 | — | 129 |
| Heat Waves | Glass Animals | 2020 | 6 | 2557975762 | 22543 | 63 | 386 | — | 707 | 28 | — |
| I'm Good (Blue) | Bebe Rexha, David Guetta | 2022 | 6 | — | 12482 | 80 | 291 | — | 537 | 45 | 727 |
| Lose Yourself - Soundtrack Version | Eminem | 2002 | 6 | 1829992958 | 32502 | 21 | 247 | — | 5567 | — | 51 |
| One Dance | Drake, WizKid, Kyla | 2016 | 6 | 2713922350 | 43257 | 24 | 433 | — | 3631 | — | 26 |
| STAY (with Justin Bieber) | Justin Bieber, The Kid Laroi | 2021 | 6 | 2665343922 | 17050 | 36 | 492 | — | 798 | 31 | — |
| Shallow | Lady Gaga, Bradley Cooper | 2018 | 6 | 2159346687 | 16636 | — | 368 | — | 2854 | 6 | 121 |
| Something Just Like This | The Chainsmokers, Coldplay | 2017 | 6 | 2204080728 | 23375 | 21 | 336 | — | 2692 | — | 30 |
| Starboy | The Weeknd, Daft Punk | 2016 | 6 | 2565529693 | 29536 | 79 | 281 | — | 2445 | — | 140 |
| Sunflower - Spider-Man: Into the Spider-Verse | Post Malone, Swae Lee | 2018 | 6 | 2808096550 | 24094 | 78 | 372 | — | 843 | — | 69 |
| Viva La Vida | Coldplay | 2008 | 6 | 1592909789 | 33898 | 62 | 233 | — | 4095 | 9 | — |
| Wake Me Up - Radio Edit | Avicii | 2013 | 6 | 1970673297 | 50887 | 34 | 315 | — | 6284 | — | 46 |
| Watermelon Sugar | Harry Styles | 2019 | 6 | 2322580122 | 21915 | 34 | 437 | — | 1212 | 12 | — |
| Where Are You Now | Lost Frequencies, Calum Scott | 2021 | 6 | — | 10565 | 44 | 238 | — | 557 | 17 | 58 |
| lovely - Bonus Track | Billie Eilish, Khalid | 2017 | 6 | 2355719893 | 15032 | 30 | 221 | — | 1078 | — | 136 |
| All of Me | John Legend | 2013 | 5 | 2086124197 | 27221 | — | 308 | — | 4534 | — | 77 |

Notable individual values: `Blinding Lights` has the highest `streams` in the list (3,703,895,074) and the `in_apple_playlists` value 672, equal to the dataset maximum for that metric stated in the profile context; `Flowers` has `in_deezer_charts` = 58, equal to that metric's stated maximum; `Wake Me Up - Radio Edit` has the highest `in_spotify_playlists` in the list (50,887) and `in_deezer_playlists` (6,284).

## Conclusion reported by the analysis (interpretation, not proof)

`overall_conclusion`: "Outliers are predominantly high-direction and several songs are extreme on multiple metrics, consistent with exceptional performance rather than data-quality artifacts." Every metric received the verdict `exceptional_performance`, based on the checks that flagged records contain zero missing values, zero parse failures, and only partial overlap with release-year extremes.

## Exceptions, anomalies, and caveats affecting interpretation

- **Internal inconsistency:** `flag_counts.n_songs` = 943, while the dataset `n_rows` and every per-metric `n` are 953. The finding does not explain the 10-row difference; it is preserved here as reported.
- **Unlisted metric values for some songs:** `I'm Good (Blue)` and `Where Are You Now` have no `streams` value or direction listed; `Bohemian Rhapsody`, `Shallow`, `All of Me` have no `in_spotify_charts`; `All of Me` and several others have no `in_deezer_charts`; most post-2016 pop titles have no `in_apple_charts`. The finding does not state whether an unlisted metric was merely unflagged or had no usable value, so the streams parse failure (n = 1, recorded in the non-flagged group) cannot be tied to a named song from the supplied finding.
- **Missingness is confined to one metric:** all 50 `in_shazam_charts` missing values are in the non-flagged group; missing values cannot be flagged, so the 34.63% shazam flag rate is effectively computed over 903 usable values while the denominator remains 953.
- **Flag rates are not comparable across platforms:** combined flag rates range from 0.94% (`in_apple_charts`) to 34.63% (`in_shazam_charts`), with `in_spotify_charts` 22.67% and `in_deezer_playlists` 21.41%. This spread is a property of the rules and the heavy-tailed distributions, and means "extreme" is not on a common footing across platforms — relevant to the measurement-consistency half of the task question, which the finding does not otherwise test (e.g. no cross-platform correlation or rank-consistency analysis is reported).
- **The method agreement varies by metric:** modified z flags exceed IQR flags for `streams`, `in_spotify_playlists`, `in_spotify_charts`, `in_deezer_playlists`, and greatly for `in_shazam_charts` (330 vs 139); the reverse holds for `in_apple_charts` (5 vs 9) and `in_deezer_charts` (61 vs 143).
- **Release-year check has limited discriminating power (derived from the cross-tab):** the two consistency checks per metric always sum to 743 of 953 records classified as release-year extreme (~78%), so the rule labels most of the dataset "extreme". Within-group rates do differ — e.g. flagged `streams` records 23/102 (≈22.5%) vs non-flagged 720/851 (≈84.6%); flagged `in_shazam_charts` 248/330 (≈75.2%) vs non-flagged 495/623 (≈79.5%). The finding does not interpret these differences.
- **No low-direction flags anywhere:** the finding does not test whether the lower IQR fence sits at or below the metric minimum; several metrics have a stated minimum of 0 (`in_spotify_charts`, `in_apple_playlists`, `in_apple_charts`, `in_deezer_charts`), which could make low-side flags structurally impossible (unverified hypothesis, not stated in the finding).
- **Metadata not validated:** the finding reports `released_year` as recorded and does not check its accuracy against any external source.
- Only 25 of 515 flagged songs appear in the compact finding; the full per-song set exists only in the evidence artifacts below (not inspected here).

## Stated limitations

- IQR and modified z-score are univariate and sensitive to skew and heavy tails; they do not capture multivariate anomalies.
- Modified z-score uses a mean-absolute-deviation fallback when MAD == 0.
- Release-year extreme rule: `year <= 1950` or `>= 2020`, or in the bottom/top 1% of the `released_year` distribution.

## Detailed evidence (separate files; contents not inspected)

- `R6_T1_E01` — `output/runs/spotify_plan_01/evidence/R6_T1/song_outlier_flags.csv` (CSV, 7,624 records): complete per-song outlier flag table covering all songs and all eight platform metrics in long format. Columns: `track_name`, `artist`, `released_year`, `metric`, `parsed_value`, `is_missing`, `is_parse_failure`, `iqr_flag`, `modified_z_flag`, `outlier_direction`. Purpose: supports song-level outlier detection and coincidence checks.
- `R6_T1_E02` — `output/runs/spotify_plan_01/evidence/R6_T1/outlier_quality_coincidence.csv` (CSV, 16 records): cross-tabulation of outlier flags against missingness, parsing failures, and release-year extremes per metric. Columns: `metric`, `outlier_flag`, `missing_count`, `parse_failure_count`, `release_year_extreme_count`, `total_count`, `share`. Purpose: supports the exceptional-performance vs data-quality/measurement-artifact conclusion.

## Outstanding issues for downstream planning

- No expected deliverables or acceptance criteria were provided, so nothing can be marked as formally satisfied.
- Unresolved: the 943 vs 953 row discrepancy; which record carries the single `streams` parse failure; whether unlisted metric values for specific songs indicate non-flagging or absent data; the exact IQR and modified z-score thresholds.
- The measurement-consistency half of the task question (inconsistent platform measurement) is only partially addressed — via missingness/parse-failure coincidence — and is not tested with cross-platform consistency diagnostics.
