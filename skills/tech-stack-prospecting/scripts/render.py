#!/usr/bin/env python3
"""Render a tech-stack-prospecting result (the result JSON shaped as SKILL.md spells out) as a PNG.

    python3 render.py result.json out.png

One idea: the fastest-growing companies that use the tool, up to five, as a logo list. Each row: logo, name,
one sub-line (what they do) and the 12-month team growth from verified people. Rows that
failed a sanity check are never drawn. The size split and industry mix go in the chat report.
Drawn as HTML and photographed by headless Chrome at 2x. Every image is inlined as base64.
"""
import base64
import html
import json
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
W, H = 1600, 1060
HERE = os.path.dirname(os.path.abspath(__file__))
INK, MUTED, FAINT, BG, LINE = "#141416", "#6a6a73", "#9a9aa3", "#fbfaf8", "#e7e5ee"
VIOLET, VIOLET_SOFT = "#5547e2", "#e6e3fb"
esc = html.escape
SHORT = {
    "Technology, Information and Internet": "Internet and tech",
    "IT Services and IT Consulting": "IT services",
    "Hospitals and Health Care": "Health care",
    "Computer and Network Security": "Security",
    "Defense and Space Manufacturing": "Defense and space",
    "Financial Services": "Finance",
    "Business Consulting and Services": "Consulting",
    "Staffing and Recruiting": "Staffing",
    "Software Development": "Software",
    "Energy Technology": "Energy tech",
}


def short(ind):
    return SHORT.get(ind, ind or "Other")


def inline(url):
    if not url:
        return ""
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=10) as r:
            data, kind = r.read(), r.headers.get_content_type() or "image/jpeg"
        return f"data:{kind};base64,{base64.b64encode(data).decode()}"
    except Exception:  # noqa: BLE001
        return ""


def mark():
    with open(os.path.join(HERE, "..", "assets", "crustdata-mark.svg"), "rb") as f:
        return "data:image/svg+xml;base64," + base64.b64encode(f.read()).decode()


def logo_tag(c, size):
    src = inline(c.get("logo"))
    if src:
        return f'<img class="lg" src="{src}" style="width:{size}px;height:{size}px">'
    return f'<div class="lg mono" style="width:{size}px;height:{size}px;font-size:{size * 0.42:.0f}px">{esc((c["name"] or "?")[0].upper())}</div>'


def people(n):
    return f"{n:,}"


def build(d):
    """One idea: the fastest-growing companies that use the tool, up to five. Logo, name, one sub-line, one number.
    Uses `ranked` (cross-checked with verified people); an optional `show` list of names picks and orders the rows,
    and an optional `what` per company replaces the industry on the sub-line."""
    ranked = d.get("ranked") or d["companies"]
    if d.get("show"):
        by = {c["name"]: c for c in ranked}
        ranked = [by[n] for n in d["show"] if n in by]
    rows = []
    for c in ranked[:5]:
        g = c.get("verified12m", c.get("growth12m")) or 0
        rows.append(f"""
<div class="row">{logo_tag(c, 96)}
  <div class="nm"><b>{esc(c["name"])}</b><span>{esc(c.get("what") or short(c.get("industry")))}</span></div>
  <div class="gv"><b>+{round(g)}%</b><span>team in 12 months</span></div>
</div>""")
    icp = d.get("icp", {})
    country = {"United States": "US", "United Kingdom": "UK"}.get(icp.get("country"), icp.get("country"))
    where = f"{country} companies" if country else "Companies"
    size = f'{icp.get("minHeadcount"):,} to {icp.get("maxHeadcount"):,} people' if icp.get("maxHeadcount") else f'{icp.get("minHeadcount"):,}+ people'
    return f"""<!doctype html><html><head><meta charset="utf-8">
<link href="https://fonts.googleapis.com/css2?family=Newsreader:opsz@6..72&family=Inter:wght@400;500;600&display=swap" rel="stylesheet">
<style>
*{{box-sizing:border-box;margin:0}} body{{width:{W}px;height:{H}px;background:{BG};font-family:Inter,-apple-system,"Segoe UI",system-ui,sans-serif;color:{INK};position:relative;overflow:hidden}}
h1{{position:absolute;left:0;right:0;top:64px;text-align:center;font-family:Newsreader,Georgia,"Times New Roman",serif;font-weight:400;font-size:72px;letter-spacing:-.02em}}
.sub{{position:absolute;left:0;right:0;top:164px;text-align:center;font-size:32px;color:{MUTED}}}
.list{{position:absolute;left:160px;right:160px;top:250px}}
.row{{display:flex;align-items:center;gap:36px;height:132px;border-bottom:1px solid {LINE}}} .row:last-child{{border-bottom:none}}
.lg{{border-radius:22px;object-fit:cover;flex:none;background:#eee}} .mono{{display:flex;align-items:center;justify-content:center;background:{VIOLET_SOFT};color:{VIOLET};font-weight:600}}
.nm{{flex:1;min-width:0}} .nm b{{display:block;font-size:40px;font-weight:600}} .nm span{{display:block;font-size:28px;color:{MUTED};margin-top:6px}}
.gv{{text-align:right}} .gv b{{display:block;font-family:Newsreader,Georgia,"Times New Roman",serif;font-weight:400;font-size:60px;line-height:1;color:{VIOLET}}} .gv span{{font-size:24px;color:{MUTED}}}
.foot{{position:absolute;left:0;right:0;bottom:48px;display:flex;justify-content:center;align-items:center;gap:12px;font-size:28px;color:{MUTED}}} .foot b{{color:{INK};font-weight:600}} .foot img{{height:36px}}
</style></head><body>
<h1>Fast-growing {esc(where)} on {esc(d["tech"])}</h1>
<div class="sub">{esc(size)} · team growth in the last 12 months</div>
<div class="list">{"".join(rows)}</div>
<div class="foot">Data by <img src="{mark()}"> <b>Crustdata</b></div>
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
