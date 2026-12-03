"""Deterministic generator for the synthetic demo data set.

Everything produced here is fictitious: instrument names, prices, exchange
rates, benchmark levels, interest rates, accounts and transactions. Prices
follow a seeded correlated random walk (one equity factor, one rates factor),
so the series look like markets without describing any real one.

    python -m ozc_demo.synthetic --out ../demo-data
"""

from __future__ import annotations

import argparse
import csv
import math
import random
from datetime import date, timedelta
from decimal import ROUND_DOWN, Decimal
from pathlib import Path

SEED = 20250101
START, END = date(2025, 1, 2), date(2025, 12, 31)
HOLIDAYS = {date(2025, 1, 1), date(2025, 4, 18), date(2025, 4, 21), date(2025, 12, 25), date(2025, 12, 26)}

# id, name, asset class, currency, region, calendar, start price, drift, vol, equity beta, rates beta, decimals
INSTRUMENTS = [
    ("SYN-GEQ", "Synthetic Global Equity ETF", "Equity", "USD", "Global", "business", 100.0, 0.10, 0.15, 0.90, 0.00, 4),
    ("SYN-EUEQ", "Synthetic Europe Equity ETF", "Equity", "EUR", "Europe", "business", 50.0, 0.07, 0.16, 0.85, 0.00, 4),
    ("SYN-TECH", "Synthetic Technology Holding", "Equity", "USD", "North America", "business", 180.0, 0.16, 0.30, 0.70, 0.00, 4),
    ("SYN-GBND", "Synthetic EUR Government Bond ETF", "Fixed Income", "EUR", "Europe", "business", 110.0, 0.025, 0.05, -0.10, 0.95, 4),
    ("SYN-GOLD", "Synthetic Gold ETC", "Commodity", "USD", "Global", "business", 200.0, 0.08, 0.14, 0.05, 0.20, 4),
    ("SYN-TRMM", "Synthetic TRY Money Market Fund", "Money Market", "TRY", "Turkiye", "business", 1.0, 0.40, 0.01, 0.00, 0.00, 6),
    ("SYN-DIGI", "Synthetic Digital Asset", "Digital Asset", "USD", "Global", "24x7", 40000.0, 0.30, 0.55, 0.30, 0.00, 2),
]
ACCOUNTS = [("ACC-1", "Multi-asset brokerage account"), ("ACC-2", "Digital asset account")]


def is_business(d: date) -> bool:
    return d.weekday() < 5 and d not in HOLIDAYS


def days(start: date, end: date):
    d = start
    while d <= end:
        yield d
        d += timedelta(days=1)


def _q(x: float, places: int) -> Decimal:
    return Decimal(str(round(x, places)))


def generate_market(rng: random.Random):
    prices: dict[str, list[tuple[date, Decimal]]] = {i[0]: [] for i in INSTRUMENTS}
    level = {i[0]: i[6] for i in INSTRUMENTS}
    fx_rows: list[tuple[date, str, str, Decimal]] = []
    eurusd, usdtry = 1.04, 35.4
    bench_rows: list[tuple[date, str, Decimal]] = []
    eq_idx, bond_idx = 1000.0, 100.0
    rf_rows: list[tuple[date, Decimal]] = []
    first = True
    for d in days(START, END):
        business = is_business(d)
        m = rng.gauss(0, 1) if business else 0.0
        b = rng.gauss(0, 1) if business else 0.0
        for inst_id, _n, _a, _c, _r, cal, _p, mu, vol, beta_m, beta_b, places in INSTRUMENTS:
            trades = cal == "24x7" or business
            if not trades:
                continue
            if not first:
                periods = 365.0 if cal == "24x7" else 252.0
                shock = beta_m * m + beta_b * b
                idio = math.sqrt(max(0.0, 1.0 - beta_m**2 - beta_b**2)) * rng.gauss(0, 1)
                level[inst_id] *= math.exp((mu - 0.5 * vol**2) / periods + vol * (shock + idio) / math.sqrt(periods))
            prices[inst_id].append((d, _q(level[inst_id], places)))
        if business:
            if not first:
                eurusd *= math.exp(0.07 * (-0.2 * m + 0.98 * rng.gauss(0, 1)) / math.sqrt(252))
                usdtry *= math.exp(0.26 / 252 + 0.06 * rng.gauss(0, 1) / math.sqrt(252))
                eq_idx *= math.exp((0.08 - 0.5 * 0.13**2) / 252 + 0.13 * (0.97 * m + 0.243 * rng.gauss(0, 1)) / math.sqrt(252))
                bond_idx *= math.exp((0.02 - 0.5 * 0.045**2) / 252 + 0.045 * (0.97 * b + 0.243 * rng.gauss(0, 1)) / math.sqrt(252))
            fx_rows.append((d, "EUR", "USD", _q(eurusd, 6)))
            fx_rows.append((d, "USD", "TRY", _q(usdtry, 6)))
            bench_rows.append((d, "SYN-GLOBAL-EQ-EUR", _q(eq_idx, 4)))
            bench_rows.append((d, "SYN-EUR-AGG-BOND", _q(bond_idx, 4)))
            t = (d - START).days / 365.0
            rf_rows.append((d, _q(0.029 - 0.009 * t + 0.0003 * math.sin(12 * t), 5)))
            first = False
    return prices, fx_rows, bench_rows, rf_rows


