"""Dependency-free SVG charts in a consistent dark dashboard style.

The SVGs contain no scripts, external references, fonts or metadata - only
geometry and text computed from the synthetic analysis result.
"""

from __future__ import annotations

from datetime import date
import math
from html import escape

BG, SURFACE, LINE, LINE_SOFT = "#0a0f15", "#10171f", "#213040", "#19242f"
TEXT, MUTED, FAINT = "#e7edf3", "#9aa7b4", "#6b7886"
ACCENT, POS, NEG, WARN = "#5ea8ff", "#46c25a", "#ff8078", "#dca63d"
PALETTE = ["#5ea8ff", "#46c25a", "#dca63d", "#b48cff", "#4fd1c5", "#ff8078", "#8b98a5"]
FONT = "Inter, -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif"
MONO = "ui-monospace, SFMono-Regular, Menlo, Consolas, monospace"
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def pct(x: float | None, places: int = 1, sign: bool = False) -> str:
    if x is None:
        return "n/a"
    return f"{x * 100:{'+' if sign else ''}.{places}f}%"


def money(x: float, ccy: str = "EUR") -> str:
    symbol = {"EUR": "€", "USD": "$"}.get(ccy, "")
    sign = "-" if x < 0 else ""
    return f"{sign}{symbol}{abs(x):,.0f}"


def num(x: float | None, places: int = 2) -> str:
    return "n/a" if x is None else f"{x:.{places}f}"


def text(x, y, s, size=13, fill=TEXT, anchor="start", weight=400, family=FONT, extra=""):
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-family="{family}" font-size="{size}" fill="{fill}" '
            f'text-anchor="{anchor}" font-weight="{weight}"{extra}>{escape(str(s))}</text>')


def rect(x, y, w, h, fill, rx=0, stroke=None, extra=""):
    s = f' stroke="{stroke}"' if stroke else ""
    return f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx}" fill="{fill}"{s}{extra}/>'


def line(x1, y1, x2, y2, stroke=LINE, width=1, dash=None):
    d = f' stroke-dasharray="{dash}"' if dash else ""
    return f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{stroke}" stroke-width="{width}"{d}/>'


def svg(width: int, height: int, body: list[str], title: str) -> str:
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" '
            f'role="img" aria-label="{escape(title)}">\n<title>{escape(title)}</title>\n'
            + rect(0, 0, width, height, BG, rx=14) + "\n" + "\n".join(body) + "\n</svg>\n")


def _scale(lo, hi, a, b):
    span = (hi - lo) or 1.0
    return lambda v: a + (v - lo) / span * (b - a)


def _nice_ticks(lo: float, hi: float, n: int = 5) -> list[float]:
    raw = (hi - lo) / n
    mag = 10 ** math.floor(math.log10(raw)) if raw > 0 else 1
    step = min((m * mag for m in (1, 2, 2.5, 5, 10) if m * mag >= raw), default=raw)
    start = math.floor(lo / step) * step
    ticks, v = [], start
    while v <= hi + step * 0.001:
        if v >= lo - step * 0.001:
            ticks.append(round(v, 10))
        v += step
    return ticks


