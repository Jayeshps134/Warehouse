# T2 — Release Timing and Artist Participation Patterns

**Run / responsibility:** `spotify_plan_01` / `R2` · **Finding status:** `completed` · **Rows analysed:** `953` · **Errors reported:** none (`errors: []`).

## Task Context

The task asked for a descriptive summary of the song sample covering: distributions of `released_year`, `released_month`, `released_day` and `artist_count` (counts, missingness, central tendency, spread, range); concentration across release periods and collaboration levels; the most frequent artists and the distribution of songs per artist; comparisons of artist-count groups by release timing where sample sizes permit; and explicit flagging of concentrated or sparse periods without inferential or causal claims. No expected deliverables or acceptance criteria were supplied in the task context, so they cannot be assessed here.

## Work Completed (as reported)

- Distribution summaries with count/missing/quartiles/mean/std for `released_year`, `released_month`, `released_day`, `artist_count`.
- Full year frequency table (50 distinct years, 1930–2023) and month frequency table (12 months).
- Artist-count value frequencies (1–8 artists).
- Artist-level frequency: 698 unique artists, top-10 list, and a songs-per-artist distribution.
- Artist-count-by-release-timing comparison over `146` groups (`year=` and `month=` periods), with a `small_n_threshold` of `5`; `85` groups flagged as insufficient sample.
- Three checks, all reported `passed`: year range observed (`min=1930.0, max=2023.0`), artist-count max (`8.0`), unique artist count (`698`).

## Release-Timing Distributions

| Field | count | missing | min | q1 | median | q3 | mean | max | std |
|---|---|---|---|---|---|---|---|---|---|
| `released_year` | 953 | 0 | 1930.0 | 2020.0 | 2022.0 | 2022.0 | 2018.238195 | 2023.0 | 11.116218 |
| `released_month` | 953 | 0 | 1.0 | 3.0 | 6.0 | 9.0 | 6.033578 | 12.0 | 3.566435 |
| `released_day` | 953 | 0 | 1.0 | 6.0 | 13.0 | 22.0 | 13.930745 | 31.0 | 9.201949 |
| `artist_count` | 953 | 0 | 1.0 | 1.0 | 1.0 | 2.0 | 1.556139 | 8.0 | 0.893044 |

Missingness is zero for every field reported, including `released_year`, `released_month`, `released_day`, `artist_count`, and `artist(s)_name` (`missing_value_totals` all `0`).

## Concentration and Sparse Periods

- **Year concentration:** `most_common_year` = 2022 with 402 of 953 songs; 2023 = 175; 2021 = 119. The reported share of songs released 2020 or later is `0.76915`.
- Year counts from 2011 onward: 2011 = 10, 2012 = 10, 2013 = 13, 2014 = 13, 2015 = 11, 2016 = 18, 2017 = 23, 2018 = 10, 2019 = 36, 2020 = 37, 2021 = 119, 2022 = 402, 2023 = 175.
- Every year at or before 2010 has at most 7 songs (highest: 2010 = 7, 2002 = 6, 1999 = 5, 1984/2000/2004 = 4).
- **Sparse years (`≤ 2` songs), 29 listed:** 1930, 1942, 1946, 1950, 1952, 1957, 1959, 1968, 1970, 1971, 1973, 1975, 1979, 1982, 1983, 1985, 1986, 1987, 1991, 1992, 1994, 1995, 1996, 1997, 1998, 2003, 2005, 2007, 2008.
- **Month:** `most_common_month` = January with 134 songs; full counts: Jan 134, Feb 61, Mar 86, Apr 66, May 128, Jun 86, Jul 62, Aug 46, Sep 56, Oct 73, Nov 80, Dec 75. January and May are the peak months; August (46) and September (56) are the lowest. Month counts sum to 953 (consistent with row count).
- **Day:** only summary statistics are supplied; no day-level frequency table is reported, so day-of-month concentration is **not reported**.
- The finding's own note characterises this as: "Release years are heavily concentrated in recent years; pre-2000 years are sparse. Descriptive only."

## Artist Participation (`artist_count`)

Value frequencies (sum = 953): 1 artist = 587, 2 = 254, 3 = 85, 4 = 15, 5 = 5, 6 = 3, 7 = 2, 8 = 2.

Observed pattern: single-artist songs dominate the sample, two-artist collaborations are the largest multi-artist group, and counts of 5–8 artists are rare (12 songs combined across 5–8 artists, derived by summing the reported counts).

## Artist-Level Frequency

- `unique_artist_count` = **698**.
- Top 10 by song count: Bad Bunny 40, Taylor Swift 38, The Weeknd 37, Kendrick Lamar 23, SZA 23, Feid 21, Drake 19, Harry Styles 17, Peso Pluma 16, 21 Savage 14.
- Songs-per-artist distribution (artist counts by songs): 1 song = 473 artists; 2 = 100; 3 = 47; 4 = 24; 5 = 12; 6 = 14; 7 = 5; 8 = 1; 9 = 2; 10 = 4; 12 = 2; 13 = 2; 14 = 3; 16 = 1; 17 = 1; 19 = 1; 21 = 1; 23 = 2; 37 = 1; 38 = 1; 40 = 1. These artist counts sum to 698, matching `unique_artist_count`.
- Concentration pattern: 473 of 698 artists appear exactly once, while a small tail (songs ≥ 23) accounts for 6 artists: two at 23, and one each at 37, 38 and 40.

