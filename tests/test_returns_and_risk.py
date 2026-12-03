import math
import sys
import unittest
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "demo"))

from ozc_demo import returns, risk  # noqa: E402

D0 = date(2025, 1, 1)


class TimeWeightedReturnTest(unittest.TestCase):
    def test_deposit_moves_nav_but_not_return(self):
        # Asset rises 10% on day 1, then a deposit of 1000 arrives on day 2 with no price move,
        # then the asset rises 10% again on day 3.
        points = [
            (D0, 1000.0, 1000.0),
            (D0 + timedelta(1), 1100.0, 0.0),
            (D0 + timedelta(2), 2100.0, 1000.0),
            (D0 + timedelta(3), 2310.0, 0.0),
        ]
        daily = [r for _, r in returns.daily_returns(points)]
        self.assertAlmostEqual(daily[1], 0.0)
        self.assertAlmostEqual(returns.chain_link(daily), 1.1 * 1.1 - 1)

    def test_unknown_nav_is_not_zero(self):
        points = [(D0, 100.0, 0.0), (D0 + timedelta(1), None, 0.0), (D0 + timedelta(2), 105.0, 0.0)]
        daily = [r for _, r in returns.daily_returns(points)]
        self.assertEqual(daily, [None, None])
        self.assertIsNone(returns.chain_link(daily))

    def test_annualize(self):
        self.assertAlmostEqual(returns.annualize(0.21, 730), 0.1, places=12)


class MoneyWeightedReturnTest(unittest.TestCase):
    def test_single_period_irr(self):
        flows = [(D0, -100.0), (D0 + timedelta(365), 110.0)]
        self.assertAlmostEqual(returns.xirr(flows), 0.10, places=9)

    def test_timing_matters(self):
        # The same 10% gain, but half the capital arrives just before it: MWR > TWR-like 10%.
        flows = [(D0, -100.0), (D0 + timedelta(300), -100.0), (D0 + timedelta(365), 215.0)]
        self.assertGreater(returns.xirr(flows), 0.10)

    def test_no_sign_change(self):
        self.assertIsNone(returns.xirr([(D0, -100.0), (D0 + timedelta(10), -5.0)]))

    def test_modified_dietz_without_flows_is_simple_return(self):
        self.assertAlmostEqual(returns.modified_dietz(100.0, 112.0, [], D0, D0 + timedelta(365)), 0.12)


class RiskTest(unittest.TestCase):
    def setUp(self):
        self.dates = [D0 + timedelta(i + 1) for i in range(60)]
        self.r = [0.01 if i % 2 == 0 else -0.005 for i in range(60)]

    def test_sample_volatility(self):
        sd = risk.sample_sd(self.r)
        expected = math.sqrt(sum((x - 0.0025) ** 2 for x in self.r) / 59)
        self.assertAlmostEqual(sd, expected)
        self.assertAlmostEqual(risk.annualized_volatility(self.r), expected * math.sqrt(365))

    def test_too_few_observations(self):
        self.assertIsNone(risk.annualized_volatility(self.r[:10]))
        self.assertIsNone(risk.sharpe_ratio(self.r[:10], [0.0] * 10))

    def test_max_drawdown_and_recovery(self):
        r = [0.10, -0.50, 0.0, 1.0, 0.05] + [0.0] * 30
        dates = [D0 + timedelta(i + 1) for i in range(len(r))]
        dd = risk.max_drawdown(dates, r, D0)
        self.assertAlmostEqual(dd.max_drawdown, -0.5)
        self.assertEqual(dd.peak, dates[0])
        self.assertEqual(dd.trough, dates[1])
        self.assertEqual(dd.recovered, dates[3])  # 1.1 * 0.5 * 2.0 = 1.1, back at the peak

    def test_sharpe_undefined_for_zero_volatility(self):
        flat = [0.001] * 40
        self.assertIsNone(risk.sharpe_ratio(flat, [0.0] * 40))

    def test_sortino_undefined_without_downside(self):
        up = [0.001, 0.002] * 20
        self.assertEqual(risk.downside_deviation(up, [0.0] * 40), 0.0)
        self.assertIsNone(risk.sortino_ratio(up, [0.0] * 40))

    def test_sortino_uses_all_observations(self):
        r = [0.02, -0.01] * 20
        dd = risk.downside_deviation(r, [0.0] * 40)
        self.assertAlmostEqual(dd, math.sqrt(20 * 0.0001 / 40))

    def test_beta_of_levered_series(self):
        bench = [0.01 * math.sin(i) for i in range(50)]
        port = [2 * b + 0.0001 for b in bench]
        rel = risk.relative_statistics(port, bench)
        self.assertAlmostEqual(rel.beta, 2.0)
        self.assertAlmostEqual(rel.correlation, 1.0)
        self.assertAlmostEqual(rel.alpha_annual, 0.0001 * 365)

    def test_historical_var_es(self):
        r = [-(i + 1) / 1000 for i in range(100)]  # losses 0.1% .. 10%
        var, es = risk.historical_var_es(r, 0.95)
        self.assertAlmostEqual(var, 0.095)
        self.assertAlmostEqual(es, sum(range(95, 101)) / 6 / 1000)


if __name__ == "__main__":
    unittest.main()
