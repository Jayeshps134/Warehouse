# T1 — Dataset Structure and Song/Artist Identification Suitability

**Responsibility:** `R1` · **Run:** `spotify_plan_01` · **Task status (as reported):** `completed` · **Errors reported:** none

## Task Context

The task asked for an inventory of the dataset's rows, columns, data types, and duplicate records; an examination of `track_name` and `artist(s)_name` for duplicate combinations and repeated names (distinguishing exact duplicate records from repeated titles by different artists); and a determination of whether records can be treated as unique songs, which aggregation keys are appropriate, and how duplication/ambiguous naming may affect downstream counts and comparisons. No expected deliverables or acceptance criteria were supplied in the task context; coverage was declared as dataset structure and size, record-level duplication, and suitability of song/artist identifiers for unique identification and aggregation.

## Work Completed

The finding reports a full per-column structural inventory across all 24 columns, an exact-duplicate check at row level, a name-duplication analysis over `track_name` and `artist(s)_name` (including repeated names, duplicate name combinations, and titles appearing under multiple artists), an aggregation-key assessment, and three consistency checks against the supplied dataset profile.

## Structural Composition (observation)

- 953 rows × 24 columns.
- All 24 columns were read as `str` (`dtype_counts = {"str": 24}`). The finding states explicitly that numeric/temporal typing was **out of scope for T1**, so these dtypes reflect the read, not verified semantic types.
- Every column has `non_null_count = 953` except:
  - `in_shazam_charts`: 903 non-null (50 nulls)
  - `key`: 858 non-null (95 nulls)
- `artist_count` reports 8 distinct values, top value `"1"` with count 587.

Selected unique-value counts (material to identification suitability):

| Column | Unique values | Top value (count) |
|---|---|---|
| `track_name` | 943 | `Flowers` (2) |
| `artist(s)_name` | 645 | `Taylor Swift` (34) |
| `streams` | 949 | `156338624` (2) |
| `released_year` | 50 | `2022` (402) |
| `bpm` | 124 | `120` (39) |
| `key` | 11 | `C#` (120) |
| `mode` | 2 | `Major` (550) |
| `instrumentalness_%` | 39 | `0` (866) |
| `in_deezer_charts` | 34 | `0` (558) |

Full per-column figures for all 24 columns are reported in the finding; the remaining columns are distributional (playlist/chart counts and audio-feature percentages) and are not individually consequential to the identification question.

## Duplicate and Ambiguity Evidence

**Exact duplicate records (observation):** `exact_duplicate_record_count = 0`; `rows_involved_in_duplicates = 0`; matches the profile.

**Repeated names (observation):**
- `track_name`: 943 unique across 953 rows → 10 repeated track names.
- `artist(s)_name`: 645 unique → 104 repeated artist names.
- All 10 repeated track names occur exactly twice: `Flowers`, `Daylight`, `Die For You`, `SNAP`, `Numb`, `Miss You`, `SPIT IN MY FACE!`, `About Damn Time`, `Let It Snow! Let It Snow! Let It Snow!`, `Take My Breath`.

**Duplicate `(track_name, artist(s)_name)` combinations (observation):**
- 4 duplicate combinations covering 8 rows.
- These are *not* exact duplicate records, since the exact-duplicate count is 0 — i.e., the repeated key rows differ in other fields.

**Titles under multiple artists (observation):** 6 titles, each with 2 distinct artists:

| Track | Artists |
|---|---|
| `Daylight` | David Kushner; Harry Styles |
| `Die For You` | The Weeknd; Joji |
| `Flowers` | Miley Cyrus; Lauren Spencer Smith |
| `Let It Snow! Let It Snow! Let It Snow!` | Dean Martin; Frank Sinatra, B. Swanson Quartet |
| `Miss You` | Robin Schulz, Oliver Tree; Southstar |
| `Numb` | Linkin Park; Marshmello, Khalid |

**Accounting relationship:** of the 10 repeated track titles, 6 are explained by different artists and the remaining 4 are the duplicate `(track_name, artist(s)_name)` combinations. This is consistent within the finding.

