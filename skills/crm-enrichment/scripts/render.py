#!/usr/bin/env python3
"""Render a crm-enrichment result (the result JSON shaped as SKILL.md spells out) as a PNG.

    python3 render.py result.json out.png

One idea: a domain goes in, a company record comes out. Up to four rows of logo, company, the domain with industry
and HQ on one line, and the company's own employee range. The rest is one grey line. Images are inlined, so the HTML next to the PNG is
one self-contained file. Photographed by headless Chrome at 2x.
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
MARK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "crustdata-mark.svg")
_seen = {}


def inline(src):
    """Any image (URL or file) as a data: URI, so the chart is one self-contained file. Empty when it can't be read."""
    if not src or src.startswith("data:"):
        return src or ""
    if src not in _seen:
        try:
            if src.startswith("http"):
                req = urllib.request.Request(src, headers={"User-Agent": "Mozilla/5.0"})
                data = urllib.request.urlopen(req, timeout=10).read()
            else:
                data = open(src[7:] if src.startswith("file://") else src, "rb").read()
            head = data[:300].lstrip()
            mime = ("image/svg+xml" if head.startswith(b"<?xml") or head.startswith(b"<svg") else
                    "image/png" if data[:4] == b"\x89PNG" else "image/webp" if data[8:12] == b"WEBP" else "image/jpeg")
            _seen[src] = f"data:{mime};base64,{base64.b64encode(data).decode()}"
        except Exception:
            _seen[src] = ""
    return _seen[src]


def esc(x):
    return html.escape(str(x)) if x is not None else ""


def money(v):
    if not v:
        return None
    for div, suf in ((1e9, "B"), (1e6, "M"), (1e3, "K")):
        if v >= div:
            n = v / div
            return f"${n:.1f}{suf}".replace(".0" + suf, suf) if n < 100 else f"${n:.0f}{suf}"
    return f"${v:.0f}"


W, H = 1600, 1200
ACCENT = "#5547E2"
MAX_ROWS = 6


def page(title, subtitle, head_right, rows, more):
    """The one shared layout: title, plain subtitle, up to six rows of image / name / sub-line / one value, footer."""
    body = "".join(
        f'<div class="row"><img class="{r["shape"]}" src="{r["img"]}"><div class="tx"><div class="nm">{esc(r["name"])}</div>'
        f'<div class="sb">{r["sub"]}</div></div><div class="val">{esc(r["value"])}</div></div>' for r in rows)
    tail = f'<div class="more">{esc(more)}</div>' if more else ""
    return f"""<!doctype html><html><head><meta charset="utf-8">
<link href="https://fonts.googleapis.com/css2?family=Newsreader:opsz@6..72&family=Inter:wght@400;500;600&display=swap" rel="stylesheet">
<style>
*{{box-sizing:border-box;margin:0}} body{{width:{W}px;height:{H}px;background:#fbfaf8;font-family:Inter,-apple-system,"Segoe UI",system-ui,sans-serif;color:#141416;position:relative;overflow:hidden}}
h1{{position:absolute;left:0;right:0;text-align:center;top:70px;font-family:Newsreader,Georgia,"Times New Roman",serif;font-weight:400;font-size:72px;letter-spacing:-0.02em}}
.sub{{position:absolute;left:0;right:0;text-align:center;top:168px;font-size:28px;color:#6a6a73}}
.list{{position:absolute;left:200px;right:200px;top:250px}}
.hr{{text-align:right;font-size:24px;font-weight:600;letter-spacing:.08em;text-transform:uppercase;color:#9a9aa3;height:40px}}
.row{{display:flex;align-items:center;gap:28px;height:118px;border-top:1px solid #ebe9e4}}
.row:last-of-type{{border-bottom:1px solid #ebe9e4}}
.face{{width:80px;height:80px;border-radius:50%;object-fit:cover;flex:none}}
.logo{{width:72px;height:72px;border-radius:16px;object-fit:cover;flex:none;box-shadow:0 0 0 1px rgba(0,0,0,.07)}}
.tx{{flex:1;min-width:0}} .nm{{font-size:32px;font-weight:600;white-space:nowrap}} .sb{{font-size:25px;color:#6a6a73;margin-top:6px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}}
.ar{{color:#b5b3bb;margin:0 6px}} .dm{{font-family:ui-monospace,Menlo,monospace;font-size:24px}}
.val{{font-size:38px;font-weight:600;color:{ACCENT};font-variant-numeric:tabular-nums;white-space:nowrap}}
.more{{margin-top:20px;font-size:24px;color:#9a9aa3;text-align:center}}
.foot{{position:absolute;left:0;right:0;bottom:52px;display:flex;align-items:center;justify-content:center;gap:12px;font-size:24px;color:#6a6a73}} .foot b{{color:#141416;font-weight:600}} .foot img{{height:34px}}
</style></head><body>
<h1>{esc(title)}</h1>
<div class="sub">{esc(subtitle)}</div>
<div class="list"><div class="hr">{esc(head_right)}</div>{body}{tail}</div>
<div class="foot">Data by <img src="{inline(MARK)}"> <b>Crustdata</b></div>
</body></html>"""


SHOW = 4
COUNTRY = {"United States": "", "United Kingdom": "UK", "Germany": "Germany", "France": "France", "Canada": "Canada"}
INDUSTRY = {"Software Development": "Software", "Human Resources Services": "HR software", "Financial Services": "Fintech",
            "Technology, Information and Internet": "Internet", "IT Services and IT Consulting": "IT services", "Design Services": "Design"}


def size(r):
    return "-".join(f"{int(x):,}" if x.isdigit() else x for x in str(r).replace("+", "").split("-")) + ("+" if "+" in str(r) else "")


def city(s):
    parts = [p.strip() for p in (s or "").split(",") if p.strip()]
    if not parts:
        return ""
    c = COUNTRY.get(parts[-1], parts[-1])
    return f"{parts[0]}, {c}" if c else parts[0]


def build(d):
    full = [r for r in d["rows"] if r.get("company") and r.get("headcount") and r.get("industry") and r.get("hq")]
    rows = []
    for r in full[:SHOW]:
        bits = [INDUSTRY.get(r["industry"], r["industry"]), city(r.get("hq"))]
        # the one number is the company's own size range: funding totals in the data can include secondaries
        rows.append({"img": inline(r.get("logo")), "shape": "logo", "name": r["company"], "value": size(r["headcount"]),
                     "sub": f'<span class="dm">{esc(r["domain"])}</span><span class="ar">→</span>' + esc(" · ".join(b for b in bits if b))})
    rest = len(d["rows"]) - len(rows)
    return page("Every domain, a full record", f"{len(d['rows'])} account domains from a CRM", "Employees", rows,
                f"+ {rest} more, filled the same way" if rest > 0 else "")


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
    src, out = sys.argv[1], sys.argv[2]
    d = json.load(open(src))
    page = os.path.abspath(os.path.splitext(out)[0] + ".html")
    with open(page, "w") as f:
        f.write(build(d))
    if screenshot(page, out):
        print(out)
    else:
        # No browser here: the HTML is the chart. Open it, or screenshot it wherever a browser exists.
        print(page)


if __name__ == "__main__":
    main()
