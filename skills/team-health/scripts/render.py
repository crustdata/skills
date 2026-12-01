#!/usr/bin/env python3
"""Render a team-health result as a small, clean dashboard PNG.

    python3 render.py result.json team-health.png

Title with the company logo, the one-line verdict as the subtitle, then three columns on the background (no boxes):
the 12-month headcount line, joined vs left for the top 4 teams, and the leaders who left counted by level, with
one web-checked name (`highlight`) when there is one. One accent colour plus greys. The logo is base64-inlined.
Drawn as HTML/SVG and photographed by headless Chrome at 2x.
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
HERE = os.path.dirname(os.path.abspath(__file__))
INK, MUTED, GREY, BG, LINE, ACCENT = "#141416", "#6a6a73", "#c9c7d1", "#fbfaf8", "#e4e2ea", "#5547e2"
MON = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
SHORT = {"Customer Success and Support": "Customer success", "Product Management": "Product", "Human Resources": "People",
         "Arts and Design": "Design"}
LEVELS = [("CXO", "C-level"), ("Vice President", "VPs"), ("Director", "Directors")]
esc = html.escape


def data_uri(url):
    if not url:
        return ""
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "team-health-render"}), timeout=15) as r:
            body, kind = r.read(), r.headers.get_content_type() or "image/jpeg"
        return f"data:{kind};base64,{base64.b64encode(body).decode()}"
    except Exception:  # noqa: BLE001 (no logo: the title stands alone)
        return ""


def trend_svg(series, w=440, h=470):
    if len(series) < 2:
        return ""
    ns = [p["n"] for p in series]
    lo, hi = min(ns), max(ns)
    pad = max(4, (hi - lo) * 0.3)
    lo, hi = lo - pad, hi + pad
    L, R, T, B = 8, 8, 48, 44
    x = lambda i: L + i * (w - L - R) / (len(series) - 1)
    y = lambda n: T + (hi - n) * (h - T - B) / (hi - lo)
    pts = " ".join(f"{x(i):.1f},{y(p['n']):.1f}" for i, p in enumerate(series))
    lab = lambda p: f'{MON[int(p["month"][5:7]) - 1]} {p["month"][2:4]}'
    return (f'<svg width="{w}" height="{h}" viewBox="0 0 {w} {h}">'
            f'<line x1="{L}" x2="{w - R}" y1="{h - B}" y2="{h - B}" stroke="{LINE}" stroke-width="2"/>'
            f'<polyline points="{pts}" fill="none" stroke="{ACCENT}" stroke-width="5" stroke-linejoin="round" stroke-linecap="round"/>'
            f'<circle cx="{x(0):.1f}" cy="{y(ns[0]):.1f}" r="7" fill="{ACCENT}"/><circle cx="{x(len(ns) - 1):.1f}" cy="{y(ns[-1]):.1f}" r="7" fill="{ACCENT}"/>'
            f'<text x="{x(0):.1f}" y="{y(ns[0]) - 18:.1f}" class="val">{ns[0]}</text>'
            f'<text x="{x(len(ns) - 1):.1f}" y="{y(ns[-1]) + (44 if ns[-1] < ns[-2] else -18):.1f}" text-anchor="end" class="val">{ns[-1]}</text>'
            f'<text x="{L}" y="{h - 8}" class="ax">{lab(series[0])}</text>'
            f'<text x="{w - R}" y="{h - 8}" text-anchor="end" class="ax">{lab(series[-1])}</text></svg>')


def fn_bars(rows, n=4):
    rows = [r for r in rows or [] if r.get("joined") is not None and r.get("left") is not None][:n]
    if not rows:
        return ""
    mx = max([max(r["joined"], r["left"]) for r in rows] + [1])
    out = ""
    for r in rows:
        out += (f'<div class="fr"><div class="fn">{esc(SHORT.get(r["fn"], r["fn"]))}</div>'
                f'<div class="b"><i style="width:{78 * r["joined"] / mx:.0f}%;background:{ACCENT}"></i><span>{r["joined"]} joined</span></div>'
                f'<div class="b"><i style="width:{78 * r["left"] / mx:.0f}%;background:{GREY}"></i><span>{r["left"]} left</span></div></div>')
    return out


def leaders(d):
    lv = d.get("seniorByLevel") or {}
    rows = "".join(f'<div class="lv"><b>{lv[k]}</b><span>{name}</span></div>' for k, name in LEVELS if lv.get(k) is not None)
    hl = (d.get("highlight") or {}).get("text")
    return rows + (f'<p class="hl">{esc(hl)}</p>' if hl else "")


def build(d):
    c = d["company"]
    logo = data_uri(c.get("logo"))
    mark_html = f'<img class="logo" src="{logo}">' if logo else ""
    mark = "file://" + os.path.join(HERE, "..", "assets", "crustdata-mark.svg")
    m = d["window"]["months"]
    return f"""<!doctype html><html><head><meta charset="utf-8">
