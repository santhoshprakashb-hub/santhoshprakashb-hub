#!/usr/bin/env python3
"""
Santhosh B — GitHub profile cards · "Aurora Terminal" edition.

Every card is a standalone animated SVG (CSS keyframes + SMIL, fonts embedded
as subset WOFF data URIs) so it plays inside GitHub's <img> sandbox.

  python profile/render.py          # render every card into profile/cards/
  STATIC=1 python profile/render.py # final frame only (for previews)

With GITHUB_TOKEN set (the Action does this) it pulls live contribution,
repository, language and streak data. The portrait comes from profile/portrait.jpg.
"""
import base64, io, json, math, os, random, re, urllib.request, datetime as dt
from pathlib import Path

from fontTools import subset as ftsubset
from fontTools.ttLib import TTFont
from PIL import Image, ImageOps

USER = "santhoshprakashb-hub"
NAME = "Santhosh B"
ROOT = Path(__file__).resolve().parent
OUT = ROOT / "cards"
FONTS = ROOT / "fonts"
STATIC = os.environ.get("STATIC") == "1"
OUT.mkdir(exist_ok=True)
ICONS = json.loads((ROOT / "icons.json").read_text())

# ─────────── palette: midnight ink + aurora (cyan · violet · rose · mint · amber) ───────────
BG, BG2, PANEL, LINE = "#060912", "#0B1120", "#101829", "#1C2740"
TEXT, MUTE, DIM, INK = "#E9EEF8", "#94A3BE", "#56637E", "#050811"
CYAN, VIOLET, ROSE, MINT, AMBER = "#22D3EE", "#8B5CF6", "#F472B6", "#34D399", "#FBBF24"
ACCENTS = [CYAN, VIOLET, ROSE, MINT, AMBER]
HEAT = ["#141C2E", "#164E63", "#0E7490", "#22D3EE", "#8B5CF6", "#F472B6"]

FONT_FILES = {
    "g5": ("Grot", "space-grotesk-latin-500-normal.woff", 500, "normal"),
    "g7": ("Grot", "space-grotesk-latin-700-normal.woff", 700, "normal"),
    "mo": ("JBM", "jetbrains-mono-latin-400-normal.woff", 400, "normal"),
    "mb": ("JBM", "jetbrains-mono-latin-700-normal.woff", 700, "normal"),
    "se": ("Serif", "instrument-serif-latin-400-italic.woff", 400, "italic"),
}
_tt, _faces = {}, {}


def tw(key, s, size, ls=0.0):
    if key not in _tt:
        _tt[key] = TTFont(FONTS / FONT_FILES[key][1])
    f = _tt[key]
    cmap, hmtx, upm = f.getBestCmap(), f["hmtx"], f["head"].unitsPerEm
    return sum(hmtx[cmap.get(ord(c), cmap.get(32))][0] for c in s) / upm * size + ls * max(0, len(s) - 1)


def face(key, chars):
    fam, fn, wt, st = FONT_FILES[key]
    chars = "".join(sorted(set(chars + " 0123456789")))
    if (key, chars) not in _faces:
        f = TTFont(FONTS / fn)
        o = ftsubset.Options()
        o.flavor, o.layout_features, o.name_IDs, o.notdef_outline = "woff", ["kern", "liga"], [], True
        s = ftsubset.Subsetter(o)
        s.populate(text=chars)
        s.subset(f)
        b = io.BytesIO()
        f.flavor = "woff"
        f.save(b)
        _faces[(key, chars)] = (f"@font-face{{font-family:'{fam}';font-weight:{wt};font-style:{st};"
                                f"src:url(data:font/woff;base64,{base64.b64encode(b.getvalue()).decode()}) format('woff')}}")
    return _faces[(key, chars)]


def esc(s):
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


BASE_CSS = """
.g{font-family:'Grot',system-ui,sans-serif}.m{font-family:'JBM',ui-monospace,monospace}.s{font-family:'Serif',Georgia,serif;font-style:italic}
.rise{animation:rise 1s cubic-bezier(.16,1,.3,1) both}@keyframes rise{from{opacity:0;transform:translateY(18px)}}
.fade{animation:fade 1.2s ease both}@keyframes fade{from{opacity:0}}
.pop{transform-box:fill-box;transform-origin:center;animation:pop .8s cubic-bezier(.34,1.56,.64,1) both}@keyframes pop{from{opacity:0;transform:scale(.2)}}
.blink{animation:blink 1s steps(1) infinite}@keyframes blink{50%{opacity:0}}
.breathe{animation:breathe 2.6s ease-in-out infinite}@keyframes breathe{50%{opacity:.3}}
.grow{transform-box:fill-box;transform-origin:left;animation:grow 1.6s cubic-bezier(.16,1,.3,1) both}@keyframes grow{from{transform:scaleX(0)}}
.bob{animation:bob 5s ease-in-out infinite}@keyframes bob{50%{transform:translateY(-6px)}}
.drift{animation:drift linear infinite}@keyframes drift{from{transform:translateY(0);opacity:0}15%{opacity:var(--o,.8)}85%{opacity:var(--o,.8)}to{transform:translateY(var(--dy,-300px));opacity:0}}
.odo{animation:odo 14s cubic-bezier(.16,1,.3,1) infinite}@keyframes odo{0%{transform:translateY(0)}28%,100%{transform:translateY(var(--t))}}
.draw{animation:draw 2.4s cubic-bezier(.65,0,.35,1) both}@keyframes draw{from{stroke-dashoffset:var(--len)}to{stroke-dashoffset:0}}
"""
REDUCED = "@media (prefers-reduced-motion:reduce){*{animation:none!important}}"


def doc(name, w, h, body, css="", fonts=("g7", "mo")):
    text = "".join(re.findall(r">([^<>]+)<", body)).replace("&amp;", "&").replace("&lt;", "<").replace("&gt;", ">")
    style = "".join(face(k, text) for k in fonts) + BASE_CSS + css + REDUCED + ("*{animation:none!important}" if STATIC else "")
    if STATIC:
        body = re.sub(r"<(animate|animateTransform|animateMotion|set)\b[^>]*/>", "", body)
        body = re.sub(r"<(animate|animateTransform|animateMotion)\b[^>]*>.*?</\1>", "", body, flags=re.S)
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{w}" height="{h}" '
           f'viewBox="0 0 {w} {h}" fill="none"><style>{style}</style>{body}</svg>')
    (OUT / name).write_text(svg, encoding="utf-8")
    print(f"  {name:<28} {len(svg) / 1024:7.1f} KB")


def shade(hx, f):
    hx = hx.lstrip("#")
    c = [int(hx[i:i + 2], 16) for i in (0, 2, 4)]
    c = [min(255, int(v * f)) if f <= 1 else int(v + (255 - v) * (f - 1)) for v in c]
    return "#" + "".join(f"{v:02X}" for v in c)


def _lum(hx):
    hx = hx.lstrip("#")
    r, g, b = (int(hx[i:i + 2], 16) / 255 for i in (0, 2, 4))
    return .2126 * r + .7152 * g + .0722 * b


def icon(slug, x, y, size, color=None):
    ic = ICONS[slug]
    col = color or "#" + ic["hex"]
    if color is None and _lum(col) < 0.2:
        col = TEXT
    return f'<g transform="translate({x:.1f} {y:.1f}) scale({size / 24:.4f})"><path d="{ic["d"]}" fill="{col}"/></g>'


def frame(w, h, title=None, sub=None, seed=1, rx=22, blobs=True):
    """shared card chrome: ink panel, dot grid, drifting aurora blobs and a rotating gradient border"""
    rnd = random.Random(seed)
    s = (f'<defs><clipPath id="cardclip"><rect width="{w}" height="{h}" rx="{rx}"/></clipPath>'
         f'<pattern id="dots" width="22" height="22" patternUnits="userSpaceOnUse"><circle cx="1" cy="1" r="1" fill="#fff" opacity=".055"/></pattern>'
         f'<linearGradient id="bd" gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="{w}" y2="{h}">'
         f'<stop offset="0" stop-color="{CYAN}"/><stop offset=".35" stop-color="{VIOLET}" stop-opacity=".25"/>'
         f'<stop offset=".65" stop-color="{ROSE}" stop-opacity=".15"/><stop offset="1" stop-color="{CYAN}" stop-opacity=".9"/>'
         f'<animateTransform attributeName="gradientTransform" type="rotate" values="0 {w / 2} {h / 2};360 {w / 2} {h / 2}" dur="10s" repeatCount="indefinite"/></linearGradient>')
    for k, col in enumerate([CYAN, VIOLET, ROSE]):
        s += (f'<radialGradient id="blob{k}"><stop offset="0" stop-color="{col}" stop-opacity=".22"/>'
              f'<stop offset="1" stop-color="{col}" stop-opacity="0"/></radialGradient>')
    s += '</defs>'
    s += f'<g clip-path="url(#cardclip)"><rect width="{w}" height="{h}" fill="{BG}"/><rect width="{w}" height="{h}" fill="url(#dots)"/>'
    if blobs:
        for k in range(3):
            cx, cy, r = rnd.uniform(.1, .9) * w, rnd.uniform(.1, .9) * h, rnd.uniform(.28, .45) * max(w, h)
            mx, my = rnd.uniform(-.18, .18) * w, rnd.uniform(-.3, .3) * h
            s += (f'<circle cx="{cx:.0f}" cy="{cy:.0f}" r="{r:.0f}" fill="url(#blob{k})">'
                  f'<animateTransform attributeName="transform" type="translate" values="0 0;{mx:.0f} {my:.0f};0 0" dur="{18 + k * 5}s" repeatCount="indefinite"/></circle>')
    s += '</g>'
    s += f'<rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="{rx - 1}" stroke="url(#bd)" stroke-width="1.6"/>'
    if title:
        s += (f'<g class="fade"><rect x="32" y="34" width="8" height="8" rx="2" fill="{CYAN}" class="breathe"/>'
              f'<text x="50" y="43" class="m" font-size="12" letter-spacing="2.4" fill="{CYAN}">{esc(title.upper())}</text></g>')
    if sub:
        s += f'<text x="{w - 32}" y="43" text-anchor="end" class="m fade" font-size="11.5" letter-spacing="1.4" fill="{DIM}">{esc(sub)}</text>'
    return s


