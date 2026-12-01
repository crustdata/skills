#!/usr/bin/env python3
"""Render a competitive-landscape result (the result JSON that SKILL.md describes) as a PNG comparison grid.

    python3 render.py result.json out.png

One idea: you next to up to three competitors (four columns), yours highlighted. Four rows: verified team and its
12-month change, sales and engineering share of the team, open roles posted in 90 days (and the function with the
most), and the latest funding event. A column is drawn only when its funding was checked on the web
(`funding.verified` and `funding.line`) and every number is present. Senior hires go in the report, not the image.
Drawn as HTML and photographed by headless Chrome at 2x. Every image is inlined as base64.
"""
import base64
import html
import json
import os
import re
import shutil
import subprocess
import sys
import urllib.request

CHROMES = [
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Chromium.app/Contents/MacOS/Chromium",
    "google-chrome", "google-chrome-stable", "chromium", "chromium-browser",
]
W, H = 1600, 1080
HERE = os.path.dirname(os.path.abspath(__file__))
INK, MUTED, FAINT, BG, LINE = "#141416", "#6a6a73", "#9a9aa3", "#fbfaf8", "#e7e5ee"
VIOLET, VIOLET_SOFT, GREEN, RED = "#5547e2", "#efedfd", "#1f8a4c", "#c2410c"
FN_COLORS = {"Engineering": "#5547e2", "Sales": "#f0a35e", "Marketing": "#2bb3a3", "Customer success": "#e86a9a",
             "Product": "#8b83ee", "Operations": "#9a9aa3", "Other": "#d9d7e2"}
esc = html.escape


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


def rank(title):
    t = (title or "").lower()
    if re.search(r"\b(chief|c[a-z]o)\b", t):
        return 0
    if re.search(r"\b(svp|evp|vp|vice president|president|general manager)\b", t):
        return 1
    if re.search(r"\bhead of\b", t):
        return 2
    return 3


def short_title(t):
    """A title that fits one line at card size: drop brackets, 'Proposed', 'Global', and anything after a comma,
    dash or ' and '; then cut at a word boundary."""
    t = re.sub(r"\s*\(.*?\)", "", t or "")
    t = re.sub(r"^(proposed|global|interim)\s+", "", t, flags=re.I)
    parts = [x.strip() for x in re.split(r",| - | – | and | & ", t) if x.strip()]
    t = parts[0] if parts else t
    if len(parts) > 1 and len(t.split()) == 1:          # "VP, Product" -> "VP Product"
        t = f"{t} {parts[1]}"
    t = t.replace("Senior Vice President", "SVP").replace("Vice President", "VP").replace("Chief Information Officer", "CIO")
    if len(t) <= 21:
        return t
    cut = t[:21].rsplit(" ", 1)[0]
    return cut.rstrip(" ,of") + "…"


def cell_team(c):
    ch = c.get("change12m")
    chg = "" if ch is None else f'{"+" if ch >= 0 else ""}{round(ch)}% in a year'
    return f'<div class="big">{c["team"]:,}</div><div class="sm">{chg}</div>'


def cell_split(c):
    team = c.get("team") or 1
    bf = c.get("byFunction") or {}
    pct = lambda k: round(100 * (bf.get(k) or 0) / team)
    return f'<div class="two"><span>Sales</span><b>{pct("Sales")}%</b></div><div class="two"><span>Engineering</span><b>{pct("Engineering")}%</b></div>'


def cell_roles(c):
    o = c.get("openRoles") or {}
    posted, bf = o.get("posted"), o.get("byFunction") or {}
    top = max(((k, v) for k, v in bf.items() if k != "Other"), key=lambda x: x[1], default=None)
    return f'<div class="big">{posted:,}</div><div class="sm">{"mostly " + top[0].lower() if top else ""}</div>'


def cell_funding(c):
    f = c.get("funding") or {}
    return f'<div class="fl">{esc(f["line"])}</div><div class="sm">{esc(f.get("when") or "")}</div>'


