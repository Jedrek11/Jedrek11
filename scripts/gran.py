"""Grań kontrybucji – zamienia kontrybucje z GitHuba w nocną grań Tatr.

Każdy szczyt to jeden tydzień z ostatniego roku: im więcej kontrybucji,
tym wyższy szczyt. Po grani idzie turysta z czołówką i oświetla
przebytą drogę, a na najwyższym szczycie stoi flaga.

Użycie:  GITHUB_TOKEN=... python gran.py LOGIN plik_wyjsciowy.svg
"""

import json
import math
import os
import random
import sys
import urllib.request
from datetime import date

W, H = 880, 300
BASE = 245          # linia podnóża gór
MAX_H = 150         # wysokość najwyższego szczytu
MARGIN = 24
MONTHS = ["sty", "lut", "mar", "kwi", "maj", "cze",
          "lip", "sie", "wrz", "paź", "lis", "gru"]


def fetch_weeks(login, token):
    query = """query($login:String!){user(login:$login){contributionsCollection{
      contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}}}}"""
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query, "variables": {"login": login}}).encode(),
        headers={"Authorization": f"bearer {token}", "User-Agent": "gran-kontrybucji"},
    )
    with urllib.request.urlopen(req) as r:
        cal = json.load(r)["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    weeks = [(date.fromisoformat(w["contributionDays"][0]["date"]),
              sum(d["contributionCount"] for d in w["contributionDays"]))
             for w in cal["weeks"]]
    return cal["totalContributions"], weeks


def plural(n):
    if n == 1:
        return "kontrybucja"
    if n % 10 in (2, 3, 4) and n % 100 not in (12, 13, 14):
        return "kontrybucje"
    return "kontrybucji"


def f(v):
    return f"{v:.1f}"


def pts(points):
    return " ".join(f"{f(x)},{f(y)}" for x, y in points)


