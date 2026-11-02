# R8 — Model Evaluation and Validation: Responsibility Synthesis

## 1. Responsibility Overview

- **Responsibility:** `R8` — Model Evaluation and Validation (run `spotify_plan_01`).
- **Objective:** Assess predictive performance, robustness, overfitting, leakage risk, and generalization of R7 models; compare against appropriate baselines; account for limitations from observational platform metrics and data coverage.
- **Scope boundary:** Evaluation of models produced under `R7`. No new model families or outcome definitions, no interpretation/insight narrative (that belongs to `R9`).
- **Planned tasks:** `T1` (candidate vs baseline with consistent validation protocol), `T2` (overfitting and resampling stability), `T3` (target- and group-leakage audit with leakage-mitigated re-evaluation), `T4` (subgroup and data-coverage generalization).
- **Coverage:** all four planned tasks match supplied findings exactly (`R8_T1`, `R8_T2`, `R8_T3`, `R8_T4`), each reported `completed` with `errors: []`; no unmatched planned tasks or unmatched findings.
- **Evaluation objects:** two regression outcomes — `streams` (declared `log1p` transform for fitting) and `in_spotify_playlists` (`transform: none`) — each with 40 predictors, two fitted candidates (`streams_random_forest_alternative`, `streams_ridge_baseline`; `platform_outcome_random_forest_alternative`, `platform_outcome_poisson_baseline`) plus simple `baseline_mean` / `baseline_median` references.

## 2. Executive Summary

**Established.** On both evaluated outcomes the random-forest candidates beat simple mean/median baselines by a wide margin (`streams` R² 0.3755 vs −0.1514; `in_spotify_playlists` R² 0.4330 vs −0.0088), with lower RMSE and MAE, and that advantage survives repeated cross-validation, learning curves, and artist-/track-grouped splits. The two non-forest candidates (`streams_ridge_baseline` R² −0.1243; `platform_outcome_poisson_baseline` R² −0.2999) are at or below a constant-mean predictor. The seven contemporaneous platform metrics were audited as high target-leakage risk and were already absent from R7 predictors, so no such leakage enters the reported models.

**Incomplete or uncertain.** The leading models overfit substantially (train-to-validation R² gap 0.4177 and 0.4472) and performance is concentrated in recent releases (`2020+`) and complete records; older cohorts, `2000-2009`, and `in_shazam_charts`-missing records are unreliable. The leakage-mitigated arm of `T3` was degenerate (`n_predictors_full` = `n_predictors_mitigated` = 40, `removed_high_risk_features: []`), so the *magnitude* of leakage inflation was never measured. The reporting scale of `streams` RMSE/MAE (≈10⁸–10⁹) is unresolved against the declared `log1p` fitting transform, and no confidence intervals or significance tests exist anywhere.

**Can downstream proceed?** Yes for `R9`, provided model-performance claims are stated as fold-level descriptive estimates against baselines, restricted to `2020+`/complete-record scope where subgroup claims are made, and do not assert that leakage was quantitatively controlled.

**Most important plan changes.** `T1` must state outcomes as co-primary and report the metric scale; `T2` must document the overfitting/instability flag rule; `T3` must replace the no-op mitigation contrast with an explicit leakage-inflation diagnostic or a narrowed coverage statement; `T4` must apply reliability screening at fold level; one verification task (`T5`) should resolve the `streams` metric scale and target-provenance conflict.

## 3. Responsibility Completion and Coverage

