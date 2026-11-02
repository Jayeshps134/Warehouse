# R6 — Anomaly Detection and Outlier Investigation: Synthesis

## 1. Responsibility Overview

- **Responsibility:** `R6` — Anomaly Detection and Outlier Investigation.
- **Objective:** Detect and investigate unusual songs, artists, or platform patterns; determine whether anomalies reflect data-quality issues, exceptional performance, or distinct musical and engagement profiles.
- **Scope boundary:** Anomaly detection and investigation within the supplied song-level dataset. Predictive model development, model validation, and final domain synthesis belong to `R7`, `R8`, and `R9`.
- **Source/run information:** `data/raw/spotify-songs-2023.csv`, 953 rows × 48 columns; run `spotify_plan_01`.
- **Planned tasks:** `T1` song-level stream/platform outliers; `T2` artist-level anomalies; `T3` audio-profile anomalies; `T4` cross-platform engagement anomalies.
- **Tasks with findings:** All four planned tasks have supplied findings: `R6_T1`–`R6_T4`, each reported as `completed` with `errors: []`. The planned task IDs and finding IDs differ by the supplied `R6_` finding prefix; no substantive planned task or finding is unmatched after that namespace reconciliation.
- **Overall completion status:** Reported execution complete for all four tasks, but no expected deliverables or acceptance criteria were supplied, so formal acceptance cannot be certified.

Coverage sentence: All planned tasks supplied findings, but coverage is partial for `T1`/`T4` verification and weak for `T3` because its anomaly rule labels most of the dataset as anomalous.

## 2. Executive Summary

- `R6` produced four different anomaly views: `T1` flagged 515/953 songs on at least one high-side stream/platform metric; `T2` flagged 161 artist strings but classified 85 as aggregation/naming artifacts and only 10 as plausible exceptional; `T3` flagged 648/953 songs (about 68%) as audio-profile anomalies; `T4` flagged 7/953 songs with a provisional high-chart/low-playlist cross-platform profile.
- The strongest reusable result is `T2`'s finding that `artist(s)_name` is not a canonical artist identifier: 645 full strings, 366 multi-artist rows, 104 ambiguous naming cases, and 85/161 flagged strings judged artifacts. This constrains every downstream artist-level interpretation.
- Material uncertainty remains. `T1` does not report exact thresholds, has a 943 vs 953 row-count inconsistency, and does not test low-direction flags or cross-platform measurement consistency. `T2` leaves 19 mixed artist strings unresolved. `T3`'s fixed `3.5` cutoff produces a near-majority flag without threshold sensitivity or covariance modelling. `T4` does not report its score formula and tests only a negative missingness argument, not alternative coverage explanations.
- No supplied finding reports overlap among the three song-level anomaly mechanisms (`T1`, `T3`, `T4`). A cross-task triangulation step is needed before presenting a small set of robust anomalies.
- Planning consequence: `R6` should be replanned before it is treated as adequately fulfilled. Downstream responsibilities may reuse specific outputs only with caveats: do not treat `T3`'s anomaly flag as rare or validated, do not use artist strings as canonical IDs, and treat `T1`/`T4` exceptional-performance verdicts as provisional.

## 3. Responsibility Completion and Coverage

| Task | Intended output | Findings supplied | Coverage assessment | Planning consequence |
|---|---|---|---|---|
| `T1` | Parsed numeric fields; robust flags for streams and seven platform metrics; extreme-song list; assessment of data-quality vs exceptional performance/measurement. | Yes — `R6_T1`; reported `completed`; `errors: []`. | Partial. Detection and a capped top-25 list are supplied; exact thresholds, full flag table, parse-failure identity, low-side feasibility, and the 943 vs 953 row discrepancy are unresolved; cross-platform measurement consistency is not tested. | `Revise` before using “exceptional performance” as a validated label. |
| `T2` | Artist-string catalog/performance anomalies; driver diagnosis of genuine exceptional cases vs aggregation/naming artifacts. | Yes — `R6_T2`; reported `completed`; `errors: []`. | Substantive. 161 flagged strings with driver counts and top examples; 19 mixed cases remain unresolved and no canonical artist re-run is supplied. | `Revise` with canonical artist normalization/sensitivity while retaining the grouping-risk finding. |
| `T3` | Multivariate atypical audio profiles; most atypical songs; comparison with stream/platform metrics; distinction between distinct musical profiles and data-quality issues. | Yes — `R6_T3`; reported `completed`; `errors: []`. | Partial/over-inclusive. 648/953 flagged at fixed `3.5`; only top 25 listed; comparisons are descriptive medians; no threshold sensitivity or covariance-aware method; per-song labels are rule-based. | `Revise` the anomaly definition before using the flag as an anomaly indicator. |
| `T4` | Within-platform comparable indicators; cross-platform inconsistency detection; assessment of measurement/coverage differences vs exceptional engagement. | Yes — `R6_T4`; reported `completed`; `errors: []`. | Partial. 7/953 flagged with percentile and raw metric evidence; `inconsistency_score` and `streams_presence_gap` formulas are not reported; alternative coverage explanations are untested. | `Revise` formulas/robustness checks and soften the verdict to provisional. |

