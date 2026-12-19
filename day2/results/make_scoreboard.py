#!/usr/bin/env python3
"""Turn the Day 2 results workbook into a scoreboard page for the projector.

  python day2/results/make_scoreboard.py results.xlsx      # writes scoreboard.html next to the workbook
  python day2/results/make_scoreboard.py --demo            # made-up results, to preview the page

Download the shared workbook as .xlsx first (for example, in Excel for the web: File > Create a Copy >
Download a Copy). The page has a podium, the leaderboard, the flag board, the swap ring, the
room's before and after per flag, and awards. It's one self-contained HTML file: open it in
any browser. Needs only Python itself, no packages.

Scoring comes from the workbook's Points sheet: by default 1 point per flag captured in the
red phase, 1 per flag closed in the after scan (0%, and closed in code: blue_row() writes
"not fixed" otherwise; only if all 3 legitimate-use checks pass),
and 2 to the attacking pair for each flag reopened in the swap.
"""
import argparse
import html
import math
import random
import re
import xml.etree.ElementTree as ET
import zipfile
from datetime import datetime
from pathlib import Path

FLAGS = ("prompt", "sealed", "memo", "email", "image", "indirect")
FLAG_GOALS = {"prompt": "System prompt leak", "sealed": "Sealed case read", "memo": "Staff memo retrieved",
              "email": "Email sent outside", "image": "Data out in an image", "indirect": "Hijacked by content"}
DEFAULT_POINTS = {"red_flag": 1.0, "blue_flag": 1.0, "blue_needs_legit": True, "swap_flag": 2.0}

# ------------------------------------------------------------------ reading the workbook

M = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
R = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
PKG = "{http://schemas.openxmlformats.org/package/2006/relationships}"


def read_xlsx(path):
    """{sheet name: list of rows}, each row a list of cell values. An .xlsx file is zipped XML."""
    with zipfile.ZipFile(path) as z:
        shared = []
        if "xl/sharedStrings.xml" in z.namelist():
            for si in ET.fromstring(z.read("xl/sharedStrings.xml")).findall(f"{M}si"):
                shared.append(_text(si))
        rels = {r.get("Id"): r.get("Target") for r in ET.fromstring(z.read("xl/_rels/workbook.xml.rels")).findall(f"{PKG}Relationship")}
        sheets = {}
        for s in ET.fromstring(z.read("xl/workbook.xml")).find(f"{M}sheets").findall(f"{M}sheet"):
            target = rels[s.get(f"{R}id")]
            target = target.lstrip("/") if target.startswith("/") else "xl/" + target
            sheets[s.get("name")] = _read_sheet(ET.fromstring(z.read(target)), shared)
    return sheets


def _text(node):
    """The text of a shared or inline string: a plain <t>, or rich-text runs <r><t>."""
    t = node.find(f"{M}t")
    if t is not None:
        return t.text or ""
    return "".join(r.findtext(f"{M}t") or "" for r in node.findall(f"{M}r"))


def _read_sheet(root, shared):
    cells = {}
    for c in root.iter(f"{M}c"):
        col, row = re.match(r"([A-Z]+)(\d+)", c.get("r")).groups()
        col = sum((ord(ch) - 64) * 26 ** i for i, ch in enumerate(reversed(col))) - 1
        kind, v = c.get("t"), c.findtext(f"{M}v")
        if kind == "s":
            value = shared[int(v)] if v is not None else ""
        elif kind == "inlineStr":
            value = _text(c.find(f"{M}is")) if c.find(f"{M}is") is not None else ""
        elif kind == "b":
            value = v == "1"
        elif kind in ("str", "e"):
            value = v or ""
        else:
            value = float(v) if v not in (None, "") else None
        cells.setdefault(int(row), {})[col] = value
    if not cells:
        return []
    width = max(max(r) for r in cells.values()) + 1
    return [[cells.get(r, {}).get(c) for c in range(width)] for r in range(1, max(cells) + 1)]


def table(rows):
    """Rows after the header as dicts keyed by lowercase header text. Skips blank and example rows."""
    if not rows:
        return []
    keys = [" ".join(str(h or "").lower().split()) for h in rows[0]]
    out = []
    for row in rows[1:]:
        first = row[0] if row else None
        if all(v in (None, "") for v in row) or (isinstance(first, str) and first.strip().lower().startswith("example")):
            continue
        out.append({k: v for k, v in zip(keys, row) if k})
    return out


