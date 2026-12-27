"""
Builds the city on this profile: isometric SVG scenes that stack into one long page.

    pip install fonttools
    python scripts/build_city.py FONT_DIR     # Unbounded and Figtree, as .ttf

Every district is modelled on data or logic from the project it links to.
"""

import random
import sys
from pathlib import Path

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont

OUT = Path(__file__).resolve().parents[1] / "city"
FONTS = Path(sys.argv[1])
SKY, GROUND, LINE = "#0c0e20", "#151935", "#262c56"
WHITE, SOFT = "#f3f4ff", "#a9b0d8"
ORANGE, PINK, VIOLET, CYAN, YELLOW, RED = "#ff7a3d", "#ff4f91", "#9a7bff", "#45d9ff", "#ffcf3f", "#ff3b4e"
STEEL = "#4a5396"
W = 1200


class Type:
    """Turns text into outlines, because an SVG inside an <img> cannot load a font."""

    def __init__(self, file):
        self.font = TTFont(FONTS / file)
        self.glyphs, self.cmap = self.font.getGlyphSet(), self.font.getBestCmap()
        self.upm = self.font["head"].unitsPerEm

    def __call__(self, text, x, y, size, fill=WHITE, anchor="start"):
        k, pen_x, out = size / self.upm, 0, []
        for ch in text:
            name, pen = self.cmap[ord(ch)], SVGPathPen(self.glyphs, ntos=lambda v: f"{v:.0f}")
            self.glyphs[name].draw(pen)
            if pen.getCommands():
                out.append(f'<path transform="translate({pen_x} 0)" d="{pen.getCommands()}"/>')
            pen_x += self.glyphs[name].width
        x -= {"start": 0, "middle": pen_x * k / 2, "end": pen_x * k}[anchor]
        return f'<g transform="translate({x:.1f} {y:g}) scale({k:.5f} {-k:.5f})" fill="{fill}">{"".join(out)}</g>'


def mix(a, b, t):
    a, b = (tuple(int(c[i:i + 2], 16) for i in (1, 3, 5)) for c in (a, b))
    return "#" + "".join(f"{round(p + (q - p) * t):02x}" for p, q in zip(a, b))


def ramp(t, stops):
    t = max(0, min(.9999, t)) * (len(stops) - 1)
    return mix(stops[int(t)], stops[int(t) + 1], t % 1)


class Iso:
    """Isometric camera. x runs down-right, y runs down-left, z is up."""

    def __init__(self, ox, oy, s):
        self.ox, self.oy, self.s = ox, oy, s

    def p(self, x, y, z=0):
        return self.ox + (x - y) * .866 * self.s, self.oy + ((x + y) * .5 - z) * self.s

    def poly(self, pts, fill, extra=""):
        d = "L".join(f"{a:.1f} {b:.1f}" for a, b in (self.p(*q) for q in pts))
        return f'<path d="M{d}z" fill="{fill}"{extra}/>'

    def line(self, pts, stroke, width, extra=""):
        d = "L".join(f"{a:.1f} {b:.1f}" for a, b in (self.p(*q) for q in pts))
        return f'<path d="M{d}" stroke="{stroke}" stroke-width="{width}" fill="none"{extra}/>'

    def box(self, x, y, z, dx, dy, dz, colour, left=True, right=True, windows=None, rng=None, shade=0):
        X, Y, Z = x + dx, y + dy, z + dz
        out = []
        edge = f' stroke="{mix(colour, "#000000", .35)}" stroke-width=".6"'
        if left:
            out.append(self.poly([(x, Y, z), (X, Y, z), (X, Y, Z), (x, Y, Z)], mix(colour, "#0a0b22", .42 + shade), edge))
        if right:
            out.append(self.poly([(X, y, z), (X, Y, z), (X, Y, Z), (X, y, Z)], mix(colour, "#0a0b22", .66 + shade * .7), edge))
        if windows:
            for face, ok in (("l", left), ("r", right)):
                if not ok:
                    continue
                span = dx if face == "l" else dy
                n, m = max(1, round(span / .5)), max(1, int(dz / .62))
                for i in range(n):
                    for j in range(m):
                        if rng.random() < .52:
                            continue
                        a, b = (i + .28) * span / n, (i + .72) * span / n
                        lo, hi = z + (j + .3) * dz / m, z + (j + .72) * dz / m
                        q = ([(x + a, Y, lo), (x + b, Y, lo), (x + b, Y, hi), (x + a, Y, hi)] if face == "l"
                             else [(X, y + a, lo), (X, y + b, lo), (X, y + b, hi), (X, y + a, hi)])
                        blink = f' class="w" style="animation-delay:-{rng.random() * 9:.1f}s"' if rng.random() < .16 else ""
                        out.append(self.poly(q, windows, f' fill-opacity="{.95 if face == "l" else .7}"{blink}'))
        out.append(self.poly([(x, y, Z), (X, y, Z), (X, Y, Z), (x, Y, Z)], colour, f' stroke="{colour}" stroke-width=".8"'))
        return "".join(out)

    def plot(self, x, y, dx, dy, colour):
        """A piece of ground with a glowing edge."""
        out = [self.box(x, y, -.5, dx, dy, .5, GROUND)]
        grid = [[(x + i, y), (x + i, y + dy)] for i in range(1, int(dx))] + [[(x, y + i), (x + dx, y + i)] for i in range(1, int(dy))]
        out += [self.line(g, LINE, 1) for g in grid]
        out.append(self.line([(x, y + dy), (x + dx, y + dy), (x + dx, y)], colour, 2.5))
        return "".join(out)


