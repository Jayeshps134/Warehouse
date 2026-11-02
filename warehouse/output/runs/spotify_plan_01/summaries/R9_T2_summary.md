# T2 — Association Narrative Summary (R9, run `spotify_plan_01`)

## Task Context

T2 asked for a plain-language, explicitly non-causal narrative of the direction and relative strength of associations among audio features (`danceability_%`, `valence_%`, `energy_%`, `acousticness_%`, `bpm`, and related attributes), platform playlist/chart indicators, and streams/popularity measures. The finding reports `status: completed` for responsibility `R9` and supplies a narrative enumeration of 124 association statements plus supporting structured records, robustness thresholds, and a causal-language audit. Expected deliverables and acceptance criteria were **not supplied** in the task context, so deliverable-level compliance cannot be verified from it.

## Work Completed

- Produced a non-causal narrative ("Association Narrative (R9 T2)") composed of one association sentence per variable pair, each carrying a direction, a robustness label (`robust`, `weak_or_noisy`, `inconclusive`), a Spearman rho, and an upstream finding reference.
- Enumerated **124 relationships** in a structured `relationships` array (`REL_0001`–`REL_0124`), each mapping 1:1 to a narrative sentence.
- Ran a causal-language audit over 124 draft sentences against 24 causal terms (`cause/causes/driven/impact/influence/leads to/results in/produces/determines/predicts causally/causal`, etc.): **0 detected**, `all_removed_or_rephrased: true`.
- Compared supplied profile-evidence statistics against upstream descriptives and reported a match/unverifiable status per variable (see below).
- Reported `validation`: `causal_terms_detected: 0`, `all_relationships_have_robustness: true`, `all_relationships_have_reference: true`.
- `limitations: []` and `errors: []` — both explicitly empty, i.e. the finding reports no self-identified limitations or errors.

## Method and Robustness Definitions

All associations are **Spearman rank correlations** (rho) between variable pairs, reported without p-values, confidence intervals, or sample sizes in this finding. Robustness labels follow the declared `robustness_thresholds`:

- `robust_min_abs_effect`: 0.10; `weak_min_abs_effect`: 0.05; `small_min_abs_effect`: 0.02; `min_robust_n`: 100.
- Verbatim definition: "robust: |effect|>=0.10 and CI excludes 0 or FDR-significant and consistency not direction_inconsistent/weak_or_noise and n>=100; weak_or_noisy: |effect|>=0.05 or (|effect|>=0.02 and significant) or consistency flagged; inconclusive: |effect|<0.02 or n<100."

Label totals: **42 robust, 38 weak_or_noisy, 44 inconclusive** (of 124). Upstream sources cited: `T1`, `T2`, `T3`, `T4` in `counts`, with concrete references to `R2_T3`, `R3_T1`, `R3_T2`, `R3_T3`.

Coverage by block: 80 audio-feature × outcome pairs (`bpm`, `danceability_%`, `valence_%`, `energy_%`, `acousticness_%`, `instrumentalness_%`, `liveness_%`, `speechiness_%`, `key`, `mode` — each against `streams` and the seven playlist/chart indicators); 21 cross-platform indicator pairs; 7 platform-vs-streams pairs; 16 metadata (`released_year`, `artist_count`) pairs.

## Key Findings

### Platform presence vs streams — strongest and most consistent block (7/7 robust)

| Indicator | Direction | rho | Label |
|---|---|---|---|
| `in_spotify_playlists` | positive | 0.832 | robust |
| `in_deezer_playlists` | positive | 0.739 | robust |
| `in_apple_playlists` | positive | 0.668 | robust |
| `in_apple_charts` | positive | 0.335 | robust |
| `in_spotify_charts` | positive | 0.255 | robust |
| `in_deezer_charts` | positive | 0.228 | robust |
| `in_shazam_charts` | positive | 0.201 | robust |

Interpretation supported by the finding: playlist presence co-varies with streams much more strongly than chart presence, and all signs are positive; no causal direction is asserted.

### Cross-platform indicator co-occurrence (21/21 robust, all positive)

Rhocs span 0.128 to 0.848. Strongest: `in_spotify_playlists` vs `in_deezer_playlists` (0.848), `in_apple_playlists` vs `in_deezer_playlists` (0.804), `in_spotify_playlists` vs `in_apple_playlists` (0.781). Mid-range: `in_spotify_charts` vs `in_deezer_charts` (0.589), `in_spotify_charts` vs `in_shazam_charts` (0.573), `in_apple_charts` vs `in_shazam_charts` (0.560), `in_spotify_charts` vs `in_apple_charts` (0.521). Weakest within the block: `in_spotify_playlists` vs `in_spotify_charts` (0.128).

