"""FIFO cost-basis lots with price / currency P&L decomposition.

Policies (simplified from the production engine's documented rules):

* **Cost is what left the account.** A lot's cost is gross consideration plus
  commission, in the currency the trade settled in. Sale proceeds are net of
  commission, so fees reduce the realized gain exactly once on each side.
* **FIFO.** A sale consumes the oldest open lots first.
* **No negative inventory.** Selling more than is held raises - a quantity the
  ledger cannot explain is a data problem, not a short position to invent.
* **Two currencies, two questions.** P&L in the trade currency answers "did
  the asset go up"; P&L in the base (reporting) currency also includes the
  move of the exchange rate since purchase. The base-currency figure is split
  into a *price* effect (local P&L at today's rate) and a *currency* effect
  (local cost re-valued from the purchase-date rate to today's rate). The two
  sum exactly to the base-currency P&L.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal


class InsufficientQuantity(ValueError):
    pass


@dataclass
class Lot:
    opened: date
    quantity: Decimal
    cost_local: Decimal  # total cost of the remaining quantity, trade currency
    fx_open: Decimal  # trade currency -> base currency rate on the purchase date

    @property
    def cost_base(self) -> Decimal:
        return self.cost_local * self.fx_open


@dataclass(frozen=True)
class Disposal:
    on: date
    quantity: Decimal
    proceeds_local: Decimal
    cost_local: Decimal
    cost_base: Decimal
    fx_close: Decimal

    @property
    def realized_local(self) -> Decimal:
        return self.proceeds_local - self.cost_local

    @property
    def realized_base(self) -> Decimal:
        return self.proceeds_local * self.fx_close - self.cost_base

    @property
    def price_effect_base(self) -> Decimal:
        return self.realized_local * self.fx_close

    @property
    def fx_effect_base(self) -> Decimal:
        return self.realized_base - self.price_effect_base


@dataclass
class FifoBook:
    lots: list[Lot] = field(default_factory=list)
    disposals: list[Disposal] = field(default_factory=list)

    @property
    def quantity(self) -> Decimal:
        return sum((lot.quantity for lot in self.lots), Decimal(0))

    @property
    def cost_local(self) -> Decimal:
        return sum((lot.cost_local for lot in self.lots), Decimal(0))

    @property
    def cost_base(self) -> Decimal:
        return sum((lot.cost_base for lot in self.lots), Decimal(0))

    def buy(self, on: date, quantity: Decimal, price: Decimal, fee: Decimal, fx_to_base: Decimal) -> Lot:
        if quantity <= 0 or price < 0 or fee < 0:
            raise ValueError("buy needs a positive quantity and non-negative price/fee")
        lot = Lot(on, quantity, quantity * price + fee, fx_to_base)
        self.lots.append(lot)
        return lot

    def sell(self, on: date, quantity: Decimal, price: Decimal, fee: Decimal, fx_to_base: Decimal) -> Disposal:
        if quantity <= 0:
            raise ValueError("sell needs a positive quantity")
        if quantity > self.quantity:
            raise InsufficientQuantity(f"sell {quantity} exceeds held {self.quantity}")
        remaining = quantity
        cost_local = Decimal(0)
        cost_base = Decimal(0)
        while remaining > 0:
            lot = self.lots[0]
            take = min(remaining, lot.quantity)
            share = lot.cost_local * take / lot.quantity
            cost_local += share
            cost_base += share * lot.fx_open
            lot.cost_local -= share
            lot.quantity -= take
            remaining -= take
            if lot.quantity == 0:
                self.lots.pop(0)
        disposal = Disposal(on, quantity, quantity * price - fee, cost_local, cost_base, fx_to_base)
        self.disposals.append(disposal)
        return disposal

    def unrealized(self, price: Decimal, fx_to_base: Decimal) -> dict[str, Decimal]:
        """Unrealized P&L of the open lots at ``price`` and today's FX rate."""
        market_local = self.quantity * price
        pnl_local = market_local - self.cost_local
        pnl_base = market_local * fx_to_base - self.cost_base
        price_effect = pnl_local * fx_to_base
        return {
            "market_value_local": market_local,
            "cost_local": self.cost_local,
            "pnl_local": pnl_local,
            "pnl_base": pnl_base,
            "price_effect_base": price_effect,
            "fx_effect_base": pnl_base - price_effect,
        }