<link href="https://fonts.googleapis.com/css2?family=Newsreader:opsz@6..72&family=Inter:wght@400;500;600;700&display=swap" rel="stylesheet">
<style>
*{{box-sizing:border-box;margin:0}} body{{width:{W}px;height:{H}px;background:{BG};font-family:Inter,-apple-system,"Segoe UI",system-ui,sans-serif;color:{INK};position:relative;overflow:hidden}}
.top{{display:flex;align-items:center;justify-content:center;gap:20px;margin-top:44px}} .logo{{width:66px;height:66px;border-radius:16px;object-fit:cover}}
h1{{font-family:Newsreader,Georgia,"Times New Roman",serif;font-weight:400;font-size:68px;letter-spacing:-.02em}}
.verdict{{margin:14px auto 0;max-width:1440px;text-align:center;font-size:26px;line-height:1.4;color:{MUTED}}}
.cols{{position:absolute;left:80px;right:80px;top:240px;display:grid;grid-template-columns:440px 1fr 380px;column-gap:80px}}
h3{{font-size:26px;font-weight:700;color:{ACCENT};padding-bottom:10px;border-bottom:2px solid {LINE};margin-bottom:18px}}
.ax{{font-size:24px;fill:{MUTED};font-family:Inter}} .val{{font-size:30px;font-weight:700;fill:{INK};font-family:Inter}}
.fr{{margin-bottom:26px}} .fn{{font-size:26px;font-weight:600;margin-bottom:6px}}
.b{{display:flex;align-items:center;gap:12px;height:34px}} .b i{{display:block;height:24px;border-radius:6px;min-width:4px}}
.b span{{font-size:24px;color:{MUTED};white-space:nowrap;font-variant-numeric:tabular-nums}}
.lv{{display:flex;align-items:baseline;gap:16px;margin-bottom:18px}} .lv b{{font-size:64px;font-weight:700;letter-spacing:-.02em;width:96px;text-align:right;font-variant-numeric:tabular-nums}}
.lv span{{font-size:28px;color:{MUTED}}} .hl{{font-size:24px;line-height:1.4;color:{INK};margin-top:22px}}
.foot{{position:absolute;left:0;right:0;bottom:40px;display:flex;align-items:center;justify-content:center;gap:12px;font-size:26px;color:{MUTED}}} .foot b{{color:{INK};font-weight:600}} .foot img{{height:36px}}
</style></head><body>
<div class="top">{mark_html}<h1>{esc(c["name"])}'s team health</h1></div>
<div class="verdict">{esc(d.get("headline") or d["verdict"])}</div>
<div class="cols">
  <div><h3>Profiles on record, {m} months</h3>{trend_svg(d.get("series") or [])}</div>
  <div><h3>Joined vs left, by team</h3>{fn_bars(d.get("byFunction", []))}</div>
  <div><h3>Senior departures in our data</h3>{leaders(d)}</div>
</div>
<div class="foot">Data by <img src="{mark}"> <b>Crustdata</b></div>
</body></html>"""


def find_chrome():
    for c in CHROMES:
        path = c if os.path.isabs(c) and os.path.exists(c) else shutil.which(c)
        if path:
            return path
    return None


def screenshot(page, out):
    chrome = find_chrome()
    if chrome:
        subprocess.run(
            [chrome, "--headless=new", "--disable-gpu", "--no-sandbox", "--hide-scrollbars", f"--window-size={W},{H}",
             "--force-device-scale-factor=2", "--virtual-time-budget=10000", f"--screenshot={os.path.abspath(out)}",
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
        pg.wait_for_timeout(2000)
        pg.screenshot(path=out)
        b.close()
    return True


def main():
    src, out = sys.argv[1], sys.argv[2]
    d = json.load(open(src))
    page = os.path.abspath(os.path.splitext(out)[0] + ".html")
    with open(page, "w") as f:
        f.write(build(d))
    print(out if screenshot(page, out) else page)


if __name__ == "__main__":
    main()
