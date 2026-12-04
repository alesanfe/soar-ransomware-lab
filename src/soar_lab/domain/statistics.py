"""Canonical statistical core for the SOAR Lab measurement layer (M-001).

Single source of truth for every percentile / distribution calculation in
the project. ISO 15939 alignment: one metric, one definition, one algorithm.

Canonical percentile method: linear interpolation over the empirical CDF
(same convention as ``numpy.percentile`` default and
``statistics.quantiles(method='inclusive')``). This was the method already
used by ``generate_e2e_report`` for the TFM tables, so it is the one that
keeps published numbers comparable.

Do NOT reimplement percentile logic elsewhere — consume this module.
"""

from __future__ import annotations

import math
import statistics
from typing import Any

__all__ = [
    "MetricNotComputable",
    "percentile",
    "percentiles",
    "summary_stats",
    "iqr_outlier_bounds",
    "mad_outlier_bounds",
    "t_critical_975",
    "welch_ci95",
]


class MetricNotComputable(ValueError):
    """Raised when a metric cannot be computed honestly from the data."""


def percentile(data: list[float], pct: float) -> float:
    """Compute a percentile via linear interpolation (canonical method).

    Args:
        data: sample values (unsorted accepted)
        pct: percentile in [0, 100]

    Returns:
        The percentile value, or 0.0 for empty input.

    Raises:
        MetricNotComputable: ``data`` is ``None`` — a caller bug, not an
            empty sample (``[]`` legitimately maps to ``0.0``).
    """
    if data is None:
        raise MetricNotComputable("percentile() requires a sequence, got None")
    if not data:
        return 0.0
    if not 0 <= pct <= 100:
        raise ValueError(f"pct must be in [0,100], got {pct}")
    s = sorted(data)
    k = (len(s) - 1) * pct / 100
    f = int(k)
    c = min(f + 1, len(s) - 1)
    return round(s[f] + (s[c] - s[f]) * (k - f), 2)


def percentiles(
    data: list[float], marks: tuple[int, ...] = (50, 75, 90, 95, 99)
) -> dict[str, float]:
    """Standard percentile bundle used by KPI reporting."""
    return {f"p{int(m)}": percentile(data, m) for m in marks}


def summary_stats(data: list[float]) -> dict[str, Any]:
    """Full distribution description (M-010).

    Returns mean/median/std/mad/iqr/percentiles/skewness/kurtosis plus n.
    Robust to n<3 (higher moments reported as 0 rather than NaN so
    downstream JSON stays valid).
    """
    n = len(data)
    if n == 0:
        return {
            "n": 0,
            "mean": 0.0,
            "median": 0.0,
            "std": 0.0,
            "mad": 0.0,
            "iqr": 0.0,
            "min": 0.0,
            "max": 0.0,
            "skewness": 0.0,
            "kurtosis": 0.0,
        } | percentiles(data)
    s = sorted(data)
    mean = statistics.fmean(s)
    median = statistics.median(s)
    std = statistics.stdev(s) if n > 1 else 0.0
    mad = statistics.median([abs(x - median) for x in s])
    q1 = percentile(s, 25)
    q3 = percentile(s, 75)
    skew = kurt = 0.0
    if n > 2 and std > 0:
        m3 = sum((x - mean) ** 3 for x in s) / n
        m4 = sum((x - mean) ** 4 for x in s) / n
        skew = m3 / std**3
        kurt = m4 / std**4 - 3.0  # excess kurtosis
    return {
        "n": n,
        "mean": round(mean, 3),
        "median": round(median, 3),
        "std": round(std, 3),
        "mad": round(mad, 3),
        "iqr": round(q3 - q1, 3),  # pragma: no mutate≡round(,4))
        "min": round(s[0], 3),
        "max": round(s[-1], 3),
        "skewness": round(skew, 3),
        "kurtosis": round(kurt, 3),
    } | percentiles(s)


def iqr_outlier_bounds(data: list[float], k: float = 1.5) -> tuple[float, float]:
    """Tukey fence bounds (M-009). Values outside are outliers."""
    if len(data) < 4:
        return (-math.inf, math.inf)
    q1, q3 = percentile(data, 25), percentile(data, 75)
    iqr = q3 - q1
    return (q1 - k * iqr, q3 + k * iqr)


