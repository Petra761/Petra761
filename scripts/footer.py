"""Generate assets/footer.svg: two animated scenes that take turns.

Scene 1, a pixel city at night: buildings rise, windows light up.
Scene 2, a git graph: main draws itself, branches named after the repos you
contributed to most recently split off and merge back, then HEAD lands on the
closing line. The whole thing loops.

The branch layout is seeded by the ISO week, so it changes a little every
week along with the repo names. A weekly GitHub Action runs:

    python3 scripts/footer.py

GITHUB_TOKEN (optional) raises the API rate limit; without network it falls
back to FALLBACK_REPOS.
"""
import datetime as dt
import json
import os
import random
import sys
import urllib.request
from html import escape
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from hero import ACC, FOOTER_TEXT, ROOT, font_face  # noqa: E402

USER = "Petra761"
FALLBACK_REPOS = ["dentalcare", "tuki", "grapy"]
SKIP_REPOS = {USER.lower()}  # the profile repo itself
N_BRANCHES = 3

W, H = 900, 250
LOOP = 14.0  # seconds for both scenes
FS = 12
CW = FS * 0.6

# Colours chosen to read on both GitHub themes (the SVG has no background).
DIM, NODE_FILL = "#64748B", "#0D1117"
STAR, MOON = "#94A3B8", "#CBD5E1"
BUILDING, BUILDING_EDGE, WINDOW_OFF, WINDOW_ON = "#0B2A44", "#0E3A5C", "#12324D", "#38BDF8"
BRANCH_COLOURS = ["#F472B6", "#A78BFA", "#34D399", "#FBBF24"]
FIX_COLOUR = "#94A3B8"

MAIN_Y = 120
MAIN_X0, MAIN_X1 = 40, 846


def pct(seconds):
    return f"{100 * seconds / LOOP:.2f}%"


# ---------------------------------------------------------------- data
def api(path):
    req = urllib.request.Request(f"https://api.github.com/{path}",
                                 headers={"User-Agent": "profile-footer", "Accept": "application/vnd.github+json"})
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.load(resp)


def recent_repos(n):
    """Repos with the most recent contributions: public activity first, then
    the owner's repos by last push. Falls back to a fixed list offline."""
    names = []

    def add(full_name):
        owner, _, name = full_name.partition("/")
        label = name.lower() if owner.lower() == USER.lower() else full_name.lower()
        if name.lower() not in SKIP_REPOS and label not in names:
            names.append(label)

    try:
        for ev in api(f"users/{USER}/events/public?per_page=100"):
            if ev.get("type") in ("PushEvent", "PullRequestEvent", "CreateEvent", "PullRequestReviewEvent"):
                add(ev["repo"]["name"])
        if len(names) < n:
            for repo in api(f"users/{USER}/repos?sort=pushed&per_page=20&type=owner"):
                if not repo.get("fork"):
                    add(repo["full_name"])
    except Exception as exc:  # offline or rate limited
        print(f"github api unavailable ({exc}); using fallback repos", file=sys.stderr)
    names = names[:n] or FALLBACK_REPOS[:n]
    return names


