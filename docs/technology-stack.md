# Technology stack

Only technologies verified in the private repository (dependency files, CI workflows, source code) are listed. The
public demo deliberately uses the Python standard library only.

## Core platform

| Area | Technology | How it is used |
| --- | --- | --- |
| Language | Python 3.11 | Ingestion, calculation engines, automation, web application |
| Numerics | `decimal` with pinned contexts | Deterministic money, quantity and FX arithmetic; identical inputs produce identical outputs |
| Database | PostgreSQL 16 | Canonical ledger, observed snapshots, market data, calculation runs, serving views |
| ORM and migrations | SQLAlchemy, Alembic (89 revisions) | Pipeline writes; versioned, reviewable schema evolution with a single-head rule |
| Database driver | psycopg 3 | Dashboard query modules over named serving views |
| Access control | PostgreSQL roles and grants | Separate read-only dashboard role and insert-only admin role |
| Web framework | FastAPI, Uvicorn | HTML dashboard, curated `/api/v1` JSON API, health and readiness endpoints |
| Templating | Jinja2, HTMX partials | Server-rendered pages; clean and audit modes over the same data contract |
| Charts | Server-generated SVG | Performance curves, allocation views and treemaps without a client-side charting framework |

## Data integration

| Source type | Implementation |
| --- | --- |
| Broker and exchange REST APIs | `httpx` clients, signed requests where required, paginated history backfills |
| PDF statements | `pdfplumber` (text layer and word coordinates) and `pypdf`; layout-tested readers with validate-only modes |
| XLSX statements | Structured statement adapters with reconciliation against PDF evidence |
| Market data | Exchange price providers, public fund NAV publications, ECB reference FX rates, benchmark and risk-free series providers |
| Document inbox | Google Drive API, read-only, for statement intake |
| Contracts | JSON Schema and OpenAPI definitions for the AI activity-intake interface |

## Engineering practice

| Practice | Evidence |
| --- | --- |
| Automated tests | 380+ pytest modules: unit tests for pure engines, contract tests, PostgreSQL integration tests, independent "oracle" re-implementations for financial math |
| Continuous integration | 10 GitHub Actions workflows, including a merge gate, full offline regression, PostgreSQL integration jobs and an isolated HTTP smoke test |
| Delivery | Merge does not deploy; production deployment is a manually dispatched, separately authorized workflow, preceded by a backup and followed by read-only verification |
| Documentation | Architecture, data model, methods specifications per analytics package, runbooks and decision records kept in the repository |
| Status discipline | "Planned → implemented → merged → deployed → production-verified" are tracked as distinct states |

## AI tooling

| Tool | Role |
| --- | --- |
| Claude Code, Codex, ChatGPT, Cursor | AI coding agents used for implementation, review and documentation under human direction |
| Agent skills | Project-specific instructions for safe, repeatable agent workflows (dashboard changes, read-only API queries, activity drafting, project-status reconciliation) |
| Agent API | Token-scoped, read-only JSON endpoints that assistants can query |
| Model Context Protocol (MCP) Bridge | Operational read-only assistant access to portfolio analytics and data quality; separate from planned transaction-intake adapter |

See [AI integration](ai-integration.md) for the boundary between AI-assisted development and AI features.

## Public demo

| Component | Technology |
| --- | --- |
| Calculations | Python 3.10+ standard library (`decimal`, `dataclasses`, `math`, `csv`) |
| Charts | Hand-written SVG generator, no third-party packages |
| Tests | `unittest` (also runnable with pytest) |
