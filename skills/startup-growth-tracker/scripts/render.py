#!/usr/bin/env python3
"""Render a startup-growth-tracker result (the result JSON that SKILL.md describes) as a ranked growth chart.

    python3 render.py result.json out.png

Six rows, fastest first: logo, name, one sub-line (last round and head count then and now), one bar for 6-month
headcount growth. Images are inlined, so the HTML next to the PNG stands alone. Photographed by headless Chrome at 2x.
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

ROWS = 6


def sub_line(r):
    parts = [STAGE.get(r.get("round"), (r.get("round") or "").replace("_", " ").title()), money(r.get("amount")), r.get("roundNote") or ""]
    head = ", ".join(p for p in parts if p)
    return f"{head} · {r['from']} → {r['to']} people" if head else f"{r['from']} → {r['to']} people"


def stages_label(st):
    names = [STAGE.get(s, s.replace("_", " ").title()) for s in st]
    return names[0] if len(names) == 1 else f"{names[0]} to {names[-1]}"


def build(d):
    W, H = 1600, 1200
    rows = d["breakouts"][:ROWS]
    top = max(r["growth"] for r in rows) or 1
    where = d.get("label") or d.get("sector") or ""
    if d.get("city"):
        where = f"{where} in {d['city']}" if where else d["city"]
    body = "".join(f"""<div class="row"><img src="{inline(r.get('logo'))}">
<div class="who"><div class="nm">{E(r['name'])}</div><div class="rd">{E(sub_line(r))}</div></div>
<div class="bar"><i style="width:{max(6, 520 * r['growth'] / top):.0f}px"></i><b>+{r['growth']:.0f}%</b></div></div>""" for r in rows)
    css = f""".list{{position:absolute;top:270px;left:120px;right:120px}}
.row{{display:flex;align-items:center;height:118px}} .row>*{{flex-shrink:0}}
.row img{{width:64px;height:64px;border-radius:14px;object-fit:cover}}
.who{{width:560px;margin-left:24px}} .nm{{font-size:32px;font-weight:600}} .rd{{font-size:24px;color:#6a6a73;margin-top:6px}}
.bar{{display:flex;align-items:center;gap:18px}} .bar i{{display:block;height:34px;border-radius:8px;background:{ACCENT}}}
.bar b{{font-size:32px;font-weight:600;font-variant-numeric:tabular-nums}}"""
    head = f'<h1>Breakout {E(where)} startups</h1><div class="sub">{E(stages_label(d["stages"]))} · headcount growth, last 6 months</div>'
    return W, H, page(W, H, css, head + f'<div class="list">{body}</div>')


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
