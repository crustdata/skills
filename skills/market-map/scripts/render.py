#!/usr/bin/env python3
"""Render a market map (the result JSON from SKILL.md, after the agent's review) as a PNG.

    python3 render.py result.json market-map.png

A classic market map: one group per sub-category (a name in the accent colour over a hairline), and under it the
group's biggest companies by headcount (`show`, default 5) as logos with the name and ONE number: total raised
(`raisedLabel` if set). Logo size hints at headcount. Companies whose domain is in `exclude` are skipped, and a
company with no logo is skipped too (no letter placeholders on a public image). Logos are base64-inlined.
Drawn as HTML and photographed by headless Chrome at 2x.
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
W, H = 1600, 1000
HERE = os.path.dirname(os.path.abspath(__file__))
INK, MUTED, BG, LINE, ACCENT = "#141416", "#6a6a73", "#fbfaf8", "#e4e2ea", "#5547e2"
esc = html.escape


def data_uri(url):
    if not url:
        return ""
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "market-map-render"}), timeout=15) as r:
            body, kind = r.read(), r.headers.get_content_type() or "image/jpeg"
        return f"data:{kind};base64,{base64.b64encode(body).decode()}"
    except Exception:  # noqa: BLE001 (no logo: the company is left off the image)
        return ""


def money(c):
    if c.get("raisedLabel"):
        return c["raisedLabel"]
    v = c.get("raised")
    if not v:
        return ""
    return f"${v / 1e9:.1f}B" if v >= 1e9 else f"${v / 1e6:.0f}M"


def logo_px(hc):
    """Logo edge in px from the square root of headcount: 60 px at 20 people or fewer, 104 px at 1,000 or more."""
    t = (math.sqrt(max(hc, 20)) - math.sqrt(20)) / (math.sqrt(1000) - math.sqrt(20))
    return round(60 + 44 * min(1.0, max(0.0, t)))


def group(cat, show, excl):
    tiles = []
    for c in sorted(cat["companies"], key=lambda c: -(c.get("headcount") or 0)):
        if (c.get("domain") or "").lower() in excl or not money(c):
            continue
        uri = data_uri(c.get("logo"))
        if not uri:
            continue
        s = logo_px(c.get("headcount") or 0)
        tiles.append(f'<div class="t"><div class="lg"><img src="{uri}" style="width:{s}px;height:{s}px"></div>'
                     f'<b>{esc(c["name"])}</b><span>{esc(money(c))}</span></div>')
        if len(tiles) == show:
            break
    return f'<section><h2>{esc(cat["name"])}</h2><div class="row">{"".join(tiles)}</div></section>'


def build(d):
    show = d.get("show", 5)
    excl = {x.lower() for x in d.get("exclude", [])}
    groups = "".join(group(cat, show, excl) for cat in d["categories"])
    mark = "file://" + os.path.join(HERE, "..", "assets", "crustdata-mark.svg")
    return f"""<!doctype html><html><head><meta charset="utf-8">
<link href="https://fonts.googleapis.com/css2?family=Newsreader:opsz@6..72&family=Inter:wght@400;500;600;700&display=swap" rel="stylesheet">
<style>
*{{box-sizing:border-box;margin:0}} body{{width:{W}px;height:{H}px;background:{BG};font-family:Inter,-apple-system,"Segoe UI",system-ui,sans-serif;color:{INK};position:relative;overflow:hidden}}
h1{{text-align:center;font-family:Newsreader,Georgia,"Times New Roman",serif;font-weight:400;font-size:68px;letter-spacing:-.02em;margin-top:44px}}
.sub{{text-align:center;font-size:26px;color:{MUTED};margin-top:8px}}
.grid{{position:absolute;left:80px;right:80px;top:215px;display:grid;grid-template-columns:1fr 1fr;column-gap:90px;row-gap:90px}}
h2{{font-size:28px;font-weight:700;color:{ACCENT};padding-bottom:10px;border-bottom:2px solid {LINE};margin-bottom:16px}}
.row{{display:flex;justify-content:space-between}}
.t{{width:128px;display:flex;flex-direction:column;align-items:center;text-align:center}}
.lg{{height:108px;display:flex;align-items:flex-end;justify-content:center;margin-bottom:10px}}
.lg img{{border-radius:22%;object-fit:cover}}
.t b{{font-size:24px;font-weight:600;line-height:1.1;white-space:nowrap}} .t span{{font-size:24px;color:{MUTED};margin-top:4px;font-variant-numeric:tabular-nums}}
.foot{{position:absolute;left:0;right:0;bottom:40px;display:flex;align-items:center;justify-content:center;gap:12px;font-size:26px;color:{MUTED}}} .foot b{{color:{INK};font-weight:600}} .foot img{{height:36px}}
</style></head><body>
<h1>{esc(d.get("title") or f'The {d["sector"]} market')}</h1>
<div class="sub">{esc(d.get("subtitle") or "Logo size shows headcount · the number is total raised")}</div>
<div class="grid">{groups}</div>
<div class="foot">Data by <img src="{mark}"> <b>Crustdata</b></div>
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