FONT = {
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"], "B": ["11110", "10001", "10001", "11110", "10001", "10001", "11110"],
    "D": ["11110", "10001", "10001", "10001", "10001", "10001", "11110"], "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "H": ["10001", "10001", "10001", "11111", "10001", "10001", "10001"], "M": ["10001", "11011", "10101", "10101", "10001", "10001", "10001"],
    "N": ["10001", "11001", "11101", "10111", "10011", "10001", "10001"], "R": ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    "T": ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
}
STYLE = (
    ".w{animation:w 9s steps(1) infinite}@keyframes w{0%{opacity:1}42%{opacity:.12}58%{opacity:1}}"
    ".d{stroke-dasharray:14 46;animation:d 1.8s linear infinite}@keyframes d{to{stroke-dashoffset:-60}}"
    ".n{stroke-dasharray:26 120;animation:n 3.4s linear infinite}@keyframes n{to{stroke-dashoffset:-146}}"
    ".b{animation:b 1s ease-in-out infinite alternate}@keyframes b{to{opacity:.2}}"
    ".h{animation:h 5s ease-in-out infinite alternate}@keyframes h{to{transform:translateY(-16px)}}"
    ".u{animation:u .7s cubic-bezier(.2,1.3,.4,1) backwards}@keyframes u{from{transform:translateY(-90px);opacity:0}}"
    ".p{opacity:0;animation:p 5s infinite}@keyframes p{0%,26%,100%{opacity:0}9%{opacity:.7}}"
    "@media(prefers-reduced-motion:reduce){*{animation:none!important}}"
)


def glow(cx, cy, rx, ry, colour, name, strength=.5):
    return (f'<radialGradient id="{name}"><stop stop-color="{colour}" stop-opacity="{strength}"/><stop offset="1" stop-color="{colour}" stop-opacity="0"/></radialGradient>'
            f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="url(#{name})"/>')


def save(name, height, title, body, bg="", style="", view=None):
    x, w = view or (0, W)
    bg = bg or f'<path d="M0 0h{W}v{height}H0z" fill="{SKY}"/>'
    (OUT / f"{name}.svg").write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{x} 0 {w} {height}" role="img"><title>{title}</title>'
        f"<style>{STYLE}{style}</style>{bg}{body}</svg>", encoding="utf-8")