| Task | Intended output | Findings supplied | Coverage assessment | Planning consequence |
|---|---|---|---|---|
| `T1` | Candidate-vs-baseline comparison with outcome-appropriate metrics and validation uncertainty for "the chosen outcome" | `R8_T1` | Metrics, fold variability, and baseline comparison fully supplied, but for two outcomes rather than one designated outcome; metric scale not stated | Revise: name outcomes as co-primary and state metric scale |
| `T2` | Overfitting and resampling stability per model and per metric | `R8_T2` | Substantively covered (15-fold train/validation gaps, 24 learning-curve fits); flag thresholds/rules not reported | Revise: require the decision rule behind the flags |
| `T3` | Target-leakage audit, leakage-mitigated re-evaluation, grouped vs random split comparison | `R8_T3` | Audit and grouped-split evaluation covered; the with/without-leaky-feature contrast is a no-op (identical 40-feature sets); fold counts asymmetric (15 vs 5) | Revise: add an executable inflation diagnostic or narrow the coverage claim |
| `T4` | Subgroup generalization and data-coverage reliability with sample sizes | `R8_T4` | Three subgroup families with n and reliability flags; reliability judged on full subgroup n, not held-out per-fold n; `2000-2009` R² based on 14 folds, unexplained | Revise: fold-level reliability criterion and explicit limited-evidence labels |

## 4. Decision-Relevant Findings

### `T1` — Candidate vs baseline comparison (`R8_T1`)

- Protocol: repeated 5-fold CV × 3 repeats, `random_state=42`, `total_folds=15`, `held_out_test_size=0.2`, `n_fold_records=360`. R7 artifacts were **not** re-scored on a single held-out set; models were refit inside each fold with R7 hyperparameters. `primary_metric` = R².
- `streams`: `streams_random_forest_alternative` R² 0.3755 (SD 0.0518) vs best baseline `baseline_mean` −0.1514 (SD 0.0407); RMSE 445,300,717.51 vs 605,306,149.66; MAE 262,414,644.36 vs 368,044,383.73 (`baseline_median`).
- `in_spotify_playlists`: `platform_outcome_random_forest_alternative` R² 0.4330 (SD 0.0681) vs `baseline_mean` −0.0088 (SD 0.0097); RMSE 5,840.84 vs 7,833.30; MAE 3,399.59 vs 4,239.99 (`baseline_median`).
- Which simple baseline wins depends on metric: `baseline_mean` best for RMSE and R², `baseline_median` best for MAE, in both outcomes.
- `streams_ridge_baseline` mean R² −0.1243 (fold range −0.4939 to 0.0046); `platform_outcome_poisson_baseline` mean R² −0.2999 with SD 0.9941 and minimum −2.8106 — one or more badly performing folds.
- Usable for: headline "models beat baselines" claim and quantified lift. Not established: which outcome is primary, and the scale on which `streams` errors are expressed.

### `T2` — Overfitting and resampling stability (`R8_T2`)

- Gap convention `gap_mean = mean_train − mean_validation`; for R² a positive gap means validation R² fell below train.
- `streams_random_forest_alternative` R² train 0.7932 → validation 0.3755, gap 0.4177 (SD 0.0635); `platform_outcome_random_forest_alternative` train 0.8802 → validation 0.4330, gap 0.4472 (SD 0.0731). RMSE/MAE gaps are large and negative throughout (e.g. streams RF MAE gap −128,553,670.15).
- `streams_ridge_baseline` R² gap only 0.0825 but both train (−0.0418) and validation (−0.1243) are below a constant-mean reference.
- Learning curves (first repeat only, 5 folds, fractions 0.25/0.5/0.75/1.0): both ridge-type/`poisson` gaps shrink sharply with training size (ridge R² gap 0.6447 → 0.0774), while both random-forest gaps stay large and roughly flat (streams RF R² gap 0.4938 → 0.4258). Interpretation: RF deficit is variance/sample-size-limited, not a small-sample artefact that disappears with more data.
- Flag summary: `overfitting_signal: true` in 10 of 12 model-metric rows (false only for ridge `rmse`/`mae`); `instability_signal: true` in 2 of 12 (`streams_ridge_baseline` R², `platform_outcome_poisson_baseline` R²). **The rule/threshold behind these flags is not reported**, so the flags cannot be independently audited.
- Validation SD exceeds train SD in every row, consistent with limited test-fold size (~190 rows/fold).
- Usable for: a defensible "material overfitting in the selected models" caveat. Not established: a formal overfitting threshold or a reduced-predictor/regularization comparison.

