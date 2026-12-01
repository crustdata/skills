#!/usr/bin/env python3
"""Render a relationship-map result (the result JSON that SKILL.md describes) as a PNG.

    python3 render.py result.json out.png [--public] [--pick "Name A,Name B"]

The account's leaders as photos on a ring, each with the company they came from. A line joins two leaders who
worked at the same company at the same time, labelled with that company and how long. Only ties at companies of
50,000 people or fewer are drawn (at Google-scale a shared employer says little). If any pair carries a
`verified` flag, only verified pairs are drawn. A pair may carry `span_label` (the overlap as public sources date it;
an empty string shows the company alone). At most 8 leaders. Drawn as HTML, photographed by headless Chrome.
"""
import base64
import html
import json
import math
import re
import os
import shutil
import subprocess
import sys
import urllib.request

CHROMES = [
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Chromium.app/Contents/MacOS/Chromium",
    "google-chrome", "google-chrome-stable", "chromium", "chromium-browser",
]
W, H = 1600, 1200
ACCENT = "#5547E2"
MARK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "crustdata-mark.svg")
PUBLIC = False   # --public: shared examples show private people as first name + surname initial, and only real photos
_cache = {}


def esc(s):
    return html.escape(str(s or ""))


def inline(src):
    """Every image goes into the page as a data URI, so the HTML stands alone and the PNG never misses a logo or face."""
    if not src or src.startswith("data:"):
        return src or ""
    if src not in _cache:
        try:
            if src.startswith("https://"):
                with urllib.request.urlopen(urllib.request.Request(src, headers={"User-Agent": "render"}), timeout=15) as r:
                    data, mime = r.read(), r.headers.get_content_type()
            else:
                # local files only from this skill's own assets/, never a path that came in with the data
                assets = os.path.realpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets"))
                path = os.path.realpath(src[7:] if src.startswith("file://") else src)
                if not path.startswith(assets + os.sep):
                    raise ValueError("image outside assets/")
                data, mime = open(path, "rb").read(), "image/svg+xml" if path.endswith(".svg") else "image/png"
            mime = mime if mime.startswith("image/") else "image/jpeg"     # the media host answers binary/octet-stream
            _cache[src] = f"data:{mime};base64," + base64.b64encode(data).decode()
        except Exception:
            _cache[src] = ""
    return _cache[src]


def short_name(name):
    """First name and surname initial ("Hamid R.")."""
    parts = (name or "").replace(",", " ").split()
    if len(parts) < 2:
        return name or ""
    last = parts[-1].rstrip(".")
    return f"{parts[0]} {last[0].upper()}." if last else parts[0]


BASE_CSS = """*{margin:0;box-sizing:border-box} body{width:%dpx;height:%dpx;background:#fbfaf8;font-family:Inter,-apple-system,"Segoe UI",system-ui,sans-serif;color:#141416;position:relative;overflow:hidden}
h1{position:absolute;left:0;right:0;text-align:center;font-family:Newsreader,Georgia,"Times New Roman",serif;font-weight:400;letter-spacing:-0.02em}
.sub{position:absolute;left:0;right:0;text-align:center;font-size:28px;color:#6a6a73}
.foot{position:absolute;left:0;right:0;bottom:48px;display:flex;align-items:center;justify-content:center;gap:12px;font-size:24px;color:#6a6a73}
.foot b{color:#141416;font-weight:600} .foot img{height:34px}"""
FONTS = '<link href="https://fonts.googleapis.com/css2?family=Newsreader:opsz@6..72&family=Inter:wght@400;500;600&display=swap" rel="stylesheet">'
MAX_NODES, MAX_EDGES = 8, 6
SENIOR = re.compile(r"\b(chief|c[a-z]o|president|founder)\b", re.I)


def dur(mo):
    return f"{mo // 12} years" if mo >= 24 else f"{mo} months"


def foot():
    return f'<div class="foot">Data by <img src="{inline(MARK)}"> <b>Crustdata</b></div>'


