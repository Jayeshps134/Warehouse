# T1 — Audio-Feature Associations with Popularity Outcomes

## Task Context
The task asked whether audio features (`bpm`, `key`, `mode`, and seven percentage-scaled features) are systematically associated with `streams` and seven platform popularity/engagement outcomes, using rank-based association for continuous features and group comparisons for `key`/`mode`, with effect sizes, uncertainty, multiple-comparison flags, and explicit treatment of missing `key` and `in_shazam_charts` values. No formal expected deliverables or acceptance criteria were supplied in the task context.

The finding reports `status: completed`, `responsibility_id: R3`, `run_id: spotify_plan_01`, and `row_count: 953`.

## Work Completed
- Numeric coercion was performed in memory for eight string-coded fields: `streams`, `in_deezer_playlists`, `in_shazam_charts`, `in_spotify_playlists`, `in_spotify_charts`, `in_apple_playlists`, `in_apple_charts`, and `in_deezer_charts`.
- All 80 audio-feature × outcome pairs were analysed: 10 features × 8 outcomes. Check `all_pairs_covered` passed with `rows=80 expected=80`.
- Continuous-feature associations used Spearman correlation; `key` and `mode` used Kruskal-Wallis epsilon-squared.
- Spearman confidence intervals use a large-sample Fisher-z approximation on rho. Kruskal-Wallis epsilon-squared estimates have no confidence intervals.
- Multiple-comparison flags were produced; the finding reports `fdr_alpha: 0.05`.
- No discrepancies versus profile evidence were reported (`discrepancies_vs_profile_evidence: []`), and `errors` is empty.

## Key Findings
No audio feature showed a strong association with any outcome. The largest absolute effect in the 80-pair table was `energy_%` × `in_deezer_charts`, rho = `0.137138` (95% CI `0.074281` to `0.198910`, n = `953`, multiple-comparison flag `true`).

The finding defines a “non-trivial” association as `|effect| >= 0.1`, and “consistent non-trivial” as at least `3` non-trivial outcomes with the same sign in at least `75%` of those outcomes. Under those rules, only `energy_%` was classified as a consistent non-trivial feature.

### Feature-level summary

| Feature | Kind | Outcomes tested | Non-trivial outcomes (`|effect|>=0.1`) | Max `|effect|` (outcome) | Non-trivial sign split | Consistent non-trivial |
|---|---:|---:|---:|---|---|---|
| `energy_%` | continuous | 8 | 3 | `0.137138` (`in_deezer_charts`) | 3 positive / 0 negative | yes |
| `acousticness_%` | continuous | 8 | 1 | `0.128653` (`in_apple_playlists`) | 0 positive / 1 negative | no |
| `valence_%` | continuous | 8 | 1 | `0.126060` (`in_deezer_charts`) | 1 positive / 0 negative | no |
| `speechiness_%` | continuous | 8 | 2 | `0.118533` (`in_apple_charts`) | 0 positive / 2 negative | no |
| `danceability_%` | continuous | 8 | 2 | `0.108498` (`in_deezer_charts`) | 1 positive / 1 negative | no |
| `liveness_%` | continuous | 8 | 0 | `0.059693` (`streams`) | none | no |
| `bpm` | continuous | 8 | 0 | `0.056102` (`in_spotify_charts`) | none | no |
| `instrumentalness_%` | continuous | 8 | 0 | `0.047737` (`in_spotify_playlists`) | none | no |
| `key` | categorical | 8 | 0 | `0.005747` epsilon² (`in_spotify_charts`) | none | no |
| `mode` | categorical | 8 | 0 | `0.002802` epsilon² (`in_apple_playlists`) | none | no |

### Non-trivial associations