**Top repeated artists (observation):** Taylor Swift 34, The Weeknd 22, Bad Bunny 19, SZA 19, Harry Styles 17, Kendrick Lamar 12, Morgan Wallen 11, Ed Sheeran 9, BTS 8, Feid 8, `Drake, 21 Savage` 8, Olivia Rodrigo 7, Labrinth 7, NewJeans 6, Doja Cat 6, Billie Eilish 5, Quevedo 4, Arctic Monkeys 4, Karol G 4, Eminem 4. Note `Drake, 21 Savage` appears as a single combined string, illustrating the multi-artist-string issue.

## Aggregation Assessment (interpretation reported by the finding)

- `records_treated_as_unique_songs = false`; `exact_duplicates_absent = true`; `composite_key_unique = false`.
- Proposed song-level key: `(track_name, artist(s)_name) + disambiguation` — the composite is explicitly stated to be non-unique as given.
- Proposed artist-level key: `artist(s)_name` on the raw string, with the instruction to split multi-artist strings for true artist-level analysis.
- Stated caveats:
  1. 4 `(track_name, artist(s)_name)` combinations repeat and require further disambiguation.
  2. 6 track titles appear under multiple artists, so `track_name` alone is ambiguous.
  3. `artist(s)_name` may contain comma-separated multi-artist strings; aggregating on the raw string treats collaborations as distinct entities.
  4. No dedicated song/artist identifier column exists; identification relies on text fields.

## Consistency Checks

| Check | Result | Observed vs. profile |
|---|---|---|
| `row_count_matches_profile` | passed | 953 vs. 953 |
| `column_count_matches_profile` | passed | 24 vs. 24 |
| `duplicate_rows_match_profile` | passed | 0 vs. 0 |

All three profile comparison fields (`rows`, `columns`, `duplicate_rows`) are reported as `match: true`. The finding also corroborates the profile's `is_identifier = False` implication for `track_name` via the "no dedicated identifier column" caveat, and confirms the profile's repeated-name examples (`Flowers`, `Daylight`, `Die For You`, `SNAP`) and top-artist figures (Taylor Swift 34, The Weeknd 22, Bad Bunny 19, SZA 19).

## Limitations and Caveats

- All columns read as strings; numeric/temporal typing is out of scope for T1, so `streams`, `bpm`, `released_*`, and percentage columns cannot yet be aggregated numerically without a casting step.
- Name-based identification cannot resolve same-title/same-artist distinct recordings (e.g., different versions/remixes); disambiguation beyond the available text is not possible.
- The finding does not quantify the magnitude of downstream count distortion from the 8 rows in duplicate combinations or from multi-artist string splitting; it flags the risk qualitatively.
- Null counts are reported for `in_shazam_charts` (50) and `key` (95) but no null-handling recommendation is given.

## Outstanding Issues

- No expected deliverables or acceptance criteria were supplied in the task context, so deliverable-level conformance cannot be assessed; the finding's own `status: completed` is a reported status, not a verified acceptance decision.
- The exact disambiguation strategy for the 4 duplicate combinations and for multi-artist splitting is named but not specified (e.g., no rule given for separating comma-separated artists or handling `&`/`feat.` variants).

## Detailed Evidence

Separate files remain on disk; their contents were not inspected for this summary.

- `R1_T1_E01` — `output/runs/spotify_plan_01/evidence/R1_T1/column_dtype_and_repeated_name_counts.csv` (csv, 54 records; columns: `column`, `dtype`, `non_null_count`, `unique_count`, `top_value`, `top_count`). Described as the complete per-column dtype inventory plus complete repeated `track_name` and `artist(s)_name` counts. Supports the structural composition and name-duplication conclusions.
- `R1_T1_E02` — `output/runs/spotify_plan_01/evidence/R1_T1/duplicate_combination_listing.csv` (csv, 4 records; columns: `track_name`, `artist_name`, `occurrence_count`, `is_exact_duplicate`). Described as the complete listing of duplicate `(track_name, artist(s)_name)` combinations and exact duplicate records with occurrence counts. Supports the aggregation-key suitability and ambiguity assessment.
