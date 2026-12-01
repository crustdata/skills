#!/usr/bin/env python3
"""Render a reference-check result (the result JSON its SKILL.md describes) as a timeline PNG.

    python3 render.py result.json out.png [--faces-only]

A year axis across the top. For the two companies with the strongest references, the candidate's own tenure as a
tinted band, and under it three colleagues: face, name and title then on the left, and an accent bar over the
exact months they overlapped, with the length on the bar. --faces-only (for shared examples) leaves out anyone
without a real photo and any company without a real logo; live runs show fallbacks instead.
Drawn as HTML and photographed by headless Chrome at 2x.
"""
import base64
import html
import json
import os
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
W, H = 1600, 1200
PER, COLS = 3, 2
ACCENT = "#5547E2"
MARK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "crustdata-mark.svg")
e = html.escape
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


def d(s):
    return date.fromisoformat(s[:10]) if s else date.today()


def span(m):
    y, mo = divmod(int(m), 12)
    return f"{y}y {mo}m" if y and mo else f"{y}y" if y else f"{mo}m"


def initials(name):
    return "".join(w[0] for w in name.replace(".", "").split()[:2]).upper()


def face(p, size):
    if p.get("photo"):
        return f'<img class="face" style="width:{size}px;height:{size}px" src="{inline(p["photo"])}">'
    return f'<div class="face ini" style="width:{size}px;height:{size}px">{e(initials(p["name"]))}</div>'


def logo(t):
    if t.get("logo"):
        return f'<img class="logo" src="{inline(t["logo"])}">'
    return f'<div class="logo ini">{e(t["company"][:1])}</div>'


