#!/usr/bin/env python3
"""Render a warm-intros result (the JSON warm-intros.js returns) as a PNG network graph.

    python3 render.py result.json out.png [--public] [--pick "Leader A,Leader B"]

Your teammates on the left, the account's leaders on the right, one curved line per best path, labelled with the
shared company's logo, name and how long they overlapped. At most 5 paths, each teammate once. --pick chooses which
leaders to feature (for example the ones you confirmed); otherwise the script's `shown` order is used.
--public shows private people as first name + surname initial (leaders marked public_figure, teammates marked mate_public keep
full names). A path may carry span_label, the overlap as the sources state it, which replaces the computed months.
Drawn as HTML and photographed by headless Chrome at 2x.
"""
import base64
import html
import json
import re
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
ACCENT = "#5547E2"
MARK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "crustdata-mark.svg")
PUBLIC = False   # --public: shared examples show private people as first name + surname initial, and only real photos
_cache = {}


def esc(s):
    return html.escape(str(s or ""))


def inline(src):
    """Every image goes into the page as a data URI, so the HTML stands alone and the PNG never misses a logo or face."""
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


def short_name(name):
    """First name and surname initial ("Hamid R.")."""
    parts = (name or "").replace(",", " ").split()
    if len(parts) < 2:
        return name or ""
    last = parts[-1].rstrip(".")
    return f"{parts[0]} {last[0].upper()}." if last else parts[0]


BASE_CSS = """*{margin:0;box-sizing:border-box} body{width:%dpx;height:%dpx;background:#fbfaf8;font-family:Inter,-apple-system,"Segoe UI",system-ui,sans-serif;color:#141416;position:relative;overflow:hidden}
h1{position:absolute;left:0;right:0;text-align:center;font-family:Newsreader,Georgia,"Times New Roman",serif;font-weight:400;letter-spacing:-0.02em}
.sub{position:absolute;left:0;right:0;text-align:center;font-size:28px;color:#6a6a73}
.foot{position:absolute;left:0;right:0;bottom:48px;display:flex;align-items:center;justify-content:center;gap:12px;font-size:24px;color:#6a6a73}
.foot b{color:#141416;font-weight:600} .foot img{height:34px}
.more{position:absolute;left:0;right:0;text-align:center;font-size:24px;color:#9a9aa3}"""
FONTS = '<link href="https://fonts.googleapis.com/css2?family=Newsreader:opsz@6..72&family=Inter:wght@400;500;600&display=swap" rel="stylesheet">'
SUFFIX = re.compile(r"\s+(Technologies|Technology|Inc\.?|LLC|Ltd\.?|Limited|Corporation|Corp\.?|Group|Holdings)$", re.I)


def co(name):
    """Short company name for a label: "Palantir Technologies" -> "Palantir"."""
    n = (name or "").strip()
    for _ in range(2):
        n = SUFFIX.sub("", n)
    return n


def span(c):
    """'6 months · 2024' or '22 months · 2016–18'."""
    mo = c["months"]
    dur = f"{mo // 12} years" if mo >= 24 and mo % 12 == 0 else f"{mo} months"
    a = (c.get("from") or "")[:4]
    b = (c.get("to") or "")[:4]
    if b == "now":
        b = "now"
    yrs = a if (not b or b == a) else (f"{a}–{b[2:]}" if b != "now" and b[:2] == a[:2] else f"{a}–{b}")
    return f"{dur} · {yrs}" if a else dur


def foot():
    return f'<div class="foot">Data by <img src="{inline(MARK)}"> <b>Crustdata</b></div>'


def pick_paths(d, pick):
    paths = d.get("paths") or []
    if pick:
        by = {p["leader"]: p for p in paths}
        chosen = [by[n] for n in pick if n in by]
    else:
        shown = d.get("shown") or []
        by = {p["leader"]: p for p in paths}
        chosen = [by[n] for n in shown if n in by] or paths
    out, used = [], set()
    for p in chosen:                         # each teammate once, at most 5
        if p["best"]["mate"] in used:
            continue
        if PUBLIC and not (p.get("leader_face") and p["best"].get("mate_face") and p["best"].get("via_logo")):
            continue                         # a shared example never shows a letter placeholder
        used.add(p["best"]["mate"])
        out.append(p)
        if len(out) == 5:
            break
    return out


