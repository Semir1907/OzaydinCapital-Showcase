# Architecture

This document describes the private OzaydinCapital system at an architectural level. It names components and design
rules, not hosts, credentials, schemas in full, or data.

![System architecture](../architecture/system-architecture.svg)

## Design goals

1. **Traceability** - every published figure can be traced back to the source evidence and the calculation run that
   produced it.
2. **Honesty about gaps** - unknown inputs produce unknown outputs with a reason code. A partial total is labelled as
   partial, never presented as the whole portfolio.
3. **Reproducibility** - calculation engines are pure functions with pinned numeric contexts and semantic versions; a
   change in method forces recomputation instead of silently mixing old and new numbers.
4. **Least privilege** - the dashboard reads serving views through a read-only database role. Writes happen in the
   pipeline or through narrow, token-gated, append-only paths.

## Layers

| Layer | Responsibility | Key design decisions |
| --- | --- | --- |
| Acquisition | Fetch broker and exchange APIs, discover statement files, pull market and reference data | Raw responses and files are preserved with provenance before any interpretation |
| Ingestion | Validate shape, normalize instruments and events, deduplicate, project canonical event subtypes | One event taxonomy across sources; unresolved identities and unmapped events are explicit states |
| Identity | Separate provider instruments from canonical securities and listings | A security held at two brokers is one economic exposure; mapping is evidence-based, never fuzzy-matched silently |
| Ledger and snapshots | Canonical activity plus *observed* broker snapshots | Observed facts are stored apart from calculated values; the engine cannot consume its own output as evidence |
| Derivation | Quantities, cash, valuation, cost basis, P&L, returns, risk, benchmarks, contribution, exposure | Pure functions over loaded inputs; each run records its inputs' fingerprint and calculation version |
| Automation | Plan refresh windows per source, retry failures in isolation, run quality gates, advance cursors | A cursor advances only when the run that consumed it is complete and gated |
| Serving | Currency-scoped views: current run context, portfolio summary, positions, performance, data quality | There is no global "latest run": selection is per reporting currency, and performance is selected through its valuation anchor |
| Presentation | FastAPI HTML dashboard and curated `/api/v1` JSON | Templates never recompute financial figures; "clean" and "audit" views share one data contract |

## Run model

```text
valuation run (date, reporting currency, calculation version, input fingerprint)
    └── performance run anchored to exactly that valuation run
            └── analytics publications (returns, risk, contribution, concentration) with lineage
```

- Only **completed** runs are eligible for serving, ordered deterministically (valuation date, completion time,
  identifier).
- A performance run attached to a superseded valuation stays in history but is never served as current.
- If valuation exists without matching performance, the dashboard shows a valuation-only state instead of borrowing
  performance from another run.

## Data-authority rules

- A broker snapshot may supply *quantities*; only an eligible live observation may supply *monetary marks*.
- Each account either expects a cash balance or explicitly declares cash not applicable - which produces no numeric zero.
- An unpriced or unmapped position stays visible with `NULL` monetary fields and an incomplete status.
- Broker-reported P&L is shown only when the broker snapshot is complete, single-currency and quantity-consistent with
  the valuation; otherwise it is `NULL`, and the independently derived P&L remains a separate field.

## Security model

| Concern | Control |
| --- | --- |
| Dashboard reads | Dedicated read-only database role on named serving views; the app refuses to fall back to the write-capable role |
| Schema drift | Application engines compare the connected database's migration revision with the code's head before serving |
| Manual corrections | Token-gated admin role with insert-only grants on the provenance and canonical rows it needs; no update or delete |
| AI-drafted transactions | Drafts are untrusted; approval and commit happen only on the authenticated review screen, bound to a draft version and preview fingerprint |
| Secrets | Environment-provided, never committed; credential-safe output rules for humans and agents |
| Production changes | Deployments, recomputations and migrations need an explicit, per-change human authorization and a backup/rollback decision |

## Data lifecycle

![Financial data lifecycle](../architecture/data-lifecycle.svg)

- **Heterogeneous sources** - JSON APIs, coordinate-based PDF statement parsing, XLSX exports, fund NAV publications and
  ECB reference rates, normalized into one event taxonomy (trades, cash flows, dividends, fees, FX conversions,
  transfers, corporate actions).
- **Identity resolution** - provider instruments are mapped to canonical securities and listings; an unresolved identity
  is an explicit state, not a guess.
- **Idempotent refresh** - cursors advance only after a successful, gated run; a failing source is retried in isolation
  without blocking the others.
- **Point-in-time correctness** - valuation uses only prices and FX observed on or before the valuation date; a revision
  to market data invalidates the dependent calculation runs.

## What the public demo mirrors

The [demo](../demo/README.md) reproduces the *shape* of this design in a few hundred lines of standard-library Python:
a ledger replayed day by day, point-in-time prices and FX with staleness limits, FIFO lots, scope-dependent external
flows, pure return/risk functions, and a NAV that becomes unknown - not smaller - when an input is missing. It has no
database, scheduler, web layer or source adapters.