No planned task is missing a supplied finding, and no supplied finding lacks a corresponding planned task after accounting for the `R6_` prefix.

## 4. Decision-Relevant Findings

### T1 — Song-level extreme outliers (`R6_T1`)

- Parsing on 953 rows: `streams` had 0 missing and 1 parse failure; `in_deezer_playlists` had 0 missing and 0 parse failures; `in_shazam_charts` had 50 missing (5.25%) and 0 parse failures. The other six platform metrics were already numeric.
- All flags were high-direction. Combined flag counts and rates were:

| Metric | Combined flags | % of 953 |
|---|---:|---:|
| `streams` | 102 | 10.70 |
| `in_spotify_playlists` | 128 | 13.43 |
| `in_spotify_charts` | 216 | 22.67 |
| `in_apple_playlists` | 100 | 10.49 |
| `in_apple_charts` | 9 | 0.94 |
| `in_deezer_playlists` | 204 | 21.41 |
| `in_deezer_charts` | 143 | 15.01 |
| `in_shazam_charts` | 330 | 34.63 |

- 515 songs were flagged on at least one metric and 308 on more than one. “Flowers” was extreme on all 8 metrics; “Believer”, “Cold Heart - PNAU Remix”, “Counting Stars”, and “Dakiti” were extreme on 7 of 8. Only the top 25 songs were listed; the complete per-song table is in `R6_T1_E01`.
- No flagged record was missing or a parse failure. The release-year “extreme” rule marked 743/953 records (about 78%) as extreme on each metric (derived from the supplied cross-tab), so that check has limited discriminating power.
- Caveats affecting planning: exact IQR and modified-z thresholds are not reported; `flag_counts.n_songs` = 943 conflicts with the 953-row dataset; the single `streams` parse failure is not named; no low-direction flag was produced; flag rates range from 0.94% to 34.63%, so “extreme” is not comparable across platforms. The verdict `exceptional_performance` rests on absence of missingness/parse failures and partial release-year overlap, not on a positive measurement-consistency test.

### T2 — Artist-level anomalies (`R6_T2`)

- `artist(s)_name` produced 645 distinct full strings across 953 rows; 366 rows were multi-artist records. Full strings were treated as entities, not split into canonical artists.
- 161 artist strings were flagged: 52 catalog-size only, 57 performance only, and 52 both. Driver classifications were 85 `aggregation/naming artifact`, 47 `plausible but concentrated (one/few songs)`, 19 `mixed`, and 10 `plausible exceptional catalog/performance`.
- Largest catalog strings were all flagged: Taylor Swift (34 songs), The Weeknd (22), Bad Bunny (19), SZA (19), Harry Styles (17). Four of these five were classified `mixed`; Harry Styles was classified plausible exceptional.
- The 10 plausible exceptional strings were Adele, Arctic Monkeys, BLACKPINK, Harry Styles, IVE, Joji, Lizzo, NewJeans, Olivia Rodrigo, and Steve Lacy.
- The 85 artifact cases were dominated by collaboration strings such as `Post Malone, Swae Lee`, `Justin Bieber, The Kid Laroi`, and `Drake, WizKid, Kyla`, plus base-name substring matches and mojibake/encoding corruption. The substring rule means artifact labels indicate grouping risk, not proof that every song in a base artist string is misattributed.
- 104 artist strings appeared in `ambiguous_naming_cases`. The 19 mixed cases include prominent strings such as Taylor Swift, The Weeknd, Bad Bunny, SZA, Drake, Ed Sheeran, Eminem, Coldplay, and Billie Eilish; these could not be cleanly separated into genuine broad success versus collaboration/string grouping effects.
- Planning implication: artist strings are not canonical entities. The 10 plausible exceptional and 47 concentrated cases are candidate artist anomalies; the 85 artifact and 19 mixed cases require caveats or a canonicalization sensitivity analysis.

