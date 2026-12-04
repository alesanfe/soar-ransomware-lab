"""Experimental statistics — pure domain logic for KPI analysis (ÉPICA 5 / EXP).

No I/O, no framework dependencies: everything here is deterministic given a
seed, so the analysis is reproducible bit-for-bit.

Provides:
- :func:`full_distribution` — complete descriptive statistics of a sample
  (moments, quantiles, IQR fences, histogram, coefficient of variation).
- :func:`bootstrap_ci` — percentile bootstrap confidence interval for an
  arbitrary statistic of a sample (default: the mean).
- :func:`improvement_vs_baseline` — relative improvement of an automated
  measurement against a fixed manual baseline, with a bootstrap CI obtained
  by monotone transformation of the mean's CI.
"""

from __future__ import annotations

import math
import random
import statistics
from collections.abc import Callable, Sequence
from typing import Any

from soar_lab.domain.statistics import percentile as _canonical_percentile

MAX_VALID_SECONDS = 3600.0  # same sanity bound as StatisticalCalculator

StatisticFn = Callable[[list[float]], float]


def clean_values(values: Sequence[float | int | None]) -> list[float]:
    """Return finite, strictly-positive, sub-hour values as floats."""
    out: list[float] = []
    for v in values:
        try:
            f = float(v)  # type: ignore[arg-type]
        except (TypeError, ValueError):
            continue
        if math.isfinite(f) and 0 < f < MAX_VALID_SECONDS:
            out.append(f)
    return out


def _skewness(values: list[float], mean: float, std: float) -> float | None:
    """Fisher-Pearson skewness (g1). None when undefined."""
    n = len(values)
    if n < 3 or std == 0:
        return None
    m3 = sum((v - mean) ** 3 for v in values) / n
    return (m3 / std**3) * math.sqrt(n * (n - 1)) / (n - 2) if n > 2 else None


def _kurtosis(values: list[float], mean: float, std: float) -> float | None:
    """Excess kurtosis (g2). None when undefined."""
    n = len(values)
    if n < 4 or std == 0:
        return None
    m4 = sum((v - mean) ** 4 for v in values) / n
    g2 = m4 / std**4 - 3.0
    # small-sample correction (excess kurtosis estimator)
    return ((n - 1) / ((n - 2) * (n - 3))) * ((n + 1) * g2 + 6) if n > 3 else None


def _histogram(values: list[float], bin_count: int) -> dict[str, Any]:
    """Equal-width histogram over [min, max]; deterministic bin count."""
    lo, hi = min(values), max(values)
    if lo == hi:
        return {"bin_count": 1, "edges": [lo, hi], "counts": [len(values)]}
    width = (hi - lo) / bin_count
    counts = [0] * bin_count
    for v in values:
        idx = min(int((v - lo) / width), bin_count - 1)
        counts[idx] += 1
    edges = [round(lo + i * width, 6) for i in range(bin_count + 1)]
    return {"bin_count": bin_count, "edges": edges, "counts": counts}


def _default_bin_count(n: int) -> int:
    """sqrt(n) rule, clamped to [5, 40] — deterministic and stable."""
    return max(5, min(40, int(round(math.sqrt(n)))))


def full_distribution(values: Sequence[float]) -> dict[str, Any]:
    """Complete descriptive statistics for a numeric sample.

    Returns an empty-shaped dict (all statistics zero/None) for empty input,
    mirroring ``StatisticalCalculator.calculate_statistical_metrics``.
    """
    data = clean_values(values)
    n = len(data)
    if n == 0:
        return {
            "n": 0,
            "mean": None,
            "std": None,
            "sem": None,
            "min": None,
            "p25": None,
            "median": None,
            "p75": None,
            "iqr": None,
            "p90": None,
            "p95": None,
            "p99": None,
            "max": None,
            "cv": None,
            "skewness": None,
            "kurtosis": None,
            "outliers_tukey": 0,
            "histogram": None,
        }

    mean = statistics.fmean(data)
    std = statistics.stdev(data) if n > 1 else 0.0
    q1 = _canonical_percentile(data, 25)
    median = statistics.median(data)
    q3 = _canonical_percentile(data, 75)
    iqr = q3 - q1
    lo_fence = q1 - 1.5 * iqr
    hi_fence = q3 + 1.5 * iqr
    outliers = sum(1 for v in data if v < lo_fence or v > hi_fence)

    return {
        "n": n,
        "mean": round(mean, 4),
        "std": round(std, 4),
        "sem": round(std / math.sqrt(n), 4) if n else None,
        "min": round(min(data), 4),
        "p25": round(q1, 4),
        "median": round(median, 4),
        "p75": round(q3, 4),
        "iqr": round(iqr, 4),
        "p90": round(_canonical_percentile(data, 90), 4),
        "p95": round(_canonical_percentile(data, 95), 4),
        "p99": round(_canonical_percentile(data, 99), 4),
        "max": round(max(data), 4),
        "cv": round(std / mean, 4) if mean else None,
        "skewness": (
            round(_skewness(data, mean, std), 4) if _skewness(data, mean, std) is not None else None
        ),
        "kurtosis": (
            round(_kurtosis(data, mean, std), 4)
            if _kurtosis(data, mean, std) is not None
            else None
        ),
        "outliers_tukey": outliers,
        "histogram": _histogram(data, _default_bin_count(n)),
    }


