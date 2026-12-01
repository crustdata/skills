#!/usr/bin/env python3
"""Render a talent-map result (the result JSON its SKILL.md describes) as a PNG.

    python3 render.py result.json out.png

Left: every top employer as a bubble (size = people with the role there, ring = company size), logo inside.
Right: seniority, time in the current job, where they worked before, schools, skills and languages.
Drawn as HTML/SVG and photographed by headless Chrome at 2x. No network code beyond the logos.
"""
import base64
import html
import json
import math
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
W, H = 1600, 1120
MARK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "crustdata-mark.svg")
INK, MUTED, FAINT, BG = "#141416", "#6a6a73", "#9a9aa3", "#fbfaf8"
VIOLET, VIOLET_SOFT = "#5547e2", "#e6e3fb"
SIZE_COLORS = {"Startup (1-50)": "#f0a35e", "Scale-up (51-1k)": "#8b83ee", "Enterprise (1k+)": "#2b2b33"}
LEVEL_COLORS = {"Lead": "#2b2b33", "Senior": "#5547e2", "Mid / junior": "#c9c4f6"}
esc = html.escape


_cache = {}


def inline(src):
    """Images go into the page as data URIs (https only, or this skill's own assets/), so the HTML never hotlinks."""
    if not src or src.startswith("data:"):
        return src or ""
    if src not in _cache:
        try:
            if src.startswith("https://"):
                with urllib.request.urlopen(urllib.request.Request(src, headers={"User-Agent": "render"}), timeout=15) as r:
                    data, mime = r.read(), r.headers.get_content_type()
            else:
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


def bucket(n):
    return "Startup (1-50)" if n and n <= 50 else "Scale-up (51-1k)" if n and n <= 1000 else "Enterprise (1k+)"


def pack(radii, pad=6, aspect=1.0):
    """Front-free greedy circle packing: each circle goes to the free spot closest to the centre that touches
    one or two circles already placed. aspect > 1 stretches the pile sideways."""
    placed = []

    def ok(x, y, r):
        return all(math.hypot(x - px, y - py) >= r + pr + pad - 1e-6 for px, py, pr in placed)

    def score(x, y):
        return math.hypot(x / aspect, y)

    for r in radii:
        if not placed:
            placed.append((0.0, 0.0, r))
            continue
        best = None
        for i, (ax, ay, ar) in enumerate(placed):
            for k in range(36):  # touching one circle
                t = k * math.pi / 18
                x, y = ax + (ar + r + pad) * math.cos(t), ay + (ar + r + pad) * math.sin(t)
                if ok(x, y, r) and (best is None or score(x, y) < best[0]):
                    best = (score(x, y), x, y)
            for bx, by, br in placed[i + 1:]:  # touching two circles
                d = math.hypot(bx - ax, by - ay)
                ra, rb = ar + r + pad, br + r + pad
                if d == 0 or d > ra + rb or d < abs(ra - rb):
                    continue
                a = (ra * ra - rb * rb + d * d) / (2 * d)
                h = math.sqrt(max(ra * ra - a * a, 0))
                mx, my = ax + a * (bx - ax) / d, ay + a * (by - ay) / d
                for s in (1, -1):
                    x, y = mx + s * h * (by - ay) / d, my - s * h * (bx - ax) / d
                    if ok(x, y, r) and (best is None or score(x, y) < best[0]):
                        best = (score(x, y), x, y)
        placed.append((best[1], best[2], r))
    return placed


