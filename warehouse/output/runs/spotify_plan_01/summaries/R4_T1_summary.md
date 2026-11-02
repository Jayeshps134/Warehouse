# T1 — Numeric Derivation of Popularity and Engagement Measures

**Responsibility:** `R4` · **Task:** `T1` · **Run:** `spotify_plan_01` · **Reported status:** `completed`

## Task Context

The task asked for three string fields (`streams`, `in_deezer_playlists`, `in_shazam_charts`) to be converted to numeric while preserving missing values and documenting conversion failures; for platform-specific playlist/chart fields to be retained as separate engagement measures rather than collapsed; and for a candidate outcome/engagement variable table covering units, observed ranges, zero counts, missing counts, and a comparability note for Spotify, Apple Music, Deezer, and Shazam metrics.

Expected deliverables and acceptance criteria were **not supplied** in the task context, so deliverable-level acceptance cannot be verified from the supplied material.

## Work Completed

- Source dataset: `data/raw/spotify-songs-2023.csv`, `953` rows × `24` columns.
- Three fields converted to `float64`: `streams`, `in_deezer_playlists`, `in_shazam_charts`.
- Eight platform fields retained as separate engagement measures; the finding explicitly reports `composite_built: false` (no composite score constructed).
- An 8-row candidate engagement variable table was produced, plus a platform scale-comparability assessment.
- Output dataset reported at `data/processed/spotify_songs_platform_engagement_numeric.csv`.

## Conversion Results

| Field | Result dtype | Missing count | Failure count | Distinct failing values |
|---|---|---|---|---|
| `streams` | `float64` | 1 | 1 | 1 |
| `in_deezer_playlists` | `float64` | 0 | 0 | 0 |
| `in_shazam_charts` | `float64` | 50 | 0 | 0 |

Total conversion failures: `1` (all in `streams`). The single exception record is `"streams: 1 distinct value(s) failed parsing"`; the raw failing value is **not** given in the compact finding (it is only referenced as being listed in artifact `R4_T1_E01`).

**Ambiguity to note:** for `streams`, `missing_count = 1` and `failure_count = 1` are reported separately without stating whether the single parse failure was coerced to missing (i.e. the same record) or whether these are distinct rows. The finding does not resolve this.

## Key Findings — Candidate Engagement Variable Table

All eight fields are retained separately. Units as reported:

| Variable | Unit | Min | Max | Zero count | Missing count |
|---|---|---|---|---|---|
| `streams` | stream count (Spotify) | 2762.0 | 3703895074.0 | 0 | 1 |
| `in_spotify_playlists` | playlist count (Spotify) | 1003.0 | 9974.0 | 0 | 0 |
| `in_spotify_charts` | chart count (Spotify) | 0.0 | 98.0 | 0 | 0 |
| `in_apple_playlists` | playlist count (Apple) | 0.0 | 98.0 | 0 | 0 |
| `in_apple_charts` | chart count (Apple) | 0.0 | 99.0 | 0 | 0 |
| `in_deezer_playlists` | playlist count (Deezer) | 0.0 | 12367.0 | 24 | 0 |
| `in_deezer_charts` | chart count (Deezer) | 0.0 | 9.0 | 0 | 0 |
| `in_shazam_charts` | chart count (Shazam) | 0.0 | 1451.0 | 344 | 50 |

The `comparability_note` text is **identical across all eight rows** (verbatim template): "Platform-specific measure retained separately (no composite). Scales differ sharply across platforms: in_spotify_playlists max=9974.0, in_apple_playlists max=98.0, in_deezer_charts max=9.0. Raw magnitudes are not directly comparable across platforms; compare within-field or after explicit normalization." Consequently, the note is not differentiated per variable, and it cites only three of the eight fields as scale anchors. The `streams` row prepends an additional sentence ("Stream count on a much larger scale than playlist/chart counts; observed max=3703895074.0").

## Comparability Assessment

Reported conclusion: platform engagement fields are on **very different scales and are NOT directly comparable in raw magnitude**; each field must be modelled separately or normalized before cross-platform comparison; no composite was built.

Observed maxima as reported: `in_spotify_playlists` = 9974.0, `in_apple_playlists` = 98.0, `in_deezer_charts` = 9.0, `in_shazam_charts` = 1451.0, `streams` = 3703895074.0.

Derived scale ratios (as computed in the finding):

- `spotify_playlists / apple_playlists` = 101.77551020408163
- `spotify_playlists / deezer_charts` = 1108.2222222222222

