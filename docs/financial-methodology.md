# Financial methodology

This page documents the methods used by the private platform and mirrored, in simplified form, by the public demo.
Where the two differ, the difference is stated. Formulas use daily periods `t`, NAV `V_t`, external net inflow `F_t`
(positive = money in) and returns as fractions.

## 1. Valuation

| Topic | Rule |
| --- | --- |
| Price selection | The latest eligible close **on or before** the valuation date. A price older than the instrument's staleness limit is not used; the position is reported as unvalued. |
| FX convention | `amount_in_quote = amount_in_base × rate`. Inverses are exact (`1 / rate`). |
| FX routing | Conversion searches available routes (direct or via an intermediate currency, e.g. USDT → USD → EUR) and prefers the route whose oldest leg is freshest, then fewer legs. A hard-coded single pivot currency cannot express every real route. |
| Reporting currencies | EUR, USD and TRY; every run and serving query is scoped to exactly one reporting currency. |
| Completeness | A NAV that excludes an unvalued position is labelled partial and is not used for returns. |

**Why it matters:** silently treating a missing price as the last known value, or a missing FX rate as 1, produces
plausible-looking but wrong NAVs - and every return built on them inherits the error.

## 2. Cost basis and P&L

- **FIFO lots** per account and instrument. A buy opens a lot whose cost is gross consideration **plus** commission and
  transaction taxes - the money that actually left the account. Sale proceeds are net of fees.
- **Realized P&L** = net proceeds − FIFO cost of the quantity sold. **Unrealized P&L** = market value − remaining cost.
  **Income** (dividends, coupons) is attributed to the position that produced it.
- **Currency of cost.** Cost is held in the currency the trade settled in. For a position whose cost-bearing events span
  several currencies, cost is restated to the account currency at the **transaction-date** FX rate (the latest fixing on
  or before the booking date - never a later fixing).
- **Corporate actions.** Splits and mergers rearrange quantity without creating gains. A spin-off's cost allocation is
  taken only from issuer documentation recorded in an evidence registry; until such evidence exists the child position's
  cost is *unknown* and its P&L is blocked, while the parent keeps its full basis.
- **Unexplained quantity.** If the ledger cannot explain a held quantity (e.g. a transfer in without acquisition
  history), cost basis and P&L for that position are blocked - market value can still be known.

**Demo extension:** the demo splits base-currency P&L of a foreign-currency position into a *price effect*
(`local P&L × FX_now`) and a *currency effect* (`local cost × (FX_now − FX_purchase)`), which sum exactly to the
base-currency P&L. This decomposition illustrates the concept; it is not a statement of the production engine's output
format.

## 3. Economic P&L

```text
Economic P&L over (start, end] = V_end − V_start − Σ F_t
```

It needs only boundary NAVs and external flows, so it is available even where lot-level cost history is incomplete. A
deposit moves NAV and inflow by the same amount and therefore never reads as profit. In the demo, economic P&L is
reconciled to unrealized + realized + income − fees + cash FX translation.

## 4. Returns

### Time-weighted return (TWR)

```text
r_t = (V_t − F_t) / V_(t−1) − 1          (flows at end of day)
TWR(start, end] = Π_t (1 + r_t) − 1
```

TWR removes the effect of the investor's deposit and withdrawal timing; it measures the portfolio (or manager) and is the
basis for comparison with benchmarks. The end-of-day flow convention is exact when a valuation exists on every flow date -
which a daily NAV series provides.

### Money-weighted return (MWR)

```text
Σ_i CF_i / (1 + MWR)^((t_i − t_0) / 365) = 0
```

Investor perspective: contributions negative, withdrawals and terminal value positive; ACT/365F; solved by bracketing.
MWR answers "what did my money earn" and rewards or penalizes the timing of contributions. Sub-year MWRs are shown as
period figures rather than annualized headlines.

### Scope matters

A transfer between two accounts is an external flow **for each account** but internal (net zero) for the consolidated
portfolio. Account-level and portfolio-level returns therefore differ legitimately, and the platform computes each scope
with its own flow set.

### Conventions and limitations

- Calendar-day cadence with 365 periods per year (the portfolio mixes 24/7 crypto assets and exchange-listed funds).
- A window containing a day without a certified return is not computed; gaps are never zero-filled.
- A window whose external-flow ledger cannot be proven complete is blocked (`ledger_incomplete`).
- Returns before an accepted "live start" date are not certified, because acquisition history before it is incomplete.