def mad_outlier_bounds(data: list[float], z: float = 3.5) -> tuple[float, float]:
    """Modified-z-score bounds via MAD (M-009)."""
    if len(data) < 4:
        return (-math.inf, math.inf)
    med = statistics.median(data)
    mad = statistics.median([abs(x - med) for x in data])
    if mad == 0:
        return (-math.inf, math.inf)
    delta = z * mad / 0.6745
    return (med - delta, med + delta)


# ---- Welch's t interval (exact Student-t quantile, no scipy) -------------


def _betacf(a: float, b: float, x: float) -> float:
    """Continued-fraction evaluation for the incomplete beta function.

    Lentz's method (Numerical Recipes ``betacf``); converges for the
    parameter ranges used by the Student-t CDF.
    """
    _MAXIT, _EPS, _FPMIN = 200, 3e-14, 1e-300
    qab, qap, qam = a + b, a + 1.0, a - 1.0
    c, d = 1.0, 1.0 - qab * x / qap
    if abs(d) < _FPMIN:
        d = _FPMIN
    d = 1.0 / d
    h = d
    for m in range(1, _MAXIT + 1):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1.0 + aa * d
        if abs(d) < _FPMIN:
            d = _FPMIN
        c = 1.0 + aa / c
        if abs(c) < _FPMIN:
            c = _FPMIN
        d = 1.0 / d
        h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1.0 + aa * d
        if abs(d) < _FPMIN:
            d = _FPMIN
        c = 1.0 + aa / c
        if abs(c) < _FPMIN:
            c = _FPMIN
        d = 1.0 / d
        delta = d * c
        h *= delta
        if abs(delta - 1.0) < _EPS:
            break
    return h


def _betai(a: float, b: float, x: float) -> float:
    """Regularized incomplete beta I_x(a, b)."""
    if x <= 0.0:
        return 0.0
    if x >= 1.0:
        return 1.0
    bt = math.exp(
        math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b)
        + a * math.log(x) + b * math.log(1.0 - x)
    )
    # pragma: no mutate — the branch threshold only picks which of two
    # mathematically identical forms evaluates I_x(a,b) (the mirrored call
    # is the exact complement identity); both branches converge to the
    # same value, so perturbing the threshold is an equivalent mutant.
    if x < (a + 1.0) / (a + b + 2.0):  # pragma: no mutate
        return bt * _betacf(a, b, x) / a
    return 1.0 - bt * _betacf(b, a, 1.0 - x) / b


def _t_cdf(t: float, df: float) -> float:
    """CDF of Student's t with ``df`` degrees of freedom."""
    x = df / (df + t * t)
    ib = _betai(df / 2.0, 0.5, x)
    return 1.0 - 0.5 * ib if t >= 0 else 0.5 * ib


def t_critical_975(df: float) -> float:
    """Two-sided 97.5% critical value of Student's t (exact inversion).

    Bisection over the monotone CDF — matches scipy's ``t.ppf(0.975, df)``
    to ~1e-10. Used for honest confidence intervals at small n, where the
    normal 1.96 understates the interval badly (df=4 -> 2.776).
    """
    if not math.isfinite(df) or df <= 0:
        raise MetricNotComputable(f"t_critical_975 requires df > 0, got {df}")
    if df >= 1e6:
        return 1.959963984540054  # normal limit
    lo, hi = 1.0, 100.0
    for _ in range(80):
        mid = (lo + hi) / 2.0
        if _t_cdf(mid, df) < 0.975:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2.0


def welch_ci95(a: list[float], b: list[float]) -> tuple[float, float] | None:
    """95% CI for ``mean(a) - mean(b)`` — Welch's unequal-variance t.

    Uses Welch–Satterthwaite degrees of freedom and the exact t quantile.
    Returns ``None`` when the interval is not honestly computable
    (n < 2 on either side or zero standard error).
    """
    if len(a) < 2 or len(b) < 2:
        return None
    sa = statistics.stdev(a) ** 2 / len(a)
    sb = statistics.stdev(b) ** 2 / len(b)
    se2 = sa + sb
    if se2 <= 0:
        return None
    df_den = sa * sa / (len(a) - 1) + sb * sb / (len(b) - 1)
    # else-branch is unreachable for valid input: df_den <= 0 requires
    # sa == sb == 0, but then se2 == 0 and we already returned None.
    # Mutants on the fallback are equivalent by construction.
    df = se2 * se2 / df_den if df_den > 0 else float(min(len(a), len(b)) - 1)  # pragma: no mutate
    tc = t_critical_975(df)
    delta = statistics.fmean(a) - statistics.fmean(b)
    half = tc * math.sqrt(se2)
    return (round(delta - half, 2), round(delta + half, 2))
