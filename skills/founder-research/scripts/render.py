#!/usr/bin/env python3
"""Render a founder-research result (the result JSON that SKILL.md describes) as a team card.

    python3 render.py result.json out.png

One column per founder: face, name, years of experience, then up to three past companies (founded ones first)
with one plain line each; the main school sits in the line under the name. Images are inlined, so the HTML next to the PNG stands alone.
Photographed by headless Chrome at 2x.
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
from datetime import date

CHROMES = [
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Chromium.app/Contents/MacOS/Chromium",
    "google-chrome", "google-chrome-stable", "chromium", "chromium-browser",
]
ACCENT = "#5547E2"
MARK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "crustdata-mark.svg")
E = html.escape
_cache = {}


def inline(src):
    """Every image goes into the page as a data URI, so the HTML stands alone and the PNG never misses a logo."""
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


def money(x):
    if not x:
        return ""
    return (f"${x / 1e9:.2f}".rstrip("0").rstrip(".") + "B") if x >= 1e9 else f"${x / 1e6:.0f}M"


STAGE = {"pre_seed": "Pre-seed", "seed": "Seed", "series_a": "Series A", "series_b": "Series B", "series_c": "Series C",
         "series_d": "Series D", "series_e": "Series E", "series_f": "Series F", "series_g": "Series G"}

# One style for every card: off-white page, Newsreader title, Inter text, one accent, rows on the background.
BASE_CSS = """*{{box-sizing:border-box;margin:0}}
body{{width:{W}px;height:{H}px;background:#fbfaf8;font-family:Inter,-apple-system,"Segoe UI",system-ui,sans-serif;color:#141416;position:relative;overflow:hidden}}
h1{{position:absolute;left:0;right:0;text-align:center;top:72px;font-family:Newsreader,Georgia,"Times New Roman",serif;font-weight:400;font-size:72px;letter-spacing:-0.02em}}
.sub{{position:absolute;left:0;right:0;text-align:center;top:170px;font-size:28px;color:#6a6a73}}
.foot{{position:absolute;left:0;right:0;bottom:52px;display:flex;align-items:center;justify-content:center;gap:12px;font-size:26px;color:#6a6a73}}
.foot b{{color:#141416;font-weight:600}} .foot img{{height:34px}}"""
FONTS = '<link href="https://fonts.googleapis.com/css2?family=Newsreader:opsz@6..72&family=Inter:wght@400;500;600&display=swap" rel="stylesheet">'


def page(w, h, css, body):
    return (f'<!doctype html><html><head><meta charset="utf-8">{FONTS}<style>{BASE_CSS.format(W=w, H=h)}\n{css}</style></head>'
            f'<body>{body}<div class="foot">Data by <img src="{inline(MARK)}"> <b>Crustdata</b></div></body></html>')

PRIOR = 3


def yr(s):
    return s[:4] if s else "now"


def role_line(x):
    if x.get("exit") == "acquired":
        by = f"sold to {x['acquirer']}" if x.get("acquirer") else "acquired"
        return f"Founder, {by}" + (f" in {x['acquiredYear']}" if x.get("acquiredYear") else "")
    if x.get("founder"):
        return f"Founder, {yr(x.get('start'))} to {yr(x.get('end'))}"
    return f"{yr(x.get('start'))} to {yr(x.get('end'))}, last as {x.get('title') or ''}"   # a title is only the LAST one held there


def pick_roles(f):
    """Founded companies first, then the most senior or most recent; only rows with a real logo."""
    rows = [x for x in f["prior"] if x.get("logo")]
    founded = [x for x in rows if x.get("founder")]
    other = [x for x in rows if not x.get("founder")]
    return (founded + other)[:PRIOR]


def school_line(f):
    s = (f.get("schools") or [None])[0]
    if not s:
        return ""
    deg = (s.get("degrees") or [""])[0]
    return f'<div class="job"><img src="{inline(s.get("logo"))}"><div><div class="co">{E(s["school"])}</div><div class="ti">{E(deg)}</div></div></div>'


def col(f, width):
    school = (f.get("schools") or [{}])[0].get("school", "")
    school = school.replace(" University", "").replace("University of ", "")   # "Princeton", "Stanford": one line
    yrs = " · ".join(x for x in [f"{f['years']} years of experience" if f.get("years") is not None else "", school] if x)
    roles = "".join(f'''<div class="job"><img src="{inline(x.get('logo'))}"><div><div class="co">{E(x['company'])}</div>
<div class="ti">{E(role_line(x))}</div></div></div>''' for x in pick_roles(f))
    return f'''<div class="col" style="width:{width}px"><div class="who"><img class="face" src="{inline(f.get('face'))}">
<div><div class="nm">{E(f['name'])}</div><div class="role">{E(yrs)}</div></div></div>{roles}</div>'''


def build(d):
    W, H = 1600, 1200
    c, team = d["company"], d["team"][:3]
    n = max(1, len(team))
    width = min(620, (W - 240 - 80 * (n - 1)) // n)
    css = f""".top{{position:absolute;left:0;right:0;top:66px;display:flex;justify-content:center;align-items:center;gap:24px}}
.top img{{width:76px;height:76px;border-radius:18px}} .top h1{{position:static}}
.cols{{position:absolute;top:270px;left:120px;right:120px;display:flex;justify-content:center;gap:80px;align-items:flex-start}}
.who{{display:flex;gap:26px;align-items:center;margin-bottom:34px}}
.face{{width:128px;height:128px;border-radius:50%;object-fit:cover}}
.nm{{font-size:38px;font-weight:600;letter-spacing:-.01em}} .role{{font-size:26px;color:{ACCENT};margin-top:6px;font-weight:500}}
.job{{display:flex;gap:20px;align-items:center;height:110px}}
.job img{{width:60px;height:60px;border-radius:14px;object-fit:cover;flex-shrink:0}}
.co{{font-size:30px;font-weight:600}} .ti{{font-size:24px;color:#6a6a73;margin-top:4px}}"""
    head = f'''<div class="top"><img src="{inline(c.get('logo'))}"><h1>Who founded {E(c['name'])}</h1></div>
<div class="sub">{E(c.get('domain') or '')} · founding team</div>'''
    return W, H, page(W, H, css, head + f'<div class="cols">{"".join(col(f, width) for f in team)}</div>')


def find_chrome():
    for c in CHROMES:
        path = c if os.path.isabs(c) and os.path.exists(c) else shutil.which(c)
        if path:
            return path
    return None


def screenshot(page_path, out, w, h):
    """PNG through a local Chrome/Chromium, else Playwright. Returns False when neither is there."""
    chrome = find_chrome()
    if chrome:
        subprocess.run(
            [chrome, "--headless=new", "--disable-gpu", "--no-sandbox", "--hide-scrollbars", f"--window-size={w},{h}",
             "--force-device-scale-factor=2", "--virtual-time-budget=8000", f"--screenshot={os.path.abspath(out)}",
             f"file://{page_path}"],
            check=True, capture_output=True,
        )
        return True
    try:
        from playwright.sync_api import sync_playwright  # type: ignore
    except ImportError:
        return False
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": w, "height": h}, device_scale_factor=2)
        pg.goto(f"file://{page_path}")
        pg.wait_for_timeout(1500)
        pg.screenshot(path=out)
        b.close()
    return True


def main():
    src, out = sys.argv[1], sys.argv[2]
    w, h, doc = build(json.load(open(src)))
    path = os.path.abspath(os.path.splitext(out)[0] + ".html")
    with open(path, "w") as f:
        f.write(doc)
    print(out if screenshot(path, out, w, h) else path)


if __name__ == "__main__":
    main()
