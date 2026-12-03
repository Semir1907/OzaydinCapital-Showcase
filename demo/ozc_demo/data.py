"""Typed loaders for the synthetic CSV inputs in ``demo-data/``.

Money, quantities, prices and FX rates are parsed as :class:`decimal.Decimal`
so the accounting layer (ledger replay, FIFO lots, valuation) is exact. An
empty cell is ``None`` - never zero.
"""

from __future__ import annotations

import csv
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from pathlib import Path


def _dec(value: str) -> Decimal | None:
    value = (value or "").strip()
    return Decimal(value) if value else None


def _text(value: str) -> str | None:
    value = (value or "").strip()
    return value or None


@dataclass(frozen=True)
class Instrument:
    instrument_id: str
    name: str
    asset_class: str
    currency: str
    region: str
    calendar: str  # "business" (Mon-Fri exchange) or "24x7" (digital asset)


@dataclass(frozen=True)
class Transaction:
    on: date
    account: str
    type: str
    instrument: str | None
    quantity: Decimal | None
    price: Decimal | None
    currency: str
    amount: Decimal | None
    fee: Decimal
    counter_currency: str | None
    counter_amount: Decimal | None
    counter_account: str | None
    note: str | None


@dataclass(frozen=True)
class DataSet:
    instruments: dict[str, Instrument]
    accounts: dict[str, str]
    prices: dict[str, list[tuple[date, Decimal]]]
    fx: list[tuple[date, str, str, Decimal]]
    transactions: list[Transaction]
    benchmark: dict[str, list[tuple[date, Decimal]]]
    risk_free: list[tuple[date, Decimal]]


def _rows(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def load(data_dir: str | Path) -> DataSet:
    root = Path(data_dir)
    instruments = {
        r["instrument_id"]: Instrument(
            r["instrument_id"], r["name"], r["asset_class"], r["currency"], r["region"], r["calendar"]
        )
        for r in _rows(root / "instruments.csv")
    }
    accounts = {r["account_id"]: r["name"] for r in _rows(root / "accounts.csv")}

    prices: dict[str, list[tuple[date, Decimal]]] = {}
    for r in _rows(root / "prices.csv"):
        prices.setdefault(r["instrument_id"], []).append((date.fromisoformat(r["date"]), Decimal(r["close"])))
    for series in prices.values():
        series.sort()

    fx = [
        (date.fromisoformat(r["date"]), r["base"], r["quote"], Decimal(r["rate"]))
        for r in _rows(root / "fx_rates.csv")
    ]

    transactions = [
        Transaction(
            on=date.fromisoformat(r["date"]),
            account=r["account_id"],
            type=r["type"],
            instrument=_text(r["instrument_id"]),
            quantity=_dec(r["quantity"]),
            price=_dec(r["price"]),
            currency=r["currency"],
            amount=_dec(r["amount"]),
            fee=_dec(r["fee"]) or Decimal("0"),
            counter_currency=_text(r["counter_currency"]),
            counter_amount=_dec(r["counter_amount"]),
            counter_account=_text(r["counter_account"]),
            note=_text(r["note"]),
        )
        for r in _rows(root / "transactions.csv")
    ]
    transactions.sort(key=lambda t: t.on)

    benchmark: dict[str, list[tuple[date, Decimal]]] = {}
    for r in _rows(root / "benchmark_levels.csv"):
        benchmark.setdefault(r["series_id"], []).append((date.fromisoformat(r["date"]), Decimal(r["level"])))
    for series in benchmark.values():
        series.sort()

    risk_free = sorted(
        (date.fromisoformat(r["date"]), Decimal(r["annual_rate"])) for r in _rows(root / "risk_free.csv")
    )
    return DataSet(instruments, accounts, prices, fx, transactions, benchmark, risk_free)
