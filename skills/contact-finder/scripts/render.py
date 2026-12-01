#!/usr/bin/env python3
"""Render a contact-finder result (the result JSON its SKILL.md describes) as a contact sheet PNG.

    python3 render.py result.json out.png

One row per candidate: face, name, "role · company", then each requested channel as plain masked text (the address
on the employer's own domain first). Values are masked in the image (it
gets shared); the JSON keeps them.
Drawn as HTML and photographed by headless Chrome at 2x.
"""
import base64
import html
import json
import os
import re
import shutil
import subprocess
import sys
import urllib.request

CHROMES = [
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Chromium.app/Contents/MacOS/Chromium",
    "google-chrome", "google-chrome-stable", "chromium", "chromium-browser",
]
W, ROW, ROWS = 1600, 120, 25
ACCENT = "#5547E2"
PRICE = {"business": 1, "personal": 2, "phone": 2}
LABEL = {"business": "Business email", "personal": "Personal email", "phone": "Phone"}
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


def mask(v):
    v = str(v)
    if "•" in v:
        return v
    if "@" in v:
        local, dom = v.split("@", 1)
        return f"{local[:1]}•••@{dom}"
    digits = re.sub(r"\D", "", v)
    return f"{v[:7].strip()} ••• ••{digits[-2:]}"


def initials(name):
    return "".join(w[0] for w in name.replace(".", "").split()[:2]).upper()


def best(vals, company):
    """The value to show for one channel: not invalid, and on the employer's own domain when there is one."""
    good = [x for x in vals or [] if x.get("status") != "invalid"]
    key = re.sub(r"[^a-z0-9]", "", (company or "").lower())
    own = [x for x in good if key and key in str(x["value"]).split("@")[-1].replace(".", "")]
    return (own or good or [None])[0]


def build(d):
    want = [c for c in PRICE if c in (d.get("want") or [])]
    people = d["people"][:ROWS]
    gated = set(d.get("unavailable") or [])
    H = 1000 if len(people) <= 5 else 1000 + (len(people) - 5) * ROW
    cols = want + [c for c in PRICE if c in gated]
    colw = 380 if len(cols) == 2 else 300
    rows = []
    for p in people:
        face = (f'<img class="face" src="{inline(p["photo"])}">' if p.get("photo")
                else f'<div class="face ini">{e(initials(p["name"]))}</div>')
        title = re.split(r"\s+at\s+", p.get("title") or "", maxsplit=1)[0]
        cells = []
        for c in cols:
            v = None if c in gated else best((p.get("result") or {}).get(c), p.get("company"))
            txt = "Not on plan" if c in gated else e(mask(v["value"])) if v else "Not found"
            cells.append(f'<div class="v{"" if v else " none"}" style="width:{colw}px">{txt}</div>')
        rows.append(f'<div class="row">{face}<div class="who"><b>{e(p["name"])}</b><span>{e(title)} · {e(p.get("company") or "")}</span></div>{"".join(cells)}</div>')
    heads = "".join(f'<div style="width:{colw}px">{LABEL[c]}</div>' for c in cols)
    return f"""<!doctype html><html><head><meta charset="utf-8">
<link href="https://fonts.googleapis.com/css2?family=Newsreader:opsz@6..72&family=Inter:wght@400;500;600&display=swap" rel="stylesheet">
<style>
*{{box-sizing:border-box;margin:0}} body{{width:{W}px;height:{H}px;background:#fbfaf8;font-family:Inter,-apple-system,"Segoe UI",system-ui,sans-serif;color:#141416;position:relative;overflow:hidden}}
h1{{position:absolute;left:0;right:0;text-align:center;top:72px;font-family:Newsreader,Georgia,"Times New Roman",serif;font-weight:400;font-size:64px;letter-spacing:-0.02em}}
.sub{{position:absolute;left:0;right:0;text-align:center;top:160px;font-size:24px;color:#6a6a73}} .sub b{{color:#141416;font-weight:600}}
.list{{position:absolute;left:120px;right:120px;top:210px}}
.head{{display:flex;justify-content:flex-end;font-size:24px;font-weight:600;color:{ACCENT};padding-bottom:14px}}
.row{{display:flex;align-items:center;height:{ROW}px;border-top:1px solid #ecebe7}}
.face{{width:72px;height:72px;border-radius:50%;object-fit:cover;flex:none;background:#ecebf7}}
.ini{{display:flex;align-items:center;justify-content:center;font-size:24px;font-weight:600;color:{ACCENT}}}
.who{{flex:1;min-width:0;margin-left:24px}} .who b{{display:block;font-size:28px;font-weight:600}} .who span{{display:block;font-size:24px;color:#6a6a73;margin-top:4px}}
.v{{font-size:24px;font-variant-numeric:tabular-nums;flex:none}} .v.none{{color:#b4b3ba}}
.foot{{position:absolute;left:0;right:0;bottom:56px;display:flex;align-items:center;justify-content:center;gap:12px;font-size:24px;color:#6a6a73}} .foot b{{color:#141416;font-weight:600}} .foot img{{height:32px}}
</style></head><body>
<h1>Candidate contacts</h1>
<div class="list"><div class="head">{heads}</div>{"".join(rows)}</div>
<div class="foot">Data by <img src="{inline(MARK)}"> <b>Crustdata</b></div>
</body></html>""", H


def find_chrome():
    for c in CHROMES:
        path = c if os.path.isabs(c) and os.path.exists(c) else shutil.which(c)
        if path:
            return path
    return None


def screenshot(page, out, h):
    """PNG through a local Chrome/Chromium, else Playwright. Returns False when neither is there."""
    chrome = find_chrome()
    if chrome:
        subprocess.run(
            [chrome, "--headless=new", "--disable-gpu", "--no-sandbox", "--hide-scrollbars", f"--window-size={W},{h}",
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
        pg = b.new_page(viewport={"width": W, "height": h}, device_scale_factor=2)
        pg.goto(f"file://{page}")
        pg.wait_for_timeout(1500)
        pg.screenshot(path=out)
        b.close()
    return True


def main():
    src, out = sys.argv[1], sys.argv[2]
    d = json.load(open(src))
    doc, h = build(d)
    page = os.path.abspath(os.path.splitext(out)[0] + ".html")
    with open(page, "w") as f:
        f.write(doc)
    if screenshot(page, out, h):
        print(out)
    else:
        # No browser here: the HTML is the chart. Open it, or screenshot it wherever a browser exists.
        print(page)


if __name__ == "__main__":
    main()