### T3 — Atypical audio profiles (`R6_T3`)

- 953 songs were scored on eight numeric audio features; 0 songs were excluded for missing usable audio. The method was a robust per-feature z-score Euclidean norm with a fixed anomaly threshold of `3.5`, not a full covariance-aware Mahalanobis distance.
- 648 of 953 songs (about 68.0%) were flagged as anomalies. The flag is therefore too broad to serve as a rare-anomaly indicator without recalibration.
- The top 25 atypical songs are dominated by unusually high `instrumentalness_%`; the top eight ranks have instrumentalness z-scores from about 38.6 to 57.6. Other top cases are driven by high `speechiness_%` or `liveness_%`. Examples include “Alien Blues”, “METAMORPHOSIS”, “Poland”, “Forever”, and “Static”.
- Descriptive median comparisons showed flagged songs had lower median `streams` than the rest (284,802,848.5 vs 302,134,007.5), lower Spotify-chart medians (2 vs 5), lower Apple-chart medians (32 vs 50), and lower Shazam-chart medians (2 vs 6), while having higher Spotify-playlist medians (2,227.5 vs 2,110) and Deezer-playlist medians (47.5 vs 36). No significance tests or effect sizes were reported.
- Data-quality checks: 60 of 648 flagged songs had missing `key` (dataset total 95/953); 0 had missing `mode`; no implausible percentage audio values were found. `bpm` plausibility was not checked. Encoding corruption appears in some track/artist strings but was not treated as an anomaly driver.
- All supplied per-song conclusions were labeled `distinct_musical_profile` by a rule-based/templated process; no independent validation is reported.
- Planning implication: the top-tail audio profiles are usable as qualitative candidates, but the `648/953` flag should not be carried forward as a validated anomaly label.

### T4 — Cross-platform engagement anomalies (`R6_T4`)

- The analysis built within-platform average-rank percentiles for seven platform metrics plus `streams`, scored songs on a composite inconsistency score, and flagged 7/953 songs (0.73%) at a modified z-score threshold of `3.5`. All seven carry the direction label `high_cross_platform_dispersion`.
- Flagged songs: “What Was I Made For?”, “Rush”, “S91”, “Barbie World”, “TULUM”, “Super Shy”, and “New Jeans”. All had 7 platforms available, no Shazam missingness, and no Deezer parse failure.
- All seven had negative `streams_presence_gap` values. A derived pattern from the supplied percentiles is high chart presence (roughly 0.66–0.998 across Spotify/Apple/Deezer/Shazam charts, with some exceptions) and comparatively low playlist inclusion, most sharply on Spotify playlists (0.004–0.320) and Deezer playlists (0.084–0.661).
- The reported verdict was `genuinely_unusual_engagement`, based on the fact that flagged songs were not over-represented among missing or parse-failure rows. The `inconsistency_score` construction and the `streams_presence_gap` formula are not reported, and alternative coverage explanations such as genre/region/editorial-playlist differences are untested.
- Planning implication: treat the seven songs as provisional cross-platform profile candidates, not as validated exceptional-engagement cases until the score formula and alternative explanations are checked.

## 5. Cross-Task Synthesis