### `T3` — Leakage audit and grouped-split re-evaluation (`R8_T3`)

- 47 features classified: 7 `high` risk — `in_spotify_playlists`, `in_spotify_charts`, `in_apple_playlists`, `in_apple_charts`, `in_deezer_playlists`, `in_deezer_charts`, `in_shazam_charts` — all recorded `in_r7_predictors: false`; 3 `low` (`artist_count`, `artist_count_is_group`, `release_age`); 37 `none` (audio, audio-derived, release-timing features).
- **Degenerate mitigation arm:** `n_predictors_full = n_predictors_mitigated = 40`, `removed_high_risk_features: []`, all `leakage_mitigated_minus_full` deltas 0.0 or floating-point noise (5.96e-08 MAE, 5.55e-17 R²). Consequence: no empirical estimate of how much the seven platform metrics would have inflated performance exists; the finding establishes exclusion only.
- Grouped CV (`GroupKFold`, 5 folds, single repeat) vs 15-fold random CV, `n_fold_records=480`:
  - `streams_random_forest_alternative`: R² 0.3646 (artist) and 0.3704 (track) vs 0.3755 random; deltas −0.0110 / −0.0051, non-material.
  - `platform_outcome_random_forest_alternative`: R² 0.4219 / 0.4257 vs 0.4330; deltas −0.0112 / −0.0073, non-material.
  - `streams_ridge_baseline`: R² −0.1345 / −0.1873 vs −0.1243; deltas −0.0102 / −0.0631 flagged material (both degradations).
  - `platform_outcome_poisson_baseline`: R² −0.1049 / −0.0377 vs −0.2999; deltas +0.1950 / +0.2622 flagged material *improvements*, but still negative under every split; `main_conclusions` reports only the two degradations.
- Group structure: `streams` target has 1 missing value (groups built on 952 rows; 644 artists, max 34; 942 tracks, max 2); `in_spotify_playlists` groups on 953 rows (645 artists; 943 tracks). Group-leakage exposure is concentrated in repeated artists, not repeated tracks.
- Usable for: "leading models are not materially driven by artist/track repetition; the seven risky platform metrics were excluded." Not established: leakage-inflation magnitude, and like-for-like comparison of grouped vs random deltas (15 folds vs 5 folds).

### `T4` — Subgroup and data-coverage generalization (`R8_T4`)

- 11 subgroups in 3 families; `n_fold_records=1980`; `min_n_threshold=30` applied to **full** subgroup n. Only `release_timing / 2000-2009` (n = 20) flagged `insufficient_sample`.
- Subgroup sizes: `pre-2000` 49, `2000-2009` 20, `2010-2019` 151, `2020+` 733; `multi_song_artist` 412 / `single_appearance_artist` 541; `key_missing` 95 / `key_present` 858; `shazam_missing` 50 / `shazam_present` 903; `complete_records` 817. Held-out per-fold n: `pre-2000` 9.6–9.8, `shazam_missing` 10.0, `key_missing` 19.0, `2000-2009` 4.0.
- `streams` RF R²: positive for `2020+` 0.3263, `multi_song_artist` 0.3915, `single_appearance_artist` 0.3470, `key_missing` 0.3407, `key_present` 0.3777, `shazam_present` 0.4081, `complete_records` 0.4120; negative for `pre-2000` −0.0430, `2010-2019` −0.1813, `2000-2009` −1.8356, `shazam_missing` −1.0626. Ridge R² negative in all 11 subgroups.
- `in_spotify_playlists` RF R²: positive in 7 of 11 (best `multi_song_artist` 0.5170, `complete_records` 0.4597, `shazam_present` 0.4504); negative for `pre-2000` −0.0492, `2000-2009` −4.9994, `key_missing` −0.1147, `shazam_missing` −0.4815. Poisson positive only for `multi_song_artist` (0.1132).
- Largest reported degradation gaps: playlists Poisson release-timing gap 10.7988; streams ridge release-timing gap 2.9368; streams RF platform-availability gap 1.4746.
- Caveats in the finding: reliability threshold ignores that several "reliable" subgroups were evaluated on ~10–19 held-out rows per fold with very wide fold spreads (e.g. `pre-2000` ridge streams R² range −24.2416 to 0.0208; playlists `pre-2000` Poisson R² min −142.5694); R² computed on 14 folds for `2000-2009` (reason unstated); no combined-condition strata (e.g. missing `key` **and** missing `in_shazam_charts`).
- Usable for: scoping where predictions can be trusted (recent releases, complete records) and where they cannot. Not established: reliability of small-subgroup point estimates; generalization beyond the single-condition strata evaluated.