# ---------------------------------------------------------------- city
def city(rng):
    out = []
    x = 14
    i = 0
    ground = H - 14
    while x < W - 30:
        bw = rng.choice([34, 40, 46, 52, 58])
        bh = rng.randint(70, 186)
        top = ground - bh
        delay = 0.15 + i * 0.07
        win = []
        for wy in range(top + 12, ground - 10, 14):
            for wx in range(x + 7, x + bw - 8, 10):
                r = rng.random()
                if r < 0.18:
                    win.append(f'<rect class="blink" x="{wx}" y="{wy}" width="5" height="6" fill="{WINDOW_ON}" '
                               f'style="animation-delay:{rng.uniform(0, 4):.2f}s"/>')
                elif r < 0.30:
                    win.append(f'<rect x="{wx}" y="{wy}" width="5" height="6" fill="{WINDOW_ON}" opacity=".55"/>')
                else:
                    win.append(f'<rect x="{wx}" y="{wy}" width="5" height="6" fill="{WINDOW_OFF}"/>')
        roof = ""
        if rng.random() < 0.3:  # antenna with a blinking light
            roof = (f'<rect x="{x + bw // 2 - 1}" y="{top - 14}" width="2" height="14" fill="{BUILDING_EDGE}"/>'
                    f'<rect class="blink" x="{x + bw // 2 - 2}" y="{top - 18}" width="4" height="4" fill="#F87171" '
                    f'style="animation-delay:{rng.uniform(0, 2):.2f}s"/>')
        out.append(
            f'<g class="rise" style="animation-delay:{delay:.2f}s">'
            f'<rect x="{x}" y="{top}" width="{bw}" height="{bh}" fill="{BUILDING}"/>'
            f'<rect x="{x}" y="{top}" width="{bw}" height="3" fill="{BUILDING_EDGE}"/>'
            f'{roof}{"".join(win)}</g>')
        x += bw + rng.choice([4, 6, 8])
        i += 1
    stars = "".join(
        f'<rect class="twinkle" x="{rng.randint(20, W - 20)}" y="{rng.randint(14, 80)}" width="2" height="2" '
        f'fill="{STAR}" style="animation-delay:{rng.uniform(0, 3):.2f}s"/>' for _ in range(36))
    moon = (f'<g class="rise" style="animation-delay:.1s"><circle cx="{W - 96}" cy="46" r="18" fill="{MOON}" '
            f'mask="url(#crescent)"/></g>')
    label = f'<text class="lbl" x="22" y="26">~/city <tspan fill="{DIM}">every window, a commit</tspan></text>'
    return stars + moon + "".join(out) + label


# ---------------------------------------------------------------- git graph
def plan_branches(repos, rng):
    """Irregular layout: forks at uneven spots, branches overlap, heights and
    curve tension vary, and the side flips when two branches would collide."""
    span = MAIN_X1 - 60 - (MAIN_X0 + 40)
    branches = []
    for i, name in enumerate(repos):
        base = MAIN_X0 + 40 + span * i / len(repos)
        fork = int(base + rng.uniform(-25, 55))
        length = int(rng.uniform(190, 300))
        merge = min(fork + length, MAIN_X1 - 30)
        side = rng.choice((-1, 1))
        for b in branches:  # flip if it would overlap a branch on the same side
            if b["side"] == side and fork < b["merge"] + 20:
                side = -side
        mag = rng.uniform(36, 58) if side < 0 else rng.uniform(38, 66)
        branches.append({"name": name, "colour": BRANCH_COLOURS[i % len(BRANCH_COLOURS)], "fork": fork,
                         "merge": merge, "side": side, "dy": side * mag,
                         "k1": rng.uniform(22, 44), "k2": rng.uniform(22, 44), "commits": rng.randint(1, 4)})
    # a short unnamed fix branch tucked between two others, sometimes
    if rng.random() < 0.7:
        fork = int(rng.uniform(MAIN_X0 + 60, MAIN_X1 - 200))
        used = {b["side"] for b in branches if b["fork"] < fork + 120 and b["merge"] > fork}
        side = -1 if 1 in used else 1
        branches.append({"name": "", "colour": FIX_COLOUR, "fork": fork, "merge": fork + int(rng.uniform(90, 130)),
                         "side": side, "dy": side * rng.uniform(22, 30), "k1": 18, "k2": 18, "commits": 1})
    branches.sort(key=lambda b: b["fork"])
    return branches


def branch_d(b):
    y, f, m, k1, k2 = MAIN_Y + b["dy"], b["fork"], b["merge"], b["k1"], b["k2"]
    return (f"M{f} {MAIN_Y} C{f + k1:.0f} {MAIN_Y} {f + k1:.0f} {y:.0f} {f + 2 * k1:.0f} {y:.0f} "
            f"H{m - 2 * k2:.0f} C{m - k2:.0f} {y:.0f} {m - k2:.0f} {MAIN_Y} {m} {MAIN_Y}")