| Integrated finding | Supporting tasks | What can be concluded | Planning implication |
|---|---|---|---|
| Shared parsing/missingness baseline is consistent across tasks. | `R6_T1`, `R6_T2`, `R6_T3`, `R6_T4` | `streams`: 0 missing, 1 parse failure; `in_shazam_charts`: 50 missing, 0 parse failures; `in_deezer_playlists`: 0 missing/0 parse failures. These quality flags are reusable. | Do not re-derive the same parsing checks; preserve the missing/parse-failure flags in all downstream anomaly and feature work. |
| The three song-level anomaly mechanisms do not converge into one reported anomaly set. | `R6_T1`, `R6_T3`, `R6_T4` | `T1` flags 515 high-side stream/platform songs; `T3` flags 648 audio-profile songs; `T4` flags 7 cross-platform inconsistent songs. No overlap analysis is supplied, and `T3`’s near-majority flag makes overlap likely but not informative without recalibration. | Add a triangulation task after `T3` is revised; keep the three anomaly definitions separate until overlap is tested. |
| Absence of missingness/parse failures is not sufficient to establish exceptional performance. | `R6_T1`, `R6_T4` | Both `T1` and `T4` use negative quality checks to support performance/engagement interpretations. `T1` shows platform flag rates from 0.94% to 34.63%; `T4` does not test alternative coverage explanations. | Revise verdicts to distinguish “not attributable to missingness/parse failure” from “established exceptional performance.” |
| Artist-string aggregation risk affects every artist-level interpretation. | `R6_T2` with artist labels in `R6_T1`, `R6_T3`, `R6_T4` | 366 multi-artist rows, 104 ambiguous naming cases, 85/161 flagged artist strings classified as artifacts. Collaborations and mojibake appear in top anomaly lists. | Do not treat artist strings as canonical; downstream artist-level use requires normalization or explicit string-level caveats. |
| Audio atypicality is not the same as high engagement. | `R6_T3` | The 68%-flagged audio group has slightly lower median streams and lower chart medians than the rest; the anomaly set is broad and dominated by zero-inflated instrumentalness. | Separate audio-profile typology from success-anomaly detection; do not use `T3`’s flag as an exceptional-performance proxy. |

## 6. Task-Plan Recommendations for the Current Responsibility

| Action | Existing task ID(s) | Recommended change | Reason/evidence | Expected task output |
|---|---|---|---|---|
| `Revise` | `T1` | Specify exact IQR/modified-z thresholds and MAD fallback; reconcile 943 vs 953; identify the `streams` parse-failure record; test whether low-side fences are feasible; provide the complete flagged-song table or an explicit artifact link; restrict the verdict to “not attributable to missingness/parse failure” unless measurement consistency is tested. | Thresholds are not fully reproducible; row count conflicts; no low-direction flags; release-year rule labels ~78% of records extreme; measurement-consistency half is incomplete. | Reproducible song-outlier table with explicit quality and measurement caveats. |
| `Revise` | `T2` | Add canonical artist normalization or collaboration splitting as a sensitivity analysis; reclassify the 161 string-level flags under canonical IDs; resolve the 19 mixed and 10 plausible-exceptional cases; preserve the ambiguous-name dictionary and mojibake warnings. | `artist(s)_name` is not canonical; 85/161 are artifacts and 19 remain mixed, so genuine artist anomalies are not fully separated. | String-level and canonical-level artist anomaly classifications with sensitivity results. |
| `Revise` | `T3` | Replace the fixed `3.5` overbroad flag with a calibrated threshold or target anomaly rate; report threshold sensitivity; check zero-inflated `instrumentalness_%` explicitly; consider covariance-aware scoring; add `bpm` plausibility; provide a defensible ranked top tail; stop labeling all flagged songs as distinct profiles without support. | 648/953 flagged (~68%) is not a usable rare-anomaly set; no sensitivity analysis; per-song labels are rule-based. | A calibrated atypical-audio set with a manageable top tail and sensitivity evidence. |
| `Revise` | `T4` | Report the `inconsistency_score` and `streams_presence_gap` formulas; decompose each flagged song into contributing platform components; test robustness to normalization, threshold, and tie handling; test alternative coverage explanations; soften the verdict to provisional until verified. | The formula is missing; the verdict rests only on absence of missing/parse failures; alternative explanations are untested. | Provisional cross-platform profile candidates with decomposed evidence and explicit unresolved alternatives. |
| `Add` | None (proposed `T5`) | Question: “Which songs are flagged by more than one anomaly mechanism after quality and naming artifacts are accounted for, and what distinguishes them?” Description: join per-song flags from `R6_T1_E01`, revised `T3` output, and `R6_T4_E01` on track/artist/year with duplicate checks; compute intersection counts; list multi-flag songs; annotate with `T2` naming ambiguity and missing/parse flags; classify as exceptional performance, distinct audio profile, cross-platform inconsistency, or unresolved. | No supplied finding reports overlap; anomaly definitions differ; `T3` is overbroad. | A small prioritized multi-mechanism anomaly set, or evidence that no robust overlap survives. |

