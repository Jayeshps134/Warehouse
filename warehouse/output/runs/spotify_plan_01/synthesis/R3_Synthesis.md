# R3 Synthesis — Statistical Analysis of Popularity and Streaming Drivers

## 1. Responsibility Overview

- **Responsibility:** `R3` — Statistical Analysis of Popularity and Streaming Drivers.
- **Run:** `spotify_plan_01`; reported row count: `953`.
- **Objective:** Quantify and evaluate associations between candidate explanatory variables and popularity or streaming outcomes, compare patterns across groups and platforms, distinguish robust associations from noise, and avoid causal interpretation.
- **Scope boundary:** R3 reports observational bivariate and stratified associations. It does not establish causality, does not report multivariable adjustment, and does not develop or validate predictive models; those concerns belong to later responsibilities.
- **Planned tasks:** `T1` audio-feature associations; `T2` release timing and artist participation; `T3` cross-platform playlist/chart associations; `T4` stratified audio-feature consistency.
- **Findings supplied:** `R3_T1`, `R3_T2`, `R3_T3`, `R3_T4`, all reported `completed`. No unmatched planned task or supplied finding was identified; finding headings are responsibility-qualified as `R3_T1`–`R3_T4`.
- **Overall completion:** 4/4 tasks have findings. Acceptance cannot be formally certified because expected deliverables or acceptance criteria were not supplied in the task context. Task coverage is complete for T1 and T3, substantial but partly unverifiable for T2, and partial/ambiguous for T4.

## 2. Executive Summary

The strongest supplied evidence concerns platform playlist indicators and release year, not audio features. Release year is strongly negatively associated with streams and playlist counts and weakly positively associated with several chart counts. Platform playlist indicators are strongly positively associated with streams and with one another, while chart indicators are only weakly to moderately associated with streams. Audio-feature associations are weak: the largest absolute audio-feature effect reported in T1 is `0.137138`, and the only feature meeting T1’s “consistent non-trivial” rule is `energy_%`, driven by chart outcomes rather than streams.

The main planning uncertainty is T4: its stratified consistency flags cannot be reconciled from the supplied summary because the five usable strata are not named, effect vectors are not labeled by stratum, p-values/CIs/FDR results are not included in the finding body, and some features are flagged `stable` despite mixed signs or magnitude ranges above the stated threshold. T2’s `monotonic` label for release year is also an interpretation without a reported trend test, and group-level descriptive statistics/CIs are absent from the summary.

Downstream work can proceed using the high-level association hierarchy—release/platform signals stronger than audio signals—subject to conditions: do not treat these associations as causal drivers, do not rely on T4’s `stable`/`weak`/`direction_inconsistent` labels until reconciled, and do not assume release year is monotonic. The most important current task-plan actions are to revise T2 for trend/uncertainty clarity and revise T4 for explicit stratum-level evidence and flag reconciliation; T1 and T3 appear adequate on the supplied evidence.

## 3. Responsibility Completion and Coverage

| Task | Intended output | Findings supplied | Coverage assessment | Planning consequence |
|---|---|---|---|---|
| `T1` | Quantify audio-feature associations with streams and platform metrics, with effect sizes, uncertainty, multiple-comparison caution, and missing-data treatment. | `R3_T1` | Complete: all `80` audio-feature × outcome pairs analysed; FDR flags and missingness reported. | `Retain`; use as weak-association evidence, not as evidence of strong audio drivers. |
| `T2` | Quantify release-timing and artist-count associations, including cohorts and group comparisons with limitations. | `R3_T2` | Substantial but partly unverifiable: continuous and group comparisons supplied, but `monotonic` is asserted without a trend statistic; only `40` of `504` group rows are disclosed; group CIs/descriptives are absent. | `Revise`; qualify or test monotonicity and document group-level uncertainty/descriptives. |
| `T3` | Quantify cross-platform playlist/chart associations and each indicator’s association with streams, with scale/coding caveats. | `R3_T3` | Complete for the stated pairwise and streams comparisons; no formal platform-heterogeneity test and limited FDR-detail documentation. | `Retain`; use tier ordering and CIs, but describe platform comparisons as descriptive. |
| `T4` | Assess whether audio-feature/streams associations are stable across release-year and artist-count strata. | `R3_T4` | Partial/ambiguous: `80` stratum × feature rows reported, but usable strata are not named, effect vectors lack stratum labels, and several flags conflict with the stated rules. | `Revise`; require labeled stratum-level effects and reconciled consistency flags before downstream reliance. |