These are derived ratios from the reported maxima, not independent observations.

## Exceptions and Anomalies

- **Zero-count vs. minimum inconsistency (internal contradiction):** `in_spotify_charts`, `in_apple_playlists`, `in_apple_charts`, and `in_deezer_charts` each report `observed_min = 0.0` while `zero_count = 0`. A minimum of zero is not consistent with a zero count of zero; the supplied finding does not explain the discrepancy. Zero-pattern results for these four fields should therefore be treated as unreliable pending confirmation.
- **Missingness concentration:** 50 of 953 rows (`in_shazam_charts`, ~5.25%) are missing on the compact finding's count. All other reported missing counts are 0 except `streams` (1).
- **Zero-inflation:** `in_shazam_charts` has `344` zeros (with 50 missing), and `in_deezer_playlists` has `24` zeros — the two fields with material zero mass.
- **No zeros reported** for `streams`, `in_spotify_playlists`, `in_spotify_charts`, `in_apple_playlists`, `in_apple_charts`, `in_deezer_charts` (subject to the inconsistency above).

## Discrepancy with Supplied Task Context

The supplied `profile_evidence` states observed upper ranges of `in_spotify_playlists` up to **52,898**, `in_apple_playlists` up to **672**, and `in_deezer_charts` up to **58**. The finding reports maxima of **9974.0**, **98.0**, and **9.0** respectively. These are material conflicts for the same named fields and are not reconciled in the finding. Possible explanations (different dataset version, differing column alignment, or differing scope) are **not** evidenced in the supplied material and are not asserted here. Downstream work should confirm which range set applies to `data/raw/spotify-songs-2023.csv` before relying on either the scale ratios or the "not directly comparable" conclusion.

The `profile_evidence` claim that `in_shazam_charts` has 50 missing values (5.25%) is consistent with the finding.

## Limitations and Caveats

- The finding reports `limitations: []` and `errors: []`; no analysis-side limitations were self-declared.
- No per-field comparability analysis beyond the shared template note; no normalization, transformation, or distributional comparison (e.g. quantiles, skew) is supplied.
- No conversion method is documented (e.g. coercion rule, treatment of separators/decimals), so the reproducibility of the `streams` parse failure and of the 50 `in_shazam_charts` missing values cannot be assessed from the compact finding.
- Units are descriptive labels only (e.g. "playlist count (Spotify)"); no explicit statement that these are counts of playlist appearances per track, though that is the implied reading.
- The finding does not state whether missing values were preserved as null versus imputed in the processed dataset; the conversion summary reports counts only.

## Detailed Evidence

Three artifacts are declared. These are separate files on disk whose contents were **not** inspected.

- `R4_T1_E01` — `output/runs/spotify_plan_01/evidence/R4_T1/conversion_failures.csv` (csv, 1 record). Complete list of every value that failed numeric conversion for `streams`, `in_deezer_playlists`, `in_shazam_charts`. Columns: `column`, `raw_value`, `occurrence_count`. Supports the conversion-failure documentation.
- `R4_T1_E02` — `output/runs/spotify_plan_01/evidence/R4_T1/candidate_engagement_variable_table.csv` (csv, 8 records). Full candidate outcome/engagement variable table covering all eight platform fields. Columns: `variable`, `unit`, `observed_min`, `observed_max`, `zero_count`, `missing_count`, `comparability_note`. Supports the comparability assessment and variable table (record count matches the 8 rows above).
- `R4_T1_E03` — `output/runs/spotify_plan_01/evidence/R4_T1/platform_scale_comparison.png` (png). Visual comparison of observed ranges across the eight platform engagement fields. Visual support for the comparability note; no column metadata.

## Artifacts and Source References

- Source data: `data/raw/spotify-songs-2023.csv` (953 × 24)
- Processed data: `data/processed/spotify_songs_platform_engagement_numeric.csv`
- Run: `spotify_plan_01`; responsibility `R4`; task `T1`

## Outstanding Issues

- Zero counts for four fields conflict with their reported minimum of 0 — recompute or confirm.
- Maxima for `in_spotify_playlists`, `in_apple_playlists`, `in_deezer_charts` conflict with the supplied profile evidence — determine which is correct for this dataset.
- The identity of the single failing `streams` value, and whether it coincides with the single missing `streams` value, is not stated in the compact finding.
- No composite/normalized variable was produced; the task did not require one, but any downstream cross-platform modelling will need an explicit normalization decision that this finding does not make.