def skyline(sans, bold):
    rng, h = random.Random(7), 800
    cam = Iso(300, 84, 19.4)
    body = [f'<path d="M0 {h}V30a30 30 0 0 1 30-30h1140a30 30 0 0 1 30 30v{h - 30}z" fill="{SKY}"/>']
    for _ in range(90):
        body.append(f'<circle cx="{rng.randrange(20, 1180)}" cy="{rng.randrange(14, 520)}" r="{rng.choice((.8, 1.1, 1.6))}" fill="#fff" fill-opacity="{rng.uniform(.2, .8):.2f}"/>')
    body.append(glow(560, 400, 660, 380, "#5a3fd0", "g1", .42) + glow(860, 560, 430, 225, "#1b86c9", "g2", .4))
    body.append(cam.plot(-1.5, -1.5, 54.5, 20, VIOLET))
    # Streets, with traffic.
    for y, colour in ((8.5, YELLOW), (17.3, CYAN), (-.7, PINK)):
        body.append(cam.line([(-1.5, y), (53, y)], "#0a0c1c", 17))
        body.append(cam.line([(-1.5, y - .13), (53, y - .13)], colour, 3, ' class="n" stroke-linecap="round"'))
        body.append(cam.line([(53, y + .16), (-1.5, y + .16)], WHITE, 2.4, f' class="n" stroke-linecap="round" stroke-opacity=".75" style="animation-duration:4.6s;animation-delay:-{y % 3:.1f}s"'))
    cells = {}
    for row, word in enumerate(("ADAM", "BENTAHAR")):
        for i, ch in enumerate(word):
            for yy, bits in enumerate(FONT[ch]):
                for xx, bit in enumerate(bits):
                    if bit == "1":
                        cells[(i * 6.6 + xx, row * 9.2 + yy)] = (row, i)
    blocks = []
    for (x, y), (row, i) in cells.items():
        tall = 1.05
        colour = ramp((x + y * .4) / 55, [YELLOW, ORANGE, PINK, VIOLET, CYAN])
        shape = cam.box(x, y, 0, 1, 1, tall, colour, left=(x, y + 1) not in cells, right=(x + 1, y) not in cells, windows="#ffe9a8", rng=rng, shade=.2)
        top = cam.poly([(x, y, tall), (x + 1, y, tall), (x + 1, y + 1, tall), (x, y + 1, tall)], "#fff", f' class="p" style="animation-delay:{3 + (x + y) * .055:.2f}s"')
        blocks.append((x + y, x, f'<g class="u" style="animation-delay:{(x * .6 + y) * .042:.2f}s">{shape}{top}</g>'))
    # The rest of the first street: lower buildings, so the name stays readable.
    for x in range(28, 51, 3):
        for y in (0, 3.4):
            dz = rng.choice((.6, .9, 1.3, 1.7))
            blocks.append((x + y + 1, x, f'<g class="u" style="animation-delay:{(x * .6 + y) * .042:.2f}s">'
                           + cam.box(x, y + .3, 0, 2, 2.4, dz, STEEL, windows="#9fd8ff", rng=rng) + "</g>"))
    body += [b[2] for b in sorted(blocks, key=lambda b: (b[0], b[1]))]
    # A drone, and an aircraft light on the horizon.
    drone = Iso(0, 0, 20)
    body.append('<g><animateTransform attributeName="transform" type="translate" dur="24s" repeatCount="indefinite" values="-80,330;1290,70"/><g class="h">'
                + drone.box(-.6, -.6, 0, 1.2, 1.2, .35, "#dfe4ff") + f'<circle cx="-22" cy="2" r="4" fill="{RED}" class="b"/><circle cx="22" cy="2" r="4" fill="{CYAN}"/></g></g>')
    for i, line in enumerate(("I build AI", "and data systems", "whose answers", "you can check.")):
        body.append(bold(line, 1150, 82 + i * 47, 43, WHITE, "end"))
    body.append(sans("Open to a", 50, 640, 32, SOFT) + bold("six-month internship", 50, 682, 36, YELLOW) + sans("from February 2027", 50, 724, 32, SOFT))
    save("skyline", h, "Adam Bentahar, spelled by the buildings of a city at night. I build AI and data systems whose answers you can check. Open to a six-month internship from February 2027.", "".join(body), bg=" ")


