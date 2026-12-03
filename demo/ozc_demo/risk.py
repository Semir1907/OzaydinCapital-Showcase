"""Realized risk, risk-adjusted and benchmark-relative statistics.

All inputs are aligned daily (calendar-day) simple returns. Annualization uses
sqrt(365) for dispersion and 365 for arithmetic means.

* Volatility: sample standard deviation (n - 1) x sqrt(365).
* Drawdown: on the wealth index W_t = prod(1 + r), peak = running maximum
  including the starting value of 1. Max drawdown is a non-positive fraction.
* Sharpe (ex-post): mean(r - rf) / sd(r - rf) x sqrt(365).
* Sortino: MAR = rf per day; downside deviation
  DD = sqrt(sum(min(r - MAR, 0)^2) / n) over *all* n days;
  Sortino = mean(r - MAR) / DD x sqrt(365).
* Beta / alpha: OLS of portfolio on benchmark daily returns; alpha is the
  annualized intercept (365 x daily intercept), not Jensen's alpha.
* Tracking error: sd(r_p - r_b) x sqrt(365); information ratio:
  mean(r_p - r_b) / sd(r_p - r_b) x sqrt(365).
* Historical VaR / expected shortfall (1-day, demo-only extension): the loss
  quantile of the empirical return distribution and the mean loss beyond it.

Undefined statistics (zero variance, too few observations) return ``None``
rather than an infinite or "perfect" value.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import date
from typing import Sequence

ANNUAL = 365.0
MIN_OBSERVATIONS = 30


def mean(xs: Sequence[float]) -> float:
    return sum(xs) / len(xs)


def sample_sd(xs: Sequence[float]) -> float | None:
    if len(xs) < 2:
        return None
    m = mean(xs)
    return math.sqrt(sum((x - m) ** 2 for x in xs) / (len(xs) - 1))


def annualized_volatility(returns: Sequence[float]) -> float | None:
    if len(returns) < MIN_OBSERVATIONS:
        return None
    sd = sample_sd(returns)
    return None if sd is None else sd * math.sqrt(ANNUAL)


def wealth_index(returns: Sequence[float]) -> list[float]:
    w, out = 1.0, []
    for r in returns:
        w *= 1.0 + r
        out.append(w)
    return out


@dataclass(frozen=True)
class Drawdown:
    max_drawdown: float  # <= 0
    peak: date | None
    trough: date | None
    recovered: date | None  # None = not recovered by window end
    current_drawdown: float


def drawdown_series(dates: Sequence[date], returns: Sequence[float]) -> list[tuple[date, float]]:
    peak, out = 1.0, []
    for on, w in zip(dates, wealth_index(returns)):
        peak = max(peak, w)
        out.append((on, w / peak - 1.0))
    return out


def max_drawdown(dates: Sequence[date], returns: Sequence[float], start: date | None = None) -> Drawdown:
    wealth = wealth_index(returns)
    peak_value, peak_date = 1.0, start
    worst, worst_peak, worst_trough, worst_level = 0.0, None, None, 1.0
    for on, w in zip(dates, wealth):
        if w > peak_value:
            peak_value, peak_date = w, on
        dd = w / peak_value - 1.0
        if dd < worst:
            worst, worst_peak, worst_trough, worst_level = dd, peak_date, on, peak_value
    recovered = None
    if worst_trough is not None:
        for on, w in zip(dates, wealth):
            if on > worst_trough and w >= worst_level:
                recovered = on
                break
    current = wealth[-1] / max([1.0] + wealth) - 1.0 if wealth else 0.0
    return Drawdown(worst, worst_peak, worst_trough, recovered, current)


def sharpe_ratio(returns: Sequence[float], rf: Sequence[float]) -> float | None:
    excess = [r - f for r, f in zip(returns, rf)]
    if len(excess) < MIN_OBSERVATIONS:
        return None
    sd = sample_sd(excess)
    if not sd:
        return None
    return mean(excess) / sd * math.sqrt(ANNUAL)


def downside_deviation(returns: Sequence[float], mar: Sequence[float]) -> float:
    """Daily downside deviation over all observations."""
    shortfalls = [min(r - m, 0.0) ** 2 for r, m in zip(returns, mar)]
    return math.sqrt(sum(shortfalls) / len(shortfalls))


def sortino_ratio(returns: Sequence[float], rf: Sequence[float]) -> float | None:
    if len(returns) < MIN_OBSERVATIONS:
        return None
    dd = downside_deviation(returns, rf)
    if dd == 0:
        return None
    excess = [r - f for r, f in zip(returns, rf)]
    return mean(excess) / dd * math.sqrt(ANNUAL)


@dataclass(frozen=True)
class Relative:
    beta: float | None
    alpha_annual: float | None
    correlation: float | None
    tracking_error: float | None
    information_ratio: float | None


def relative_statistics(portfolio: Sequence[float], benchmark: Sequence[float]) -> Relative:
    if len(portfolio) != len(benchmark):
        raise ValueError("series must be aligned day by day")
    if len(portfolio) < MIN_OBSERVATIONS:
        return Relative(None, None, None, None, None)
    mx, my = mean(benchmark), mean(portfolio)
    sxx = sum((x - mx) ** 2 for x in benchmark)
    syy = sum((y - my) ** 2 for y in portfolio)
    sxy = sum((x - mx) * (y - my) for x, y in zip(benchmark, portfolio))
    beta = sxy / sxx if sxx else None
    alpha = (my - beta * mx) * ANNUAL if beta is not None else None
    corr = sxy / math.sqrt(sxx * syy) if sxx and syy else None
    active = [p - b for p, b in zip(portfolio, benchmark)]
    sd_active = sample_sd(active)
    te = sd_active * math.sqrt(ANNUAL) if sd_active is not None else None
    ir = mean(active) / sd_active * math.sqrt(ANNUAL) if sd_active else None
    return Relative(beta, alpha, corr, te, ir)


def historical_var_es(returns: Sequence[float], confidence: float = 0.95) -> tuple[float, float] | None:
    """1-day historical VaR and expected shortfall as positive loss fractions."""
    if len(returns) < MIN_OBSERVATIONS:
        return None
    losses = sorted(-r for r in returns)
    # Lower empirical quantile: the smallest loss L with P(loss <= L) >= confidence.
    index = max(0, math.ceil(confidence * len(losses)) - 1)
    var = losses[index]
    tail = [x for x in losses if x >= var]
    return var, mean(tail)


def rolling_volatility(dates: Sequence[date], returns: Sequence[float], window: int = 30) -> list[tuple[date, float]]:
    out = []
    for i in range(window, len(returns) + 1):
        sd = sample_sd(returns[i - window : i])
        out.append((dates[i - 1], sd * math.sqrt(ANNUAL)))
    return out