## 4. Decision-Relevant Findings

### T1 — Audio Features and Popularity Outcomes (`R3_T1`)

- **Scope:** `80` pairs (`10` audio features × `8` outcomes), `n = 953`; Spearman correlation for continuous features and Kruskal–Wallis epsilon-squared for `key` and `mode`.
- **Main result:** No audio feature shows a strong association. The largest absolute effect is `energy_%` × `in_deezer_charts`: Spearman rho `0.137138` (95% CI `0.074281` to `0.198910`, `n = 953`, FDR flag `true`).
- **Definition:** T1 defines a “non-trivial” association as `|effect| >= 0.1`, and a “consistent non-trivial” feature as having at least `3` non-trivial outcomes with the same sign in at least `75%` of those outcomes.
- **Only consistent non-trivial feature:** `energy_%`, with three positive chart associations: `in_spotify_charts` `0.101403`, `in_apple_charts` `0.108353`, `in_deezer_charts` `0.137138`. Its association with `streams` is small and negative: `-0.032472` (95% CI `-0.095812` to `0.031129`, `n = 952`).
- **Streams-specific audio evidence:** Only `speechiness_%` crosses the `|effect| >= 0.1` threshold for `streams`: rho `-0.107816` (95% CI `-0.170188` to `-0.044584`, `n = 952`, FDR flag `true`). Other streams associations are smaller; `key` epsilon-squared is `0.0` and `mode` is `0.001744`.
- **Multiple comparisons and missingness:** `13` of `80` pairs carry `multiple_comparison_flag: true`. `key` has `95` missing values (`9.97%`); key tests use `n = 857` for streams, `858` for other outcomes except Shazam, and `817` for Shazam. `in_shazam_charts` has `50` missing values (`5.25%`). `streams` converted `952` rows with `1` failure.
- **Planning interpretation:** T1 supports treating audio features as weak correlates, not strong drivers. The `speechiness_%` streams finding is not corroborated as robust by T4.

### T2 — Release Timing and Artist Participation (`R3_T2`)

- **Release year — strongest signal:** `released_year` vs `streams`: Spearman rho `-0.681517` (95% CI `-0.714131` to `-0.645950`, `n = 952`). Negative associations are also strong for playlists: `in_spotify_playlists` `-0.660325`, `in_deezer_playlists` `-0.548721`, `in_apple_playlists` `-0.406474`.
- **Sign split by outcome type:** `released_year` is positively associated with several chart metrics—`in_deezer_charts` `0.155247`, `in_shazam_charts` `0.149836` (`n = 903`), `in_spotify_charts` `0.146231`—while `in_apple_charts` is non-significant (`-0.022250`, p `0.492668`).
- **Year cohorts:** With `10` release-year cohorts, `streams` epsilon-squared is `0.270821`, `in_spotify_playlists` `0.300746`, `in_deezer_playlists` `0.261508`, and `in_apple_playlists` `0.105462`. Chart effects are smaller and inconsistent; `in_deezer_charts` is non-significant (epsilon-squared `0.003418`, p `0.201022`).
- **Artist count — weaker:** `artist_count` vs `streams` rho `-0.155424` (95% CI `-0.216821` to `-0.092804`, `n = 952`, FDR significant), with weaker negative associations for `in_spotify_playlists` `-0.111719` and `in_deezer_playlists` `-0.086868`. Group comparisons for artist-count groupings have epsilon-squared values `<= 0.023`.
- **Release month/day:** Effects are smaller than released-year cohorts but present. For `streams`, epsilon-squared is `0.064966` for `released_month` and `0.109606` for `released_day`.
- **Distribution constraints:** `released_year` median is `2022`; the `2020–2023` cohort contains `733` of `953` rows, while older cohorts are very small. `artist_count` is concentrated at `1` (`587`) and `2` (`254`); counts of `4–8` contain only `15`, `5`, `3`, `2`, and `2` rows.
- **Uncertainty/caveats:** The finding labels `released_year` as `monotonic`, but no monotonic-trend statistic or ordered-contrast test is reported. `504` group comparisons were run, with `357` BH-FDR significant, but only `40` rows are disclosed in the summary. Group comparisons report epsilon-squared and p-values but no confidence intervals or group-level descriptive statistics. No multivariable adjustment or interaction testing is reported.

