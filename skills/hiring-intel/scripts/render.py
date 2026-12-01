"""Render a hiring-intel result (the JSON hiring-intel.js returns) as a PNG.

    python3 render.py result.json out.png

Title, one plain subtitle, and the six companies with the most open roles that list pay: logo, name, the typical
pay range in their posts, and ONE bar with the number of open roles. Drawn as HTML and photographed by headless
Chrome at 2x.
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
W, H = 1600, 1110
ROW = 124
ACCENT = "#5547E2"
GREEN = "#1f7a4d"
MARK_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "crustdata-mark.svg")
MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
_cache = {}
e = html.escape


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
            mime = mime if mime.startswith("image/") else "image/jpeg"
            _cache[src] = f"data:{mime};base64," + base64.b64encode(data).decode()
        except Exception:
            _cache[src] = ""
    return _cache[src]


def short_name(n):
    """Private people get a surname initial on public images: "Vianney Dupoy de Guitard" -> "Vianney D."."""
    p = [x for x in re.split(r"\s+", n.strip()) if x]
    if len(p) < 2 or re.fullmatch(r"[A-Z]\.", p[-1]):
        return n
    return f"{p[0]} {p[1][0].upper()}."


def k(v):
    return f"${v / 1000:.0f}k"


def im(r):
    """The logo, or the name's initials on a tile when there is no logo."""
    if r.get("img"):
        return f'<img class="im" src="{r["img"]}">'
    letters = "".join(w[0] for w in r["name"].split()[:2]).upper()
    return f'<div class="im mono">{e(letters)}</div>'


def page(title, sub, rows, img_round=True):
    """The one layout all three skills share: title, one plain subtitle, 5-6 rows, footer. Nothing else."""
    rad = "50%" if img_round else "16px"
    body = "".join(f"""<div class="row">{im(r)}<div class="who"><div class="nm">{e(r['name'])}</div>
<div class="sl">{e(r['sub'])}</div></div>{r.get('bar', '')}<div class="num">{r['num']}</div></div>""" for r in rows)
    return f"""<!doctype html><html><head><meta charset="utf-8">
<link href="https://fonts.googleapis.com/css2?family=Newsreader:opsz@6..72&family=Inter:wght@400;500;600;700&display=swap" rel="stylesheet">
<style>
*{{box-sizing:border-box;margin:0}} body{{width:{W}px;height:{H}px;background:#fbfaf8;font-family:Inter,-apple-system,"Segoe UI",system-ui,sans-serif;color:#141416;position:relative;overflow:hidden}}
h1{{position:absolute;left:80px;right:80px;text-align:center;top:64px;font-family:Newsreader,Georgia,"Times New Roman",serif;font-weight:400;font-size:64px;letter-spacing:-0.02em}}
.sub{{position:absolute;left:80px;right:80px;text-align:center;top:156px;font-size:28px;color:#6a6a73}}
.list{{position:absolute;left:120px;right:120px;top:236px}}
.row{{height:{ROW}px;display:flex;align-items:center;gap:32px;border-top:1px solid #e7e5e0}} .row:first-child{{border-top:0}}
.im{{width:84px;height:84px;border-radius:{rad};object-fit:cover;flex:none}}
.mono{{display:flex;align-items:center;justify-content:center;background:#ecebe7;color:#6a6a73;font-size:32px;font-weight:600}}
.who{{flex:1;min-width:0;display:flex;flex-direction:column;gap:6px}}
.nm{{font-size:34px;font-weight:600;letter-spacing:-0.01em;white-space:nowrap}}
.sl{{font-size:26px;color:#6a6a73;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}}
.bar{{width:300px;height:22px;flex:none;display:flex;align-items:center}} .bar i{{display:block;height:22px;border-radius:11px;background:{ACCENT}}}
.num{{flex:none;min-width:150px;text-align:right;font-size:40px;font-weight:700;color:{ACCENT};font-variant-numeric:tabular-nums;white-space:nowrap}}
.num small{{display:block;font-size:20px;font-weight:500;color:#9a9aa3;margin-top:2px}}
.foot{{position:absolute;left:0;right:0;bottom:56px;display:flex;align-items:center;justify-content:center;gap:12px;font-size:24px;color:#6a6a73}} .foot b{{color:#141416;font-weight:600}} .foot img{{height:34px}}
</style></head><body>
<h1>{e(title)}</h1>
<div class="sub">{e(sub)}</div>
<div class="list">{body}</div>
<div class="foot">Data by <img src="{inline(MARK_PATH)}"> <b>Crustdata</b></div>
</body></html>"""



def build(d):
    cos = [c for c in d["companies"] if c.get("pay_median_low")][:6]
    if not cos:
        sys.exit("No company lists pay in its posts, so there is nothing to draw.")
    mx = max(c["open_roles"] for c in cos)
    rows = [{"img": inline(c.get("logo")), "name": re.sub(r"^.*\((\w{2,5})\)$", r"\1", c["name"]).replace(" Inc.", ""),
             "sub": f'Typical pay {k(c["pay_median_low"])}–{k(c["pay_median_high"])}',
             "bar": f'<div class="bar"><i style="width:{c["open_roles"] / mx * 100:.0f}%"></i></div>',
             "num": f'{c["open_roles"]}<small>open roles</small>'} for c in cos]
    return page(f'Who\'s hiring {d.get("label") or d["role"][0] + "s"} in {d["city"]}', "Companies with the most open roles that list pay", rows, img_round=False)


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
    print(out if screenshot(page, out) else page)


if __name__ == "__main__":
    main()
