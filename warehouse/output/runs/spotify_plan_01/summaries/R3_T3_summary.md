# T3 — Cross-Platform Playlist/Chart Associations and Their Relationship to Spotify Streams

## Task Context

Intended scope: quantify pairwise associations among seven platform indicators (`in_spotify_playlists`, `in_spotify_charts`, `in_apple_playlists`, `in_apple_charts`, `in_deezer_playlists`, `in_deezer_charts`, `in_shazam_charts`) and each indicator's association with `streams`; coerce numeric-coded string fields; handle missingness; use rank-based measures where distributions are skewed or chart fields may encode rank/presence semantics; compare direction/strength across platforms; report uncertainty and scale/coding caveats. No expected deliverables or acceptance criteria were supplied in the task context.

## Work Completed (as reported)

- Status reported: `completed`; `run_id` = `spotify_plan_01`; responsibility `R3`, task `T3`; `row_count` = 953.
- 21 pairwise cross-platform Spearman associations computed (all 7 indicators, pairwise).
- 7 indicator-vs-`streams` Spearman associations; Pearson also reported for each as a sensitivity comparison.
- A ranking of indicators by absolute effect size vs `streams`, plus direction/strength labels; `fdr_significant` flags on all vs-streams rows.
- Scale/coding summary and explicit missingness/conversion accounting for all 7 indicators.

All statistics below are the finding's reported values; I did not recompute them.

## Key Findings — Platform Indicators vs Spotify Streams (Spearman, pairwise-complete)

| Rank | Indicator | Spearman ρ | 95% CI | n | Pearson r (95% CI) | Strength label |
|---|---|---|---|---|---|---|
| 1 | `in_spotify_playlists` | 0.831947 | 0.811294–0.850525 | 952 | 0.789822 (0.764658–0.812582) | strong |
| 2 | `in_deezer_playlists` | 0.739411 | 0.709192–0.766919 | 952 | 0.598131 (0.555713–0.637443) | strong |
| 3 | `in_apple_playlists` | 0.667857 | 0.631099–0.701622 | 952 | 0.772063 (0.745075–0.796527) | strong |
| 4 | `in_apple_charts` | 0.334660 | 0.277013–0.389907 | 952 | 0.320234 (0.262028–0.376119) | moderate |
| 5 | `in_spotify_charts` | 0.255055 | 0.194672–0.313511 | 952 | 0.245821 (0.185176–0.304601) | weak |
| 6 | `in_deezer_charts` | 0.227719 | 0.166592–0.287102 | 952 | 0.228598 (0.167493–0.287953) | weak |
| 7 | `in_shazam_charts` | 0.200553 | 0.137072–0.262394 | 902 | 0.024981 (−0.040360–0.090110) | weak |

- All 7 vs-streams associations are reported positive, with `p_value` = 0.0 and `fdr_significant` = true.
- All playlist indicators (`in_spotify_playlists`, `in_deezer_playlists`, `in_apple_playlists`) dominate all chart indicators; the top-three CIs do not overlap the chart CIs.
- Notable divergence: `in_shazam_charts` has a small but nonzero Spearman ρ (0.200553) while its Pearson r is 0.024981 with a CI spanning zero (−0.040360 to 0.090110) — i.e., essentially no linear association but a weak monotonic one. This is consistent with the finding's stated rationale for rank-based measures.
- Also notable: `in_apple_playlists` has a *higher* Pearson r (0.772063) than `in_deezer_playlists` (0.598131), while its Spearman ρ is lower (0.667857 vs 0.739411) — rank ordering of strength differs between the two measures for these two indicators. The finding does not comment on this; the ranking is based on Spearman only.

## Key Findings — Cross-Platform Pairwise Associations (Spearman)

Selected structure from the 21 pairs (all `method` = spearman; all `p_value` = 0.0 except the first row, which is 7.9e-05):

**Strongest pairs (ρ ≥ 0.78):**
- `in_spotify_playlists` ↔ `in_deezer_playlists`: ρ = 0.847784 (0.828906–0.864733), n = 953
- `in_apple_playlists` ↔ `in_deezer_playlists`: ρ = 0.804144 (0.780497–0.825493), n = 953
- `in_spotify_playlists` ↔ `in_apple_playlists`: ρ = 0.781280 (0.755247–0.804852), n = 953