### T3 — Cross-Platform Playlist/Chart Associations (`R3_T3`)

- **Platform indicators vs streams:** All `7` indicators are positively associated with streams and reported FDR-significant. Strongest: `in_spotify_playlists` rho `0.831947` (95% CI `0.811294–0.850525`, `n = 952`), `in_deezer_playlists` `0.739411`, and `in_apple_playlists` `0.667857`.
- **Chart indicators vs streams:** `in_apple_charts` `0.334660`, `in_spotify_charts` `0.255055`, `in_deezer_charts` `0.227719`, and `in_shazam_charts` `0.200553` (`n = 902`). `in_shazam_charts` has a near-zero Pearson correlation `0.024981` (95% CI `-0.040360` to `0.090110`), consistent with a weak monotonic but not linear association.
- **Cross-platform structure:** Playlist indicators are strongly intercorrelated: `in_spotify_playlists` ↔ `in_deezer_playlists` `0.847784`, `in_apple_playlists` ↔ `in_deezer_playlists` `0.804144`, `in_spotify_playlists` ↔ `in_apple_playlists` `0.781280`. Chart–chart pairs are moderate (`rho` about `0.41–0.59`). Playlist–chart pairs are weaker; e.g. `in_spotify_playlists` ↔ `in_spotify_charts` `0.127531`.
- **Scale/coding:** Platform indicators differ by orders of magnitude. Examples: `in_spotify_playlists` min `31`, max `52898`; `in_apple_playlists` `0–672`; `in_deezer_playlists` `0–12367`; `in_spotify_charts` `0–147`; `in_deezer_charts` `0–58`; `in_shazam_charts` `0–1451` with `50` missing.
- **Caveats:** The finding reports no formal test of cross-platform heterogeneity or playlist-vs-chart equality. Strength labels (`strong`, `moderate`, `weak`) are applied without stated thresholds. The FDR family size, method, and adjusted p-values are not documented in the summary. `p_value = 0.0` appears for `27` of `28` rows and should not be read as exactly zero.

### T4 — Stratified Audio-Feature Consistency (`R3_T4`)

- **Scope:** `953` rows; `80` stratum × feature associations (`10` features × `8` strata); `n_strata_usable = 5` of `8`. Consistency thresholds reported: `nontrivial_abs_effect = 0.1`, `consistency_same_sign_share = 0.75`, `consistency_min_strata = 2`, `magnitude_range_threshold = 0.3`, `min_stratum_n = 30`, `min_pair_n = 20`, `fdr_alpha = 0.05`.
- **Strata:** Release-year cohorts: `pre_1980` n `23`, `1980s_1990s` n `26`, `2000s` n `20`, `2010s` n `151`, `2020s` n `733`. Artist-count groups: `solo` n `587`, `duo` n `254`, `ensemble_3plus` n `112`. The three year cohorts below `min_stratum_n = 30` are `pre_1980`, `1980s_1990s`, and `2000s`; the five usable strata are not explicitly named in the finding.
- **Reported flags:** `danceability_%` is `direction_inconsistent`; `speechiness_%` and `mode` are `weak_or_noise`; `key` is `stable` but missingness-sensitive; the remaining continuous features are labeled `stable`.
- **Flag inconsistencies:** `bpm` and `valence_%` have mixed-sign effect vectors with only `3` of `5` entries sharing a sign (`0.60`, below the stated `0.75` same-sign threshold) but are flagged `stable`. `instrumentalness_%` has a reported range from `-0.311408` to `0.015336`, spanning `0.326744`, above the stated `0.3` magnitude-range threshold, yet is flagged `stable`. `valence_%` and `danceability_%` have similar maximum positive effects but different flags.
- **Missing stratum labels:** Effect vectors contain five entries per feature, but the finding does not state which stratum each entry corresponds to. Per-stratum p-values, CIs, and FDR results are not summarized in the finding body despite being listed as artifact columns.
- **Missing key:** `95` of `953` values (`9.97%`) are missing. Per-stratum missing-key counts range from `1/26` to `76/733`. The finding flags `key` as missingness-sensitive but does not isolate the effect of missingness.
- **Planning interpretation:** T4’s core claim—audio-feature/streams associations are mostly weak and not robust—is broadly consistent with T1, but its specific `stable`/`danceability` classification cannot be taken as verified from the supplied summary.

