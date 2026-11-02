# T2 — Release timing and artist participation vs. streaming and platform engagement

**Task ID:** `T2` · **Responsibility:** `R3` · **Run:** `spotify_plan_01` · **Reported status:** `completed`

## Task Context

The task asked for analysis of relationships between release-timing fields (`released_year`, `released_month`, `released_day`), `artist_count`, and outcomes (streams plus Spotify/Apple/Deezer/Shazam playlist and chart membership metrics). It required `released_year` treated both continuously and in defensible cohorts, group comparisons with effect sizes and uncertainty where appropriate, an assessment of whether relationships are monotonic, group-specific, or weak, reporting of sample-size/distribution limitations, and no causal inference. Expected deliverables and acceptance criteria were **not supplied** in the task context.

## Work Completed

Reported analysis on `n = 953` rows (`conversion_metadata.row_count: 953`, `total_failures: 1`):

- Decade-based `released_year` cohorts with a separate `2020-2023` bin, with per-cohort counts and an accompanying distribution statistic set.
- Continuous association tests for `released_year` and `artist_count` against 8 outcomes, each with effect size, 95% CI, n, p-value and BH-FDR flag (16 continuous comparisons).
- Kruskal–Wallis group comparisons (`effect_size` = epsilon-squared, as stated in `group_comparison_summary.note`) across five grouping variables: `artist_count`, `artist_count_solo_multi`, `released_day`, `released_month`, `released_year_cohort`. 504 comparison rows total, **357 BH-FDR significant** (`alpha = 0.05`).
- Explicit limitation reporting for sparse days, sparse artist-count levels, and year concentration.

## Key Findings

### Release year — strongest and most consistent association

Continuous associations (`released_year`), all BH-FDR significant except `in_apple_charts`:

| Outcome | Effect size | 95% CI | n | p | BH-FDR sig. |
|---|---|---|---|---|---|
| `streams` | -0.681517 | [-0.714131, -0.645950] | 952 | 0.0 | yes |
| `in_spotify_playlists` | -0.660325 | [-0.694698, -0.622943] | 953 | 0.0 | yes |
| `in_deezer_playlists` | -0.548721 | [-0.591610, -0.502735] | 953 | 0.0 | yes |
| `in_apple_playlists` | -0.406474 | [-0.458152, -0.352058] | 953 | 0.0 | yes |
| `in_deezer_charts` | 0.155247 | [0.092656, 0.216615] | 953 | 1e-06 | yes |
| `in_shazam_charts` | 0.149836 | [0.085432, 0.212993] | 903 | 6e-06 | yes |
| `in_spotify_charts` | 0.146231 | [0.083503, 0.207806] | 953 | 6e-06 | yes |
| `in_apple_charts` | -0.022250 | [-0.085634, 0.041312] | 953 | 0.492668 | no |

Cohort comparisons (10 groups, `n = 953` / `952` for streams): significant for `in_spotify_playlists` ε² = 0.300746, `streams` ε² = 0.270821, `in_deezer_playlists` ε² = 0.261508, `in_apple_playlists` ε² = 0.105462, `in_shazam_charts` ε² = 0.025960 (p = 0.000185), `in_spotify_charts` ε² = 0.025495 (p = 0.000131), `in_apple_charts` ε² = 0.021045 (p = 0.000688). Not significant: `in_deezer_charts` ε² = 0.003418, p = 0.201022. (7 of 8 outcomes significant.)

The finding characterises this relationship as `"released_year": "monotonic"` with `released_year_max_abs_effect: 0.681517`. This label is an **interpretation**; no monotonic-trend statistic or ordered-contrast test is reported to substantiate it.

### Artist count — weak-to-moderate, mostly on streams and playlists

Continuous associations (`artist_count`), BH-FDR significant for only 3 of 8 outcomes:

| Outcome | Effect size | 95% CI | n | p | BH-FDR sig. |
|---|---|---|---|---|---|
| `streams` | -0.155424 | [-0.216821, -0.092804] | 952 | 1e-06 | yes |
| `in_spotify_playlists` | -0.111719 | [-0.173989, -0.048559] | 953 | 0.00055 | yes |
| `in_deezer_playlists` | -0.086868 | [-0.149548, -0.023494] | 953 | 0.007291 | yes |
| `in_apple_charts` | -0.066119 | [-0.129081, -0.002626] | 953 | 0.041281 | no |
| `in_deezer_charts` | 0.061636 | [-0.001875, 0.124652] | 953 | 0.057163 | no |
| `in_shazam_charts` | -0.036417 | [-0.101415, 0.028891] | 903 | 0.274316 | no |
| `in_apple_playlists` | -0.021039 | [-0.084431, 0.042521] | 953 | 0.516518 | no |
| `in_spotify_charts` | 0.010451 | [-0.053088, 0.073906] | 953 | 0.747280 | no |

