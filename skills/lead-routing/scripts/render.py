#!/usr/bin/env python3
"""Render a lead-routing result (the result JSON shaped as SKILL.md spells out) as leads flowing into segment buckets.

    python3 render.py result.json out.png

Left: up to 6 leads (logo, company, email domain). Right: one bucket per segment with its rule, owner
and count. A curve joins each lead to its bucket. Drawn as HTML/SVG and photographed by headless Chrome at 2x.
Logos are inlined as base64.
"""
import base64
import html
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.request

CHROMES = [
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Chromium.app/Contents/MacOS/Chromium",
    "google-chrome", "google-chrome-stable", "chromium", "chromium-browser",
]
W, H = 1600, 1200
HERE = os.path.dirname(os.path.abspath(__file__))
INK, MUTED, FAINT, LINE, BG = "#141416", "#6a6a73", "#a3a3ab", "#e4e2ea", "#fbfaf8"
VIOLET, VIOLET_SOFT = "#5547e2", "#f1effd"
esc = html.escape


def inline(url):
    """Fetch an image once and return it as a data: URI, so the PNG and the HTML never depend on the network."""
    if not url:
        return ""
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "render"}), timeout=15) as r:
            kind = r.headers.get("Content-Type", "image/jpeg").split(";")[0]
            return f"data:{kind};base64," + base64.b64encode(r.read()).decode()
    except Exception:  # noqa: BLE001
        return ""


def logo_or_letter(l):
    """The company logo, or a grey tile with the domain's first letter (personal email, company not found)."""
    src = inline(l.get("logo"))
    if src:
        return src
    letter = esc((l.get("company") or l["email"].split("@")[1])[:1].upper())
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="96" height="96"><rect width="96" height="96" rx="20" fill="#ecebe7"/>'
           f'<text x="48" y="62" font-family="Inter,Helvetica,Arial,sans-serif" font-size="44" font-weight="600" '
           f'text-anchor="middle" fill="#6b6a66">{letter}</text></svg>')
    return "data:image/svg+xml;base64," + base64.b64encode(svg.encode()).decode()


def mark():
    return "data:image/svg+xml;base64," + base64.b64encode(open(os.path.join(HERE, "..", "assets", "crustdata-mark.svg"), "rb").read()).decode()



