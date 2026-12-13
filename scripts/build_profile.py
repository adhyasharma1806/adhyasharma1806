#!/usr/bin/env python3
"""Regenerate the art on this profile README.

    python scripts/build_profile.py            # contribution heatmap (standard library only)
    python scripts/build_profile.py --all      # heatmap + portrait + info card (needs Pillow)

Every image here is a self-contained SVG committed to this repo, so nothing is
served by a third-party widget service and nothing needs a token. The heatmap
reads the public contribution calendar HTML at
https://github.com/users/<user>/contributions, which needs no auth.
"""
import datetime
import json
import pathlib
import re
import sys
import urllib.request

USER = "adhyasharma1806"
AVATAR = f"https://avatars.githubusercontent.com/u/172133730?v=4"
ROOT = pathlib.Path(__file__).resolve().parent.parent
PALETTE = ["#161b22", "#0e4429", "#006d32", "#26a641", "#39d353"]

INFO_ROWS = [
    ("Now", ["B.Tech CSE, final year (2023-2027)", "Manipal University Jaipur"]),
    ("Prev", ["Software Developer Intern @ Hatch, Gurgaon",
              "Technical Intern @ Eduxa AI, New Delhi",
              "Dev Intern @ Software Development Centre, MUJ"]),
    ("Stack", ["TypeScript  Python  C++  SQL", "React/Next.js  Angular  FastAPI",
               "PostgreSQL  SQL Server  Azure"]),
    ("Built", ["AI governance dashboard (Deloitte capstone win)",
               "GPU allocation system, inventory + fulfilment app"]),
    ("Daily", ["LeetCode in C++ - see leetcode-solutions"]),
    ("Links", ["github.com/adhyasharma1806", "linkedin.com/in/adhya-sharma-584984284"]),
]


def fetch_contributions():
    url = f"https://github.com/users/{USER}/contributions"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (profile-readme)"})
    html = urllib.request.urlopen(req, timeout=30).read().decode("utf-8", "replace")
    cells = re.findall(r'data-date="(\d{4}-\d{2}-\d{2})"[^>]*data-level="(\d)"', html)
    if not cells:
        raise SystemExit("no contribution cells parsed")
    total = re.search(r"([\d,]+)\s+contributions?\s+in\s+the\s+last\s+year", html)
    days = sorted(({"date": d, "level": int(l)} for d, l in cells), key=lambda x: x["date"])
    dates = [datetime.date.fromisoformat(d["date"]) for d in days]
    active = [dt for dt, d in zip(dates, days) if d["level"] > 0]
    streak = longest = 0
    prev = None
    for dt in active:
        streak = streak + 1 if prev and (dt - prev).days == 1 else 1
        longest = max(longest, streak)
        prev = dt
    return {
        "user": USER,
        "fetched_at": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
        "total_last_year": int(total.group(1).replace(",", "")) if total else None,
        "days": days,
        "stats": {"active_days": len(active), "longest_streak": longest},
    }


def render_heatmap(data):
    days = data["days"]
    cell, gap, left, top = 11, 3, 34, 22
    pitch = cell + gap
    first = datetime.date.fromisoformat(days[0]["date"])
    by_date = {d["date"]: d["level"] for d in days}
    weeks = (datetime.date.fromisoformat(days[-1]["date"]) - first).days // 7 + 1
    w = left + weeks * pitch + 24
    h = top + 7 * pitch + 46
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
           'font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">',
           "<style>.c{opacity:0;animation:drop .5s cubic-bezier(.2,.8,.2,1) forwards}"
           "@keyframes drop{from{opacity:0;transform:translateY(-6px)}to{opacity:1;transform:translateY(0)}}"
           ".t{fill:#8b949e}@media (prefers-reduced-motion:reduce){.c{animation:none;opacity:1}}</style>",
           f'<rect width="{w}" height="{h}" fill="#0d1117" rx="6"/>']
    last_month = None
    for col in range(weeks):
        d = first + datetime.timedelta(days=col * 7)
        if d.month != last_month and d.day <= 14:
            out.append(f'<text class="t" x="{left + col*pitch}" y="{top-8}" font-size="10">{d.strftime("%b")}</text>')
            last_month = d.month
    for row, label in ((1, "Mon"), (3, "Wed"), (5, "Fri")):
        out.append(f'<text class="t" x="0" y="{top + row*pitch + cell - 2}" font-size="10">{label}</text>')
    for i in range((datetime.date.fromisoformat(days[-1]["date"]) - first).days + 1):
        key = (first + datetime.timedelta(days=i)).isoformat()
        if key not in by_date:
            continue
        col, row = i // 7, i % 7
        delay = round(0.012 * col + 0.004 * row, 3)
        out.append(f'<rect class="c" x="{left + col*pitch}" y="{top + row*pitch}" width="{cell}" height="{cell}" '
                   f'rx="2.5" fill="{PALETTE[by_date[key]]}" style="animation-delay:{delay}s"/>')
    fy = top + 7 * pitch + 18
    out.append(f'<text class="t" x="{left}" y="{fy}" font-size="11">Less</text>')
    lx = left + 30
    for color in PALETTE:
        out.append(f'<rect x="{lx}" y="{fy-9}" width="10" height="10" rx="2" fill="{color}"/>')
        lx += 13
    out.append(f'<text class="t" x="{lx+4}" y="{fy}" font-size="11">More</text>')
    # No absolute total here: GitHub's own calendar on the same page shows the
    # live count, and this SVG is a daily snapshot taken just before the refresh
    # commit, so printing a total would always sit one behind it.
    footer = "refreshed daily by GitHub Actions"
    if data.get("stats"):
        footer = f'longest streak {data["stats"].get("longest_streak", 0)} days  ·  ' + footer
    out.append(f'<text class="t" x="{w-8}" y="{fy}" font-size="11" text-anchor="end">{footer}</text>')
    out.append("</svg>")
    (ROOT / "contrib-heatmap.svg").write_text("\n".join(out))
    print("wrote contrib-heatmap.svg")


