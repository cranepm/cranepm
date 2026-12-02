"""Outline the wordmark into every lockup: the name, set in FACE with its kerning, written as paths.

The name is brand/README.md's (Name), set by HarfBuzz at CAP_HEIGHT on each lockup's baseline. Only the
wordmark's group in each file is rewritten, with the canvas widened or narrowed to the new word; the
crane's paths stay as they are. A change of typeface is FACE and one rerun, `make brand`, which then
renders the social preview from the new lockup. `--check` writes nothing and lists each file a rerun
would change, exiting 1 if any (tests/test_wordmark.py).

Needs uharfbuzz, and brotli to read woff2 (the dev extra in pyproject.toml).
"""

import io
import re
import sys
from pathlib import Path

import uharfbuzz as hb
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

# The wordmark's typeface (brand/README.md, Files): Inter Medium, from @fontsource/inter 5.3.0.
FACE = "fonts/inter-latin-500-normal.woff2"
# The capitals' height in the lockups' units, the mark's scale: Inter Medium's, as V9 set it.
CAP_HEIGHT = 77.12

# Each lockup's word: its left edge or centring, its baseline, and the space the canvas keeps to its
# right, as V9 laid them out. A stacked lockup centres the word and the crane (270 wide) on the canvas.
LAYOUTS = {
    "wordmark": {"x": 10.0, "baseline": 86, "right": 11.0},
    "horizontal": {"x": 280.0, "baseline": 190, "right": 25.0},
    "stacked": {"margin": 16.5, "baseline": 384, "mark": 270.0},
}
VARIANTS = ("dark", "light", "mono-dark", "mono-light")


def display_name(root: Path) -> str:
    row = re.search(r"^\| Name \| ([^,|]+)", (root / "README.md").read_text(), re.M)
    if row is None:
        raise SystemExit("brand/README.md: no Name row")
    return row.group(1).strip()


def outline(font_file: Path, word: str) -> tuple[str, float, str]:
    """The word's outline as SVG path data, origin on the baseline at the pen's start; its advance; the face's name."""
    font = TTFont(font_file)
    font.flavor = None  # HarfBuzz reads the uncompressed font
    data = io.BytesIO()
    font.save(data)
    buffer = hb.Buffer()
    buffer.add_str(word)
    buffer.guess_segment_properties()
    hb.shape(hb.Font(hb.Face(data.getvalue())), buffer, {"kern": True, "liga": True})
    scale = CAP_HEIGHT / font["OS/2"].sCapHeight
    glyphs, order = font.getGlyphSet(), font.getGlyphOrder()
    pen, x = SVGPathPen(glyphs), 0
    for info, position in zip(buffer.glyph_infos, buffer.glyph_positions):
        dx, dy = (x + position.x_offset) * scale, -position.y_offset * scale
        glyphs[order[info.codepoint]].draw(TransformPen(pen, (scale, 0, 0, -scale, dx, dy)))
        x += position.x_advance
    return pen.getCommands(), x * scale, font["name"].getDebugName(4)


def number(value: float) -> str:
    return f"{value:.3f}".rstrip("0").rstrip(".")


def relaid(svg: str, layout: str, path: str, advance: float, face: str) -> str:
    """The lockup with its word replaced, its canvas fitted to the word, and its description naming the face."""
    spec = LAYOUTS[layout]
    groups = list(re.finditer(r'<g transform="translate\(([\d.]+) ([\d.]+)\)">(.*?)</g>', svg, re.S))
    word = groups[-1]
    fill = re.search(r'fill="([^"]+)"', word.group(3)).group(1)
    height = re.search(r'height="([\d.]+)"', svg).group(1)
    if layout == "stacked":
        width = round(advance + 2 * spec["margin"])
        x = (width - advance) / 2
        mark = groups[0]
        svg = (svg[: mark.start(1)] + number((width - spec["mark"]) / 2) + svg[mark.end(1):])
        word = list(re.finditer(r'<g transform="translate\(([\d.]+) ([\d.]+)\)">(.*?)</g>', svg, re.S))[-1]
    else:
        x = spec["x"]
        width = round(x + advance + spec["right"])
    new = f'<g transform="translate({number(x)} {spec["baseline"]})"><path fill="{fill}" d="{path}"/></g>'
    svg = svg[: word.start()] + new + svg[word.end():]
    svg = re.sub(r'width="[\d.]+" height="[\d.]+" viewBox="0 0 [\d.]+ [\d.]+"',
                 f'width="{width}" height="{height}" viewBox="0 0 {width} {height}"', svg, count=1)
    desc = f"{face} outlined wordmark" if layout == "wordmark" else f"V9 traced mark with {face} outlined wordmark"
    return re.sub(r'<desc id="desc">[^<]*</desc>', f'<desc id="desc">{desc}</desc>', svg, count=1)


def lockups(root: Path) -> dict[Path, str]:
    """Each lockup file and its text as a rerun writes it."""
    path, advance, face = outline(root / FACE, display_name(root))
    out = {}
    for layout in LAYOUTS:
        for variant in VARIANTS:
            file = root / "svg" / f"{layout}-{variant}.svg"
            out[file] = relaid(file.read_text(), layout, path, advance, face)
    return out


def main(argv: list[str]) -> int:
    check = "--check" in argv
    args = [a for a in argv if a != "--check"]
    root = Path(args[0]) if args else Path(__file__).resolve().parent
    changed = [file for file, text in lockups(root).items() if file.read_text() != text]
    if check:
        for file in changed:
            print(f"{file.relative_to(root)}: differs from its outline in {FACE}")
        return 1 if changed else 0
    for file, text in lockups(root).items():
        file.write_text(text)
    print(f"outlined {display_name(root)} from {FACE} into {len(LAYOUTS) * len(VARIANTS)} lockups; {len(changed)} changed")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
