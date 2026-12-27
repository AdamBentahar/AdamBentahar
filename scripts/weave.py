"""
Weaves the images on this profile as SVG cloth. Needs Pillow for the lettering.

    python scripts/weave.py path/to/a/bold/font.otf

Every swatch shows data or logic from the project it links to, not decoration.
"""

import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

OUT = Path(__file__).resolve().parents[1] / "assets"
INDIGO, NIGHT, WOOL, MADDER, SAFFRON, SKY = "#26346f", "#1c2756", "#f4ecdb", "#d2492f", "#e6a92f", "#7f9bd8"
WARP = "#a89c86"


def runs(row):
    """Yield (start, length, colour) for each float of one colour in a weft row."""
    start = 0
    for x in range(1, len(row) + 1):
        if x == len(row) or row[x] != row[start]:
            if row[start]:
                yield start, x - start, row[start]
            start = x


def weft(grid, y, c, x0, y0):
    """One pass of the shuttle: coloured threads lying on top of the ground."""
    by_colour = {}
    for start, length, colour in runs(grid[y]):
        by_colour.setdefault(colour, []).append(f"M{x0 + start * c + c * .45:g} {y0 + (y + .5) * c:g}h{(length - .9) * c:g}")
    return "".join(f'<path d="{"".join(d)}" stroke="{colour}"/>' for colour, d in by_colour.items())


def defs(c, x0, y0, name="p"):
    # Plain weave: warp and weft alternate over a 2x2 repeat. Ticks show warp crossing the floats.
    return (
        f'<pattern id="{name}" width="{2 * c}" height="{2 * c}" x="{x0}" y="{y0}" patternUnits="userSpaceOnUse">'
        f'<path d="M0 0h{c}v{c}h{-c}zM{c} {c}h{c}v{c}h{-c}z" fill="{NIGHT}"/></pattern>'
        f'<pattern id="t" width="{c}" height="{c}" x="{x0}" y="{y0}" patternUnits="userSpaceOnUse">'
        f'<path d="M0 0v{c}M0 0h{c}" stroke="#0d1533" stroke-opacity=".32" stroke-width="{c * .22:g}"/></pattern>'
    )


def header(font_path):
    cols, rows, c = 220, 60, 5
    x0, y0, w, h = 50, 34, cols * c, rows * c
    grid = [[None] * cols for _ in range(rows)]

    # Borders: nested diamonds between two selvedge lines.
    for y in range(11):
        for x in range(cols):
            d = abs((x - 2) % 18 - 9) + abs(y - 5)
            colour = MADDER if d in (4, 5) else SAFFRON if d <= 1 else WOOL if y in (0, 10) else None
            grid[y + 2][x] = grid[rows - 3 - y][x] = colour

    # Lettering, thresholded onto the thread grid.
    text, size = "ADAM BENTAHAR", 40
    while True:
        font = ImageFont.truetype(font_path, size)
        l, t, r, b = font.getbbox(text)
        if r - l <= cols - 22:
            break
        size -= 1
    img = Image.new("L", (cols, rows))
    ImageDraw.Draw(img).text(((cols - (r - l)) // 2 - l, (rows - (b - t)) // 2 - t), text, fill=255, font=font)
    for y in range(rows):
        for x in range(cols):
            if img.getpixel((x, y)) > 120:
                grid[y][x] = WOOL

    step, total = .08, rows * .08
    svg = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 {h + 68}" role="img" aria-labelledby="ti de">'
        '<title id="ti">Adam Bentahar</title>'
        '<desc id="de">A loom weaving the name Adam Bentahar into indigo cloth, one row at a time.</desc>',
        f"<defs>{defs(c, x0, y0)}</defs><style>"
        ".r{animation:w .08s linear backwards}.l{transform-origin:50px 0}.e{transform-origin:1150px 0}"
        "@keyframes w{from{transform:scaleX(0)}}"
        "@media(prefers-reduced-motion:reduce){.r{animation:none}.s{display:none}}</style>",
        f'<path d="{"".join(f"M{x0 + i * c + c / 2:g} 6V{h + 62}" for i in range(0, cols, 2))}" stroke="{WARP}" stroke-width="1.6"/>',
    ]
    for y in range(rows):
        side = "e" if y % 2 else "l"
        svg.append(
            f'<g class="r {side}" style="animation-delay:{y * step:.3f}s" stroke-width="{c * .86:g}" stroke-linecap="round" fill="none">'
            f'<path d="M{x0} {y0 + y * c}h{w}v{c}h{-w}z" fill="{INDIGO}"/><path d="M{x0} {y0 + y * c}h{w}v{c}h{-w}z" fill="url(#p)"/>'
            f'{weft(grid, y, c, x0, y0)}<path d="M{x0} {y0 + y * c}h{w}v{c}h{-w}z" fill="url(#t)"/></g>'
        )
    # The shuttle crosses once per row, then rests beside the finished cloth.
    points = [f"{(x0 + w) if y % 2 else x0},{y0 + (y + .5) * c:g}" for y in range(rows)] + [f"{x0},{y0 + (rows - .5) * c:g}"]
    points[-1] = f"{x0 + w - 2},{y0 + (rows - .5) * c:g}" if rows % 2 else f"{x0 + 2},{y0 + (rows - .5) * c:g}"
    svg.append(
        f'<g class="s"><g><animateTransform attributeName="transform" type="translate" dur="{total:g}s" fill="freeze" values="{";".join(points)}"/>'
        f'<path d="M-46 0Q-24 -11 0 -11T46 0Q24 11 0 11T-46 0z" fill="#8a5a33"/><path d="M-20 -4h40v8h-40z" fill="{WOOL}"/></g>'
        f'<animate attributeName="opacity" from="1" to="0" begin="{total:g}s" dur=".4s" fill="freeze"/></g></svg>'
    )
    (OUT / "header.svg").write_text("".join(svg), encoding="utf-8")


def swatch(name, grid, title):
    c, cols, rows = 8, len(grid[0]), len(grid)
    fringe, w, h = 14, cols * c, rows * c
    svg = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h + 2 * fringe}" role="img"><title>{title}</title>'
        f"<defs>{defs(c, 0, fringe)}</defs>"
        f'<path d="{"".join(f"M{i * c + c / 2:g} 1V{h + 2 * fringe - 1}" for i in range(cols))}" stroke="{WARP}" stroke-width="1.8"/>'
        f'<path d="M0 {fringe}h{w}v{h}h{-w}z" fill="{INDIGO}"/><path d="M0 {fringe}h{w}v{h}h{-w}z" fill="url(#p)"/>'
        f'<g stroke-width="{c * .86:g}" stroke-linecap="round" fill="none">'
    ]
    svg += [weft(grid, y, c, 0, fringe) for y in range(rows)]
    svg.append(f'</g><path d="M0 {fringe}h{w}v{h}h{-w}z" fill="url(#t)"/></svg>')
    (OUT / f"{name}.svg").write_text("".join(svg), encoding="utf-8")