def particles(w, h, n, seed, y0=None, cols=(CYAN, VIOLET, ROSE, TEXT)):
    rnd = random.Random(seed)
    out = ""
    for _ in range(n):
        x, y = rnd.uniform(0, w), rnd.uniform(h * .35 if y0 is None else y0, h)
        r = rnd.choice([1, 1, 1.4, 2])
        out += (f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{r}" fill="{rnd.choice(cols)}" class="drift" '
                f'style="--dy:-{rnd.uniform(120, 360):.0f}px;--o:{rnd.uniform(.35, .9):.2f};animation-duration:{rnd.uniform(7, 16):.1f}s;animation-delay:-{rnd.uniform(0, 16):.1f}s"/>')
    return out


def odometer(x, y, value, size, key="g7", fill=TEXT, anchor="start", delay=0.0, uid="o"):
    """rolling-digit counter; returns (svg, width)"""
    value = str(value)
    dw = tw(key, "0", size)
    widths = [dw if c.isdigit() else tw(key, c, size) for c in value]
    total = sum(widths)
    x0 = x - total if anchor == "end" else x - total / 2 if anchor == "middle" else x
    lh = size * 1.15
    out, cx = "", x0
    for i, (c, cw) in enumerate(zip(value, widths)):
        if c.isdigit():
            d = int(c)
            seq = list(range(10)) + list(range(d + 1))
            col = "".join(f'<text x="{cx + cw / 2:.1f}" y="{y + j * lh:.1f}" text-anchor="middle" class="{"g" if key[0] == "g" else "m"}" '
                          f'font-weight="{FONT_FILES[key][2]}" font-size="{size}" fill="{fill}">{n}</text>' for j, n in enumerate(seq))
            out += (f'<clipPath id="{uid}{i}"><rect x="{cx - 2:.1f}" y="{y - size * .86:.1f}" width="{cw + 4:.1f}" height="{lh * .98:.1f}"/></clipPath>'
                    f'<g clip-path="url(#{uid}{i})"><g class="odo" style="--t:-{(len(seq) - 1) * lh:.1f}px;animation-delay:{delay + i * .09:.2f}s">{col}</g></g>')
        else:
            out += (f'<text x="{cx:.1f}" y="{y:.1f}" class="{"g" if key[0] == "g" else "m"}" font-weight="{FONT_FILES[key][2]}" '
                    f'font-size="{size}" fill="{fill}">{esc(c)}</text>')
        cx += cw
    if STATIC:
        out = (f'<text x="{x0:.1f}" y="{y:.1f}" class="{"g" if key[0] == "g" else "m"}" font-weight="{FONT_FILES[key][2]}" '
               f'font-size="{size}" fill="{fill}">{esc(value)}</text>')
    return out, total


def typer(x, y, lines, size, key, fill, period, uid, cursor=CYAN, cursor_h=None):
    """cycles through lines with a typewriter + cursor; returns (svg, css)"""
    n = len(lines)
    per = 100 / n
    svg, css = "", ""
    ch = cursor_h or size * 1.15
    for k, r in enumerate(lines):
        wpx = tw(key, r, size) + 4
        a0, a1 = k * per, (k + 1) * per
        t_in, t_out = a0 + per * .4, a0 + per * .96
        svg += (f'<g class="{uid}{k}"><clipPath id="{uid}c{k}"><rect class="{uid}w{k}" x="{x}" y="{y - size}" width="{wpx:.0f}" height="{size * 1.5:.0f}"/></clipPath>'
                f'<text x="{x}" y="{y}" class="{"m" if key[0] == "m" else "g"}" font-weight="{FONT_FILES[key][2]}" font-size="{size}" fill="{fill}" clip-path="url(#{uid}c{k})">{esc(r)}</text>'
                f'<rect class="{uid}u{k}" x="{x + 1}" y="{y - size * .9:.1f}" width="{size * .5:.1f}" height="{ch:.1f}" rx="1.5" fill="{cursor}"/></g>')
        steps_w = "".join(f"{a0 + (t_in - a0) * j / len(r):.2f}%{{width:{tw(key, r[:j], size):.0f}px}}" for j in range(len(r) + 1))
        steps_x = "".join(f"{a0 + (t_in - a0) * j / len(r):.2f}%{{transform:translateX({tw(key, r[:j], size) + 2:.0f}px)}}" for j in range(len(r) + 1))
        css += (f".{uid}{k}{{opacity:0;animation:{uid}{k} {period}s linear infinite}}@keyframes {uid}{k}{{0%{{opacity:0}}{max(0, a0 - .01):.2f}%{{opacity:0}}{a0:.2f}%,{a1 - .01:.2f}%{{opacity:1}}{a1:.2f}%,100%{{opacity:0}}}}"
                f".{uid}w{k}{{animation:{uid}w{k} {period}s steps(1) infinite}}@keyframes {uid}w{k}{{0%{{width:0}}{steps_w}{t_out:.2f}%{{width:0}}}}"
                f".{uid}u{k}{{animation:{uid}u{k} {period}s steps(1) infinite}}@keyframes {uid}u{k}{{0%{{transform:translateX(0)}}{steps_x}{t_out:.2f}%{{transform:translateX(0)}}}}")
    if STATIC:
        svg = f'<text x="{x}" y="{y}" class="{"m" if key[0] == "m" else "g"}" font-size="{size}" fill="{fill}">{esc(lines[0])}</text>'
    return svg, css


def wrap(txt, key, size, maxw):
    lines, cur = [], ""
    for wd in txt.split():
        if cur and tw(key, cur + " " + wd, size) > maxw:
            lines.append(cur)
            cur = wd
        else:
            cur = (cur + " " + wd).strip()
    return lines + [cur]


# ─────────── data ───────────
def gql(q, v):
    tok = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if not tok:
        raise RuntimeError("no token")
    req = urllib.request.Request("https://api.github.com/graphql", data=json.dumps({"query": q, "variables": v}).encode(),
                                 headers={"Authorization": f"bearer {tok}", "Content-Type": "application/json", "User-Agent": "profile-render"})
    out = json.load(urllib.request.urlopen(req, timeout=30))
    if "errors" in out:
        raise RuntimeError(out["errors"])
    return out["data"]


def load_stats():
    q = """query($u:String!){user(login:$u){createdAt followers{totalCount}
      pullRequests{totalCount} issues{totalCount}
      repositories(ownerAffiliations:OWNER,first:100,isFork:false,privacy:PUBLIC,orderBy:{field:PUSHED_AT,direction:DESC}){totalCount
        nodes{stargazerCount languages(first:8,orderBy:{field:SIZE,direction:DESC}){edges{size node{name color}}}}}
      contributionsCollection{totalCommitContributions restrictedContributionsCount
        contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}}}}"""
    try:
        u = gql(q, {"u": USER})["user"]
        cc = u["contributionsCollection"]
        days = [(d["date"], d["contributionCount"]) for w in cc["contributionCalendar"]["weeks"] for d in w["contributionDays"]]
        langs = {}
        for n in u["repositories"]["nodes"]:
            for e in n["languages"]["edges"]:
                k = e["node"]["name"]
                langs.setdefault(k, [0, e["node"]["color"] or "#888888"])
                langs[k][0] += e["size"]
        print("  stats: live GraphQL")
        return dict(days=days, total=cc["contributionCalendar"]["totalContributions"],
                    commits=cc["totalCommitContributions"] + cc["restrictedContributionsCount"],
                    prs=u["pullRequests"]["totalCount"], issues=u["issues"]["totalCount"],
                    repos=u["repositories"]["totalCount"], stars=sum(n["stargazerCount"] for n in u["repositories"]["nodes"]),
                    followers=u["followers"]["totalCount"],
                    langs=sorted(((k, v[0], v[1]) for k, v in langs.items()), key=lambda x: -x[1]), sample=False)
    except Exception as e:
        print(f"  stats: SAMPLE ({type(e).__name__}) — set GITHUB_TOKEN for real data")
        rnd = random.Random(5)
        today = dt.date.today()
        days = []
        for k in range(370, -1, -1):
            d = today - dt.timedelta(days=k)
            p = .5 + .3 * math.sin(k / 38) + (.12 if d.weekday() < 5 else -.25)
            days.append((d.isoformat(), (rnd.randint(1, 5) + (rnd.randint(0, 12) if rnd.random() < .2 else 0)) if rnd.random() < p else 0))
        tot = sum(c for _, c in days[-365:])
        langs = [("Python", 6e5, "#3572A5"), ("TypeScript", 4e5, "#3178c6"), ("JavaScript", 3e5, "#f1e05a"), ("HTML", 1e5, "#e34c26")]
        return dict(days=days, total=tot, commits=int(tot * .82), prs=0, issues=0, repos=4, stars=0, followers=0, langs=langs, sample=True)


def streaks(days):
    longest = run = 0
    for _, c in days:
        run = run + 1 if c else 0
        longest = max(longest, run)
    cur = 0
    for i, (_, c) in enumerate(reversed(days)):
        if c == 0 and i == 0:
            continue
        if c == 0:
            break
        cur += 1
    return cur, longest


