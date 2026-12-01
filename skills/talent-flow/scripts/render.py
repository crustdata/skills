#!/usr/bin/env python3
"""Render a talent-flow result (the result JSON its SKILL.md describes) as a PNG chart.

    python3 render.py result.json out.png

Came-from companies on the left, the company in the middle, went-to companies on the right, ribbons sized by
people. Drawn as SVG in an HTML page and photographed by headless Chrome at 2x.
"""
import base64
import html
import shutil
import json
import os
import subprocess
import sys
import urllib.request
import tempfile
from datetime import date

CHROMES = [
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Chromium.app/Contents/MacOS/Chromium",
    "google-chrome", "google-chrome-stable", "chromium", "chromium-browser",
]
W, H = 1600, 1000
TOP, ROW = 330, 118
IN_COLOR, OUT_COLOR = "#5547e2", "#a3a3ad"
MARK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "crustdata-mark.svg")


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


def month_range(win):
    a, b = (date.fromisoformat(x) for x in win)
    last = date(b.year - (b.month == 1), (b.month - 2) % 12 + 1, 1)
    return f"{a.strftime('%b')} – {last.strftime('%b %Y')}"


def side(items, x_label, x_edge, align, color):
    rows, ribbons = [], []
    total = sum(i["n"] for i in items) or 1
    # centre the stacked ribbon ends on the company block
    stack_h = sum(max(10, i["n"] * 8) + 4 for i in items) - 4
    block_top, block_h = TOP - 30, (len(items) - 1) * ROW + 60
    cx_top = block_top + (block_h - stack_h) / 2
    stack = 0
    for k, it in enumerate(items):
        y = TOP + k * ROW
        thick = max(10, it["n"] * 8)
        logo = inline(it.get("logo") or "")
        name = html.escape(it["name"])
        if align == "left":
            rows.append(
                f'<div class="row" style="left:{x_label}px;top:{y - 30}px;flex-direction:row">'
                f'<img src="{logo}"><span class="nm">{name}</span><span class="n">{it["n"]}</span></div>'
            )
        else:
            rows.append(
                f'<div class="row" style="left:{x_label}px;top:{y - 30}px;flex-direction:row">'
                f'<span class="n">{it["n"]}</span><img src="{logo}"><span class="nm">{name}</span></div>'
            )
        # ribbon from the row to a stacked slot on the company block
        y0, y1 = y, cx_top + stack + thick / 2
        stack += thick + 4
        xa, xb = (x_edge, 700) if align == "left" else (900, x_edge)
        ya, yb = (y0, y1) if align == "left" else (y1, y0)
        mid = (xa + xb) / 2
        ribbons.append(
            f'<path d="M{xa},{ya} C{mid},{ya} {mid},{yb} {xb},{yb}" stroke="{color}" stroke-opacity="0.22" '
            f'stroke-width="{thick}" fill="none" stroke-linecap="butt"/>'
        )
    return rows, ribbons, total


def build(d):
    left_rows, left_rib, _ = side(d["came_from"][:5], 90, 470, "left", IN_COLOR)
    right_rows, right_rib, _ = side(d["went_to"][:5], 1140, 1130, "right", OUT_COLOR)
    n = max(len(d["came_from"][:5]), len(d["went_to"][:5]))
    block_h = (n - 1) * ROW + 60
    return f"""<!doctype html><html><head><meta charset="utf-8">
<link href="https://fonts.googleapis.com/css2?family=Newsreader:opsz@6..72&family=Inter:wght@400;500;600&display=swap" rel="stylesheet">
<style>
*{{box-sizing:border-box;margin:0}} body{{width:{W}px;height:{H}px;background:#fbfaf8;font-family:Inter,-apple-system,"Segoe UI",system-ui,sans-serif;color:#141416;position:relative;overflow:hidden}}
h1{{position:absolute;left:0;right:0;text-align:center;top:70px;font-family:Newsreader,Georgia,"Times New Roman",serif;font-weight:400;font-size:72px;letter-spacing:-0.02em}}
.sub{{position:absolute;left:0;right:0;text-align:center;top:168px;font-size:30px;color:#6a6a73}} .sub b{{color:#141416;font-weight:600}}
.lab{{position:absolute;top:250px;font-size:22px;font-weight:600;letter-spacing:.12em;text-transform:uppercase;color:#6a6a73}}
.row{{position:absolute;display:flex;align-items:center;gap:16px;height:60px;width:380px}}
.row img{{width:52px;height:52px;border-radius:10px;object-fit:cover;background:#eee;box-shadow:0 0 0 1px rgba(0,0,0,.08)}}
.nm{{font-size:28px;font-weight:500;line-height:1.1;max-width:250px}}
.n{{font-size:28px;font-weight:600;font-variant-numeric:tabular-nums;color:#141416}}
.co{{position:absolute;left:700px;top:{TOP - 26}px;width:200px;height:{block_h}px;border-radius:20px;background:#141416;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:16px;color:#fff}}
.co img{{width:84px;height:84px;border-radius:18px;background:#fff}} .co span{{font-size:32px;font-weight:600}}
.foot{{position:absolute;left:0;right:0;bottom:56px;display:flex;align-items:center;justify-content:center;gap:12px;font-size:26px;color:#6a6a73}} .foot b{{color:#141416;font-weight:600}} .foot img{{height:36px}} .foot .note{{position:absolute;left:0;right:0;top:40px;text-align:center;font-size:15px;color:#9a9aa3}}
svg{{position:absolute;left:0;top:0}}
</style></head><body>
<h1>{html.escape(d['company'])}'s talent flow</h1>
<div class="sub">{month_range(d['window'])}</div>
<div class="lab" style="left:80px;color:{IN_COLOR}">Came from</div>
<div class="lab" style="left:1150px;color:{OUT_COLOR}">Went to</div>
<svg width="{W}" height="{H}">{''.join(left_rib)}{''.join(right_rib)}</svg>
{''.join(left_rows)}{''.join(right_rows)}
<div class="co"><img src="{inline(d.get('logo') or '')}"><span>{html.escape(d['company'])}</span></div>
<div class="foot">Data by <img src="{inline(MARK)}"> <b>Crustdata</b></div>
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
    src, out = sys.argv[1], sys.argv[2]
    d = json.load(open(src))
    page = os.path.abspath(os.path.splitext(out)[0] + ".html")
    with open(page, "w") as f:
        f.write(build(d))
    if screenshot(page, out):
        print(out)
    else:
        # No browser here: the HTML is the chart. Open it, or screenshot it wherever a browser exists.
        print(page)


if __name__ == "__main__":
    main()
