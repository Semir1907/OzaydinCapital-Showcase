"""End-to-end analysis of the synthetic portfolio: one function, one result dict."""

from __future__ import annotations

import bisect
from collections import defaultdict
from datetime import date, timedelta
from decimal import Decimal

from . import allocation, portfolio, returns, risk
from .data import DataSet

BENCHMARK_BLEND = {"SYN-GLOBAL-EQ-EUR": 0.60, "SYN-EUR-AGG-BOND": 0.40}


def _on_or_before(series: list[tuple[date, Decimal]], on: date) -> Decimal | None:
    dates = [p[0] for p in series]
    i = bisect.bisect_right(dates, on) - 1
    return None if i < 0 else series[i][1]


def benchmark_daily_returns(data: DataSet, days: list[date]) -> list[float]:
    """Daily-rebalanced blend; a weekend/holiday carries the last close (zero move)."""
    out = []
    for d in days:
        r = 0.0
        for series_id, weight in BENCHMARK_BLEND.items():
            series = data.benchmark[series_id]
            now, prev = _on_or_before(series, d), _on_or_before(series, d - timedelta(days=1))
            if now is None or prev is None:
                raise ValueError(f"benchmark {series_id} has no level for {d}")
            r += weight * (float(now) / float(prev) - 1.0)
        out.append(r)
    return out


def risk_free_daily_returns(data: DataSet, days: list[date]) -> list[float]:
    """Night (t-1, t] accrues the latest fixing on or before t-1, ACT/365 simple."""
    out = []
    for d in days:
        rate = _on_or_before(data.risk_free, d - timedelta(days=1))
        if rate is None:
            rate = data.risk_free[0][1]
        out.append(float(rate) / 365.0)
    return out


def _monthly(days: list[date], rets: list[float]) -> dict[str, float]:
    growth: dict[str, float] = defaultdict(lambda: 1.0)
    for d, r in zip(days, rets):
        growth[d.strftime("%Y-%m")] *= 1.0 + r
    return {k: v - 1.0 for k, v in growth.items()}


def _xirr_for(series, flow_of, nav_of) -> float | None:
    flows = [(v.on, -float(flow_of(v))) for v in series if flow_of(v) != 0]
    end = series[-1]
    nav_end = nav_of(end)
    if nav_end is None:
        return None
    return returns.xirr(flows + [(end.on, float(nav_end))])


