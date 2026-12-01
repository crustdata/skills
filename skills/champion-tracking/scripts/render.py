#!/usr/bin/env python3
"""Render a champion-tracking result (the JSON champion-tracking.js returns) as a PNG.

    python3 render.py result.json out.png [--public]

Five moves into companies that fit the ICP, one row each: the person and their old role, an arrow, the new company
and new role. No boxes or badges. Drawn as HTML and photographed by headless Chrome at 2x.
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
PUBLIC = False   # --public: shared examples show private people as first name + surname initial, and only real photos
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


def short_name(name):
    """First name and surname initial ("Hamid R.")."""
    parts = (name or "").replace(",", " ").split()
    if len(parts) < 2:
        return name or ""
    last = parts[-1].rstrip(".")
    return f"{parts[0]} {last[0].upper()}." if last else parts[0]


BASE_CSS = """*{margin:0;box-sizing:border-box} body{width:%dpx;height:%dpx;background:#fbfaf8;font-family:Inter,-apple-system,"Segoe UI",system-ui,sans-serif;color:#141416;position:relative;overflow:hidden}
h1{position:absolute;left:0;right:0;text-align:center;font-family:Newsreader,Georgia,"Times New Roman",serif;font-weight:400;letter-spacing:-0.02em}
.sub{position:absolute;left:0;right:0;text-align:center;font-size:28px;color:#6a6a73} .sub b{color:#141416;font-weight:600}
.foot{position:absolute;left:0;right:0;bottom:52px;display:flex;align-items:center;justify-content:center;gap:12px;font-size:24px;color:#6a6a73}
.foot b{color:#141416;font-weight:600} .foot img{height:34px}
.more{position:absolute;font-size:24px;color:#9a9aa3}"""
FONTS = '<link href="https://fonts.googleapis.com/css2?family=Newsreader:opsz@6..72&family=Inter:wght@400;500;600&display=swap" rel="stylesheet">'


def foot():
    return f'<div class="foot">Data by <img src="{inline(MARK)}"> <b>Crustdata</b></div>'
ROWS = 5
TOP, ROW = 248, 122
X0, X1 = 100, 1500
ARROW_X, TO_X = 690, 760
NUM_X = 1500   # right edge of the one number per row: the new company's 6-month headcount growth


def build(d):
    o = d.get("origin") or {}
    moves = d["moves"]
    if any("verified" in m for m in moves):          # a checked example shows only moves confirmed on the web
        moves = [m for m in moves if m.get("verified")]
    moves = sorted(moves, key=lambda m: m.get("fit") == "outside")   # moves into ICP companies first
    if PUBLIC:
        moves = [m for m in moves if m.get("face") and m["to"].get("logo")]
    rows = moves[:ROWS]
    out = []
    for i, m in enumerate(rows):
        y = TOP + i * ROW
        name = short_name(m["name"]) if PUBLIC else m["name"]
        face = inline(m.get("face"))
        logo = inline(m["to"].get("logo"))
        out.append(
            f'<div class="who" style="top:{y}px">' + (f'<img class="face" src="{face}">' if face else '') +
            f'<div><b>{esc(name)}</b><span>{esc(m["from"]["title"])}</span></div></div>'
            f'<svg class="arr" style="top:{y + ROW / 2 - 10}px" width="40" height="20" viewBox="0 0 40 20"><path d="M2 10 H34 M27 3 L36 10 L27 17" fill="none" stroke="{ACCENT}" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/></svg>'
            f'<div class="to" style="top:{y}px">' + (f'<img class="logo" src="{logo}">' if logo else '') +
            f'<div><b>{esc(m["to"]["company"])}</b><span>{esc(m["to"]["title"])}</span></div></div>'
            + (f'<div class="num" style="top:{y}px">{round(m["to"]["growth_6m"]):+d}%</div>' if m["to"].get("growth_6m") is not None else "")
            + (f'<div class="hl" style="top:{y + ROW - 1}px"></div>' if i < len(rows) - 1 else ""))
    more = d["moves_found"] - len(rows)
    months = d.get("months", 3)
    if o.get("name"):
        title = f'Who left <img src="{inline(o.get("logo"))}"> {esc(o["name"])}' + (" for a senior role" if d.get("senior", True) else "")
    else:
        title = "Where your champions went"
    css = BASE_CSS % (W, H) + f"""
h1{{top:58px;font-size:66px;display:flex;justify-content:center;align-items:center;gap:16px}} h1 img{{width:58px;height:58px;border-radius:13px}}
.sub{{top:156px}}
.who,.to{{position:absolute;height:{ROW}px;display:flex;align-items:center;gap:22px}}
.who{{left:{X0}px;width:{ARROW_X - X0 - 30}px}} .to{{left:{TO_X}px;width:{NUM_X - 150 - TO_X}px}}
.face{{width:76px;height:76px;border-radius:50%;object-fit:cover;flex:none}}
.logo{{width:68px;height:68px;border-radius:16px;object-fit:cover;flex:none;box-shadow:0 0 0 1px rgba(0,0,0,.07)}}
.who b,.to b{{display:block;font-size:30px;font-weight:600;letter-spacing:-.01em}}
.who span,.to span{{display:block;font-size:24px;color:#6a6a73;margin-top:6px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;max-width:520px}}
.who span{{max-width:470px;white-space:normal;line-height:1.25}}
.to span{{white-space:normal;line-height:1.25;font-size:24px}} .to b{{font-size:30px}}
.num{{position:absolute;right:{W - NUM_X}px;height:{ROW}px;display:flex;align-items:center;font-size:34px;font-weight:600;color:{ACCENT};font-variant-numeric:tabular-nums}}
.hd{{position:absolute;top:214px;font-size:24px;font-weight:500;color:#9a9aa3}}
.arr{{position:absolute;left:{ARROW_X}px}}
.hl{{position:absolute;left:{X0}px;right:{W - X1}px;height:1px;background:#ebe8e2}}"""
    return f"""<!doctype html><html><head><meta charset="utf-8">{FONTS}<style>{css}</style></head><body>
<h1>{title}</h1>
<div class="sub">{esc(o.get('name') or 'Your champions')}{' alumni' if o.get('name') else ''} · last {months} months</div>
<div class="hd" style="right:{W - NUM_X}px">New company's growth, 6 months</div>
{''.join(out)}
<div class="more" style="left:{X0}px;top:{TOP + len(rows) * ROW + 14}px">+{more} more moves in the list</div>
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