## 5. Cross-Task Synthesis

| Integrated finding | Supporting tasks | What can be concluded | Planning implication |
|---|---|---|---|
| Random-forest candidates beat all simple baselines on both outcomes, with positive mean R² and lower RMSE/MAE | `R8_T1`, `R8_T3`, `R8_T4` | A usable predictive signal exists for both outcomes at the aggregate level | Retain as the core reusable result for `R9`; do not re-run baseline comparisons |
| The two non-forest candidates are at or below a constant-mean predictor | `R8_T1`, `R8_T2`, `R8_T4` | Ridge (`streams`) and Poisson (`in_spotify_playlists`) provide no demonstrated lift over trivial baselines | `R9` should not present them as competitive; no redesign needed within `R8` |
| Leading models overfit materially, and the gap does not close as training data grows | `R8_T2` (with `R8_T1` validation levels) | Positive validation performance coexists with substantial variance-driven overfitting at n≈953 with 40 predictors | `R9` must state validation, not training, performance; reduced-predictor testing remains untested |
| Artist/track-grouped CV barely changes leading-model performance | `R8_T2` (instability flags false for RF), `R8_T3` (ΔR² ≤ 0.011) | Group leakage from repeated artists is not a material driver of the RF results | `R9` can state model performance is robust to repeated-artist/track structure without re-analysis |
| Target-leakage risk was classified but its performance impact never measured | `R8_T3` (degenerate mitigated arm) with `R8_T1`/`R8_T2` identical 40-predictor sets | Absence of the seven platform metrics is documented; the inflation they would cause is unknown | Evidence supports "features excluded", not "leakage quantified"; plan revision or explicit non-assessment |
| Performance concentrates in recent releases and complete records | `R8_T4` with `R8_T1` aggregate levels | Aggregate R² is partly a `2020+` (733 of 953 rows) and complete-record effect | Subgroup claims in `R9` must be scoped; older cohorts are not shown to be predictable |
| All four tasks report `streams` errors at ≈10⁸–10⁹ despite declared `log1p` fitting | `R8_T1`, `R8_T2`, `R8_T3`, `R8_T4` | Reporting scale/back-transform status is undocumented, so absolute error magnitudes are ambiguous | Cross-cutting verification needed before quoting error magnitudes downstream |

## 6. Task-Plan Recommendations for the Current Responsibility