def portrait_uri(size=520):
    """studio portrait, toned into the aurora duotone (ink shadows → cyan mids → white highlights)"""
    im = Image.open(ROOT / "portrait.jpg").convert("L")
    im = ImageOps.fit(im, (size, size))
    stops = [(0, (5, 8, 17)), (90, (22, 30, 64)), (165, (56, 130, 170)), (220, (180, 236, 246)), (255, (255, 255, 255))]
    lut = []
    for ch in range(3):
        for v in range(256):
            for (a, ca), (b, cb) in zip(stops, stops[1:]):
                if a <= v <= b:
                    t = (v - a) / (b - a)
                    lut.append(int(ca[ch] + (cb[ch] - ca[ch]) * t))
                    break
    im = im.convert("RGB").point(lut)
    b = io.BytesIO()
    im.save(b, "JPEG", quality=84, optimize=True)
    return "data:image/jpeg;base64," + base64.b64encode(b.getvalue()).decode()


# ─────────── 01 · HERO ───────────
ORBIT = ["nodedotjs", "typescript", "angular", "vuedotjs", "python", "postgresql", "redis", "docker", "kubernetes", "githubactions", "claude", "fastapi"]


def hero(st, src):
    W, H = 1280, 640
    body = frame(W, H, seed=11)
    # synthwave floor
    hz = 430
    floor = f'<defs><linearGradient id="fl" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{VIOLET}" stop-opacity="0"/><stop offset="1" stop-color="{VIOLET}" stop-opacity=".55"/></linearGradient>' \
            f'<linearGradient id="hzg" x1="0" x2="1"><stop offset="0" stop-color="{CYAN}" stop-opacity="0"/><stop offset=".5" stop-color="{CYAN}"/><stop offset="1" stop-color="{CYAN}" stop-opacity="0"/></linearGradient></defs>'
    floor += f'<g clip-path="url(#cardclip)" opacity=".55"><rect x="0" y="{hz}" width="{W}" height="{H - hz}" fill="url(#fl)" opacity=".25"/>'
    for k in range(-14, 15):
        floor += f'<path d="M{W / 2 + k * 18:.0f} {hz}L{W / 2 + k * 150:.0f} {H}" stroke="{VIOLET}" stroke-opacity=".35"/>'
    for k in range(7):
        floor += (f'<rect x="0" y="{hz}" width="{W}" height="1.2" fill="{CYAN}" opacity=".5">'
                  f'<animate attributeName="y" values="{hz};{H}" keyTimes="0;1" keySplines=".55 0 1 .45" calcMode="spline" dur="4.2s" begin="-{k * .6:.1f}s" repeatCount="indefinite"/>'
                  f'<animate attributeName="opacity" values="0;.7;.2" dur="4.2s" begin="-{k * .6:.1f}s" repeatCount="indefinite"/></rect>')
    floor += f'<rect x="0" y="{hz - 1}" width="{W}" height="2" fill="url(#hzg)"/></g>'
    body += floor + f'<g clip-path="url(#cardclip)">{particles(W, H, 46, 3)}</g>'

    # portrait with 3D orbit (back half behind the photo, front half in front)
    cx, cy, R = 330, 300, 158
    RX, RY = 262, 54
    oc = cy + 96
    defs = (f'<defs><image id="ph" href="{src}" xlink:href="{src}" x="{cx - R}" y="{cy - R}" width="{2 * R}" height="{2 * R}"/><clipPath id="pc"><circle cx="{cx}" cy="{cy}" r="{R}"/></clipPath>'
            f'<linearGradient id="ring" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{CYAN}"/><stop offset=".5" stop-color="{VIOLET}"/><stop offset="1" stop-color="{ROSE}"/>'
            f'<animateTransform attributeName="gradientTransform" type="rotate" values="0 .5 .5;360 .5 .5" dur="6s" repeatCount="indefinite"/></linearGradient>'
            f'<radialGradient id="halo"><stop offset=".55" stop-color="{CYAN}" stop-opacity=".25"/><stop offset="1" stop-color="{VIOLET}" stop-opacity="0"/></radialGradient>'
            f'<linearGradient id="scan" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{CYAN}" stop-opacity="0"/><stop offset=".85" stop-color="{CYAN}" stop-opacity=".25"/><stop offset="1" stop-color="#fff" stop-opacity=".9"/></linearGradient>'
            f'<clipPath id="ob"><rect x="0" y="0" width="{W}" height="{oc}"/></clipPath><clipPath id="of"><rect x="0" y="{oc}" width="{W}" height="{H}"/></clipPath>')
    S, dur = 40, 26
    nodes = ""
    for k, slug in enumerate(ORBIT):
        tv, sv = [], []
        for j in range(S + 1):
            a = 2 * math.pi * (j / S + k / len(ORBIT))
            x, y = cx + RX * math.sin(a), oc + RY * math.cos(a)
            tv.append(f"{x:.1f} {y:.1f}")
            sv.append(f"{.7 + .45 * (math.cos(a) + 1) / 2:.3f}")
        nodes += (f'<g><animateTransform attributeName="transform" type="translate" values="{";".join(tv)}" dur="{dur}s" repeatCount="indefinite"/>'
                  f'<g><animateTransform attributeName="transform" type="scale" values="{";".join(sv)}" dur="{dur}s" repeatCount="indefinite"/>'
                  f'<circle r="21" fill="{PANEL}" stroke="{LINE}"/>{icon(slug, -11, -11, 22)}</g></g>')
    orbit_path = f'<ellipse cx="{cx}" cy="{oc}" rx="{RX}" ry="{RY}" stroke="{CYAN}" stroke-opacity=".35" stroke-dasharray="2 8"/>'
    # glitch slices of the photo
    slices = ""
    rnd = random.Random(4)
    for i in range(10):
        y0 = cy - R + i * 2 * R / 10
        dx = rnd.choice([-1, 1]) * rnd.uniform(10, 34)
        slices += (f'<clipPath id="sl{i}"><rect x="{cx - R}" y="{y0:.0f}" width="{2 * R}" height="{2 * R / 10 + 1:.0f}"/></clipPath>'
                   f'<g clip-path="url(#sl{i})"><g class="gl" style="--gx:{dx:.0f}px;animation-delay:{rnd.uniform(0, .25):.2f}s">'
                   f'<use href="#ph" xlink:href="#ph" clip-path="url(#pc)"/></g></g>')
    photo = (f'<circle cx="{cx}" cy="{cy}" r="{R + 70}" fill="url(#halo)" class="breathe"/>'
             f'<g clip-path="url(#ob)">{orbit_path}{nodes}</g>'
             f'<circle cx="{cx}" cy="{cy}" r="{R + 3}" fill="{BG2}"/>'
             f'<g class="photoin">{slices}'
             f'<g clip-path="url(#pc)"><rect class="rgb1" x="{cx - R}" y="{cy - R}" width="{2 * R}" height="{2 * R}" fill="{ROSE}" opacity="0" style="mix-blend-mode:screen"/>'
             f'<rect class="sweep" x="{cx - R}" y="{cy - R - 70}" width="{2 * R}" height="70" fill="url(#scan)"/>'
             + "".join(f'<rect x="{cx - R}" y="{cy - R + j * 4}" width="{2 * R}" height="1" fill="#000" opacity=".16"/>' for j in range(0, int(R / 2)))
             + '</g></g>'
             f'<circle cx="{cx}" cy="{cy}" r="{R + 9}" stroke="url(#ring)" stroke-width="3.5" stroke-linecap="round" stroke-dasharray="{2 * math.pi * (R + 9) * .7:.0f} {2 * math.pi * (R + 9) * .3:.0f}" class="spin"/>'
             f'<circle cx="{cx}" cy="{cy}" r="{R + 20}" stroke="{VIOLET}" stroke-opacity=".5" stroke-dasharray="1 9" stroke-linecap="round" class="spinr"/>'
             f'<g clip-path="url(#of)">{orbit_path}{nodes}</g>'
             f'<g class="pop" style="animation-delay:1.6s"><rect x="{cx - 70}" y="{cy + R - 6}" width="140" height="30" rx="15" fill="{INK}" stroke="{MINT}" stroke-opacity=".6"/>'
             f'<circle cx="{cx - 50}" cy="{cy + R + 9}" r="5" fill="{MINT}" class="breathe"/>'
             f'<text x="{cx - 38}" y="{cy + R + 14}" class="m" font-size="12" fill="{MINT}">shipping now</text></g>')
    body += defs + "</defs>" + photo

    # right column
    x0 = 640
    body += (f'<text x="{x0}" y="118" class="m rise" font-size="14" fill="{MUTE}"><tspan fill="{MINT}">❯</tspan> hello, world — I’m</text>')
    # name: letters rise one by one with shimmer gradient
    body += (f'<defs><linearGradient id="nm" gradientUnits="userSpaceOnUse" x1="{x0}" y1="0" x2="{x0 + 560}" y2="0">'
             f'<stop offset="0" stop-color="{TEXT}"/><stop offset=".45" stop-color="{TEXT}"/><stop offset=".5" stop-color="{CYAN}"/><stop offset=".55" stop-color="{TEXT}"/><stop offset="1" stop-color="{TEXT}"/>'
             f'<animateTransform attributeName="gradientTransform" type="translate" values="-700 0;700 0" dur="5s" repeatCount="indefinite"/></linearGradient></defs>')
    x = x0 - 4
    for i, ch in enumerate(NAME):
        body += (f'<text x="{x:.1f}" y="204" class="g let" font-weight="700" font-size="88" letter-spacing="-2" fill="url(#nm)" '
                 f'style="animation-delay:{.25 + i * .07:.2f}s">{esc(ch)}</text>')
        x += tw("g7", ch, 88) - 2
    roles = ["Technical Lead · 7+ years shipping software", "I build multi-tenant SaaS for 100+ institutions",
             "AI that ships: RAG · MCP servers · eval gates", "Next stop: forward deployed engineering"]
    tsvg, tcss = typer(x0, 262, roles, 21, "mo", AMBER, 18, "ty", cursor=ROSE)
    body += tsvg
    chips = [("M", "Coimbatore, Tamil Nadu, India", CYAN), ("B", "Technical Lead · SAARC Masts Tech", VIOLET), ("C", "B.E. CSE · 2018 · coding since 2019", ROSE)]
    y = 318
    for k, (ic, t, col) in enumerate(chips):
        wpx = tw("g5", t, 16) + 54
        if ic == "M":
            g = f'<path d="M{x0 + 20} {y - 7}a5.5 5.5 0 0 1 5.5 5.5c0 4.5-5.5 10-5.5 10s-5.5-5.5-5.5-10a5.5 5.5 0 0 1 5.5-5.5z" stroke="{col}" stroke-width="1.7"/><circle cx="{x0 + 20}" cy="{y - 1.5}" r="1.8" fill="{col}"/>'
        elif ic == "B":
            g = f'<rect x="{x0 + 11}" y="{y - 4}" width="18" height="13" rx="2.5" stroke="{col}" stroke-width="1.7"/><path d="M{x0 + 16.5} {y - 4}v-3h7v3M{x0 + 11} {y + 1}h18" stroke="{col}" stroke-width="1.7"/>'
        else:
            g = f'<path d="M{x0 + 16} {y - 5}l-6 6l6 6M{x0 + 24} {y - 5}l6 6l-6 6" stroke="{col}" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"/>'
        body += (f'<g class="rise" style="animation-delay:{1.1 + k * .12:.2f}s"><rect x="{x0}" y="{y - 14}" width="{wpx:.0f}" height="30" rx="15" fill="{PANEL}" stroke="{col}" stroke-opacity=".35"/>'
                 f'{g}<text x="{x0 + 40}" y="{y + 6}" class="g" font-weight="500" font-size="16" fill="{TEXT}">{esc(t)}</text></g>')
        y += 40
    # odometer stats
    body += f'<rect x="{x0}" y="452" width="{W - 60 - x0}" height="1" fill="{LINE}"/><rect x="{x0}" y="452" width="120" height="1" fill="{CYAN}" class="scanx"/>'
    stats = [("7+", "years in software", CYAN), ("100", "institutions on my ERP", VIOLET), ("139k", "students served", ROSE), (f"{st['total']}", "contributions / yr", MINT)]
    x = x0
    for k, (v, lab, col) in enumerate(stats):
        o, wv = odometer(x, 512, v, 42, "g7", TEXT, delay=1.4 + k * .15, uid=f"hs{k}")
        body += (f'<g class="rise" style="animation-delay:{1.3 + k * .1:.2f}s">{o}'
                 f'<rect x="{x}" y="526" width="22" height="3" rx="1.5" fill="{col}"/>'
                 f'<text x="{x}" y="550" class="m" font-size="11.5" fill="{MUTE}">{esc(lab)}</text></g>')
        x += max(wv, tw("mo", lab, 11.5)) + 34
    body += (f'<text x="{W - 40}" y="{H - 30}" text-anchor="end" class="m fade" font-size="11" fill="{DIM}" style="animation-delay:2s">'
             f'refreshed {dt.date.today().strftime("%d %b %Y")} · rendered by a GitHub Action</text>')
    css = (tcss +
           ".let{animation:let 1.1s cubic-bezier(.16,1,.3,1) both}@keyframes let{from{opacity:0;transform:translateY(40px)}}"
           ".spin{transform-box:view-box;transform-origin:%dpx %dpx;animation:sp 12s linear infinite}.spinr{transform-box:view-box;transform-origin:%dpx %dpx;animation:sp 30s linear infinite reverse}"
           "@keyframes sp{to{transform:rotate(360deg)}}" % (cx, cy, cx, cy) +
           ".photoin{animation:fade 1.4s ease both}"
           ".gl{animation:gl 9s steps(1) infinite}@keyframes gl{0%{transform:translateX(var(--gx))}6%{transform:none}"
           "61%{transform:none}62%{transform:translateX(var(--gx))}63%{transform:translateX(calc(var(--gx) * -.5))}64%,100%{transform:none}}"
           ".rgb1{animation:rgb 9s steps(1) infinite}@keyframes rgb{0%,61%{opacity:0}62%{opacity:.35}64%,100%{opacity:0}}"
           f".sweep{{animation:sw 5s cubic-bezier(.6,0,.4,1) infinite}}@keyframes sw{{0%{{transform:translateY(0);opacity:0}}10%{{opacity:1}}60%{{transform:translateY({2 * R + 70}px);opacity:1}}61%,100%{{opacity:0}}}}"
           f".scanx{{animation:scx 4s ease-in-out infinite alternate}}@keyframes scx{{to{{transform:translateX({W - 60 - x0 - 120}px)}}}}")
    doc("01-hero.svg", W, H, body, css, fonts=("g5", "g7", "mo", "se"))