Characterised as `"artist_count": "weak-to-moderate"`, `artist_count_max_abs_effect: 0.155424`. Note the sign contrast with `released_year`: `artist_count` is negatively associated with `streams` and playlist counts, while no association with `in_spotify_charts` is supported.

Group comparisons (epsilon-squared is unsigned, so direction is carried by the continuous results above):

| Grouping variable | Groups | n | Significant outcomes (ε², p) | Non-significant |
|---|---|---|---|---|
| `released_year_cohort` | 10 | 953/952 | streams 0.270821 (0.0); spotify_playlists 0.300746 (0.0); deezer_playlists 0.261508 (0.0); apple_playlists 0.105462 (0.0); shazam_charts 0.025960 (0.000185); spotify_charts 0.025495 (0.000131); apple_charts 0.021045 (0.000688) | deezer_charts 0.003418 (0.201022) |
| `released_month` | 12 | 953/952 | streams 0.064966 (0.0); spotify_playlists 0.064182 (0.0); deezer_playlists 0.059035 (0.0); apple_playlists 0.049953 (0.0); spotify_charts 0.024474 (0.000358); deezer_charts 0.013831 (0.012669); shazam_charts 0.011596 (0.030091) | apple_charts 0.0 (0.583496) |
| `released_day` | 31 | 953/952 | streams 0.109606 (0.0); deezer_playlists 0.092978 (0.0); spotify_playlists 0.088449 (0.0); apple_playlists 0.061676 (0.0); apple_charts 0.023605 (0.008076) | spotify_charts 0.011929 (0.086933); shazam_charts 0.007361 (0.194693); deezer_charts 0.001742 (0.386058) |
| `artist_count` | 8 | 953/952 | streams 0.022841 (0.000174); spotify_playlists 0.013189 (0.006852); deezer_charts 0.012608 (0.008459); apple_charts 0.012195 (0.009814); deezer_playlists 0.008688 (0.033393) | shazam_charts 0.008236 (0.044955); spotify_charts 0.0 (0.502953); apple_playlists 0.0 (0.726718) |
| `artist_count_solo_multi` | 2 | 953/952 | streams 0.020729 (5e-06); spotify_playlists 0.010639 (0.000855); deezer_charts 0.006225 (0.008525); deezer_playlists 0.006027 (0.009472) | apple_charts 0.000738 (0.192036); spotify_charts 0.0 (0.420254); apple_playlists 0.0 (0.485702); shazam_charts 0.0 (0.722554) |

The compact finding discloses 40 of the 504 group-comparison rows; aggregate counts are `n_rows: 504`, `n_significant_bh_fdr: 357`.

Pattern across groupings: the release-timing groupings (`released_year_cohort` > `released_day` > `released_month`) show larger effects on `streams` and playlist outcomes than `artist_count` groupings, whose epsilon-squared values are all ≤ 0.023. Chart outcomes (`in_spotify_charts`, `in_apple_charts`, `in_shazam_charts`) are inconsistently related across groupings.

## Distribution and Sample Sizes (denominators)

`released_year`: min 1930, max 2023, median 2022.0, mean 2018.238195, n = 953.

Cohorts (`decade-based with 2020+ split`): 1930-1939 n=1; 1940-1949 n=2; 1950-1959 n=9; 1960-1969 n=4; 1970-1979 n=7; 1980-1989 n=12; 1990-1999 n=14; 2000-2009 n=20; 2010-2019 n=151; 2020-2023 n=733.

`released_month` (12 levels): Jan 134, Feb 61, Mar 86, Apr 66, May 128, Jun 86, Jul 62, Aug 46, Sep 56, Oct 73, Nov 80, Dec 75.

`released_day` (31 levels): range 13 (day 26) to 95 (day 1); day 1 = 95, day 5 = 25, day 11 = 22, day 12 = 17, day 13 = 43, day 21 = 44, day 24 = 40.

`artist_count` (8 levels): 1 → 587; 2 → 254; 3 → 85; 4 → 15; 5 → 5; 6 → 3; 7 → 2; 8 → 2 (median 1, mean ≈ 1.56 per task context).

Outcome denominators from `conversion_metadata`: all playlist/chart fields converted for 953 rows except `in_shazam_charts` (converted 903, missing 50); `streams` converted 952 with 1 conversion failure.

## Exceptions and Anomalies

