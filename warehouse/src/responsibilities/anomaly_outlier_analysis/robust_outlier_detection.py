"""Shared robust univariate outlier detection helpers for R6.

Provides IQR-based and modified z-score (MAD-based) outlier flags plus an
outlier direction (high/low/none) for a single numeric series. Missing and
parse-failure rows are skipped for flag computation but retained in the output
with ``outlier_direction = none`` and both flags False.

Also exposes a placeholder multivariate anomaly scoring helper for later R6
tasks (T2-T4); it is importable but not used by T1.

All methods are univariate and descriptive; they are sensitive to skew and
heavy tails, which is documented in the task findings.
"""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd

IQR_MULTIPLIER = 1.5
MODIFIED_Z_THRESHOLD = 3.5


def compute_univariate_outlier_flags(
    values: pd.Series,
    valid_mask: pd.Series | None = None,
) -> pd.DataFrame:
    """Compute IQR and modified z-score outlier flags for one numeric series.

    Parameters
    ----------
    values : pd.Series
        Numeric values (may contain NaN).
    valid_mask : pd.Series | None
        Optional boolean mask of rows eligible for flag computation. Rows where
        the mask is False (e.g. missing or parse failures) are excluded from
        quantile/median/MAD estimation and always receive flags False and
        direction 'none'. If None, all non-NaN values are eligible.

    Returns
    -------
    pd.DataFrame with columns:
        iqr_flag (bool), modified_z_flag (bool), outlier_direction (str),
        lower_bound (float), upper_bound (float), median (float), mad (float).
    """
    values = pd.Series(values)
    n = len(values)
    if valid_mask is None:
        eligible = values.notna()
    else:
        eligible = pd.Series(valid_mask, index=values.index).fillna(False).astype(bool) & values.notna()

    iqr_flag = np.zeros(n, dtype=bool)
    mz_flag = np.zeros(n, dtype=bool)
    direction = np.array(["none"] * n, dtype=object)

    eligible_values = values[eligible]
    lower_bound = float("nan")
    upper_bound = float("nan")
    median = float("nan")
    mad = float("nan")

    if eligible_values.shape[0] > 0:
        q1 = float(eligible_values.quantile(0.25))
        q3 = float(eligible_values.quantile(0.75))
        iqr = q3 - q1
        lower_bound = q1 - IQR_MULTIPLIER * iqr
        upper_bound = q3 + IQR_MULTIPLIER * iqr

        median = float(eligible_values.median())
        abs_dev = (eligible_values - median).abs()
        mad = float(abs_dev.median())

        for pos, idx in enumerate(values.index):
            if not eligible.iloc[pos]:
                continue
            x = values.iloc[pos]
            is_iqr = (x < lower_bound) or (x > upper_bound)
            iqr_flag[pos] = bool(is_iqr)

            if mad > 0:
                mz = 0.6745 * (x - median) / mad
            else:
                # MAD fallback: use mean absolute deviation from the median.
                mean_abs_dev = float(abs_dev.mean())
                if mean_abs_dev > 0:
                    mz = 0.6745 * (x - median) / mean_abs_dev
                else:
                    mz = 0.0
            is_mz = abs(mz) > MODIFIED_Z_THRESHOLD
            mz_flag[pos] = bool(is_mz)

            if is_iqr or is_mz:
                direction[pos] = "high" if x > median else "low"

    return pd.DataFrame(
        {
            "iqr_flag": iqr_flag,
            "modified_z_flag": mz_flag,
            "outlier_direction": direction,
            "lower_bound": lower_bound,
            "upper_bound": upper_bound,
            "median": median,
            "mad": mad,
        },
        index=values.index,
    )


def compute_multivariate_anomaly_scores(
    df: pd.DataFrame,
    feature_columns: list[str],
) -> pd.DataFrame:
    """Placeholder multivariate anomaly scoring for later R6 tasks (T2-T4).

    Standardizes the given feature columns (median-imputing missing values) and
    returns a per-row robust distance score based on the median and MAD of each
    standardized feature. This is intentionally simple and is NOT used by T1;
    it exists so the module stays importable and extensible for later tasks.
    """
    out = pd.DataFrame(index=df.index)
    present = [c for c in feature_columns if c in df.columns]
    if not present:
        out["anomaly_score"] = 0.0
        return out
    z_parts: list[pd.Series] = []
    for col in present:
        series = pd.to_numeric(df[col], errors="coerce")
        med = series.median()
        filled = series.fillna(med)
        mad = (filled - med).abs().median()
        scale = mad if mad and mad > 0 else (filled - med).abs().mean()
        if not scale or scale <= 0:
            scale = 1.0
        z_parts.append((filled - med) / scale)
    z_df = pd.concat(z_parts, axis=1)
    out["anomaly_score"] = np.sqrt((z_df ** 2).sum(axis=1))
    return out
