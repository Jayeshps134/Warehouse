"""Shared statistical helpers for R3 association analysis.

Provides rank-based and Pearson correlation with confidence intervals,
group-comparison effect sizes (Kruskal-Wallis with epsilon-squared, and
Cliff's delta / rank-biserial), Benjamini-Hochberg FDR flagging, and
missingness-aware pairwise association computation.

Implemented with numpy/pandas only (no scipy dependency). All functions are
observational/descriptive-inferential only; no causal claims are implied.
"""

from __future__ import annotations

import math
from typing import Any

import numpy as np
import pandas as pd


def _finite(value: Any) -> float | None:
    """Return a rounded float or None for non-finite/NaN values."""
    try:
        f = float(value)
    except (TypeError, ValueError):
        return None
    if not math.isfinite(f):
        return None
    return round(f, 6)


def _norm_ppf(p: float) -> float:
    """Inverse standard normal CDF via Acklam's rational approximation."""
    if p <= 0.0:
        return -math.inf
    if p >= 1.0:
        return math.inf
    a = [-3.969683028665376e+01, 2.209460984245205e+02, -2.759285104469687e+02,
         1.383577518672690e+02, -3.066479806614716e+01, 2.506628277459239e+00]
    b = [-5.447609879822406e+01, 1.615858368580409e+02, -1.556989798598866e+02,
         6.680131188771972e+01, -1.328068155288572e+01]
    c = [-7.784894002430293e-03, -3.223964580411365e-01, -2.400758277161838e+00,
         -2.549732539343734e+00, 4.374664141464968e+00, 2.938163982698783e+00]
    d = [7.784695709041462e-03, 3.224671290700398e-01, 2.445134137142996e+00,
         3.754408661907416e+00]
    plow = 0.02425
    phigh = 1 - plow
    if p < plow:
        q = math.sqrt(-2 * math.log(p))
        return (((((c[0]*q+c[1])*q+c[2])*q+c[3])*q+c[4])*q+c[5]) / \
               ((((d[0]*q+d[1])*q+d[2])*q+d[3])*q+1)
    if p > phigh:
        q = math.sqrt(-2 * math.log(1 - p))
        return -(((((c[0]*q+c[1])*q+c[2])*q+c[3])*q+c[4])*q+c[5]) / \
                ((((d[0]*q+d[1])*q+d[2])*q+d[3])*q+1)
    q = p - 0.5
    r = q * q
    return (((((a[0]*r+a[1])*r+a[2])*r+a[3])*r+a[4])*r+a[5])*q / \
           (((((b[0]*r+b[1])*r+b[2])*r+b[3])*r+b[4])*r+1)


def _pearson_r(x: np.ndarray, y: np.ndarray) -> float:
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    xm = x - x.mean()
    ym = y - y.mean()
    denom = math.sqrt(float(np.sum(xm * xm)) * float(np.sum(ym * ym)))
    if denom == 0.0:
        return float("nan")
    return float(np.sum(xm * ym) / denom)


def _pearson_p(r: float, n: int) -> float | None:
    """Two-sided p-value for Pearson r via t approximation."""
    if n < 3 or not math.isfinite(r) or abs(r) >= 1.0:
        return None
    df = n - 2
    t = r * math.sqrt(df / (1 - r * r))
    # Student-t two-sided p via incomplete beta; approximate with normal for
    # large df, else use a numeric integration of the t density.
    return _t_two_sided_p(t, df)


def _t_two_sided_p(t: float, df: float) -> float:
    """Two-sided p-value for Student-t using the regularized incomplete beta."""
    x = df / (df + t * t)
    ib = _betainc(df / 2.0, 0.5, x)
    return max(0.0, min(1.0, ib))


def _betainc(a: float, b: float, x: float) -> float:
    """Regularized incomplete beta I_x(a,b) via continued fraction."""
    if x <= 0.0:
        return 0.0
    if x >= 1.0:
        return 1.0
    lbeta = math.lgamma(a) + math.lgamma(b) - math.lgamma(a + b)
    front = math.exp(math.log(x) * a + math.log(1 - x) * b - lbeta) / a
    if x < (a + 1) / (a + b + 2):
        return front * _betacf(a, b, x)
    return 1.0 - _betainc(b, a, 1 - x)


def _betacf(a: float, b: float, x: float) -> float:
    """Continued fraction for incomplete beta (Lentz's method)."""
    tiny = 1e-30
    qab = a + b
    qap = a + 1
    qam = a - 1
    c = 1.0
    d = 1.0 - qab * x / qap
    if abs(d) < tiny:
        d = tiny
    d = 1.0 / d
    h = d
    for m in range(1, 200):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1.0 + aa * d
        if abs(d) < tiny:
            d = tiny
        c = 1.0 + aa / c
        if abs(c) < tiny:
            c = tiny
        d = 1.0 / d
        h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1.0 + aa * d
        if abs(d) < tiny:
            d = tiny
        c = 1.0 + aa / c
        if abs(c) < tiny:
            c = tiny
        d = 1.0 / d
        delta = d * c
        h *= delta
        if abs(delta - 1.0) < 1e-10:
            break
    return h


