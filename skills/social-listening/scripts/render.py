#!/usr/bin/env python3
"""Render a social-listening result (the JSON social-listening.js returns, plus the `themes` the agent adds) as a PNG.

    python3 render.py result.json out.png [--full-names]

One idea: the biggest voices posting about the topic (up to five, ranked by followers), each with face, name, one
sub-line (title, company) and the follower count. Themes and engagement go in the chat report, not on the image.
Private people show as first name + surname initial unless --full-names is passed.
Drawn as HTML and photographed by headless Chrome at 2x. Every image is inlined as base64.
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
INK, MUTED, FAINT, BG, LINE = "#141416", "#6a6a73", "#9a9aa3", "#fbfaf8", "#e7e5ee"
VIOLET, VIOLET_SOFT = "#5547e2", "#e6e3fb"
esc = html.escape


def inline(url):
    """Fetch an image and return it as a data URI, or '' when it can't be fetched."""
    if not url:
        return ""
    if url.startswith("data:"):
        return url
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=10) as r:
            data, kind = r.read(), r.headers.get_content_type() or "image/jpeg"
        return f"data:{kind};base64,{base64.b64encode(data).decode()}"
    except Exception:  # noqa: BLE001
        return ""


def mark():
    with open(os.path.join(HERE, "..", "assets", "crustdata-mark.svg"), "rb") as f:
        return "data:image/svg+xml;base64," + base64.b64encode(f.read()).decode()


def short_name(name, full):
    parts = (name or "").split()
    if full or len(parts) < 2 or parts[-1].endswith("."):
        return name
    return f"{parts[0]} {parts[-1][0]}."


def num(n):
    return f"{n / 1000:.1f}k".replace(".0k", "k") if n >= 1000 else f"{n:,}"


def k(n):
    return f"{n / 1000:.1f}k" if n >= 1000 else f"{n}"


def monogram(name, size):
    letters = "".join(w[0] for w in (name or "?").split()[:2]).upper()
    return f'<div class="mono" style="width:{size}px;height:{size}px;font-size:{size * 0.38:.0f}px">{esc(letters)}</div>'


def build(d, full):
    """One idea: the biggest voices posting about the topic, ranked by followers. Face, name, one sub-line, one number."""
    voices = sorted([a for a in d["authors"] if a.get("followers")], key=lambda a: -a["followers"])[:5]
    rows = []
    for v in voices:
        face = inline(v.get("photo"))
        img = f'<img class="face" src="{face}">' if face else monogram(v["name"], 104)
        rows.append(f"""
<div class="row">{img}
  <div class="who"><div class="nm">{esc(short_name(v["name"], full))}</div><div class="ti">{esc(v.get("title") or "")}, {esc(v.get("company") or "")}</div></div>
  <div class="num"><b>{num(v["followers"])}</b><span>followers</span></div>
</div>""")
    return f"""<!doctype html><html><head><meta charset="utf-8">
<link href="https://fonts.googleapis.com/css2?family=Newsreader:opsz@6..72&family=Inter:wght@400;500;600&display=swap" rel="stylesheet">
<style>
*{{box-sizing:border-box;margin:0}} body{{width:{W}px;height:{H}px;background:{BG};font-family:Inter,-apple-system,"Segoe UI",system-ui,sans-serif;color:{INK};position:relative;overflow:hidden}}
h1{{position:absolute;left:0;right:0;top:64px;text-align:center;font-family:Newsreader,Georgia,"Times New Roman",serif;font-weight:400;font-size:72px;letter-spacing:-.02em}}
.sub{{position:absolute;left:0;right:0;top:164px;text-align:center;font-size:32px;color:{MUTED}}}
.list{{position:absolute;left:160px;right:160px;top:260px}}
.row{{display:flex;align-items:center;gap:36px;height:140px;border-bottom:1px solid {LINE}}} .row:last-child{{border-bottom:none}}
.face,.mono{{width:104px;height:104px;border-radius:50%;object-fit:cover;flex:none;background:#eee}}
.mono{{display:flex;align-items:center;justify-content:center;background:{VIOLET_SOFT};color:{VIOLET};font-weight:600}}
.who{{flex:1;min-width:0}} .nm{{font-size:40px;font-weight:600}} .ti{{font-size:28px;color:{MUTED};margin-top:6px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}}
.num{{text-align:right}} .num b{{display:block;font-family:Newsreader,Georgia,"Times New Roman",serif;font-weight:400;font-size:60px;line-height:1;color:{VIOLET}}} .num span{{font-size:24px;color:{MUTED}}}
.foot{{position:absolute;left:0;right:0;bottom:48px;display:flex;justify-content:center;align-items:center;gap:12px;font-size:28px;color:{MUTED}}} .foot b{{color:{INK};font-weight:600}} .foot img{{height:36px}}
</style></head><body>
<h1>Who is talking about {esc(d["topic"])}</h1>
<div class="sub">The biggest voices posting about it on LinkedIn</div>
<div class="list">{"".join(rows)}</div>
<div class="foot">Data by <img src="{mark()}"> <b>Crustdata</b></div>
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
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    src, out = args[0], args[1]
    d = json.load(open(src))
    page = os.path.abspath(os.path.splitext(out)[0] + ".html")
    with open(page, "w") as f:
        f.write(build(d, "--full-names" in sys.argv))
    print(out if screenshot(page, out) else page)


if __name__ == "__main__":
    main()
