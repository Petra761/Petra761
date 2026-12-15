"""Generate assets/hero.svg: the animated terminal header for the profile README.

Edit the CONTENT section and run:

    python3 scripts/hero.py

Font: JetBrains Mono (SIL Open Font License), embedded so text renders the
same everywhere. Animations are pure CSS, which GitHub allows in SVG images.
"""
import base64
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# ---------------------------------------------------------------- CONTENT
TITLE = "herberth@petra761:~"
TAG = "[full stack]"
NAME = "HERBERTH"
SUBTITLE = "api · web · data · agents · docs"
FOOTER_TEXT = "thanks for reading · see you in the next commit"
LINES = [  # typed one after another
    "building with c#, .net, postgresql and react",
    "shipping tuki, rebloom and grapy",
    "pairing with ai agents on every project",
    "documenting everything i build",
]

# ---------------------------------------------------------------- THEME
BG, FG, DIM, ACC, SHADOW = "#0D1117", "#E2E8F0", "#64748B", "#38BDF8", "#0284C7"
PIX_SHADOW = "#0369A1"
# Four-star dragon ball palette: outline, shade, base, light, highlight, star
ORB = {"o": "#9A3412", "s": "#EA580C", "b": "#F97316", "l": "#FB923C",
       "h": "#FED7AA", "w": "#FFFFFF", "r": "#DC2626", "rd": "#991B1B"}

W, H = 900, 350
FS = 13  # body font size; JetBrains Mono advance = 0.6em
CW = FS * 0.6
LH = 22

# 5x7 pixel glyphs for the name
GLYPHS = {
    "H": ["X...X", "X...X", "X...X", "XXXXX", "X...X", "X...X", "X...X"],
    "E": ["XXXXX", "X....", "X....", "XXXX.", "X....", "X....", "XXXXX"],
    "R": ["XXXX.", "X...X", "X...X", "XXXX.", "X.X..", "X..X.", "X...X"],
    "B": ["XXXX.", "X...X", "X...X", "XXXX.", "X...X", "X...X", "XXXX."],
    "T": ["XXXXX", "..X..", "..X..", "..X..", "..X..", "..X..", "..X.."],
    "P": ["XXXX.", "X...X", "X...X", "XXXX.", "X....", "X....", "X...."],
    "A": [".XXX.", "X...X", "X...X", "XXXXX", "X...X", "X...X", "X...X"],
}


def font_face(weight: int) -> str:
    data = base64.b64encode((ROOT / "scripts" / "fonts" / f"jbm-{weight}.woff2").read_bytes()).decode()
    return (f"@font-face{{font-family:JBM;font-weight:{weight};"
            f"src:url(data:font/woff2;base64,{data}) format('woff2')}}")


def text(x, y, s, cls="fg", extra=""):
    return f'<text class="{cls}" x="{x:.1f}" y="{y:.1f}"{extra}>{escape(s)}</text>'


def typed(x, y, s, start, cls="fg", per_char=0.03):
    """Text revealed left-to-right by a shrinking cover rect."""
    dur = max(len(s) * per_char, 0.15)
    w = len(s) * CW + 2
    return (text(x, y, s, cls) +
            f'<rect class="wipe" x="{x - 1:.1f}" y="{y - FS:.1f}" width="{w:.1f}" height="{FS + 6}" '
            f'style="animation:wipe {dur:.2f}s steps({max(len(s), 1)},end) {start:.2f}s forwards"/>'), start + dur


def ball_pixels(n, stars):
    """Pixel grid (x, y, colour) for an n x n shaded ball with the given star cells."""
    c = (n - 1) / 2
    rects = []
    for y in range(n):
        for x in range(n):
            dx, dy = x - c, y - c
            d = (dx * dx + dy * dy) ** 0.5
            if d > c + 0.5:
                continue
            if d > c - 0.6:
                col = ORB["o"]
            elif (x, y) in stars:
                col = ORB["r"]
            else:
                light = -(dx * 0.6 + dy * 0.8) / c  # lit from top-left
                col = (ORB["h"] if light > 0.75 else ORB["l"] if light > 0.25
                       else ORB["b"] if light > -0.35 else ORB["s"])
            rects.append((x, y, col))
    hx, hy = round(n * 0.25), round(n * 0.18)  # specular highlight
    for x, y in [(hx, hy), (hx + 1, hy), (hx - 1, hy + 1), (hx, hy + 1), (hx - 1, hy + 2)]:
        if not any((x + i, y + j) in stars for i in (-1, 0, 1) for j in (-1, 0, 1)):
            rects.append((x, y, ORB["w"]))
    return rects


