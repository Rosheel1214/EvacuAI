"""Draw the evaluation graphs as SVG pictures, with no extra library."""
from html import escape

BACK, TEXT, DIM, LINE = "#101f30", "#f1f8fe", "#b4c9db", "#2c4053"
COLORS = {"fixed": "#d95926", "nearest": "#9085e9", "ai": "#199e70"}
NAMES = {"fixed": "Shortest path only", "nearest": "Nearest gate", "ai": "AI plan"}
FONT = "'Segoe UI',system-ui,sans-serif"
WIDTH, LEFT, RIGHT = 760, 190, 60


class Picture:
    def __init__(self, height, title, note):
        self.height, self.title = height, title
        self.parts = []
        self.text(24, 34, title, size=18, weight=700)
        self.text(24, 55, note, color=DIM)

    def text(self, x, y, words, size=13, color=TEXT, anchor="start", weight=400):
        self.parts.append(f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{color}" '
                          f'text-anchor="{anchor}" font-weight="{weight}">{escape(str(words))}</text>')

    def line(self, x1, y1, x2, y2, color=LINE, width=1):
        self.parts.append(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" '
                          f'stroke="{color}" stroke-width="{width}"/>')

    def dot(self, x, y, color, tip):
        self.parts.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="6.5" fill="{color}" '
                          f'stroke="{BACK}" stroke-width="2"><title>{escape(tip)}</title></circle>')

    def bar(self, x, y, width, height, color, tip, round_end=True):
        r = min(4, width) if round_end else 0
        self.parts.append(
            f'<path d="M{x:.1f} {y:.1f}h{width-r:.1f}q{r} 0 {r} {r}v{height-2*r:.1f}q0 {r} -{r} {r}'
            f'h-{width-r:.1f}z" fill="{color}"><title>{escape(tip)}</title></path>')

    def legend(self, items, y=80):
        x = 24
        for color, words in items:
            self.parts.append(f'<rect x="{x}" y="{y-10}" width="12" height="12" rx="3" fill="{color}"/>')
            self.text(x + 18, y, words, color=DIM)
            x += 42 + 7.2 * len(words)

    def svg(self):
        return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {self.height}" '
                f'width="{WIDTH}" role="img" aria-label="{escape(self.title)}" font-family="{FONT}">'
                f'<rect width="{WIDTH}" height="{self.height}" rx="12" fill="{BACK}"/>'
                + "".join(self.parts) + "</svg>\n")


def scale(largest, step):
    """Turn a value into a position across the picture, starting from zero."""
    top = step * (int(largest / step) + 1)
    return lambda v: LEFT + (WIDTH - LEFT - RIGHT) * v / top, range(0, top + 1, step)


def two_dots(groups, key, title, note, unit, step, digits=1):
    """Nearest gate and AI plan on one line for each scenario. Shorter is better."""
    picture = Picture(118 + 44 * len(groups) + 28, title, note)
    picture.legend([(COLORS[m], NAMES[m]) for m in ("nearest", "ai")])
    place, ticks = scale(max(g["methods"][m][key] for g in groups for m in ("nearest", "ai")), step)
    bottom = 104 + 44 * len(groups)
    for tick in ticks:
        picture.line(place(tick), 100, place(tick), bottom)
        picture.text(place(tick), bottom + 20, f"{tick} {unit}", 12, DIM, "middle")
    for n, g in enumerate(groups):
        y = 126 + 44 * n
        near, ai = (g["methods"][m][key] for m in ("nearest", "ai"))
        picture.text(LEFT - 16, y + 5, g["name"], anchor="end")
        picture.line(place(near), y, place(ai), y, DIM, 2)
        close = abs(place(near) - place(ai)) < 15
        for value, method in ((near, "nearest"), (ai, "ai")):
            lift = -4 if close and method == "nearest" else 4 if close else 0
            picture.dot(place(value), y + lift, COLORS[method],
                        f"{NAMES[method]}: {value:.{digits}f} {unit}")
        if close:
            words = (f"{near:.{digits}f}" if round(near, digits) == round(ai, digits)
                     else f"{near:.{digits}f} and {ai:.{digits}f}")
            picture.text(max(place(near), place(ai)) + 13, y + 5, words)
        else:
            low, high = sorted((near, ai))
            picture.text(place(low) - 13, y + 5, f"{low:.{digits}f}", anchor="end")
            picture.text(place(high) + 13, y + 5, f"{high:.{digits}f}")
    return picture.svg()


def left_behind(groups, title, note):
    groups = [g for g in groups if g["methods"]["fixed"]["stranded"] > 0]
    picture = Picture(110 + 76 * len(groups) + 6, title, note)
    picture.legend([(COLORS[m], NAMES[m]) for m in COLORS])
    place, _ = scale(max(g["methods"]["fixed"]["stranded"] for g in groups), 5)
    for n, g in enumerate(groups):
        y = 104 + 76 * n
        picture.text(LEFT - 16, y + 34, g["name"], anchor="end")
        for k, method in enumerate(COLORS):
            value, top = g["methods"][method]["stranded"], y + 20 * k
            width = place(value) - LEFT
            if width > 0:
                picture.bar(LEFT, top, width, 16, COLORS[method], f"{NAMES[method]}: {value:.1f}")
            picture.text(LEFT + width + 8, top + 13, f"{value:.1f}" if value else "0")
        picture.line(LEFT, y - 4, LEFT, y + 62, DIM)
    return picture.svg()


def wins(groups, title, note):
    sizes = sorted({g["size"] for g in groups})
    picture = Picture(104 + 52 * len(sizes) + 8, title, note)
    kinds = (("faster", COLORS["ai"], "AI faster"), ("equal", "#5d7488", "Same time"),
             ("slower", COLORS["nearest"], "Nearest gate faster"))
    picture.legend([(color, words) for _, color, words in kinds])
    for n, size in enumerate(sizes):
        y, x = 104 + 52 * n, LEFT
        counts = {k: sum(g[k] for g in groups if g["size"] == size) for k, _, _ in kinds}
        total = sum(counts.values())
        small = []  # Numbers that do not fit inside their part are written at the end.
        picture.text(LEFT - 16, y + 21, f"{size} students", anchor="end")
        for kind, color, words in kinds:
            width = (WIDTH - LEFT - 150) * counts[kind] / total
            if not width:
                continue
            picture.bar(x, y, max(1, width - 2), 32, color, f"{words}: {counts[kind]} of {total}",
                        round_end=False)
            if width > 26:
                picture.text(x + width / 2 - 1, y + 21, counts[kind], 14, "#fff", "middle", 700)
            else:
                small.append(f"{counts[kind]} {'same' if kind == 'equal' else kind}")
            x += width
        picture.text(x + 8, y + 21, ", ".join(small), color=DIM)
    return picture.svg()


def draw_all(summary, folder):
    groups, crowds = summary["groups"], summary["crowds"]
    size = max(g["size"] for g in groups)
    big = [g for g in groups if g["size"] == size]
    about = f"{size} students. Average of {crowds} random crowds. "
    pictures = {
        "time.svg": two_dots(big, "last_out", "When does the last student get out?",
                             about + "Further left is better.", "s", 20),
        "waiting.svg": two_dots(big, "wait_each", "How long is each student held up?",
                                about + "Further left is better.", "s", 5),
        "stranded.svg": left_behind(big, "How many students never get out?",
                                    about + "Fewer is better."),
        "wins.svg": wins(groups, "How often is the AI faster?",
                         f"{crowds} crowds in 5 scenarios for each group size.")}
    for name, svg in pictures.items():
        (folder / name).write_text(svg, encoding="utf-8", newline="\n")