def render_portrait():
    from PIL import Image
    import io
    grid, block, pad = 72, 4.44, 5
    w = h = round(grid * block) + pad * 2
    req = urllib.request.Request(AVATAR, headers={"User-Agent": "Mozilla/5.0 (profile-readme)"})
    im = Image.open(io.BytesIO(urllib.request.urlopen(req, timeout=30).read())).convert("RGB")
    im = im.resize((grid, grid), Image.LANCZOS).quantize(colors=48, method=Image.MEDIANCUT).convert("RGB")
    px = im.load()
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">',
           "<style>.p{opacity:0;animation:pop .28s steps(2,end) forwards}"
           "@keyframes pop{from{opacity:0}to{opacity:1}}"
           "@media (prefers-reduced-motion:reduce){.p{animation:none;opacity:1}}</style>",
           f'<rect width="{w}" height="{h}" rx="8" fill="#0d1117"/>']
    for y in range(grid):
        for x in range(grid):
            r, g, b = px[x, y]
            delay = round(0.0035 * (x + y) + 0.05, 3)
            out.append(f'<rect class="p" x="{pad + x*block}" y="{pad + y*block}" width="{block}" height="{block}" '
                       f'fill="#{r:02x}{g:02x}{b:02x}" style="animation-delay:{delay}s"/>')
    out.append(f'<rect x="0.5" y="0.5" width="{w-1}" height="{h-1}" rx="8" fill="none" stroke="#30363d"/>')
    out.append("</svg>")
    (ROOT / "portrait.svg").write_text("\n".join(out))
    print("wrote portrait.svg")


def render_info_card():
    w, h, lh, top = 466, 330, 16.5, 68
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
           'font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">',
           "<style>.l{opacity:0;animation:in .45s ease forwards}"
           "@keyframes in{from{opacity:0;transform:translateX(-8px)}to{opacity:1;transform:translateX(0)}}"
           ".k{fill:#39d353;font-size:12px;font-weight:600}.v{fill:#c9d1d9;font-size:12px}"
           ".d{fill:#8b949e;font-size:12px}"
           "@media (prefers-reduced-motion:reduce){.l{animation:none;opacity:1}}</style>",
           f'<rect width="{w}" height="{h}" rx="8" fill="#0d1117"/>',
           f'<rect x="0.5" y="0.5" width="{w-1}" height="{h-1}" rx="8" fill="none" stroke="#30363d"/>',
           f'<rect x="0" y="0" width="{w}" height="30" rx="8" fill="#161b22"/>',
           f'<rect x="0" y="22" width="{w}" height="8" fill="#161b22"/>',
           '<circle cx="18" cy="15" r="5" fill="#ff5f56"/><circle cx="34" cy="15" r="5" fill="#ffbd2e"/>'
           '<circle cx="50" cy="15" r="5" fill="#27c93f"/>',
           f'<text x="{w//2}" y="19" font-size="11" fill="#8b949e" text-anchor="middle">adhyasharma1806@github: ~</text>',
           '<text class="l k" x="20" y="52" font-size="13" style="animation-delay:.05s">adhyasharma1806</text>',
           '<text class="l d" x="158" y="52" style="animation-delay:.05s">i like coding ideas :)</text>',
           f'<line class="l" x1="20" y1="60" x2="{w-20}" y2="60" stroke="#30363d" style="animation-delay:.1s"/>']
    y = top
    for i, (key, lines) in enumerate(INFO_ROWS, start=1):
        out.append(f'<text class="l k" x="20" y="{y}" style="animation-delay:{0.12 + 0.09*i:.2f}s">{key}</text>')
        for j, line in enumerate(lines):
            out.append(f'<text class="l v" x="78" y="{y + j*lh}" '
                       f'style="animation-delay:{0.16 + 0.09*i + 0.03*j:.2f}s">{line}</text>')
        y += lh * len(lines) + 6
    out.append("</svg>")
    (ROOT / "info-card.svg").write_text("\n".join(out))
    print("wrote info-card.svg")


if __name__ == "__main__":
    data = fetch_contributions()
    render_heatmap(data)
    (ROOT / "data").mkdir(exist_ok=True)
    (ROOT / "data" / "contributions.json").write_text(json.dumps(data, indent=1))
    print(f'{len(data["days"])} days, total={data["total_last_year"]}, stats={data["stats"]}')
    if "--all" in sys.argv:
        render_portrait()
        render_info_card()
