# Contributions

OzaydinCapital is a collaboratively developed portfolio analytics platform. This document highlights Emir Özaydin's individual contributions and technical focus within the broader project.

## Emir Özaydin

**Role:** Co-founder & Developer — financial analytics, data engineering, portfolio accounting and AI-assisted automation.

| Area | Contributions |
| --- | --- |
| Broker and statement data engineering | Multi-account broker API infrastructure (per-account sources, parser integrity for fills, dividends and wallet impacts); a native PDF statement reader with a separate statement-accuracy validator; statement intake from a document inbox into the refresh cycle |
| Account lifecycle and broker migration | Dated account entry and retirement that flow through lots, performance, contribution and portfolio analytics; read-only migration reconciliation and a staged, gated migration plan |
| Cost basis and corporate actions | FIFO continuity across corporate actions, unknown-cost lots, evidence-based spin-off and rights-subscription allocations, fund-liquidation payouts |
| Pricing and FX reliability | Session-aware price staleness, hard FX age windows, exchange close calendars, benchmark and risk-free series adapters |
| Performance certification | Live-start boundary for certified returns, per-account return-window certification, migration transition periods that never chain returns across a break, independent financial oracle tests |
| Data quality and reconciliation | Automatic PASS/WARN/FAIL data-quality controls per broker and portfolio, materiality rules for reconciliation differences, diagnostic tooling that explains lot-engine and valuation results |
| Delivery | Self-hosted hybrid CI runner setup, production releases under explicit approval and backup gates, enabling the AI activity-intake workflow in production |

## How the work was done

Development leverages AI coding agents, including Claude Code and Codex, alongside structured requirements, automated testing, independent reviews and human-controlled deployment decisions.

## Project-level figures

Architecture diagrams, methodology and "Project scale" metrics in this repository describe the whole project, not the
work of one person.