def graph(repos, rng):
    out, kfs, node_css = [], [], []
    t0 = LOOP / 2 + 0.3  # scene 2 starts at the half

    def draw_kf(name, start, dur, length):
        return (f"@keyframes {name}{{0%,{pct(start)}{{stroke-dashoffset:{length:.0f}}}"
                f"{pct(start + dur)},100%{{stroke-dashoffset:0}}}}")

    def pop_kf(name, start):
        return f"@keyframes {name}{{0%,{pct(start)}{{opacity:0}}{pct(start + 0.3)},100%{{opacity:1}}}}"

    branches = plan_branches(repos, rng)
    main_nodes = {MAIN_X0}
    t = t0 + 0.6
    for i, b in enumerate(branches):
        y = MAIN_Y + b["dy"]
        length = (b["merge"] - b["fork"]) + 2 * abs(b["dy"]) + 30
        out.append(f'<path class="draw" d="{branch_d(b)}" stroke="{b["colour"]}" stroke-width="{4 if b["name"] else 3}" '
                   f'stroke-linecap="round" fill="none" stroke-dasharray="{length:.0f}" '
                   f'stroke-dashoffset="{length:.0f}" style="animation-name:draw-b{i}"/>')
        dur = 1.0 + 0.4 * (length / 300)
        kfs.append(draw_kf(f"draw-b{i}", t, dur, length))
        kfs.append(pop_kf(f"pop-b{i}", t + dur * 0.7))
        node_css.append(f".n-b{i}{{animation-name:pop-b{i}}}")
        flat0, flat1 = b["fork"] + 2 * b["k1"], b["merge"] - 2 * b["k2"]
        n = b["commits"]
        for j in range(n):
            cx = flat0 + (flat1 - flat0) * ((j + 0.5) / n if n > 1 else 0.5) + rng.uniform(-6, 6)
            out.append(f'<circle class="node n-b{i}" cx="{cx:.0f}" cy="{y:.0f}" r="{6 if b["name"] else 5}" '
                       f'fill="{NODE_FILL}" stroke="{b["colour"]}" stroke-width="3"/>')
        if b["name"]:
            ly = y - 15 if b["dy"] < 0 else y + 25
            out.append(f'<text class="node n-b{i}" x="{(flat0 + flat1) / 2:.0f}" y="{ly:.0f}" text-anchor="middle" '
                       f'fill="{b["colour"]}">{escape(b["name"])}</text>')
        main_nodes.add(b["merge"])
        t += rng.uniform(0.45, 0.8)  # overlapping starts: less tidy than one by one
    # main goes after the branches so it is painted on top of them
    main_len = MAIN_X1 - MAIN_X0
    out.append(f'<path class="draw" d="M{MAIN_X0} {MAIN_Y} H{MAIN_X1}" stroke="{ACC}" stroke-width="4" '
               f'stroke-linecap="round" fill="none" stroke-dasharray="{main_len}" stroke-dashoffset="{main_len}" '
               f'style="animation-name:draw-main"/>')
    kfs.append(draw_kf("draw-main", t0, 2.4, main_len))
    for k, cx in enumerate(sorted(main_nodes)):
        out.append(f'<circle class="node n-main" cx="{cx}" cy="{MAIN_Y}" r="6" fill="{NODE_FILL}" '
                   f'stroke="{ACC}" stroke-width="3"/>')
    kfs.append(pop_kf("pop-main", t0 + 0.5))
    node_css.append(".n-main{animation-name:pop-main}")

    hx = MAIN_X1 + 22
    t_head = max(t, t0 + 2.4) + 0.5
    out.append(f'<circle class="node n-head" cx="{hx}" cy="{MAIN_Y}" r="8" fill="{ACC}" stroke="#F8FAFC" stroke-width="2"/>')
    out.append(f'<text class="node n-head" x="{hx}" y="{MAIN_Y - 18}" text-anchor="middle" fill="{ACC}">HEAD</text>')
    tx = (W - len(FOOTER_TEXT) * CW) / 2
    out.append(f'<text class="node n-msg" x="{tx:.1f}" y="{H - 14}" fill="{DIM}">{escape(FOOTER_TEXT)}</text>')
    out.append(f'<text class="lbl" x="22" y="26">~/git log --graph <tspan fill="{DIM}">latest repos I worked on'
               f'</tspan></text>')
    kfs += [pop_kf("pop-head", t_head), pop_kf("pop-msg", t_head + 0.5)]
    node_css += [".n-head{animation-name:pop-head}", ".n-msg{animation-name:pop-msg}"]
    return "".join(out), "\n".join(kfs + node_css)