No task is recommended for `Remove`, `Merge`, or `Split`: each planned task covers a distinct anomaly mechanism, and the central problems are calibration and missing reporting rather than duplicated scope.

## 7. Handoff to Subsequent Responsibilities

### Ready to reuse

| Recipient responsibility | Reusable finding or prerequisite | Required Task Agent action | Priority | Source |
|---|---|---|---|---|
| `R7` — Develop predictive models | Parsing/missingness baseline: `streams` 1 parse failure; `in_shazam_charts` 50 missing; `in_deezer_playlists` 0 parse failures; platform metrics have very different scales. | Reuse these as explicit quality covariates or exclusion flags; do not re-derive them inconsistently. | High | `R6_T1`, `R6_T4` |
| `R7`, `R9` | `artist(s)_name` is not canonical: 645 strings, 366 multi-artist rows, 104 ambiguous naming cases. | Preserve the warning; use `artist_count` and string-level flags; require normalization before any canonical artist-level claim. | High | `R6_T2` |
| `R9` — Interpret findings | `T3`’s audio anomaly flag covers 648/953 songs (~68%) at `3.5`. | Treat this as evidence that the flag is broad and rule-based, not as a rare-anomaly result; do not present it as an exceptional-song list. | High | `R6_T3` |

### Verify before relying

| Recipient responsibility | Reusable finding or prerequisite | Required Task Agent action | Priority | Source |
|---|---|---|---|---|
| `R7` | `T1` extreme-song candidates and `T2` plausible artist cases may be useful positive examples. | Retrieve `R6_T1_E01`/`R6_T1_E02` and the `T2` artifacts; verify thresholds, row discrepancy, and canonical artist status before using them as labels or examples. | High | `R6_T1`, `R6_T2` |
| `R7`, `R8` | Revised `T3` audio-profile output may be usable as a feature or segmentation input. | Verify threshold sensitivity, covariance/feature-tail treatment, and prevalence before using any anomaly flag in modelling. | High | `R6_T3` |
| `R8` — Assess model performance | If `T4` percentiles or flags are used as features, full-sample percentile construction could introduce distributional leakage. | Verify whether the indicators were computed using the full sample and whether the `T4` formulas are fixed and reproducible; otherwise exclude them from validation-sensitive features. | High | `R6_T4` |
| `R9` | The seven `T4` songs are provisional high-chart/low-playlist candidates. | Verify the score formula, component decomposition, normalization robustness, and alternative coverage explanations before using them in a final narrative. | Medium | `R6_T4` |

### Do not assume / avoid duplicating

| Recipient responsibility | Reusable finding or prerequisite | Required Task Agent action | Priority | Source |
|---|---|---|---|---|
| `R7` | `T3`’s anomaly flag is near-majority and not a rare event. | Do not use it as a rare-event target or a validated anomaly label; if needed, use only the revised, calibrated top tail. | High | `R6_T3` |
| `R7`, `R9` | `T1` and `T4` call songs exceptional/genuinely unusual based partly on absence of missingness. | Do not state exceptional performance or causal engagement as established; frame as candidate patterns pending measurement-consistency checks. | High | `R6_T1`, `R6_T4` |
| `R7`, `R9` | Artist-string grouping is known to create artifacts. | Do not treat `artist(s)_name` as a canonical artist ID or repeat the same string-level aggregation without normalization. | High | `R6_T2` |
| `R7`, `R8` | Broad univariate anomaly detection has already been attempted and is affected by calibration problems. | Avoid duplicating the same anomaly sweep; build only on revised definitions or retrieve the exact existing artifacts. | Medium | `R6_T1`, `R6_T3` |

## 8. Open Actions and Unresolved Questions

