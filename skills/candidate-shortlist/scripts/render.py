#!/usr/bin/env python3
"""Render a candidate-shortlist result (the result JSON its SKILL.md describes) as a PNG.

    python3 render.py result.json out.png [--showcase]

The top five candidates as one ranked list: face, name, role · company, and the fit score as a bar. --showcase (for public examples) keeps only rows with a real photo whose title and company were web-verified. Drawn as
HTML and photographed by headless Chrome at 2x.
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
W, H = 1600, 1200
ACCENT = "#5547E2"
MARK_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "crustdata-mark.svg")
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
SHORT = {"amazon web services (aws)": "AWS", "go (programming language)": "Go", "apache kafka": "Kafka",
         "google cloud platform (gcp)": "GCP", "java virtual machine (jvm)": "JVM"}
e = html.escape


def skill(s):
    return SHORT.get(s.lower(), re.sub(r"\s*\(.*?\)", "", s))


def initials(n):
    p = [x for x in re.split(r"\s+", n.replace(".", "")) if x]
    return (p[0][0] + (p[-1][0] if len(p) > 1 else "")).upper()


def tenure(x):
    if round(x * 12) < 12:
        return f"{max(1, round(x * 12))} mo"
    if x < 1.05:
        return "1 yr"
    return f"{x:.0f} yrs" if x >= 2 else f"{x:.1f} yrs"


def co(n):
    return re.split(r" - | \(|, a ", n)[0].strip()


def row(i, c, top_score):
    photo = inline(c.get("photo"))
    face = (f'<img class="face" src="{photo}">' if photo
            else f'<div class="face ini">{initials(c["name"])}</div>')       # live runs only; --showcase skips these rows
    sub = [e(c["title"]), e(co(c["company"]))]
    w = max(4, round(440 * c["score"] / max(top_score, 1)))
    rank = f'<div class="rank">{i}</div>' if i else ""
    return f"""<div class="row">{rank}{face}
  <div class="who"><div class="nm">{e(c["name"])}</div><div class="sub">{" · ".join(sub)}</div></div>
  <div class="bar"><i style="width:{w}px"></i><b>{c["score"]}</b></div>
</div>"""


def build(d, showcase=False):
    b = d["brief"]
    pool = [c for c in d["shortlist"] if "photo" in c]
    if showcase:                  # the public example shows real faces only, so no ranks with gaps
        pool = [c for c in pool if c.get("photo") and c.get("verified", True)]   # and web-verified (see notes)
    top = pool[:5]
    title = f'{"Senior " if b.get("seniority") else ""}{b["role"]}s in {b["city"] or b.get("country", "")}'
    title = title[0].upper() + title[1:]
    if any(re.search(r"financ|bank", x, re.I) for x in b.get("industries", [])):
        title += " at fintechs"
    lead = ""
    if d.get("jd"):        # started from a job description: its title is the headline
        title = re.sub(r"\s+-\s+", ", ", d["jd"]["title"])
        lead = f'From a job description · {e(d["jd"].get("location") or b.get("city") or "")} · '
    # subtitle names the input only: no counts or credits on the image
    sub = lead.rstrip(" ·") if lead else f'Shortlist for {e(b["role"])}s'

    more = len(d["shortlist"]) - len(top)
    rows = "".join(row(0 if showcase else k + 1, c, top[0]["score"]) for k, c in enumerate(top))
    return f"""<!doctype html><html><head><meta charset="utf-8">
<link href="https://fonts.googleapis.com/css2?family=Newsreader:opsz@6..72&family=Inter:wght@400;500;600&display=swap" rel="stylesheet">
<style>
*{{box-sizing:border-box;margin:0}} body{{width:{W}px;height:{H}px;background:#fbfaf8;font-family:Inter,-apple-system,"Segoe UI",system-ui,sans-serif;color:#141416;position:relative;overflow:hidden}}
h1{{position:absolute;left:0;right:0;text-align:center;top:70px;font-family:Newsreader,Georgia,"Times New Roman",serif;font-weight:400;font-size:72px;letter-spacing:-0.02em}}
.subt{{position:absolute;left:0;right:0;text-align:center;top:178px;font-size:26px;color:#6a6a73}} .subt b{{color:#141416;font-weight:600}}
.list{{position:absolute;left:140px;right:140px;top:276px}}
.head{{display:flex;justify-content:space-between;font-size:15px;font-weight:600;letter-spacing:.12em;text-transform:uppercase;color:#9a9aa3;padding-bottom:14px;border-bottom:1px solid #e6e4df}}
.row{{height:{142 if len(top) >= 5 else 170}px;display:flex;align-items:center;gap:26px;border-bottom:1px solid #e6e4df}}
.rank{{width:24px;font-size:22px;color:#9a9aa3;font-variant-numeric:tabular-nums}}
.face{{width:76px;height:76px;border-radius:50%;object-fit:cover;flex:none}}
.ini{{display:flex;align-items:center;justify-content:center;font-size:26px;font-weight:600;color:{ACCENT};background:#eceaf9}}
.who{{flex:1;min-width:0}} .nm{{font-size:30px;font-weight:600;letter-spacing:-0.01em}} .sub{{font-size:24px;color:#6a6a73;margin-top:4px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}}
.bar{{width:540px;display:flex;align-items:center;gap:18px}} .bar i{{display:block;height:30px;border-radius:6px;background:{ACCENT}}}
.bar b{{font-size:28px;font-weight:600;font-variant-numeric:tabular-nums}}
.more{{font-size:22px;color:#9a9aa3;padding-top:22px}}
.foot{{position:absolute;left:0;right:0;bottom:64px;display:flex;align-items:center;justify-content:center;gap:12px;font-size:24px;color:#6a6a73}} .foot b{{color:#141416;font-weight:600}} .foot img{{height:34px}}
</style></head><body>
<h1>{e(title)}</h1>
<div class="subt">{sub}</div>
<div class="list"><div class="head"><span>Candidate · role · company</span><span style="width:540px">Fit score</span></div>
{rows}<div class="more">{f"+{more} more ranked in the shortlist" if more > 0 else ""}</div></div>
<div class="foot">Data by <img src="{inline(MARK_PATH)}"> <b>Crustdata</b></div>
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
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    src, out = args[0], args[1]
    d = json.load(open(src))
    page = os.path.abspath(os.path.splitext(out)[0] + ".html")
    with open(page, "w") as f:
        f.write(build(d, showcase="--showcase" in sys.argv))
    print(out if screenshot(page, out) else page)


if __name__ == "__main__":
    main()
