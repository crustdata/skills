#!/usr/bin/env python3
"""Render an org-chart result (the result JSON that SKILL.md describes) as a PNG.

    python3 render.py result.json out.png [--public]

The function's most senior leader, then the VPs in a row, with faces, and one grey line for how many directors and
managers sit below them. Grouped by level, not drawn as a tree: reporting lines are not public. Drawn as HTML and photographed by headless Chrome at 2x.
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
W, H = 1600, 1000
ACCENT = "#5547E2"
MARK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "crustdata-mark.svg")
PUBLIC = False   # --public: shared examples show only VPs with a real photo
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


BASE_CSS = """*{margin:0;box-sizing:border-box} body{width:%dpx;height:%dpx;background:#fbfaf8;font-family:Inter,-apple-system,"Segoe UI",system-ui,sans-serif;color:#141416;position:relative;overflow:hidden}
h1{position:absolute;left:0;right:0;text-align:center;font-family:Newsreader,Georgia,"Times New Roman",serif;font-weight:400;letter-spacing:-0.02em}
.sub{position:absolute;left:0;right:0;text-align:center;font-size:28px;color:#6a6a73} .sub b{color:#141416;font-weight:600}
.foot{position:absolute;left:0;right:0;bottom:52px;display:flex;align-items:center;justify-content:center;gap:12px;font-size:24px;color:#6a6a73}
.foot b{color:#141416;font-weight:600} .foot img{height:34px}
.more{position:absolute;font-size:24px;color:#9a9aa3}"""
FONTS = '<link href="https://fonts.googleapis.com/css2?family=Newsreader:opsz@6..72&family=Inter:wght@400;500;600&display=swap" rel="stylesheet">'


def foot():
    return f'<div class="foot">Data by <img src="{inline(MARK)}"> <b>Crustdata</b></div>'
MAX_COLS = 5
ROOT_Y, L2_Y = 252, 560


def face(p, size):
    src = inline(p.get("face"))
    return f'<img class="f" style="width:{size}px;height:{size}px" src="{src}">' if src else ""


def build(d):
    # Grouped by level, not drawn as a tree: reporting lines are not public, so the image shows the most senior
    # leader, then the VPs, and says how many directors and managers sit below them in the list.
    cols = [c for c in d["level2"] if not PUBLIC or c.get("face")][:MAX_COLS]
    n = len(cols) or 1
    left, right = 90, W - 90
    cw = (right - left) / n
    root = d["root"]
    nodes = []
    for i, c in enumerate(cols):
        cx = left + cw * (i + .5)
        nodes.append(f'<div class="l2" style="left:{cx - cw / 2 + 8}px;top:{L2_Y}px;width:{cw - 16}px">{face(c, 120)}'
                     f'<b>{esc(c["name"])}</b><span>{esc(c["title"])}</span></div>')
    lv = d.get("by_level", {})
    below = [f'{lv[k]} {w}{"s" if lv[k] != 1 else ""}' for k, w in (("Director / Head", "director"), ("Manager", "manager")) if lv.get(k)]
    more = f'+{" and ".join(below)} in the list' if below else ""
    logo = inline(d.get("logo"))
    sub = f"{esc(d['function'])} leadership · {esc(d.get('domain') or '')}"
    css = BASE_CSS % (W, H) + f"""
h1{{top:56px;font-size:72px;display:flex;justify-content:center;align-items:center;gap:20px}} h1 img{{width:62px;height:62px;border-radius:14px}}
.sub{{top:158px}}
.lv{{position:absolute;left:0;right:0;text-align:center;font-size:18px;font-weight:600;letter-spacing:.12em;text-transform:uppercase;color:#9a9aa3}}
.f{{border-radius:50%;object-fit:cover;flex:none;background:#ece9e3}}
.root{{position:absolute;left:0;right:0;top:{ROOT_Y + 36}px;display:flex;justify-content:center;align-items:center;gap:26px}}
.root b{{display:block;font-size:38px;font-weight:600}} .root span{{display:block;font-size:28px;color:#6a6a73;margin-top:6px}}
.l2{{position:absolute;display:flex;flex-direction:column;align-items:center;text-align:center}}
.l2 b{{font-size:30px;font-weight:600;margin-top:18px}} .l2 span{{font-size:24px;color:#6a6a73;margin-top:8px;line-height:1.3}}
.more{{left:0;right:0;text-align:center}}"""
    return f"""<!doctype html><html><head><meta charset="utf-8">{FONTS}<style>{css}</style></head><body>
<h1>{f'<img src="{logo}">' if logo else ''}{esc(d['company'])}'s {esc(d['function'].lower())} org</h1>
<div class="sub">{sub}</div>
<div class="lv" style="top:{ROOT_Y}px">Most senior</div>
<div class="root">{face(root, 128)}<div><b>{esc(root['name'])}</b><span>{esc(root['title'])}</span></div></div>
<div class="lv" style="top:{L2_Y - 44}px">Vice presidents</div>
{''.join(nodes)}
<div class="more" style="top:{L2_Y + 268}px">{esc(more)}</div>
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
    args = [a for a in sys.argv[1:] if a != "--public"]
    PUBLIC = "--public" in sys.argv
    src, out = args[0], args[1]
    d = json.load(open(src))
    page = os.path.abspath(os.path.splitext(out)[0] + ".html")
    with open(page, "w") as f:
        f.write(build(d))
    if screenshot(page, out):
        print(out)
    else:
        # No browser here: the HTML is the chart, with every image inlined. Open it or attach it instead.
        print(page)


if __name__ == "__main__":
    main()