# ─────────── 02 · ABOUT as a code editor ───────────
def about():
    W, H = 1280, 600
    body = frame(W, H, seed=21, blobs=True)
    # window chrome
    body += (f'<rect x="24" y="24" width="{W - 48}" height="{H - 48}" rx="16" fill="{BG2}" fill-opacity=".9" stroke="{LINE}"/>'
             f'<path d="M24 64V40a16 16 0 0 1 16-16H{W - 40}a16 16 0 0 1 16 16v24Z" fill="{PANEL}"/><rect x="24" y="64" width="{W - 48}" height="1" fill="{LINE}"/>'
             + "".join(f'<circle cx="{50 + i * 20}" cy="44" r="6" fill="{c}"/>' for i, c in enumerate(["#FF5F57", "#FEBC2E", "#28C840"]))
             + f'<rect x="130" y="30" width="150" height="34" rx="8" fill="{BG2}"/><rect x="130" y="62" width="150" height="2" fill="{CYAN}"/>'
             f'{icon("typescript", 142, 40, 14)}<text x="164" y="52" class="m" font-size="12.5" fill="{TEXT}">santhosh.ts</text>'
             f'<text x="300" y="52" class="m" font-size="12.5" fill="{DIM}">career.md</text><text x="390" y="52" class="m" font-size="12.5" fill="{DIM}">now.json</text>'
             f'<text x="{W - 50}" y="50" text-anchor="end" class="m" font-size="11" letter-spacing="1.6" fill="{DIM}">ABOUT ME</text>')
    # explorer
    files = [("▾ santhosh", MUTE, 0), ("santhosh.ts", CYAN, 1), ("career.md", MUTE, 1), ("now.json", MUTE, 1), ("▾ projects", MUTE, 0),
             ("netKampuss/", VIOLET, 1), ("kaveri-erp-mcp/", ROSE, 1), ("kaveri-rag-evals/", AMBER, 1), ("cloudmatiq/", MINT, 1), ("alphanow/", CYAN, 1)]
    body += f'<rect x="24" y="65" width="210" height="{H - 89 - 30}" fill="{BG}" fill-opacity=".5"/><rect x="234" y="65" width="1" height="{H - 89 - 30}" fill="{LINE}"/>'
    body += f'<text x="44" y="94" class="m" font-size="10.5" letter-spacing="1.6" fill="{DIM}">EXPLORER</text>'
    for i, (f, col, ind) in enumerate(files):
        sel = i == 1
        if sel:
            body += f'<rect x="28" y="{108 + i * 28}" width="202" height="24" rx="5" fill="{CYAN}" fill-opacity=".12"/>'
        body += (f'<text x="{44 + ind * 16}" y="{125 + i * 28}" class="m fade" font-size="12.5" fill="{col if sel or ind else MUTE}" '
                 f'style="animation-delay:{.1 + i * .06:.2f}s">{esc(f)}</text>')
    # code
    K, S_, P, F, N, C = VIOLET, AMBER, TEXT, CYAN, ROSE, DIM
    code = [
        [("const ", K), ("santhosh", F), (" = {", P)],
        [("  role", P), (": ", P), ('"Technical Lead"', S_), (",", P)],
        [("  based", P), (": ", P), ('"Coimbatore, India"', S_), (",", P)],
        [("  experience", P), (": ", P), ('"7+ years · since 2019"', S_), (",", P)],
        [("  builds", P), (": [", P), ('"multi-tenant SaaS"', S_), (", ", P), ('"AI products"', S_), (", ", P), ('"multi-cloud"', S_), ("],", P)],
        [("  stack", P), (": [", P), ('"Node.js"', S_), (", ", P), ('"TypeScript"', S_), (", ", P), ('"Angular"', S_), (", ", P), ('"Vue"', S_), (", ", P), ('"PostgreSQL"', S_), ("],", P)],
        [("  ai", P), (": [", P), ('"RAG on pgvector"', S_), (", ", P), ('"MCP servers"', S_), (", ", P), ('"eval-gated CI"', S_), ("],", P)],
        [("  scale", P), (": { ", P), ("institutions", P), (": ", P), ("100", N), (", ", P), ("students", P), (": ", P), ("139_000", N), (" },", P)],
        [("  learning", P), (": [", P), ('"Python for ML"', S_), (", ", P), ('"KNN"', S_), (", ", P), ('"Naive Bayes"', S_), ("],", P)],
        [("  next", P), (": ", P), ('"forward deployed engineering"', S_), (",", P)],
        [("};", P)],
        [("", P)],
        [("// ", C), ("taking AI from a customer’s problem to a measured result in production", C)],
        [("export default ", K), ("santhosh", F), (";", P)],
    ]
    D = 26.0
    y0, lh, xc = 104, 29, 300
    css = ""
    t = .5
    for i, line in enumerate(code):
        y = y0 + i * lh
        txt = "".join(s for s, _ in line)
        wpx = tw("mo", txt, 15) + 6
        body += f'<text x="{xc - 22}" y="{y}" text-anchor="end" class="m" font-size="13" fill="{LINE if not txt else DIM}">{i + 1}</text>'
        spans = "".join(f'<tspan fill="{c}">{esc(s)}</tspan>' for s, c in line)
        dur = max(.25, len(txt) * .028)
        a0, a1 = t / D * 100, (t + dur) / D * 100
        body += (f'<clipPath id="cl{i}"><rect class="cw{i}" x="{xc}" y="{y - 17}" width="{wpx:.0f}" height="24"/></clipPath>'
                 f'<text x="{xc}" y="{y}" class="m" font-size="15" clip-path="url(#cl{i})" xml:space="preserve">{spans}</text>')
        css += (f".cw{i}{{transform-box:fill-box;transform-origin:left;animation:cw{i} {D}s linear infinite}}"
                f"@keyframes cw{i}{{0%,{a0:.2f}%{{transform:scaleX(0)}}{a1:.2f}%,94%{{transform:scaleX(1)}}97%,100%{{transform:scaleX(0)}}}}")
        # caret rides along the line while it types
        body += f'<rect class="ca{i}" x="{xc}" y="{y - 15}" width="8" height="19" rx="1" fill="{CYAN}" opacity="0"/>'
        css += (f".ca{i}{{animation:ca{i} {D}s linear infinite}}@keyframes ca{i}{{0%,{a0 - .01:.2f}%{{opacity:0;transform:translateX(0)}}"
                f"{a0:.2f}%{{opacity:1;transform:translateX(0)}}{a1:.2f}%{{opacity:1;transform:translateX({wpx - 6:.0f}px)}}{a1 + .01:.2f}%,100%{{opacity:0}}}}")
        t += dur + .12
    # current-line highlight sweeping down
    body += f'<rect x="240" y="{y0 - 20}" width="{W - 290}" height="{lh}" fill="{CYAN}" fill-opacity=".05" class="hl"/>'
    css += f".hl{{animation:hl {D}s steps({len(code)}) infinite}}@keyframes hl{{0%{{transform:translateY(0)}}{t / D * 100:.1f}%,100%{{transform:translateY({len(code) * lh}px)}}}}"
    # minimap
    mx = W - 110
    for i, line in enumerate(code):
        xx = mx
        for s, c in line:
            ww = len(s) * 1.6
            if s.strip():
                body += f'<rect x="{xx:.1f}" y="{100 + i * 6}" width="{ww:.1f}" height="3" rx="1" fill="{c}" opacity=".55"/>'
            xx += ww
    body += f'<rect x="{mx - 6}" y="94" width="72" height="44" rx="3" fill="#fff" opacity=".05" class="bob"/>'
    # status bar
    sb = H - 54
    body += (f'<path d="M24 {sb}H{W - 24}v14a16 16 0 0 1 -16 16H40a16 16 0 0 1 -16 -16Z" fill="{VIOLET}" fill-opacity=".9"/>'
             f'<text x="44" y="{sb + 20}" class="m" font-size="12" fill="{INK}">⎇ main</text>'
             f'<text x="130" y="{sb + 20}" class="m" font-size="12" fill="{INK}">✓ 0 problems</text>'
             f'<text x="{W - 44}" y="{sb + 20}" text-anchor="end" class="m" font-size="12" fill="{INK}">TypeScript · UTF-8 · Ln 14 · open to interesting problems</text>')
    doc("02-about.svg", W, H, body, css, fonts=("mo",))


