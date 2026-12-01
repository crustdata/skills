#!/usr/bin/env python3
"""Render a stealth-founders result as a clean list of founder rows.

    python3 render.py result.json stealth-founders.png

Draws `featured` (the agent picks up to 6 people whose move it confirmed): per row the face, the name (`display`,
first name plus surname initial, for any image that leaves the user's workspace), where they were with the logo
and years there, and where they are now in the accent colour. Two people in an overlap say "with <name>". The rest
of the list is one grey line (`moreLine`). Rows sit on the background: no cards, no boxes, one accent colour.
People without a photo are not drawn (no initials circles). Images are base64-inlined.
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
INK, MUTED, BG, LINE, ACCENT = "#141416", "#6a6a73", "#fbfaf8", "#e4e2ea", "#5547e2"
esc = html.escape


def data_uri(url):
    if not url:
        return ""
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "stealth-founders-render"}), timeout=15) as r:
            body, kind = r.read(), r.headers.get_content_type() or "image/jpeg"
        return f"data:{kind};base64,{base64.b64encode(body).decode()}"
    except Exception:  # noqa: BLE001 (no photo: the person is not drawn)
        return ""


def years(t):
    return f"{t:.0f} yrs" if t >= 1.5 else ("1 yr" if t >= 0.95 else f"{round(t * 12)} mo")


def row(p):
    face = data_uri(p.get("photo"))
    if not face:
        return ""
    logo = data_uri(p["from"].get("logo"))
    lg = f'<img class="fl" src="{logo}">' if logo else ""
    now = esc(p.get("nowLine") or p["now"]["title"])
    if p.get("with"):
        now += f' <em>with {esc(p["with"])}</em>'
    return (f'<div class="r"><img class="face" src="{face}"><div class="nm">{esc(p.get("display") or p["name"])}'
            f'<small>{esc(p.get("fromLine") or p["from"]["title"])}</small></div>'
            f'<div class="from">{lg}<span>{esc(p["from"]["company"])}</span>'
            f'{"<small>" + years(p["from"]["tenure"]) + "</small>" if p["from"].get("tenure") is not None else ""}</div>'
            f'<div class="now">→ {now}</div></div>')


def build(d):
    rows = "".join(row(p) for p in (d.get("featured") or d["people"])[:6])
    mark = "file://" + os.path.join(HERE, "..", "assets", "crustdata-mark.svg")
    more = f'<div class="more">{esc(d["moreLine"])}</div>' if d.get("moreLine") else ""
    return f"""<!doctype html><html><head><meta charset="utf-8">
<link href="https://fonts.googleapis.com/css2?family=Newsreader:opsz@6..72&family=Inter:wght@400;500;600;700&display=swap" rel="stylesheet">
<style>
*{{box-sizing:border-box;margin:0}} body{{width:{W}px;height:{H}px;background:{BG};font-family:Inter,-apple-system,"Segoe UI",system-ui,sans-serif;color:{INK};position:relative;overflow:hidden}}
h1{{text-align:center;font-family:Newsreader,Georgia,"Times New Roman",serif;font-weight:400;font-size:68px;letter-spacing:-.02em;margin-top:44px}}
.sub{{text-align:center;font-size:26px;color:{MUTED};margin-top:8px}}
.list{{position:absolute;left:80px;right:80px;top:210px}}
.r{{display:grid;grid-template-columns:96px 400px 290px 1fr;align-items:center;column-gap:28px;height:130px;border-bottom:1px solid {LINE}}}
.r:last-child{{border:0}}
.face{{width:84px;height:84px;border-radius:50%;object-fit:cover}}
.nm{{font-size:30px;font-weight:700;letter-spacing:-.01em}} .nm small{{display:block;font-size:22px;font-weight:400;color:{MUTED};margin-top:4px;white-space:nowrap}}
.from{{display:flex;align-items:center;gap:12px;font-size:25px;min-width:0}} .from span{{white-space:nowrap;overflow:hidden;text-overflow:ellipsis}}
.from small{{font-size:25px;color:{MUTED};white-space:nowrap}} .fl{{width:34px;height:34px;border-radius:8px;object-fit:cover;flex:none}}
.now{{font-size:26px;font-weight:600;color:{ACCENT};white-space:nowrap}} .now em{{font-style:normal;font-weight:500;color:{MUTED}}}
.more{{position:absolute;left:0;right:0;top:770px;text-align:center;font-size:24px;color:{MUTED}}}
.foot{{position:absolute;left:0;right:0;bottom:40px;display:flex;align-items:center;justify-content:center;gap:12px;font-size:26px;color:{MUTED}}} .foot b{{color:{INK};font-weight:600}} .foot img{{height:36px}}
</style></head><body>
<h1>{esc(d.get("title") or "Founders before they launch")}</h1>
<div class="sub">{esc(d.get("subtitle") or "")}</div>
<div class="list">{rows}</div>
{more}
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
