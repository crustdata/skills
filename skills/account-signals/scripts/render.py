#!/usr/bin/env python3
"""Render an account-signals result (the JSON account-signals.js returns) as a PNG.

    python3 render.py result.json out.png [--public] [--prefer "Name A,Name B"]

Five accounts, one row each: the account, its strongest dated signal of the window, the person to contact (photo)
and the opener line. Accounts with no contact are left off. --prefer moves a named contact's signal first when two
signals tie. --public shows private people as first name + surname initial (contacts marked public_figure keep
their full name). Drawn as HTML and photographed by headless Chrome at 2x.
"""
import base64
import html
import json
import re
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
.sub{position:absolute;left:0;right:0;text-align:center;font-size:28px;color:#6a6a73}
.foot{position:absolute;left:0;right:0;bottom:48px;display:flex;align-items:center;justify-content:center;gap:12px;font-size:24px;color:#6a6a73}
.foot b{color:#141416;font-weight:600} .foot img{height:34px}
.more{position:absolute;font-size:22px;color:#9a9aa3}"""
FONTS = '<link href="https://fonts.googleapis.com/css2?family=Newsreader:opsz@6..72&family=Inter:wght@400;500;600&display=swap" rel="stylesheet">'
ROWS = 5
SHOW_OPENER = False   # the opener stays in the report; the card image keeps bigger type without it
KIND = {"new_leader": "New leader", "funding": "Funding", "hiring_spike": "Hiring spike", "team_growth": "Team growth", "post": "Post"}
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def when(s, days):
    t, d = s.get("type"), str(s.get("date") or "")
    if t in ("hiring_spike", "team_growth"):
        return f"last {days} days"
    if len(d) == 7:                      # month-level start dates
        return f"{MONTHS[int(d[5:7]) - 1]} {d[:4]}"
    if len(d) >= 10:
        return f"{MONTHS[int(d[5:7]) - 1]} {int(d[8:10])}, {d[:4]}"
    return d


def tidy(t):
    return (t or "").replace(" - ", ", ").replace(" posted in ", " in ")


def hook(o):
    """The opener's first sentence: the pitch after it is the same on every row, so the image shows the part that differs."""
    m = re.match(r"(.+?[.!?])(\s|$)", tidy(o))
    return m.group(1) if m else tidy(o)


def foot():
    return f'<div class="foot">Data by <img src="{inline(MARK)}"> <b>Crustdata</b></div>'


def build(d, prefer=None):
    prefer = prefer or []
    rows = []
    for a in d.get("accounts") or []:
        if a.get("exclude"):
            continue
        sigs = [s for s in a.get("signals") or [] if s.get("contact") and s.get("opener") and (not PUBLIC or s["contact"].get("face"))]
        if not sigs or (PUBLIC and not a.get("logo")):
            continue
        sigs.sort(key=lambda s: (-s.get("strength", 0), s["contact"].get("name") not in prefer))
        rows.append((a, sigs[0]))
    more = len(d.get("accounts") or []) - len(rows[:ROWS])
    rows = rows[:ROWS]
    top, step = (262, 168) if SHOW_OPENER else (280, 150)
    out = []
    for i, (a, s) in enumerate(rows):
        y = top + i * step
        c = s["contact"]
        name = c["name"] if (not PUBLIC or c.get("public_figure")) else short_name(c["name"])
        out.append(
            f'<div class="acc" style="top:{y}px"><img src="{inline(a.get("logo"))}"><b>{esc(a["name"])}</b></div>'
            f'<div class="sig" style="top:{y}px"><i>{esc(KIND.get(s["type"], ""))} · {esc(when(s, d.get("days", 30)))}</i><b>{esc(tidy(s["text"]))}</b></div>'
            f'<div class="who" style="top:{y}px"><img src="{inline(c.get("face"))}"><div><b>{esc(name)}</b><span>{esc(tidy(c.get("title")))}</span></div></div>'
            + (f'<div class="op" style="top:{y + 92}px">“{esc(hook(s["opener"]))}”</div>' if SHOW_OPENER else '')
            + (f'<div class="hl" style="top:{y + step - 14}px"></div>' if i < len(rows) - 1 else ""))
    css = BASE_CSS % (W, H) + f"""
h1{{top:54px;font-size:66px}} .sub{{top:150px}}
.acc{{position:absolute;left:100px;width:320px;height:96px;display:flex;align-items:center;gap:20px}}
.acc img{{width:64px;height:64px;border-radius:15px;object-fit:cover;box-shadow:0 0 0 1px rgba(0,0,0,.07)}}
.acc b{{font-size:36px;font-weight:600;letter-spacing:-.01em}}
.sig{{position:absolute;left:420px;width:600px;height:96px;display:flex;flex-direction:column;justify-content:center}}
.sig i{{font-style:normal;font-size:21px;font-weight:600;letter-spacing:.06em;text-transform:uppercase;color:{ACCENT}}}
.sig b{{font-size:33px;font-weight:600;margin-top:4px;letter-spacing:-.01em}}
.who{{position:absolute;left:1040px;width:470px;height:96px;display:flex;align-items:center;gap:18px}}
.who img{{width:84px;height:84px;border-radius:50%;object-fit:cover;flex:none}}
.who b{{display:block;font-size:29px;font-weight:600}} .who span{{display:block;font-size:23px;color:#6a6a73;margin-top:3px;line-height:1.2}}
.op{{position:absolute;left:440px;right:100px;font-size:23px;color:#6a6a73;font-style:italic}}
.hl{{position:absolute;left:100px;right:100px;height:1px;background:#ebe8e2}}"""
    return f"""<!doctype html><html><head><meta charset="utf-8">{FONTS}<style>{css}</style></head><body>
<h1>This month’s buying signals</h1>
<div class="sub">The strongest {esc(d.get("function") or "")} signal at {len(rows)} accounts, and who to contact</div>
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
    argv = sys.argv[1:]
    pick = None
    if "--prefer" in argv:
        i = argv.index("--prefer")
        pick = [s.strip() for s in argv[i + 1].split(",") if s.strip()]
        del argv[i:i + 2]
    PUBLIC = "--public" in argv
    args = [a for a in argv if a != "--public"]
    src, out = args[0], args[1]
    d = json.load(open(src))
    page = os.path.abspath(os.path.splitext(out)[0] + ".html")
    with open(page, "w") as f:
        f.write(build(d, pick))
    if screenshot(page, out):
        print(out)
    else:
        # No browser here: the HTML is the chart, with every image inlined. Open it or attach it instead.
        print(page)


if __name__ == "__main__":
    main()
