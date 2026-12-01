#!/usr/bin/env python3
"""Render a lookalike-companies result as a PNG: the seed customers in a small panel on the left, up to 5
lookalikes ranked on the right with what they do and one number: the match score.

    python3 render.py result.json out.png

Drawn as HTML, photographed by headless Chrome at 2x.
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
W, H = 1600, 1200
ACCENT = "#5547E2"
MARK_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "crustdata-mark.svg")
_cache = {}


def inline(src):
    """Every image goes into the page as a data URI, so the HTML stands alone and the PNG never misses a face."""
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
e = html.escape
CSS = r'''<link href="https://fonts.googleapis.com/css2?family=Newsreader:opsz@6..72&family=Inter:wght@400;500;600&display=swap" rel="stylesheet">
<style>
*{{box-sizing:border-box;margin:0}} body{{width:{W}px;height:{H}px;background:#fbfaf8;font-family:Inter,-apple-system,"Segoe UI",system-ui,sans-serif;color:#141416;position:relative;overflow:hidden}}
h1{{position:absolute;left:0;right:0;text-align:center;top:84px;font-family:Newsreader,Georgia,"Times New Roman",serif;font-weight:400;font-size:76px;letter-spacing:-0.02em}}
.subt{{position:absolute;left:0;right:0;text-align:center;top:196px;font-size:30px;color:#6a6a73}}
.list{{position:absolute;left:{L}px;right:140px;top:300px}}
.head{{display:flex;justify-content:flex-end;font-size:18px;font-weight:600;letter-spacing:.12em;text-transform:uppercase;color:#9a9aa3;padding-bottom:10px}}
.row{{min-height:128px;display:flex;align-items:center;gap:30px;border-top:1px solid #e6e4df}}
.logo{{width:76px;height:76px;border-radius:18px;object-fit:contain;background:#fff;border:1px solid #ecebe7;flex:none}}
.co{{flex:1;min-width:0}} .nm{{font-size:36px;font-weight:600;letter-spacing:-0.01em;line-height:1.15}}
.sub{{font-size:27px;color:#6a6a73;margin-top:6px;line-height:1.25}}
.num{{font-size:54px;font-weight:600;color:{ACCENT};font-variant-numeric:tabular-nums;text-align:right;min-width:150px}}
.more{{font-size:26px;color:#9a9aa3;padding-top:22px;border-top:1px solid #e6e4df}}
.foot{{position:absolute;left:0;right:0;bottom:64px;display:flex;align-items:center;justify-content:center;gap:12px;font-size:26px;color:#6a6a73}} .foot b{{color:#141416;font-weight:600}} .foot img{{height:36px}}
{extra}
</style>'''


def rows_html(items, more):
    r = "".join(f'<div class="row"><img class="logo" src="{inline(i["logo"])}"><div class="co"><div class="nm">{e(i["name"])}</div><div class="sub">{e(i["sub"])}</div></div><div class="num">{e(i["num"])}</div></div>' for i in items)
    return r + (f'<div class="more">{e(more)}</div>' if more else '')


def shell(title, sub, head, rows, L=140, extra='', side=''):
    css = CSS.format(W=W, H=H, L=L, ACCENT=ACCENT, extra=extra).replace('{{', '{').replace('}}', '}')
    return f'''<!doctype html><html><head><meta charset="utf-8">{css}</head><body>
<h1>{e(title)}</h1><div class="subt">{e(sub)}</div>{side}
<div class="list"><div class="head">{e(head)}</div>{rows}</div>
<div class="foot">Data by <img src="{inline(MARK_PATH)}"> <b>Crustdata</b></div></body></html>'''


EXTRA = """.side{position:absolute;left:110px;top:300px;width:360px}
.cap{font-size:18px;font-weight:600;letter-spacing:.12em;text-transform:uppercase;color:#9a9aa3;padding-bottom:18px}
.seed{display:flex;align-items:center;gap:20px;height:96px} .slogo{width:64px;height:64px;border-radius:16px;object-fit:contain;background:#fff;border:1px solid #ecebe7}
.sn{font-size:32px;font-weight:600}"""


def build(d):
    seeds = [s for s in d["seeds"] if s.get("logo")][:5]
    side = '<div class="side"><div class="cap">Your best customers</div>' + "".join(
        f'<div class="seed"><img class="slogo" src="{inline(s["logo"])}"><div class="sn">{e(s["name"])}</div></div>' for s in seeds) + "</div>"
    top = [x for x in d["lookalikes"] if x.get("logo") and x.get("score") is not None and x.get("what") and x.get("verified") is not False][:5]
    items = [{"logo": x["logo"], "name": x["name"], "sub": x["what"], "num": str(x["score"])} for x in top]
    more = len(d["lookalikes"]) - len(top)
    return shell("Companies like your best customers", d.get("input_label") or "", "Match",
                 rows_html(items, f"+{more} more in the list" if more > 0 else ""), L=560, side=side, extra=EXTRA)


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
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    src, out = args[0], args[1]
    d = json.load(open(src))
    page = os.path.abspath(os.path.splitext(out)[0] + ".html")
    with open(page, "w") as f:
        f.write(build(d))
    print(out if screenshot(page, out) else page)


if __name__ == "__main__":
    main()