def signs(bold):
    for i, (name, text, colour) in enumerate((("portfolio", "Portfolio", ORANGE), ("linkedin", "LinkedIn", VIOLET), ("email", "Email me", CYAN))):
        x = i * 400
        bx, bw = x + 22, 356
        body = (f'<rect x="{bx}" y="14" width="{bw}" height="84" rx="42" fill="{mix(SKY, colour, .16)}" stroke="{colour}" stroke-width="3"/>'
                f'<rect x="{bx}" y="14" width="{bw}" height="84" rx="42" fill="none" stroke="#fff" stroke-width="3" pathLength="292" stroke-linecap="round" class="n" style="animation-delay:-{i}s"/>'
                + bold(text, x + 200, 68, 35, WHITE, "middle"))
        save(name, 112, text, body, view=(x, 400))


def district(name, title, lines, colour, scene, alt, flip, display, sans, bold):
    h = 480
    cx = 860 if flip else 340
    body = [glow(cx, 240, 335, 232, colour, "g", .34)]
    # The road from the district above to the one below.
    road = f"M600 0V40L{cx} 190"
    out = f"M{cx} 290L600 440V{h}"
    for d in (road, out):
        body.append(f'<path d="{d}" stroke="{LINE}" stroke-width="12" fill="none" stroke-linejoin="round"/><path d="{d}" stroke="{colour}" stroke-width="4" fill="none" stroke-linecap="round" class="d"/>')
    body.append(scene(Iso(cx, 0, 1)))
    tx = 60 if flip else 660
    size = 50
    y = 182 if len(title) == 2 else 212
    for i, line in enumerate(title):
        body.append(display(line, tx, y + i * 56, size))
    y += (len(title) - 1) * 56 + 54
    for i, line in enumerate(lines):
        body.append((bold if i == 0 else sans)(line, tx, y + i * 42, 33, colour if i == 0 else SOFT))
    save(name, h, alt, "".join(body))