# ─────────── 03 · CAREER TIMELINE ───────────
CAREER = [
    ("2018", "B.E. Computer Science", "Arjun College of Technology", "Coimbatore", MUTE),
    ("2019", "Software Engineer", "Aaludra Technologies", "atBooks · 8 microservices", CYAN),
    ("2021", "Senior Software Engineer", "Aaludra Technologies", "Cloudmatiq · 300k VMs", MINT),
    ("2022", "Sr. Software Tool Engineer", "TeamLease – Esko Graphics", "monolith → microservices", AMBER),
    ("2023", "Sr. Software Tool Engineer", "Optimal10, UK · remote", "Alphanow · RAG banking", ROSE),
    ("2025", "Technical Lead", "SAARC Masts Tech", "netKampuss ERP · COE", VIOLET),
]


def timeline():
    W, H = 1280, 470
    body = frame(W, H, "career.log", "2018 → NOW · 7+ YEARS", seed=31)
    n = len(CAREER)
    xs = [130 + k * (W - 260) / (n - 1) for k in range(n)]
    cy = 250
    # wavy path through every node
    d = f"M60 {cy}"
    pts = [(60, cy)] + [(x, cy) for x in xs] + [(W - 60, cy)]
    for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
        mx = (x1 + x2) / 2
        d += f"C{mx:.0f} {y1 + 34 if (x1 // 1) % 2 else y1 - 34} {mx:.0f} {y2 - 34 if (x1 // 1) % 2 else y2 + 34} {x2:.0f} {y2}"
    plen = 1500
    body += (f'<defs><linearGradient id="tl" x1="0" x2="1"><stop offset="0" stop-color="{CYAN}"/><stop offset=".5" stop-color="{VIOLET}"/><stop offset="1" stop-color="{ROSE}"/></linearGradient>'
             f'<filter id="glow" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="4"/></filter></defs>'
             f'<path id="tpath" d="{d}" stroke="{LINE}" stroke-width="2"/>'
             f'<path d="{d}" stroke="url(#tl)" stroke-width="3" stroke-dasharray="{plen}" class="draw" style="--len:{plen}px"/>'
             f'<path d="{d}" stroke="url(#tl)" stroke-width="8" stroke-dasharray="{plen}" class="draw" style="--len:{plen}px" filter="url(#glow)" opacity=".5"/>')
    # travelling comet
    for k, col in enumerate([CYAN, ROSE]):
        body += (f'<g><circle r="6" fill="{col}"/><circle r="14" fill="{col}" opacity=".25"/>'
                 f'<animateMotion dur="7s" begin="{2.4 + k * 3.5}s" repeatCount="indefinite" rotate="auto"><mpath href="#tpath" xlink:href="#tpath"/></animateMotion></g>')
    for k, ((yr, role, org, note, col), x) in enumerate(zip(CAREER, xs)):
        up = k % 2 == 0
        dl = .4 + k * .32
        last = k == n - 1
        body += (f'<g class="pop" style="animation-delay:{dl:.2f}s"><circle cx="{x:.0f}" cy="{cy}" r="{13 if last else 10}" fill="{BG}" stroke="{col}" stroke-width="3"/>'
                 f'<circle cx="{x:.0f}" cy="{cy}" r="4" fill="{col}"/></g>')
        if last:
            body += (f'<circle cx="{x:.0f}" cy="{cy}" r="13" stroke="{col}" stroke-width="2"><animate attributeName="r" values="13;34" dur="1.8s" repeatCount="indefinite"/>'
                     f'<animate attributeName="opacity" values="1;0" dur="1.8s" repeatCount="indefinite"/></circle>')
        ty = cy - 150 if up else cy + 44
        stem = (cy - 16, ty + 102) if up else (cy + 16, ty)
        cw = 182
        bx = min(max(x - cw / 2, 26), W - 26 - cw)
        body += (f'<g class="rise" style="animation-delay:{dl + .15:.2f}s"><path d="M{x:.0f} {stem[0]}V{stem[1]}" stroke="{col}" stroke-opacity=".5" stroke-dasharray="2 4"/>'
                 f'<g class="bob" style="animation-delay:-{k * .8:.1f}s"><rect x="{bx:.0f}" y="{ty}" width="{cw}" height="102" rx="14" fill="{PANEL}" stroke="{col}" stroke-opacity="{.9 if last else .3}"/>'
                 f'<rect x="{bx:.0f}" y="{ty}" width="4" height="102" rx="2" fill="{col}"/>'
                 f'<text x="{bx + 16:.0f}" y="{ty + 27}" class="m" font-weight="700" font-size="13" fill="{col}">{yr}{" → now" if last else ""}</text>'
                 f'<text x="{bx + 16:.0f}" y="{ty + 51}" class="g" font-weight="700" font-size="{15 if tw("g7", role, 15) < cw - 26 else 13}" fill="{TEXT}">{esc(role)}</text>'
                 f'<text x="{bx + 16:.0f}" y="{ty + 71}" class="g" font-weight="500" font-size="{12.5 if tw("g5", org, 12.5) < cw - 26 else 11}" fill="{MUTE}">{esc(org)}</text>'
                 f'<text x="{bx + 16:.0f}" y="{ty + 90}" class="m" font-size="10.5" fill="{DIM}">{esc(note)}</text></g></g>')
    doc("03-career.svg", W, H, body, "", fonts=("g5", "g7", "mo", "mb"))


# ─────────── 04 · TECH STACK honeycomb ───────────
STACK = [
    ("Languages & UI", CYAN, ["typescript", "javascript", "python", "angular", "vuedotjs", "quasar", "flutter", "html5", "css", "nx", "openlayers", "cesium"]),
    ("Backend & Data", VIOLET, ["nodedotjs", "express", "fastapi", "postgresql", "mysql", "mariadb", "mongodb", "redis", "influxdb", "rabbitmq", "apachekafka", "hasura"]),
    ("Cloud · Quality · AI", ROSE, ["docker", "kubernetes", "vmware", "linux", "githubactions", "gitlab", "sentry", "sonarqubeserver", "snyk", "jest", "githubcopilot", "claude"]),
]