## 5. Cross-Task Synthesis

| Integrated finding | Supporting tasks | What can be concluded | Planning implication |
|---|---|---|---|
| Release year and platform playlist indicators are much more strongly associated with streams than any audio feature. | `T2`, `T3`, `T1` | `released_year` vs streams rho `-0.681517`; playlist indicators vs streams rho `0.667857–0.831947`; largest audio-feature effect `0.137138`. | Prioritize release/platform features for downstream segmentation and modeling rationale; do not prioritize audio features as primary signals on this evidence. |
| Audio-feature associations are weak and not demonstrably robust. | `T1`, `T4` | T1 finds no strong audio association and only `energy_%` as “consistent non-trivial,” driven by charts. T4 flags `danceability_%` as direction-inconsistent and `speechiness_%`/`mode` as weak/noise, but its flags conflict with its own vectors. | Do not claim robust audio drivers. Treat `speechiness_%`/streams and other small effects as candidates for verification only. |
| Release-year associations are strong but outcome-dependent and unevenly supported across cohorts. | `T2`, `T4` | Negative with streams/playlists; positive with several charts; older release cohorts are very small and partly excluded by T4’s `min_stratum_n`. | Model release year as cohorts or nonlinear terms after verification; avoid assuming a single monotonic direction or causal effect. |
| Platform indicators are not independent explanatory variables. | `T3` | Playlist indicators intercorrelate at `0.781–0.848`; chart indicators intercorrelate at about `0.41–0.59`; playlist–chart pairs are weaker. | Downstream feature engineering should avoid treating all seven indicators as independent; use composites, selection, or regularization and check leakage. |
| Missingness and coercion reduce effective denominators and may bias associations. | `T1`, `T2`, `T3`, `T4` | `key` missing `9.97%`; `in_shazam_charts` missing `5.25%`; `streams` has `1` parse failure; pairwise-complete analysis produces varying n. | Preserve denominators; test missingness sensitivity before imputation; document any row exclusion. |
| T3 and T4 conclusions are partly descriptive rather than formally comparative. | `T3`, `T4` | T3 reports no formal platform-heterogeneity test; T4’s consistency flags cannot be reproduced from the summary. | Use T3 tier ordering as descriptive; defer T4 robustness claims until the detailed table is retrieved and reconciled. |

## 6. Task-Plan Recommendations for the Current Responsibility

| Action | Existing task ID(s) | Recommended change | Reason/evidence | Expected task output |
|---|---|---|---|---|
| `Retain` | `T1` | No change. | All `80` audio-feature × outcome pairs were analysed; effect sizes, CIs where applicable, FDR flags, and missingness are reported. | Existing `R3_T1_E01` association table and `R3_T1_E02` heatmap remain the evidence base. |
| `Revise` | `T2` | Either replace the `monotonic` label with a descriptive statement or add an explicit ordered-trend/contrast analysis. Add group-level descriptive statistics and uncertainty for the main outcomes, or state clearly that only epsilon-squared and p-values are available. | `released_year` vs streams is strong, but `monotonic` is asserted without a trend statistic; only `40` of `504` group rows are disclosed; group CIs/descriptives are absent. | Revised T2 summary/finding that states whether release-year evidence supports monotonicity or only cohort differences, with group-level medians/CIs or an explicit limitation. |
| `Retain` | `T3` | No change; carry forward the caveat that platform comparisons are descriptive and the FDR/strength-label details are not documented. | The full `21` cross-platform pairs and `7` indicator-vs-streams associations are reported with CIs, scale ranges, and missingness. | Existing `R3_T3_E01` and `R3_T3_E02` remain the reusable evidence. |
| `Revise` | `T4` | Name the five usable strata; label every effect by stratum; report per-stratum p-values, CIs, and FDR flags; reconcile the classification rule with `bpm`, `valence_%`, `danceability_%`, and `instrumentalness_%`. | Effect vectors are unlabeled; p/CIs/FDR are absent from the summary; several flags conflict with the stated thresholds; only `danceability_%` is called inconsistent despite mixed signs for `bpm` and `valence_%`. | Revised T4 table showing feature × stratum effects with labels, uncertainty, significance flags, and documented consistency rationale. Use `R3_T4_E01` and `R3_T4_E02` as source evidence; their contents were not inspected here. |

