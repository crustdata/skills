#!/usr/bin/env python3
"""Render a target-accounts result (the JSON target-accounts.js returns) as a PNG.

    python3 render.py result.json out.png [--public]

The five fastest-growing accounts as a ranked list: logo, name, last round and size, and one bar for 6-month
headcount growth. Drawn as HTML and photographed by headless Chrome at 2x.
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
TOP, ROW = 266, 112
X0, X1 = 100, 1500
BAR0, BAR1 = 790, 1330


def icp_line(d):
    i, bits = d.get("icp", {}), []
    if i.get("country"):
        bits.append({"USA": "US", "GBR": "UK", "DEU": "Germany", "FRA": "France"}.get(i["country"], i["country"]))
    cats = i.get("categories") or i.get("industries") or []
    if cats:
        bits.append("devtools" if any("Developer" in c for c in cats) else cats[0])
    if i.get("rounds"):
        r = [x.replace("series_", "").upper() for x in i["rounds"]]
        bits.append(("Series " + " and ".join(r)) if all(len(x) == 1 for x in r) else ", ".join(i["rounds"]))
    hc = i.get("headcount") or []
    if hc and hc[0] and len(hc) > 1 and hc[1]:
        bits.append(f"{hc[0]:,} to {hc[1]:,} people")
    return " · ".join(bits)


def build(d):
    off = sum(1 for a in d["accounts"] if a.get("off_icp"))   # accounts a reviewer marked as outside the ICP stay off the image
    accts = sorted((a for a in d["accounts"] if not a.get("off_icp")), key=lambda a: -a["growth_6m"])
    if any("verified" in a for a in accts):          # a checked example shows only accounts sourced on the web
        accts = [a for a in accts if a.get("verified")]
    if PUBLIC:
        accts = [a for a in accts if a.get("logo")]
    rows = accts[:ROWS]
    top = max(a["growth_6m"] for a in rows) or 1
    out = []
    for i, a in enumerate(rows):
        y = TOP + i * ROW
        w = max(16, (BAR1 - BAR0) * a["growth_6m"] / top)
        # funding amounts stay in the list, not on the image: a big round at a small team reads as a data error
        sub = " · ".join(x for x in [a.get("round", ""), f'{a["headcount"]} people', f'{a["open_roles"]} open roles' if a.get("open_roles") else ""] if x)
        logo = f'<img class="lg" src="{inline(a.get("logo"))}">' if a.get("logo") else '<div class="lg"></div>'
        out.append(
            f'<div class="row" style="top:{y}px"><span class="rk">{i + 1}</span>{logo}'
            f'<div class="nm"><b>{esc(a["name"])}</b><span>{esc(sub)}</span></div></div>'
            f'<div class="bar" style="top:{y + 36}px;left:{BAR0}px;width:{w}px"></div>'
            f'<div class="val" style="top:{y + 34}px;left:{BAR0 + w + 18}px">+{a["growth_6m"]}%</div>'
            + (f'<div class="hl" style="top:{y + ROW - 1}px"></div>' if i < len(rows) - 1 else ""))
    more = d["total"] - off - len(rows)
    css = BASE_CSS % (W, H) + f"""
h1{{top:62px;font-size:72px}} .sub{{top:166px}}
.hd{{position:absolute;top:226px;font-size:18px;font-weight:600;letter-spacing:.12em;text-transform:uppercase;color:#9a9aa3}}
.row{{position:absolute;left:{X0}px;height:{ROW}px;display:flex;align-items:center;gap:22px;width:660px}}
.rk{{width:30px;font-size:26px;color:#9a9aa3;font-variant-numeric:tabular-nums}}
.lg{{width:68px;height:68px;border-radius:16px;object-fit:cover;flex:none;box-shadow:0 0 0 1px rgba(0,0,0,.07)}}
.nm b{{display:block;font-size:32px;font-weight:600;letter-spacing:-.01em}} .nm span{{display:block;font-size:24px;color:#6a6a73;margin-top:6px}}
.bar{{position:absolute;height:44px;border-radius:8px;background:{ACCENT}}}
.val{{position:absolute;line-height:44px;font-size:34px;font-weight:600;font-variant-numeric:tabular-nums}}
.hl{{position:absolute;left:{X0}px;right:{W - X1}px;height:1px;background:#ebe8e2}}"""
    return f"""<!doctype html><html><head><meta charset="utf-8">{FONTS}<style>{css}</style></head><body>
<h1>Fastest-growing target accounts</h1>
<div class="sub">{esc(icp_line(d))}</div>
<div class="hd" style="left:{X0 + 52}px">Account</div><div class="hd" style="left:{BAR0}px">Headcount growth, 6 months</div>
{''.join(out)}
<div class="more" style="left:{X0 + 52}px;top:{TOP + len(rows) * ROW + 14}px">+{more} more in the list</div>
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
