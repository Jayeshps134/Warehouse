# R9 T1 — Limitation Register (Spotify songs dataset)

Structured limitation register consolidating dataset-profile evidence and upstream data-quality findings. Each section records the affected variables, the observed value measured against the actual dataset, the likely consequence for interpretation/comparability, and the qualifying language required.

## L01 — missing 'key' values

- **Affected variables:** key
- **Observed value:** 95 missing of 953 rows (9.97%)
- **Likely consequence:** Songs with unknown musical key are excluded from any key-based comparison, which can bias key-vs-popularity conclusions if missingness is non-random; treating missing as a numeric key value would distort key distributions and any key effect estimates.
- **Evidence source:** raw dataset measurement (data/raw/spotify-songs-2023.csv); Upstream R1 findings available for tasks: T1, T2, T3, T4.
- **Qualifying language:** Conclusions involving key must note ~9.97% missing and treat missing as a distinct category, not a value.

## L02 — missing 'in_shazam_charts' values

- **Affected variables:** in_shazam_charts
- **Observed value:** 50 missing of 953 rows (5.25%)
- **Likely consequence:** Cross-platform comparisons involving Shazam chart presence are based on a reduced sample; if missingness correlates with popularity, Shazam-based conclusions about cross-platform reach may be biased and not directly comparable to fully observed platform metrics.
- **Evidence source:** raw dataset measurement (data/raw/spotify-songs-2023.csv); Upstream R1 findings available for tasks: T1, T2, T3, T4.
- **Qualifying language:** Conclusions involving in_shazam_charts must note ~5.25% missing and be restricted to the observed subset; cross-platform comparisons must state the reduced Shazam coverage.

## L03 — 'streams' stored as text

- **Affected variables:** streams
- **Observed value:** dtype=str; parse_failures=1; numeric range 2762.0-3703895074.0
- **Likely consequence:** Any analysis treating streams as numeric requires explicit coercion; naive string handling would misorder or drop values, corrupting popularity rankings and stream-based comparisons.
- **Evidence source:** raw dataset measurement (data/raw/spotify-songs-2023.csv); Upstream R1 findings available for tasks: T1, T2, T3, T4.
- **Qualifying language:** Conclusions involving streams must state that streams were stored as text and explicitly coerced to numeric before analysis.

## L04 — 'in_deezer_playlists' stored as text

- **Affected variables:** in_deezer_playlists
- **Observed value:** dtype=str; parse_failures=79; numeric range 0.0-974.0
- **Likely consequence:** Deezer playlist counts must be coerced before aggregation or correlation; otherwise Deezer-based engagement comparisons are unreliable and not comparable to numeric platform metrics.
- **Evidence source:** raw dataset measurement (data/raw/spotify-songs-2023.csv); Upstream R1 findings available for tasks: T1, T2, T3, T4.
- **Qualifying language:** Conclusions involving in_deezer_playlists must state that the field was stored as text and explicitly coerced to numeric before analysis.

## L05 — absence of a designated target column

- **Affected variables:** target_column, target_type
- **Observed value:** target_column=None, target_type=None (no designated outcome in the raw schema)
- **Likely consequence:** There is no single canonical popularity outcome; conclusions about 'music popularity' depend on which proxy (streams, playlist counts, chart presence) is chosen, and different proxies can yield different conclusions.
- **Evidence source:** raw dataset schema inspection; Upstream R1 findings available for tasks: T1, T2, T3, T4.
- **Qualifying language:** Conclusions about music popularity must name the specific proxy outcome used (e.g., streams or a platform metric) and must not imply a single canonical popularity target.

## L06 — wide release-year span

- **Affected variables:** released_year
- **Observed value:** min=1930, max=2023, std=11.12
- **Likely consequence:** The wide span mixes eras with very different streaming/measurement regimes; pooled popularity conclusions may be dominated by recent releases and are not directly comparable across eras without cohort stratification.
- **Evidence source:** raw dataset measurement (data/raw/spotify-songs-2023.csv); Upstream R1 findings available for tasks: T1, T2, T3, T4.
- **Qualifying language:** Conclusions about popularity must acknowledge the 1930-2023 release-year span and avoid pooled era comparisons without cohort stratification.

## L07 — unequal platform metric ranges

- **Affected variables:** in_spotify_playlists, in_spotify_charts, in_apple_playlists, in_apple_charts, in_deezer_playlists, in_deezer_charts, in_shazam_charts
- **Observed value:** in_spotify_playlists max=52898.0 vs in_deezer_charts max=58.0; platform metrics span very different scales
- **Likely consequence:** Raw platform metrics are not on a common scale, so direct cross-platform comparisons or unnormalized aggregation would over-weight high-range platforms; cross-platform conclusions require scale-aware normalization.
- **Evidence source:** raw dataset measurement (data/raw/spotify-songs-2023.csv); Upstream R1 findings available for tasks: T1, T2, T3, T4.
- **Qualifying language:** Cross-platform conclusions must note that platform metrics have unequal ranges and must use scale-aware normalization rather than raw-value comparison.
