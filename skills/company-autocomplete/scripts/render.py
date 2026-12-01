#!/usr/bin/env python3
"""Render a company-autocomplete result (the result JSON shaped as SKILL.md spells out) as a search box with its dropdown.

    python3 render.py result.json out.png

The typed text sits in the box; under it, one row per suggestion: logo, name (typed part in bold), domain and
Drawn as HTML and photographed by headless Chrome at 2x. Logos are inlined as base64.
"""
import base64
import html
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.request

CHROMES = [
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Chromium.app/Contents/MacOS/Chromium",
    "google-chrome", "google-chrome-stable", "chromium", "chromium-browser",
]
W, H = 1600, 1200
HERE = os.path.dirname(os.path.abspath(__file__))
INK, MUTED, FAINT, LINE, BG = "#141416", "#6a6a73", "#a3a3ab", "#e4e2ea", "#fbfaf8"
VIOLET, VIOLET_SOFT = "#5547e2", "#f1effd"
esc = html.escape


def inline(url):
    """Fetch an image once and return it as a data: URI, so the PNG and the HTML never depend on the network."""
    if not url:
        return ""
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "render"}), timeout=15) as r:
            kind = r.headers.get("Content-Type", "image/jpeg").split(";")[0]
            return f"data:{kind};base64," + base64.b64encode(r.read()).decode()
    except Exception:  # noqa: BLE001
        return ""


def mark():
    return "data:image/svg+xml;base64," + base64.b64encode(open(os.path.join(HERE, "..", "assets", "crustdata-mark.svg"), "rb").read()).decode()




def page(d):
    q = d["query"]
    rows = []
    for i, s in enumerate(d["suggestions"][:6]):
        n = s["name"]
        k = n.lower().find(q.lower())
        name = esc(n) if k < 0 else f"{esc(n[:k])}<u>{esc(n[k:k + len(q)])}</u>{esc(n[k + len(q):])}"
        rows.append(f'<div class="row{" on" if i == 0 else ""}"><img src="{inline(s.get("logo"))}"><div class="t"><b>{name}</b>'
                    f'<span>{esc(s["domain"])}</span></div></div>')
    n = len(d["suggestions"])
    return f"""<!doctype html><html><head><meta charset="utf-8">
<link href="https://fonts.googleapis.com/css2?family=Newsreader:opsz@6..72&family=Inter:wght@400;500;600&display=swap" rel="stylesheet">
<style>
*{{box-sizing:border-box;margin:0}} body{{width:{W}px;height:{H}px;background:{BG};font-family:Inter,-apple-system,"Segoe UI",system-ui,sans-serif;color:{INK};position:relative;overflow:hidden}}
h1{{position:absolute;left:0;right:0;top:80px;text-align:center;font-family:Newsreader,Georgia,"Times New Roman",serif;font-weight:400;font-size:76px;letter-spacing:-.02em}}
.sub{{position:absolute;left:0;right:0;top:184px;text-align:center;font-size:30px;color:{MUTED}}} .sub b{{color:{INK};font-weight:600}}
.box{{position:absolute;left:330px;top:290px;width:940px}}
.label{{font-size:24px;color:{MUTED};margin-bottom:10px}}
.input{{height:84px;border:2px solid {VIOLET};border-radius:16px;background:#fff;display:flex;align-items:center;padding:0 28px;font-size:34px;box-shadow:0 0 0 6px #eceafd}}
.input i{{display:inline-block;width:3px;height:40px;background:{INK};margin-left:3px}}
.list{{margin-top:14px;background:#fff;border:1.5px solid {LINE};border-radius:18px;padding:10px 0}}
.row{{height:112px;display:flex;align-items:center;gap:26px;padding:0 30px;border-top:1px solid #f0eff3}} .row:first-child{{border-top:0}}
.row.on{{background:{VIOLET_SOFT}}}
.row img{{width:64px;height:64px;border-radius:14px;object-fit:cover;background:#fff;border:1px solid #efeef2}}
.row .t{{flex:1}} .row b{{display:block;font-size:32px;font-weight:500}} .row b u{{text-decoration:none;font-weight:700}}
.row span{{display:block;font-size:24px;color:{MUTED};margin-top:4px}}
.row em{{font-style:normal;font-size:24px;color:{FAINT};font-variant-numeric:tabular-nums}}
.foot{{position:absolute;left:0;right:0;bottom:52px;display:flex;align-items:center;justify-content:center;gap:12px;font-size:26px;color:{MUTED}}} .foot b{{color:{INK};font-weight:600}} .foot img{{height:36px}}
</style></head><body>
<h1>Company autocomplete, with real logos</h1>
<div class="sub">The user types “{esc(q)}”</div>
<div class="box"><div class="label">Company</div><div class="input">{esc(q)}<i></i></div><div class="list">{"".join(rows)}</div></div>
<div class="foot">Data by <img src="{mark()}"> <b>Crustdata</b></div>
</body></html>"""


def find_chrome():
    for c in CHROMES:
        path = c if os.path.isabs(c) and os.path.exists(c) else shutil.which(c)
        if path:
            return path
    return None


def screenshot(page_path, out):
    chrome = find_chrome()
    if chrome:
        subprocess.run([chrome, "--headless=new", "--disable-gpu", "--no-sandbox", "--hide-scrollbars", f"--window-size={W},{H}",
                        "--force-device-scale-factor=2", "--virtual-time-budget=10000", f"--screenshot={os.path.abspath(out)}",
                        f"file://{page_path}"], check=True, capture_output=True)
        return True
    try:
        from playwright.sync_api import sync_playwright  # type: ignore
    except ImportError:
        return False
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": W, "height": H}, device_scale_factor=2)
        pg.goto(f"file://{page_path}")
        pg.wait_for_timeout(2000)
        pg.screenshot(path=out)
        b.close()
    return True


if __name__ == "__main__":
    data = json.load(open(sys.argv[1]))
    out = sys.argv[2] if len(sys.argv) > 2 else "company-autocomplete.png"
    html_path = os.path.splitext(out)[0] + ".html"
    open(html_path, "w").write(page(data))
    if not screenshot(os.path.abspath(html_path), out):
        print(f"No Chrome or Playwright found. Open {html_path} in a browser instead.")
    else:
        print(out)
