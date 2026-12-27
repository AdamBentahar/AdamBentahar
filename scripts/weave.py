"""
Weaves this profile: one long carpet, cut into linked SVG panels that join without a seam.

    pip install fonttools pillow
    python scripts/weave.py FONT_DIR     # Barlow and Barlow Condensed, as .ttf

The patterns in the project panels show data or logic from the projects, not decoration.
"""

import sys
from pathlib import Path

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw, ImageFont

OUT = Path(__file__).resolve().parents[1] / "carpet"
FONTS = Path(sys.argv[1])
INDIGO, NIGHT, TEAL, PLUM, BRICK = "#26346f", "#1a2350", "#125250", "#4a2050", "#8c2c1c"
WOOL, MADDER, SAFFRON, SKY, WARP, WOOD = "#f6eedd", "#e0523a", "#efb23a", "#8fb0ec", "#a89c86", "#6b4426"

C = 5  # one thread, in px
COLS = 240  # 1200 px wide
EDGE = 14  # side border, in threads
TITLE = "barlow-condensed-latin-800-normal.ttf"


class Type:
    """Turns text into outlines, because an SVG inside an <img> cannot load a font."""

    def __init__(self, file):
        self.font = TTFont(FONTS / file)
        self.glyphs, self.cmap = self.font.getGlyphSet(), self.font.getBestCmap()
        self.upm = self.font["head"].unitsPerEm

    def width(self, text):
        return sum(self.glyphs[self.cmap[ord(ch)]].width for ch in text) / self.upm

    def __call__(self, text, x, y, size, fill=WOOL, anchor="start"):
        k, pen_x, out = size / self.upm, 0, []
        for ch in text:
            name = self.cmap[ord(ch)]
            pen = SVGPathPen(self.glyphs, ntos=lambda v: f"{v:.0f}")
            self.glyphs[name].draw(pen)
            if pen.getCommands():
                out.append(f'<path transform="translate({pen_x} 0)" d="{pen.getCommands()}"/>')
            pen_x += self.glyphs[name].width
        x -= {"start": 0, "middle": pen_x * k / 2, "end": pen_x * k}[anchor]
        return f'<g transform="translate({x:g} {y:g}) scale({k:.5f} {-k:.5f})" fill="{fill}">{"".join(out)}</g>'


class Cloth:
    def __init__(self, rows, ground):
        self.rows, self.ground = rows, ground
        self.grid = [[None] * COLS for _ in range(rows)]

    def fill(self, x, y, w, h, colour):
        for yy in range(max(0, y), min(self.rows, y + h)):
            for xx in range(max(0, x), min(COLS, x + w)):
                self.grid[yy][xx] = colour

    def edges(self):
        """Side borders. The motif repeats every 12 rows, so panels must be multiples of 12."""
        for y in range(self.rows):
            for x in range(EDGE):
                d = abs(x - 6) + abs(y % 12 - 6)
                colour = WOOL if x == EDGE - 1 else MADDER if d in (4, 5) else SAFFRON if d <= 1 else NIGHT
                self.grid[y][x] = self.grid[y][COLS - 1 - x] = colour

    def zigzag(self, y, a, b):
        """A kilim band between two panels."""
        for x in range(EDGE, COLS - EDGE):
            t = (x - EDGE) % 20
            peak = min(t, 19 - t) * 6 // 10
            for yy in range(6):
                self.grid[y + yy][x] = a if yy > 5 - peak else b
            self.grid[y + 6][x] = WOOL

    def letters(self, text, x, y, height, colour, max_width=None):
        """Capital letters woven thread by thread. Returns their width."""
        size = height
        while True:
            font = ImageFont.truetype(str(FONTS / TITLE), size)
            l, t, r, b = font.getbbox(text)
            if b - t >= height or (max_width and r - l >= max_width):
                break
            size += 1
        img = Image.new("L", (r - l + 2, b - t + 2))
        ImageDraw.Draw(img).text((-l, -t), text, fill=255, font=font)
        for yy in range(img.height):
            for xx in range(img.width):
                if img.getpixel((xx, yy)) > 118 and y + yy < self.rows and x + xx < COLS:
                    self.grid[y + yy][x + xx] = colour
        return r - l

    def threads(self, y0=0, rows=None, box=None):
        """Coloured threads as horizontal strokes, one path per colour."""
        x_from, x_to = (box[0], box[0] + box[1]) if box else (0, COLS)
        paths = {}
        for y in rows if rows is not None else range(self.rows):
            row, start = self.grid[y], x_from
            for x in range(x_from + 1, x_to + 1):
                if x == x_to or row[x] != row[start]:
                    if row[start]:
                        paths.setdefault(row[start], []).append(
                            f"M{start * C + 2.3:g} {y0 + y * C + 2.5:g}h{(x - start) * C - 4.6:g}")
                    start = x
        return "".join(f'<path d="{"".join(d)}" stroke="{colour}"/>' for colour, d in paths.items())