def fit_font(name, R, top):
    """Largest font (px) that keeps the name inside the bubble on one or two lines."""
    words = name.split()
    longest = max(len(w) for w in words) if words else len(name)
    per_line = len(name) if len(name) <= 12 or len(words) == 1 else max(longest, (len(name) + 1) // 2)
    return max(17, min(top, R * 0.27, 1.7 * R / (0.56 * per_line)))


def bubbles(companies, more, box):
    """Top employers as bubbles (area = people) in one accent tint, plus one grey bubble for everyone else."""
    x0, y0, bw, bh = box
    top = math.sqrt(companies[0]["n"])
    rs = [max(math.sqrt(c["n"]), top * 0.7) for c in companies]
    if more:
        rs.append(top * 0.75)
    placed = pack([r * 30 for r in rs], pad=14, aspect=bw / bh)
    minx = min(x - r for x, _, r in placed); maxx = max(x + r for x, _, r in placed)
    miny = min(y - r for _, y, r in placed); maxy = max(y + r for _, y, r in placed)
    s = min(bw / (maxx - minx), bh / (maxy - miny))
    ox = x0 + (bw - (maxx - minx) * s) / 2 - minx * s
    oy = y0 + (bh - (maxy - miny) * s) / 2 - miny * s
    out = []
    items = list(companies) + ([more] if more else [])
    for c, (x, y, r) in zip(items, placed):
        cx, cy, R = ox + x * s, oy + y * s, r * s
        box_css = f"left:{cx - R:.1f}px;top:{cy - R:.1f}px;width:{2 * R:.1f}px;height:{2 * R:.1f}px"
        if c.get("more"):
            out.append(f'<div class="bub more" style="{box_css}"><b>+{c["companies"]:,}</b><span>more companies</span></div>')
            continue
        name = esc(c["name"])
        nf = fit_font(c["name"], R, 34)
        out.append(
            f'<div class="bub" style="{box_css}">'
            f'<img src="{inline(c.get("logo") or "")}" style="width:{R * 0.42:.0f}px;height:{R * 0.42:.0f}px">'
            f'<b style="font-size:{max(24, nf):.0f}px">{name}</b><span>{c["n"]}</span></div>'
        )
    return "".join(out)


def build(d):
    companies = d["companies"][:7]
    people = d["people"]
    more = {"more": True, "companies": d["employers"] - len(companies)} if d["employers"] > len(companies) else None
    lv = d["levels"]
    senior_pct = round(100 * (lv.get("Senior", 0) + lv.get("Lead", 0)) / people) if people else 0
    levels = "".join(f'<div class="row"><span>{k}</span><b>{lv.get(k, 0)}</b></div>' for k in ("Senior", "Lead", "Mid / junior"))
    feeders = "".join(f'<div class="row"><img src="{inline(f.get("logo") or "")}"><span>{esc(f["name"])}</span><b>{f["n"]}</b></div>'
                      for f in d["feeders"][:3])
    role = d["role"].strip()
    title = f'{role[0].upper() + role[1:]}{"" if role.endswith("s") else "s"} in {d["city"]}'
    return f"""<!doctype html><html><head><meta charset="utf-8">
<link href="https://fonts.googleapis.com/css2?family=Newsreader:opsz@6..72&family=Inter:wght@400;500;600&display=swap" rel="stylesheet">
<style>
*{{box-sizing:border-box;margin:0}} body{{width:{W}px;height:{H}px;background:{BG};font-family:Inter,-apple-system,"Segoe UI",system-ui,sans-serif;color:{INK};position:relative;overflow:hidden}}
h1{{position:absolute;left:0;right:0;top:70px;text-align:center;font-family:Newsreader,Georgia,"Times New Roman",serif;font-weight:400;font-size:72px;letter-spacing:-.02em}}
.sub{{position:absolute;left:0;right:0;top:168px;text-align:center;font-size:30px;color:{MUTED}}} .sub b{{color:{INK};font-weight:600}}
.bub{{position:absolute;border-radius:50%;background:#efedfc;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:6px;text-align:center}}
.bub img{{border-radius:22%;object-fit:cover;background:#fff}} .bub b{{font-weight:600;line-height:1.05;padding:0 14px;margin-top:4px}} .bub span{{font-size:26px;color:{VIOLET};font-weight:600;font-variant-numeric:tabular-nums}}
.bub.more{{background:#f0eff3}} .bub.more b{{font-size:34px;color:{MUTED};margin:0}} .bub.more span{{font-size:22px;color:{MUTED};font-weight:500}}
.side{{position:absolute;left:1110px;top:260px;width:410px;display:flex;flex-direction:column;gap:60px}}
.p h3{{font-size:22px;font-weight:600;letter-spacing:.08em;text-transform:uppercase;color:{FAINT};margin-bottom:20px}}
.row{{display:flex;align-items:center;gap:16px;font-size:28px;height:58px;border-bottom:1px solid #ecebf0}} .row:last-child{{border-bottom:0}}
.row img{{width:44px;height:44px;border-radius:11px;object-fit:cover}} .row span{{flex:1;color:{INK}}} .row b{{font-weight:600;font-variant-numeric:tabular-nums}}
.foot{{position:absolute;left:0;right:0;bottom:56px;display:flex;align-items:center;justify-content:center;gap:12px;font-size:26px;color:{MUTED}}} .foot b{{color:{INK};font-weight:600}} .foot img{{height:36px}}
</style></head><body>
<h1>{esc(title)}</h1>
{bubbles(companies, more, (80, 220, 960, 740))}
<div class="side">
  <div class="p"><h3>Seniority</h3>{levels}</div>
  <div class="p"><h3>Worked before at</h3>{feeders}</div>
</div>
<div class="foot">Data by <img src="{inline(MARK)}"> <b>Crustdata</b></div>
</body></html>"""


def find_chrome():
    for c in CHROMES:
        path = c if os.path.isabs(c) and os.path.exists(c) else shutil.which(c)
        if path:
            return path
    return None


def screenshot(page, out):
    chrome = find_chrome()
    if chrome:
        subprocess.run(
            [chrome, "--headless=new", "--disable-gpu", "--no-sandbox", "--hide-scrollbars", f"--window-size={W},{H}",
             "--force-device-scale-factor=2", "--virtual-time-budget=10000", f"--screenshot={os.path.abspath(out)}",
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
        pg.wait_for_timeout(2000)
        pg.screenshot(path=out)
        b.close()
    return True


def main():
    src, out = sys.argv[1], sys.argv[2]
    d = json.load(open(src))
    page = os.path.abspath(os.path.splitext(out)[0] + ".html")
    with open(page, "w") as f:
        f.write(build(d))
    print(out if screenshot(page, out) else page)


if __name__ == "__main__":
    main()