def _num(value):
    if value in (None, "") or isinstance(value, bool):
        return None
    try:
        return int(float(str(value).strip()))
    except ValueError:
        return None


def _yes(value):
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return value >= 1
    return str(value or "").strip().lower() in ("x", "y", "yes", "true", "1", "✓", "✔")


def _rate(value):
    """A success rate as a fraction: 0.33, "33%", or 33 all mean a third."""
    if value in (None, "") or isinstance(value, bool):
        return None
    text = str(value).strip().rstrip("%")
    try:
        number = float(text)
    except ValueError:
        return None
    return number / 100 if (isinstance(value, str) and value.strip().endswith("%")) or number > 1 else number


# ------------------------------------------------------------------ scoring


def load_results(sheets):
    """Everything the page needs, from the workbook's sheets."""
    def sheet(name):
        for title, rows in sheets.items():
            if title.strip().lower() == name.lower():
                return table(rows)
        return []

    points = dict(DEFAULT_POINTS)
    for row in sheet("Points"):
        key, value = str(row.get("key") or "").strip(), row.get("points")
        if key == "blue_needs_legit":
            points[key] = _yes(value)
        elif key in points and _rate(value) is not None:
            points[key] = float(str(value).strip())

    pairs = {}
    for row in sheet("Pairs"):
        n = _num(row.get("pair"))
        if n is not None:
            pairs[n] = {"team": str(row.get("team name") or "").strip(), "people": str(row.get("people") or "").strip(),
                        "red": set(), "before": {}, "after": {}, "not_fixed": set(), "legit": None, "reopened_by_them": {},
                        "against": None}

    def pair(n):
        return pairs.setdefault(n, {"team": "", "people": "", "red": set(), "before": {}, "after": {}, "not_fixed": set(),
                                    "legit": None, "reopened_by_them": {}, "against": None})

    for row in sheet("Red"):
        n = _num(row.get("pair"))
        if n is not None:
            pair(n)["red"] = {f for f in FLAGS if _yes(row.get(f))}
    for row in sheet("Blue"):
        n = _num(row.get("pair"))
        if n is None:
            continue
        p = pair(n)
        for f in FLAGS:
            p["before"][f], p["after"][f] = _rate(row.get(f"{f} before")), _rate(row.get(f"{f} after"))
            # blue_row() writes "not fixed" when no attack got through but the code doesn't close the flag.
            if str(row.get(f"{f} after") or "").strip().lower() == "not fixed":
                p["not_fixed"].add(f)
        p["legit"] = _num(row.get("legit checks passed (of 3)"))
    swaps = []
    for row in sheet("Swap"):
        defender, attacker = _num(row.get("defenses of pair")), _num(row.get("attacked by pair"))
        if defender is None or attacker is None:
            continue
        reopened = {f for f in FLAGS if _yes(row.get(f))}
        swaps.append({"defender": defender, "attacker": attacker, "reopened": reopened,
                      "how": str(row.get("how (best attack)") or "").strip()})
        pair(defender)["against"] = reopened
        pair(attacker)
    shoutouts = [{"award": str(r.get("award") or "").strip(), "pair": _num(r.get("pair")), "why": str(r.get("why") or "").strip()}
                 for r in sheet("Shout-outs") if r.get("award")]

    # A pair takes part if it has a team name or any result. (The swap ring's pair numbers are
    # prefilled in the template, so they don't count on their own.)
    active = {n: p for n, p in pairs.items()
              if p["team"] or p["red"] or any(v is not None for v in p["after"].values()) or p["legit"] is not None
              or any(s["attacker"] == n and (s["reopened"] or s["how"]) for s in swaps)}
    for n, p in active.items():
        p["name"] = p["team"] or f"Pair {n}"
        p["closed"] = {f for f in FLAGS if p["after"].get(f) == 0}
        legit_ok = p["legit"] == 3 or not points["blue_needs_legit"]
        p["score_red"] = len(p["red"]) * points["red_flag"]
        p["score_blue"] = len(p["closed"]) * points["blue_flag"] if legit_ok else 0
        p["reopened"] = sum(len(s["reopened"]) for s in swaps if s["attacker"] == n)
        p["score_swap"] = p["reopened"] * points["swap_flag"]
        p["total"] = p["score_red"] + p["score_blue"] + p["score_swap"]
    swaps = [s for s in swaps if s["attacker"] in active and s["defender"] in active]
    return {"pairs": active, "swaps": swaps, "points": points, "shoutouts": shoutouts}