def choose(d, pick):
    leaders = {l["name"]: l for l in d.get("leaders") or [] if l.get("name")}
    pairs = [p for p in d.get("pairs") or [] if (p.get("headcount") or 0) <= 50000 and p.get("months", 0) >= 6]
    if any("verified" in p for p in pairs):
        pairs = [p for p in pairs if p.get("verified")]
    pairs = [p for p in pairs if p["a"] in leaders and p["b"] in leaders and leaders[p["a"]].get("face") and leaders[p["b"]].get("face")]
    pairs.sort(key=lambda p: -p.get("score", 0))
    edges, nodes = [], []
    for p in pairs:
        new = [n for n in (p["a"], p["b"]) if n not in nodes]
        if len(edges) >= MAX_EDGES or len(nodes) + len(new) > MAX_NODES:
            continue
        nodes += new
        edges.append(p)
    # cluster order: start from the most connected leader and walk its ties, so allies sit side by side
    deg = {n: sum(n in (e["a"], e["b"]) for e in edges) for n in nodes}
    order, todo = [], sorted(nodes, key=lambda n: -deg[n])
    while todo:
        cur = todo.pop(0)
        order.append(cur)
        nb = [e["b"] if e["a"] == cur else e["a"] for e in edges if cur in (e["a"], e["b"])]
        todo.sort(key=lambda n: (n not in nb, -deg[n]))
    others = [n for n in (pick or []) if n in leaders and n not in order]
    others += [l["name"] for l in leaders.values() if l["name"] not in order and l["name"] not in others
               and l.get("face") and l.get("came_from") and SENIOR.search(l.get("title") or "")]
    order += others[:MAX_NODES - len(order)]
    return [leaders[n] for n in order], edges


def layout(names, edges, box):
    """Small deterministic force layout for the leaders who are tied together, fitted into box (x0, y0, x1, y1)."""
    n = len(names)
    if n == 0:
        return {}
    P = {m: [math.cos(2 * math.pi * i / n + 0.3), math.sin(2 * math.pi * i / n + 0.3)] for i, m in enumerate(names)}
    E = [(e["a"], e["b"]) for e in edges]
    for it in range(600):
        F = {m: [0.0, 0.0] for m in names}
        for i, a in enumerate(names):
            for b in names[i + 1:]:
                dx, dy = P[a][0] - P[b][0], P[a][1] - P[b][1]
                d2 = max(dx * dx + dy * dy, 1e-4)
                f = 0.08 / d2
                F[a][0] += dx * f; F[a][1] += dy * f; F[b][0] -= dx * f; F[b][1] -= dy * f
        for a, b in E:
            dx, dy = P[b][0] - P[a][0], P[b][1] - P[a][1]
            d = max(math.hypot(dx, dy), 1e-3)
            f = 0.05 * (d - 1.0) / d
            F[a][0] += dx * f; F[a][1] += dy * f; F[b][0] -= dx * f; F[b][1] -= dy * f
        for m in names:
            P[m][0] += max(-0.1, min(0.1, F[m][0])); P[m][1] += max(-0.1, min(0.1, F[m][1]))
    xs, ys = [P[m][0] for m in names], [P[m][1] for m in names]
    x0, y0, x1, y1 = box
    sx = (x1 - x0) / max(max(xs) - min(xs), 1e-3)
    sy = (y1 - y0) / max(max(ys) - min(ys), 1e-3)
    sc = min(sx, sy * 1.6) if n > 2 else sx
    mx, my = (max(xs) + min(xs)) / 2, (max(ys) + min(ys)) / 2
    return {m: ((x0 + x1) / 2 + (P[m][0] - mx) * sc, (y0 + y1) / 2 + (P[m][1] - my) * min(sc, sy)) for m in names}


def groups(names, edges):
    """Leaders split into groups that are tied to each other, biggest group first."""
    left, out = list(names), []
    while left:
        g, todo = [], [left[0]]
        while todo:
            m = todo.pop()
            if m in g:
                continue
            g.append(m)
            todo += [e["b"] if e["a"] == m else e["a"] for e in edges if m in (e["a"], e["b"])]
        out.append([m for m in names if m in g])
        left = [m for m in left if m not in g]
    return sorted(out, key=len, reverse=True)


