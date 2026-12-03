"""Asset allocation, exposure and concentration.

Every weight names its denominator:

* ``nav_total`` - valued holdings plus cash (the "share of NAV" view);
* ``invested_assets`` - valued holdings only (the concentration view, so a
  large cash balance does not make the portfolio look diversified).

Concentration uses the Herfindahl-Hirschman index ``HHI = sum(w_i^2)`` over
instrument weights and its reciprocal, the *effective number of holdings*
``N_eff = 1 / HHI`` (equal to N for an equally weighted portfolio).
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from typing import Iterable


@dataclass(frozen=True)
class Holding:
    key: str
    value: float
    asset_class: str
    currency: str
    region: str
    account: str
    is_cash: bool = False


def weights(holdings: Iterable[Holding], dimension: str, denominator: str = "nav_total") -> dict[str, float]:
    rows = [h for h in holdings if denominator == "nav_total" or not h.is_cash]
    total = sum(h.value for h in rows)
    if total <= 0:
        raise ValueError("denominator must be positive")
    buckets: dict[str, float] = defaultdict(float)
    for h in rows:
        buckets[getattr(h, dimension)] += h.value
    return dict(sorted(((k, v / total) for k, v in buckets.items()), key=lambda kv: -kv[1]))


@dataclass(frozen=True)
class Concentration:
    hhi: float
    effective_holdings: float
    largest: float
    top5: float
    holdings: int


def concentration(holdings: Iterable[Holding]) -> Concentration:
    invested = [h for h in holdings if not h.is_cash]
    by_key: dict[str, float] = defaultdict(float)
    for h in invested:
        by_key[h.key] += h.value
    total = sum(by_key.values())
    w = sorted((v / total for v in by_key.values()), reverse=True)
    hhi = sum(x * x for x in w)
    return Concentration(hhi, 1.0 / hhi, w[0], sum(w[:5]), len(w))
