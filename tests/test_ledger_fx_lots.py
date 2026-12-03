import sys
import unittest
from datetime import date, timedelta
from decimal import Decimal as D
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "demo"))

from ozc_demo import allocation  # noqa: E402
from ozc_demo.fx import FxTable  # noqa: E402
from ozc_demo.lots import FifoBook, InsufficientQuantity  # noqa: E402

DAY = date(2025, 3, 3)


class FxTest(unittest.TestCase):
    def setUp(self):
        self.fx = FxTable([
            (DAY, "EUR", "USD", D("1.10")),
            (DAY, "USD", "TRY", D("40")),
            (DAY + timedelta(1), "EUR", "USD", D("1.20")),
        ])

    def test_direct_and_inverse(self):
        self.assertEqual(self.fx.rate("EUR", "USD", DAY), D("1.10"))
        self.assertEqual(self.fx.rate("USD", "EUR", DAY), D(1) / D("1.10"))

    def test_triangulation_through_usd(self):
        self.assertEqual(self.fx.rate("EUR", "TRY", DAY), D("1.10") * D("40"))

    def test_never_uses_a_future_rate(self):
        self.assertEqual(self.fx.rate("EUR", "USD", DAY), D("1.10"))
        self.assertIsNone(self.fx.rate("EUR", "USD", DAY - timedelta(1)))

    def test_stale_rate_is_unknown_not_one(self):
        self.assertIsNone(self.fx.rate("EUR", "USD", DAY + timedelta(30)))
        self.assertIsNone(self.fx.convert(D(100), "EUR", "USD", DAY + timedelta(30)))

    def test_unknown_currency(self):
        self.assertIsNone(self.fx.rate("EUR", "JPY", DAY))


class FifoTest(unittest.TestCase):
    def test_fifo_consumes_oldest_lot_and_includes_fees(self):
        book = FifoBook()
        book.buy(DAY, D(10), D(100), D(5), D(1))  # cost 1005
        book.buy(DAY + timedelta(1), D(10), D(120), D(5), D(1))  # cost 1205
        disposal = book.sell(DAY + timedelta(2), D(15), D(130), D(5), D(1))
        # 10 from lot 1 (1005) + 5 from lot 2 (602.5); proceeds 15*130 - 5 = 1945
        self.assertEqual(disposal.cost_local, D("1607.5"))
        self.assertEqual(disposal.realized_local, D("337.5"))
        self.assertEqual(book.quantity, D(5))
        self.assertEqual(book.cost_local, D("602.5"))

    def test_cannot_sell_more_than_held(self):
        book = FifoBook()
        book.buy(DAY, D(1), D(10), D(0), D(1))
        with self.assertRaises(InsufficientQuantity):
            book.sell(DAY, D(2), D(10), D(0), D(1))

    def test_price_and_currency_effects_sum_to_base_pnl(self):
        book = FifoBook()
        book.buy(DAY, D(10), D(100), D(0), D("0.90"))  # USD lot, 1 USD = 0.90 EUR
        u = book.unrealized(D(110), D("0.80"))  # price +10%, USD weakens
        self.assertEqual(u["pnl_local"], D(100))
        self.assertEqual(u["pnl_base"], D(1100) * D("0.80") - D(1000) * D("0.90"))
        self.assertEqual(u["price_effect_base"] + u["fx_effect_base"], u["pnl_base"])
        self.assertEqual(u["fx_effect_base"], D(1000) * (D("0.80") - D("0.90")))


class AllocationTest(unittest.TestCase):
    def test_equal_weights_effective_number(self):
        hs = [allocation.Holding(f"X{i}", 100.0, "Equity", "EUR", "Europe", "A") for i in range(4)]
        c = allocation.concentration(hs + [allocation.Holding("CASH", 400.0, "Cash", "EUR", "Cash", "A", True)])
        self.assertAlmostEqual(c.hhi, 0.25)
        self.assertAlmostEqual(c.effective_holdings, 4.0)

    def test_denominators(self):
        hs = [allocation.Holding("X", 300.0, "Equity", "USD", "Global", "A"),
              allocation.Holding("CASH", 100.0, "Cash", "EUR", "Cash", "A", True)]
        self.assertAlmostEqual(allocation.weights(hs, "asset_class")["Equity"], 0.75)
        self.assertAlmostEqual(allocation.weights(hs, "asset_class", "invested_assets")["Equity"], 1.0)


if __name__ == "__main__":
    unittest.main()
