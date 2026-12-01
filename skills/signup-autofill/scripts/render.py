#!/usr/bin/env python3
"""Render a signup-autofill result (the result JSON shaped as SKILL.md spells out) as a before/after signup form.

    python3 render.py result.json out.png [index]

Left: the form as the user sees it today, only the email typed. Right: the same form pre-filled from that email.
Drawn as HTML and photographed by headless Chrome at 2x. Logos and faces are inlined as base64.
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


def mask(email):
    local, dom = email.split("@")
    return f"{re.split(r'[._-]', local)[0]}•••@{dom}"


SIZE = {"1-10": "1-10", "2-10": "2-10", "11-50": "11-50", "51-200": "51-200", "201-500": "201-500", "501-1000": "501-1,000",
        "1001-5000": "1,001-5,000", "5001-10000": "5,001-10,000", "10001+": "10,000+"}


def page(res):
    p = res["prefill"]
    logo, face = inline(p.get("company_logo")), inline(p.get("face"))
    name = " ".join(x for x in (p.get("first_name"), p.get("last_name")) if x)
    fields = [
        ("Work email", mask(res["email"]), None, True),
        ("Full name", name, face, False),
        ("Job title", p.get("job_title"), None, False),
        ("Company", p.get("company_name"), logo, False),
        ("Company size", SIZE.get(p.get("company_size") or "", p.get("company_size")), None, False),
        ("Industry", p.get("industry"), None, False),
    ]
    filled = sum(1 for f in fields[1:] if f[1])

    def form(after):
        rows = []
        for label, value, img, typed in fields:
            if typed:
                body, cls = f'<span class="v">{esc(value)}</span>', "in typed"
            elif after and value:
                pic = f'<img src="{img}" class="{"face" if img is face else "logo"}">' if img else ""
                body, cls = f'{pic}<span class="v">{esc(value)}</span>', "in filled"
            else:
                body, cls = "", "in"
            rows.append(f'<div class="f"><label>{esc(label)}</label><div class="{cls}">{body}</div></div>')
        return "".join(rows)

    return f"""<!doctype html><html><head><meta charset="utf-8">
<link href="https://fonts.googleapis.com/css2?family=Newsreader:opsz@6..72&family=Inter:wght@400;500;600&display=swap" rel="stylesheet">
<style>
*{{box-sizing:border-box;margin:0}} body{{width:{W}px;height:{H}px;background:{BG};font-family:Inter,sans-serif;color:{INK};position:relative;overflow:hidden}}
h1{{position:absolute;left:0;right:0;top:80px;text-align:center;font-family:Newsreader,serif;font-weight:400;font-size:76px;letter-spacing:-.02em}}
.sub{{position:absolute;left:0;right:0;top:184px;text-align:center;font-size:30px;color:{MUTED}}} .sub b{{color:{INK};font-weight:600}}
.col{{position:absolute;top:290px;width:600px}} .col.a{{left:130px}} .col.b{{left:870px}}
.col h2{{font-size:24px;font-weight:600;letter-spacing:.1em;text-transform:uppercase;color:{FAINT};margin-bottom:26px}} .col.b h2{{color:{VIOLET}}}
.f{{margin-bottom:16px}} .f label{{display:block;font-size:24px;color:{MUTED};margin-bottom:8px}}
.in{{height:66px;border:1.5px solid {LINE};border-radius:14px;background:#fff;display:flex;align-items:center;gap:16px;padding:0 22px;font-size:30px}}
.in .ph{{color:#c4c3ca}} .in.typed .v{{color:{INK}}} .in.filled{{border-color:{VIOLET};background:{VIOLET_SOFT}}} .in.filled .v{{font-weight:500}}
.in img{{width:44px;height:44px;object-fit:cover}} .in img.face{{border-radius:50%}} .in img.logo{{border-radius:10px}}
.arrow{{position:absolute;left:760px;top:610px;width:80px;text-align:center;font-size:56px;color:{VIOLET}}}
.foot{{position:absolute;left:0;right:0;bottom:52px;display:flex;align-items:center;justify-content:center;gap:12px;font-size:26px;color:{MUTED}}} .foot b{{color:{INK};font-weight:600}} .foot img{{height:36px}}
</style></head><body>
<h1>One email fills the whole form</h1>
<div class="sub">The user types {esc(mask(res["email"]))}</div>
<div class="col a"><h2>Before</h2>{form(False)}</div>
<div class="arrow">→</div>
<div class="col b"><h2>After</h2>{form(True)}</div>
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
    out = sys.argv[2] if len(sys.argv) > 2 else "signup-autofill.png"
    res = [r for r in data["results"] if not r.get("personal")][int(sys.argv[3]) if len(sys.argv) > 3 else 0]
    doc = page({**res, "spent": data.get("spent", 0)})
    html_path = os.path.splitext(out)[0] + ".html"
    open(html_path, "w").write(doc)
    if not screenshot(os.path.abspath(html_path), out):
        print(f"No Chrome or Playwright found. Open {html_path} in a browser instead.")
    else:
        print(out)
