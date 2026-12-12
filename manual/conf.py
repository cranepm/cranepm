"""Sphinx configuration for CranePM's manual, built by Read the Docs from cranepm/cranepm and
locally by `make manual`. The commands page is generated from CranePM's own argument parser."""

import re
import tomllib
from pathlib import Path

import cranepm.cli.drafts
import sphinxarg.ext
from sphinx.util.docutils import LoggingReporter
from sphinx.util.docutils import new_document as sphinx_new_document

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
# browser draws with mermaid.js from the extension's pinned CDN copy. The theme has no dark mode, so the page states
# it is light: the extension then keeps a light chart, and a light fullscreen view, for a reader whose browser
# prefers dark.
myst_fence_as_directive = ["mermaid"]
mermaid_height = "auto"

# Every chart draws its text at one size, CHART_TEXT_PX, whatever the chart's width. Mermaid lays a chart's labels out
# in the page's text, CHART_LAYOUT_PX, and draws the chart at its natural width (useMaxWidth, below); charts.css scales
# each by their ratio. A chart then fits the column when its natural width times the ratio does: one wider is still
# shrunk to the column by the extension's max-width, its text smaller, and make manual's browser check finds it.
CHART_TEXT_PX = 11
CHART_LAYOUT_PX = 16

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
    # A chart's node links to the section that explains its step by a click line, in the form tests/test_manual_charts.py
    # holds: in the chart, for a chart of manual/, and from CHART_LINKS, for one included from method/. Mermaid's
    # strictest level that keeps such links, strict: it draws each as a link with its hover text, as antiscript and
    # loose do, and runs no script a chart names, as they may; sandbox draws none.
    "securityLevel": "strict",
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
    # Each chart keeps its natural width, which charts.css scales to CHART_TEXT_PX.
    "flowchart": {"subGraphTitleMargin": {"top": 4, "bottom": 24}, "useMaxWidth": False},
    # A flowchart's edge labels take the node text's colour, light, which the white label ground would hide.
    "themeCSS": f".edgeLabel, .edgeLabel p, .edgeLabel span {{ color: {_colours['Navy']}; }}",
}

# The charts the manual includes from method/ are the agents' text there, with no click lines; the manual adds each
# chart's lines from their home on its side, CHART_LINKS, as it includes the file.
CHART_LINKS = Path(__file__).with_name("chart-links.toml")
_MERMAID_FENCE = re.compile(r"^```mermaid\n.*?^```$", re.M | re.S)


def with_chart_links(text: str, source: str, links: Path = CHART_LINKS) -> str:
    """`text`, the file at `source` from the repository's root, with the click lines `links` holds for each of its
    charts written before the chart's closing fence. A chart `links` names that the text lacks is an error."""
    charts = tomllib.loads(links.read_text()).get(source, {})
    fences = list(_MERMAID_FENCE.finditer(text))
    if missing := sorted(set(charts) - {f"chart {number}" for number in range(1, len(fences) + 1)}):
        raise ValueError(f"{links.name} names {', '.join(missing)} of {source}, which has {len(fences)} charts")
    for number, fence in reversed(list(enumerate(fences, 1))):
        if lines := charts.get(f"chart {number}"):
            close = fence.end() - len("```")
            text = text[:close] + "".join(f"    {line}\n" for line in lines.splitlines()) + text[close:]
    return text


def _add_chart_links(app, relative_path, parent_docname, content):
    """MyST's include-read event: the included file's charts with their click lines."""
    source = (Path(app.srcdir) / relative_path).resolve().relative_to(_root).as_posix()
    content[0] = with_chart_links(content[0], source)
# The typeface's files reach the manual from brand/fonts, and their @font-face rules from the dashboard's
# stylesheet, rewritten to the copies beside them in _static, so the charts load Inter offline as the views do.
html_static_path = ["../brand/fonts"]
html_css_files = ["brand-fonts.css", "charts.css"]


