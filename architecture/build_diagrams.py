"""Regenerate the architecture diagrams (pure SVG, standard library only).

    python architecture/build_diagrams.py

The diagrams describe the private system at an architectural level only: no
hostnames, credentials, account identifiers, table contents or portfolio data.
"""

from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "demo"))

from ozc_demo.charts import (  # noqa: E402
    ACCENT, BG, FAINT, LINE, MUTED, NEG, POS, SURFACE, TEXT, WARN, line, rect, svg, text,
)

VIOLET, TEAL = "#b48cff", "#4fd1c5"


def arrow_defs() -> str:
    return ('<defs><marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" '
            f'orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="{MUTED}"/></marker></defs>')


def arrow(x1, y1, x2, y2, color=MUTED, dash=None):
    d = f' stroke-dasharray="{dash}"' if dash else ""
    return (f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" stroke-width="1.6"{d} '
            f'marker-end="url(#arrow)"/>')


def column(x, y, w, title, color, items, sub=None, item_h=34, gap=8):
    h = 54 + (len(items)) * (item_h + gap) + (18 if sub else 0)
    out = [rect(x, y, w, h, SURFACE, rx=12, stroke=LINE), rect(x, y, w, 4, color, rx=2),
           text(x + 16, y + 30, title, 14, TEXT, weight=650)]
    yy = y + 46
    if sub:
        out.append(text(x + 16, y + 48, sub, 11, MUTED))
        yy += 16
    for item in items:
        out.append(rect(x + 12, yy, w - 24, item_h, BG, rx=7, stroke="#1c2836"))
        out.append(text(x + 24, yy + item_h / 2 + 4.5, item, 12, TEXT))
        yy += item_h + gap
    return out, h


def system_architecture() -> str:
    W, H = 1280, 722
    body = [arrow_defs(),
            text(28, 40, "OzaydinCapital — system architecture", 19, TEXT, weight=700),
            text(28, 62, "Evidence-first portfolio data platform: every number is derived from preserved source evidence, "
                         "and unknown inputs stay unknown.", 12.5, MUTED)]
    cols = [
        ("1  Sources", MUTED, ["Broker REST APIs", "Crypto exchange API", "PDF / XLSX statements", "Market prices & fund NAVs",
                               "ECB FX reference rates", "Benchmark & risk-free series", "Reviewed manual evidence"], "external, read-only"),
        ("2  Acquisition & ingestion", ACCENT, ["Source adapters", "Raw evidence preserved", "File & run provenance",
                                                 "Schema validation", "Normalization", "Identity resolution", "Deduplication"], "Python"),
        ("3  PostgreSQL core", TEAL, ["Canonical ledger", "Observed snapshots", "Securities & listings", "Prices & FX observations",
                                       "Benchmark series", "Valuation / perf. runs", "Alembic-versioned schema"], "SQLAlchemy · Alembic"),
        ("4  Derivation engines", POS, ["Cash & quantities", "Valuation (price/FX)", "FIFO cost basis & P&L", "TWR · MWR",
                                        "Risk & ratios", "Benchmarks & contribution", "Exposure & concentration"], "pure, versioned functions"),
        ("5  Serving & presentation", VIOLET, ["Currency-scoped views", "Read-only DB role", "FastAPI dashboard", "Curated JSON API",
                                               "Data-quality console", "Token-gated manual entry", "Human review of AI drafts"], "FastAPI · Jinja2"),
    ]
    gap = 15
    x, w = 28, (W - 56 - 4 * gap) / 5
    heights = []
    for title, color, items, sub in cols:
        parts, h = column(x, 88, w, title, color, items, sub)
        body += parts
        heights.append(h)
        x += w + gap
    mid = 88 + heights[0] / 2
    for i in range(4):
        x1 = 28 + (i + 1) * w + i * gap
        body.append(arrow(x1 + 1, mid, x1 + gap - 1, mid))
    # Automation and controls band
    by = 88 + max(heights) + 22
    body.append(rect(28, by, W - 56, 118, SURFACE, rx=12, stroke=LINE))
    body.append(rect(28, by, W - 56, 4, WARN, rx=2))
    body.append(text(44, by + 30, "Automation, quality and delivery controls", 14, TEXT, weight=650))
    chips = ["Scheduled refresh cycles", "Isolated retries & cursors", "Blocking quality gates", "Run lineage & fingerprints",
             "CI: merge gate + PostgreSQL jobs", "Manually authorized deploys", "Backups before writes"]
    cx, cy = 44, by + 50
    for c in chips:
        cw = len(c) * 6.7 + 26
        if cx + cw > W - 44:
            cx, cy = 44, cy + 34
        body.append(rect(cx, cy, cw, 26, BG, rx=13, stroke="#3a3220"))
        body.append(text(cx + 13, cy + 17, c, 11.5, TEXT))
        cx += cw + 10
    # Principles footer
    fy = by + 140
    principles = [("Unknown ≠ zero", "missing price, FX or cost stays NULL + reason"),
                  ("Observed ≠ calculated", "broker evidence kept apart from derivations"),
                  ("One run, one currency", "completed runs selected per reporting currency"),
                  ("Least privilege", "read-only dashboard; gated append-only writes")]
    pw = (W - 56 - 3 * 14) / 4
    for i, (k, v) in enumerate(principles):
        px = 28 + i * (pw + 14)
        body.append(rect(px, fy, pw, 70, SURFACE, rx=10, stroke=LINE))
        body.append(text(px + 14, fy + 26, k, 13, ACCENT, weight=650))
        body.append(text(px + 14, fy + 48, v, 10.6, MUTED))
    body.append(text(W - 28, H - 14, "Architectural overview only — no infrastructure details, identifiers or data.", 10.5, FAINT, "end"))
    return svg(W, H, body, "OzaydinCapital system architecture")


