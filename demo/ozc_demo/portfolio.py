"""Ledger replay and multi-currency, multi-account daily valuation.

The ledger is the only source of quantities and cash. Every calendar day the
engine applies that day's transactions (end-of-day convention), then values
each account in the base currency from prices and FX observed *on or before*
that day.

Missing data stays missing:

* a position whose latest price is older than its staleness limit has no
  value, and the account/portfolio NAV for that day is ``None``;
* a cash balance with no admissible FX route has no value either.

A partial NAV is never presented as a whole-portfolio total.

External vs internal flows depend on scope. A deposit or withdrawal is external
for both its account and the consolidated portfolio. A transfer between two
accounts is external for each account but internal (net zero) for the
portfolio - which is why account-level and portfolio-level returns can differ.
"""

from __future__ import annotations

import bisect
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import date, timedelta
from decimal import Decimal

from .data import DataSet, Instrument, Transaction
from .fx import FxTable
from .lots import Disposal, FifoBook

STALENESS_DAYS = {"business": 5, "24x7": 2}


class PriceTable:
    def __init__(self, prices: dict[str, list[tuple[date, Decimal]]]):
        self._dates = {k: [p[0] for p in v] for k, v in prices.items()}
        self._values = {k: [p[1] for p in v] for k, v in prices.items()}

    def close(self, instrument: Instrument, on: date) -> Decimal | None:
        dates = self._dates.get(instrument.instrument_id)
        if not dates:
            return None
        i = bisect.bisect_right(dates, on) - 1
        if i < 0 or (on - dates[i]).days > STALENESS_DAYS[instrument.calendar]:
            return None
        return self._values[instrument.instrument_id][i]


@dataclass
class DayValuation:
    on: date
    nav: Decimal | None  # consolidated, base currency
    account_nav: dict[str, Decimal | None]
    portfolio_flow: Decimal  # external flow into the consolidated portfolio, base ccy
    account_flow: dict[str, Decimal]
    complete: bool
    missing: list[str] = field(default_factory=list)


@dataclass
class Ledger:
    data: DataSet
    fx: FxTable
    base: str = "EUR"
    books: dict[tuple[str, str], FifoBook] = field(default_factory=lambda: defaultdict(FifoBook))
    cash: dict[tuple[str, str], Decimal] = field(default_factory=lambda: defaultdict(Decimal))
    income_base: dict[tuple[str, str], Decimal] = field(default_factory=lambda: defaultdict(Decimal))
    fees_base: Decimal = Decimal(0)
    realized: list[tuple[str, str, Disposal]] = field(default_factory=list)

    def _fx(self, ccy: str, on: date) -> Decimal:
        rate = self.fx.rate(ccy, self.base, on)
        if rate is None:
            raise ValueError(f"no FX route {ccy}->{self.base} on {on}")
        return rate

    def apply(self, tx: Transaction) -> tuple[Decimal, dict[str, Decimal]]:
        """Apply one transaction; return (portfolio external flow, account flows) in base ccy."""
        acct, ccy, on = tx.account, tx.currency, tx.on
        flows: dict[str, Decimal] = {}
        portfolio_flow = Decimal(0)
        if tx.type in ("DEPOSIT", "WITHDRAWAL"):
            signed = tx.amount if tx.type == "DEPOSIT" else -tx.amount
            self.cash[(acct, ccy)] += signed
            portfolio_flow = signed * self._fx(ccy, on)
            flows[acct] = portfolio_flow
        elif tx.type == "TRANSFER":
            self.cash[(acct, ccy)] -= tx.amount
            self.cash[(tx.counter_account, ccy)] += tx.amount
            value = tx.amount * self._fx(ccy, on)
            flows[acct] = -value
            flows[tx.counter_account] = value
        elif tx.type == "FX":
            self.cash[(acct, ccy)] -= tx.amount
            self.cash[(acct, tx.counter_currency)] += tx.counter_amount
        elif tx.type == "BUY":
            self.books[(acct, tx.instrument)].buy(on, tx.quantity, tx.price, tx.fee, self._fx(ccy, on))
            self.cash[(acct, ccy)] -= tx.quantity * tx.price + tx.fee
        elif tx.type == "SELL":
            disposal = self.books[(acct, tx.instrument)].sell(on, tx.quantity, tx.price, tx.fee, self._fx(ccy, on))
            self.realized.append((acct, tx.instrument, disposal))
            self.cash[(acct, ccy)] += tx.quantity * tx.price - tx.fee
        elif tx.type == "DIVIDEND":
            self.cash[(acct, ccy)] += tx.amount
            self.income_base[(acct, tx.instrument)] += tx.amount * self._fx(ccy, on)
        elif tx.type == "FEE":
            self.cash[(acct, ccy)] -= tx.amount
            self.fees_base += tx.amount * self._fx(ccy, on)
        else:
            raise ValueError(f"unsupported transaction type {tx.type!r}")
        return portfolio_flow, flows

    def value(self, prices: PriceTable, on: date) -> tuple[dict[str, Decimal | None], list[str]]:
        totals: dict[str, Decimal | None] = {a: Decimal(0) for a in self.data.accounts}
        missing: list[str] = []
        for (acct, inst_id), book in self.books.items():
            if book.quantity == 0:
                continue
            inst = self.data.instruments[inst_id]
            close = prices.close(inst, on)
            value = None if close is None else self.fx.convert(book.quantity * close, inst.currency, self.base, on)
            if value is None:
                missing.append(f"{acct}:{inst_id}")
                totals[acct] = None
            elif totals[acct] is not None:
                totals[acct] += value
        for (acct, ccy), balance in self.cash.items():
            if balance == 0:
                continue
            value = self.fx.convert(balance, ccy, self.base, on)
            if value is None:
                missing.append(f"{acct}:cash:{ccy}")
                totals[acct] = None
            elif totals[acct] is not None:
                totals[acct] += value
        return totals, missing


def run(data: DataSet, start: date | None = None, end: date | None = None, base: str = "EUR"):
    """Replay the ledger day by day. Returns (ledger, list[DayValuation])."""
    fx = FxTable(data.fx)
    prices = PriceTable(data.prices)
    ledger = Ledger(data, fx, base)
    by_day: dict[date, list[Transaction]] = defaultdict(list)
    for tx in data.transactions:
        by_day[tx.on].append(tx)
    day = start or data.transactions[0].on
    last = end or max(max(p[-1][0] for p in data.prices.values()), data.transactions[-1].on)
    out: list[DayValuation] = []
    while day <= last:
        portfolio_flow = Decimal(0)
        account_flow: dict[str, Decimal] = defaultdict(Decimal)
        for tx in by_day.get(day, ()):
            pf, af = ledger.apply(tx)
            portfolio_flow += pf
            for k, v in af.items():
                account_flow[k] += v
        totals, missing = ledger.value(prices, day)
        complete = not missing
        nav = sum(totals.values(), Decimal(0)) if complete else None
        out.append(DayValuation(day, nav, totals, portfolio_flow, dict(account_flow), complete, missing))
        day += timedelta(days=1)
    return ledger, out