| ID | Open question/action | Why it matters to planning | Recommended owner/responsibility | Priority |
|---|---|---|---|---|
| `O1` | Resolve the `T1` 943 vs 953 discrepancy, exact thresholds, low-side flag feasibility, and identity of the single `streams` parse failure. | Determines whether `T1`’s 515-song candidate set and its exceptional-performance label are acceptable. | `R6` Task Agent / `T1` revision | High |
| `O2` | Which artist-string anomalies remain after canonical artist normalization or collaboration splitting? | Resolves the 19 mixed and 85 artifact classifications and affects downstream artist-level use. | `R6` Task Agent / `T2` revision | High |
| `O3` | What calibrated audio-anomaly threshold yields a usable rare set, and does it survive covariance and threshold sensitivity checks? | The current 648/953 flag makes `T3` non-discriminating and unsafe as an anomaly feature. | `R6` Task Agent / `T3` revision | High |
| `O4` | What are the `T4` `inconsistency_score` and `streams_presence_gap` formulas, and do the seven songs survive normalization and coverage checks? | Determines whether the high-chart/low-playlist profile is genuine or a measurement/coverage artifact. | `R6` Task Agent / `T4` revision | High |
| `O5` | Do revised `T1`, calibrated `T3`, and `T4` flags converge on a small set of multi-mechanism anomalies? | No overlap is reported; triangulation is needed to prioritize robust anomaly findings. | `R6` Task Agent / proposed `T5` | Medium |

## 9. Artifacts and Reusable Context

All artifact contents below were **not inspected** for this synthesis; they are retained as pointers for targeted follow-up. The raw dataset is `data/raw/spotify-songs-2023.csv` (953 × 48).

| Artifact ID | Path | Purpose / contents as described | Inspection status |
|---|---|---|---|
| `R6_T1_E01` | `output/runs/spotify_plan_01/evidence/R6_T1/song_outlier_flags.csv` | Complete long-format per-song outlier flag table for all songs and eight metrics; 7,624 records. | Not inspected |
| `R6_T1_E02` | `output/runs/spotify_plan_01/evidence/R6_T1/outlier_quality_coincidence.csv` | Outlier-flag cross-tab against missingness, parsing failures, and release-year extremes; 16 records. | Not inspected |
| — | `output/runs/spotify_plan_01/evidence/R6_T2/artist_level_summary.csv` | Artist-string summary used for catalog-size and aggregate-performance flags. | Not inspected |
| — | `output/runs/spotify_plan_01/evidence/R6_T2/flagged_artist_drivers.csv` | Flagged artist drivers and naming/aggregation classifications. | Not inspected |
| `R6_T3_E01` | `output/runs/spotify_plan_01/evidence/R6_T3/audio_anomaly_scores.csv` | Complete per-song audio anomaly score and flag table; 953 records. | Not inspected |
| `R6_T3_E02` | `output/runs/spotify_plan_01/evidence/R6_T3/flagged_song_audio_platform_comparison.csv` | Flagged-vs-rest comparison on audio features, streams, and platform metrics; 5,184 records. | Not inspected |
| `R6_T4_E01` | `output/runs/spotify_plan_01/evidence/R6_T4/cross_platform_indicators.csv` | Per-song within-platform percentile indicators, inconsistency score/flag, and missingness flags; 953 records. | Not inspected |
| `R6_T4_E02` | `output/runs/spotify_plan_01/evidence/R6_T4/flagged_song_platform_metrics.csv` | Long-format raw/parsed values, percentiles, and scale bounds for the seven flagged songs; 49 records. | Not inspected |

## 10. Final Assessment

- **Objective attainment:** Partial. `T1` produced candidate song-level stream/platform extremes; `T2` established that artist-string grouping creates substantial artifacts; `T3` produced an overbroad audio-anomaly set; `T4` produced seven provisional cross-platform profile candidates. No formal acceptance criteria were supplied, so completion cannot be formally certified.
- **Remaining coverage gap:** A calibrated audio-anomaly definition, canonical artist resolution, `T1` reproducibility and measurement-consistency checks, `T4` formula/robustness checks, and cross-task anomaly triangulation remain outstanding.
- **Readiness:** `Needs same-responsibility replanning`. The current task plan requires revisions to `T1`–`T4` and an added triangulation task before `R6`'s objective is adequately fulfilled.
- **Next planning action:** Replan `R6`, starting with `T3`'s anomaly calibration and then adding `T5` to determine whether any multi-mechanism anomaly set survives after quality, measurement, and artist-naming caveats are applied.