DEFS = (
    f'<pattern id="p" width="{2 * C}" height="{2 * C}" patternUnits="userSpaceOnUse">'
    f'<path d="M0 0h{C}v{C}h{-C}zM{C} {C}h{C}v{C}h{-C}z" fill="#000" fill-opacity=".17"/></pattern>'
    f'<pattern id="t" width="{C}" height="{C}" patternUnits="userSpaceOnUse">'
    f'<path d="M0 0v{C}M0 0h{C}" stroke="#0a0f28" stroke-opacity=".34" stroke-width="1.1"/></pattern>'
    '<linearGradient id="g"><stop stop-color="#fff" stop-opacity="0"/><stop offset=".5" stop-color="#fff" stop-opacity=".17"/>'
    '<stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>'
)
THREAD = 'stroke-width="4.4" stroke-linecap="round" fill="none"'
CALM = "@media(prefers-reduced-motion:reduce){*{animation:none!important}.s{display:none}}"


def svg(name, height, title, body, style="", view=None):
    x, w = view or (0, 1200)
    (OUT / f"{name}.svg").write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{x} 0 {w} {height}" role="img"><title>{title}</title>'
        f"<defs>{DEFS}</defs><style>{style}{CALM}</style>{body}</svg>", encoding="utf-8")


def rect(y, h, fill, extra=""):
    return f'<path d="M0 {y}h1200v{h}H0z" fill="{fill}"{extra}/>'