def build_svg(login, total, weeks):
    rnd = random.Random(login)
    counts = [c for _, c in weeks]
    top = max(counts) or 1
    n = len(weeks)
    step = (W - 2 * MARGIN) / n

    # --- szczyty i przełęcze -------------------------------------------
    peaks = []
    for i, c in enumerate(counts):
        h = 26 + (MAX_H - 26) * math.sqrt(c / top) + rnd.uniform(-4, 4)
        peaks.append((MARGIN + step * (i + 0.5), BASE - max(h, 10)))

    ridge = [(MARGIN - 14, BASE)]
    for i, p in enumerate(peaks):
        ridge.append(p)
        if i + 1 < n:
            q = peaks[i + 1]
            dip = 7 + rnd.uniform(0, 7) + 0.12 * abs(p[1] - q[1])
            ridge.append(((p[0] + q[0]) / 2 + rnd.uniform(-2, 2),
                          min(max(p[1], q[1]) + dip, BASE - 4)))
    ridge.append((W - MARGIN + 14, BASE))
    ridge_d = "M" + " L".join(f"{f(x)},{f(y)}" for x, y in ridge)

    # --- daleka grań (tło) ---------------------------------------------
    far = [(0, BASE)]
    x = 0.0
    while x <= W:
        y = BASE - 48 - 20 * math.sin(x / 63) - 12 * math.sin(x / 23 + 1.3) - rnd.uniform(0, 8)
        far.append((x, y))
        x += 11
    far += [(W, BASE), (0, BASE)]

    # --- śnieg na wysokich szczytach -----------------------------------
    snow = []
    for k in range(1, len(ridge) - 1):
        px, py = ridge[k]
        if (k % 2 == 1) and BASE - py > MAX_H * 0.55:
            (lx, ly), (rx, ry) = ridge[k - 1], ridge[k + 1]
            t = 0.33 + rnd.uniform(0, 0.1)
            a = (px + (lx - px) * t, py + (ly - py) * t)
            b = (px + (rx - px) * t, py + (ry - py) * t)
            m1 = (b[0] + (a[0] - b[0]) / 3, b[1] + (a[1] - b[1]) / 3 + 4)
            m2 = (b[0] + 2 * (a[0] - b[0]) / 3, b[1] + 2 * (a[1] - b[1]) / 3 - 2)
            snow.append(f'<polygon points="{pts([(px, py), b, m1, m2, a])}" fill="#e8eefc" opacity=".92"/>')

    # --- flaga na najwyższym szczycie ----------------------------------
    hi = counts.index(top)
    fx, fy = peaks[hi]
    hi_day = weeks[hi][0]
    flag = (f'<g transform="translate({f(fx)},{f(fy)})">'
            f'<line x1="0" y1="0" x2="0" y2="-24" stroke="#cbd5e1" stroke-width="1.4"/>'
            f'<g class="wave"><rect x="0" y="-24" width="15" height="5" fill="#ffffff"/>'
            f'<rect x="0" y="-19" width="15" height="5" fill="#dc143c"/></g>'
            f'<text x="0" y="-30" text-anchor="middle" class="peak">{top}</text></g>')

    # --- gwiazdy -------------------------------------------------------
    stars = []
    for _ in range(80):
        sx, sy = rnd.uniform(0, W), rnd.uniform(6, 200)
        r = rnd.choice([0.6, 0.8, 1, 1.2, 1.5])
        stars.append(f'<circle cx="{f(sx)}" cy="{f(sy)}" r="{r}" fill="#fff" class="tw" '
                     f'style="animation-delay:{rnd.uniform(0, 4):.2f}s;animation-duration:{rnd.uniform(2.5, 5):.2f}s"/>')

    # --- las u podnóża -------------------------------------------------
    trees = []
    x = -4.0
    while x < W + 4:
        th = rnd.uniform(6, 12)
        tw = th * 0.45
        trees.append(f'<polygon points="{pts([(x - tw, BASE + 2), (x, BASE + 2 - th), (x + tw, BASE + 2)])}"/>')
        x += rnd.uniform(5, 9)

    # --- miesiące ------------------------------------------------------
    labels = []
    last = None
    for i, (d, _) in enumerate(weeks):
        if d.month != last and i > 0:
            labels.append(f'<text x="{f(MARGIN + step * i)}" y="{BASE + 26}" class="m">{MONTHS[d.month - 1]}</text>')
        last = d.month

    dur = 26
    subtitle = (f"{total} {plural(total)} w ostatnim roku · każdy szczyt to tydzień · "
                f"najwyższy: {top} (tydzień od {hi_day.day} {MONTHS[hi_day.month - 1]})")

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="Grań kontrybucji {login}">
<title>Grań kontrybucji – {login}</title>
<defs>
  <linearGradient id="sky" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0" stop-color="#070b1f"/><stop offset=".7" stop-color="#16244a"/><stop offset="1" stop-color="#2a3f6e"/>
  </linearGradient>
  <linearGradient id="rock" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0" stop-color="#4a5d86"/><stop offset="1" stop-color="#1a2440"/>
  </linearGradient>
  <radialGradient id="moonGlow"><stop offset="0" stop-color="#fff6c8" stop-opacity=".55"/><stop offset="1" stop-color="#fff6c8" stop-opacity="0"/></radialGradient>
  <filter id="glow" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="2.2" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
  <clipPath id="card"><rect width="{W}" height="{H}" rx="14"/></clipPath>