| Feature | Outcome | Method | Effect | 95% CI | n | Multiple-comparison flag |
|---|---|---|---:|---|---:|---|
| `energy_%` | `in_deezer_charts` | Spearman rho | `0.137138` | `0.074281` to `0.198910` | 953 | true |
| `energy_%` | `in_apple_charts` | Spearman rho | `0.108353` | `0.045160` to `0.170683` | 953 | true |
| `energy_%` | `in_spotify_charts` | Spearman rho | `0.101403` | `0.038145` to `0.163852` | 953 | true |
| `acousticness_%` | `in_apple_playlists` | Spearman rho | `-0.128653` | `-0.190600` to `-0.065686` | 953 | true |
| `valence_%` | `in_deezer_charts` | Spearman rho | `0.126060` | `0.063061` to `0.188059` | 953 | true |
| `speechiness_%` | `in_apple_charts` | Spearman rho | `-0.118533` | `-0.180677` to `-0.055446` | 953 | true |
| `speechiness_%` | `streams` | Spearman rho | `-0.107816` | `-0.170188` to `-0.044584` | 952 | true |
| `danceability_%` | `in_deezer_charts` | Spearman rho | `0.108498` | `0.045306` to `0.170825` | 953 | true |
| `danceability_%` | `in_spotify_playlists` | Spearman rho | `-0.106539` | `-0.168901` to `-0.043328` | 953 | true |

## Consistency and Interpretation
- **`energy_%`**: The only feature meeting the finding’s consistency rule. It had three positive non-trivial chart outcomes (`in_spotify_charts`, `in_apple_charts`, `in_deezer_charts`), all FDR-flagged, with effects between `0.101` and `0.137`. Its `in_shazam_charts` coefficient was also positive (`0.072595`, CI `0.007391` to `0.137185`, n = `903`) but below the `0.1` non-trivial threshold. Its `streams` coefficient was small and negative (`-0.032472`, CI `-0.095812` to `0.031129`, n = `952`), so the consistency finding is driven by chart outcomes, not streams.
- **`speechiness_%`**: All eight Spearman coefficients were negative, but only two reached `|rho| >= 0.1` (`streams` and `in_apple_charts`). Three additional outcomes were FDR-flagged with smaller effects: `in_spotify_charts` (`-0.087791`), `in_deezer_playlists` (`-0.098790`), and `in_shazam_charts` (`-0.098079`, n = `903`). It was not classified as consistent because only two outcomes crossed the non-trivial threshold.
- **`acousticness_%`**: All eight coefficients were negative, but only `in_apple_playlists` reached `|rho| >= 0.1`. A second outcome, `in_spotify_playlists` (`-0.086693`), was FDR-flagged but below the non-trivial threshold. It was therefore not classified as consistent.
- **`danceability_%`**: Two non-trivial effects were in opposite directions: negative for `in_spotify_playlists` and positive for `in_deezer_charts`. This is not a consistent directional pattern.
- **`valence_%`**: The only non-trivial association was a positive `in_deezer_charts` effect (`0.126060`); other outcomes were small and mixed in sign. This is an isolated association.
- **Weak/noise-like features**: The finding lists `acousticness_%`, `valence_%`, `speechiness_%`, `danceability_%`, `liveness_%`, `bpm`, `instrumentalness_%`, `key`, and `mode` as weak or noise-like under its consistency rule. For `liveness_%`, `bpm`, and `instrumentalness_%`, no outcome reached `|effect| >= 0.1`. For `key` and `mode`, epsilon-squared values were near zero, with maxima `0.005747` and `0.002802`, respectively.

### Streams-specific evidence
For `streams`, only `speechiness_%` crossed the non-trivial threshold: rho = `-0.107816` (95% CI `-0.170188` to `-0.044584`, n = `952`, FDR flag `true`). The next-largest stream associations were `danceability_%` `-0.081668` (CI `-0.144456` to `-0.018225`, n = `952`, flag `false`), `acousticness_%` `-0.060358`, `liveness_%` `-0.059693`, `valence_%` `-0.037821`, `energy_%` `-0.032472`, `instrumentalness_%` `-0.004567`, and `bpm` `0.003626`. `key` had epsilon-squared `0.0` (n = `857`), and `mode` had `0.001744` (n = `952`).

