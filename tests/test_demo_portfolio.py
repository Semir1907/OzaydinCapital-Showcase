import dataclasses
import json
import sys
import unittest
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "demo"))

import run_demo  # noqa: E402
from ozc_demo import analysis, data, portfolio  # noqa: E402


class DemoPortfolioTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = data.load(ROOT / "demo-data")
        cls.result = analysis.analyse(cls.data)

    def test_reproduces_committed_expected_output(self):
        expected = json.loads((ROOT / "examples" / "expected_output.json").read_text(encoding="utf-8"))
        self.assertEqual(run_demo.compare(expected, run_demo.expected_view(self.result)), [])

    def test_economic_pnl_identity(self):
        s = self.result["summary"]
        self.assertAlmostEqual(s["economic_pnl"], s["nav_end"] - s["net_external_inflow"], places=6)
        parts = self.result["pnl_attribution"]
        total = sum(v for k, v in parts.items() if k != "economic_pnl")
        self.assertAlmostEqual(total, parts["economic_pnl"], places=6)

    def test_internal_transfer_is_external_only_at_account_scope(self):
        _, series = portfolio.run(self.data)
        day = next(v for v in series if v.on == date(2025, 2, 3))
        self.assertEqual(day.portfolio_flow, 0)
        self.assertEqual(day.account_flow["ACC-1"], -day.account_flow["ACC-2"])
        self.assertLess(day.account_flow["ACC-1"], 0)

    def test_accounts_sum_to_consolidated_nav(self):
        accounts = sum(v["nav_end"] for v in self.result["accounts"].values())
        self.assertAlmostEqual(accounts, self.result["summary"]["nav_end"], places=6)

    def test_weights_sum_to_one(self):
        for dim, w in self.result["allocation"].items():
            self.assertAlmostEqual(sum(w.values()), 1.0, places=9, msg=dim)

    def test_stale_price_makes_nav_unknown_not_partial(self):
        # Remove every price of one instrument after June: from early July its value is unknown.
        prices = dict(self.data.prices)
        prices["SYN-GOLD"] = [p for p in prices["SYN-GOLD"] if p[0] <= date(2025, 6, 30)]
        broken = dataclasses.replace(self.data, prices=prices)
        _, series = portfolio.run(broken)
        late = next(v for v in series if v.on == date(2025, 7, 10))
        self.assertIsNone(late.nav)
        self.assertIsNone(late.account_nav["ACC-1"])
        self.assertIn("ACC-1:SYN-GOLD", late.missing)
        self.assertIsNotNone(late.account_nav["ACC-2"])  # unaffected account stays known
        with self.assertRaises(ValueError):
            analysis.analyse(broken)

    def test_data_is_synthetic(self):
        self.assertTrue(all(i.startswith("SYN-") for i in self.data.instruments))
        self.assertTrue(all(i.name.startswith("Synthetic ") for i in self.data.instruments.values()))
        self.assertTrue(all(s.startswith("SYN-") for s in self.data.benchmark))


if __name__ == "__main__":
    unittest.main()
