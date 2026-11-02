# T4 — Outcome / Explanatory / Exclusion Specification for Popularity Modeling (Responsibility R4)

**Task ID:** `T4` · **Responsibility:** `R4` · **Reported status:** `completed`

## Task context

The task asked for candidate target outcomes and feature sets for later modeling, an explicit outcome-vs-leakage-prone-predictor classification of `streams` and the platform playlist/chart fields per modeling scenario, documentation of same-platform vs cross-platform feature restrictions, comparability assumptions, and a leakage-safe modeling dataset specification.

Expected deliverables and acceptance criteria were **not supplied** in the task context, so satisfaction of named deliverables cannot be verified against a stated list; the finding's own self-checks are the only acceptance evidence available.

## Work completed

The finding reports a per-scenario variable classification across **5 scenarios**, **8 platform engagement fields**, and **34 predictor columns**, with a total of **220 classification rows** and **40 field–scenario leakage rows** (i.e. 8 platform fields × 5 scenarios). It states that same-platform and cross-platform restrictions plus comparability assumptions were recorded, and that two evidence files were written (`E01=True, E02=True`).

A derived consistency check (mine, not the finding's): 5 scenarios × (8 platform fields + 34 predictors + 2 identifier columns `track_name`, `artist(s)_name`) = 220, which is arithmetically consistent with the reported `n_classification_rows`. The finding itself states only the counts.

## Key findings

### Scenario → outcome mapping

Each of the five scenarios takes exactly one platform engagement field as its single outcome:

| Scenario | Outcome column |
|---|---|
| `predict_streams` | `streams` |
| `predict_spotify_playlists` | `in_spotify_playlists` |
| `predict_apple_playlists` | `in_apple_playlists` |
| `predict_deezer_playlists` | `in_deezer_playlists` |
| `predict_shazam_charts` | `in_shazam_charts` |

No scenario was defined for `in_spotify_charts`, `in_apple_charts`, or `in_deezer_charts` as an outcome; these three fields appear only as excluded columns. The finding does not explain why chart-count fields (other than Shazam) were not modeled as outcomes.

### Predictor set (identical in all 5 scenarios, 34 columns)

- **Release timing (8):** `release_year`, `release_month`, `release_day`, `quarter`, `season`, `release_age`, `month_sin`, `month_cos`
- **Audio-attribute z-scores (8):** `bpm__zscore`, `danceability_%__zscore`, `valence_%__zscore`, `energy_%__zscore`, `acousticness_%__zscore`, `instrumentalness_%__zscore`, `liveness_%__zscore`, `speechiness_%__zscore`
- **Log-transformed audio attributes (3):** `instrumentalness_%__log1p`, `liveness_%__log1p`, `speechiness_%__log1p`
- **Key dummies (12):** `key_A`, `key_A#`, `key_B`, `key_C#`, `key_D`, `key_D#`, `key_E`, `key_F`, `key_F#`, `key_G`, `key_G#`, `key_missing` (no `key_C` dummy is listed)
- **Other (3):** `mode_is_major`, `artist_count`, `artist_count_is_group`

### Exclusions per scenario

Every scenario excludes **all seven** platform engagement fields that are not its outcome, plus the identifiers `track_name` and `artist(s)_name` (9 excluded columns per scenario). Concretely:

- `predict_streams` excludes `in_spotify_playlists`, `in_spotify_charts`, `in_apple_playlists`, `in_apple_charts`, `in_deezer_playlists`, `in_deezer_charts`, `in_shazam_charts`.
- Each other scenario excludes `streams` plus the six remaining platform fields it does not model.
- The design is fully symmetric: **no platform engagement field ever enters the predictor set of any scenario**, including the target's own platform.

## Leakage and comparability rules (as stated)

- **Same-platform restriction:** "When predicting a platform popularity measure, all other engagement indicators from the SAME platform are excluded from predictors because they are conceptually overlapping and leakage-prone."
- **Cross-platform restriction:** "Engagement indicators from OTHER platforms are also excluded from predictors because they are conceptually related popularity measures and their scales are not comparable to the target platform's scale."
- **Comparability assumptions:**
  1. Platform engagement fields use different, non-comparable scales (e.g. playlist counts vs chart counts vs stream counts).
  2. Raw platform counts are not directly comparable across platforms; cross-platform predictors would introduce scale artifacts.
  3. Only intrinsic track features (audio attributes, release timing) are treated as leakage-safe predictors across all scenarios.

These are the finding's stated rationale/assumption set, not empirically tested claims; no correlation, mutual-information, or target-leakage test between platform fields and outcomes is reported.

## Supporting evidence: observed scale summary

Per-field distribution evidence supplied in support of the non-comparability assumption:

| Field | Max | Median | Non-null |
|---|---:|---:|---:|
| `streams` | 3,703,895,074.0 | 290,530,915.0 | 952 |
| `in_spotify_playlists` | 52,898.0 | 2,224.0 | 953 |
| `in_spotify_charts` | 147.0 | 3.0 | 953 |
| `in_apple_playlists` | 672.0 | 34.0 | 953 |
| `in_apple_charts` | 275.0 | 38.0 | 953 |
| `in_deezer_playlists` | 12,367.0 | 44.0 | 953 |
| `in_deezer_charts` | 58.0 | 0.0 | 953 |
| `in_shazam_charts` | 1,451.0 | 2.0 | 903 |

Two scale facts materially affect downstream planning: `streams` is on a scale ~5 orders of magnitude above playlist/chart counts, and `in_deezer_charts` has a median of 0, indicating a heavily zero-inflated distribution. Missingness is not uniform: `streams` has 952 non-null values whereas all fields except `in_shazam_charts` (903) have 953.

## Self-reported checks

All five checks are reported as `passed: true`:

| Check | Reported detail |
|---|---|
| `all_platform_fields_classified_per_scenario` | 5 scenarios × 8 platform fields classified |
| `leakage_risk_documented_per_field` | 40 field–scenario leakage rows documented |
| `same_and_cross_platform_restrictions_documented` | Same-/cross-platform restrictions plus comparability assumptions recorded |
| `dataset_spec_references_t1_t2_t3` | Every scenario spec references T1, T2 and T3 processed datasets |
| `evidence_files_written` | `E01=True, E02=True` |

## Limitations and outstanding issues

The finding reports `limitations: []` and `errors: []`. The following gaps are visible from the supplied content itself:

- **No acceptance criteria to test against.** The task context supplied no expected deliverables or acceptance criteria, so "completed" status rests on the finding's own checks.
- **No handling of the missing values shown in the scale table** (952 vs 953 for `streams`; 903 for `in_shazam_charts`). The specification does not state a missing-value policy, and no modeled row count or final sample size is given.
- **No row-level or split specification.** No train/test split, cross-validation scheme, or resulting modeling dataset size is reported, despite the task asking for a "leakage-safe modeling dataset specification."
- **Identifier and name-column exclusion is asserted without rationale.** `track_name` and `artist(s)_name` appear in `excluded_columns` for every scenario, but the finding gives no leakage/cardinality justification for them (the documented rationale covers only platform engagement fields).
- **Redundant transformed predictors are not discussed.** `instrumentalness`, `liveness`, and `speechiness` each enter as both a `__zscore` and a `__log1p` variant; the finding documents no rationale, collinearity treatment, or selection rule for retaining both.
- **Three chart fields are never outcomes.** `in_spotify_charts`, `in_apple_charts`, and `in_deezer_charts` are excluded everywhere and the finding does not record why they were not modeled as targets.
- **Target transformation is unspecified.** Highly skewed outcomes (`streams`, `in_deezer_playlists`, `in_deezer_charts`) are modeled on their raw scales per the specification; no log/target transform is documented.
- The `dataset_specification` objects encode multi-column lists as `;`-delimited strings; they were read as delimited lists here. This is a representation detail, not a contradiction.

## Detailed evidence

Two separate CSV evidence files are referenced; their contents were **not** inspected and are not summarised here.

- `R4_T4_E01` — `output/runs/spotify_plan_01/evidence/R4_T4/outcome_explanatory_classification.csv` (CSV): full per-scenario classification of every candidate variable as outcome/explanatory/excluded with leakage rationale. Supports the classification counts (`n_classification_rows = 220`, `n_leakage_rows = 40`).
- `R4_T4_E02` — `output/runs/spotify_plan_01/evidence/R4_T4/leakage_safe_modeling_dataset_specification.csv` (CSV): leakage-safe modeling dataset specification per scenario (outcome/predictor/excluded columns and source datasets). Supports the per-scenario `dataset_specification` entries above.

## Source references

Every scenario specification cites the same three processed source datasets:
`spotify_songs_platform_engagement_numeric.csv`, `spotify_songs_release_timing_features.csv`, `spotify_songs_audio_attribute_features.csv` — reported to correspond to upstream tasks T1 (platform engagement), T2 (release timing features), and T3 (audio attribute features) respectively, per the `dataset_spec_references_t1_t2_t3` check.