def line_panel(x, y, w, h, dates: list[date], series: list[tuple[str, list[float], str]], fmt=pct,
               zero_line=True, area_first=False, y_floor=None, y_ceil=None) -> list[str]:
    """Plot one or more series sharing an x axis of calendar dates."""
    body = []
    all_vals = [v for _, vals, _ in series for v in vals]
    lo, hi = min(all_vals), max(all_vals)
    if y_floor is not None:
        lo = min(lo, y_floor)
    if y_ceil is not None:
        hi = max(hi, y_ceil)
    pad = (hi - lo) * 0.08 or 0.01
    lo, hi = lo - pad, hi + pad
    if y_ceil is not None:
        hi = min(hi, y_ceil + pad * 0.3)
    left, right, top, bottom = x + 52, x + w - 12, y + 10, y + h - 26
    sx = _scale(0, len(dates) - 1, left, right)
    sy = _scale(lo, hi, bottom, top)
    for t in _nice_ticks(lo, hi, 5):
        yy = sy(t)
        body.append(line(left, yy, right, yy, LINE_SOFT))
        body.append(text(left - 8, yy + 4, fmt(t, 0), 11, FAINT, "end"))
    if zero_line and lo < 0 < hi:
        body.append(line(left, sy(0), right, sy(0), LINE, 1))
    seen = set()
    for i, d in enumerate(dates):
        if d.day == 1 or i == 0:
            key = (d.year, d.month)
            if key in seen:
                continue
            seen.add(key)
            xx = sx(i)
            body.append(line(xx, bottom, xx, bottom + 4, LINE))
            body.append(text(xx + 2, bottom + 18, MONTHS[d.month - 1], 11, FAINT))
    for idx, (_name, vals, color) in enumerate(series):
        pts = " ".join(f"{sx(i):.1f},{sy(v):.1f}" for i, v in enumerate(vals))
        if idx == 0 and area_first:
            base = sy(max(lo, min(0.0, hi)))
            body.append(f'<polygon points="{sx(0):.1f},{base:.1f} {pts} {sx(len(vals) - 1):.1f},{base:.1f}" '
                        f'fill="{color}" fill-opacity="0.14"/>')
        width = 2 if idx == 0 else 1.6
        body.append(f'<polyline points="{pts}" fill="none" stroke="{color}" stroke-width="{width}" stroke-linejoin="round"/>')
    return body


def legend(x, y, items: list[tuple[str, str]]) -> list[str]:
    body, cx = [], x
    for label, color in items:
        body.append(rect(cx, y - 9, 12, 3, color, rx=1))
        body.append(text(cx + 18, y - 3, label, 12, MUTED))
        cx += 30 + len(label) * 6.6
    return body


def card(x, y, w, h, title=None, subtitle=None) -> list[str]:
    body = [rect(x, y, w, h, SURFACE, rx=10, stroke=LINE)]
    if title:
        body.append(text(x + 18, y + 28, title, 14, TEXT, weight=600))
    if subtitle:
        body.append(text(x + 18, y + 46, subtitle, 11.5, MUTED))
    return body


def kpi(x, y, w, h, label, value, note=None, tone=TEXT) -> list[str]:
    body = [rect(x, y, w, h, SURFACE, rx=10, stroke=LINE),
            text(x + 14, y + 22, label.upper(), 10.5, MUTED, weight=600, extra=' letter-spacing="0.6"'),
            text(x + 14, y + 52, value, 22, tone, weight=650)]
    if note:
        body.append(text(x + 14, y + 72, note, 11, FAINT))
    return body


def hbars(x, y, w, items: list[tuple[str, float]], row=26, colors=PALETTE, label_w=120) -> list[str]:
    body = []
    top = max(v for _, v in items) or 1
    for i, (label, v) in enumerate(items):
        yy = y + i * row
        bw = (w - label_w - 64) * v / top
        body.append(text(x, yy + 13, label, 12, MUTED))
        body.append(rect(x + label_w, yy + 2, w - label_w - 64, 14, LINE_SOFT, rx=3))
        body.append(rect(x + label_w, yy + 2, max(bw, 1), 14, colors[i % len(colors)], rx=3))
        body.append(text(x + w, yy + 13, pct(v), 12, TEXT, "end", family=MONO))
    return body


def stacked_bar(x, y, w, h, items: list[tuple[str, float]], colors=PALETTE) -> list[str]:
    body, cx = [], x
    for i, (label, v) in enumerate(items):
        bw = w * v
        body.append(rect(cx, y, max(bw - 2, 0.5), h, colors[i % len(colors)], rx=3))
        if bw > 70:
            body.append(text(cx + 8, y + h / 2 + 4, f"{label} {pct(v, 0)}", 11.5, BG, weight=650))
        cx += bw
    return body


def _dates(result) -> list[date]:
    return [date.fromisoformat(d) for d in result["series"]["dates"]]


