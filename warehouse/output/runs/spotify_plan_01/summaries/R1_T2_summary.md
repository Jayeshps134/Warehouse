# T2 — Data type, format, and parseability audit (Responsibility R1)

**Task question:** which fields have inconsistent storage types, formats, or parseability problems that could affect downstream numerical or temporal analysis — with particular attention to `streams`, `in_deezer_playlists`, `in_shazam_charts` (text-typed numeric quantities) and `released_year` / `released_month` / `released_day` (separate integers, no datetime column).

**Task context:** expected deliverables and acceptance criteria were **not supplied**, so deliverable-level acceptance cannot be verified from this finding; the assessment below is limited to what the finding reports.

**Reported status:** `completed`; execution `exit_code` 0; two evidence files created; no errors and no limitations recorded (both arrays explicitly empty in the finding); the `checks` array is empty.

## Work Completed

A column type/parseability audit was run over the dataset, plus targeted checks on numeric text parsing, release-date combinability, and audio-feature typing. Functions reported as added: `audit_column_dtypes`, `parse_numeric_text_fields`, `assess_release_date_coherence`, `audit_audio_feature_typing`, `run_type_format_audit`; `load_spotify_songs` was reused. No files were modified.

## Key Findings

### 1. Numeric quantities stored as text (all three flagged fields are `str`)

| Field | Observed dtype | Numeric-parse count | Non-numeric count | Missing-marker count |
|---|---|---|---|---|
| `streams` | `str` | 952 | 1 | 0 |
| `in_deezer_playlists` | `str` | 953 | 0 | 0 |
| `in_shazam_charts` | `str` | 903 | 0 | 50 |

- `in_deezer_playlists` parses fully; `streams` parses for all but one value; `in_shazam_charts` parses for all non-missing values.
- Derived (not stated in the finding): the three totals each sum to 953, consistent with a 953-row table in which every `in_shazam_charts` parse failure coincides with a missing value.
- Reported comparability risk for all three: numeric quantities held as text, so sorting/aggregation would be lexicographic or fail, making cross-track comparisons invalid until cast.

### 2. Release-date fields are individually text-typed but combine into valid dates

- `can_combine_into_valid_dates` = **true**; **953 valid** combinations, **0 invalid**; `example_invalid_combinations` is empty.
- Observed year range **1930–2023**.
- Observed dtypes are `str` for `released_year`, `released_month`, and `released_day`; profile evidence expected `int64` for all three (`dtype_matches_profile_evidence` = false for each).
- The finding's own reconciliation statement: the shared loader reads every column as `str`, which conflicts with the profile evidence reporting `int64`; reported as a discrepancy, with the note that the values are still integer-like and combine into valid dates.
- With no datetime column present, temporal ordering/trend analysis requires explicit combination of the three fields into a datetime field.

### 3. Audio-feature typing

Eight columns are observed as `str` where the profile evidence expected `int64` — `danceability_%`, `valence_%`, `energy_%`, `acousticness_%`, `instrumentalness_%`, `liveness_%`, `speechiness_%`, `bpm`. Reported risk: "downstream typing assumptions may break."

`key` and `mode` are observed `str`, matching their expected `str` type — not listed as inconsistencies.

## Fields Requiring Conversion or Cleaning (14, as reported)

- **Text-typed numeric quantities:** `streams`, `in_deezer_playlists`, `in_shazam_charts` — cast required before sorting/aggregation.
- **Release-date integers held as text:** `released_year`, `released_month`, `released_day` — cast required; date derivation still needed for temporal analysis.
- **Audio-feature numerics held as text:** `bpm`, `danceability_%`, `valence_%`, `energy_%`, `acousticness_%`, `instrumentalness_%`, `liveness_%`, `speechiness_%`.

The finding assigns the same risk wording to the six release/numeric-quantity-style fields (type/format blocking correct ordering) and a shorter wording to the eight audio-feature fields (conflict with profiled typing).

## Exceptions and Anomalies

- **Single non-numeric `streams` value:** the one offending token is
  `BPM110KeyAModeMajorDanceability53Valence75Energy69Acousticness7Instrumentalness0Liveness17Speechiness3`.
  The finding reports it verbatim but does not diagnose it. Interpretation (mine, not the finding's): the token concatenates audio-feature field names and values, which is consistent with a row/field-shift symptom rather than a formatting variant — this would need confirmation before assuming the affected row's other values are trustworthy.
- **50 missing markers in `in_shazam_charts`** (no missing markers reported for `streams` or `in_deezer_playlists`). Consistent with the profile evidence figure of 50 missing (5.25%), though the finding itself does not restate the percentage.
- **Zero invalid date combinations** alongside zero non-numeric tokens in the two playlist/chart fields — the release fields have no observed parseability defect, only a dtype mismatch.

## Contradictions With Supplied Profile Evidence

- Profile evidence: `released_year`/`released_month`/`released_day` are `int64` with ranges 1930–2023, 1–12, 1–31. Finding: all three are observed `str`. **Retained as a reported discrepancy**, explained in the finding as an artefact of the shared loader reading every column as `str`. Whether the underlying source data is integer or text is therefore unresolved by this finding.
- Profile evidence: audio-feature percentage fields and `bpm` are `int64`. Finding: all observed `str`. The finding records the mismatch but does **not** explicitly extend the shared-loader explanation to these columns, so the same unresolved question applies to them.
- Profile evidence describes `streams` as having 949 unique values; the finding reports no unique-value counts for these fields (not reported — not a contradiction).

## Limitations and Outstanding Issues

- No acceptance criteria or expected deliverables were supplied, so deliverable completeness cannot be attested; the finding's `checks`, `limitations`, and `errors` arrays are all empty, providing no self-reported verification trail.
- The finding does not report: month/day range validation beyond successful combination, whether the mis-shaped `streams` value coincides with other corrupted fields in the same row, or any test of a specific cast implementation (e.g. null handling after casting `in_shazam_charts`).
- Whether the `str` dtypes reflect the source file or only the shared loader's read behaviour is stated as a discrepancy, not resolved. Any downstream plan should treat "cast to numeric/datetime" as a loader- or ingestion-level fix unless the source is re-inspected.

## Detailed Evidence

Separate files on disk, referenced by the finding; **their contents were not inspected** and no values here are derived from them.

- `R1_T2_E01` — `output/runs/spotify_plan_01/evidence/R1_T2/column_type_parseability_audit.csv` (csv, 24 records). Complete per-column dtype and parseability audit for all 24 columns, including numeric-parse counts for text-typed numeric fields. Columns: `column`, `observed_dtype`, `numeric_parse_count`, `non_numeric_count`, `missing_marker_count`, `requires_conversion`. Supports the type/format consistency conclusions — and is the only supplied reference covering the columns not detailed in the finding itself.
- `R1_T2_E02` — `output/runs/spotify_plan_01/evidence/R1_T2/non_numeric_tokens_and_invalid_dates.csv` (csv, 1 record). Complete list of non-numeric tokens in text-typed numeric fields and complete list of invalid `released_year`/`released_month`/`released_day` combinations. Columns: `column`, `token_or_combination`, `occurrence_count`, `issue_type`. Record count 1 is consistent with the single `streams` token and zero invalid date combinations. Supports the parseability and release-date coherence conclusions.

## Artifacts and Source References

- `output/runs/spotify_plan_01/evidence/R1_T2/column_type_parseability_audit.csv`
- `output/runs/spotify_plan_01/evidence/R1_T2/non_numeric_tokens_and_invalid_dates.csv`
