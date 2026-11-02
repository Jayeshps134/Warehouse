# T4 — Predictive Findings, Qualified Actionable Insights, and Withheld Claims

## Task Context

T4 (responsibility `R9`, run `spotify_plan_01`, status `completed`) asked for a domain-terms account of what upstream models do and do not establish about music performance, reporting performance and robustness only as characterised upstream; a prioritised set of actionable insights each tied to supporting evidence and qualifying limitations; and an explicit list of causal or overconfident claims to withhold with reasons. Expected deliverables and acceptance criteria were not supplied in the task context, so compliance with them cannot be assessed.

The task also asked for predictive findings to be translated "alongside the statistical and segment evidence." The finding does not cite any statistical-analysis or segmentation task outputs (see Limitations), so that portion of the requested synthesis is not demonstrated.

## Work Completed

The finding reports a synthesis product with four components: a model-scope summary (outcomes, model families, what models do/do not establish, upstream-characterised performance), four prioritised actionable insights linked to evidence references and limitation IDs, four withheld claims with reasons, and a validation record checking limitation-ID usage and withheld-claim category coverage. Three evidence artifacts (two CSVs, one Markdown narrative) are declared as remaining on disk. No errors are reported (`errors: []`).

## Model Scope and Upstream-Characterised Performance

**Outcomes used:** `streams` and `in_spotify_playlists`.
**Model families:** `streams_ridge_baseline`, `streams_random_forest_alternative`, `platform_outcome_poisson_baseline`, `platform_outcome_random_forest_alternative`.

**Target-selection note (as reported):** the profile reports `target_column = None`, so no canonical popularity outcome exists; the predictive outcome was selected explicitly upstream and conclusions are proxy-specific.

| Model family | Outcome | Validation R² mean |
|---|---|---|
| `streams_ridge_baseline` | `streams` | -0.1243 |
| `streams_random_forest_alternative` | `streams` | 0.3755 |
| `platform_outcome_poisson_baseline` | `in_spotify_playlists` | -0.2999 |
| `platform_outcome_random_forest_alternative` | `in_spotify_playlists` | 0.4330 |

These are the only performance values supplied; the finding gives no validation strategy detail beyond "validation R² mean" (fold count, split method, and robustness/variance measures are not reported).

**Leakage control as reported:** a leakage audit reviewed 47 features, and high-risk platform metrics were excluded from R7 predictors.

**What the models establish (per finding):** fit-and-evaluate results for the two outcomes above, with the stated validation R² values, plus the leakage-audit exclusion of high-risk platform metrics.

**What the models do not establish (per finding):**
- No causal effect of audio features on streams — predictive association only.
- No causal effect of platform presence (playlists/charts) on popularity — platform metrics are observational indicators.
- No canonical popularity outcome exists (`target_column = None`); results are proxy-specific.

## Prioritised Actionable Insights

| ID | Rank | Insight | Supporting evidence reference | Qualifying limitations |
|---|---|---|---|---|
| I01 | 1 | Treat audio/metadata-based prediction of `streams` as a weak ranking signal (best validation R² = 0.3755); do not use it for individual-track stream forecasts. | `R8_T2 evaluation_metrics[streams]` | L05, L03 |
| I02 | 2 | Prioritise playlist-inclusion modelling over stream forecasting: `in_spotify_playlists` validation R² = 0.4330 is the stronger predictive target for playlist-oriented decisions. | `R8_T2 evaluation_metrics[in_spotify_playlists]` | L05, L07 |
| I03 | 3 | Keep contemporaneous platform metrics (charts/playlists) out of predictor sets; they are target proxies and inflate apparent performance. | `R8_T3 leakage_audit` | L07 |
| I04 | 4 | Stratify popularity analyses by release era; the 1930–2023 span mixes different streaming regimes and pooled conclusions are not era-comparable. | `R9_T1 limitation L06 (release-year span)` | L06 |

I01–I03 are recommendations derived from upstream evaluation and audit results. I04 rests on a release-year span and regime argument rather than on any quantitative era-stratified result supplied in this finding.

## Withheld Claims

| ID | Claim withheld | Reason unsupported | Related limitation |
|---|---|---|---|
| W01 | Audio features (e.g., danceability, energy, bpm) cause higher streams. | Models estimate predictive association, not causal effects; no experimental or quasi-experimental identification was performed; `streams` is a proxy outcome (`target_column = None`). | L05 |
| W02 | Platform presence (playlist/chart inclusion) causes popularity. | Platform metrics are observational indicators and contemporaneous proxies of popularity, not controlled or experimental outcomes; unequal ranges preclude raw cross-platform causal comparison. | L07 |
| W03 | The models can confidently predict individual-track popularity. | `target_column = None` makes the outcome proxy-specific; documented missingness (`key` 9.97%, `in_shazam_charts` 5.25%) and text-typed numeric fields (`streams`, `in_deezer_playlists`) limit precision; validation performance is modest. | L05 |
| W04 | Key-based or Shazam-based conclusions generalise to the full catalog. | `key` ~9.97% missing and `in_shazam_charts` ~5.25% missing; conclusions are restricted to the observed subset and may be biased if missingness is non-random. | L01 |