class _Book:
    """Tiny helper that keeps the generated ledger internally consistent."""

    def __init__(self, prices, fx_rows):
        self.px = {k: dict(v) for k, v in prices.items()}
        self.fx = {(d, b, q): r for d, b, q, r in fx_rows}
        self.rows: list[dict] = []
        self.cash: dict[tuple[str, str], Decimal] = {}
        self.qty: dict[tuple[str, str], Decimal] = {}

    def rate(self, d: date, base: str, quote: str) -> Decimal:
        eurusd, usdtry = self.fx[(d, "EUR", "USD")], self.fx[(d, "USD", "TRY")]
        table = {("EUR", "USD"): eurusd, ("USD", "TRY"): usdtry, ("EUR", "TRY"): eurusd * usdtry}
        return table[(base, quote)]

    def _add(self, d, acct, typ, ccy, **kw):
        row = {"date": d.isoformat(), "account_id": acct, "type": typ, "currency": ccy}
        row.update({k: (str(v) if v is not None else "") for k, v in kw.items()})
        self.rows.append(row)

    def _cash(self, acct, ccy, delta):
        key = (acct, ccy)
        self.cash[key] = self.cash.get(key, Decimal(0)) + delta
        if self.cash[key] < 0:
            raise AssertionError(f"negative cash {key} on generated ledger")

    def deposit(self, d, acct, amount, ccy="EUR"):
        self._cash(acct, ccy, Decimal(amount))
        self._add(d, acct, "DEPOSIT", ccy, amount=Decimal(amount), note="External deposit")

    def withdraw(self, d, acct, amount, ccy="EUR"):
        self._cash(acct, ccy, -Decimal(amount))
        self._add(d, acct, "WITHDRAWAL", ccy, amount=Decimal(amount), note="External withdrawal")

    def transfer(self, d, src, dst, amount, ccy="EUR"):
        self._cash(src, ccy, -Decimal(amount))
        self._cash(dst, ccy, Decimal(amount))
        self._add(d, src, "TRANSFER", ccy, amount=Decimal(amount), counter_account=dst, note="Internal transfer")

    def convert(self, d, acct, amount, ccy, to):
        got = (Decimal(amount) * self.rate(d, ccy, to)).quantize(Decimal("0.01"), ROUND_DOWN)
        self._cash(acct, ccy, -Decimal(amount))
        self._cash(acct, to, got)
        self._add(d, acct, "FX", ccy, amount=Decimal(amount), counter_currency=to, counter_amount=got, note="Currency conversion")

    def buy(self, d, acct, inst, budget, ccy, fee, qty_places=0):
        price = self.px[inst][d]
        step = Decimal(1).scaleb(-qty_places)
        qty = (Decimal(budget) / price).quantize(step, ROUND_DOWN)
        self._cash(acct, ccy, -(qty * price + Decimal(fee)))
        self.qty[(acct, inst)] = self.qty.get((acct, inst), Decimal(0)) + qty
        self._add(d, acct, "BUY", ccy, instrument_id=inst, quantity=qty, price=price, fee=Decimal(fee), note="Market buy")
        return qty

    def sell(self, d, acct, inst, qty, ccy, fee):
        price = self.px[inst][d]
        qty = Decimal(qty)
        if qty > self.qty[(acct, inst)]:
            raise AssertionError("generated sell exceeds holding")
        self.qty[(acct, inst)] -= qty
        self._cash(acct, ccy, qty * price - Decimal(fee))
        self._add(d, acct, "SELL", ccy, instrument_id=inst, quantity=qty, price=price, fee=Decimal(fee), note="Market sell")

    def dividend(self, d, acct, inst, per_unit, ccy):
        amount = (self.qty[(acct, inst)] * Decimal(per_unit)).quantize(Decimal("0.01"), ROUND_DOWN)
        self._cash(acct, ccy, amount)
        self._add(d, acct, "DIVIDEND", ccy, instrument_id=inst, amount=amount, note="Cash dividend")

    def fee(self, d, acct, amount, ccy="EUR"):
        self._cash(acct, ccy, -Decimal(amount))
        self._add(d, acct, "FEE", ccy, amount=Decimal(amount), note="Account fee")