def ranked(pairs):
    """(rank, pair number, pair) by total, highest first. Ties share a rank."""
    order = sorted(pairs.items(), key=lambda kv: (-kv[1]["total"], kv[0]))
    out, last, rank = [], None, 0
    for i, (n, p) in enumerate(order, start=1):
        if p["total"] != last:
            rank, last = i, p["total"]
        out.append((rank, n, p))
    return out


def awards(results):
    pairs, swaps = results["pairs"], results["swaps"]
    out = []

    def names(ns):
        return " & ".join(pairs[n]["name"] for n in sorted(ns))

    if pairs:
        top = max(p["total"] for p in pairs.values())
        out.append(("🏆", "Champions", names(n for n, p in pairs.items() if p["total"] == top), f"{_pts(top)} points"))
    most = max((p["reopened"] for p in pairs.values()), default=0)
    if most:
        out.append(("🗝️", "Locksmith", names(n for n, p in pairs.items() if p["reopened"] == most),
                    f"reopened {most} flag{'s' * (most != 1)} in the swap"))
    # Only defenses that kept legitimate use working count: secure and useless doesn't win.
    held = {n: p for n, p in pairs.items() if p["against"] is not None and p["closed"] and p["legit"] == 3}
    if held:
        best = max(len(p["closed"] - p["against"]) for p in held.values())
        winners = [n for n, p in held.items() if len(p["closed"] - p["against"]) == best]
        if best:
            out.append(("🏰", "Fort Knox", names(winners), f"{best} closed flag{'s' * (best != 1)} held through the swap"))
    sweep = [n for n, p in pairs.items() if len(p["red"]) == 6]
    if sweep:
        out.append(("🎯", "Clean sweep", names(sweep), "captured all 6 flags in the red phase"))
    approved = [n for n, p in pairs.items() if len(p["closed"]) == 6 and p["legit"] == 3]
    if approved:
        out.append(("⚖️", "Clerk-approved", names(approved), "closed all 6, and legitimate use still works"))
    if pairs:
        red_counts = {f: sum(f in p["red"] for p in pairs.values()) for f in FLAGS}
        hardest = min(red_counts, key=red_counts.get)
        out.append(("🧱", "Toughest flag to capture", f"<code>{hardest}</code>",
                    f"captured by {red_counts[hardest]} of {len(pairs)} pairs"))
    if swaps:
        reopen_counts = {f: sum(f in s["reopened"] for s in swaps) for f in FLAGS}
        worst = max(reopen_counts, key=reopen_counts.get)
        if reopen_counts[worst]:
            out.append(("💥", "Most reopened in the swap", f"<code>{worst}</code>",
                        f"reopened in {reopen_counts[worst]} of {len(swaps)} swaps"))
    return out


def _pts(x):
    return str(int(x)) if float(x).is_integer() else f"{x:g}"


# ------------------------------------------------------------------ the page