def header(sans, sans_bold):
    top, rows, band = 150, 120, 4
    cloth, h = Cloth(rows, INDIGO), rows * C
    cloth.edges()
    # Top border.
    for y in range(11):
        for x in range(EDGE, COLS - EDGE):
            d = abs((x - EDGE + 1) % 18 - 9) + abs(y - 5)
            cloth.grid[y][x] = MADDER if d in (4, 5) else SAFFRON if d <= 1 else NIGHT
    cloth.fill(EDGE, 11, COLS - 2 * EDGE, 1, WOOL)
    # The name, and a medallion that fills the short first line.
    w = cloth.letters("BENTAHAR", 24, 57, 36, WOOL)
    x0 = (COLS - w) // 2
    cloth.fill(EDGE, 57, COLS - 2 * EDGE, 40, None)
    cloth.letters("BENTAHAR", x0, 57, 36, WOOL)
    a = cloth.letters("ADAM", x0, 17, 36, WOOL)
    left, right = x0 + a + 8, x0 + w
    rings = [MADDER, SAFFRON, None, SKY, WOOL, None, MADDER, SAFFRON]
    medallions, mid = [[] for _ in range(9)], 35
    n = max(1, round((right - left) / 37))
    step = (right - left) / n
    for k in range(n):
        cx = left + step * (k + .5)
        for y in range(17, 54):
            for x in range(int(cx - step / 2), int(cx + step / 2)):
                d = int((abs(x + .5 - cx) + abs(y - mid)) // 2.3)
                if d < 8 and rings[7 - d]:
                    cloth.grid[y][x] = rings[7 - d]
                    medallions[d].append((x, y))
    body = [f'<g transform="translate(0 {top})">']
    # Warp threads waiting for the shuttle.
    body.append(f'<path d="{"".join(f"M{x * C + 2.5} -40V{h}" for x in range(0, COLS, 2))}" stroke="{WARP}" stroke-width="1.6"/>')
    passes, beat = rows // band, .125
    for i in range(passes):
        y = i * band
        side = "e" if i % 2 else "l"
        body.append(
            f'<g class="r {side}" style="animation-delay:{i * beat:.3f}s">{rect(y * C, band * C + (1.5 if i < passes - 1 else 0), INDIGO)}{rect(y * C, band * C, "url(#p)")}'
            f'<g {THREAD}>{cloth.threads(rows=range(y, y + band))}</g>{rect(y * C, band * C, "url(#t)")}</g>')
    total = passes * beat
    # Rings of the medallions light up in turn once the cloth is done.
    for d, cells in enumerate(medallions):
        if cells:
            dots = "".join(f"M{x * C + 1} {y * C + 2.5}h3" for x, y in cells)
            body.append(f'<path class="m" style="animation-delay:{total + d * .16:.2f}s" d="{dots}" stroke="#fff" stroke-width="4"/>')
    text = sans_bold("I build AI and data systems whose answers you can check.", 600, 526, 37, WOOL, "middle")
    text += sans("Open to a six-month internship from February 2027", 600, 570, 31, SAFFRON, "middle")
    body.append(f'<g class="f" style="animation-delay:{total - .3:.2f}s">{text}</g>')
    body.append(f'<g clip-path="url(#k)"><path class="g" d="M0 0h260l-160 {h}h-260z" fill="url(#g)"/></g>')
    # Reed and shuttle follow the edge of the cloth.
    ys = [(i + .5) * band * C for i in range(passes)]
    xs = [1140 if i % 2 else 60 for i in range(passes)] + [60 if passes % 2 == 0 else 1140]
    pts = ";".join(f"{x},{y:g}" for x, y in zip(xs, ys + [ys[-1]]))
    reed = ";".join(f"0,{y + 16:g}" for y in ys + [ys[-1]])
    teeth = "".join(f"M{x} 0v26" for x in range(10, 1200, 10))
    body.append(
        f'<g class="s"><animate attributeName="opacity" from="1" to="0" begin="{total:g}s" dur=".5s" fill="freeze"/>'
        f'<g><animateTransform attributeName="transform" type="translate" dur="{total:g}s" fill="freeze" calcMode="discrete" values="{reed}"/>'
        f'<path d="{teeth}" stroke="#d9c7a3" stroke-width="2"/><path d="M0 24h1200v12H0z" fill="{WOOD}"/><path d="M0 24h1200v3H0z" fill="#8d6038"/></g>'
        f'<g><animateTransform attributeName="transform" type="translate" dur="{total:g}s" fill="freeze" values="{pts}"/>'
        f'<path d="M-58 0Q-30 -14 0 -14T58 0Q30 14 0 14T-58 0z" fill="#b27a45"/><path d="M-26 -5h52v10h-52z" fill="{SAFFRON}"/></g></g>')
    body.append("</g>")
    # Jacquard cards. The holes are the ASCII codes of the name, eight bits per card.
    word, pitch, cards = "ADAM BENTAHAR", 1200 / 13, []
    for i, ch in enumerate(word * 2):
        x = i * pitch
        holes = "".join(
            f"M{x + 27 + (b % 4) * 13:.1f} {46 + (b // 4) * 26}a4.6 4.6 0 1 0 .01 0z" for b, bit in enumerate(f"{ord(ch):08b}") if bit == "1")
        cards.append(f'<rect x="{x + 6:.1f}" y="22" width="{pitch - 12:.1f}" height="76" rx="4" fill="#ecdfc3"/><path d="{holes}" fill="#3a2a1c"/>'
                     f'<path d="M{x + pitch - 9:.1f} 38h18M{x + pitch - 9:.1f} 82h18" stroke="{MADDER}" stroke-width="3" stroke-linecap="round"/>')
    loom = (f'<path d="M0 4h1200v14H0z" fill="{WOOD}"/><path d="M0 4h1200v4H0z" fill="#8d6038"/><g class="c">{"".join(cards)}</g>'
            f'<path d="M0 104h1200v18H0z" fill="{WOOD}"/><path d="M0 104h1200v5H0z" fill="#8d6038"/>')
    style = (
        ".r{animation:w .125s linear backwards}.l{transform-origin:0 0}.e{transform-origin:1200px 0}@keyframes w{from{transform:scaleX(0)}}"
        ".f{animation:f 1s backwards}@keyframes f{from{opacity:0}}"
        ".m{opacity:0;animation:m 3.2s infinite}@keyframes m{0%,45%,100%{opacity:0}14%{opacity:.55}}"
        f".g{{transform:translateX(-300px);animation:g 7s {total:g}s ease-in-out infinite}}@keyframes g{{45%,100%{{transform:translateX(1500px)}}}}"
        ".c{animation:c 45s linear infinite}@keyframes c{to{transform:translateX(-1200px)}}")
    clip = f'<clipPath id="k"><path d="M0 0h1200v{h}H0z"/></clipPath>'
    svg("loom", top + h, "Adam Bentahar. I build AI and data systems whose answers you can check. Open to a six-month internship from February 2027.",
        clip + loom + "".join(body), style)


def base(cloth):
    h = cloth.rows * C
    return rect(0, h, cloth.ground) + rect(0, h, "url(#p)")


def links(sans_bold):
    cloth = Cloth(24, NIGHT)
    cloth.edges()
    cloth.fill(EDGE, 0, COLS - 2 * EDGE, 1, WOOL)
    for x in (80, 160):
        for y in range(6, 19):
            cloth.grid[y][x] = SAFFRON
    body = base(cloth) + f'<g {THREAD}>{cloth.threads()}</g>' + rect(0, 120, "url(#t)")
    for name, label, cx, view in (("portfolio", "Portfolio", 235, 0), ("linkedin", "LinkedIn", 600, 400), ("email", "Email", 965, 800)):
        text = sans_bold(label, cx, 76, 42, WOOL, "middle") + f'<path class="u" d="M{cx - 62} 92h124" stroke="{SAFFRON}" stroke-width="4" stroke-linecap="round"/>'
        svg(name, 120, label, body + text, f".u{{transform-origin:{cx}px 0;animation:u 4s ease-in-out infinite}}@keyframes u{{50%{{transform:scaleX(.35)}}}}", (view, 400))


def panel(name, ground, title, lines, draw, alt, sans, zig, display):
    """draw(cloth) returns [(x, y, w, h, colour, origin, delay)]: the parts that get rewoven in a loop."""
    cloth = Cloth(84, ground)
    cloth.edges()
    cloth.zigzag(0, *zig)
    body = [base(cloth), f'<g {THREAD}>{cloth.threads()}</g>', f"<g {THREAD}>"]
    for bx, by, bw, bh, colour, origin, delay in draw():
        part = Cloth(84, ground)
        part.fill(bx, by, bw, bh, colour)
        axis, (ox, oy) = ("x", (bx * C, 0)) if origin == "left" else ("y", (0, by * C if origin == "top" else (by + bh) * C))
        body.append(f'<g class="{axis}" style="transform-origin:{ox}px {oy}px;animation-delay:{delay:.2f}s">'
                    f'{part.threads(rows=range(by, by + bh), box=(bx, bw))}</g>')
    body.append("</g>")
    # The title sits under the thread texture, so it reads as part of the cloth.
    x, size = 640, min(104, 462 / max(map(display.width, title)))
    for i, line in enumerate(title):
        body.append(display(line, x, 80 + size * .7 + i * size * .86, size))
    body.append(rect(0, 420, "url(#t)"))
    y = 80 + size * .7 + size * .86 + 62
    for i, line in enumerate(lines):
        body.append(sans(line, x, y + i * 42, 32, WOOL if i else SAFFRON))
    svg(name, 420, alt, "".join(body),
        ".x{animation:x 9s infinite backwards}.y{animation:y 9s infinite backwards}"
        "@keyframes x{0%{transform:scaleX(0)}7%,100%{transform:none}}@keyframes y{0%{transform:scaleY(0)}7%,100%{transform:none}}")


def rag():
    # Rank of the first correct passage for the 20 benchmark questions (0 = not in the top 5).
    ranks = [1, 1, 0, 3, 1, 1, 2, 1, 1, 1, 1, 1, 1, 1, 1, 1, 2, 1, 1, 1]
    for i, rank in enumerate(ranks):
        height, colour = (rank * 11, WOOL if rank == 1 else SAFFRON) if rank else (58, MADDER)
        yield 22 + i * 4 + i // 2, 18, 3, height, colour, "top", i * .12


def chronos():
    # examples/garment_order.py: (earliest start, hours, on the critical path)
    steps = [(0, 6, 0), (6, 4, 0), (0, 40, 1), (0, 36, 0), (40, 8, 1), (48, 30, 1), (78, 5, 1), (83, 7, 1), (90, 4, 1)]
    for i, (start, hours, critical) in enumerate(steps):
        a, b = round(start * .95), round((start + hours) * .95)
        yield 22 + a, 16 + i * 7, max(2, b - a), 5, MADDER if critical else WOOL, "left", start * .035


def orchestrator():
    # The failover rule: one attempt plus two retries, then the next provider takes over.
    yield 22, 28, 16, 6, WOOL, "left", 0
    for i in range(3):
        yield 38 + i * 13, 22, 6, 18, MADDER, "top", .6 + i * .6
        yield 44 + i * 13, 28, 7, 6, WOOL, "left", .9 + i * .6
    yield 77, 28, 6, 34, SAFFRON, "top", 2.6
    yield 83, 56, 29, 6, SAFFRON, "left", 3.0


def gamematch():
    # Computed by GameMatch's engine for the demo player "Elena", over 11 dimensions.
    scores = [0.54, 0.96, 0.89, 0.56, 0.77, 0.17, 0.55, 0.27, 0.88, 0.8, 0.87]
    top = sorted(scores, reverse=True)[:3]
    for i, s in enumerate(scores):
        height = round(s * 58)
        yield 22 + i * 8, 76 - height, 6, height, SAFFRON if s in top else WOOL, "bottom", i * .15


def llm_monitor():
    # Weights of intelligence, speed, price and context for each use case.
    profiles = [(40, 25, 20, 15), (50, 15, 15, 20), (25, 20, 20, 35), (35, 30, 20, 15), (20, 20, 50, 10)]
    for i, weights in enumerate(profiles):
        x = 22
        for j, (weight, colour) in enumerate(zip(weights, (WOOL, SKY, MADDER, SAFFRON))):
            w = round(weight * .9)
            yield x, 17 + i * 12, w, 9, colour, "left", i * .25 + j * .3
            x += w


def label(sans, sans_bold):
    """The end of the carpet, with a garment label sewn on."""
    cloth = Cloth(84, INDIGO)
    cloth.edges()
    cloth.zigzag(0, NIGHT, SAFFRON)
    for y in range(11):
        for x in range(EDGE, COLS - EDGE):
            d = abs((x - EDGE + 1) % 18 - 9) + abs(y - 5)
            cloth.grid[73 + y][x] = MADDER if d in (4, 5) else SAFFRON if d <= 1 else NIGHT
    cloth.fill(EDGE, 72, COLS - 2 * EDGE, 1, WOOL)
    fringe = "".join(f"M{x * C + 2.5} 418q{3 if x % 4 else -3} 22 0 46" for x in range(0, COLS, 2))
    body = f'<path d="{fringe}" stroke="{WARP}" stroke-width="2.4" fill="none"/>' + base(cloth) + f'<g {THREAD}>{cloth.threads()}</g>' + rect(0, 420, "url(#t)")
    body += ('<g class="b"><path d="M306 62h600v280h-600z" fill="#000" fill-opacity=".3"/><path d="M300 54h600v280h-600z" fill="#f8f2e4"/>'
             f'<path d="M312 66h576v256h-576z" fill="none" stroke="{MADDER}" stroke-width="3" stroke-dasharray="11 8"/>')
    body += sans_bold("MADE IN MOROCCO", 600, 128, 52, "#26346f", "middle")
    body += sans("Industrial engineering, business and data", 600, 178, 29, "#3b3a4a", "middle")
    body += sans("Size: six months. Available February 2027.", 600, 220, 29, "#3b3a4a", "middle")
    body += sans_bold("Care: do not bleach the data.", 600, 282, 31, "#b53a24", "middle") + "</g>"
    svg("label", 468, "Garment label: Made in Morocco. Industrial engineering, business and data. Size: six months. Available February 2027. Care: do not bleach the data.",
        body, ".b{transform-origin:600px 54px;animation:b 6s ease-in-out infinite}@keyframes b{0%,100%{transform:rotate(-.5deg)}50%{transform:rotate(.5deg)}}")


if __name__ == "__main__":
    sans, sans_bold = Type("barlow-latin-500-normal.ttf"), Type("barlow-latin-600-normal.ttf")
    display = Type(TITLE)
    header(sans, sans_bold)
    links(sans_bold)
    panel("rag", TEAL, ["ENTERPRISE", "RAG ENGINE"], ["19 of 20 test questions find", "the right passage in the top five.", "Answers cite their source."], rag,
          "Enterprise RAG Engine. Twenty threads, one per test question: 19 found the right passage in the top five, one missed.", sans, (TEAL, SAFFRON), display)
    panel("chronos", INDIGO, ["CHRONOS", "ENGINE"], ["The plan says 94 hours.", "The odds of making 100? 73%.", "Red threads decide the date."], chronos,
          "Chronos Engine. The schedule of a garment order, critical path in red.", sans, (INDIGO, MADDER), display)
    panel("orchestrator", PLUM, ["AI", "ORCHESTRATOR"], ["One model fails three times.", "The next one takes the thread.", "Budgets and approvals built in."], orchestrator,
          "AI Orchestrator. A white thread hits three red knots and a yellow thread carries on.", sans, (PLUM, SKY), display)
    panel("gamematch", BRICK, ["GAMEMATCH", "AI"], ["The maths decides.", "The AI only explains.", "One player's taste, 11 threads."], gamematch,
          "GameMatch AI. A demo player's taste over 11 dimensions, the three strongest in yellow.", sans, (BRICK, SAFFRON), display)
    panel("llm-monitor", NIGHT, ["LLM", "MONITOR"], ["Which model for which job?", "Five uses, four criteria,", "one ranking you can read."], llm_monitor,
          "LLM Monitor. Five use cases, each weighing intelligence, speed, price and context differently.", sans, (NIGHT, MADDER), display)
    label(sans, sans_bold)