**Moderate chart–chart pairs (ρ ≈ 0.41–0.59):**
- `in_spotify_charts` ↔ `in_deezer_charts`: ρ = 0.588921 (0.545831–0.628905), n = 953
- `in_spotify_charts` ↔ `in_shazam_charts`: ρ = 0.572814 (0.527279–0.615068), n = 903
- `in_apple_charts` ↔ `in_shazam_charts`: ρ = 0.559935 (0.513452–0.603142), n = 903
- `in_spotify_charts` ↔ `in_apple_charts`: ρ = 0.521190 (0.473353–0.565962), n = 953
- `in_deezer_charts` ↔ `in_shazam_charts`: ρ = 0.458766 (0.405668–0.508777), n = 903
- `in_apple_playlists` ↔ `in_apple_charts`: ρ = 0.446512 (0.394185–0.495953), n = 953

**Weakest / near-null pair:**
- `in_spotify_playlists` ↔ `in_spotify_charts`: ρ = 0.127531 (0.064550–0.189501), n = 953, `p_value` = 7.9e-05 — the weakest pair in the set, and the only one whose p-value is not reported as 0.0.

**Remaining pairs not itemised above** (all n = 953 except those involving `in_shazam_charts`, n = 903):

| Pair | ρ | 95% CI |
|---|---|---|
| `in_spotify_playlists` ↔ `in_apple_charts` | 0.261803 | 0.201652–0.319987 |
| `in_spotify_playlists` ↔ `in_deezer_charts` | 0.210327 | 0.148810–0.270221 |
| `in_spotify_playlists` ↔ `in_shazam_charts` | 0.175765 | 0.111808–0.238272 |
| `in_spotify_charts` ↔ `in_apple_playlists` | 0.205359 | 0.143730–0.265402 |
| `in_spotify_charts` ↔ `in_deezer_playlists` | 0.205768 | 0.144147–0.265798 |
| `in_apple_playlists` ↔ `in_deezer_charts` | 0.345093 | 0.287898–0.399835 |
| `in_apple_playlists` ↔ `in_shazam_charts` | 0.355872 | 0.297541–0.411556 |
| `in_apple_charts` ↔ `in_deezer_playlists` | 0.321634 | 0.263512–0.377429 |
| `in_apple_charts` ↔ `in_deezer_charts` | 0.410160 | 0.355927–0.461640 |
| `in_deezer_playlists` ↔ `in_deezer_charts` | 0.335219 | 0.277625–0.390412 |
| `in_deezer_playlists` ↔ `in_shazam_charts` | 0.296864 | 0.236199–0.355224 |

## Important Relationships

- **A shared "playlist" factor:** the three playlist indicators are strongly intercorrelated (ρ 0.781–0.848) and each is strongly associated with `streams` (ρ 0.668–0.832). The finding's reported conclusion names `in_spotify_playlists`, `in_deezer_playlists`, and `in_apple_playlists` as "most consistently associated with streams".
- **Chart indicators are internally correlated but only weakly related to streams:** chart–chart pairs are moderate (ρ ≈ 0.41–0.59), and the within-platform playlist↔chart pairs are weak-to-moderate (`in_spotify_playlists`↔`in_spotify_charts` = 0.127531; `in_apple_playlists`↔`in_apple_charts` = 0.446512; `in_deezer_playlists`↔`in_deezer_charts` = 0.335219). Cross-platform playlist↔chart pairs are consistently weak (ρ ≈ 0.18–0.36).
- **Consistency across platforms:** direction is positive without exception; the playlist-vs-chart tier gap is the same on all three platforms. The finding provides no formal test of heterogeneity between platforms, so "consistent" here means same sign and same ordering tier, not statistical equivalence.

## Scale, Coding, and Missingness Evidence