No `Add`, `Split`, `Merge`, or `Remove` action is recommended on the supplied evidence.

## 7. Handoff to Subsequent Responsibilities

### Ready to reuse

| Recipient responsibility | Reusable finding or prerequisite | Required Task Agent action | Priority | Source |
|---|---|---|---|---|
| `R4` | Numeric-coded fields require coercion; `streams` has `1` parse failure; `key` has `9.97%` missing and `in_shazam_charts` `5.25%` missing. | Reuse the documented denominators and missingness counts in analysis-ready data decisions; explicitly decide row retention, imputation, or exclusion. | High | `T1`, `T3`, `T4` |
| `R4` | Platform playlist indicators are strongly intercorrelated and have very different scales. | Create composites, transformations, or selection rules; avoid treating all platform indicators as independent raw predictors. | High | `T3` |
| `R5` | Release era and platform playlist/chart tiers are materially associated with popularity outcomes; audio features are weak. | Use release era and platform-presence profiles as segmentation inputs; do not base segments on audio features alone. | High | `T1`, `T2`, `T3` |
| `R7` | `streams` is the central outcome; release year and playlist indicators are stronger candidate features than audio features. | Include release-year and platform indicators as candidate features; test collinearity and leakage; do not expect a strong audio-only predictive signal. | High | `T1`, `T2`, `T3` |
| `R9` | Evidence hierarchy: platform/release associations are stronger than audio associations; chart and stream outcomes diverge for release year. | Frame findings as observational associations and platform engagement correlates, not causal drivers. | High | `T1`–`T4` |

### Verify before relying

| Recipient responsibility | Reusable finding or prerequisite | Required Task Agent action | Priority | Source |
|---|---|---|---|---|
| `R4` | Missingness mechanism for `key` and `in_shazam_charts` is not assessed. | Check whether missingness is related to popularity or platform outcomes before imputing; document the chosen handling. | High | `T1`, `T4` |
| `R5`, `R7` | T4’s `stable`/`weak`/`direction_inconsistent` labels are not reproducible from the summary. | Do not cite T4 robustness labels until the labeled stratum-level effects are retrieved from `R3_T4_E01` and reconciled. | High | `T4` |
| `R7` | T2’s release-year effect is strong but not verified as monotonic. | Verify functional form; encode release year as cohorts or nonlinear terms unless monotonicity is established. | High | `T2` |
| `R7`, `R8` | Platform indicators may be contemporaneous engagement measures and may introduce leakage or collinearity. | Run leakage and collinearity checks before using platform indicators as predictors; compare models with and without them. | High | `T3` |
| `R9` | T3 platform rankings are descriptive; formal heterogeneity and strength thresholds are undocumented. | Qualify platform comparisons as descriptive and avoid claims of statistically established platform differences. | Medium | `T3` |

### Do not assume / avoid duplicating

| Recipient responsibility | Reusable finding or prerequisite | Required Task Agent action | Priority | Source |
|---|---|---|---|---|
| `R5`, `R7` | Audio features are not strong drivers on the supplied evidence. | Do not select audio features as primary signals based solely on R3; the largest reported audio effect is `0.137138`, and T4 robustness is unresolved. | High | `T1`, `T4` |
| `R7` | Platform playlist counts are engagement correlates, not exogenous causal drivers. | Do not interpret playlist inclusion as an intervention or causal lever. | High | `T3` |
| `R9` | Release-year associations are strong but sign-split by outcome and uneven across cohorts. | Avoid causal or uniform “newer songs perform better/worse” claims; specify outcome and cohort limitations. | High | `T2` |
| `R5` | T4’s statement that only `danceability_%` is direction-inconsistent conflicts with mixed signs for `bpm` and `valence_%`. | Do not rely on T4’s specific feature classifications until revised. | High | `T4` |
| `R7`, `R8` | The seven platform indicators are not independent. | Avoid unregularized joint use of all platform indicators without collinearity/leakage checks. | High | `T3` |

## 8. Open Actions and Unresolved Questions