- **Sign split for `released_year`:** negative association with `streams` and all three playlist metrics, but positive association with `in_spotify_charts`, `in_deezer_charts`, `in_shazam_charts`. Reported as-is; no explanation or mechanism is offered in the finding.
- **Nominal-but-not-FDR-significant results:** `artist_count` continuous on `in_apple_charts` (p = 0.041281, FDR-flagged false); `artist_count` group comparison on `in_shazam_charts` (p = 0.044955, FDR-flagged false).
- **Exactly `0.0` epsilon-squared values** appear alongside non-significant p-values for `artist_count` → `in_apple_playlists` (p = 0.726718) and `in_spotify_charts` (p = 0.502953); `artist_count_solo_multi` → `in_apple_playlists`, `in_spotify_charts`, `in_shazam_charts`; and `released_month` → `in_apple_charts` (p = 0.583496). Retained as reported; may reflect rounding of very small epsilon-squared values.
- **Very small significant effects:** `artist_count_solo_multi` → `in_deezer_charts` ε² = 0.006225 and `in_deezer_playlists` ε² = 0.006027 are FDR-significant but negligible in magnitude.
- **`in_deezer_charts` is the least consistent outcome:** non-significant under `released_year_cohort`, `released_day`; weak (ε² = 0.001742–0.013831) elsewhere.
- No errors are reported (`errors: []`).

## Limitations and Caveats

- `released_year` is heavily concentrated in recent years; older cohorts are very small (1930-1939 n=1, 1940-1949 n=2, 1960-1969 n=4, 1970-1979 n=7).
- Sparse `released_day` levels (n < 30): days 5, 8, 11, 12, 14, 15, 16, 17, 18, 19, 23, 25, 26, 27, 28, 29, 30, 31.
- Sparse `artist_count` levels (n < 30): 4, 5, 6, 7, 8 — so the 8-level `artist_count` comparisons rely on cells with as few as 2 observations.
- Missing data: 50 missing `in_shazam_charts` values (all Shazam results use n = 903); 1 `streams` conversion failure (n = 952).
- Observational associations only; the finding explicitly states no causal inference is implied (`caveats`).
- No multivariable adjustment, confounder control, or interaction testing is reported; all associations are bivariate.
- Group comparisons report effect sizes and p-values but **no confidence intervals or group-level descriptive statistics** (e.g., medians), so the direction and practical size of specific group differences cannot be verified from the compact finding.

## Coverage Against the Task Question

| Task element | Evidence in finding |
|---|---|
| `released_year` continuous | Covered: 8 outcomes with CI, p, FDR flags |
| `released_year` cohorts | Covered: 10-bin decade scheme with 2020-2023 split, per-bin n, cohort comparisons |
| `released_month` comparisons | Covered: 12 groups, 8 outcomes |
| `released_day` comparisons | Covered: 31 groups, 8 outcomes, with sparsity flagged |
| `artist_count` comparisons | Covered: continuous, 8-level, and solo/multi dichotomy |
| Effect sizes and uncertainty | Partial: CIs only for continuous associations; group comparisons have ε² and p but no CI |
| Monotonic vs. group-specific vs. weak | Partially covered: `relationship_character` labels (`monotonic`, `weak-to-moderate`) are asserted without a reported trend test; group-specific patterns are supported by cohort/month/day ε² differences |
| Sample-size/distribution limitations | Covered explicitly |
| No causal inference | Stated in `caveats` and `limitations` |

## Outstanding Issues

- No expected deliverables or acceptance criteria were supplied, so deliverable completion cannot be judged against a stated standard.
- The "monotonic" characterisation of `released_year` lacks a reported monotonic-trend statistic; it should be treated as an interpretive label until corroborated.
- Absence of group-level descriptive statistics and confidence intervals for Kruskal–Wallis comparisons limits assessment of practical magnitude and uncertainty for the categorical groupings.
- The compact finding discloses only 40 of 504 group-comparison rows; the remaining comparisons are only summarised as counts (504 rows, 357 significant) and would need the evidence CSV for verification.

## Detailed Evidence

Separate files referenced by the finding (metadata only; contents **not inspected**):

- `R3_T2_E01` — `output/runs/spotify_plan_01/evidence/R3_T2/release_artist_group_comparisons.csv` (CSV), 504 records, columns `grouping_variable`, `group`, `outcome`, `n`, `effect_size`, `p_value`. Described as the complete release-timing and artist-count group comparison table (year cohorts, months, days, artist-count groups × streams and platform outcomes); purpose: detailed supporting evidence for T2 group-comparison conclusions. `exists: true`.
- `R3_T2_E02` — `output/runs/spotify_plan_01/evidence/R3_T2/release_year_cohort_distribution.png` (PNG), no columns, `record_count: null`. Described as a distribution plot of `released_year` with cohort boundaries overlaid to document cohort definitions and sample sizes; purpose: visual support for cohort definition and limitation reporting. `exists: true`.

## Source and Provenance References

- Responsibility `R3`, task `T2`, run `spotify_plan_01`.
- Multiple-comparison handling: Benjamini–Hochberg FDR, `alpha = 0.05`, applied across `n_group_comparisons = 504` and `n_continuous_comparisons = 16`.
- Group-test definition (per `group_comparison_summary.note`): each row is a Kruskal–Wallis comparison with `effect_size` = epsilon-squared; the statistical method used for the continuous associations is not named in the finding.
