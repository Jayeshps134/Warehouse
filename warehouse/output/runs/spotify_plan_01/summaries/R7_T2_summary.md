# T2 — Candidate Model Families for Plausible Music-Performance Outcome Types

**Responsibility:** `R7` · **Task:** `T2` · **Run:** `spotify_plan_01` · Status flags reported by the finding: `no_models_fitted: true`, `no_performance_claims: true`, `errors: []`.

## Task Context

The task asked for a small set of candidate model families justified by dataset size, mixed numeric/categorical predictors, potential nonlinearity and interactions, need for an interpretable baseline, missingness, and likely outcome measurement scale — for (a) a continuous streaming outcome usable numerically after preparation, (b) a count/rank platform chart or playlist outcome, and (c) any pre-existing binary chart indicator. It required modeling-specification-level preprocessing and assumptions, assignment of model families per supported outcome type, and explicitly no model fitting or performance claims. No expected deliverables or acceptance criteria were supplied in the task context.

## Work Completed

The finding is a specification-only response: it classifies which outcome types the dataset supports, assigns two model families to each supported outcome type (one interpretable baseline, one flexible alternative), states required preprocessing and key assumptions per family, records an observed-dataset profile, and asserts consistency with the prior task `T1`. No models were fitted and no performance claims were made.

## Supported Outcome Types

| Outcome type | Supported | Outcome fields | Measurement scale | Basis |
|---|---|---|---|---|
| `continuous_streaming_outcome` | yes | `streams` | continuous non-negative magnitude | Numeric analysis-ready representation exists in the processed platform-engagement CSV; designated primary continuous outcome. |
| `count_rank_platform_outcome` | yes | `in_spotify_playlists`, `in_spotify_charts` | non-negative integer count / bounded rank-like | Count/rank/ordinal alternatives per `T1`; full coverage on both fields. |
| `binary_chart_indicator` | **no** | none (`[]`) | binary 0/1 (hypothetical) | No pre-existing binary chart indicator exists in the data; **no derived binary target was constructed**. |

## Model-Family Assignment by Outcome Type (4 specifications)

### Continuous streaming outcome (`streams`)

1. **`regularized_linear_regression`** — role: interpretable baseline. Justification: `n = 953` with mixed numeric/categorical predictors; regularization (ridge/lasso) handles collinearity among audio features and moderate predictor count. Required preprocessing: numeric coercion of `streams` (already numeric in processed CSV); `log1p` transform of `streams`; one-hot encode `key` with explicit missing category; encode `mode`; standardize numeric predictors; median/mode imputation for missing predictors; exclude all platform engagement fields from predictors (leakage). Key assumptions: linearity in transformed predictors; additive effects; homoscedastic residuals after log transform; predictors measured without error.
2. **`tree_based_ensemble`** — role: flexible alternative. Justification: gradient-boosted trees / random forest capture nonlinearity and interactions among audio features, release timing, and `artist_count` without manual specification; feasible at `n ≈ 953`; tolerate missingness and mixed scales. Required preprocessing: numeric coercion of `streams`; optional `log1p`; native categorical handling for `key`/`mode` (or one-hot); no scaling; missing values native or imputed; exclude platform engagement fields. Key assumptions: no strong distributional assumption; sufficient data per split; overfitting risk mitigated by regularization/early stopping.

### Count/rank platform outcome (`in_spotify_playlists`, `in_spotify_charts`)

3. **`regularized_count_regression`** — role: interpretable baseline. Justification: counts are non-negative integers; regularized Poisson/negative-binomial (or log-link linear model) respects the count scale; negative-binomial handles overdispersion typical of playlist counts. Required preprocessing: ensure integer count outcome; one-hot `key` with missing category; encode `mode`; standardize numeric predictors; impute missing predictors; exclude other platform engagement fields. Key assumptions: Poisson/negative-binomial mean–variance structure; log-linear relationship; independence of observations.
4. **`ordinal_rank_model`** — role: flexible alternative. Justification: applicable if the chart/playlist field is interpreted as an ordered rank-like measure; cumulative-link model respects ordering, yields interpretable thresholds, handles bounded ranges such as `in_spotify_charts`. Required preprocessing: discretize/confirm ordinal outcome levels; one-hot `key` with missing category; encode `mode`; standardize numeric predictors; impute missing predictors; exclude other platform engagement fields. Key assumptions: proportional-odds (parallel-lines) assumption; ordered outcome levels; independence of observations.

No model family was specified for `binary_chart_indicator` (empty list), consistent with its unsupported status.

## Cross-Cutting Preprocessing and Assumptions