| Action | Existing task ID(s) | Recommended change | Reason/evidence | Expected task output |
|---|---|---|---|---|
| Revise | `T1` | Replace "the chosen outcome" with both evaluated outcomes as co-primary (`streams`, `in_spotify_playlists`); require explicit labelling of the metric scale (original count scale vs `log1p`) and of the fold set used | `R8_T1` reports two outcomes; question presumes one; scale unstated while magnitudes are ~10⁸ | Metric table with per-outcome primary metric, scale labels, and no "chosen outcome" ambiguity |
| Revise | `T2` | Add the requirement to report the threshold/rule behind `overfitting_signal` and `instability_signal`, and to state whether the declared `held_out_test_size: 0.2` was actually scored | `R8_T2`: flags true in 10/12 and 2/12 rows with no documented rule; held-out set declared but not shown used | Auditable flag definitions plus an explicit held-out-scoring statement |
| Revise | `T3` | Replace the no-op mitigation contrast with a concrete diagnostic: fit the leading RF candidate per outcome once with the seven high-risk platform metrics included and report the delta as an inflation reference; keep grouped-split results and label the 15-vs-5 fold asymmetry | `R8_T3`: `n_predictors_full` = `n_predictors_mitigated` = 40, `removed_high_risk_features: []`, deltas 0.0/noise | A quantified inflation magnitude (upper-bound reference) alongside the existing audit and grouped-split table |
| Revise | `T4` | Apply reliability screening to held-out per-fold n (or report both criteria); explicitly mark `shazam_missing` (per-fold n 10.0), `pre-2000` (9.6–9.8), `key_missing` (19.0) as limited-evidence; state why `2000-2009` R² uses 14 folds | `R8_T4`: `min_n_threshold=30` on full subgroup n; wide fold spreads in exactly the small subgroups; unexplained 14-fold R² cells | Subgroup table with fold-level n and explicit limited-evidence flags |
| Add | — (proposed `T5`) | Question: "Are `streams` performance metrics on the original count scale, and does the target's dtype/uniqueness reconcile with the profile?" Executable description: inspect `R8_T1_E01` and `R8_T2_E01` fold-level values and the run's target-preparation records to determine reported scale, back-transform status, and target row/unique counts; report findings only, no model refitting | All four findings show ≈10⁸–10⁹ `streams` errors under declared `log1p` fitting; `R8_T3` records profile conflict (`string`/949 unique vs `float64`/948 unique/1 missing) | Short verification note stating reported scale, back-transform status, and reconciled target counts that `T1`–`T4` magnitudes can cite |
| Retain | `T1`–`T4` | Keep the shared protocol (repeated 5×3 CV, `random_state=42`, 15 folds, RMSE/MAE/R², both outcomes) in any revision | Protocol is consistent across `R8_T1`–`R8_T4`, which is why cross-task comparison is possible | Revised outputs directly comparable with existing results |

If revisions are not executed, the current evidence remains sufficient for a scoped handoff with the caveats in Section 7; the `T5` verification is the only addition that materially affects how `streams` numbers can be quoted.

## 7. Handoff to Subsequent Responsibilities

### Ready to reuse

| Recipient responsibility | Reusable finding or prerequisite | Required Task Agent action | Priority | Source |
|---|---|---|---|---|
| `R9` | Both random-forest candidates beat mean/median baselines: `streams` R² 0.3755 vs −0.1514; `in_spotify_playlists` R² 0.4330 vs −0.0088, with lower RMSE/MAE | Reuse as the headline model-performance result; do not re-run baseline comparisons | High | `R8_T1` |
| `R9` | `streams_ridge_baseline` (R² −0.1243) and `platform_outcome_poisson_baseline` (R² −0.2999; also worse RMSE than `baseline_mean`) add no value over constant predictors | Reuse to state that only the forest models are supported | Medium | `R8_T1`, `R8_T2` |
| `R9` | Leading-model performance is insensitive to artist/track-grouped CV (ΔR² ≤ 0.011; no instability flag for RF rows) | Reuse to state that repeated-artist structure does not materially drive results | High | `R8_T3`, `R8_T2` |
| `R9` | Seven contemporaneous platform metrics audited as high target-leakage risk and confirmed absent from R7 predictors | Reuse to state no such leakage enters reported models | High | `R8_T3` |
| `R9` | Models overfit materially (train→validation R² gaps 0.4177 and 0.4472; large, flat learning-curve gaps) | Reuse as a required limitations statement; quote validation metrics only | High | `R8_T2` |
| `R9` | Subgroup scoping: RF performance positive for `2020+`, complete records, `shazam_present`; negative for `pre-2000`, `2010-2019`, `2000-2009`, `shazam_missing` | Reuse to bound generalization claims to recent releases and complete records | High | `R8_T4` |

### Verify before relying