def analyse(data: DataSet, base: str = "EUR") -> dict:
    ledger, series = portfolio.run(data, base=base)
    start, end = series[0].on, series[-1].on
    points = [(v.on, None if v.nav is None else float(v.nav), float(v.portfolio_flow)) for v in series]
    daily = returns.daily_returns(points)
    if any(r is None for _, r in daily):
        raise ValueError("portfolio NAV is incomplete on at least one day; returns are not computed")
    days = [d for d, _ in daily]
    rets = [r for _, r in daily]
    bench = benchmark_daily_returns(data, days)
    rf = risk_free_daily_returns(data, days)

    twr = returns.chain_link(rets)
    bench_twr = returns.chain_link(bench)
    rf_total = returns.chain_link(rf)
    mwr = _xirr_for(series, lambda v: v.portfolio_flow, lambda v: v.nav)
    net_inflow = sum(float(v.portfolio_flow) for v in series)
    nav_end = float(series[-1].nav)
    dietz = returns.modified_dietz(0.0, nav_end, [(v.on, float(v.portfolio_flow)) for v in series if v.portfolio_flow], start, end)

    accounts = {}
    for acct, name in data.accounts.items():
        pts = [(v.on, float(v.account_nav[acct]), float(v.account_flow.get(acct, 0))) for v in series]
        acct_rets = [r for _, r in returns.daily_returns(pts)]
        accounts[acct] = {
            "name": name,
            "nav_end": pts[-1][1],
            "net_external_inflow": sum(p[2] for p in pts),
            "twr": returns.chain_link(acct_rets),
            "mwr": _xirr_for(series, lambda v, a=acct: v.account_flow.get(a, Decimal(0)), lambda v, a=acct: v.account_nav[a]),
        }

    dd = risk.max_drawdown(days, rets, start)
    bench_dd = risk.max_drawdown(days, bench, start)
    rel = risk.relative_statistics(rets, bench)
    var95, es95 = risk.historical_var_es(rets, 0.95)
    var99, es99 = risk.historical_var_es(rets, 0.99)

    # Holdings at the valuation date.
    prices = portfolio.PriceTable(data.prices)
    holdings, rows = [], []
    for (acct, inst_id), book in sorted(ledger.books.items()):
        if book.quantity == 0:
            continue
        inst = data.instruments[inst_id]
        close = prices.close(inst, end)
        fx_rate = ledger.fx.rate(inst.currency, base, end)
        u = book.unrealized(close, fx_rate)
        value = float(u["market_value_local"] * fx_rate)
        holdings.append(allocation.Holding(inst_id, value, inst.asset_class, inst.currency, inst.region, acct))
        rows.append({
            "account": acct, "instrument": inst_id, "name": inst.name, "asset_class": inst.asset_class,
            "currency": inst.currency, "quantity": str(book.quantity), "price": float(close),
            "market_value_base": value, "cost_local": float(u["cost_local"]),
            "unrealized_local": float(u["pnl_local"]), "unrealized_base": float(u["pnl_base"]),
            "price_effect_base": float(u["price_effect_base"]), "fx_effect_base": float(u["fx_effect_base"]),
            "income_base": float(ledger.income_base.get((acct, inst_id), 0)),
        })
    for (acct, ccy), bal in sorted(ledger.cash.items()):
        if bal:
            value = float(ledger.fx.convert(bal, ccy, base, end))
            holdings.append(allocation.Holding(f"CASH-{ccy}", value, "Cash", ccy, "Cash", acct, is_cash=True))
    nav_check = sum(h.value for h in holdings)
    for row in rows:
        row["weight_nav"] = row["market_value_base"] / nav_check

    realized = [{
        "account": acct, "instrument": inst_id, "date": d.on.isoformat(), "quantity": str(d.quantity),
        "realized_local": float(d.realized_local), "realized_base": float(d.realized_base),
        "price_effect_base": float(d.price_effect_base), "fx_effect_base": float(d.fx_effect_base),
    } for acct, inst_id, d in ledger.realized]

    unrealized_total = sum(r["unrealized_base"] for r in rows)
    realized_total = sum(r["realized_base"] for r in realized)
    income_total = float(sum(ledger.income_base.values(), Decimal(0)))
    fees_total = float(ledger.fees_base)
    economic_pnl = nav_end - net_inflow
    explained = unrealized_total + realized_total + income_total - fees_total

    conc = allocation.concentration(holdings)
    rolling = risk.rolling_volatility(days, rets, 30)
    bench_wealth = risk.wealth_index(bench)
    port_wealth = risk.wealth_index(rets)

    return {
        "meta": {
            "base_currency": base, "inception": start.isoformat(), "valuation_date": end.isoformat(),
            "calendar_days": (end - start).days, "complete_valuation_days": sum(v.complete for v in series),
            "total_valuation_days": len(series), "benchmark": "60% SYN-GLOBAL-EQ-EUR / 40% SYN-EUR-AGG-BOND, daily rebalanced",
            "data": "synthetic", "transactions": len(data.transactions),
        },
        "summary": {
            "nav_end": nav_end, "net_external_inflow": net_inflow, "economic_pnl": economic_pnl,
            "twr": twr, "mwr_annualized": mwr, "modified_dietz": dietz,
            "benchmark_twr": bench_twr, "active_return": twr - bench_twr, "risk_free_total": rf_total,
        },
        "risk": {
            "volatility": risk.annualized_volatility(rets), "benchmark_volatility": risk.annualized_volatility(bench),
            "max_drawdown": dd.max_drawdown, "max_drawdown_peak": dd.peak.isoformat() if dd.peak else None,
            "max_drawdown_trough": dd.trough.isoformat() if dd.trough else None,
            "max_drawdown_recovered": dd.recovered.isoformat() if dd.recovered else None,
            "current_drawdown": dd.current_drawdown, "benchmark_max_drawdown": bench_dd.max_drawdown,
            "sharpe": risk.sharpe_ratio(rets, rf), "benchmark_sharpe": risk.sharpe_ratio(bench, rf),
            "sortino": risk.sortino_ratio(rets, rf),
            "downside_deviation_annualized": risk.downside_deviation(rets, rf) * (365 ** 0.5),
            "beta": rel.beta, "alpha_annualized": rel.alpha_annual, "correlation": rel.correlation,
            "tracking_error": rel.tracking_error, "information_ratio": rel.information_ratio,
            "var_95_1d": var95, "es_95_1d": es95, "var_99_1d": var99, "es_99_1d": es99,
        },
        "pnl_attribution": {
            "unrealized": unrealized_total, "realized": realized_total, "income": income_total,
            "account_fees": -fees_total, "cash_fx_and_rounding": economic_pnl - explained, "economic_pnl": economic_pnl,
        },
        "accounts": accounts,
        "holdings": rows,
        "realized": realized,
        "allocation": {
            "asset_class": allocation.weights(holdings, "asset_class"),
            "currency": allocation.weights(holdings, "currency"),
            "region": allocation.weights(holdings, "region", "invested_assets"),
            "account": allocation.weights(holdings, "account"),
        },
        "concentration": {"hhi": conc.hhi, "effective_holdings": conc.effective_holdings,
                          "largest_weight": conc.largest, "top5_weight": conc.top5, "holdings": conc.holdings},
        "monthly_returns": {"portfolio": _monthly(days, rets), "benchmark": _monthly(days, bench)},
        "series": {
            "dates": [d.isoformat() for d in days],
            "portfolio_wealth": port_wealth, "benchmark_wealth": bench_wealth,
            "drawdown": [x for _, x in risk.drawdown_series(days, rets)],
            "nav": [float(v.nav) for v in series[1:]],
            "rolling_vol_30d": {"dates": [d.isoformat() for d, _ in rolling], "values": [v for _, v in rolling]},
        },
    }