</defs>
<style>
  text {{ font-family: "Segoe UI", Helvetica, Arial, sans-serif; }}
  .t {{ fill: #e2e8f0; font-size: 15px; font-weight: 700; letter-spacing: 3px; }}
  .s {{ fill: #8fa3c8; font-size: 11.5px; }}
  .m {{ fill: #5d6f94; font-size: 10px; }}
  .peak {{ fill: #ffd166; font-size: 11px; font-weight: 700; }}
  .tw {{ animation: tw 4s ease-in-out infinite; }}
  @keyframes tw {{ 0%,100% {{ opacity: .9 }} 50% {{ opacity: .15 }} }}
  .wave {{ animation: wave 1.6s ease-in-out infinite; transform-origin: 0 -19px; }}
  @keyframes wave {{ 0%,100% {{ transform: skewY(0deg) }} 50% {{ transform: skewY(-8deg) }} }}
  .shoot {{ animation: shoot 11s linear infinite; opacity: 0; }}
  @keyframes shoot {{ 0%,88% {{ opacity: 0; transform: translate(0,0) }} 90% {{ opacity: 1 }} 96% {{ opacity: 0; transform: translate(-170px,70px) }} 100% {{ opacity: 0 }} }}
</style>
<g clip-path="url(#card)">
  <rect width="{W}" height="{H}" fill="url(#sky)"/>
  {"".join(stars)}
  <line class="shoot" x1="640" y1="40" x2="660" y2="32" stroke="#fff" stroke-width="1.5" stroke-linecap="round"/>
  <circle cx="800" cy="62" r="46" fill="url(#moonGlow)"/>
  <circle cx="800" cy="62" r="17" fill="#fdf6d3"/>
  <polygon points="{pts(far)}" fill="#1c2a4d" opacity=".7"/>
  <polygon points="{pts(ridge + [(W - MARGIN + 14, BASE), (MARGIN - 14, BASE)])}" fill="url(#rock)"/>
  <path d="{ridge_d}" fill="none" stroke="#7d93c2" stroke-width="1" opacity=".6"/>
  {"".join(snow)}
  <path d="{ridge_d}" fill="none" stroke="#ffd166" stroke-width="2.2" stroke-linejoin="round" pathLength="1" stroke-dasharray="1" stroke-dashoffset="1" filter="url(#glow)">
    <animate attributeName="stroke-dashoffset" values="1;0;0" keyTimes="0;.9;1" dur="{dur}s" repeatCount="indefinite"/>
    <animate attributeName="opacity" values="1;1;0" keyTimes="0;.94;1" dur="{dur}s" repeatCount="indefinite"/>
  </path>
  {flag}
  <rect y="{BASE}" width="{W}" height="{H - BASE}" fill="#0b1226"/>
  <g fill="#0b1226">{"".join(trees)}</g>
  {"".join(labels)}
  <g>
    <animateMotion path="{ridge_d}" keyPoints="0;1;1" keyTimes="0;.9;1" calcMode="linear" dur="{dur}s" repeatCount="indefinite"/>
    <animate attributeName="opacity" values="0;1;1;0" keyTimes="0;.02;.94;1" dur="{dur}s" repeatCount="indefinite"/>
    <polygon points="2,-13 30,-21 30,-3" fill="#ffd166" opacity=".35"/>
    <rect x="-5" y="-12" width="4" height="7" rx="1.2" fill="#e76f51"/>
    <line x1="0" y1="-11" x2="0" y2="-4" stroke="#f1f5f9" stroke-width="2.4" stroke-linecap="round"/>
    <line x1="0" y1="-4" x2="-2.5" y2="0" stroke="#f1f5f9" stroke-width="1.8" stroke-linecap="round"/>
    <line x1="0" y1="-4" x2="2.5" y2="0" stroke="#f1f5f9" stroke-width="1.8" stroke-linecap="round"/>
    <line x1="1" y1="-9" x2="4.5" y2="0" stroke="#a3b1cc" stroke-width="1"/>
    <circle cx="0" cy="-14" r="2.6" fill="#f1f5f9"/>
    <circle cx="2.2" cy="-14.6" r="1" fill="#ffd166" filter="url(#glow)"/>
  </g>
  <text x="24" y="36" class="t">GRAŃ KONTRYBUCJI</text>
  <text x="24" y="56" class="s">{subtitle}</text>
</g>
</svg>
'''


def main():
    login, out = sys.argv[1], sys.argv[2]
    total, weeks = fetch_weeks(login, os.environ["GITHUB_TOKEN"])
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    with open(out, "w", encoding="utf-8") as fh:
        fh.write(build_svg(login, total, weeks))
    print(f"{out}: {total} kontrybucji, {len(weeks)} tygodni")


if __name__ == "__main__":
    main()