| Recipient responsibility | Reusable finding or prerequisite | Required Task Agent action | Priority | Source |
|---|---|---|---|---|
| `R9` | `streams` RMSE/MAE magnitudes vs declared `log1p` fitting transform | Verify reported scale (see proposed `T5`) before quoting absolute error values; otherwise quote R² and relative comparisons only | High | `R8_T1`, `R8_T2`, `R8_T3` |
| `R9` | No confidence intervals or significance tests; uncertainty is fold-level SD/min/max over 15 (random) or 5 (grouped) folds | Phrase performance as descriptive fold-level estimates, not statistically established effects | Medium | `R8_T1`–`R8_T4` |
| `R9` | Small-subgroup point estimates rest on ~4–19 held-out rows per fold | Do not report per-subgroup R² for `2000-2009`, `pre-2000`, `shazam_missing` as reliable; `2000-2009` is formally flagged insufficient (n = 20) | Medium | `R8_T4` |

### Do not assume / avoid duplicating

| Recipient responsibility | Reusable finding or prerequisite | Required Task Agent action | Priority | Source |
|---|---|---|---|---|
| `R9` | The magnitude of target-leakage inflation was never measured (mitigation arm removed zero features) | Do not claim leakage was quantitatively controlled; at most state risky features were excluded | High | `R8_T3` |
| `R9` | Only four fitted models were evaluated; completeness of the R7 candidate set is not verified in the findings | Do not describe the evaluated set as an exhaustive model search or as R7's full candidate set | Medium | `R8_T1`, `R8_T2` |
| `R9` | Baseline comparison, overfitting analysis, grouped CV, and subgroup generalization are already done | Do not re-fit models or re-run CV; synthesize the existing results | Medium | `R8_T1`–`R8_T4` |
| `R9` | `in_spotify_playlists` was used as an *outcome*, not only as a predictor | Do not treat playlist-inclusion results as evidence about `streams` or as leakage into the streams model | Medium | `R8_T1`, `R8_T3` |

No handoff items are identified for responsibilities `R1`–`R7` (already executed) beyond the unresolved target-provenance issue recorded in Section 8.

## 8. Open Actions and Unresolved Questions

| ID | Open question/action | Why it matters to planning | Recommended owner/responsibility | Priority |
|---|---|---|---|---|
| `OA1` | Are `streams` RMSE/MAE reported on the raw count scale or the `log1p` scale, and was back-transformation applied? Unreported in all four findings | Absolute error magnitudes cannot be quoted or compared until resolved | `R8` (proposed `T5`) | High |
| `OA2` | What is the magnitude of performance inflation from the seven high-risk platform metrics? Never measured (`R8_T3` degenerate arm) | Determines whether "leakage risk addressed" can be stated strongly or only as feature exclusion | `R8` (revised `T3`) | High |
| `OA3` | What threshold/rule produced `overfitting_signal` and `instability_signal`? Not reported | Overfitting claims for `R9` are currently based on gap magnitudes only, not auditable criteria | `R8` (revised `T2`) | Medium |
| `OA4` | Was the declared `held_out_test_size: 0.2` actually used for scoring? Persisted R7 artifacts were not re-scored | Needed to distinguish refit-CV estimates from a fixed hold-out result | `R8` (revised `T1`/`T2`) | Medium |
| `OA5` | Reconcile `streams` target provenance: profile says `string` dtype / 949 unique / field `artist(s)_name`; `R8_T3` reports `float64` / 948 unique / 1 missing / `artist_name` | Affects row counts used in grouping (952 vs 953) and reproducibility of target preparation | `R8` verification (`T5`), with `R1`/`R4` as likely origin if preparation is at fault | Medium |
| `OA6` | Which subgroups count as "too limited for reliable conclusions"? Only `2000-2009` was flagged, though `shazam_missing` (10.0), `pre-2000` (9.6–9.8), `key_missing` (19.0) had small held-out n; `2000-2009` R² uses 14 folds | Determines which subgroup results may be reported downstream | `R8` (revised `T4`) | Medium |
| `OA7` | Should subgroup results exist for combined coverage conditions (missing `key` **and** missing `in_shazam_charts`)? Not produced | Affects whether coverage limitations can be characterized jointly rather than one variable at a time | `R8` (scope decision, if pursued) | Low |