def build(r, faces_only=False):
    c = r["candidate"]
    by = r.get("by_company") or {}
    key = lambda t: t.get("key", t["company"])
    tens = [t for t in r["tenures"] if by.get(key(t))]
    if faces_only:                                   # showcase images: real logos and faces only, never a placeholder
        tens = [t for t in tens if t.get("logo")]
    tens = sorted(tens, key=lambda t: -max(p["score"] for p in by[key(t)]))[:COLS]
    tens.sort(key=lambda t: t["start"])
    today = date.today()
    y0 = min(d(t["start"]).year for t in tens)
    y1 = today.year + (1 if today.month > 6 else 0) + 1
    X0, X1 = 720, W - 120
    fx = lambda dt: X0 + ((dt.year + (dt.month - 1) / 12 + (dt.day - 1) / 365) - y0) / (y1 - y0) * (X1 - X0)
    grid = "".join(f'<i class="tick" style="left:{fx(date(y, 1, 1)):.0f}px"></i>'
                   f'<span class="yr" style="left:{fx(date(y, 1, 1)) - 40:.0f}px">{y}</span>'
                   for y in range(y0, y1 + 1) if (y - y0) % 2 == 0)
    sections = []
    for t in tens:
        ppl = [p for p in by[key(t)] if p.get("photo") or not faces_only][:PER]
        ppl.sort(key=lambda p: p["overlap_start"])
        bands = []
        for interval in t.get("intervals", [{"start": t["start"], "end": t["end"]}]):
            a, b = fx(d(interval["start"])), fx(d(interval["end"]))
            yrs = f'{d(interval["start"]).year} to {"now" if not interval["end"] else d(interval["end"]).year}'
            bands.append(f'<div class="ten" style="left:{a:.0f}px;width:{b - a:.0f}px">{yrs}</div>')
        rows = []
        for p in ppl:
            bars = []
            for interval in p.get("overlaps", [{"start": p["overlap_start"], "end": p["overlap_end"]}]):
                pa, pb = fx(d(interval["start"])), fx(d(interval["end"]))
                bars.append(f'<div class="bar" style="left:{pa:.0f}px;width:{max(pb - pa, 1):.0f}px"></div>')
            rows.append(f'<div class="row">{face(p, 64)}<div class="pi"><b>{e(p["name"])}</b><span>{e(p["title_then"])} · {span(p["overlap_months"])} together</span></div>'
                        f'{"".join(bars)}</div>')
        sections.append(f'<div class="sec"><div class="band">{logo(t)}<b>{e(t["company"])}</b>'
                        f'{"".join(bands)}</div>{"".join(rows)}</div>')
    return f"""<!doctype html><html><head><meta charset="utf-8">
<link href="https://fonts.googleapis.com/css2?family=Newsreader:opsz@6..72&family=Inter:wght@400;500;600&display=swap" rel="stylesheet">
<style>
*{{box-sizing:border-box;margin:0}} body{{width:{W}px;height:{H}px;background:#fbfaf8;font-family:Inter,-apple-system,"Segoe UI",system-ui,sans-serif;color:#141416;position:relative;overflow:hidden}}
.hero{{padding-top:64px;display:flex;align-items:center;justify-content:center;gap:28px}}
h1{{font-family:Newsreader,Georgia,"Times New Roman",serif;font-weight:400;font-size:60px;letter-spacing:-0.02em;line-height:1}}
.sub{{font-size:24px;color:#6a6a73;margin-top:12px}}
.face{{border-radius:50%;object-fit:cover;flex:none;background:#ecebf7}}
.ini{{display:flex;align-items:center;justify-content:center;font-weight:600;color:{ACCENT};font-size:24px}}
.tl{{position:relative;margin-top:56px}}
.axis{{position:relative;height:40px}} .yr{{position:absolute;top:0;width:80px;text-align:center;font-size:24px;color:#9a9aa3;font-variant-numeric:tabular-nums}}
.tick{{position:absolute;top:40px;bottom:0;border-left:1px solid #ecebe7}}
.sec{{position:relative;margin-top:22px}}
.band{{position:relative;height:64px;display:flex;align-items:center;gap:16px;padding-left:120px}}
.band b{{font-size:30px;font-weight:600}}
.logo{{width:48px;height:48px;border-radius:10px;object-fit:cover;flex:none;box-shadow:0 0 0 1px rgba(0,0,0,.08)}} .logo.ini{{background:#eeedf3;color:#6a6a73;font-size:24px}}
.ten{{position:absolute;top:12px;height:40px;border-radius:8px;background:{ACCENT}1f;color:{ACCENT};font-size:24px;font-weight:600;display:flex;align-items:center;padding-left:16px;white-space:nowrap}}
.row{{position:relative;height:104px;display:flex;align-items:center;gap:20px;padding-left:120px}}
.pi{{width:500px}} .pi b{{display:block;font-size:26px;font-weight:600}} .pi span{{display:block;font-size:24px;color:#6a6a73;line-height:1.25}}
.bar{{position:absolute;top:36px;height:32px;border-radius:8px;background:{ACCENT};color:#fff;font-size:24px;font-weight:600;display:flex;align-items:center;justify-content:flex-end;padding-right:12px;white-space:nowrap}}
.foot{{display:flex;margin-top:64px;align-items:center;justify-content:center;gap:12px;font-size:24px;color:#6a6a73;position:relative;background:#fbfaf8}} .foot b{{color:#141416;font-weight:600}} .foot img{{height:32px}}
</style></head><body>
<div class="hero">{face(c, 96) if c.get("photo") or not faces_only else ""}<div><h1>Who worked with {e(c['name'])}</h1>
<div class="sub">{e(c.get('title') or '')}</div></div></div>
<div class="tl">{grid}<div class="axis"></div>{''.join(sections)}</div>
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
    src, out = [a for a in sys.argv[1:] if not a.startswith("--")][:2]
    r = json.load(open(src))
    page = os.path.abspath(os.path.splitext(out)[0] + ".html")
    with open(page, "w") as f:
        f.write(build(r, faces_only="--faces-only" in sys.argv))
    if screenshot(page, out):
        print(out)
    else:
        # No browser here: the HTML is the chart. Open it, or screenshot it wherever a browser exists.
        print(page)


if __name__ == "__main__":
    main()