def stamp(shape, centres):
    cells = set()
    h, w = len(shape), len(shape[0])
    for cx, cy in centres:
        for r, row in enumerate(shape):
            for k, on in enumerate(row):
                if on == "X":
                    cells.add((cx - w // 2 + k, cy - h // 2 + r))
    return cells


def orb(cx, top, px):
    """Pixel-art four-star ball that floats and glows."""
    n = 24
    star = ["..X..", ".XXX.", "XXXXX", ".XXX.", ".X.X."]
    rects = ball_pixels(n, stamp(star, [(12, 6), (7, 11), (17, 11), (12, 16)]))
    size = n * px
    x0 = cx - size / 2
    body = "".join(f'<rect x="{x0 + x * px:.0f}" y="{top + y * px:.0f}" width="{px}" height="{px}" fill="{col}"/>'
                   for x, y, col in rects)
    gy = top + size / 2
    sparkles = "".join(
        f'<g class="spark" style="animation-delay:{d}s">'
        f'<rect x="{sx - 2}" y="{sy - 6}" width="4" height="12" fill="#FDE68A"/>'
        f'<rect x="{sx - 6}" y="{sy - 2}" width="12" height="4" fill="#FDE68A"/></g>'
        for sx, sy, d in [(cx - 112, top + 18, 0.0), (cx + 104, top + 40, 1.1),
                          (cx + 86, top + size - 6, 2.2), (cx - 96, top + size - 30, 3.0)])
    return (
        f'<defs><radialGradient id="glow"><stop offset="0" stop-color="#F97316" stop-opacity=".45"/>'
        f'<stop offset="1" stop-color="#F97316" stop-opacity="0"/></radialGradient></defs>'
        f'<g class="px" style="animation-delay:.3s">'
        f'<circle class="glow" cx="{cx}" cy="{gy}" r="{size * 0.78:.0f}" fill="url(#glow)"/>'
        f'<ellipse class="shadow" cx="{cx}" cy="{top + size + 16}" rx="{size * 0.36:.0f}" ry="7" fill="#000" opacity=".45"/>'
        f'<g class="bob">{body}</g>{sparkles}</g>')


def main():
    out = []
    css = f"""
{font_face(400)}{font_face(700)}
rect{{shape-rendering:crispEdges}}
text{{font-family:JBM,ui-monospace,monospace;font-size:{FS}px;white-space:pre}}
.fg{{fill:{FG}}}.dim{{fill:{DIM}}}.acc{{fill:{ACC}}}.b{{font-weight:700}}
.wipe{{fill:{BG};transform-box:fill-box;transform-origin:right center}}
.pop{{opacity:0;animation:pop .01s forwards}}
.px{{opacity:0;animation:px .25s ease-out forwards}}
.row{{opacity:0;animation:row .25s ease-out forwards}}
.cur{{opacity:0}}
@keyframes wipe{{to{{transform:scaleX(0)}}}}
@keyframes pop{{to{{opacity:1}}}}
@keyframes px{{from{{opacity:0;transform:translateY(-6px)}}to{{opacity:1;transform:none}}}}
@keyframes row{{from{{opacity:0;transform:translateX(8px)}}to{{opacity:1;transform:none}}}}
.bob{{animation:bob 3.2s ease-in-out infinite}}
.shadow{{transform-box:fill-box;transform-origin:center;animation:shade 3.2s ease-in-out infinite}}
.glow{{animation:glow 3.2s ease-in-out infinite}}
.spark{{opacity:0;transform-box:fill-box;transform-origin:center;animation:spark 4s ease-in-out infinite}}
@keyframes bob{{0%,100%{{transform:translateY(0)}}50%{{transform:translateY(-10px)}}}}
@keyframes shade{{0%,100%{{transform:scaleX(1);opacity:.45}}50%{{transform:scaleX(.8);opacity:.25}}}}
@keyframes glow{{0%,100%{{opacity:.7}}50%{{opacity:1}}}}
@keyframes spark{{0%,70%,100%{{opacity:0;transform:scale(.3)}}80%{{opacity:1;transform:scale(1)}}90%{{opacity:0;transform:scale(.6)}}}}
@keyframes blink{{0%,49%{{opacity:1}}50%,100%{{opacity:0}}}}
@media (prefers-reduced-motion:reduce){{
.wipe{{display:none}}.pop,.px,.row,.cur{{opacity:1;animation:none}}.bob,.shadow,.glow,.spark{{animation:none}}}}
"""
    out.append(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
               f'role="img" aria-label="Herberth (Petra761): full stack developer working with C#, .NET, '
               f'PostgreSQL, React and AI agents">')
    out.append(f"<style>{css}</style>")

    # Frame with offset shadow
    out.append(f'<rect x="14" y="14" width="{W - 24}" height="{H - 24}" fill="{SHADOW}"/>')
    out.append(f'<rect x="4" y="4" width="{W - 24}" height="{H - 24}" fill="{BG}" stroke="{FG}" stroke-width="2"/>')
    # Title bar
    out.append(f'<rect x="4" y="4" width="30" height="30" fill="{ACC}"/>')
    out.append(f'<line x1="4" y1="34" x2="{W - 20}" y2="34" stroke="{FG}" stroke-width="2"/>')
    out.append(f'<line x1="34" y1="4" x2="34" y2="34" stroke="{FG}" stroke-width="2"/>')
    out.append(text(48, 24, TITLE, "fg b"))
    out.append(text(W - 34 - len(TAG) * CW, 24, TAG, "acc b"))

    # Pixel name
    px, gap = 8, 1
    cell = px + gap
    x0, y0 = 40, 62
    for i, ch in enumerate(NAME):
        gx = x0 + i * (5 * cell + 2 * cell)
        delay = 0.15 + i * 0.07
        rects = []
        for r, row in enumerate(GLYPHS[ch]):
            for c, on in enumerate(row):
                if on == "X":
                    x, y = gx + c * cell, y0 + r * cell
                    rects.append(f'<rect x="{x + 3}" y="{y + 3}" width="{px}" height="{px}" fill="{PIX_SHADOW}"/>')
                    rects.append(f'<rect x="{x}" y="{y}" width="{px}" height="{px}" fill="{FG}"/>')
        out.append(f'<g class="px" style="animation-delay:{delay:.2f}s">{"".join(rects)}</g>')
    t = 0.15 + len(NAME) * 0.07 + 0.2
    sub, t = typed(x0, y0 + 7 * cell + 30, SUBTITLE, t, "dim")
    out.append(sub)

    # Four-star dragon ball (right)
    out.append(orb(cx=735, top=58, px=7))

    # Typed lines (bottom)
    t += 0.3
    ly = 236
    for i, line in enumerate(LINES):
        y = ly + i * LH
        out.append(f'<g class="pop" style="animation-delay:{t:.2f}s">{text(40, y, ">", "acc b")}</g>')
        seg, t = typed(40 + 2 * CW, y, line, t)
        out.append(seg)
        t += 0.15
    last = LINES[-1]
    cx = 40 + (2 + len(last) + 1) * CW
    cy = ly + (len(LINES) - 1) * LH
    out.append(f'<rect class="cur" x="{cx:.1f}" y="{cy - FS + 1:.1f}" width="{CW:.1f}" height="{FS + 3}" '
               f'fill="{ACC}" style="animation:pop .01s {t:.2f}s forwards, blink 1s steps(1) {t:.2f}s infinite"/>')

    out.append("</svg>")
    path = ROOT / "assets" / "hero.svg"
    path.write_text("\n".join(out) + "\n")
    print(f"wrote {path.relative_to(ROOT)} ({path.stat().st_size // 1024} KB), animation {t:.1f}s")


if __name__ == "__main__":
    main()