### Metadata (outside the explicitly listed task scope but material)

- `released_year`: robust **negative** with `streams` (−0.682), `in_spotify_playlists` (−0.660), `in_deezer_playlists` (−0.549), `in_apple_playlists` (−0.406); robust **positive** with `in_deezer_charts` (0.155), `in_shazam_charts` (0.150), `in_spotify_charts` (0.146); `in_apple_charts` inconclusive (−0.022).
- `artist_count`: robust negative with `streams` (−0.155) and `in_spotify_playlists` (−0.112); weak_or_noisy negative with `in_deezer_playlists` (−0.087) and `in_apple_charts` (−0.066); weak_or_noisy positive with `in_deezer_charts` (0.062); inconclusive for `in_spotify_charts` (0.010), `in_apple_playlists` (−0.021), `in_shazam_charts` (−0.036).

### Audio features vs outcomes — mostly weak, noisy, or inconclusive

Of the 80 audio-feature pairs: **5 robust, 35 weak_or_noisy, 40 inconclusive**. The only robust audio-feature associations:

| Pair | Direction | rho | Label |
|---|---|---|---|
| `energy_%` vs `in_deezer_charts` | positive | 0.137 | robust |
| `acousticness_%` vs `in_apple_playlists` | negative | −0.129 | robust |
| `valence_%` vs `in_deezer_charts` | positive | 0.126 | robust |
| `energy_%` vs `in_apple_charts` | positive | 0.108 | robust |
| `energy_%` vs `in_spotify_charts` | positive | 0.101 | robust |

Per-feature pattern as reported:

- **`bpm`**: all positive, but small — weak_or_noisy only for `in_spotify_charts` (0.056) and `in_shazam_charts` (0.055); the other six pairs inconclusive (0.000–0.039). Effectively no usable signal against `streams` (0.004).
- **`danceability_%`**: all eight pairs weak_or_noisy; signs mixed (negative with `streams` −0.082, `in_spotify_playlists` −0.107, `in_deezer_playlists` −0.070, `in_apple_charts` −0.018; positive with `in_deezer_charts` 0.108, `in_spotify_charts` 0.037, `in_apple_playlists` 0.001, `in_shazam_charts` 0.001).
- **`valence_%`**: mostly inconclusive; weak_or_noisy negative with `in_spotify_playlists` (−0.077); one robust positive with `in_deezer_charts` (0.126).
- **`energy_%`**: positive with every chart/playlist indicator (robust for Deezer charts 0.137, Apple charts 0.108, Spotify charts 0.101; weak_or_noisy for Apple playlists 0.059 and Shazam charts 0.073; inconclusive for Deezer playlists 0.031), but negative and inconclusive against `streams` (−0.032) and `in_spotify_playlists` (−0.026).
- **`acousticness_%`**: negative everywhere (8/8), robust only for `in_apple_playlists` (−0.129); weak_or_noisy for `streams` (−0.060), `in_spotify_playlists` (−0.087), `in_spotify_charts` (−0.059), `in_apple_charts` (−0.081), `in_deezer_playlists` (−0.084); inconclusive for `in_deezer_charts` (−0.024) and `in_shazam_charts` (−0.049).
- **`instrumentalness_%`**: all eight inconclusive (|rho| ≤ 0.048), signs mixed.
- **`liveness_%`**: only `streams` is weak_or_noisy (−0.060); the other seven inconclusive (−0.040 to 0.020).
- **`speechiness_%`**: negative with all eight outcomes, all weak_or_noisy (largest: `in_apple_charts` −0.119, `streams` −0.108, `in_deezer_playlists` −0.099, `in_shazam_charts` −0.098).
- **`key`**: all eight inconclusive (|rho| ≤ 0.006); several labelled "null direction".
- **`mode`**: all eight labelled weak_or_noisy with |rho| ≤ 0.003, signs mixed — see anomaly note below.

## Exceptions and Anomalies