def stack():
    W, H = 1280, 440
    total = sum(len(x[2]) for x in STACK)
    body = frame(W, H, "tech_stack", f"{total} TOOLS IN PRODUCTION", seed=41)
    r = 44
    hw = math.sqrt(3) * r
    cols = 12
    gx0 = (W - (cols * hw + hw / 2)) / 2 + hw / 2
    gy0 = 135
    hexd = lambda cx, cy, rr: "M" + "L".join(f"{cx + rr * math.cos(math.radians(60 * i - 30)):.1f} {cy + rr * math.sin(math.radians(60 * i - 30)):.1f}" for i in range(6)) + "Z"
    for row, (label, col, items) in enumerate(STACK):
        for c, slug in enumerate(items):
            cx = gx0 + c * hw + (hw / 2 if row % 2 else 0)
            cy = gy0 + row * r * 1.5 * 1.18
            dl = .2 + (c + row * 2) * .045
            wave = (c * .16 + row * .35)
            body += (f'<g class="hexin" style="animation-delay:{dl:.2f}s;transform-origin:{cx:.0f}px {cy:.0f}px">'
                     f'<path d="{hexd(cx, cy, r - 3)}" fill="{PANEL}" stroke="{col}" stroke-opacity=".35" stroke-width="1.4"/>'
                     f'<path d="{hexd(cx, cy, r - 3)}" fill="{col}" class="lit" style="animation-delay:{wave:.2f}s"/>'
                     f'<path d="{hexd(cx, cy, r - 3)}" stroke="{col}" stroke-width="2" class="litb" style="animation-delay:{wave:.2f}s"/>'
                     f'<g class="ib" style="animation-delay:{-wave:.2f}s">{icon(slug, cx - 15, cy - 15, 30)}</g></g>')
    # legend + labels
    ly = H - 52
    x = 0
    items = [(lab, col, len(it)) for lab, col, it in STACK]
    widths = [tw("g7", f"{lab}", 15) + tw("mo", f" {n}", 12) + 70 for lab, col, n in items]
    x = (W - sum(widths)) / 2
    for (lab, col, n), wd in zip(items, widths):
        body += (f'<g class="rise" style="animation-delay:1.4s"><path d="{hexd(x + 10, ly, 9)}" fill="{col}" fill-opacity=".25" stroke="{col}"/>'
                 f'<text x="{x + 28:.0f}" y="{ly + 5}" class="g" font-weight="700" font-size="15" fill="{TEXT}">{esc(lab)}</text>'
                 f'<text x="{x + 34 + tw("g7", lab, 15):.0f}" y="{ly + 5}" class="m" font-size="12" fill="{col}">{n}</text></g>')
        x += wd
    css = (".hexin{animation:hexin 1s cubic-bezier(.34,1.56,.64,1) both}@keyframes hexin{from{opacity:0;transform:scale(.2) rotate(-60deg)}}"
           ".lit{opacity:0;animation:lit 5s ease-in-out infinite}@keyframes lit{0%,100%{opacity:0}12%{opacity:.22}30%{opacity:0}}"
           ".litb{opacity:0;animation:litb 5s ease-in-out infinite}@keyframes litb{0%,100%{opacity:0}12%{opacity:1}35%{opacity:0}}"
           ".ib{transform-box:fill-box;transform-origin:center;animation:ib 5s ease-in-out infinite}@keyframes ib{0%,100%{transform:none}12%{transform:scale(1.18) translateY(-2px)}30%{transform:none}}")
    doc("04-stack.svg", W, H, body, css, fonts=("g7", "mo"))


# ─────────── 05 · IMPACT (odometers + gauges) ───────────
def impact():
    W, H = 1280, 340
    body = frame(W, H, "impact", "NUMBERS FROM PRODUCTION", seed=51)
    P = [("100", "institutions", "netKampuss ERP live in schools & colleges", "angular", CYAN, .82),
         ("139k", "students", "64k school + 75k college on one platform", "postgresql", VIOLET, .9),
         ("300k", "VMs orchestrated", "Cloudmatiq · 128 tenants · 284 cloud accounts", "influxdb", ROSE, .96),
         ("10k+", "AI requests", "Alphanow conversational banking · RAG", "whatsapp", MINT, .7)]
    w = (W - 64 - 3 * 18) / 4
    for k, (num, unit, note, slug, col, fr) in enumerate(P):
        x = 32 + k * (w + 18)
        y = 72
        cx, cy, rr = x + w - 62, y + 70, 36
        circ = 2 * math.pi * rr
        o, _ = odometer(x + 24, y + 104, num, 52, "g7", TEXT, delay=.5 + k * .2, uid=f"im{k}")
        body += (f'<g class="rise" style="animation-delay:{.15 + k * .12:.2f}s"><g class="bob" style="animation-delay:-{k * 1.2:.1f}s">'
                 f'<rect x="{x:.0f}" y="{y}" width="{w:.0f}" height="232" rx="18" fill="{PANEL}" stroke="{col}" stroke-opacity=".3"/>'
                 f'<rect x="{x:.0f}" y="{y}" width="{w:.0f}" height="232" rx="18" fill="{col}" opacity=".05"/>'
                 f'<circle cx="{cx:.0f}" cy="{cy}" r="{rr}" stroke="{LINE}" stroke-width="6"/>'
                 f'<circle cx="{cx:.0f}" cy="{cy}" r="{rr}" stroke="{col}" stroke-width="6" stroke-linecap="round" transform="rotate(-90 {cx:.0f} {cy})" '
                 f'stroke-dasharray="{circ:.1f}" class="gauge" style="--len:{circ:.1f}px;--to:{circ * (1 - fr):.1f}px;animation-delay:{.6 + k * .2:.2f}s"/>'
                 f'{icon(slug, cx - 14, cy - 14, 28)}'
                 f'{o}'
                 f'<text x="{x + 26:.0f}" y="{y + 138}" class="g" font-weight="700" font-size="18" fill="{col}">{esc(unit)}</text>'
                 f'<rect x="{x + 24:.0f}" y="{y + 160}" width="{w - 48:.0f}" height="1" fill="{LINE}"/>'
                 + "".join(f'<text x="{x + 26:.0f}" y="{y + 188 + j * 18}" class="m" font-size="11" fill="{MUTE}">{esc(l)}</text>' for j, l in enumerate(wrap(note, "mo", 11, w - 52)))
                 + '</g></g>')
    css = ".gauge{animation:gauge 14s cubic-bezier(.16,1,.3,1) infinite}@keyframes gauge{0%{stroke-dashoffset:var(--len)}25%,100%{stroke-dashoffset:var(--to)}}"
    doc("05-impact.svg", W, H, body, css, fonts=("g7", "mo"))


# ─────────── 06 · GITHUB PULSE (stats + languages + streak) ───────────
def pulse(st):
    W, H = 1280, 380
    body = frame(W, H, "github_pulse", "LIVE · REFRESHED DAILY", seed=61)
    cur, longest = streaks(st["days"])
    gauges = [("commits", st["commits"], max(50, st["commits"] * 1.3), CYAN), ("repos", st["repos"], max(10, st["repos"] * 1.5), VIOLET),
              ("current streak", cur, max(7, longest), ROSE), ("best streak", longest, max(7, longest * 1.2), MINT)]
    for k, (lab, v, top, col) in enumerate(gauges):
        cx, cy, rr = 110 + k * 150, 190, 54
        circ = 2 * math.pi * rr
        fr = min(1, v / top) if top else 0
        o, _ = odometer(cx, cy + 12, v, 30, "g7", TEXT, anchor="middle", delay=.5 + k * .15, uid=f"pg{k}")
        body += (f'<g class="rise" style="animation-delay:{.2 + k * .1:.2f}s">'
                 + "".join(f'<path d="M{cx + (rr + 12) * math.cos(math.radians(a)):.1f} {cy + (rr + 12) * math.sin(math.radians(a)):.1f}L{cx + (rr + 17) * math.cos(math.radians(a)):.1f} {cy + (rr + 17) * math.sin(math.radians(a)):.1f}" stroke="{DIM}" stroke-width="1.5"/>' for a in range(0, 360, 15))
                 + f'<circle cx="{cx}" cy="{cy}" r="{rr}" stroke="{LINE}" stroke-width="9"/>'
                 f'<circle cx="{cx}" cy="{cy}" r="{rr}" stroke="{col}" stroke-width="9" stroke-linecap="round" transform="rotate(-90 {cx} {cy})" stroke-dasharray="{circ:.1f}" '
                 f'class="gauge" style="--len:{circ:.1f}px;--to:{circ * (1 - max(fr, .02)):.1f}px;animation-delay:{.5 + k * .15:.2f}s"/>'
                 f'<circle cx="{cx}" cy="{cy}" r="{rr - 16}" fill="{col}" opacity=".07" class="breathe" style="animation-delay:-{k * .6:.1f}s"/>'
                 f'{o}<text x="{cx}" y="{cy + 98}" text-anchor="middle" class="m" font-size="12" fill="{MUTE}">{esc(lab)}</text></g>')
    # languages: animated stacked bar + legend
    lx, lw = 690, 556
    langs = st["langs"][:6]
    tot = sum(v for _, v, _ in langs) or 1
    body += f'<text x="{lx}" y="104" class="m fade" font-size="12" letter-spacing="2" fill="{MUTE}">LANGUAGES</text>'
    body += f'<clipPath id="lb"><rect x="{lx}" y="122" width="{lw}" height="16" rx="8"/></clipPath><g clip-path="url(#lb)"><rect x="{lx}" y="122" width="{lw}" height="16" fill="{LINE}"/>'
    x = lx
    for k, (nm, v, c) in enumerate(langs):
        ww = lw * v / tot
        body += f'<rect x="{x:.1f}" y="122" width="{ww + .5:.1f}" height="16" fill="{c}" class="grow" style="animation-delay:{.4 + k * .12:.2f}s"/>'
        x += ww
    body += f'<rect x="{lx}" y="122" width="80" height="16" fill="#fff" opacity=".25" class="shimmer"/></g>'
    for k, (nm, v, c) in enumerate(langs):
        col_, row_ = k % 2, k // 2
        xx, yy = lx + col_ * 290, 180 + row_ * 52
        pct = v / tot * 100
        body += (f'<g class="rise" style="animation-delay:{.6 + k * .1:.2f}s"><circle cx="{xx + 7}" cy="{yy - 5}" r="6" fill="{c}"/>'
                 f'<text x="{xx + 22}" y="{yy}" class="g" font-weight="700" font-size="16" fill="{TEXT}">{esc(nm)}</text>'
                 f'<text x="{xx + 250}" y="{yy}" text-anchor="end" class="m" font-size="13" fill="{MUTE}">{pct:.1f}%</text>'
                 f'<rect x="{xx + 22}" y="{yy + 12}" width="228" height="4" rx="2" fill="{LINE}"/>'
                 f'<rect x="{xx + 22}" y="{yy + 12}" width="{228 * pct / 100:.1f}" height="4" rx="2" fill="{c}" class="grow" style="animation-delay:{.8 + k * .1:.2f}s"/></g>')
    if st["sample"]:
        body += f'<text x="{W - 32}" y="{H - 16}" text-anchor="end" class="m" font-size="9" fill="{DIM}">sample data — live numbers load in the GitHub Action</text>'
    css = (".gauge{animation:gauge 14s cubic-bezier(.16,1,.3,1) infinite}@keyframes gauge{0%{stroke-dashoffset:var(--len)}25%,100%{stroke-dashoffset:var(--to)}}"
           f".shimmer{{animation:shm 3.5s ease-in-out infinite}}@keyframes shm{{0%{{transform:translateX(-100px)}}100%{{transform:translateX({lw + 100}px)}}}}")
    doc("06-pulse.svg", W, H, body, css, fonts=("g7", "mo"))