- **Numeric coercion:** `streams` and platform count fields must be in numeric analysis-ready form (stated as supplied by "the processed platform-engagement CSV"); raw string fields not used directly. *(No path to that processed CSV is given in the finding.)*
- **Categorical encoding:** `key` one-hot encoded with an explicit missing category; `mode` encoded as a binary indicator; `artist_count` treated as numeric or grouped.
- **Scaling:** numeric predictors standardized for linear/count/ordinal/logistic models; tree-based models require no scaling.
- **Missing values:** imputation (median/mode) or native tree handling; rows are **not** dropped wholesale, to preserve the small `n ≈ 953` sample.
- **Leakage control:** all platform engagement fields are excluded from predictors when any of them is the target.
- **Outcome transformation:** `log1p` for continuous `streams` to address skew; count outcomes modeled on native count scale via log link.
- **Stated assumptions:** independent songs as observations; predictors measured without material error; linear/count/ordinal/logistic families assume the specified link structure while tree ensembles relax linearity; no causal interpretation implied.

## Observed Dataset Evidence

- `n_rows = 953`; `n_columns = 65` (processed feature set, including derived fields such as z-scores, `key_*` dummies, `mode_is_major`, `artist_count_is_group`, `release_age`, `month_sin`/`month_cos`, cycle encodings).
- Missingness reported: `key` 95 rows (9.9685%, `str`); `in_shazam_charts` 50 rows (5.2466%, `float64`); `streams` 1 row (0.1049%, `float64`); `in_spotify_playlists` 0 (0.0%); `in_spotify_charts` 0 (0.0%).
- `streams` is `float64`, `in_spotify_playlists` and `in_spotify_charts` are `float64` in the profile (counts stored in floating dtype), `key` and `mode` are `str`.

### Consistency notes / discrepancies (reported, not resolved)

- **Column count conflict:** the task's `profile_evidence` states the profile reports **24 columns**; the finding's `observed_dataset` states **65 columns**. Both are retained here as supplied; the difference plausibly reflects raw versus processed feature sets, but the finding does not state this explicitly.
- **Internal enumeration gap (derived observation):** the `dtypes` object enumerates 53 fields while `n_columns` is reported as 65; the finding does not list the remaining fields.
- **`T1` consistency:** the finding asserts `t1_consistent` / `consistent: true` with `T1` (primary outcome `streams`, continuous; alternatives `in_spotify_playlists` and `in_spotify_charts` as count/rank/ordinal). `T1` itself is not supplied here, so this alignment is a self-reported claim.
- The `outcome_type_to_model_family_map` object mixes singular top-level fields with a nested `outcome_types` array that repeats the same three entries plus a `model_families` list; no conflicting content, only structural redundancy.

## Checks Reported

`no_models_fitted` (passed), `no_performance_claims` (passed), `t1_consistent` (passed), `all_supported_outcome_types_covered` (passed). These are self-reported checks, not independently verified here.

## Limitations (as stated in the finding)

- Chart/playlist field definitions (appearances vs. rank vs. inclusion) are ambiguous.
- Platform engagement fields overlap with the predictor space and must be excluded from predictors when used as targets.
- `in_shazam_charts` has missing values; `key` has missing values requiring an explicit missing category.
- No binary chart indicator exists in the data, so that outcome type is not supported.

## Outstanding Issues

- **Deliverable/acceptance traceability:** no deliverables or acceptance criteria were supplied, so satisfaction of them cannot be assessed; the four model-family specifications plus the outcome map are the observable outputs.
- **Unresolved target-definition ambiguity:** the count/rank outcome cannot be fully specified until `in_spotify_charts` semantics (appearances vs. rank) are fixed; the ordinal variant's discretization step is left conditional ("discretize/confirm ordinal levels").
- **`streams` treatment not fully settled:** the finding states `streams` is numeric in the processed CSV while the earlier profile described it as a string; the numeric-coercion step and the existence of the processed CSV are asserted but not evidenced with a path or transformation record. One `streams` missing value (0.1049%) exists and is not explicitly addressed for the outcome side (only predictor imputation is specified).
- **Ordinal-vs-count choice** between `in_spotify_playlists` (wide count) and `in_spotify_charts` (bounded count) is described as alternatives, not resolved per field.

## Detailed Evidence

Two evidence artifacts are declared; their contents were **not inspected**.

- `R7_T2_E01` — `output/runs/spotify_plan_01/evidence/R7_T2/model_family_specification.csv` (CSV, 4 records). Columns: `outcome_type`, `model_family`, `role`, `justification_summary`, `required_preprocessing`, `key_assumptions`, `development_status`. One row per (outcome_type, model_family), with specified-only status; supports the model-family selection and assumptions.
- `R7_T2_E02` — `output/runs/spotify_plan_01/evidence/R7_T2/outcome_type_to_model_family_map.json` (JSON). Columns: `outcome_type`, `supported`, `model_families`, `notes`. Structured outcome→model-family mapping stated to be consistent with the `T1` recommendation; intended as machine-readable input for downstream `T3`/`T4` development.
