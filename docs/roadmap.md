# Roadmap and status

Status reflects the private project's repository and the contributors' release records as of **November 2026**. The
categories follow the project's own discipline: code that exists is not the same as code that is merged, deployed and
verified in production. Read-only MCP Bridge health and access mode were checked on 3 December 2026.

## 1. Implemented and operational

| Capability | Notes |
| --- | --- |
| Multi-source ingestion | Broker REST APIs, crypto exchange API, PDF and XLSX statements, public fund NAVs, ECB reference rates |
| Canonical ledger and identity model | Provider instruments mapped to canonical securities; unresolved identity is explicit |
| Multi-currency valuation | EUR, USD and TRY reporting currencies; point-in-time price and FX selection with route search |
| FIFO cost basis and P&L | Realized, unrealized, income; transaction-date FX for mixed-currency cost |
| Corporate actions | Evidence-based spin-off allocations, rights subscriptions, FIFO continuity across actions |
| Time- and money-weighted returns | Per scope, from an accepted live-start date |
| Exposure and concentration | Classification coverage, multi-dimension exposure, HHI and effective holdings |
| Dashboard and JSON API | Overview, accounts, positions, performance, exposure, activity, analytics, quality pages; curated `/api/v1` |
| Read-only MCP Bridge | Operational bridge for assistant access to portfolio analytics and data-quality information; read-only health check verified |
| Data-quality gates and reconciliation | Blocking gates before publication; ledger vs snapshot reconciliation queue |
| Refresh automation | Scheduled, source-isolated refresh cycles with gated cursor advancement |
| CI and controlled delivery | Merge gate, offline regression, PostgreSQL jobs; manually authorized deployment |

## 2. Implemented but experimental or early

| Capability | Why it is not yet "operational" |
| --- | --- |
| Realized risk engine (volatility, drawdown, Sharpe, Sortino, beta, tracking error, information ratio) | Engine and publication are implemented; certified return history since the live start is still short, and production risk-free series assignment is pending confirmation |
| Benchmark and risk-free data | Registry, providers and calculations implemented; production benchmark assignment to be confirmed |
| Contribution analysis | Whole-portfolio scope only; account and sub-portfolio scopes are served as unavailable |
| AI activity intake | Enabled in production in November 2026; version 1 limited to executed buy/sell of onboarded instruments |
| Economic (look-through) exposure | Engine and quality checks implemented; read-only API disabled by default |
| Daily brief rules | Data-quality and policy rules live; NAV-move explanation rule still in demo mode |

## 3. Under development

| Capability | State |
| --- | --- |
| Brinson-style performance attribution | Draft pull request; not merged |
| Price and FX freshness controls | Local work in progress |
| Additional statement readers | Real-document acceptance testing with recorded limitations |

## 4. Planned, not implemented

| Capability | Notes |
| --- | --- |
| Tail risk and scenarios | Value-at-Risk, expected shortfall, stress scenarios, correlation analysis (labels exist in the presentation layer; no engine) |
| Factor model | Factor exposures and factor-based attribution |
| Fund look-through holdings | Holdings-level look-through for funds and ETFs |
| MCP adapter for activity intake | Additional draft/preview access, separate from the operational read-only MCP Bridge |
| Second market-data provider | Only with explicit provenance; no silent substitution |
| Operational hardening | Tracked deployment script, automated grant application, restore drills, dead-man monitoring |

## Showcase repository roadmap

- Keep the demo independent of production code; extend it only with methods that are implemented in production or
  clearly labelled as demo-only.
- Refresh the status tables and the "Project scale" metrics in the README each quarter, or when a capability changes
  category.
- Consider a static GitHub Pages rendering of the demo output once the repository is public (see the review notes).