# ─────────── 07 · CONTRIBUTION CITY (isometric skyline) ───────────
def city(st):
    W, H = 1280, 470
    days = st["days"][-364:]
    body = frame(W, H, "contribution_city", f"{st['total']:,} CONTRIBUTIONS · LAST 12 MONTHS", seed=71)
    mx = max((c for _, c in days), default=0) or 1
    s, p, dxr, dyr = 14, 19, 7, 10
    ox, oy = 60, 182
    cells = ""
    # back row (Sunday) first, then forward
    for d in range(7):
        for w in range(52):
            i = w * 7 + d
            if i >= len(days):
                continue
            c = days[i][1]
            lvl = 0 if c == 0 else min(5, 1 + int(c / mx * 4.999))
            col = HEAT[lvl]
            h = 3 if c == 0 else 10 + 120 * (c / mx) ** .8
            x = ox + w * p + (6 - d) * dxr
            y = oy + d * dyr + 120
            top = f"M{x} {y - h}h{s}l{6} -6h-{s}z"
            right = f"M{x + s} {y - h}l6 -6v{h}l-6 6z"
            dl = w * .028 + d * .04
            cells += (f'<g class="bar" style="animation-delay:{dl:.2f}s"><rect x="{x}" y="{y - h:.1f}" width="{s}" height="{h:.1f}" fill="{shade(col, .78) if lvl else col}"/>'
                      f'<path d="{top.replace(f"{y - h}", f"{y - h:.1f}")}" fill="{shade(col, 1.25) if lvl else shade(col, 1.15)}"/>'
                      f'<path d="{right.replace(f"{y - h}", f"{y - h:.1f}")}" fill="{shade(col, .5)}"/>'
                      + (f'<rect x="{x}" y="{y - h:.1f}" width="{s}" height="2" fill="#fff" opacity=".5" class="win" style="animation-delay:{dl:.2f}s"/>' if lvl >= 4 else "")
                      + '</g>')
    body += cells
    # scanning light beam
    body += (f'<defs><linearGradient id="beam" x1="0" x2="1"><stop offset="0" stop-color="{CYAN}" stop-opacity="0"/><stop offset=".5" stop-color="{CYAN}" stop-opacity=".18"/>'
             f'<stop offset="1" stop-color="{CYAN}" stop-opacity="0"/></linearGradient></defs>'
             f'<g clip-path="url(#cardclip)"><rect x="-120" y="60" width="120" height="{H - 60}" fill="url(#beam)" class="beam"/></g>')
    # month labels
    seen = set()
    for w in range(0, 52):
        i = w * 7
        if i >= len(days):
            continue
        m = dt.date.fromisoformat(days[i][0]).strftime("%b")
        if m not in seen and w < 51:
            seen.add(m)
            body += f'<text x="{ox + w * p - 2}" y="{oy + 6 * dyr + 150}" class="m fade" font-size="11" fill="{DIM}">{m}</text>'
    # legend
    lx = W - 240
    body += f'<text x="{lx - 10}" y="{H - 30}" text-anchor="end" class="m" font-size="11" fill="{DIM}">less</text>'
    for k, c in enumerate(HEAT):
        body += f'<rect x="{lx + k * 22}" y="{H - 42}" width="16" height="16" rx="4" fill="{c}"/>'
    body += f'<text x="{lx + 6 * 22 + 4}" y="{H - 30}" class="m" font-size="11" fill="{DIM}">more</text>'
    if st["sample"]:
        body += f'<text x="40" y="{H - 30}" class="m" font-size="9" fill="{DIM}">sample data — live calendar loads in the GitHub Action</text>'
    css = (".bar{transform-box:fill-box;transform-origin:center bottom;animation:bar 1.4s cubic-bezier(.34,1.56,.64,1) both}@keyframes bar{from{transform:scaleY(0);opacity:0}}"
           ".win{animation:win 3s ease-in-out infinite}@keyframes win{50%{opacity:0}}"
           f".beam{{animation:beam 6s ease-in-out infinite}}@keyframes beam{{0%{{transform:translateX(0)}}100%{{transform:translateX({W + 240}px)}}}}")
    doc("07-city.svg", W, H, body, css, fonts=("mo",))


# ─────────── 08 · PROJECT CARDS ───────────
REPOS = [
    ("kaveri-erp-mcp", "Tenant-isolated MCP server over a college ERP: row-level security, draft-only writes, audited tool calls.",
     "Python", "#3572A5", ["python", "postgresql", "claude", "githubactions"], CYAN, "0 cross-tenant leaks · p95 < 30 ms"),
    ("kaveri-rag-evals", "RAG helpdesk over a college handbook with a 100-question golden set and a CI quality gate.",
     "Python", "#3572A5", ["python", "githubactions"], VIOLET, "top-1 retrieval 0.68 → 0.96"),
    ("netKampuss", "School & college ERP SaaS with an AI layer: RAG over pgvector, tenant self-service dashboards.",
     "Node.js", "#339933", ["nodedotjs", "angular", "postgresql", "sentry"], ROSE, "100 institutions · 139k students"),
    ("santhosh-portfolio", "Projects, experience and contact — a dark technical portfolio on GitHub Pages.",
     "HTML", "#e34c26", ["html5", "css", "javascript", "githubpages"], MINT, "live at santhoshb.com"),
]


def repos():
    for i, (name, desc, lang, lc, ics, col, metric) in enumerate(REPOS):
        W, H = 630, 260
        lines, cur = [], ""
        for wd in desc.split():
            if tw("g5", (cur + " " + wd).strip(), 15.5) > W - 72:
                lines.append(cur.strip())
                cur = wd
            else:
                cur += " " + wd
        lines.append(cur.strip())
        body = (f'<defs><clipPath id="rc"><rect width="{W}" height="{H}" rx="20"/></clipPath>'
                f'<linearGradient id="rb" gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="{W}" y2="{H}"><stop offset="0" stop-color="{col}"/>'
                f'<stop offset=".4" stop-color="{col}" stop-opacity=".05"/><stop offset=".6" stop-color="{col}" stop-opacity=".05"/><stop offset="1" stop-color="{col}"/>'
                f'<animateTransform attributeName="gradientTransform" type="rotate" values="0 {W / 2} {H / 2};360 {W / 2} {H / 2}" dur="{6 + i}s" repeatCount="indefinite"/></linearGradient>'
                f'<radialGradient id="rg"><stop offset="0" stop-color="{col}" stop-opacity=".35"/><stop offset="1" stop-color="{col}" stop-opacity="0"/></radialGradient>'
                f'<pattern id="dots" width="18" height="18" patternUnits="userSpaceOnUse"><circle cx="1" cy="1" r="1" fill="#fff" opacity=".06"/></pattern></defs>'
                f'<g clip-path="url(#rc)"><rect width="{W}" height="{H}" fill="{BG}"/><rect width="{W}" height="{H}" fill="url(#dots)"/>'
                f'<circle cx="{W - 60}" cy="20" r="200" fill="url(#rg)"><animateTransform attributeName="transform" type="translate" values="0 0;-80 60;0 0" dur="12s" repeatCount="indefinite"/></circle>'
                f'{particles(W, H, 14, 90 + i, cols=(col, TEXT))}</g>'
                f'<rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="19" stroke="url(#rb)" stroke-width="2"/>'
                f'<g class="rise"><rect x="30" y="30" width="40" height="40" rx="11" fill="{col}" fill-opacity=".12" stroke="{col}" stroke-opacity=".5"/>'
                f'<path d="M42 40h14a2 2 0 0 1 2 2v17h-14a2 2 0 0 0 0 4h14M44 40v19" stroke="{col}" stroke-width="2"/>'
                f'<text x="86" y="57" class="g" font-weight="700" font-size="23" fill="{TEXT}">{esc(name)}</text></g>'
                f'<g class="pop" style="animation-delay:.3s"><circle cx="{W - 48}" cy="50" r="20" fill="{col}"/><path d="M{W - 55} {57}l14 -14M{W - 52} 43h11v11" stroke="{INK}" stroke-width="2.4" class="nudge"/></g>')
        for k, ln in enumerate(lines[:2]):
            body += f'<text x="32" y="{108 + k * 24}" class="g rise" font-weight="500" font-size="15.5" fill="{MUTE}" style="animation-delay:{.15 + k * .08:.2f}s">{esc(ln)}</text>'
        mw = tw("mo", metric, 12.5) + 40
        body += (f'<g class="rise" style="animation-delay:.4s"><rect x="30" y="160" width="{mw:.0f}" height="30" rx="8" fill="{col}" fill-opacity=".1" stroke="{col}" stroke-opacity=".4"/>'
                 f'<circle cx="46" cy="175" r="4" fill="{col}" class="breathe"/><text x="58" y="179.5" class="m" font-size="12.5" fill="{col}">{esc(metric)}</text></g>')
        body += (f'<g class="rise" style="animation-delay:.5s"><circle cx="38" cy="{H - 36}" r="6" fill="{lc}"/>'
                 f'<text x="52" y="{H - 31.5}" class="m" font-size="13" fill="{TEXT}">{lang}</text></g>')
        x = W - 30 - len(ics) * 40 + 6
        for k, sl in enumerate(ics):
            body += (f'<g class="pop" style="animation-delay:{.5 + k * .1:.2f}s"><g class="bob" style="animation-delay:-{k * .7:.1f}s">'
                     f'<rect x="{x}" y="{H - 56}" width="34" height="34" rx="10" fill="{PANEL}" stroke="{LINE}"/>{icon(sl, x + 8, H - 48, 18)}</g></g>')
            x += 40
        css = ".nudge{animation:ng 2.4s ease-in-out infinite}@keyframes ng{0%,60%,100%{transform:none}30%{transform:translate(3px,-3px)}}"
        doc(f"08-repo-{i + 1}.svg", W, H, body, css, fonts=("g5", "g7", "mo"))