def columns(gs, people, nodes, edges):
    """Flow cards and tie lists vertically, leaving room for wrapped captions."""
    cards = {p["name"]: (p, node) for p, node in zip(people, nodes)}
    shown = lambda n: n if not PUBLIC or cards[n][0].get("public_figure") else short_name(n)
    out, heights = [], []
    width = (W - 160 - 40 * (len(gs) - 1)) / len(gs)
    text_height = lambda s, size, room=width - 12: math.ceil(len(s or "") * size / room) * size * 1.4
    for g in gs:
        ties = [e for e in edges if e["a"] in g and e["b"] in g]
        labels = "".join(f'<div class="tie"><b>{esc(shown(e["a"]))} ↔ {esc(shown(e["b"]))}</b>'
                         f'<span>{esc(e["company"])}' + (f' · {esc(e.get("span_label", dur(e["months"])))}' if e.get("span_label", "x") else '')
                         + '</span></div>' for e in ties)
        out.append('<div>' + ''.join(cards[n][1] for n in g) + '<div class="ties">' + labels + '</div></div>')
        height = 64 * (len(g) - 1)
        for n in g:
            p, _ = cards[n]
            cf = p.get("came_from") or {}
            height += 124 + text_height(shown(n), 26) + text_height(p.get("title"), 22)
            if cf.get("company") and cf.get("logo"):
                height += 6 + max(24, text_height('from ' + cf["company"], 21, width - 43))
        if ties:
            height += 44 + 24 * (len(ties) - 1) + sum(text_height(shown(e["a"]) + ' ↔ ' + shown(e["b"]), 20)
                      + text_height(e["company"] + ' · ' + (e.get("span_label", dur(e["months"])) or ''), 20) for e in ties)
        heights.append(height)
    return f'<div class="clusters" style="grid-template-columns:repeat({len(gs)},minmax(0,1fr))">{"".join(out)}</div>', math.ceil(max(heights, default=0) + 400)


def build(d, pick=None):
    global H
    H = 1200
    acc = d.get("account") or {}
    people, edges = choose(d, pick)
    tied = [p["name"] for p in people if any(p["name"] in (e["a"], e["b"]) for e in edges)]
    rest = [p["name"] for p in people if p["name"] not in tied][:4]
    people = [p for p in people if p["name"] in tied or p["name"] in rest]
    gs = groups(tied, edges)
    multi = len(gs) > 1
    deg = {m: sum(m in (e["a"], e["b"]) for e in edges) for m in tied}
    hub = next((m for m in tied if deg[m] == len(tied) - 1 and len(tied) >= 3), None)
    if multi:
        pos = {p["name"]: (0, 0) for p in people}
    elif hub:   # one leader tied to everyone: that leader on top, the others in a row below, allies side by side
        others = [m for m in tied if m != hub]
        link = lambda a, b: any({a, b} == {e["a"], e["b"]} for e in edges)
        others.sort(key=lambda m: -sum(link(m, o) for o in others))
        row = [others.pop(0)]
        while others:
            nxt = next((o for o in others if link(row[-1], o)), others[0])
            others.remove(nxt)
            row.append(nxt)
        pos = {hub: (800, 330)}
        n = len(row)
        for i, m in enumerate(row):
            x = 470 + (660 * i / (n - 1) if n > 1 else 330)
            pos[m] = (x, 760 if 0 < i < n - 1 else 700)
    else:
        pos = layout(tied, edges, (470, 290, 1130, 900))
    corners = [(190, 330), (1410, 330), (190, 800), (1410, 800)]
    for m, c in zip(rest, corners):
        pos[m] = c
    svg, labels, nodes = [], [], []
    for e in ([] if multi else edges):
        (x1, y1), (x2, y2) = pos[e["a"]], pos[e["b"]]
        mx, my = (x1 + x2) / 2, (y1 + y2) / 2
        qx, qy = mx, my
        svg.append(f'<path d="M{x1:.0f} {y1:.0f} Q {qx:.0f} {qy:.0f} {x2:.0f} {y2:.0f}" fill="none" stroke="{ACCENT}" stroke-width="3.5" stroke-opacity=".75"/>')
        # captions hang below each photo, so on a steep line the label slides toward the lower person
        (ux, uy), (bx, by) = ((x1, y1), (x2, y2)) if y1 <= y2 else ((x2, y2), (x1, y1))
        t = 0.62 if by - uy > 120 else 0.5
        lx, ly = ux + (bx - ux) * t, uy + (by - uy) * t
        labels.append(f'<div class="lab" style="left:{lx - 110:.0f}px;top:{ly - 30:.0f}px"><img src="{inline(e.get("logo"))}">'
                      f'<div><b>{esc(e["company"])}</b>' + (f'<span>{esc(e["span_label"] if "span_label" in e else dur(e["months"]))}</span>' if e.get("span_label", "x") else '') + '</div></div>')
    for p in people:
        x, y = pos[p["name"]]
        name = p["name"] if (not PUBLIC or p.get("public_figure")) else short_name(p["name"])
        cf = p.get("came_from") or {}
        frm = (f'<i><img src="{inline(cf.get("logo"))}">from {esc(cf.get("company"))}</i>' if cf.get("company") and cf.get("logo") else "")
        nodes.append(f'<div class="node" style="left:{x - 130:.0f}px;top:{y - 56:.0f}px"><img class="face" src="{inline(p.get("face"))}">'
                     f'<b>{esc(name)}</b><span>{esc(p.get("title"))}</span>{frm}</div>')
    if multi:
        content, height = columns(gs + ([rest] if rest else []), people, nodes, edges)
        nodes = [content]
        H = max(H, height)
    css = BASE_CSS % (W, H) + f"""
h1{{top:54px;font-size:66px;display:flex;justify-content:center;align-items:center;gap:16px}} h1 img{{width:60px;height:60px;border-radius:14px}}
.sub{{top:150px}}
svg.lines{{position:absolute;left:0;top:0}}
.node{{position:absolute;width:260px;display:flex;flex-direction:column;align-items:center;text-align:center}}
.face{{width:112px;height:112px;border-radius:50%;object-fit:cover;box-shadow:0 0 0 5px #fbfaf8}}
.node b{{font-size:26px;font-weight:600;margin-top:10px;letter-spacing:-.01em;background:#fbfaf8;padding:0 6px}}
.node span{{font-size:22px;color:#6a6a73;margin-top:2px;line-height:1.25;background:#fbfaf8;padding:0 6px}}
.node i{{font-style:normal;font-size:21px;color:#6a6a73;margin-top:6px;background:#fbfaf8;padding:0 6px;display:flex;align-items:center;gap:7px}}
.node i img{{width:24px;height:24px;border-radius:6px;object-fit:cover}}
.clusters{{position:absolute;top:260px;left:80px;right:80px;display:grid;gap:40px}}
.clusters .node{{position:static;width:100%;overflow-wrap:anywhere}}
.clusters .node+.node{{margin-top:64px}}
.ties{{margin-top:44px;font-size:20px;line-height:1.4;overflow-wrap:anywhere}}
.tie+.tie{{margin-top:24px}} .tie b,.tie span{{display:block}} .tie span{{color:#6a6a73}}
.lab{{position:absolute;width:220px;height:60px;display:flex;align-items:center;justify-content:center;gap:10px}}
.lab>div{{background:#fbfaf8;padding:2px 6px;border-radius:8px}}
.lab img{{width:40px;height:40px;border-radius:10px;object-fit:cover;flex:none;box-shadow:0 0 0 1px rgba(0,0,0,.07)}}
.lab b{{display:block;font-size:26px;font-weight:600}} .lab span{{display:block;font-size:22px;color:#6a6a73;white-space:nowrap}}"""
    return f"""<!doctype html><html><head><meta charset="utf-8">{FONTS}<style>{css}</style></head><body>
<h1>Who knows who at <img src="{inline(acc.get("logo"))}"> {esc(acc.get("name") or "")}</h1>
<div class="sub">{esc(d.get("subtitle") or "Leaders who worked together before, and where each came from")}</div>
<svg class="lines" width="{W}" height="{H}" viewBox="0 0 {W} {H}">{''.join(svg)}</svg>
{''.join(labels)}
{''.join(nodes)}
{foot()}
</body></html>"""