## Validation Record (as reported)

- **Limitation-reference check:** passed — all 4 insights reference limitation IDs within `['L01','L02','L03','L04','L05','L06','L07']`.
- **Withheld-claim category coverage:** `audio_features_causal` = true, `platform_presence_causal` = true, `overconfident_predictive` = true.
- **Counts:** `n_insights` = 4, `n_withheld_claims` = 4, `n_limitations_available` = 7.

These are the finding's own self-checks; they verify reference validity and category coverage, not the correctness or completeness of the underlying evidence.

## Limitations and Caveats

- **Segment evidence not cross-referenced.** The finding's only limitation entry states: "R9_T3 not present; segment cross-reference omitted." `upstream_sources.r9_t3_present = false` (with `r9_t2_present = true`). The task explicitly asked for translation alongside statistical and segment evidence, so that part of the intended synthesis is not demonstrated here.
- **Limitation register text not supplied.** Insight and withheld-claim records cite `L01`–`L07`, but the finding does not include the register entries. Their apparent content is only implied by usage (L05 ≈ association-vs-causation / proxy outcome; L07 ≈ observational platform metrics / unequal ranges; L06 ≈ release-year span; L01 ≈ missingness). `L02`, `L03`, `L04` are never explained and only `L03` is cited (in I01).
- **Reference-namespace ambiguity.** Insights cite `R8_T2` and `R8_T3` identifiers, while `upstream_sources` lists `r9_t2_present`/`r9_t3_present`. The finding does not reconcile the `R8_*` and `R9_*` schemes; the leakage-audit reference `R8_T3` should not be assumed to be the absent `R9_T3`.
- **Baseline models underperform a naive mean predictor.** The ridge (`-0.1243`) and Poisson (`-0.2999`) validation R² means are negative. The finding reports these values but does not comment on them, and they are not used to qualify any insight.
- **No robustness evidence supplied.** Nothing on variance across folds, sensitivity to seed/hyperparameters, or uncertainty intervals is reported; I01/I02's comparative claim rests on single R² means per outcome.
- **Insight scope vs. proxy caveat.** I01 and I02 are framed as guidance on modelling targets, but the finding's own `target_column = None` caveat means neither outcome is an authoritative popularity measure; the insights inherit proxy-specificity implicitly through L05.

## Detailed Evidence

The following are separate files declared in `evidence_artifacts`; their contents were not inspected.

- `R9_T4_E01` — `output/runs/spotify_plan_01/evidence/R9_T4/actionable_insights.csv` (csv). Prioritised actionable insights, each linked to supporting analytical evidence and qualifying limitations. Columns: `insight_id`, `priority_rank`, `insight_text`, `supporting_evidence_reference`, `qualifying_limitation_reference`. Supports the actionable-insight synthesis.
- `R9_T4_E02` — `output/runs/spotify_plan_01/evidence/R9_T4/withheld_claims.csv` (csv). Explicit list of causal or overconfident predictive claims to withhold, with unsupported reasons and related limitation. Columns: `claim_id`, `withheld_claim`, `reason_unsupported`, `related_limitation_id`. Supports the withheld-claims list.
- `R9_T4_E03` — `output/runs/spotify_plan_01/evidence/R9_T4/predictive_insight_synthesis.md` (md, no columns declared). Human-readable synthesis of the model-scope summary, prioritised insights with evidence/limitation links, and the withheld-claims list. Narrative support for the synthesis.

## Artifacts and Source References

- Run identifier: `spotify_plan_01`; responsibility `R9`; task `T4`.
- Upstream sources declared: modeling `T1, T2, T3, T4`; evaluation `T1, T2, T3, T4`; `r9_t2_present: true`, `r9_t3_present: false`.
- Evidence-reference namespace used inside insights: `R8_T2 evaluation_metrics[streams]`, `R8_T2 evaluation_metrics[in_spotify_playlists]`, `R8_T3 leakage_audit`, `R9_T1 limitation L06`.
- Profile-derived constraints cited: `target_column = None`; `key` 9.97% missing; `in_shazam_charts` 5.25% missing; text-typed numeric fields `streams` and `in_deezer_playlists`; no duplicate rows and 943 of 953 unique `track_name` values (per task-context profile evidence).