def performance_chart(result) -> str:
    s = result["series"]
    dates = _dates(result)
    p = [w - 1 for w in s["portfolio_wealth"]]
    b = [w - 1 for w in s["benchmark_wealth"]]
    W, H = 960, 400
    body = [text(24, 36, "Cumulative time-weighted return vs benchmark", 17, TEXT, weight=650),
            text(24, 58, "Daily calendar returns, flow-neutral, EUR base · synthetic data", 12, MUTED)]
    body += legend(W - 290, 64, [("Portfolio", ACCENT), ("60/40 benchmark", WARN)])
    body += line_panel(16, 76, W - 40, H - 92, dates, [("Portfolio", p, ACCENT), ("Benchmark", b, WARN)], area_first=True)
    body.append(text(W - 28, 36, f"Portfolio {pct(p[-1], 1, True)} · Benchmark {pct(b[-1], 1, True)}", 12.5, TEXT, "end", family=MONO))
    return svg(W, H, body, "Cumulative time-weighted return versus benchmark (synthetic data)")


def drawdown_chart(result) -> str:
    dates = _dates(result)
    dd = result["series"]["drawdown"]
    r = result["risk"]
    W, H = 960, 300
    body = [text(24, 36, "Drawdown from running peak", 17, TEXT, weight=650),
            text(24, 58, f"Max drawdown {pct(r['max_drawdown'])} (peak {r['max_drawdown_peak']}, trough {r['max_drawdown_trough']}, "
                         f"recovered {r['max_drawdown_recovered'] or 'not yet'})", 12, MUTED)]
    body += line_panel(16, 74, W - 40, H - 90, dates, [("Drawdown", dd, NEG)], area_first=True, y_ceil=0.0)
    return svg(W, H, body, "Portfolio drawdown (synthetic data)")


def allocation_chart(result) -> str:
    a = result["allocation"]
    c = result["concentration"]
    W, H = 960, 360
    body = [text(24, 36, "Allocation and concentration", 17, TEXT, weight=650),
            text(24, 58, "Weights state their denominator: share of NAV (incl. cash) or of invested assets", 12, MUTED)]
    body += card(16, 74, 452, H - 90, "Asset class", "Share of NAV")
    body += hbars(34, 136, 416, list(a["asset_class"].items()))
    body += card(484, 74, 460, H - 90, "Currency and region")
    body.append(text(502, 122, "Currency · share of NAV", 11.5, MUTED))
    body += stacked_bar(502, 132, 424, 26, list(a["currency"].items()))
    body.append(text(502, 188, "Region · share of invested assets", 11.5, MUTED))
    body += stacked_bar(502, 198, 424, 26, list(a["region"].items()), PALETTE[3:] + PALETTE[:3])
    body.append(line(502, 240, 926, 240, LINE_SOFT))
    body.append(text(502, 262, "Concentration \u00b7 invested assets, cash excluded", 11.5, MUTED))
    stats = [("HHI", num(c["hhi"], 3)), ("Effective holdings", num(c["effective_holdings"], 1)),
             ("Largest", pct(c["largest_weight"])), ("Top 5", pct(c["top5_weight"]))]
    for i, (k, v) in enumerate(stats):
        xx = 502 + i * 108
        body.append(text(xx, 288, k, 11, FAINT))
        body.append(text(xx, 312, v, 17, TEXT, weight=650, family=MONO))
    return svg(W, H, body, "Asset allocation and concentration (synthetic data)")


def monthly_heatmap(result) -> str:
    m = result["monthly_returns"]
    months = list(m["portfolio"].keys())
    rows = [("Portfolio", [m["portfolio"][k] for k in months]),
            ("Benchmark", [m["benchmark"][k] for k in months]),
            ("Active", [m["portfolio"][k] - m["benchmark"][k] for k in months])]
    W, H = 960, 250
    body = [text(24, 36, "Monthly returns", 17, TEXT, weight=650),
            text(24, 58, "Chain-linked daily returns per calendar month · active = portfolio minus benchmark", 12, MUTED)]
    cw, ch, x0, y0 = 66, 40, 118, 92
    for j, k in enumerate(months):
        body.append(text(x0 + j * cw + cw / 2, y0 - 10, MONTHS[int(k[5:]) - 1], 11.5, MUTED, "middle"))
    for i, (label, vals) in enumerate(rows):
        yy = y0 + i * (ch + 6)
        body.append(text(24, yy + ch / 2 + 5, label, 12.5, TEXT, weight=600))
        for j, v in enumerate(vals):
            alpha = min(abs(v) / 0.06, 1.0) * 0.75 + 0.12
            color = POS if v >= 0 else NEG
            body.append(rect(x0 + j * cw + 2, yy, cw - 4, ch, color, rx=5, extra=f' fill-opacity="{alpha:.2f}"'))
            body.append(text(x0 + j * cw + cw / 2, yy + ch / 2 + 4, pct(v, 1, True), 11, TEXT, "middle", weight=600, family=MONO))
    return svg(W, H, body, "Monthly returns heatmap (synthetic data)")