### Multiple-comparison flags
A total of 13 of 80 pairs carry `multiple_comparison_flag: true`:
- `danceability_%`: `in_spotify_playlists`, `in_deezer_charts`
- `valence_%`: `in_deezer_charts`
- `energy_%`: `in_spotify_charts`, `in_apple_charts`, `in_deezer_charts`
- `acousticness_%`: `in_spotify_playlists`, `in_apple_playlists`
- `speechiness_%`: `streams`, `in_spotify_charts`, `in_apple_charts`, `in_deezer_playlists`, `in_shazam_charts`

All nine pairs meeting the `|effect| >= 0.1` threshold were FDR-flagged. Four additional FDR-flagged pairs had absolute effects below `0.1`: `acousticness_%` × `in_spotify_playlists` (`-0.086693`), and `speechiness_%` × `in_spotify_charts` (`-0.087791`), `in_deezer_playlists` (`-0.098790`), and `in_shazam_charts` (`-0.098079`).

## Missingness and Data-Quality Exceptions
- `key`: `95` missing values, share `0.099685` (9.97%). Key tests use pairwise-complete rows: n = `857` for `streams`, `858` for all other outcomes except `in_shazam_charts`, and `817` for `in_shazam_charts`. The finding warns that excluding missing-key rows could bias estimates if missingness is non-random with respect to popularity.
- `in_shazam_charts`: `50` missing values, share `0.052466` (5.25%). Continuous-feature × Shazam tests use n = `903`; the `key` × Shazam test uses n = `817`. The finding warns of potential bias under non-random missingness.
- `streams` conversion: `952` converted, `1` failure, `0` missing. The single failure example is a concatenated feature string: `BPM110KeyAModeMajorDanceability53Valence75Energy69Acousticness7Instrumentalness0Liveness17Speechiness3`. Streams associations therefore use n = `952` for continuous features.
- `in_shazam_charts` conversion: `903` converted, `0` failures, `50` missing.
- The remaining six coerced fields each converted `953` rows with `0` failures and `0` missing values.
- All correlation estimates use pairwise-complete observations, so n varies by pair.

## Limitations and Caveats
- All results are observational associations; the finding makes no causal claims. Platform indicators are engagement metrics, not causal drivers.
- Spearman confidence intervals rely on a large-sample Fisher-z approximation on rho.
- Kruskal-Wallis epsilon-squared confidence intervals are not provided because no closed-form CI was used.
- String-typed numeric fields were coerced in memory for analysis only; no cleaned dataset was persisted.
- Missingness in `key` and `in_shazam_charts` may bias estimates if missingness is non-random.
- The finding applies a common `|effect| >= 0.1` threshold across Spearman rho and epsilon-squared; those effect-size scales are not directly equivalent, although the categorical effects here are near zero under either interpretation.

## Checks and Outputs
- `all_pairs_covered`: passed, `rows=80 expected=80`
- `evidence_csv_written`: passed, `output/runs/spotify_plan_01/evidence/R3_T1/audio_feature_outcome_associations.csv`
- `heatmap_written`: passed, `output/runs/spotify_plan_01/evidence/R3_T1/audio_feature_association_heatmap.png`
- `numeric_conversion_tracked`: passed, `total_failures=1`
- `errors`: none reported

## Detailed Evidence
- `R3_T1_E01` — `output/runs/spotify_plan_01/evidence/R3_T1/audio_feature_outcome_associations.csv` — CSV, complete audio-feature × popularity-outcome association table; columns: `feature`, `outcome`, `method`, `effect_size`, `ci_low`, `ci_high`, `n`, `multiple_comparison_flag`; `record_count: 80`; purpose: supports association conclusions.
- `R3_T1_E02` — `output/runs/spotify_plan_01/evidence/R3_T1/audio_feature_association_heatmap.png` — PNG, heatmap of audio-feature × outcome association effect sizes; purpose: visualises consistency across related outcomes.

These are references to separate files on disk. Their contents were not inspected for this summary.
