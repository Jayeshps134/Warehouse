# Predictive Insight Synthesis (R9 T4)

Domain-terms interpretation of upstream predictive modeling and evaluation findings, with prioritized actionable insights and withheld claims.

## Model Scope and Limits

- Outcomes used: streams, in_spotify_playlists
- Model families: streams_ridge_baseline, streams_random_forest_alternative, platform_outcome_poisson_baseline, platform_outcome_random_forest_alternative
- Note: Profile reports target_column = None; the predictive outcome was explicitly selected upstream and is proxy-specific.

### What the models establish
- Models were fit and evaluated for outcomes: streams, in_spotify_playlists. Upstream validation performance: streams_ridge_baseline on streams: validation R2 mean=-0.1243; streams_random_forest_alternative on streams: validation R2 mean=0.3755; platform_outcome_poisson_baseline on in_spotify_playlists: validation R2 mean=-0.2999; platform_outcome_random_forest_alternative on in_spotify_playlists: validation R2 mean=0.4330.
- Leakage audit reviewed 47 features; high-risk platform metrics were excluded from R7 predictors.

### What the models do NOT establish
- The models do not establish causal effects of audio features on streams; they characterize predictive association only.
- The models do not establish that platform presence (playlists/charts) causes popularity; platform metrics are observational indicators.
- Because target_column = None in the profile, no canonical popularity outcome exists; the outcome(s) used were selected upstream (streams, in_spotify_playlists) and conclusions are proxy-specific.

## Prioritized Actionable Insights

### I01 (priority 1)

Treat audio/metadata-based prediction of streams as a weak ranking signal (best validation R2=0.3755); do not use it for individual-track stream forecasts.

- Supporting evidence: R8_T2 evaluation_metrics[streams]
- Qualifying limitations: L05, L03

### I02 (priority 2)

Prioritize playlist-inclusion modeling over stream forecasting: in_spotify_playlists validation R2=0.4330 is the stronger predictive target for playlist-oriented decisions.

- Supporting evidence: R8_T2 evaluation_metrics[in_spotify_playlists]
- Qualifying limitations: L05, L07

### I03 (priority 3)

Keep contemporaneous platform metrics (charts/playlists) out of predictor sets; they are target proxies and inflate apparent performance.

- Supporting evidence: R8_T3 leakage_audit
- Qualifying limitations: L07

### I04 (priority 4)

Stratify popularity analyses by release era; the 1930-2023 span mixes different streaming regimes and pooled conclusions are not era-comparable.

- Supporting evidence: R9_T1 limitation L06 (release-year span)
- Qualifying limitations: L06

## Withheld Claims

### W01

- Withheld claim: Audio features (e.g., danceability, energy, bpm) cause higher streams.
- Reason unsupported: Models estimate predictive association, not causal effects; no experimental or quasi-experimental identification was performed, and streams is a proxy outcome (target_column = None).
- Related limitation: L05

### W02

- Withheld claim: Platform presence (playlist/chart inclusion) causes popularity.
- Reason unsupported: Platform metrics are observational indicators and contemporaneous proxies of popularity; they are not controlled or experimental outcomes, and their unequal ranges preclude raw cross-platform causal comparison.
- Related limitation: L07

### W03

- Withheld claim: The models can confidently predict individual-track popularity.
- Reason unsupported: target_column = None means the outcome was selected upstream and is proxy-specific; documented missingness (key 9.97%, in_shazam_charts 5.25%) and text-typed numeric fields (streams, in_deezer_playlists) limit precision, and validation performance is modest.
- Related limitation: L05

### W04

- Withheld claim: Key-based or Shazam-based conclusions generalize to the full catalog.
- Reason unsupported: key has ~9.97% missing and in_shazam_charts ~5.25% missing; conclusions are restricted to the observed subset and may be biased if missingness is non-random.
- Related limitation: L01