def risk_panel(result) -> str:
    r = result["risk"]
    W, H = 960, 430
    body = [text(24, 36, "Risk and risk-adjusted performance", 17, TEXT, weight=650),
            text(24, 58, "Sample statistics on daily calendar returns, annualized with √365 · risk-free = synthetic EUR short rate", 12, MUTED)]
    tiles = [("Volatility", pct(r["volatility"]), f"benchmark {pct(r['benchmark_volatility'])}"),
             ("Sharpe ratio", num(r["sharpe"]), f"benchmark {num(r['benchmark_sharpe'])}"),
             ("Sortino ratio", num(r["sortino"]), f"downside dev. {pct(r['downside_deviation_annualized'])}"),
             ("Max drawdown", pct(r["max_drawdown"]), f"benchmark {pct(r['benchmark_max_drawdown'])}"),
             ("Beta", num(r["beta"]), f"correlation {num(r['correlation'])}"),
             ("Tracking error", pct(r["tracking_error"]), f"information ratio {num(r['information_ratio'])}"),
             ("VaR 95% (1d)", pct(r["var_95_1d"], 2), f"ES 95% {pct(r['es_95_1d'], 2)}"),
             ("VaR 99% (1d)", pct(r["var_99_1d"], 2), f"ES 99% {pct(r['es_99_1d'], 2)}")]
    for i, (k, v, n) in enumerate(tiles):
        xx, yy = 16 + (i % 4) * 234, 74 + (i // 4) * 92
        body += kpi(xx, yy, 222, 82, k, v, n, NEG if k == "Max drawdown" else TEXT)
    rv = result["series"]["rolling_vol_30d"]
    body += card(16, 262, W - 32, 152)
    body.append(text(34, 286, "Rolling 30-day annualized volatility", 12.5, TEXT, weight=600))
    body += line_panel(20, 292, W - 44, 118, [date.fromisoformat(d) for d in rv["dates"]],
                       [("Rolling vol", rv["values"], ACCENT)], zero_line=False, area_first=True, y_floor=0.0)
    return svg(W, H, body, "Risk metrics dashboard (synthetic data)")


def dashboard_overview(result) -> str:
    s, r, meta = result["summary"], result["risk"], result["meta"]
    W, H = 1280, 900
    body = [rect(0, 0, W, 64, SURFACE, rx=14), rect(0, 50, W, 14, SURFACE),
            line(0, 64, W, 64, LINE),
            text(28, 40, "OzaydinCapital", 19, TEXT, weight=700),
            text(178, 40, "Portfolio overview", 15, MUTED),
            rect(W - 318, 20, 290, 26, "#2a2412", rx=13, stroke="#5c4a1c"),
            text(W - 173, 38, "SYNTHETIC DEMONSTRATION DATA", 11, WARN, "middle", weight=700, extra=' letter-spacing="0.6"'),
            text(28, 96, f"As of {meta['valuation_date']} · EUR base · 2 accounts · 3 currencies · "
                         f"{meta['complete_valuation_days']}/{meta['total_valuation_days']} days fully valued", 12.5, MUTED)]
    tiles = [("Net asset value", money(s["nav_end"]), f"net inflow {money(s['net_external_inflow'])}", TEXT),
             ("Economic P&L", money(s["economic_pnl"]), "NAV change less net inflow", POS if s["economic_pnl"] >= 0 else NEG),
             ("TWR (period)", pct(s["twr"], 1, True), f"benchmark {pct(s['benchmark_twr'], 1, True)}", POS),
             ("MWR (annualized)", pct(s["mwr_annualized"], 1, True), "investor IRR, ACT/365", POS),
             ("Volatility", pct(r["volatility"]), "annualized, daily", TEXT),
             ("Sharpe", num(r["sharpe"]), f"Sortino {num(r['sortino'])}", TEXT),
             ("Max drawdown", pct(r["max_drawdown"]), f"current {pct(r['current_drawdown'])}", NEG)]
    tw = (W - 56 - 6 * 12) / 7
    for i, (k, v, n, tone) in enumerate(tiles):
        body += kpi(28 + i * (tw + 12), 112, tw, 84, k, v, n, tone)
    # Performance chart
    body += card(28, 212, 790, 330, "Cumulative return", "Portfolio vs 60/40 benchmark, time-weighted")
    body += legend(560, 238, [("Portfolio", ACCENT), ("Benchmark", WARN)])
    dates = _dates(result)
    p = [w - 1 for w in result["series"]["portfolio_wealth"]]
    b = [w - 1 for w in result["series"]["benchmark_wealth"]]
    body += line_panel(32, 268, 776, 266, dates, [("Portfolio", p, ACCENT), ("Benchmark", b, WARN)], area_first=True)
    # Allocation
    body += card(834, 212, 418, 330, "Allocation", "Asset class, share of NAV")
    body += hbars(852, 272, 382, list(result["allocation"]["asset_class"].items()), row=30, label_w=104)
    cur = result["allocation"]["currency"]
    body.append(text(852, 476, "Currency", 11.5, MUTED))
    body += stacked_bar(852, 486, 382, 24, list(cur.items()))
    # Holdings table
    body += card(28, 558, W - 56, 318, "Positions", "FIFO cost basis · unrealized P&L split into price and currency effects (EUR)")
    cols = [("Instrument", 46, "start"), ("Class", 330, "start"), ("Ccy", 452, "start"), ("Market value", 610, "end"),
            ("Weight", 700, "end"), ("Unrealized", 820, "end"), ("Price effect", 940, "end"), ("FX effect", 1050, "end"),
            ("Income", 1150, "end"), ("Account", 1232, "end")]
    hy = 628
    for label, cx, anchor in cols:
        body.append(text(cx, hy, label.upper(), 10.5, MUTED, anchor, 600, extra=' letter-spacing="0.5"'))
    body.append(line(46, hy + 10, W - 46, hy + 10, LINE))
    rows = sorted(result["holdings"], key=lambda h: -h["market_value_base"])
    for i, h in enumerate(rows):
        yy = hy + 34 + i * 30
        if i % 2 == 0:
            body.append(rect(40, yy - 19, W - 80, 28, "#0d141b", rx=4))
        vals = [h["name"], h["asset_class"], h["currency"], money(h["market_value_base"]), pct(h["weight_nav"]),
                money(h["unrealized_base"]), money(h["price_effect_base"]), money(h["fx_effect_base"]),
                money(h["income_base"]), h["account"]]
        for j, ((_, cx, anchor), v) in enumerate(zip(cols, vals)):
            tone = TEXT
            if j in (5, 6, 7):
                raw = [h["unrealized_base"], h["price_effect_base"], h["fx_effect_base"]][j - 5]
                tone = POS if raw > 0.5 else NEG if raw < -0.5 else MUTED
            body.append(text(cx, yy, v, 12.5, tone, anchor, family=MONO if j >= 3 and j != 9 else FONT))
    return svg(W, H, body, "OzaydinCapital portfolio overview dashboard (synthetic data)")


ALL = {
    "dashboard-overview.svg": dashboard_overview,
    "performance.svg": performance_chart,
    "drawdown.svg": drawdown_chart,
    "allocation.svg": allocation_chart,
    "monthly-returns.svg": monthly_heatmap,
    "risk-dashboard.svg": risk_panel,
}