def data_lifecycle() -> str:
    W, H = 1280, 330
    body = [arrow_defs(), text(28, 40, "Financial data lifecycle", 19, TEXT, weight=700),
            text(28, 62, "From source evidence to a published, auditable figure. A stage that cannot prove its inputs blocks "
                         "the figure instead of estimating it.", 12.5, MUTED)]
    stages = [("Acquire", ACCENT, ["API pulls &", "statement intake"]),
              ("Preserve", ACCENT, ["raw payloads,", "file provenance"]),
              ("Normalize", TEAL, ["identities, event", "types, currencies"]),
              ("Reconcile", TEAL, ["ledger vs broker", "snapshots & cash"]),
              ("Value", POS, ["eligible prices,", "point-in-time FX"]),
              ("Measure", POS, ["cost basis, P&L,", "returns, risk"]),
              ("Gate", WARN, ["quality checks,", "completeness"]),
              ("Publish", VIOLET, ["serving views,", "dashboard & API"])]
    n = len(stages)
    gap = 18
    bw = (W - 56 - (n - 1) * gap) / n
    for i, (name, color, desc) in enumerate(stages):
        x = 28 + i * (bw + gap)
        body.append(rect(x, 96, bw, 130, SURFACE, rx=12, stroke=LINE))
        body.append(rect(x, 96, bw, 4, color, rx=2))
        body.append(f'<circle cx="{x + 26:.1f}" cy="{130}" r="13" fill="{BG}" stroke="{color}" stroke-width="1.5"/>')
        body.append(text(x + 26, 134.5, str(i + 1), 12, color, "middle", weight=700))
        body.append(text(x + 46, 135, name, 14.5, TEXT, weight=650))
        for j, d in enumerate(desc):
            body.append(text(x + 16, 172 + j * 18, d, 11.5, MUTED))
        if i < n - 1:
            body.append(arrow(x + bw + 2, 161, x + bw + gap - 2, 161))
    body.append(rect(28, 248, W - 56, 52, BG, rx=10, stroke=LINE))
    body.append(text(44, 279, "Blocked, not guessed:", 12.5, NEG, weight=650))
    body.append(text(196, 279, "stale price → position unvalued · missing FX route → conversion unknown · "
                               "unexplained quantity → cost basis blocked · incomplete flows → return window blocked",
                     12, MUTED))
    return svg(W, H, body, "Financial data lifecycle")