def fisher_ci(r: float, n: int, alpha: float = 0.05) -> tuple[float | None, float | None]:
    """Fisher z-transform confidence interval for a correlation."""
    if n < 4 or r is None or not math.isfinite(r) or abs(r) >= 1.0:
        return None, None
    z = 0.5 * math.log((1 + r) / (1 - r))
    se = 1.0 / math.sqrt(n - 3)
    zcrit = _norm_ppf(1 - alpha / 2)
    lo = z - zcrit * se
    hi = z + zcrit * se
    return math.tanh(lo), math.tanh(hi)


def spearman_ci(rho: float, n: int, alpha: float = 0.05) -> tuple[float | None, float | None]:
    """Approximate CI for Spearman rho via Fisher z on rho."""
    return fisher_ci(rho, n, alpha=alpha)


def pearson_with_ci(x: pd.Series, y: pd.Series, alpha: float = 0.05) -> dict[str, Any]:
    """Pearson correlation with Fisher-z CI on pairwise-complete data."""
    pair = pd.DataFrame({"x": x, "y": y}).dropna()
    n = int(pair.shape[0])
    if n < 3 or pair["x"].nunique() < 2 or pair["y"].nunique() < 2:
        return {"method": "pearson", "effect_size": None, "ci_low": None,
                "ci_high": None, "n": n, "p_value": None}
    r = _pearson_r(pair["x"].to_numpy(float), pair["y"].to_numpy(float))
    lo, hi = fisher_ci(r, n, alpha=alpha)
    return {"method": "pearson", "effect_size": _finite(r),
            "ci_low": _finite(lo), "ci_high": _finite(hi), "n": n,
            "p_value": _finite(_pearson_p(r, n))}


def spearman_with_ci(x: pd.Series, y: pd.Series, alpha: float = 0.05) -> dict[str, Any]:
    """Spearman rank correlation with approximate CI on pairwise-complete data."""
    pair = pd.DataFrame({"x": x, "y": y}).dropna()
    n = int(pair.shape[0])
    if n < 3 or pair["x"].nunique() < 2 or pair["y"].nunique() < 2:
        return {"method": "spearman", "effect_size": None, "ci_low": None,
                "ci_high": None, "n": n, "p_value": None}
    rx = pair["x"].rank().to_numpy(float)
    ry = pair["y"].rank().to_numpy(float)
    rho = _pearson_r(rx, ry)
    lo, hi = spearman_ci(rho, n, alpha=alpha)
    return {"method": "spearman", "effect_size": _finite(rho),
            "ci_low": _finite(lo), "ci_high": _finite(hi), "n": n,
            "p_value": _finite(_pearson_p(rho, n))}


def _chi2_sf(x: float, df: int) -> float:
    """Survival function of chi-square via regularized upper incomplete gamma."""
    if x <= 0:
        return 1.0
    return _gammainc_upper(df / 2.0, x / 2.0)


def _gammainc_upper(a: float, x: float) -> float:
    """Regularized upper incomplete gamma Q(a,x)."""
    if x < a + 1:
        return 1.0 - _gammainc_lower(a, x)
    # Continued fraction for Q.
    tiny = 1e-30
    b = x + 1 - a
    c = 1.0 / tiny
    d = 1.0 / b
    h = d
    for i in range(1, 300):
        an = -i * (i - a)
        b += 2
        d = an * d + b
        if abs(d) < tiny:
            d = tiny
        c = b + an / c
        if abs(c) < tiny:
            c = tiny
        d = 1.0 / d
        delta = d * c
        h *= delta
        if abs(delta - 1.0) < 1e-10:
            break
    return math.exp(-x + a * math.log(x) - math.lgamma(a)) * h


def _gammainc_lower(a: float, x: float) -> float:
    """Regularized lower incomplete gamma P(a,x) via series."""
    if x <= 0:
        return 0.0
    ap = a
    s = 1.0 / a
    delta = s
    for _ in range(300):
        ap += 1
        delta *= x / ap
        s += delta
        if abs(delta) < abs(s) * 1e-12:
            break
    return s * math.exp(-x + a * math.log(x) - math.lgamma(a))