- **Label–threshold tension for low-magnitude pairs.** The declared rule states `|effect|<0.02` ⇒ inconclusive, yet all eight `mode` pairs (rho 0.000–0.003) are labelled `weak_or_noisy`, and `danceability_%` vs `in_apple_playlists` (0.001), `in_shazam_charts` (0.001) and `valence_%` vs `in_apple_playlists` (0.020) are also `weak_or_noisy`. Conversely, several |rho| ≥ 0.10 pairs are labelled `weak_or_noisy` rather than robust (`danceability_%` vs `in_spotify_playlists` −0.107 and vs `in_deezer_charts` 0.108; `speechiness_%` vs `streams` −0.108 and vs `in_apple_charts` −0.119), while `artist_count` vs `in_spotify_playlists` (−0.112) is labelled robust. The finding does not report the CI/FDR/n inputs that the definition says determine these edge cases, so the labels cannot be independently reconciled from this finding alone. Retained as reported, flagged as an internal inconsistency.
- **Direction label inconsistency at zero effect.** `key` vs `streams` is described as "null direction" with rho 0.000, while `key` vs `in_spotify_playlists` and `key` vs `in_apple_playlists` are described as "positive" at rho 0.000 (exceptions list gives 0.000463 and 0.000228); `mode` pairs similarly alternate between "null" and "positive" at rho 0.000–0.003.
- **Narrative vs exceptions precision.** Narrative sentences round rho to three decimals (e.g. `bpm` vs `streams` = 0.004); the `exceptions` array gives more precision (0.003626). Not contradictory, but the two representations differ in precision.
- **`profile_evidence_comparison` result:** supplied vs observed descriptives match for `danceability_%` (mean 66.96957 vs supplied 66.97; std 14.63061 vs 14.63; observed median 69.0), `energy_%` (64.279119 vs 64.28; 16.550526 vs 16.55; median 66.0), `acousticness_%` (27.057712 vs 27.06; 25.996077 vs 26.00; median 18.0). `in_spotify_playlists` (supplied mean 5,200.12, median 2,224) is marked **`not_verifiable_from_upstream`** — no upstream descriptive finding was available; reported as unverified rather than confirmed or refuted.
- The 44-item `exceptions` list is essentially the set of inconclusive pairs (43 relationship-level entries) plus the `released_year` vs `in_apple_charts` case; it is not a list of contradictory or surprising findings.

## Limitations and Caveats

- The finding itself declares `limitations: []` and `errors: []`. The following are observations about what the evidence does **not** contain, not claims that the analysis failed:
  - No p-values, confidence intervals, or sample sizes are reported, so the FDR/CI/`n>=100` conditions in the robustness definition are unverifiable here.
  - No correlation matrix, no multiple-comparison correction results, and no consistency/direction-inconsistency flags are shown for individual pairs.
  - All associations are bivariate rank correlations; the narrative does not report partial, stratified, or multivariable results, nor any non-linearity assessment beyond the choice of Spearman.
  - `counts.upstream_sources` lists `T1`–`T4`, but the relationship records reference only `R3_T1`, `R3_T2`, `R3_T3` (plus `R2_T3` for descriptives); the `T4` contribution is not traceable from the supplied records.
- The task asked for `energy_%`, `valence_%`, `danceability_%`, `acousticness_%`, `bpm` "and related attributes"; those plus `instrumentalness_%`, `liveness_%`, `speechiness_%`, `key`, `mode` are covered. Metadata variables (`released_year`, `artist_count`) extend beyond the listed scope but carry the largest reported associations, so they materially affect domain interpretation.
- The domain-level summary the task requested is present only as per-pair sentences plus a `main_conclusions` list restricted to the 42 robust pairs; the finding contains no synthesized overall domain narrative, no hypothesis statements, and no recommendations beyond the robustness labelling.

## Detailed Evidence

Two evidence artifacts are declared; their contents were **not** inspected.

- `R9_T2_E01` — `output/runs/spotify_plan_01/evidence/R9_T2/association_narrative_records.csv`, format `csv`, 124 rows, columns `relationship_id`, `variables`, `direction`, `robustness_label`, `upstream_finding_reference`, `narrative_sentence`. Described as per-relationship records for every association stated in the narrative, supporting the association narrative.
- `R9_T2_E02` — `output/runs/spotify_plan_01/evidence/R9_T2/association_narrative.md`, format `md`. Described as the plain-language non-causal narrative organized by feature family and platform indicator family, with robustness qualifiers and explicit association phrasing.

## Artifacts and Source References

- `output/runs/spotify_plan_01/findings/R3_T1.json` (`R3_T1:association_results`) — source for all 80 audio-feature pairs.
- `output/runs/spotify_plan_01/findings/R3_T2.json` (`R3_T2:release_year_continuous_associations`, `R3_T2:artist_count_continuous_associations`) — source for metadata pairs.
- `output/runs/spotify_plan_01/findings/R3_T3.json` (`R3_T3:cross_platform_associations`, `R3_T3:platform_vs_streams`) — source for the 21 cross-platform and 7 platform-vs-streams pairs.
- `R2_T3:marginal_summary` — source used for the profile-evidence descriptive comparison.
- Run identifier: `spotify_plan_01`; responsibility `R9`; task `T2`.
