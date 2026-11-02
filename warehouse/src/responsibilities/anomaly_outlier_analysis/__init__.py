"""R6 anomaly/outlier analysis responsibility package.

Detects and characterizes song-level, artist-level, audio-profile, and
cross-platform engagement anomalies in the Spotify songs dataset,
distinguishing plausible exceptional performance from data-quality,
parsing, missingness, aggregation, or measurement artifacts.

Task T1 (song-level metric outliers) lives in ``song_metric_outliers``.
Shared helpers: ``data_loader`` (numeric parsing with flags) and
``robust_outlier_detection`` (IQR / modified z-score flags).
"""