def page(d):
    leads = d["leads"][:6]
    more = len(d["leads"]) - len(leads)
    segs = d["rules"]["segments"]
    top, rowh = 320, 136
    ys = {id(l): top + i * rowh + rowh / 2 for i, l in enumerate(leads)}
    span = len(leads) * rowh
    bh = span / len(segs)
    by = {s["name"]: top + i * bh + bh / 2 for i, s in enumerate(segs)}
    count = {s["name"]: sum(1 for l in d["leads"] if l["segment"] == s["name"]) for s in segs}
    x0, x1 = 610, 990
    curves = "".join(
        f'<path d="M{x0},{ys[id(l)]:.0f} C{(x0 + x1) / 2},{ys[id(l)]:.0f} {(x0 + x1) / 2},{by[l["segment"]]:.0f} {x1},{by[l["segment"]]:.0f}" '
        f'stroke="{VIOLET}" stroke-opacity=".35" stroke-width="4" fill="none"/>' for l in leads)
    dots = "".join(f'<circle cx="{x1}" cy="{by[s["name"]]:.0f}" r="9" fill="{VIOLET}"/>' for s in segs)

    def rule(i, s):
        lo = s.get("minHeadcount") or 0
        hi = segs[i - 1].get("minHeadcount") if i > 0 else None
        return f"{lo:,}+ people" if hi is None else (f"under {hi:,} people" if lo == 0 else f"{lo:,} to {hi - 1:,} people")

    def owner(s):
        o = [re.sub(r"\s*\(.*?\)|\s+\d+$", "", x) for x in (s.get("owners") or ["no owner"])]
        return o[0] if len(set(o)) == 1 else " / ".join(dict.fromkeys(o))

    rows = "".join(
        f'<div class="lead" style="top:{ys[id(l)] - 46:.0f}px"><img src="{logo_or_letter(l)}">'
        f'<div><b>{esc(l.get("company") or l["email"].split("@")[1])}</b><span>@{esc(l["email"].split("@")[1])}</span></div></div>'
        for l in leads)
    buckets = "".join(
        f'<div class="seg" style="top:{by[s["name"]] - 60:.0f}px"><div><b>{esc(s["name"])}</b>'
        f'<span>{rule(i, s)} · {esc(owner(s))}</span></div>'
        f'<em>{count[s["name"]]}</em></div>' for i, s in enumerate(segs))
    sub = " · ".join(f"<b>{count[s['name']]}</b> {esc(s['name'].lower())}" for s in segs)
    more_line = f'<div class="more" style="top:{top + span + 10}px">+{more} more</div>' if more > 0 else ""
    return f"""<!doctype html><html><head><meta charset="utf-8">
<link href="https://fonts.googleapis.com/css2?family=Newsreader:opsz@6..72&family=Inter:wght@400;500;600&display=swap" rel="stylesheet">
<style>
*{{box-sizing:border-box;margin:0}} body{{width:{W}px;height:{H}px;background:{BG};font-family:Inter,sans-serif;color:{INK};position:relative;overflow:hidden}}
h1{{position:absolute;left:0;right:0;top:80px;text-align:center;font-family:Newsreader,serif;font-weight:400;font-size:76px;letter-spacing:-.02em}}
.sub{{position:absolute;left:0;right:0;top:184px;text-align:center;font-size:30px;color:{MUTED}}} .sub b{{color:{INK};font-weight:600}}
svg{{position:absolute;left:0;top:0}}
.lead{{position:absolute;left:110px;width:520px;height:92px;display:flex;align-items:center;gap:24px}}
.lead img{{width:72px;height:72px;border-radius:16px;object-fit:cover;background:#fff}}
.lead b{{display:block;font-size:32px;font-weight:600}} .lead span{{display:block;font-size:24px;color:{MUTED};margin-top:4px}}
.seg{{position:absolute;left:1005px;width:515px;height:120px;display:flex;align-items:center;justify-content:space-between;gap:24px;padding-left:16px}}
.seg b{{display:block;font-family:Newsreader,serif;font-weight:400;font-size:46px;letter-spacing:-.01em}} .seg span{{display:block;font-size:24px;color:{MUTED};margin-top:6px}}
.seg em{{font-style:normal;font-size:64px;font-weight:600;color:{VIOLET};font-variant-numeric:tabular-nums}}
.more{{position:absolute;left:206px;font-size:24px;color:{FAINT}}}
.foot{{position:absolute;left:0;right:0;bottom:52px;display:flex;align-items:center;justify-content:center;gap:12px;font-size:26px;color:{MUTED}}} .foot b{{color:{INK};font-weight:600}} .foot img{{height:36px}}
</style></head><body>
<h1>Every signup, routed by company size</h1>
<div class="sub">{len(d["leads"])} signup emails</div>
<svg width="{W}" height="{H}">{curves}{dots}</svg>
{rows}{buckets}{more_line}
<div class="foot">Data by <img src="{mark()}"> <b>Crustdata</b></div>
</body></html>"""


def find_chrome():
    for c in CHROMES:
        path = c if os.path.isabs(c) and os.path.exists(c) else shutil.which(c)
        if path:
            return path
    return None


def screenshot(page_path, out):
    chrome = find_chrome()
    if chrome:
        subprocess.run([chrome, "--headless=new", "--disable-gpu", "--no-sandbox", "--hide-scrollbars", f"--window-size={W},{H}",
                        "--force-device-scale-factor=2", "--virtual-time-budget=10000", f"--screenshot={os.path.abspath(out)}",
                        f"file://{page_path}"], check=True, capture_output=True)
        return True
    try:
        from playwright.sync_api import sync_playwright  # type: ignore
    except ImportError:
        return False
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": W, "height": H}, device_scale_factor=2)
        pg.goto(f"file://{page_path}")
        pg.wait_for_timeout(2000)
        pg.screenshot(path=out)
        b.close()
    return True


if __name__ == "__main__":
    data = json.load(open(sys.argv[1]))
    out = sys.argv[2] if len(sys.argv) > 2 else "lead-routing.png"
    html_path = os.path.splitext(out)[0] + ".html"
    open(html_path, "w").write(page(data))
    if not screenshot(os.path.abspath(html_path), out):
        print(f"No Chrome or Playwright found. Open {html_path} in a browser instead.")
    else:
        print(out)