def kruskal_epsilon_squared(groups: list[np.ndarray]) -> dict[str, Any]:
    """Kruskal-Wallis test with epsilon-squared effect size (numpy only)."""
    groups = [np.asarray(g, dtype=float) for g in groups if g is not None and len(g) > 0]
    k = len(groups)
    n = int(sum(len(g) for g in groups))
    if k < 2 or n <= k:
        return {"method": "kruskal_wallis_epsilon_squared", "effect_size": None,
                "ci_low": None, "ci_high": None, "n": n, "p_value": None}
    all_vals = np.concatenate(groups)
    ranks = pd.Series(all_vals).rank().to_numpy(float)
    idx = 0
    rank_sums = []
    for g in groups:
        rank_sums.append(float(ranks[idx:idx + len(g)].sum()))
        idx += len(g)
    h = 12.0 / (n * (n + 1)) * sum(rs * rs / len(g) for rs, g in zip(rank_sums, groups)) - 3 * (n + 1)
    # Tie correction.
    _, counts = np.unique(all_vals, return_counts=True)
    tie = float(np.sum(counts ** 3 - counts))
    if tie > 0:
        h /= (1 - tie / (n ** 3 - n))
    p = _chi2_sf(h, k - 1)
    eps = (h - k + 1) / (n - k)
    eps = max(0.0, min(1.0, eps))
    return {"method": "kruskal_wallis_epsilon_squared", "effect_size": _finite(eps),
            "ci_low": None, "ci_high": None, "n": n, "p_value": _finite(p)}


def cliffs_delta(x: np.ndarray, y: np.ndarray) -> float | None:
    """Cliff's delta between two samples (rank-biserial style effect size)."""
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    if len(x) == 0 or len(y) == 0:
        return None
    diff = x[:, None] - y[None, :]
    gt = float(np.sum(diff > 0))
    lt = float(np.sum(diff < 0))
    return (gt - lt) / (len(x) * len(y))


def group_comparison(feature: pd.Series, outcome: pd.Series, alpha: float = 0.05) -> dict[str, Any]:
    """Group comparison of an outcome across categorical feature levels."""
    pair = pd.DataFrame({"g": feature, "o": outcome}).dropna()
    n = int(pair.shape[0])
    if n < 3 or pair["g"].nunique() < 2:
        return {"method": "kruskal_wallis_epsilon_squared", "effect_size": None,
                "ci_low": None, "ci_high": None, "n": n, "p_value": None,
                "cliffs_delta": None, "n_groups": int(pair["g"].nunique())}
    groups = [sub["o"].to_numpy(float) for _, sub in pair.groupby("g", observed=True)]
    kw = kruskal_epsilon_squared(groups)
    medians = pair.groupby("g", observed=True)["o"].median().sort_values()
    delta = None
    if len(medians) >= 2:
        low_g = medians.index[0]
        high_g = medians.index[-1]
        x = pair.loc[pair["g"] == high_g, "o"].to_numpy(float)
        y = pair.loc[pair["g"] == low_g, "o"].to_numpy(float)
        delta = cliffs_delta(x, y)
    kw["cliffs_delta"] = _finite(delta)
    kw["n_groups"] = int(pair["g"].nunique())
    return kw


def bh_fdr_flags(p_values: list[float | None], alpha: float = 0.05) -> list[bool]:
    """Benjamini-Hochberg FDR flag per hypothesis (True = significant)."""
    m = len(p_values)
    flags = [False] * m
    indexed = [(i, p) for i, p in enumerate(p_values) if p is not None and math.isfinite(p)]
    if not indexed:
        return flags
    indexed.sort(key=lambda t: t[1])
    k = len(indexed)
    threshold_rank = -1
    for rank, (_, p) in enumerate(indexed, start=1):
        if p <= (rank / k) * alpha:
            threshold_rank = rank
    if threshold_rank > 0:
        cutoff = indexed[threshold_rank - 1][1]
        for i, p in indexed:
            if p <= cutoff:
                flags[i] = True
    return flags


def pairwise_association(feature: pd.Series, outcome: pd.Series,
                         feature_kind: str = "continuous", alpha: float = 0.05) -> dict[str, Any]:
    """Missingness-aware association between one feature and one outcome."""
    if feature_kind == "categorical":
        return group_comparison(feature, outcome, alpha=alpha)
    sp = spearman_with_ci(feature, outcome, alpha=alpha)
    pe = pearson_with_ci(feature, outcome, alpha=alpha)
    return {
        "method": sp["method"],
        "effect_size": sp["effect_size"],
        "ci_low": sp["ci_low"],
        "ci_high": sp["ci_high"],
        "n": sp["n"],
        "p_value": sp["p_value"],
        "pearson_effect_size": pe["effect_size"],
        "pearson_ci_low": pe["ci_low"],
        "pearson_ci_high": pe["ci_high"],
    }