def main():
    year, week, _ = dt.date.today().isocalendar()
    repos = recent_repos(N_BRANCHES)
    rng = random.Random(f"{year}-{week}")
    city_svg = city(random.Random(761))  # the city stays the same
    graph_svg, graph_css = graph(repos, rng)
    half = LOOP / 2
    css = f"""
{font_face(400)}
rect{{shape-rendering:crispEdges}}
text{{font-family:JBM,ui-monospace,monospace;font-size:{FS}px;white-space:pre}}
.lbl{{fill:{ACC}}}
.scene1{{animation:scene1 {LOOP}s linear infinite}}
.scene2{{opacity:0;animation:scene2 {LOOP}s linear infinite}}
@keyframes scene1{{0%{{opacity:0}}2%{{opacity:1}}{pct(half - 0.6)}{{opacity:1}}{pct(half)},100%{{opacity:0}}}}
@keyframes scene2{{0%,{pct(half)}{{opacity:0}}{pct(half + 0.4)}{{opacity:1}}{pct(LOOP - 0.6)}{{opacity:1}}100%{{opacity:0}}}}
.rise{{transform-box:fill-box;transform-origin:bottom;animation:rise {LOOP}s cubic-bezier(.2,.8,.2,1) infinite}}
@keyframes rise{{0%{{transform:scaleY(0)}}{pct(0.7)}{{transform:scaleY(1)}}100%{{transform:scaleY(1)}}}}
.blink{{animation:blink 2.6s steps(1) infinite}}
@keyframes blink{{0%,60%{{opacity:1}}61%,100%{{opacity:.15}}}}
.twinkle{{animation:twinkle 3s ease-in-out infinite}}
@keyframes twinkle{{0%,100%{{opacity:.15}}50%{{opacity:.9}}}}
.draw{{animation-duration:{LOOP}s;animation-iteration-count:infinite;animation-timing-function:ease-in-out}}
.node{{opacity:0;animation-duration:{LOOP}s;animation-iteration-count:infinite}}
{graph_css}
@media (prefers-reduced-motion:reduce){{
.scene1{{animation:none;opacity:0}}.scene2{{animation:none;opacity:1}}
.draw{{animation:none;stroke-dashoffset:0}}.node{{animation:none;opacity:1}}
.rise,.blink,.twinkle{{animation:none}}}}
"""
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="A pixel city at night, then a git graph of my latest repos ({escape(", ".join(repos))}): {escape(FOOTER_TEXT)}">
<style>{css}</style>
<defs><mask id="crescent"><rect width="{W}" height="{H}" fill="#fff"/><circle cx="{W - 88}" cy="40" r="18" fill="#000"/></mask></defs>
<g class="scene1">{city_svg}</g>
<g class="scene2">{graph_svg}</g>
</svg>
'''
    path = ROOT / "assets" / "footer.svg"
    path.write_text(svg)
    print(f"wrote {path.relative_to(ROOT)} ({path.stat().st_size // 1024} KB), repos: {', '.join(repos)}")


if __name__ == "__main__":
    main()