def _percentile(sorted_boot: list[float], q: float) -> float:
    """Linear-interpolation percentile on an already-sorted list."""
    if not sorted_boot:
        return float("nan")
    if len(sorted_boot) == 1:
        return sorted_boot[0]
    pos = (len(sorted_boot) - 1) * q / 100.0
    lo = int(pos)
    hi = min(lo + 1, len(sorted_boot) - 1)
    frac = pos - lo
    return sorted_boot[lo] * (1 - frac) + sorted_boot[hi] * frac


def bootstrap_statistic(
    values: Sequence[float],
    statistic: StatisticFn,
    n_boot: int = 10000,
    alpha: float = 0.05,
    seed: int = 20261201,
) -> dict[str, Any]:
    """Percentile bootstrap CI for ``statistic(sample)``.

    Deterministic for a fixed ``seed``: resamples are drawn with
    ``random.Random(seed)`` so results reproduce bit-for-bit.
    """
    data = clean_values(values)
    n = len(data)
    if n == 0:
        return {
            "estimate": None,
            "ci_low": None,
            "ci_high": None,
            "level": round(1 - alpha, 4),
            "n_boot": n_boot,
            "seed": seed,
            "method": "percentile",
        }
    estimate = statistic(data)
    if n == 1 or n_boot <= 0:
        return {
            "estimate": round(estimate, 4),
            "ci_low": round(estimate, 4),
            "ci_high": round(estimate, 4),
            "level": round(1 - alpha, 4),
            "n_boot": n_boot,
            "seed": seed,
            "method": "percentile",
        }

    rng = random.Random(seed)
    boot: list[float] = []
    for _ in range(n_boot):
        sample = [data[rng.randrange(n)] for _ in range(n)]
        try:
            boot.append(statistic(sample))
        except (statistics.StatisticsError, ZeroDivisionError, ValueError):
            continue
    boot.sort()
    if not boot:
        return {
            "estimate": round(estimate, 4),
            "ci_low": None,
            "ci_high": None,
            "level": round(1 - alpha, 4),
            "n_boot": n_boot,
            "seed": seed,
            "method": "percentile",
        }
    tail = 100.0 * alpha / 2.0
    return {
        "estimate": round(estimate, 4),
        "ci_low": round(_percentile(boot, tail), 4),
        "ci_high": round(_percentile(boot, 100.0 - tail), 4),
        "level": round(1 - alpha, 4),
        "n_boot": n_boot,
        "seed": seed,
        "method": "percentile",
    }


def bootstrap_ci(
    values: Sequence[float],
    statistic: str = "mean",
    n_boot: int = 10000,
    alpha: float = 0.05,
    seed: int = 20261201,
) -> dict[str, Any]:
    """Convenience wrapper: bootstrap CI for 'mean', 'median' or 'pXX'."""
    if statistic == "mean":
        fn: StatisticFn = statistics.fmean
    elif statistic == "median":
        fn = statistics.median
    elif statistic.startswith("p") and statistic[1:].isdigit():
        q = float(statistic[1:])
        fn = lambda s: _canonical_percentile(s, q)  # noqa: E731
    else:
        raise ValueError(f"unknown statistic: {statistic!r}")
    return bootstrap_statistic(clean_values(values), fn, n_boot, alpha, seed)


def improvement_vs_baseline(
    auto_values: Sequence[float],
    baseline_seconds: float,
    n_boot: int = 10000,
    alpha: float = 0.05,
    seed: int = 20261201,
) -> dict[str, Any]:
    """Relative improvement of automated MTTR vs a fixed manual baseline.

    ``improvement = (baseline - mean_auto) / baseline`` — the fraction of
    manual response time saved.  The CI is the monotone image of the mean's
    bootstrap CI (baseline is constant, so the transform preserves coverage).
    """
    data = clean_values(auto_values)
    if not data or baseline_seconds <= 0:
        return {
            "baseline_seconds": baseline_seconds,
            "auto_mean": None,
            "improvement": None,
            "improvement_ci_low": None,
            "improvement_ci_high": None,
            "speedup_x": None,
            "n": len(data),
        }
    mean_ci = bootstrap_ci(data, "mean", n_boot=n_boot, alpha=alpha, seed=seed)
    auto_mean = mean_ci["estimate"]
    if auto_mean is None:
        return {
            "baseline_seconds": baseline_seconds,
            "auto_mean": None,
            "improvement": None,
            "improvement_ci_low": None,
            "improvement_ci_high": None,
            "speedup_x": None,
            "n": len(data),
        }
    improvement = (baseline_seconds - auto_mean) / baseline_seconds
    # ci_low of mean -> worst-case improvement; ci_high -> best-case
    low = (
        (baseline_seconds - mean_ci["ci_high"]) / baseline_seconds
        if mean_ci["ci_high"] is not None
        else None
    )
    high = (
        (baseline_seconds - mean_ci["ci_low"]) / baseline_seconds
        if mean_ci["ci_low"] is not None
        else None
    )
    speedup = baseline_seconds / auto_mean if auto_mean > 0 else None
    return {
        "baseline_seconds": baseline_seconds,
        "auto_mean": auto_mean,
        "improvement": round(improvement, 4),
        "improvement_ci_low": round(low, 4) if low is not None else None,
        "improvement_ci_high": round(high, 4) if high is not None else None,
        "speedup_x": round(speedup, 2) if speedup is not None else None,
        "n": len(data),
    }