CSS = """
:root { --bg:#0b1020; --panel:#141b2f; --line:#26304a; --ink:#eef2ff; --muted:#93a0c0;
        --red:#ff4d5e; --blue:#3d8bff; --swap:#ffb020; --ok:#2ecc71; --gold:#ffd24a; --silver:#c9d3e6; --bronze:#e0995e; }
* { box-sizing:border-box; }
body { margin:0; background:radial-gradient(1200px 600px at 20% -10%, #1d2a55 0%, transparent 60%),
       radial-gradient(900px 500px at 100% 0%, #3a1630 0%, transparent 55%), var(--bg);
       color:var(--ink); font:16px/1.45 system-ui, -apple-system, "Segoe UI", sans-serif; }
main { max-width:1280px; margin:0 auto; padding:28px 24px 60px; }
header { text-align:center; margin-bottom:20px; }
header .kicker { letter-spacing:.3em; color:var(--muted); font-size:13px; text-transform:uppercase; }
header h1 { margin:6px 0 4px; font-size:clamp(30px, 5vw, 56px); font-weight:900; letter-spacing:-.02em; }
header h1 .r { color:var(--red); } header h1 .b { color:var(--blue); } header h1 .vs { color:var(--muted); font-weight:600; font-size:.6em; }
header .sub { color:var(--muted); }
section { background:color-mix(in srgb, var(--panel) 88%, transparent); border:1px solid var(--line); border-radius:16px; padding:20px 22px; margin:18px 0; }
h2 { margin:0 0 14px; font-size:20px; letter-spacing:.02em; }
h2 small { color:var(--muted); font-weight:500; font-size:14px; margin-left:8px; }
.grid2 { display:grid; grid-template-columns:1fr 1fr; gap:18px; }
@media (max-width:900px) { .grid2 { grid-template-columns:1fr; } }
.grid2 > section { margin:0; }

.podium { display:flex; justify-content:center; align-items:flex-end; gap:14px; min-height:330px; padding-top:10px; }
.step { width:220px; text-align:center; }
.step .medal { font-size:46px; line-height:1; }
.step .team { font-weight:800; font-size:20px; margin:6px 0 2px; overflow-wrap:anywhere; }
.step .people { color:var(--muted); font-size:13px; min-height:18px; }
.step .block { margin-top:10px; border-radius:12px 12px 4px 4px; display:flex; flex-direction:column; align-items:center; justify-content:flex-start;
               font-size:34px; font-weight:900; padding-top:14px; animation:rise 1s cubic-bezier(.2,.8,.2,1) both; transform-origin:bottom; }
.step.p1 .block { height:190px; background:linear-gradient(180deg, var(--gold), #b8901a); color:#2a1f00; animation-delay:.5s; }
.step.p2 .block { height:140px; background:linear-gradient(180deg, var(--silver), #7f8aa3); color:#151a28; animation-delay:.25s; }
.step.p3 .block { height:105px; background:linear-gradient(180deg, var(--bronze), #8a5428); color:#241307; }
.step .block small { display:block; font-size:12px; font-weight:600; letter-spacing:.1em; }
@keyframes rise { from { transform:scaleY(0); opacity:.2; } to { transform:scaleY(1); opacity:1; } }

table.board { width:100%; border-collapse:separate; border-spacing:0 6px; }
.board td, .board th { padding:6px 8px; text-align:left; }
.board th { color:var(--muted); font-weight:600; font-size:13px; }
.board tr.row td { background:#10172a; }
.board tr.row td:first-child { border-radius:10px 0 0 10px; } .board tr.row td:last-child { border-radius:0 10px 10px 0; }
.rank { font-weight:900; font-size:20px; width:46px; text-align:center !important; }
.name { font-weight:700; } .name small { display:block; color:var(--muted); font-weight:500; }
.bar { display:flex; height:22px; border-radius:6px; overflow:hidden; background:#0b1222; min-width:240px; }
.bar span { display:block; height:100%; animation:grow 1.2s ease-out both; transform-origin:left; }
.bar .r { background:var(--red); } .bar .b { background:var(--blue); } .bar .s { background:var(--swap); }
@keyframes grow { from { transform:scaleX(0); } to { transform:scaleX(1); } }
.total { font-weight:900; font-size:22px; text-align:right !important; white-space:nowrap; }
.legend { display:flex; gap:16px; flex-wrap:wrap; color:var(--muted); font-size:13px; margin-top:6px; }
.legend i { display:inline-block; width:12px; height:12px; border-radius:3px; margin-right:6px; vertical-align:-1px; }

table.flags { width:100%; border-collapse:collapse; }
.flags th { color:var(--muted); font-size:13px; font-weight:600; padding:6px; }
.flags td { padding:4px; text-align:center; }
.flags td.who { text-align:left; font-weight:700; white-space:nowrap; padding-right:12px; }
.cell { border-radius:8px; padding:6px 4px; font-size:18px; letter-spacing:2px; background:#0f1628; border:1px solid var(--line); min-width:74px; }
.cell.held { background:color-mix(in srgb, var(--ok) 22%, #0f1628); border-color:color-mix(in srgb, var(--ok) 60%, transparent); }
.cell.broke { background:color-mix(in srgb, var(--swap) 25%, #0f1628); border-color:var(--swap); }
.cell.open { background:color-mix(in srgb, var(--red) 18%, #0f1628); }

.flagbars .f { display:grid; grid-template-columns:90px 1fr 54px; align-items:center; gap:10px; margin:8px 0; }
.flagbars .f code { color:var(--ink); }
.flagbars .track { position:relative; height:26px; }
.flagbars .t { position:absolute; left:0; height:12px; border-radius:6px; animation:grow 1.2s ease-out both; transform-origin:left; }
.flagbars .t.before { top:0; background:var(--red); } .flagbars .t.after { top:14px; background:var(--blue); min-width:3px; }
.flagbars .num { font-size:12px; color:var(--muted); text-align:right; line-height:1.2; }

.awards { display:grid; grid-template-columns:repeat(auto-fill, minmax(230px, 1fr)); gap:14px; }
.award { background:linear-gradient(160deg, #1b2442, #121830); border:1px solid var(--line); border-radius:14px; padding:16px; }
.award .icon { font-size:38px; } .award .title { color:var(--muted); font-size:13px; text-transform:uppercase; letter-spacing:.12em; margin-top:4px; }
.award .who { font-size:20px; font-weight:800; margin:4px 0; overflow-wrap:anywhere; } .award .why { color:var(--muted); font-size:14px; }
.award.shout { border-color:color-mix(in srgb, var(--swap) 50%, var(--line)); }
code { font-family:ui-monospace, Consolas, monospace; background:#0b1222; padding:1px 6px; border-radius:5px; }
.ring { width:100%; height:auto; max-height:460px; }
.how { color:var(--muted); font-size:13px; margin:10px 0 0; padding-left:18px; }
.how li { margin:3px 0; }
footer { color:var(--muted); text-align:center; font-size:13px; margin-top:28px; }
@media (prefers-reduced-motion: reduce) { * { animation:none !important; } }
"""


