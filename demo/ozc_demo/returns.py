"""Return measures: time-weighted, money-weighted and Modified Dietz.

Conventions:

* **Cadence** - calendar days, 365 periods per year. A portfolio that holds
  24/7 digital assets next to exchange-traded funds has a value every day.
* **Flow timing** - external flows are booked at the *end* of the day:
  ``r_t = (V_t - F_t) / V_{t-1} - 1``. A deposit therefore changes NAV but not
  the return.
* **Annualization** - ACT/365F: ``(1 + R) ** (365 / days) - 1``. Periods
  shorter than a year are reported but should not be headlined as annual rates.
* **Missing data** - a day whose NAV is unknown produces no return (``None``),
  and a window containing such a day is not computed. Gaps are never filled
  with zero.
"""

from __future__ import annotations

from datetime import date
from typing import Iterable, Sequence

DAYS_PER_YEAR = 365.0


def daily_returns(points: Sequence[tuple[date, float | None, float]]) -> list[tuple[date, float | None]]:
    """``points`` are (date, NAV, external flow on that date). First point has no return."""
    out: list[tuple[date, float | None]] = []
    for (_, prev_nav, _), (on, nav, flow) in zip(points, points[1:]):
        if prev_nav is None or nav is None or prev_nav <= 0:
            out.append((on, None))
        else:
            out.append((on, (nav - flow) / prev_nav - 1.0))
    return out


def chain_link(returns: Iterable[float | None]) -> float | None:
    """Geometric linking ``prod(1 + r) - 1``; ``None`` if any period is unknown."""
    growth = 1.0
    for r in returns:
        if r is None:
            return None
        growth *= 1.0 + r
    return growth - 1.0


def annualize(total_return: float, days: int) -> float:
    if days <= 0:
        raise ValueError("days must be positive")
    return (1.0 + total_return) ** (DAYS_PER_YEAR / days) - 1.0


def xirr(cashflows: Sequence[tuple[date, float]], low: float = -0.99, high: float = 10.0, tol: float = 1e-12) -> float | None:
    """Annualized money-weighted return (ACT/365F) by bisection.

    Investor sign convention: money paid *into* the portfolio is negative,
    money received (withdrawals, terminal value) is positive. Returns ``None``
    when NPV does not change sign over the bracket.
    """
    if len(cashflows) < 2:
        return None
    t0 = cashflows[0][0]

    def npv(rate: float) -> float:
        return sum(cf / (1.0 + rate) ** ((on - t0).days / DAYS_PER_YEAR) for on, cf in cashflows)

    f_low, f_high = npv(low), npv(high)
    if f_low * f_high > 0:
        return None
    for _ in range(300):
        mid = (low + high) / 2.0
        f_mid = npv(mid)
        if abs(f_mid) < tol or (high - low) / 2.0 < tol:
            return mid
        if f_low * f_mid < 0:
            high, f_high = mid, f_mid
        else:
            low, f_low = mid, f_mid
    return (low + high) / 2.0


def modified_dietz(start_value: float, end_value: float, flows: Sequence[tuple[date, float]], start: date, end: date) -> float:
    """Modified Dietz period return with day-weighted flows (flows at end of day)."""
    total_days = (end - start).days
    if total_days <= 0:
        raise ValueError("end must follow start")
    net = sum(f for _, f in flows)
    weighted = sum(f * (end - on).days / total_days for on, f in flows)
    denominator = start_value + weighted
    if denominator <= 0:
        raise ValueError("non-positive average capital")
    return (end_value - start_value - net) / denominator
