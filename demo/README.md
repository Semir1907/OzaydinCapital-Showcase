# Demo guide

A small, independently written re-implementation of the platform's core methods, run on a fictitious portfolio. It is
meant to be read as much as run: each module's docstring states its conventions.

**This is illustrative code, not the production implementation.** It has no database, scheduler, source adapters, web
layer, run lineage or data-quality gates, and it simplifies several policies (see the table at the end).

## Requirements

- Python 3.10 or newer. Standard library only - nothing to install.
- No network access, credentials or broker accounts.

## Run

From the repository root:

```bash
python3 demo/run_demo.py              # print the report; refresh examples/ and screenshots/
python3 demo/run_demo.py --no-write   # print the report only
python3 demo/run_demo.py --check      # compare results with examples/expected_output.json (exit code 1 on mismatch)
python3 -m unittest discover -s tests -v
```

Regenerate the synthetic data set (already committed in `demo-data/`; the generator is seeded and deterministic):

```bash
cd demo && python3 -m ozc_demo.synthetic --out ../demo-data
```

Regenerate the architecture diagrams:

```bash
python3 architecture/build_diagrams.py
```

## What the demo shows

| Module | Demonstrates |
| --- | --- |
| `ozc_demo/data.py` | Typed CSV loading; money as `Decimal`; empty means unknown, not zero |
| `ozc_demo/fx.py` | Point-in-time FX, exact inverses, triangulation (EUR → USD → TRY), staleness limits, best-route selection |
| `ozc_demo/lots.py` | FIFO lots with fees in cost; realized/unrealized P&L; price vs currency effect in the base currency |
| `ozc_demo/portfolio.py` | Day-by-day ledger replay over two accounts and three currencies; scope-dependent external flows; NAV becomes unknown when an input is missing |
| `ozc_demo/returns.py` | Daily flow-neutral returns, chain-linked TWR, XIRR money-weighted return, Modified Dietz |
| `ozc_demo/risk.py` | Volatility, drawdown, Sharpe, Sortino, beta, alpha, correlation, tracking error, information ratio, historical VaR/ES |
| `ozc_demo/allocation.py` | Weights with named denominators, HHI, effective number of holdings |
| `ozc_demo/analysis.py` | Benchmark blend, risk-free accrual, P&L reconciliation, monthly returns |
| `ozc_demo/charts.py` | Dependency-free SVG dashboard and charts |

## The synthetic portfolio

- Two accounts: a multi-asset brokerage account (EUR-funded, holding EUR, USD and TRY assets) and a digital-asset
  account (USD).
- Seven fictitious instruments (`SYN-*`): global and European equity ETFs, a single stock, a government bond ETF, a gold
  ETC, a TRY money-market fund and a 24/7 digital asset.
- 30 transactions in 2025: deposits, a withdrawal, an internal transfer between accounts, currency conversions, buys,
  sells crossing two FIFO lots, dividends and an account fee.
- Benchmark: synthetic 60% global equity / 40% EUR bond index blend, rebalanced daily. Risk-free: synthetic EUR short
  rate.

See [`demo-data/README.md`](../demo-data/README.md) for the file layout.

## Expected output

`examples/expected_output.json` holds the reviewable results (time series omitted), and
`examples/sample_report.md` the printed report. Headline figures:

| Measure | Value |
| --- | ---: |
| NAV (2025-12-31) | €147,977 |
| Net external inflow | €129,000 |
| Economic P&L | €18,977 |
| Time-weighted return | +14.48% |
| Money-weighted return (annualized) | +15.47% |
| Benchmark return | +14.22% |
| Volatility / Sharpe / Sortino | 12.55% / 0.95 / 1.43 |
| Max drawdown | −8.55% |

Reading the result: the portfolio slightly outperformed the benchmark on a time-weighted basis but with roughly 1.5×
the benchmark's volatility, so its Sharpe ratio is lower - a typical "higher return, worse risk-adjusted return"
outcome. MWR exceeds TWR because the June deposit was invested just before a strong month. The TRY money-market fund
earned about +50% in TRY but contributed only modestly in EUR because of TRY depreciation - visible in its large
negative currency effect.

## Simplifications versus the production platform

| Topic | Demo | Production |
| --- | --- | --- |
| Storage and lineage | In-memory, CSV input | PostgreSQL ledger, versioned runs, input fingerprints |
| Numeric type for statistics | `float` (accounting layer uses `Decimal`) | `Decimal` with pinned context throughout |
| Risk-free accrual | Simple ACT/365 on the prior day's fixing | Compounded average over fixing periods |
| Price eligibility | Staleness limit per calendar type | Eligibility policy per instrument and source, exchange calendars |
| Cost currency | Trade currency, base-currency effects shown | Trade currency; mixed-currency positions restated at transaction-date FX |
| Corporate actions | None in the data set | Evidence registry, unknown-cost lots |
| VaR / expected shortfall | Included as a demo-only extension | Planned |
| Price vs currency P&L split | Included | Different presentation |