## 9. Artifacts and Reusable Context

All artifacts are referenced by the findings; their contents were **not** inspected for this synthesis.

| Artifact | Path | Purpose |
|---|---|---|
| `R8_T1_E01` | `output/runs/spotify_plan_01/evidence/R8_T1/candidate_vs_baseline_metrics.csv` (360 records; `model`, `baseline`, `metric`, `fold`, `value`, `repeat`, `outcome`, `outcome_type`) | Per-fold candidate-vs-baseline metrics; primary source for verifying metric scale (`OA1`) |
| `R8_T1_E02` | `output/runs/spotify_plan_01/evidence/R8_T1/candidate_vs_baseline_plot.png` | Distribution plot of candidate-vs-baseline metrics |
| `R8_T2_E01` | `output/runs/spotify_plan_01/evidence/R8_T2/train_validation_gap.csv` (360 records; `model`, `metric`, `fold`, `split`, `value`, `gap`, `repeat`, `outcome`, `outcome_type`) | Train/validation per-fold values and gaps; secondary source for `OA1` |
| `R8_T2_E02` | `output/runs/spotify_plan_01/evidence/R8_T2/stability_plot.png` | Train-vs-validation stability plot |
| `R8_T3_E01` | `output/runs/spotify_plan_01/evidence/R8_T3/leakage_feature_audit.csv` (47 records; `feature`, `leakage_risk`, `rationale`, `outcomes`) | Per-feature leakage classification and R7-inclusion flags |
| `R8_T3_E02` | `output/runs/spotify_plan_01/evidence/R8_T3/leakage_sensitivity_metrics.csv` (480 records; `model`, `metric`, `split_strategy`, `feature_set`, `value`, `fold`, `outcome`, `outcome_type`) | Fold-level values across feature sets and split strategies |
| `R8_T3_E03` | `output/runs/spotify_plan_01/evidence/R8_T3/leakage_sensitivity_plot.png` | Visual comparison across feature sets/splits |
| `R8_T4_E01` | `output/runs/spotify_plan_01/evidence/R8_T4/subgroup_performance.csv` (1980 records; `subgroup_type`, `subgroup`, `model`, `metric`, `n`, `value`) | Per-subgroup performance with sample sizes; source for held-out per-fold n (`OA6`) |
| `R8_T4_E02` | `output/runs/spotify_plan_01/evidence/R8_T4/subgroup_performance_plot.png` | Subgroup metric plot with sample-size annotation |

## 10. Final Assessment

- **Objective attainment:** All four evaluation dimensions were addressed with quantified evidence on two outcomes — baseline comparison (`T1`), overfitting/stability including learning curves (`T2`), target- and group-leakage audit plus grouped-split re-evaluation (`T3`), and subgroup/coverage generalization (`T4`). The leading random-forest models show a real but moderate, materially overfit advantage over baselines, concentrated in recent releases and complete records.
- **Remaining coverage gap:** The leakage-inflation magnitude was never measured (`T3` degenerate arm), the `streams` metric reporting scale is undocumented across all tasks, and small-subgroup reliability is under-flagged (`T4`). Flag thresholds (`T2`) and hold-out scoring (`T1`/`T2`) are unstated.
- **Readiness:** `Ready with conditions` — the responsibility objective is fulfilled sufficiently for `R9` to proceed, provided statements about leakage are limited to feature exclusion, `streams` absolute errors are not quoted until scale is verified, subgroup claims are restricted to `2020+`/complete records, and all performance figures are presented as fold-level descriptive estimates.
- **Next planning action:** Execute the proposed `T5` scale/provenance verification (and, if replanning, the narrowed `T3` inflation diagnostic) so that `R9` can cite `streams` error magnitudes and leakage status without ambiguity.