def find_chrome():
    for c in CHROMES:
        path = c if os.path.isabs(c) and os.path.exists(c) else shutil.which(c)
        if path:
            return path
    return None


def screenshot(page, out):
    """PNG through a local Chrome/Chromium, else Playwright. Returns False when neither is there."""
    chrome = find_chrome()
    if chrome:
        subprocess.run(
            [chrome, "--headless=new", "--disable-gpu", "--no-sandbox", "--hide-scrollbars", f"--window-size={W},{H}",
             "--force-device-scale-factor=2", "--virtual-time-budget=8000", f"--screenshot={os.path.abspath(out)}",
             f"file://{page}"],
            check=True, capture_output=True,
        )
        return True
    try:
        from playwright.sync_api import sync_playwright  # type: ignore
    except ImportError:
        return False
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": W, "height": H}, device_scale_factor=2)
        pg.goto(f"file://{page}")
        pg.wait_for_timeout(1500)
        pg.screenshot(path=out)
        b.close()
    return True


def main():
    global PUBLIC
    argv = sys.argv[1:]
    pick = None
    if "--pick" in argv:
        i = argv.index("--pick")
        pick = [s.strip() for s in argv[i + 1].split(",") if s.strip()]
        del argv[i:i + 2]
    PUBLIC = "--public" in argv
    args = [a for a in argv if a != "--public"]
    src, out = args[0], args[1]
    d = json.load(open(src))
    page = os.path.abspath(os.path.splitext(out)[0] + ".html")
    with open(page, "w") as f:
        f.write(build(d, pick))
    if screenshot(page, out):
        print(out)
    else:
        # No browser here: the HTML is the chart, with every image inlined. Open it or attach it instead.
        print(page)


if __name__ == "__main__":
    main()
