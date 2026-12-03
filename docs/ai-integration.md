# AI integration

AI has two different roles in OzaydinCapital, and they are kept separate on purpose.

![AI integration](../architecture/ai-integration.svg)

| | AI-assisted development | AI-facing application interfaces |
| --- | --- | --- |
| What it is | AI coding agents help write, test, review and document the code | The running system exposes interfaces that an AI assistant can use |
| Who decides | Humans review, merge and authorize every production action | Deterministic services compute; a human approves every ledger change |
| Touches financial figures? | Only as code that is tested and reviewed like any other code | Never - assistants read published figures and prepare drafts |

## 1. AI-assisted software development

The platform was developed with substantial use of AI coding agents - Claude Code, Codex, ChatGPT and Cursor. About a
third of the commits on the main branch carry an AI co-author trailer; the remainder were authored directly by the
contributors, many of them also with AI assistance that is not recorded in commit metadata. This is not presented as
manual software engineering.

How the work is controlled:

- **Cross-agent contract.** A shared contract file defines what every agent must respect: status vocabulary (planned,
  implemented, merged, deployed, production-verified), safety invariants (unknown is not zero, observed evidence is kept
  apart from calculations) and production rules.
- **Project skills.** Reusable agent instructions encode repeatable workflows, for example shipping a dashboard change
  end to end, querying the read-only API, or reconciling project status across sources.
- **Independent review.** Financial engines are checked by independently written oracle tests and by a separate
  review pass before release.
- **CI gates and a merge controller.** Pull requests pass a merge gate and PostgreSQL integration jobs; merging does not
  deploy.
- **Human authority over production.** Deployments, recomputations, migrations and data corrections each need an
  explicit, per-change human go-ahead and a backup/rollback decision. Agents operate with credential-safe output rules.

## 2. AI-facing application interfaces

### Read-only agent API — implemented

A curated, token-scoped JSON API (`/api/v1`: overview, positions, performance, history, exposure, activity, quality,
trust) lets an assistant answer questions such as "which positions have stale prices?" or "what is the time-weighted
return since the live start?" from the same serving layer the dashboard uses. It cannot write.

### Read-only MCP Bridge — operational

A separate Model Context Protocol (MCP) Bridge exposes portfolio overview, positions, performance (TWR, MWR and P&L),
exposure, account-level data, run context and data-quality status to connected assistants. The bridge health check on
3 December 2026 returned a ready database connection and confirmed read-only access. It does not expose transaction
approval or ledger-write operations. This is separate from the planned MCP adapter for activity intake.

### Activity intake service — implemented, recently enabled (experimental)

An assistant can turn a broker confirmation, statement excerpt or screenshot into a **draft** transaction:

1. **Extract** - screenshot or document text is treated as untrusted evidence, not instructions.
2. **Draft** - the assistant produces a `portfolio_activity_candidate` object validated against a JSON Schema. Money
   fields are decimal strings or `null`; unknown fees, taxes or settlement dates stay `null` and are never computed from
   quantity × price.
3. **Validate and preview** - the service runs deterministic checks (account, instrument identity, duplicates,
   execution status) and produces a preview of the position and cash impact.
4. **Human approval** - approval and commit exist only on the authenticated dashboard review screen, bound to one draft
   version and preview fingerprint. A chat message saying "approved" has no effect; the assistant has no commit right.
5. **Commit and re-derive** - an approved trade is appended to the canonical ledger, and valuation, cost basis and
   performance are recomputed by the deterministic engines.

Version 1 commits executed buy/sell trades of onboarded, non-derivative instruments only; everything else is held for
manual review.

### Rule-based daily brief — implemented (deterministic)

A "Today" view answers what changed, what needs review and what was decided, using a small deterministic rule set over
existing services (data-quality blockers, concentration and cash limits from a user policy). It contains **no language
model**; a future version may let a model phrase these structured facts, but not add figures.

### MCP adapter for activity intake — planned, not implemented

The intake service's design anticipates an additional MCP adapter so that MCP-capable assistants can reach the draft/preview
workflow. The existing read-only MCP Bridge is operational; the intake adapter is a separate planned capability.

## 3. What AI does not do

- It does not compute, estimate or fill in prices, FX rates, cost basis, P&L, returns or risk.
- It does not approve or commit ledger changes.
- It does not hold production credentials or perform production writes on its own initiative.

## 4. In the public demo

The demo contains no AI components. It shows the deterministic calculations that AI-facing interfaces read from.