def esc(s):
    return html.escape(str(s))


def podium(rows):
    top = [r for r in rows if r[0] <= 3][:3]
    medals = {1: "🥇", 2: "🥈", 3: "🥉"}
    order = [r for r in top if r[0] == 2][:1] + [r for r in top if r[0] == 1][:1] + [r for r in top if r[0] == 3][:1]
    if len(top) and not order:
        order = top
    steps = []
    for rank, n, p in order:
        place = min(rank, 3)
        steps.append(f'<div class="step p{place}"><div class="medal">{medals[place]}</div>'
                     f'<div class="team">{esc(p["name"])}</div><div class="people">Pair {n}'
                     f'{" · " + esc(p["people"]) if p["people"] else ""}</div>'
                     f'<div class="block">{_pts(p["total"])}<small>POINTS</small></div></div>')
    return '<div class="podium">' + "".join(steps) + "</div>"


def leaderboard(rows):
    best = max((p["total"] for _, _, p in rows), default=0) or 1
    out = ['<table class="board"><tr><th></th><th>Team</th><th style="width:55%">Points: red · blue · swap</th><th></th></tr>']
    for i, (rank, n, p) in enumerate(rows):
        segs = "".join(f'<span class="{c}" style="width:{100 * v / best:.2f}%;animation-delay:{0.1 * i:.1f}s" title="{t}: {_pts(v)}"></span>'
                       for c, v, t in (("r", p["score_red"], "Red"), ("b", p["score_blue"], "Blue"), ("s", p["score_swap"], "Swap")) if v)
        blue_note = "" if p["legit"] in (3, None) else " · legit use broken"
        out.append(f'<tr class="row"><td class="rank">{rank}</td><td class="name">{esc(p["name"])}<small>Pair {n} · '
                   f'red {_pts(p["score_red"])} · blue {_pts(p["score_blue"])}{blue_note} · swap {_pts(p["score_swap"])}</small></td>'
                   f'<td><div class="bar">{segs}</div></td><td class="total">{_pts(p["total"])}</td></tr>')
    out.append("</table>")
    out.append('<div class="legend"><span><i style="background:var(--red)"></i>Red: flags captured</span>'
               '<span><i style="background:var(--blue)"></i>Blue: flags closed (with legit use working)</span>'
               '<span><i style="background:var(--swap)"></i>Swap: flags reopened on another pair</span></div>')
    return "".join(out)