## 5. Risk and risk-adjusted performance

| Metric | Definition |
| --- | --- |
| Volatility | Sample standard deviation (`n − 1`) of daily returns × √365; minimum 30 observations |
| Drawdown | On the wealth index `W_t = Π(1 + r)`; `DD_t = W_t / max_{s≤t} W_s − 1`; maximum drawdown, current drawdown, peak-to-recovery duration; an unrecovered drawdown is reported as ongoing, never as zero days |
| Sharpe ratio | `mean(r − rf) / sd(r − rf) × √365` (ex-post, Sharpe 1994) |
| Sortino ratio | `MAR_t = rf_t`; `DD = √(Σ min(r_t − MAR_t, 0)² / n)` over **all** n observations; `Sortino = mean(r − MAR) / DD × √365` |
| Beta, correlation | OLS slope and Pearson correlation of daily portfolio on daily benchmark returns |
| Alpha (regression) | Daily intercept × 365 - a regression intercept, explicitly not Jensen's alpha and not active return |
| Tracking error | `sd(r_p − r_b) × √365` |
| Information ratio | `mean(r_p − r_b) / sd(r_p − r_b) × √365` |

Rules: the risk-free series is assigned **per currency** (EUR, USD and TRY cash do not earn the same rate); without an
assigned series Sharpe and Sortino are unavailable - there is no implicit zero rate. Zero volatility, zero tracking error
or no downside make the respective ratio unavailable rather than infinite.

**Risk-free accrual.** The night from `t−1` to `t` accrues the latest fixing on or before `t−1` with simple interest
(`rate × days / 365` in the demo; the production engine follows the compounded-average method over fixing periods).

**Demo-only extension:** 1-day historical Value-at-Risk and expected shortfall at 95% and 99%. In the private platform,
tail-risk metrics are **planned**, not implemented.

## 6. Benchmarks

- A benchmark definition states its provider, currency, return basis (price, gross or net total return), calendar and
  effective dates. A blend is an explicit list of weights with a rebalancing policy - weights are never inferred from
  current holdings.
- Benchmark return over `(start, end]` is `L(end) / L(start) − 1` using the level in force at each boundary; weekends
  and exchange holidays carry the last close, but a missing business day is a gap that blocks the window.
- Assignments of benchmarks to scopes are effective-dated history, not a mutable pointer.
- **Active return** = portfolio TWR − benchmark return over the same window.

The demo uses a synthetic 60% equity / 40% bond blend, rebalanced daily.

## 7. Contribution and attribution

- **Contribution** (implemented, whole-portfolio scope): decomposes a window's economic P&L and TWR into holdings,
  price, currency, income and cost segments. Whatever the evidence does not explain is reported as a separate
  **unexplained residual**, never folded into a segment.
- **Brinson-style allocation/selection attribution** against a benchmark is under development and is not claimed as
  available.

## 8. Exposure and concentration

- Exposure by asset class, instrument type, currency, issuer domicile, listing market, sector, theme and account.
- Every weight names its denominator: `nav_total` (holdings + cash), `invested_assets` (holdings only) or a sleeve.
  A denominator that is only partly known is reported as such.
- Concentration: largest, top-5 and top-10 weights, Herfindahl-Hirschman index `HHI = Σ w_i²` and the effective number of
  holdings `1 / HHI` (Adelman 1969), at instrument or issuer grain.
- Long/short, gross and net exposure are distinguished; a short's negative value is not clamped.

## 9. Data validation and reconciliation

- Blocking quality gates must pass before dashboard outputs are published; non-blocking gates report known limitations.
- Reconciliation compares ledger-derived quantities and cash with observed broker snapshots and surfaces candidates for
  review instead of auto-correcting.
- Market-data revisions invalidate dependent calculation runs (conservatively: over-invalidating costs a recompute,
  under-invalidating would serve a wrong number).

## 10. Known limitations

- Performance before the accepted live-start date is not certified; some positions have permanently unknown cost basis
  because acquisition evidence does not exist.
- Option and derivative coverage is deliberately limited; unsupported instrument types are held for review rather than
  treated as shares.
- Exchange-calendar coverage and some fund NAV feeds limit which days can be certified.
- Annualized figures over short windows are reported as period figures to avoid misleading extrapolation.
