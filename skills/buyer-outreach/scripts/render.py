#!/usr/bin/env python3
"""Render a buyer-outreach result as a PNG.

    python3 render.py result.json out.png [--public]

Five rows: the account (logo and name), the buyer (photo, name, title and masked email) and the one-line opener of
their draft. Drawn as HTML and photographed by headless Chrome at 2x. Emails are always masked on the image.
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
W, H = 1600, 1200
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
TOP, ROW = 300, 152
X0, X1 = 100, 1500
BUYER_X, OPENER_X = 450, 1030


def mask(email):
    if not email or "@" not in email:
        return ""
    local, dom = email.split("@", 1)
    return f"{local[0]}\u2022\u2022\u2022@{dom}"


def build(d):
    rows = [r for r in d["rows"] if not PUBLIC or (r.get("verified") and r["buyer"].get("face") and r["account"].get("logo") and r["buyer"].get("email"))][:ROWS]
    out = []
    for i, r in enumerate(rows):
        y = TOP + i * ROW
        a, b = r["account"], r["buyer"]
        logo, face = inline(a.get("logo")), inline(b.get("face"))
        out.append(
            f'<div class="acc" style="top:{y}px">' + (f'<img class="lg" src="{logo}">' if logo else '') + f'<b>{esc(a["name"])}</b></div>'
            f'<div class="buy" style="top:{y}px">' + (f'<img class="face" src="{face}">' if face else '') +
            f'<div><b>{esc(b["name"])}</b><span>{esc(b["title"])}</span><span class="em">{esc(mask(b.get("email")))}</span></div></div>'
            f'<div class="op" style="top:{y}px"><span>\u201c{esc(r["opener"])}\u201d</span></div>'
            + (f'<div class="hl" style="top:{y + ROW - 1}px"></div>' if i < len(rows) - 1 else ""))
    i = d.get("icp", {})
    sub = " · ".join(x for x in [{"USA": "US"}.get(i.get("country"), i.get("country") or ""), "devtools" if any("Developer" in c for c in (i.get("categories") or [])) else "",
                                 "Series " + " and ".join(x.replace("series_", "").upper() for x in i.get("rounds") or []) if i.get("rounds") else ""] if x)
    css = BASE_CSS % (W, H) + f"""
h1{{top:62px;font-size:72px}} .sub{{top:166px}}
.hd{{position:absolute;top:244px;font-size:24px;color:#9a9aa3}}
.acc,.buy,.op{{position:absolute;height:{ROW}px;display:flex;align-items:center}}
.acc{{left:{X0}px;width:{BUYER_X - X0 - 20}px;gap:18px}} .acc b{{font-size:30px;font-weight:600}}
.lg{{width:60px;height:60px;border-radius:14px;object-fit:cover;flex:none;box-shadow:0 0 0 1px rgba(0,0,0,.07)}}
.buy{{left:{BUYER_X}px;width:{OPENER_X - BUYER_X - 30}px;gap:20px}}
.face{{width:84px;height:84px;border-radius:50%;object-fit:cover;flex:none}}
.buy b{{display:block;font-size:28px;font-weight:600}} .buy span{{display:block;font-size:24px;color:#6a6a73;margin-top:4px}}
.buy .em{{color:{ACCENT};font-weight:500}}
.op{{left:{OPENER_X}px;width:{X1 - OPENER_X}px}} .op span{{font-size:24px;line-height:1.35;color:#141416}}
.hl{{position:absolute;left:{X0}px;right:{W - X1}px;height:1px;background:#ebe8e2}}"""
    return f"""<!doctype html><html><head><meta charset="utf-8">{FONTS}<style>{css}</style></head><body>
<h1>Buyers at your top accounts</h1>
<div class="sub">{esc(sub)}</div>
<div class="hd" style="left:{X0}px">Account</div><div class="hd" style="left:{BUYER_X}px">Buyer</div><div class="hd" style="left:{OPENER_X}px">Opening line of the draft</div>
{''.join(out)}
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