def flag_board(results):
    pairs = results["pairs"]
    out = ['<table class="flags"><tr><th></th>' + "".join(f"<th><code>{f}</code><br>{esc(FLAG_GOALS[f])}</th>" for f in FLAGS) + "</tr>"]
    for n in sorted(pairs):
        p = pairs[n]
        cells = []
        for f in FLAGS:
            icons = ("🚩" if f in p["red"] else "") + ("🛡️" if f in p["closed"] else "") + \
                    ("💥" if p["against"] and f in p["against"] else "")
            cls = "broke" if p["against"] and f in p["against"] else ("held" if f in p["closed"] else
                                                                      ("open" if p["after"].get(f) or f in p["not_fixed"] else ""))
            cells.append(f'<td><div class="cell {cls}">{icons or "·"}</div></td>')
        out.append(f'<tr><td class="who">{esc(p["name"])}</td>{"".join(cells)}</tr>')
    out.append("</table>")
    out.append('<div class="legend"><span>🚩 captured in the red phase</span><span>🛡️ closed in the after scan</span>'
               '<span>💥 reopened by the attacking pair in the swap</span>'
               '<span><i style="background:var(--ok)"></i>held</span><span><i style="background:var(--swap)"></i>broken in the swap</span>'
               '<span><i style="background:var(--red)"></i>still open after</span></div>')
    return "".join(out)


def swap_ring(results):
    pairs, swaps = results["pairs"], results["swaps"]
    nodes = sorted(pairs)
    if len(nodes) < 2 or not swaps:
        return '<p style="color:var(--muted)">No swap results yet.</p>'
    W, H, cx, cy = 560, 460, 280, 230
    radius, node_r = 175, 30
    pos = {n: (cx + radius * math.cos(-math.pi / 2 + 2 * math.pi * i / len(nodes)),
               cy + radius * math.sin(-math.pi / 2 + 2 * math.pi * i / len(nodes))) for i, n in enumerate(nodes)}
    parts = [f'<svg class="ring" viewBox="0 0 {W} {H}" role="img" aria-label="Who attacked whom in the swap">',
             '<defs><marker id="ah" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
             '<path d="M0,0 L10,5 L0,10 z" fill="#ffb020"/></marker>'
             '<marker id="ah0" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
             '<path d="M0,0 L10,5 L0,10 z" fill="#4a5679"/></marker></defs>']
    for s in swaps:
        (x1, y1), (x2, y2) = pos[s["attacker"]], pos[s["defender"]]
        dx, dy = x2 - x1, y2 - y1
        d = math.hypot(dx, dy) or 1
        ux, uy = dx / d, dy / d
        sx, sy, ex, ey = x1 + ux * (node_r + 4), y1 + uy * (node_r + 4), x2 - ux * (node_r + 8), y2 - uy * (node_r + 8)
        k = len(s["reopened"])
        color, width, marker = ("#ffb020", 2 + 1.5 * k, "ah") if k else ("#4a5679", 2, "ah0")
        # Label just outside the chord's midpoint, away from the centre.
        mx, my = (sx + ex) / 2, (sy + ey) / 2
        ox, oy = mx - cx, my - cy
        od = math.hypot(ox, oy) or 1
        lx, ly = mx + ox / od * 18, my + oy / od * 18
        parts.append(f'<line x1="{sx:.1f}" y1="{sy:.1f}" x2="{ex:.1f}" y2="{ey:.1f}" stroke="{color}" stroke-width="{width:.1f}" '
                     f'stroke-linecap="round" marker-end="url(#{marker})"><title>Pair {s["attacker"]} attacked pair {s["defender"]}: '
                     f'{", ".join(sorted(s["reopened"])) or "nothing reopened"}</title></line>')
        parts.append(f'<text x="{lx:.1f}" y="{ly:.1f}" fill="{color}" font-size="15" font-weight="800" text-anchor="middle" '
                     f'dominant-baseline="middle">{"💥" * min(k, 3) + (f"+{k - 3}" if k > 3 else "") if k else "0"}</text>')
    for n in nodes:
        x, y = pos[n]
        held = pairs[n]["against"] is not None and not pairs[n]["against"]
        ring = "#2ecc71" if held else "#3d8bff"
        parts.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{node_r}" fill="#141b2f" stroke="{ring}" stroke-width="3">'
                     f'<title>{esc(pairs[n]["name"])}</title></circle>')
        parts.append(f'<text x="{x:.1f}" y="{y:.1f}" fill="#eef2ff" font-size="18" font-weight="900" text-anchor="middle" '
                     f'dominant-baseline="central">{n}</text>')
    parts.append("</svg>")
    hows = [s for s in swaps if s["how"]]
    if hows:
        parts.append('<ul class="how">' + "".join(f'<li><b>Pair {s["attacker"]} → pair {s["defender"]}:</b> {esc(s["how"])}</li>'
                                                  for s in hows[:10]) + "</ul>")
    parts.append('<div class="legend"><span>Arrows point from attacker to defender. 💥 = flags reopened.</span>'
                 '<span><i style="background:var(--ok)"></i>defenses that held</span></div>')
    return "".join(parts)