def rag(cam):
    # The 20 benchmark questions, by rank of the first correct passage (0 = not in the top 5).
    ranks = [1, 1, 0, 3, 1, 1, 2, 1, 1, 1, 1, 1, 1, 1, 1, 1, 2, 1, 1, 1]
    # Best ranks at the back, so the weaker answers stay in view at the front.
    places = sorted(range(20), key=lambda n: (n % 5 + n // 5, n % 5))
    towers = dict(zip(places, sorted(ranks, key=lambda r: r or 9)))
    cam = Iso(cam.ox - 22, 150, 27)
    rng, out = random.Random(3), [cam.plot(-1, -1, 12, 9.6, CYAN)]
    for n in places:
        x, y, rank = n % 5 * 2.2, n // 5 * 2.1, towers[n]
        z = {1: 4.2, 2: 3, 3: 2}.get(rank, .8)
        out.append(cam.box(x, y, 0, 1.45, 1.45, z, CYAN if rank == 1 else YELLOW if rank else RED, windows="#fff" if rank else None, rng=rng))
        if not rank:
            out.append(f'<g class="b">{cam.poly([(x, y, z), (x + 1.45, y, z), (x + 1.45, y + 1.45, z), (x, y + 1.45, z)], "#ffd0d4")}</g>')
    return "".join(out)


def chronos(cam):
    # examples/garment_order.py: (earliest start, hours, on the critical path)
    steps = [(0, 6, 0), (6, 4, 0), (0, 40, 1), (0, 36, 0), (40, 8, 1), (48, 30, 1), (78, 5, 1), (83, 7, 1), (90, 4, 1)]
    cam = Iso(cam.ox - 58, 118, 27)
    k, out = 13 / 94, [cam.plot(-.5, -.5, 14, 9.8, ORANGE)]
    for i, (start, hours, critical) in enumerate(steps):
        out.append(cam.box(start * k, i, 0, max(.4, hours * k - .1), .62, 1.5 if critical else .5, ORANGE if critical else STEEL))
    # The clock: a wall of light that crosses the plan.
    a, b = cam.p(0, 0), cam.p(13, 0)
    wall = cam.poly([(0, -.5, 0), (0, 9.3, 0), (0, 9.3, 3), (0, -.5, 3)], "#ffe7d6", ' fill-opacity=".22" stroke="#fff" stroke-width="2"')
    out.append(f'<g>{wall}<animateTransform attributeName="transform" type="translate" dur="7s" repeatCount="indefinite" values="0,0;{b[0] - a[0]:.1f},{b[1] - a[1]:.1f}"/></g>')
    return "".join(out)


def orchestrator(cam):
    # The failover rule: one attempt plus two retries, then the next provider takes over.
    cam = Iso(cam.ox - 20, 150, 27)
    rng, out = random.Random(5), [cam.plot(-1, -1, 12.5, 10.5, VIOLET)]
    out.append(cam.line([(5, 5.2), (5, 1.4)], RED, 5, ' class="b"'))
    out.append(cam.line([(5.4, 5.2), (9.6, 5.2), (9.6, 4.6)], "#fff", 5, ' class="d" stroke-linecap="round"'))
    out.append(cam.line([(1, 5.2), (4, 5.2)], "#3a3f78", 5) + cam.line([(5.2, 6), (5.2, 9.6)], "#fff", 5, ' class="d" stroke-linecap="round"'))
    tower = lambda x, y, z, c, w: cam.box(x, y, 0, 1.9, 1.9, z, c, windows=w, rng=rng)
    out.append(tower(4.1, -.3, 3.2, RED, None))
    for i in range(3):  # three failed attempts
        out.append(f'<g class="b" style="animation-delay:{i * .33:.2f}s">{cam.box(4.55 + i * .36, .35, 3.35 + i * .8, .32, .9, .32, "#ff8790")}</g>')
    out.append(tower(-.3, 4.2, 2.2, STEEL, "#c9cffb"))
    out.append(cam.box(3.9, 4.1, 0, 2.3, 2.3, 1.1, WHITE) + cam.box(4.4, 4.6, 1.1, 1.3, 1.3, .7, VIOLET))
    out.append(tower(8.8, 3.6, 5.2, VIOLET, "#fff"))
    out.append(cam.box(9.55, 4.35, 5.2, .3, .3, 1.3, WHITE))
    return "".join(out)


def gamematch(cam):
    # Computed by GameMatch's engine for the demo player "Elena", over 11 dimensions.
    scores = [0.54, 0.96, 0.89, 0.56, 0.77, 0.17, 0.55, 0.27, 0.88, 0.8, 0.87]
    best = sorted(scores, reverse=True)[:3]
    cam = Iso(cam.ox - 118, 150, 29)
    rng, out = random.Random(9), [cam.plot(-.8, -.8, 13, 4.6, PINK)]
    for i, s in enumerate(scores):
        out.append(cam.box(i * 1.05, .1, 0, .82, .82, s * 5.2, YELLOW if s in best else PINK, windows="#fff", rng=rng))
    # The player: a small joystick in front of the skyline.
    out.append(cam.box(4.3, 1.9, 0, 3, 1.6, .5, "#e8e9ff") + cam.box(5, 2.45, .5, .28, .28, 1, "#8d94c9"))
    x, y = cam.p(5.14, 2.6, 1.7)
    out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="13" fill="{RED}"/><circle cx="{x - 4:.1f}" cy="{y - 4:.1f}" r="4" fill="#fff" fill-opacity=".6"/>')
    for j, c in enumerate((CYAN, YELLOW)):
        x, y = cam.p(6.3 + j * .55, 2.8 - j * .3, .52)
        out.append(f'<ellipse cx="{x:.1f}" cy="{y:.1f}" rx="8" ry="5" fill="{c}" stroke="#555b94" class="b" style="animation-delay:{j * .5}s"/>')
    return "".join(out)


def llm_monitor(cam):
    # Weights of intelligence, speed, price and context for each use case, stacked as floors.
    profiles = [(40, 25, 20, 15), (50, 15, 15, 20), (25, 20, 20, 35), (35, 30, 20, 15), (20, 20, 50, 10)]
    cam = Iso(cam.ox - 70, 210, 29)
    out = [cam.plot(-.8, -.8, 11, 6, YELLOW)]
    for i, weights in enumerate(profiles):
        z = 0
        for weight, colour in zip(weights, (WHITE, CYAN, ORANGE, VIOLET)):
            out.append(cam.box(i * 2, 1, z, 1.35, 1.35, weight * .055 - .06, colour))
            z += weight * .055
        out.append(cam.box(i * 2 + .1, 3.4, 0, 1.15, .5, .22, YELLOW))
    return "".join(out)


def empty_plot(display, sans, bold):
    h, cam = 520, Iso(845, 170, 27)
    body = [f'<path d="M0 0h1200v{h - 30}a30 30 0 0 1-30 30H30a30 30 0 0 1-30-30z" fill="{SKY}"/>', glow(850, 285, 345, 228, YELLOW, "g", .24)]
    body.append(f'<path d="M600 0V40L845 181" stroke="{LINE}" stroke-width="12" fill="none"/><path d="M600 0V40L845 181" stroke="{YELLOW}" stroke-width="4" class="d" fill="none" stroke-linecap="round"/>')
    body.append(cam.plot(-1, -1, 11, 10, YELLOW))
    body.append(cam.line([(1.5, 1.5), (8, 1.5), (8, 7), (1.5, 7), (1.5, 1.5)], "#fff", 3, ' stroke-dasharray="12 9"'))
    for x, y, z in ((2, 2, .8), (3.1, 2, .8), (2, 3.1, .8), (2, 2, 1.6)):
        body.append(cam.box(x, y, z - .8, 1, 1, .8, "#c98b4a"))
    # A crane that keeps lifting the next block.
    body.append(cam.box(.1, 6.9, 0, .8, .8, 7.6, YELLOW))
    a, b = cam.p(.5, 7.3, 7.7), cam.p(8.3, 2.4, 7.7)
    body.append(cam.box(-.1, 6.7, 7.6, 1.2, 1.2, .9, "#e8e9ff"))
    body.append(f'<path d="M{a[0]:.0f} {a[1] - 4:.0f}L{b[0]:.0f} {b[1]:.0f}" stroke="{YELLOW}" stroke-width="11" stroke-linecap="round"/>')
    mx, my = a[0] + (b[0] - a[0]) * .72, a[1] + (b[1] - a[1]) * .72
    block = Iso(mx, my + 98, 27)
    body.append(f'<path d="M{mx:.0f} {my:.0f}v90" stroke="#cfd4ff" stroke-width="2.5"/><g class="h">{block.box(-.6, -.6, 0, 1.2, 1.2, 1, ORANGE, windows="#fff3c4", rng=random.Random(2))}</g>')
    body.append(display("This plot", 60, 178, 50) + display("is free.", 60, 236, 50))
    body.append(bold("Your project could stand here.", 60, 294, 33, YELLOW))
    body.append(sans("I am available from February 2027,", 60, 338, 33, SOFT) + sans("for six months.", 60, 380, 33, SOFT))
    save("empty-plot", h, "An empty building plot with a crane. This plot is free. Your project could stand here. I am available from February 2027, for six months.", "".join(body), bg=" ")


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    display, sans, bold = Type("unbounded-latin-800-normal.ttf"), Type("figtree-latin-500-normal.ttf"), Type("figtree-latin-700-normal.ttf")
    skyline(sans, bold)
    signs(bold)
    t = (display, sans, bold)
    district("rag", ["Enterprise", "RAG Engine"], ["19 of 20 test questions find", "the right passage in the top five.", "The red one is the miss."], CYAN, rag,
             "Enterprise RAG Engine. Twenty towers, one per test question. The tall ones found the right passage first, the red one missed.", False, *t)
    district("chronos", ["Chronos", "Engine"], ["The plan says 94 hours.", "The chance of making 100 is 73%.", "Orange blocks decide the date."], ORANGE, chronos,
             "Chronos Engine. The schedule of a garment order as blocks, with the critical path raised in orange.", True, *t)
    district("orchestrator", ["AI", "Orchestrator"], ["A model fails three times.", "The next one takes the traffic.", "Budgets and approvals built in."], VIOLET, orchestrator,
             "AI Orchestrator. A red tower has failed, and traffic is rerouted to a violet one.", False, *t)
    district("gamematch", ["GameMatch AI"], ["The maths decides.", "The AI only explains why.", "One player's taste, 11 towers."], PINK, gamematch,
             "GameMatch AI. Eleven towers show a demo player's taste, the three strongest in yellow.", True, *t)
    district("llm-monitor", ["LLM Monitor"], ["Which model for which job?", "Five uses, four criteria,", "one ranking you can read."], YELLOW, llm_monitor,
             "LLM Monitor. Five towers, one per use, built from four criteria of different weight.", False, *t)
    empty_plot(*t)