def generate_ledger(prices, fx_rows) -> list[dict]:
    bk = _Book(prices, fx_rows)
    D = date
    # ACC-1: multi-asset brokerage, EUR-funded, holds USD, EUR and TRY assets.
    bk.deposit(D(2025, 1, 2), "ACC-1", 100000)
    bk.convert(D(2025, 1, 2), "ACC-1", 45000, "EUR", "USD")
    bk.convert(D(2025, 1, 2), "ACC-1", 8000, "EUR", "TRY")
    bk.buy(D(2025, 1, 2), "ACC-1", "SYN-GEQ", 25000, "USD", "1.00")
    bk.buy(D(2025, 1, 2), "ACC-1", "SYN-TECH", 9000, "USD", "1.00")
    bk.buy(D(2025, 1, 2), "ACC-1", "SYN-GOLD", 9000, "USD", "1.00")
    bk.buy(D(2025, 1, 2), "ACC-1", "SYN-EUEQ", 20000, "EUR", "1.00")
    bk.buy(D(2025, 1, 2), "ACC-1", "SYN-GBND", 15000, "EUR", "1.00")
    try_cash = bk.cash[("ACC-1", "TRY")]
    bk.buy(D(2025, 1, 2), "ACC-1", "SYN-TRMM", try_cash, "TRY", "0")
    # ACC-2: digital assets, funded in EUR and converted to USD.
    bk.deposit(D(2025, 1, 2), "ACC-2", 10000)
    bk.convert(D(2025, 1, 2), "ACC-2", 10000, "EUR", "USD")
    bk.buy(D(2025, 1, 2), "ACC-2", "SYN-DIGI", 9900, "USD", "9.90", qty_places=4)
    # Internal transfer: external for each account, net zero for the portfolio.
    bk.transfer(D(2025, 2, 3), "ACC-1", "ACC-2", 5000)
    bk.convert(D(2025, 2, 3), "ACC-2", 5000, "EUR", "USD")
    bk.buy(D(2025, 2, 3), "ACC-2", "SYN-DIGI", 5000, "USD", "5.00", qty_places=4)
    bk.dividend(D(2025, 3, 20), "ACC-1", "SYN-GEQ", "0.45", "USD")
    bk.buy(D(2025, 4, 8), "ACC-1", "SYN-TECH", 3500, "USD", "1.00")
    bk.deposit(D(2025, 6, 2), "ACC-1", 25000)
    bk.buy(D(2025, 6, 2), "ACC-1", "SYN-EUEQ", 10000, "EUR", "1.00")
    bk.convert(D(2025, 6, 2), "ACC-1", 10000, "EUR", "USD")
    bk.buy(D(2025, 6, 2), "ACC-1", "SYN-GEQ", 10000, "USD", "1.00")
    bk.dividend(D(2025, 6, 19), "ACC-1", "SYN-EUEQ", "0.60", "EUR")
    bk.dividend(D(2025, 6, 19), "ACC-1", "SYN-GEQ", "0.45", "USD")
    bk.sell(D(2025, 8, 12), "ACC-2", "SYN-DIGI", (bk.qty[("ACC-2", "SYN-DIGI")] / 4).quantize(Decimal("0.0001"), ROUND_DOWN), "USD", "4.00")
    # FIFO: the first TECH lot is consumed in full and the second one in part.
    first_lot = Decimal(next(r["quantity"] for r in bk.rows if r.get("instrument_id") == "SYN-TECH"))
    bk.sell(D(2025, 9, 15), "ACC-1", "SYN-TECH", first_lot + 5, "USD", "1.00")
    bk.dividend(D(2025, 9, 18), "ACC-1", "SYN-GEQ", "0.45", "USD")
    bk.withdraw(D(2025, 11, 10), "ACC-1", 6000)
    bk.fee(D(2025, 12, 1), "ACC-1", "25.00")
    bk.dividend(D(2025, 12, 15), "ACC-1", "SYN-EUEQ", "0.55", "EUR")
    bk.dividend(D(2025, 12, 18), "ACC-1", "SYN-GEQ", "0.45", "USD")
    return bk.rows


def _write(path: Path, header: list[str], rows) -> None:
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(header)
        writer.writerows(rows)


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", default=str(Path(__file__).resolve().parents[2] / "demo-data"))
    args = parser.parse_args(argv)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    rng = random.Random(SEED)
    prices, fx_rows, bench_rows, rf_rows = generate_market(rng)
    ledger = generate_ledger(prices, fx_rows)

    _write(out / "instruments.csv", ["instrument_id", "name", "asset_class", "currency", "region", "calendar"],
           [i[:6] for i in INSTRUMENTS])
    _write(out / "accounts.csv", ["account_id", "name"], ACCOUNTS)
    _write(out / "prices.csv", ["date", "instrument_id", "close"],
           sorted((d.isoformat(), k, str(p)) for k, v in prices.items() for d, p in v))
    _write(out / "fx_rates.csv", ["date", "base", "quote", "rate"], [(d.isoformat(), b, q, str(r)) for d, b, q, r in fx_rows])
    _write(out / "benchmark_levels.csv", ["date", "series_id", "level"], [(d.isoformat(), s, str(v)) for d, s, v in bench_rows])
    _write(out / "risk_free.csv", ["date", "annual_rate"], [(d.isoformat(), str(r)) for d, r in rf_rows])
    cols = ["date", "account_id", "type", "instrument_id", "quantity", "price", "currency", "amount", "fee",
            "counter_currency", "counter_amount", "counter_account", "note"]
    _write(out / "transactions.csv", cols, [[r.get(c, "") for c in cols] for r in ledger])
    print(f"wrote synthetic data set to {out}")


if __name__ == "__main__":
    main()