def build(d):
    """One idea: you next to up to three competitors, four rows. Columns with an unconfirmed funding line or a
    missing number are left out of the image (they stay in the report)."""
    ok = lambda c: c.get("team") is not None and (c.get("openRoles") or {}).get("posted") is not None and (c.get("funding") or {}).get("verified") and (c.get("funding") or {}).get("line")
    cs = [c for c in d["companies"] if ok(c)]
    cs = ([c for c in cs if c.get("you")] + [c for c in cs if not c.get("you")])[:4]
    if not cs:
        sys.exit("No company has a checked funding line and all four numbers, so there is nothing to draw.")
    n = len(cs)
    you = next((c for c in cs if c.get("you")), cs[0])
    heads = "".join(f"""
<div class="col{' you' if c.get('you') else ''}" style="grid-column:{i + 2}">
  <img src="{inline(c.get("logo"))}"><div class="cn">{esc(c["name"])}</div>
</div>""" for i, c in enumerate(cs))
    rows = [("Team", cell_team), ("Share of team", cell_split), ("Jobs posted, 90 days", cell_roles), ("Latest funding", cell_funding)]
    body = ""
    for r, (label, fn) in enumerate(rows):
        body += f'<div class="lab" style="grid-row:{r + 2}">{label}</div>'
        for i, c in enumerate(cs):
            body += f'<div class="cell{" you" if c.get("you") else ""}" style="grid-row:{r + 2};grid-column:{i + 2}">{fn(c)}</div>'
    others = [c["name"] for c in cs if c is not you]
    vs = ", ".join(others[:-1]) + " and " + others[-1] if len(others) > 1 else others[0]
    return f"""<!doctype html><html><head><meta charset="utf-8">
<link href="https://fonts.googleapis.com/css2?family=Newsreader:opsz@6..72&family=Inter:wght@400;500;600&display=swap" rel="stylesheet">
<style>
*{{box-sizing:border-box;margin:0}} body{{width:{W}px;height:{H}px;background:{BG};font-family:Inter,-apple-system,"Segoe UI",system-ui,sans-serif;color:{INK};position:relative;overflow:hidden}}
h1{{position:absolute;left:0;right:0;top:56px;text-align:center;font-family:Newsreader,Georgia,"Times New Roman",serif;font-weight:400;font-size:70px;letter-spacing:-.02em}}
.sub{{position:absolute;left:0;right:0;top:152px;text-align:center;font-size:32px;color:{MUTED}}}
.grid{{position:absolute;left:80px;right:80px;top:226px;display:grid;grid-template-columns:300px repeat({n},minmax(0,1fr));grid-template-rows:150px 140px 130px 140px 140px;column-gap:16px}}
.col{{grid-row:1;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:12px;border-radius:24px 24px 0 0}}
.col img{{width:72px;height:72px;border-radius:18px;object-fit:cover}} .cn{{font-size:34px;font-weight:600}}
.col.you,.cell.you{{background:{VIOLET_SOFT}}} .cell.you:last-child{{border-radius:0 0 24px 24px}}
.cell{{border-top:1px solid {LINE};padding:22px 22px 0;display:flex;flex-direction:column;gap:8px;min-width:0}}
.lab{{grid-column:1;border-top:1px solid {LINE};padding-top:26px;font-size:28px;font-weight:600}}
.big{{font-family:Newsreader,Georgia,"Times New Roman",serif;font-size:58px;line-height:1}} .sm{{font-size:25px;color:{MUTED};white-space:nowrap}}
.two{{display:flex;justify-content:space-between;gap:14px;font-size:26px;max-width:250px}} .two span{{color:{MUTED}}} .two b{{font-weight:600}}
.fl{{font-size:28px;font-weight:600;line-height:1.2}}
.foot{{position:absolute;left:0;right:0;bottom:48px;display:flex;justify-content:center;align-items:center;gap:12px;font-size:28px;color:{MUTED}}} .foot b{{color:{INK};font-weight:600}} .foot img{{height:36px}}
</style></head><body>
<h1>{esc(you["name"])} vs. {esc(vs)}</h1>
<div class="sub">Who is growing, and what they hire for</div>
<div class="grid">{heads}{body}</div>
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
