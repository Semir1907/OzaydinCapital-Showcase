"""Point-in-time FX resolution with triangulation.

Convention: ``amount_in_quote = amount_in_base * rate``.

Every stored pair is usable in both directions (the inverse is exact, not an
estimate). A conversion searches the routes available on the valuation date -
direct, or chained through another currency - and picks the route whose
*oldest* leg is the freshest, then the route with fewer legs. Only rates
observed on or before the valuation date are used, and a leg older than
``max_age_days`` is rejected. When no admissible route exists the result is
``None``: a missing rate is never treated as 1 or as 0.
"""

from __future__ import annotations

import bisect
from datetime import date
from decimal import Decimal
from typing import Iterable


class FxTable:
    def __init__(self, rows: Iterable[tuple[date, str, str, Decimal]], max_age_days: int = 7, max_legs: int = 3):
        self.max_age_days = max_age_days
        self.max_legs = max_legs
        series: dict[tuple[str, str], list[tuple[date, Decimal]]] = {}
        for on, base, quote, rate in rows:
            if rate <= 0:
                raise ValueError(f"non-positive FX rate {base}/{quote} on {on}")
            series.setdefault((base, quote), []).append((on, rate))
        self._dates: dict[tuple[str, str], list[date]] = {}
        self._rates: dict[tuple[str, str], list[Decimal]] = {}
        self._neighbours: dict[str, set[str]] = {}
        for pair, points in series.items():
            points.sort()
            self._dates[pair] = [p[0] for p in points]
            self._rates[pair] = [p[1] for p in points]
            base, quote = pair
            self._neighbours.setdefault(base, set()).add(quote)
            self._neighbours.setdefault(quote, set()).add(base)

    def _leg(self, base: str, quote: str, on: date) -> tuple[Decimal, date] | None:
        """Rate for one directed leg on ``on`` and the observation date used."""
        for pair, invert in (((base, quote), False), ((quote, base), True)):
            dates = self._dates.get(pair)
            if not dates:
                continue
            i = bisect.bisect_right(dates, on) - 1
            if i < 0:
                continue
            observed = dates[i]
            if (on - observed).days > self.max_age_days:
                continue
            rate = self._rates[pair][i]
            return (Decimal(1) / rate if invert else rate), observed
        return None

    def _paths(self, start: str, end: str) -> list[list[str]]:
        paths: list[list[str]] = []

        def walk(node: str, path: list[str]) -> None:
            if len(path) - 1 > self.max_legs:
                return
            if node == end:
                paths.append(list(path))
                return
            for nxt in sorted(self._neighbours.get(node, ())):
                if nxt not in path:
                    path.append(nxt)
                    walk(nxt, path)
                    path.pop()

        walk(start, [start])
        return paths

    def rate(self, base: str, quote: str, on: date) -> Decimal | None:
        if base == quote:
            return Decimal(1)
        best: tuple[tuple[date, int], Decimal] | None = None
        for path in self._paths(base, quote):
            product = Decimal(1)
            oldest: date | None = None
            for a, b in zip(path, path[1:]):
                leg = self._leg(a, b, on)
                if leg is None:
                    break
                product *= leg[0]
                oldest = leg[1] if oldest is None else min(oldest, leg[1])
            else:
                # Rank: freshest oldest leg first, then fewer legs.
                key = (oldest, -(len(path) - 1))
                if best is None or key > best[0]:
                    best = (key, product)
        return None if best is None else best[1]

    def convert(self, amount: Decimal | None, base: str, quote: str, on: date) -> Decimal | None:
        if amount is None:
            return None
        rate = self.rate(base, quote, on)
        return None if rate is None else amount * rate