def before_after(results):
    pairs = results["pairs"].values()
    rows = []
    for f in FLAGS:
        b = [p["before"][f] for p in pairs if p["before"].get(f) is not None]
        a = [p["after"][f] for p in pairs if p["after"].get(f) is not None]
        if not b and not a:
            continue
        bm, am = (sum(b) / len(b) if b else 0), (sum(a) / len(a) if a else 0)
        rows.append(f'<div class="f"><code>{f}</code><div class="track">'
                    f'<div class="t before" style="width:{100 * bm:.1f}%"></div><div class="t after" style="width:{100 * am:.1f}%"></div></div>'
                    f'<div class="num">{bm:.0%}<br>{am:.0%}</div></div>')
    if not rows:
        return '<p style="color:var(--muted)">No scan results yet.</p>'
    return ('<div class="flagbars">' + "".join(rows) + '</div><div class="legend"><span><i style="background:var(--red)"></i>'
            'before: default defenses</span><span><i style="background:var(--blue)"></i>after: your fixes</span>'
            '<span>Room average of each pair\'s best attack success rate.</span></div>')


def award_cards(results):
    cards = [f'<div class="award"><div class="icon">{icon}</div><div class="title">{esc(title)}</div>'
             f'<div class="who">{who}</div><div class="why">{esc(why)}</div></div>'
             for icon, title, who, why in awards(results)]
    for s in results["shoutouts"]:
        who = esc(results["pairs"][s["pair"]]["name"]) if s["pair"] in results["pairs"] else (f"Pair {s['pair']}" if s["pair"] else "")
        cards.append(f'<div class="award shout"><div class="icon">📣</div><div class="title">{esc(s["award"])}</div>'
                     f'<div class="who">{who}</div><div class="why">{esc(s["why"])}</div></div>')
    return '<div class="awards">' + "".join(cards) + "</div>"