The main same-responsibility revisions are listed in Section 6 and are not repeated here. The following cross-responsibility items remain open.

| ID | Open question/action | Why it matters to planning | Recommended owner/responsibility | Priority |
|---|---|---|---|---|
| `OA1` | Is missingness in `key` or `in_shazam_charts` related to popularity/platform outcomes? | Determines whether pairwise-complete estimates are biased and whether imputation is defensible. | `R4` | High |
| `OA2` | Do release-year and platform associations persist after adjusting for era, artist count, and platform composition? | R3 reports bivariate associations only; later modeling or interpretation should not treat them as independent effects. | `R7`, `R9` | High |
| `OA3` | Are platform-tier differences formally testable, and what FDR family and strength thresholds were used? | Affects whether playlist-vs-chart rankings can be presented as established differences or only descriptive ordering. | `R9` | Medium |

## 9. Artifacts and Reusable Context

All artifact contents were **not inspected** for this synthesis; the paths and descriptions are references supplied by task findings.

| Artifact ID | Task | Path | Purpose | Content status |
|---|---|---|---|---|
| `R3_T1_E01` | `T1` | `output/runs/spotify_plan_01/evidence/R3_T1/audio_feature_outcome_associations.csv` | Complete audio-feature × outcome association table (`80` records; effect size, CI, `n`, FDR flag). | Not inspected; reusable reference. |
| `R3_T1_E02` | `T1` | `output/runs/spotify_plan_01/evidence/R3_T1/audio_feature_association_heatmap.png` | Heatmap of audio-feature × outcome association effect sizes. | Not inspected; visual reference. |
| `R3_T2_E01` | `T2` | `output/runs/spotify_plan_01/evidence/R3_T2/release_artist_group_comparisons.csv` | Complete release-timing and artist-count group comparison table (`504` records). | Not inspected; needed to verify T2 disclosures and group-level comparisons. |
| `R3_T2_E02` | `T2` | `output/runs/spotify_plan_01/evidence/R3_T2/release_year_cohort_distribution.png` | Release-year distribution with cohort boundaries and sample sizes. | Not inspected; visual reference for cohort definitions. |
| `R3_T3_E01` | `T3` | `output/runs/spotify_plan_01/evidence/R3_T3/platform_indicator_associations.csv` | Cross-platform pairwise associations plus indicator-vs-streams associations (`28` records). | Not inspected; reusable reference. |
| `R3_T3_E02` | `T3` | `output/runs/spotify_plan_01/evidence/R3_T3/platform_indicator_scale_summary.csv` | Scale, cardinality, conversion, and missingness summary per platform indicator (`7` records). | Not inspected; reusable reference. |
| `R3_T4_E01` | `T4` | `output/runs/spotify_plan_01/evidence/R3_T4/stratified_audio_associations.csv` | Complete stratum × audio-feature association table (`80` records). | Not inspected; critical for resolving T4 stratum labels, CIs, p-values, and consistency flags. |
| `R3_T4_E02` | `T4` | `output/runs/spotify_plan_01/evidence/R3_T4/stratum_sample_sizes.csv` | Sample sizes and missing-key counts per stratum (`8` records). | Not inspected; supports sample-size and missingness verification. |

## 10. Final Assessment

- **Objective attainment:** R3 has supplied findings for all four planned tasks and has quantified a coherent set of observational associations. The strongest evidence points to release year and platform playlist indicators as the main correlates of streams; audio-feature associations are weak and not robustly established.
- **Remaining coverage gap:** T4’s stratified robustness evidence is not verifiable from the summary because stratum labels, p-values/CIs/FDR results, and the classification rationale are incomplete or inconsistent. T2’s monotonicity claim and group-level uncertainty also require clarification. T3 provides descriptive platform comparisons but no formal heterogeneity test.
- **Readiness:** `Ready with conditions`. The high-level association hierarchy is usable for downstream planning, but downstream agents must not rely on T4’s specific robustness labels until they are reconciled, must not treat release-year effects as monotonic without verification, and must not interpret any R3 result causally.
- **Next planning action:** Revise `T4` to provide labeled stratum-level effects and reconciled consistency flags using `R3_T4_E01` and `R3_T4_E02`; then qualify or test `T2`’s release-year monotonicity claim before downstream encoding or interpretation.