def build(d, pick=None):
    acc, team = d.get("account") or {}, d.get("team") or {}
    rows = pick_paths(d, pick)
    n = len(rows)
    top, bottom = 300, 735                    # centre band for the nodes
    step = min((bottom - top) / max(n - 1, 1), 230)       # few paths sit close together, centred
    first = (top + bottom) / 2 - step * (n - 1) / 2
    lys = [first + i * step for i in range(n)]
    spread = 1.18                             # leaders fan out a little wider than teammates: the lines curve
    mid = (top + bottom) / 2
    rys = [mid + (y - mid) * spread for y in lys]
    LX, RX = 100, 1010                        # left face x, right face x
    X0, X1 = 560, 990                         # where the curves start and end
    nodes, paths_svg, labels = [], [], []
    for i, p in enumerate(rows):
        c = p["best"]
        mate = short_name(c["mate"]) if PUBLIC and not c.get("mate_public") else c["mate"]
        leader = p["leader"] if (not PUBLIC or p.get("public_figure")) else short_name(p["leader"])
        ly, ry = lys[i], rys[i]
        nodes.append(f'<div class="node l" style="left:{LX}px;top:{ly - 46}px"><img class="face" src="{inline(c.get("mate_face"))}">'
                     f'<div><b>{esc(mate)}</b><span>{esc(c.get("mate_title") or "")}</span></div></div>')
        nodes.append(f'<div class="node r" style="left:{RX}px;top:{ry - 46}px"><img class="face" src="{inline(p.get("leader_face"))}">'
                     f'<div><b>{esc(leader)}</b><span>{esc(p.get("leader_title") or "")}</span></div></div>')
        cx = (X0 + X1) / 2
        paths_svg.append(f'<path d="M{X0} {ly} C {cx} {ly}, {cx} {ry}, {X1} {ry}" fill="none" stroke="{ACCENT}" stroke-width="3.5" stroke-opacity=".8"/>'
                         f'<circle cx="{X0}" cy="{ly}" r="6" fill="{ACCENT}"/><circle cx="{X1}" cy="{ry}" r="6" fill="{ACCENT}"/>')
        my = (ly + ry) / 2
        labels.append(f'<div class="lab" style="left:{cx - 150}px;top:{my - 84}px"><img src="{inline(c.get("via_logo"))}">'
                      f'<div><b>{esc(co(c["via"]))}</b><span>{esc(c.get("span_label") or span(c))}</span></div></div>')
    more = (d.get("leaders_with_a_path") or n) - n
    title = f'Warm intros into <img src="{inline(acc.get("logo"))}"> {esc(acc.get("name") or "")}'
    sub = f'{esc(co(team.get("name")) or "Your team")}’s team → {esc(acc.get("name") or "")}’s leaders'
    css = BASE_CSS % (W, H) + f"""
h1{{top:54px;font-size:66px;display:flex;justify-content:center;align-items:center;gap:16px}} h1 img{{width:60px;height:60px;border-radius:14px}}
.sub{{top:150px}}
.node{{position:absolute;height:92px;display:flex;align-items:center;gap:20px}}
.node.l{{width:{X0 - LX - 24}px}} .node.r{{width:{W - 70 - RX}px}}
.face{{width:92px;height:92px;border-radius:50%;object-fit:cover;flex:none}}
.node b{{display:block;font-size:30px;font-weight:600;letter-spacing:-.01em;white-space:nowrap}}
.node span{{display:block;font-size:22px;color:#6a6a73;margin-top:5px;line-height:1.25}}
.lab{{position:absolute;width:300px;height:64px;display:flex;align-items:center;justify-content:center;gap:12px}}
.lab img{{width:44px;height:44px;border-radius:11px;object-fit:cover;flex:none;box-shadow:0 0 0 1px rgba(0,0,0,.07)}}
.lab b{{display:block;font-size:26px;font-weight:600}} .lab span{{display:block;font-size:22px;color:#6a6a73;margin-top:2px;white-space:nowrap}}
svg.lines{{position:absolute;left:0;top:0}}"""
    return f"""<!doctype html><html><head><meta charset="utf-8">{FONTS}<style>{css}</style></head><body>
<h1>{title}</h1>
<div class="sub">{sub}</div>
<svg class="lines" width="{W}" height="{H}" viewBox="0 0 {W} {H}">{''.join(paths_svg)}</svg>
{''.join(labels)}
{''.join(nodes)}
{f'<div class="more" style="top:{bottom + 96}px">+{more} more {esc(acc.get("name") or "")} leaders with a warm path</div>' if more > 0 else ''}
{foot()}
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
    global PUBLIC
    argv = sys.argv[1:]
    pick = None
    if "--pick" in argv:
        i = argv.index("--pick")
        pick = [s.strip() for s in argv[i + 1].split(",") if s.strip()]
        del argv[i:i + 2]
    PUBLIC = "--public" in argv
    args = [a for a in argv if a != "--public"]
    src, out = args[0], args[1]
    d = json.load(open(src))
    page = os.path.abspath(os.path.splitext(out)[0] + ".html")
    with open(page, "w") as f:
        f.write(build(d, pick))
    if screenshot(page, out):
        print(out)
    else:
        # No browser here: the HTML is the chart, with every image inlined. Open it or attach it instead.
        print(page)


if __name__ == "__main__":
    main()