## Artist Count by Release Timing

Structure: `146` groups total (each artist-count level × `all`, × `month=…`, × `year=…`); `85` flagged `insufficient_sample: true` at `small_n_threshold = 5`.

Whole-sample (`all`) comparisons, which are the only fully comparable rows:

| `artist_count` | n | median release year | mean release year | sufficient sample |
|---|---|---|---|---|
| 1 | 587 | 2022.0 | 2017.194208 | yes |
| 2 | 254 | 2022.0 | 2020.385827 | yes |
| 3 | 85 | 2022.0 | 2018.4 | yes |
| 4 | 15 | 2022.0 | 2018.666667 | yes |
| 5 | 5 | 2023.0 | 2022.6 | yes (at threshold) |
| 6 | 3 | 2022.0 | 2022.0 | no |
| 7 | 2 | 2021.5 | 2021.5 | no |
| 8 | 2 | 2022.0 | 2022.0 | no |

- All whole-sample medians are 2022 (2023 for the 5-artist group, 2021.5 for the 7-artist group); mean years differ (2017.19 for one-artist songs, 2020.39 for two-artist, 2018.40 for three-artist, 2018.67 for four-artist), indicating a longer lower-year tail among single-artist songs than among two-artist songs.
- **Month-period groups with sufficient n** (n ≥ 5) exist only for artist counts 1–3, plus isolated higher-count cells. Notably wide month-level mean spreads within a single artist-count level: artist count 1 ranges from mean 2009.489796 (month=1, n=98, median 2015.0) to 2021.205128 (month=4, n=39, median 2022.0), with month=9 at n=33, median 2021.0, mean 2016.0. Artist count 2: month=1 n=22, median 2020.5, mean 2013.045455; month=2 n=25, median 2022.0, mean 2022.16; month=3 n=29, median 2023.0, mean 2022.344828. Artist count 3: month=1 n=11, median 2022.0, mean 1999.909091.
- Largest month cells: artist count 1, month=1 (n=98) and month=5 (n=81); artist count 2, month=5 (n=34), month=3 (n=29), month=11 (n=28), month=6 (n=27).
- **Structural note:** for `year=…` periods, `median_release_year` and `mean_release_year` equal the period year by construction (each group is a single year), so those values carry no spread information; only their `n` values and the `insufficient_sample` flags are informative.
- Sample-size restriction is severe: `85 / 146` groups are below threshold, mostly `year=` cells with `n` between 1 and 4 for artist counts 1–3 (e.g. artist count 1, year=1984, n=4; artist count 3, year=2017, n=2), plus all high-collaboration cells (artist counts 6, 7, 8 flagged insufficient even for their `all` rows). Cross-tabulated timing comparisons for 5–8 artist groups are therefore not supported.

## Discrepancies vs. Supplied Profile Evidence

The finding explicitly reports five discrepancies against the profile evidence in the task context; both sets of values are retained as reported and not reconciled:

| Item | Profile evidence | Finding |
|---|---|---|
| Unique artists | 645 | 698 |
| Taylor Swift | 34 songs | 38 songs |
| The Weeknd | 22 songs | 37 songs |
| Bad Bunny | 19 songs | 40 songs |
| SZA | 19 songs | 23 songs |

Implication (as the finding presents it, not resolved): the top-artist ordering also differs — profile ranked Taylor Swift first, while the finding ranks Bad Bunny first.

## Limitations and Caveats

- Explicitly descriptive: "no inferential tests, model fitting, or causal claims."
- Numeric coercion of the release fields is described as exploratory in the finding.
- Artist-count-by-release-timing groups with `n < 5` are flagged as insufficient sample size (`85` of `146` groups).
- No day-of-month frequency table or day-based timing comparison is supplied, although the task asked for the `released_day` distribution.
- Ambiguity not addressed by the finding: `artist_count` values (max 8) and `unique_artist_count` = 698 relate to different counting units (per-song artist count vs. distinct artist strings); the finding does not define how multi-artist `artist(s)_name` values were split for the artist-level table.
- No expected deliverables or acceptance criteria were provided in the task context, so deliverable-level acceptance is **not assessed** here.

## Detailed Evidence (not inspected)

Separate files referenced by the finding; contents were not opened, read, or verified.

| Artifact | Path | Format | Records | Supports |
|---|---|---|---|---|
| `R2_T2_E01` | `output/runs/spotify_plan_01/evidence/R2_T2/release_timing_distribution_table.csv` | csv | 4 | Full distribution summary for `released_year`, `released_month`, `released_day`, `artist_count`; columns: `field`, `count`, `missing`, `min`, `q1`, `median`, `q3`, `mean`, `max`, `std` |
| `R2_T2_E02` | `output/runs/spotify_plan_01/evidence/R2_T2/artist_song_frequency.csv` | csv | 698 | Complete artist-level song frequency, sorted descending; columns: `artist`, `song_count` |
| `R2_T2_E03` | `output/runs/spotify_plan_01/evidence/R2_T2/artist_count_by_release_timing.csv` | csv | 146 | Artist-count-by-release-timing comparisons with group sample sizes; columns: `artist_count`, `release_period`, `n`, `median_release_year`, `mean_release_year` |
| `R2_T2_E04` | `output/runs/spotify_plan_01/evidence/R2_T2/release_year_distribution.png` | png | — | Histogram of `released_year` showing recent-year concentration |