def _brand_fonts(app, exception):
    """Writes _static/brand-fonts.css: the dashboard's @font-face rules, and the charts' text in the face, so
    the browser fetches Inter as the page lays out, before mermaid measures the charts' labels."""
    if exception or app.builder.format != "html":
        return
    css = (_root / "frontend/src/styles/global.css").read_text()
    faces = [re.sub(r"url\('[^']*/([^'/]+)'\)", r"url('\1')", face) for face in re.findall(r"@font-face \{[^}]*\}", css)]
    rules = "\n".join(faces + [f".mermaid {{ font-family: {_font_ui}; }}"])
    (Path(app.outdir) / "_static" / "brand-fonts.css").write_text(rules + "\n")


def _chart_size(app, exception):
    """Writes _static/charts.css: each chart in the page's column at its natural width scaled to CHART_TEXT_PX, by a
    rule more specific than the extension's own `pre.mermaid > svg`, which sets the width to the column's. The
    fullscreen view draws its copy outside the column, so the rule leaves it as the extension sets it. The size is
    also given as --chart-text-px, which make manual's browser check reads."""
    if exception or app.builder.format != "html":
        return
    rules = (f":root {{ --chart-text-px: {CHART_TEXT_PX}; }}\n"
             f".rst-content pre.mermaid > svg {{ width: auto; zoom: {CHART_TEXT_PX / CHART_LAYOUT_PX:g}; }}\n"
             # Each chart is set off from the text around it by a frame, the mark's navy at a third of its strength, its
             # padding narrow enough that the widest chart still fits the column inside it.
             f".rst-content pre.mermaid {{ box-sizing: border-box; border: 1px solid {_colours['Navy']}55;"
             f" border-radius: 6px; padding: 12px 6px; text-align: center; background: #FFFFFF; }}\n")
    (Path(app.outdir) / "_static" / "charts.css").write_text(rules)


# Mermaid sizes each box by measuring its label in the face the browser holds when it draws, on the page's load.
# Asking for Inter once the page's stylesheets are in makes the face's load one the page's load waits for, so the
# charts are measured in Inter, never cut to a fallback's width.
_FACE_BEFORE_LOAD = """
document.addEventListener('readystatechange', () => {
  if (document.readyState === 'interactive') document.fonts.load('1em Inter');
});
"""


# sphinx-argparse parses a subcommand's help, description and epilog as documents of their own (render_list), each
# made by the new_document it imports from Sphinx, whose reporter is docutils' default: it prints a message such as
# ":14: (ERROR/3) Unexpected indentation." on stderr, naming no file, and Sphinx never sees it, so -W never fails on
# it. Each such document here reports through Sphinx's logging, as a page's text does, so the help's messages fail
# the build as a page's do.
HELP_SOURCE = "<the help text sphinx-argparse renders>"


def _reported_document(source_path, settings=None):
    """sphinx-argparse's document, reporting through Sphinx's logging."""
    document = sphinx_new_document(source_path or HELP_SOURCE, settings)
    document.reporter = LoggingReporter(document["source"])
    return document


if not hasattr(sphinxarg.ext, "new_document"):
    raise ImportError("sphinxarg.ext no longer makes its documents by new_document; manual/conf.py reroutes their messages")
sphinxarg.ext.new_document = _reported_document

# cranepm governance's help ends with the drafts folder as the machine showing it resolves it (cranepm.cli.drafts.said).
# The commands page is read on every machine, so it names the folder by its rule. Every build of it then reads the
# same text, whatever the builder's folders are called; a folder whose name ends in "_" would otherwise be read as a
# reStructuredText reference, an error. The build replaces it in setup, which a reader of this file's names, such as
# tests/test_manual_build.py, never runs.
if not hasattr(cranepm.cli.drafts, "shown_folder"):
    raise ImportError("cranepm.cli.drafts no longer shows the drafts folder by shown_folder; manual/conf.py replaces it")


def setup(app):
    cranepm.cli.drafts.shown_folder = lambda: cranepm.cli.drafts.FOLDER_RULE
    app.add_js_file(None, body="document.documentElement.dataset.theme = 'light';")
    app.add_js_file(None, body=_FACE_BEFORE_LOAD)
    app.connect("build-finished", _brand_fonts)
    app.connect("build-finished", _chart_size)
    app.connect("include-read", _add_chart_links)