# ─────────── 09 · NOW / NEXT ───────────
def now():
    W, H = 1280, 330
    body = frame(W, H, "now.json", "WHAT I’M ON RIGHT NOW", seed=81)
    cols = [("BUILDING", CYAN, ["netKampuss AI layer: RAG over pgvector", "Tenant self-service dashboards & reports", "Agentic coding across a 12-dev team"]),
            ("LEARNING", VIOLET, ["Python for machine learning", "KNN, Naive Bayes & model evaluation", "Forward deployed engineering playbooks"]),
            ("NEXT IN THE FDE LAB", ROSE, ["LLM tracing & cost per answer", "Multi-agent admissions helpdesk", "Every project shipped with an eval gate"])]
    w = (W - 64 - 2 * 18) / 3
    for k, (lab, col, items) in enumerate(cols):
        x = 32 + k * (w + 18)
        body += (f'<g class="rise" style="animation-delay:{.15 + k * .15:.2f}s"><rect x="{x:.0f}" y="72" width="{w:.0f}" height="226" rx="18" fill="{PANEL}" stroke="{col}" stroke-opacity=".3"/>'
                 f'<circle cx="{x + 30:.0f}" cy="106" r="6" fill="{col}"/><circle cx="{x + 30:.0f}" cy="106" r="6" stroke="{col}">'
                 f'<animate attributeName="r" values="6;18" dur="2s" begin="{k * .6:.1f}s" repeatCount="indefinite"/><animate attributeName="opacity" values="1;0" dur="2s" begin="{k * .6:.1f}s" repeatCount="indefinite"/></circle>'
                 f'<text x="{x + 48:.0f}" y="111" class="m" font-weight="700" font-size="13" letter-spacing="2" fill="{col}">{esc(lab)}</text>')
        for j, it in enumerate(items):
            yy = 158 + j * 46
            dl = .6 + k * .3 + j * .2
            body += (f'<g class="rise" style="animation-delay:{dl:.2f}s"><path d="M{x + 24:.0f} {yy - 5}l5 5l9 -10" stroke="{col}" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" '
                     f'stroke-dasharray="20" class="draw" style="--len:20px;animation-delay:{dl + .2:.2f}s"/>'
                     f'<text x="{x + 50:.0f}" y="{yy}" class="g" font-weight="500" font-size="15.5" fill="{TEXT}">{esc(it)}</text></g>')
        body += f'<rect x="{x + 24:.0f}" y="282" width="{w - 48:.0f}" height="3" rx="1.5" fill="{LINE}"/><rect x="{x + 24:.0f}" y="282" width="60" height="3" rx="1.5" fill="{col}" class="prog" style="--d:{w - 108:.0f}px;animation-delay:-{k:.0f}s"/></g>'
    css = ".prog{animation:prog 3s ease-in-out infinite alternate}@keyframes prog{to{transform:translateX(var(--d))}}"
    doc("09-now.svg", W, H, body, css, fonts=("g5", "mo", "mb"))


# ─────────── 10 · CONNECT + FOOTER ───────────
LINKS = [("gmail", "Email", "hello@santhoshb.com", ROSE), ("linkedin", "LinkedIn", "santhosh-b", CYAN),
         ("github", "GitHub", "santhoshprakashb-hub", VIOLET), ("globe", "Portfolio", "santhoshb.com", MINT)]


def connect():
    for i, (slug, lab, handle, col) in enumerate(LINKS):
        w, h = 300, 72
        if slug in ICONS:
            ic = icon(slug, 22, 24, 24, col)
        elif slug == "linkedin":
            ic = (f'<rect x="22" y="24" width="24" height="24" rx="5" fill="{col}"/>'
                  f'<text x="34" y="42" text-anchor="middle" class="g" font-weight="700" font-size="14" fill="{INK}">in</text>')
        else:
            ic = (f'<circle cx="34" cy="36" r="11" stroke="{col}" stroke-width="2"/><ellipse cx="34" cy="36" rx="5" ry="11" stroke="{col}" stroke-width="2"/>'
                  f'<path d="M23 36h22M25 30h18M25 42h18" stroke="{col}" stroke-width="1.6"/>')
        body = (f'<defs><linearGradient id="lb" gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="{w}" y2="{h}"><stop offset="0" stop-color="{col}"/>'
                f'<stop offset=".5" stop-color="{col}" stop-opacity=".08"/><stop offset="1" stop-color="{col}"/>'
                f'<animateTransform attributeName="gradientTransform" type="rotate" values="0 {w / 2} {h / 2};360 {w / 2} {h / 2}" dur="{4 + i * .5}s" repeatCount="indefinite"/></linearGradient>'
                f'<linearGradient id="sh" x1="0" x2="1"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".5" stop-color="#fff" stop-opacity=".12"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>'
                f'<clipPath id="cc"><rect width="{w}" height="{h}" rx="16"/></clipPath></defs>'
                f'<g clip-path="url(#cc)"><rect width="{w}" height="{h}" fill="{BG}"/><rect width="{w}" height="{h}" fill="{col}" opacity=".06"/>'
                f'<rect x="-120" width="100" height="{h}" fill="url(#sh)" class="sh" style="animation-delay:{i * .6:.1f}s"/></g>'
                f'<rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="15" stroke="url(#lb)" stroke-width="1.6"/>{ic}'
                f'<text x="62" y="33" class="g" font-weight="700" font-size="17" fill="{TEXT}">{lab}</text>'
                f'<text x="62" y="53" class="m" font-size="11.5" fill="{MUTE}">{esc(handle)}</text>'
                f'<path d="M{w - 36} 42l8 -8M{w - 34} 34h6v6" stroke="{col}" stroke-width="2" class="nudge"/>')
        css = (f".sh{{animation:sh 4s ease-in-out infinite}}@keyframes sh{{0%,40%{{transform:translateX(0)}}100%{{transform:translateX({w + 240}px)}}}}"
               ".nudge{animation:ng 2.4s ease-in-out infinite}@keyframes ng{0%,60%,100%{transform:none}30%{transform:translate(3px,-3px)}}")
        doc(f"10-link-{i + 1}-{lab.lower()}.svg", w, h, body, css, fonts=("g7", "mo"))
    # footer: waveform + typed sign-off
    W, H = 1280, 150
    body = frame(W, H, seed=91, blobs=False)
    rnd = random.Random(7)
    n = 96
    for k in range(n):
        x = 40 + k * (W - 80) / n
        hmax = 10 + 34 * abs(math.sin(k / 7)) * rnd.uniform(.5, 1)
        col = ACCENTS[(k // 24) % 3]
        body += (f'<rect x="{x:.1f}" y="{98 - hmax / 2:.1f}" width="5" height="{hmax:.1f}" rx="2.5" fill="{col}" opacity=".55" class="eq" '
                 f'style="animation-delay:-{rnd.uniform(0, 1.6):.2f}s;animation-duration:{rnd.uniform(.9, 1.8):.2f}s"/>')
    msg = "thanks for scrolling — let’s build something that scales."
    tsvg, tcss = typer((W - tw("mo", msg, 18)) / 2, 48, [msg], 18, "mo", TEXT, 7, "ft", cursor=CYAN)
    body += f'<rect x="{(W - tw("mo", msg, 18)) / 2 - 20:.0f}" y="24" width="{tw("mo", msg, 18) + 50:.0f}" height="36" rx="10" fill="{BG}"/>' + tsvg
    css = tcss + ".eq{transform-box:fill-box;transform-origin:center;animation:eq 1.4s ease-in-out infinite alternate}@keyframes eq{from{transform:scaleY(.25)}}"
    doc("10-footer.svg", W, H, body, css, fonts=("mo",))
    print(f"  10-link-*.svg                {len(LINKS)} buttons")


if __name__ == "__main__":
    print("rendering →", OUT)
    for old in OUT.glob("*.svg"):
        old.unlink()
    st = load_stats()
    src = portrait_uri()
    hero(st, src); about(); timeline(); stack(); impact(); pulse(st); city(st); repos(); now(); connect()
