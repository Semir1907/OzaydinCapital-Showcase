# OzaydinCapital

**Portfolio analytics platform for multi-asset, multi-currency investing - performance and risk measurement, financial
data engineering and AI-assisted automation.**

**Emir Özaydin** - Co-founder & Developer

![Python](https://img.shields.io/badge/Python-3.11-3776AB?logo=python&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-4169E1?logo=postgresql&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-dashboard%20%26%20API-009688?logo=fastapi&logoColor=white)
![Demo tests](https://img.shields.io/badge/demo%20tests-32%20passing-46c25a)

![Portfolio overview dashboard rendered from synthetic data](screenshots/dashboard-overview.svg)

> Public showcase of a private project: documentation, architecture and a runnable demo on **synthetic data only**. No
> production code, real portfolio data or infrastructure details are included.

## Overview

OzaydinCapital consolidates a portfolio held across broker APIs, a crypto exchange and PDF/XLSX statements, in EUR, USD
and TRY, into one PostgreSQL ledger. From that ledger it derives valuation, cost basis, P&L, time- and money-weighted
returns, risk, benchmark comparison and exposure, and serves them through a FastAPI dashboard and JSON API.

Design principle, as in fund administration: **every figure is traceable to source evidence and reproducible - and a
missing price, FX rate or cost is reported as unknown, never as zero.**

| Area | What the project demonstrates |
| --- | --- |
| Quantitative finance | TWR/MWR, Sharpe, Sortino, drawdown, beta, tracking error, information ratio on calendar-day return series |
| Portfolio management | Multi-currency valuation, FIFO cost basis, realized/unrealized P&L, benchmarking, allocation and concentration |
| Financial analytics | P&L contribution, exposure by asset class, currency, region and issuer, data-quality certification of returns |
| Data engineering | Broker API and PDF/XLSX ingestion, canonical ledger, reconciliation, point-in-time market data |
| AI integration and automation | AI-assisted development, read-only MCP Bridge and agent API, human-approved AI transaction drafting, scheduled refresh |

## Key financial capabilities

| Capability | Method highlights |
| --- | --- |
| Multi-currency valuation | Point-in-time prices and FX, route search across currency pairs, stale inputs block instead of estimating |
| Cost basis and P&L | FIFO lots with fees in cost, realized / unrealized / income, transaction-date FX, evidence-based corporate actions |
| Returns | Daily chain-linked time-weighted return per portfolio and account; money-weighted return (XIRR, ACT/365F) |
| Risk-adjusted performance | Volatility, drawdown depth and duration, Sharpe and Sortino against a per-currency risk-free series |
| Benchmarking | Blended benchmarks, active return, beta, correlation, tracking error, information ratio |
| Exposure and concentration | Named denominators, HHI and effective number of holdings, contribution with an explicit unexplained residual |
| Reconciliation and data quality | Ledger vs broker snapshots, blocking quality gates, run lineage |

Formulas, conventions and limitations: [Financial methodology](docs/financial-methodology.md).

## Dashboard previews (synthetic data)

<table>
<tr>
<td width="50%"><img src="screenshots/performance.svg" alt="Cumulative time-weighted return versus benchmark"></td>
<td width="50%"><img src="screenshots/risk-dashboard.svg" alt="Risk metrics dashboard"></td>
</tr>
<tr>
<td width="50%"><img src="screenshots/allocation.svg" alt="Asset allocation and concentration"></td>
<td width="50%"><img src="screenshots/monthly-returns.svg" alt="Monthly returns heatmap"></td>
</tr>
</table>

## Architecture and data engineering

![System architecture](architecture/system-architecture.svg)

Source adapters preserve raw broker, statement and market data with provenance; ingestion normalizes it into one event
taxonomy and canonical security identities; pure, versioned Python engines derive valuation, P&L, returns, risk and
exposure; currency-scoped views are served to the dashboard through a read-only database role. Scheduled refresh cycles
retry sources in isolation, and quality gates must pass before results are published.

Details: [Architecture](docs/architecture.md) (including the data lifecycle) · [Technology stack](docs/technology-stack.md).

## AI integration

![AI integration](architecture/ai-integration.svg)

- **AI-assisted development** - built with AI coding agents (Claude Code, Codex, ChatGPT, Cursor) under written
  contracts, tests, CI gates and human review; humans approve every merge and production action.
- **Read-only MCP integration** - an operational Model Context Protocol (MCP) Bridge gives connected assistants access
  to portfolio overview, positions, performance, exposure, accounts and data-quality information without write access.
- **AI-assisted activity intake** - assistants can draft schema-validated transactions for human approval through a
  separate workflow. An MCP adapter for that intake workflow is planned. No language model calculates financial figures.

Details: [AI integration](docs/ai-integration.md).

## Technology stack

| Area | Technologies |
| --- | --- |
| Core | Python 3.11, `decimal` for deterministic money arithmetic |
| Data | PostgreSQL 16, SQLAlchemy, Alembic (89 migrations), psycopg, role-based access |
| Web | FastAPI, Jinja2, HTMX, server-rendered SVG charts |
| Integrations | REST APIs (httpx), PDF/XLSX parsing, ECB and fund NAV data |
| Quality and delivery | pytest (380+ test modules), 10 GitHub Actions workflows, approval-gated deployments |
| AI | Claude Code, Codex, ChatGPT, Cursor, agent skills, token-scoped agent API, read-only MCP Bridge |

## Run the demo

Independent, simplified re-implementation of the core methods - Python 3.10+, standard library only, no credentials.

```bash
git clone https://github.com/Semir1907/OzaydinCapital-Showcase.git
cd OzaydinCapital-Showcase
python3 demo/run_demo.py             # report + regenerated charts
python3 demo/run_demo.py --check     # verify against examples/expected_output.json
python3 -m unittest discover -s tests
```

| NAV | Economic P&L | TWR | MWR (ann.) | Benchmark | Volatility | Sharpe | Sortino | Max drawdown |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| €147,977 | €18,977 | +14.48% | +15.47% | +14.22% | 12.55% | 0.95 | 1.43 | −8.55% |

Synthetic portfolio, 2025, EUR base. [Sample report](examples/sample_report.md) · [Demo guide](demo/README.md)

## Status

| | |
| --- | --- |
| **In production** | Ingestion, canonical ledger, multi-currency valuation, FIFO cost basis and P&L, corporate actions, TWR/MWR, exposure, dashboard and API, read-only MCP Bridge, quality gates |
| **Early / experimental** | Risk and benchmark engine, contribution analysis, AI activity intake, look-through exposure |
| **In development** | Brinson-style attribution, price/FX freshness controls |
| **Planned** | VaR / expected shortfall and scenarios, factor model, MCP adapter for transaction intake |

Project scale (whole project, Jul-Nov 2026): 850+ commits, ~900 Python files, 380+ test modules, 89 database migrations.
Details: [Roadmap and status](docs/roadmap.md).

## Development focus

**Emir Özaydin** Led multi-broker data engineering, portfolio accounting,
corporate-action handling, pricing and FX reliability, performance certification and automated data-quality controls.
[Individual contributions and project scope](docs/contributions.md).

## Disclaimer

All data, instruments and figures in this repository are synthetic. This is a technical portfolio piece, not investment
advice; the demo is not the production implementation.
