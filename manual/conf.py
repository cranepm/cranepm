"""Sphinx configuration for CranePM's manual, built by Read the Docs from cranepm/cranepm and
locally by `make manual`. The commands page is generated from CranePM's own argument parser."""

import re
from pathlib import Path

project = "CranePM"
extensions = ["myst_parser", "sphinxarg.ext", "sphinxcontrib.mermaid"]
source_suffix = {".md": "markdown"}
exclude_patterns = ["_build"]
html_theme = "sphinx_rtd_theme"
# The brand from brand/, the assets' one home, which the build copies into the manual: the horizontal
# lockup heads the sidebar, on the navy the mark's dark files stand on, and the crane is the favicon.
html_logo = "../brand/svg/horizontal-dark.svg"
html_favicon = "../brand/icons/favicon.ico"
_root = Path(__file__).parents[1]
# The footer's copyright, from the LICENSE's copyright line, the one home of its holder and year.
copyright = re.search(r"^Copyright \(c\) (.+)$", (_root / "LICENSE").read_text(), re.M).group(1)
# The brand colours by name, from the brand guide's Colours table, their one home.
_colours = dict(re.findall(r"^\| (\w[\w ]*) \| `(#[0-9A-Fa-f]{6})` \|", (_root / "brand" / "README.md").read_text(), re.M))
html_theme_options = {"logo_only": True, "style_nav_header_background": _colours["Navy"]}
myst_heading_anchors = 3

# Every ```mermaid fence, as GitHub renders it, becomes sphinxcontrib-mermaid's directive, which the reader's
# browser draws with mermaid.js from the extension's pinned CDN copy, each chart fitting the column's width
# as GitHub fits it. The theme has no dark mode, so the page states it is light: the extension then keeps a
# light chart, and a light fullscreen view, for a reader whose browser prefers dark.
myst_fence_as_directive = ["mermaid"]
mermaid_height = "auto"

# The charts in CranePM's look: mermaid's base theme in the brand colours and the dashboard's typeface, both read
# from their one home, so a change of either reaches the charts on a rebuild. Nodes are navy with light text,
# lines and labels navy, and every group the same pale gold, so gold marks no node, path or kind apart.
# The page is light (setup, below), so one theme serves both of the extension's slots.
_font_ui = re.search(r"^\s*--font-ui: ([^;]+);$", (_root / "frontend/src/styles/variables.css").read_text(), re.M).group(1)


def _tint(colour: str, share: float) -> str:
    """The colour mixed with white, `share` of it, as hex."""
    rgb = [int(colour[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(255 - share * (255 - v)):02X}" for v in rgb)


mermaid_light_theme = mermaid_dark_theme = "base"
mermaid_init_config = {
    "startOnLoad": False,
    "themeVariables": {
        "fontFamily": _font_ui,
        "background": "#FFFFFF",
        "primaryColor": _colours["Navy"],
        "mainBkg": _colours["Navy"],
        "nodeBorder": _colours["Navy"],
        "primaryBorderColor": _colours["Navy"],
        "primaryTextColor": _colours["Neutral light"],
        "nodeTextColor": _colours["Neutral light"],
        "lineColor": _colours["Navy"],
        "textColor": _colours["Navy"],
        "edgeLabelBackground": "#FFFFFF",
        "clusterBkg": _tint(_colours["Gold"], 0.18),
        "clusterBorder": _colours["Navy"],
        "titleColor": _colours["Navy"],
    },
    # A group's title wraps to two lines in the column; the margin below it keeps the second line off the boxes.
    "flowchart": {"subGraphTitleMargin": {"top": 4, "bottom": 24}},
    # A flowchart's edge labels take the node text's colour, light, which the white label ground would hide.
    "themeCSS": f".edgeLabel, .edgeLabel p, .edgeLabel span {{ color: {_colours['Navy']}; }}",
}
# The typeface's files reach the manual from brand/fonts, and their @font-face rules from the dashboard's
# stylesheet, rewritten to the copies beside them in _static, so the charts load Inter offline as the views do.
html_static_path = ["../brand/fonts"]
html_css_files = ["brand-fonts.css"]


def _brand_fonts(app, exception):
    """Writes _static/brand-fonts.css: the dashboard's @font-face rules, and the charts' text in the face, so
    the browser fetches Inter as the page lays out, before mermaid measures the charts' labels."""
    if exception or app.builder.format != "html":
        return
    css = (_root / "frontend/src/styles/global.css").read_text()
    faces = [re.sub(r"url\('[^']*/([^'/]+)'\)", r"url('\1')", face) for face in re.findall(r"@font-face \{[^}]*\}", css)]
    rules = "\n".join(faces + [f".mermaid {{ font-family: {_font_ui}; }}"])
    (Path(app.outdir) / "_static" / "brand-fonts.css").write_text(rules + "\n")


# Mermaid sizes each box by measuring its label in the face the browser holds when it draws, on the page's load.
# Asking for Inter once the page's stylesheets are in makes the face's load one the page's load waits for, so the
# charts are measured in Inter, never cut to a fallback's width.
_FACE_BEFORE_LOAD = """
document.addEventListener('readystatechange', () => {
  if (document.readyState === 'interactive') document.fonts.load('1em Inter');
});
"""


def setup(app):
    app.add_js_file(None, body="document.documentElement.dataset.theme = 'light';")
    app.add_js_file(None, body=_FACE_BEFORE_LOAD)
    app.connect("build-finished", _brand_fonts)