def cloth(cols=46, rows=28):
    return [[None] * cols for _ in range(rows)]


def fill(grid, x, y, w, h, colour):
    for yy in range(y, y + h):
        for xx in range(x, x + w):
            grid[yy][xx] = colour


def rag():
    # Rank of the first correct passage for the 20 benchmark questions (0 = not in the top 5).
    ranks = [1, 1, 0, 3, 1, 1, 2, 1, 1, 1, 1, 1, 1, 1, 1, 1, 2, 1, 1, 1]
    g = cloth()
    for i, rank in enumerate(ranks):
        x = 3 + i * 2
        if rank:
            fill(g, x, 4 + (rank - 1) * 4, 1, 4, WOOL if rank == 1 else SAFFRON)
        else:
            fill(g, x, 4, 1, 20, MADDER)
    swatch("rag", g, "19 of 20 test questions found the right passage in the top five")


def orchestrator():
    # The failover rule: one attempt plus two retries, then the next provider takes over.
    g = cloth()
    fill(g, 0, 7, 24, 3, WOOL)
    for x in (12, 17, 22):
        fill(g, x, 5, 3, 7, MADDER)
    fill(g, 24, 10, 3, 9, SAFFRON)
    fill(g, 24, 17, 22, 3, SAFFRON)
    swatch("orchestrator", g, "One provider fails three times and the next one takes over")


def chronos():
    # examples/garment_order.py: (earliest start, hours, on the critical path)
    steps = [(0, 6, 0), (6, 4, 0), (0, 40, 1), (0, 36, 0), (40, 8, 1), (48, 30, 1), (78, 5, 1), (83, 7, 1), (90, 4, 1)]
    g, k = cloth(rows=29), 40 / 94
    for i, (start, hours, critical) in enumerate(steps):
        a, b = round(start * k), round((start + hours) * k)
        fill(g, 3 + a, 1 + i * 3, max(1, b - a), 2, MADDER if critical else WOOL)
    swatch("chronos", g, "Schedule of a garment order with its critical path in red")


def gamematch(scores):
    g = cloth()
    top = sorted(scores, reverse=True)[:3]
    for i, s in enumerate(scores):
        height = round(s * 24)
        fill(g, 2 + i * 4, 26 - height, 3, height, SAFFRON if s in top else WOOL)
    swatch("gamematch", g, "Taste profile of a story-loving demo player over 11 dimensions")


def llm_monitor():
    # Weights of intelligence, speed, price, context for each use case.
    profiles = [(40, 25, 20, 15), (50, 15, 15, 20), (25, 20, 20, 35), (35, 30, 20, 15), (20, 20, 50, 10)]
    g = cloth()
    for i, weights in enumerate(profiles):
        x = 3
        for weight, colour in zip(weights, (WOOL, SKY, MADDER, SAFFRON)):
            fill(g, x, 2 + i * 5, round(weight * .4), 4, colour)
            x += round(weight * .4)
    swatch("llm-monitor", g, "How five use cases weigh intelligence, speed, price and context")


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    header(sys.argv[1])
    rag()
    orchestrator()
    chronos()
    # Computed by GameMatch's engine for the demo player "Elena".
    gamematch([0.54, 0.96, 0.89, 0.56, 0.77, 0.17, 0.55, 0.27, 0.88, 0.8, 0.87])
    llm_monitor()