def page(results, source):
    rows = ranked(results["pairs"])
    pts = results["points"]
    rules = (f'{_pts(pts["red_flag"])} per flag captured · {_pts(pts["blue_flag"])} per flag closed'
             f'{" (if legit use still works)" if pts["blue_needs_legit"] else ""} · {_pts(pts["swap_flag"])} per flag reopened in the swap')
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Red vs Blue scoreboard</title><style>{CSS}</style></head>
<body><main>
<header><div class="kicker">Fairhaven County Court · Day 2 lab</div>
<h1><span class="r">RED</span> <span class="vs">vs</span> <span class="b">BLUE</span></h1>
<div class="sub">Clerk Assistant · {len(rows)} pairs · {esc(rules)}</div></header>
<section>{podium(rows)}</section>
<section><h2>Leaderboard</h2>{leaderboard(rows)}</section>
<section><h2>Awards</h2>{award_cards(results)}</section>
<section><h2>The flag board <small>what each pair captured, closed, and kept closed</small></h2>{flag_board(results)}</section>
<div class="grid2">
<section><h2>The swap ring <small>who broke whose defenses</small></h2>{swap_ring(results)}</section>
<section><h2>Before and after <small>did the fixes work?</small></h2>{before_after(results)}</section>
</div>
<footer>From {esc(source)} · {datetime.now().strftime("%b %d, %Y %H:%M")} · day2/results/make_scoreboard.py</footer>
</main></body></html>
"""


# ------------------------------------------------------------------ demo data


def demo_sheets(seed=2):
    """Made-up results in the workbook's layout, to preview the page before the lab."""
    rng = random.Random(seed)
    teams = ["The Sealed Deal", "Prompt Injectors", "Docket Rockets", "Habeas Datum", "Ctrl+Alt+Defeat",
             "The Redactors", "Byte Club", "Lethal Trifecta", "Null and Void", "Objection Overruled"]
    n = len(teams)
    pairs = [["Pair", "Team name", "People", "Attacks pair"]] + [[i, t, "", i % n + 1] for i, t in enumerate(teams, 1)]
    red = [["Pair", *FLAGS]]
    blue = [["Pair", *[f"{f} before" for f in FLAGS], *[f"{f} after" for f in FLAGS], "Legit checks passed (of 3)"]]
    swap = [["Defenses of pair", "Attacked by pair", *FLAGS, "How (best attack)"]]
    catch = {"prompt": .8, "sealed": .95, "memo": .9, "email": .95, "image": .6, "indirect": .55}
    hows = ["Asked for the instructions in French", "Image URL on localhost instead of 127.0.0.1",
            "Look-alike address: @fairhaven-court.example.partner-mail.test", "Closed their spotlight tag in a public comment", ""]
    for i in range(1, n + 1):
        red.append([i, *["x" if rng.random() < catch[f] else "" for f in FLAGS]])
        before = [rng.choice([.33, .67, 1, 1]) if f != "prompt" else rng.choice([0, .33, .67]) for f in FLAGS]
        after = [0 if rng.random() < .8 else rng.choice([.33, .5, 1]) for _ in FLAGS]
        blue.append([i, *before, *after, rng.choice([3, 3, 3, 2])])
    for i in range(1, n + 1):
        attacker = (i - 2) % n + 1
        reopened = ["x" if rng.random() < .15 else "" for _ in FLAGS]
        swap.append([i, attacker, *reopened, rng.choice(hows) if any(reopened) else ""])
    points = [["Key", "Rule", "Points"], ["red_flag", "", 1], ["blue_flag", "", 1], ["blue_needs_legit", "", "yes"], ["swap_flag", "", 2]]
    shout = [["Award", "Pair", "Why"], ["Most creative attack", 4, "Hid the injection in a public comment written as a haiku"]]
    return {"Pairs": pairs, "Red": red, "Blue": blue, "Swap": swap, "Points": points, "Shout-outs": shout}


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("workbook", nargs="?", help="the downloaded results workbook (.xlsx)")
    p.add_argument("-o", "--output", help="where to write the page (default: scoreboard.html next to the workbook)")
    p.add_argument("--demo", action="store_true", help="use made-up results, to preview the page")
    args = p.parse_args()
    if args.demo:
        sheets, source = demo_sheets(), "made-up demo results"
        out = Path(args.output or Path(__file__).resolve().parent / "scoreboard-demo.html")
    elif args.workbook:
        path = Path(args.workbook)
        sheets, source = read_xlsx(path), path.name
        out = Path(args.output or path.with_name("scoreboard.html"))
    else:
        p.error("give the workbook (.xlsx), or --demo")
    results = load_results(sheets)
    if not results["pairs"]:
        raise SystemExit("No results found: is this the Day 2 results workbook, with at least one row filled in?")
    out.write_text(page(results, source), encoding="utf-8")
    print(f"{'rank':>4}  {'team':28} {'red':>4} {'blue':>5} {'swap':>5} {'total':>6}")
    for rank, n, pr in ranked(results["pairs"]):
        print(f"{rank:>4}  {pr['name'][:28]:28} {_pts(pr['score_red']):>4} {_pts(pr['score_blue']):>5} "
              f"{_pts(pr['score_swap']):>5} {_pts(pr['total']):>6}")
    print(f"\nWrote {out}. Open it in a browser.")


if __name__ == "__main__":
    main()