def ai_integration() -> str:
    W, H = 1280, 560
    body = [arrow_defs(), text(28, 40, "AI in OzaydinCapital — two distinct roles", 19, TEXT, weight=700),
            text(28, 62, "AI accelerates engineering and assists data entry. It never computes, approves or commits a financial figure.",
                 12.5, MUTED)]
    # Lane A
    body.append(rect(28, 84, W - 56, 196, SURFACE, rx=12, stroke=LINE))
    body.append(rect(28, 84, 6, 196, ACCENT, rx=3))
    body.append(text(50, 112, "A  AI-assisted software development", 14.5, TEXT, weight=650))
    body.append(text(50, 132, "Coding agents work under a written cross-agent contract; humans own merges and production.", 11.5, MUTED))
    lane_a = [("Coding agents", ["Claude Code, Codex,", "ChatGPT, Cursor"]),
              ("Repo contract", ["AGENTS.md, skills,", "status discipline"]),
              ("Pull request", ["tests, review,", "independent QA"]),
              ("CI gates", ["merge gate, PostgreSQL", "integration jobs"]),
              ("Human approval", ["merge controller,", "manual deploy"])]
    bw = 212
    for i, (k, d) in enumerate(lane_a):
        x = 50 + i * (bw + 26)
        body.append(rect(x, 150, bw, 110, BG, rx=10, stroke="#1c2836"))
        body.append(text(x + 16, 180, k, 13.5, ACCENT if i < 4 else WARN, weight=650))
        for j, t in enumerate(d):
            body.append(text(x + 16, 206 + j * 18, t, 11.5, MUTED))
        if i < 4:
            body.append(arrow(x + bw + 2, 205, x + bw + 24, 205))
    # Lane B
    by = 300
    body.append(rect(28, by, W - 56, 236, SURFACE, rx=12, stroke=LINE))
    body.append(rect(28, by, 6, 236, POS, rx=3))
    body.append(text(50, by + 28, "B  AI-facing interfaces of the application", 14.5, TEXT, weight=650))
    body.append(text(50, by + 48, "Assistants read curated data and prepare drafts; deterministic services and a human decide.", 11.5, MUTED))
    nodes = [(50, by + 70, 230, "AI assistant", ["API client / read-only", "MCP Bridge"], POS),
             (330, by + 70, 250, "Read-only agent API", ["positions, performance,", "valuation, data quality"], ACCENT),
             (330, by + 156, 250, "Activity intake service", ["schema-validated draft,", "preview, no commit right"], ACCENT),
             (630, by + 156, 250, "Human review", ["dashboard screen, bound to", "draft version + preview"], WARN),
             (930, by + 156, 290, "Canonical ledger", ["append-only commit, then", "deterministic re-derivation"], TEAL),
             (630, by + 70, 590, "Deterministic engines", ["valuation, cost basis, returns and risk are pure, versioned code —",
                                                            "no language model in the calculation path"], TEAL)]
    for x, y, w, k, d, color in nodes:
        body.append(rect(x, y, w, 74, BG, rx=10, stroke="#1c2836"))
        body.append(text(x + 14, y + 24, k, 13, color, weight=650))
        for j, t in enumerate(d):
            body.append(text(x + 14, y + 44 + j * 16, t, 11, MUTED))
    body.append(arrow(282, by + 104, 328, by + 104))
    body.append(arrow(282, by + 120, 328, by + 186))
    body.append(arrow(582, by + 193, 628, by + 193))
    body.append(arrow(882, by + 193, 928, by + 193))
    body.append(arrow(1075, by + 155, 1075, by + 146, MUTED))
    body.append(text(W - 28, H - 10, "MCP: read-only Bridge operational; separate intake adapter planned. Architectural view only.",
                     10.5, FAINT, "end"))
    return svg(W, H, body, "AI integration in OzaydinCapital")


def main() -> None:
    for name, build in (("system-architecture.svg", system_architecture), ("data-lifecycle.svg", data_lifecycle),
                        ("ai-integration.svg", ai_integration)):
        (HERE / name).write_text(build(), encoding="utf-8")
        print(f"wrote architecture/{name}")


if __name__ == "__main__":
    main()