| Indicator | min | max | unique_count | converted_count | missing_count |
|---|---|---|---|---|---|
| `in_spotify_playlists` | 31.0 | 52898.0 | 879 | 953 | 0 |
| `in_spotify_charts` | 0.0 | 147.0 | 82 | 953 | 0 |
| `in_apple_playlists` | 0.0 | 672.0 | 234 | 953 | 0 |
| `in_apple_charts` | 0.0 | 275.0 | 172 | 953 | 0 |
| `in_deezer_playlists` | 0.0 | 12367.0 | 348 | 953 | 0 |
| `in_deezer_charts` | 0.0 | 58.0 | 34 | 953 | 0 |
| `in_shazam_charts` | 0.0 | 1451.0 | 198 | 903 | 50 |

- Dynamic range differs by roughly three orders of magnitude across indicators (max 52898 vs 58), which is the stated justification for rank-based measures.
- All indicators are floored at 0 except `in_spotify_playlists` (min 31).
- String-to-numeric coercion: 953 values converted for each of six indicators; 903 for `in_shazam_charts`; `failure_count` = 0 everywhere (no unparseable non-missing values). `streams` converted 952 values with **1 unparseable**, which becomes the single missing row.
- `missingness_handling`: pairwise-complete deletion per pair for every indicator. Nine indicators/pairs therefore run at n = 953, vs-streams at n = 952, and anything involving `in_shazam_charts` at n = 903 (or 902 for `in_shazam_charts` vs `streams`). The `in_shazam_charts` loss (50 missing) is present in the source data, not introduced by coercion.

## Limitations (as stated in the finding)

- Observational/descriptive associations only; no causal inference.
- Chart fields may encode rank/presence semantics, so rank-based measures are primary.
- Pairwise-complete deletion may bias estimates if missingness is non-random.
- Numeric-coded string fields were coerced; unparseable values become missing.

## Additional Caveats Evident in the Data (not stated as limitations in the finding)

- Each CI is a single marginal interval; overlapping CIs are not a test of equality. The finding reports no formal comparison of playlist vs chart effect sizes or of cross-platform differences.
- All vs-streams associations are flagged `fdr_significant` = true, but no family size, correction method, or adjusted p-values are supplied, so the multiplicity correction cannot be verified from the finding alone.
- `p_value` = 0.0 is reported for 27 of 28 rows; these are presumably below display precision rather than exactly zero, and should not be read literally.
- The `strength` labels ("strong"/"moderate"/"weak") are applied without a stated threshold definition.

## Outstanding Issues

- Expected deliverables and acceptance criteria were not supplied; whether the reported outputs meet them cannot be assessed.
- No expected-deliverable field is available to map against; the finding covers the four listed coverage items (cross-platform pairwise, platform-vs-streams, scale/coding/missingness accounting, and identification of the most consistently associated signals) but no acceptance check is recorded.
- The finding gives no explicit uncertainty quantification for the cross-platform pairwise table beyond CIs (no p-value correction noted for that table either).
- No treatment of the 1 unparseable `streams` value is described beyond its being counted as missing.

## Detailed Evidence

Separate files referenced by the finding; their contents were **not** inspected.

- `R3_T3_E01` — `output/runs/spotify_plan_01/evidence/R3_T3/platform_indicator_associations.csv` (csv, 28 records). Described as the complete pairwise cross-platform association table plus each indicator's association with streams, including scale/coding and missingness notes. Columns: `indicator_a`, `indicator_b`, `method`, `effect_size`, `ci_low`, `ci_high`, `n`, `missing_note`. Purpose: detailed supporting evidence for the T3 cross-platform association conclusions. (21 cross-platform pairs reported above + 7 vs-streams = 28, matching the record count.)
- `R3_T3_E02` — `output/runs/spotify_plan_01/evidence/R3_T3/platform_indicator_scale_summary.csv` (csv, 7 records). Described as scale and coding summary per indicator: range, cardinality, string-to-numeric conversion counts, missing counts. Columns: `indicator`, `min`, `max`, `unique_count`, `converted_count`, `missing_count`. Purpose: supporting evidence for scale and coding caveats.

Note: the artifact column lists for `R3_T3_E01` include only the Spearman/CI fields; the Pearson sensitivity values and `fdr_significant` flags appear in the finding JSON but are not listed among that artifact's columns.
