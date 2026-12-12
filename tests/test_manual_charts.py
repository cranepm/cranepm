"""The manual's diagrams are maps: in each Mermaid chart the manual shows, those of its own pages and those it includes
from method/ alike, each node carries a click line, `click <node> href "<page>.html#<id>" "<full label>"`, to the
section that explains its step, `#<id>` alone for a section of the page that shows the chart, as a Markdown link names
one, and the build holds that page and a section of that id, its heading's own link. A chart of manual/ holds its
click lines; a chart included from method/ holds none, the file being the agents' text, and the manual adds its lines
as it includes the file, from their one home on the manual's side, manual/conf.py's CHART_LINKS, so each reaches the
built page. The line's hover text is the node's full label, so a box drawn short reads in full on hover: it holds every
word of the box's label, and the box shows the label or a shortening of it. That each link navigates in a browser, and
that each chart draws its text at the manual's one size within the column, is make manual's (frontend/tests/manual).
Seen failing on a planted anchor no section holds, in a chart of manual/ and in the links of one of method/, on a planted page the build lacks, on
a click line naming no node of its chart, on a node with no click line, in manual/ and in a chart of method/ whose node
the links lack, on a click line that names the page showing its chart, on hover text that lacks a word of its box's
label, on links for a chart or a file the manual does not include, and with manual/conf.py adding no links as it
includes a file.
"""

import html
import re
import runpy
import tomllib
from pathlib import Path

import pytest

from scratch_copy import plant, repository_copy
from session_machine import REPO_ROOT
from test_manual_build import MANUAL, build

CONF = runpy.run_path(str(MANUAL / "conf.py"))
LINKS = Path(CONF["CHART_LINKS"]).name  # the click lines the manual adds to the charts it includes, beside its pages
with_chart_links = CONF["with_chart_links"]

CHART = re.compile(r"^```mermaid\n(.*?)^```$", re.M | re.S)
FRONTMATTER = re.compile(r"\A---\n.*?^---\n", re.M | re.S)  # a chart's own settings, such as its spacing
INCLUDE = re.compile(r"^```\{include\} (?P<path>\S+)$", re.M)
CLICK = re.compile(r'^\s*click (?P<node>\w+) href "(?P<page>[\w-]+\.html)?#(?P<id>[\w-]+)" "(?P<tip>[^"]+)"$')
SUBGRAPH = re.compile(r"^\s*subgraph (\w+)")
NODE = re.compile(r"(\w+)\s*[\[({]")  # a node's id where its shape opens, once quoted labels are taken out
LABELS = re.compile(r'"[^"]*"|\|[^|]*\|')  # node labels and edge labels, whose text names no node
LABELLED = re.compile(r'(\w+)\s*(?:\(\[|\[|\{|\()"(?P<label>[^"]*)"')  # a node with the label its box shows
WORD = re.compile(r"[a-z0-9]+(?:[.-][a-z0-9]+)*")  # a word of a label, a slug or a file's name kept whole
OTHER_LINES = ("click ", "classDef ", "class ", "style ", "linkStyle ", "%%")
SECTION_ID = re.compile(r'<section id="(?P<id>[^"]+)">\s*(?:<span id="[^"]*"></span>)?<h[1-6]>.*?'
                        r'<a class="headerlink" href="#(?P=id)"', re.S)


def charts(pages: Path) -> list[tuple[str, str, str]]:
    """Each chart the manual's pages under `pages` show, by the file that holds it, read from its root, and its
    number there, with the built page that shows it: a page's own, and those of each file it includes, each file read
    once and given the click lines the manual adds as it includes it, from the links beside the pages."""
    root, found, read = pages.parent.resolve(), [], set()
    for page in sorted(pages.glob("*.md")):
        text = page.read_text()
        for source in [page.resolve(), *((page.parent / ref["path"]).resolve() for ref in INCLUDE.finditer(text))]:
            if source in read:
                continue
            read.add(source)
            name, shown = source.relative_to(root).as_posix(), source.read_text()
            if source != page.resolve():
                shown = with_chart_links(shown, name, pages / LINKS)
            found += [(f"{name} chart {number}", f"{page.stem}.html", FRONTMATTER.sub("", chart.group(1)))
                      for number, chart in enumerate(CHART.finditer(shown), 1)]
    return found


def included(pages: Path) -> set[str]:
    """The files the manual's pages under `pages` include, by their paths from the root above `pages`."""
    root = pages.parent.resolve()
    return {(page.parent / ref["path"]).resolve().relative_to(root).as_posix()
            for page in pages.glob("*.md") for ref in INCLUDE.finditer(page.read_text())}


def chart_nodes(chart: str) -> set[str]:
    """The ids of a flowchart's nodes, its groups left out."""
    groups, nodes = set(), set()
    for line in chart.splitlines()[1:]:
        if (group := SUBGRAPH.match(line)) is not None:
            groups.add(group.group(1))
        elif not line.strip().startswith(OTHER_LINES):
            nodes.update(NODE.findall(LABELS.sub("", line)))
    return nodes - groups


def chart_labels(chart: str) -> dict[str, str]:
    """Each node's label as its box shows it, from the line that gives it."""
    labels = {}
    for line in chart.splitlines():
        if not line.strip().startswith((*OTHER_LINES, "subgraph ")):
            for node, label in LABELLED.findall(line):
                labels.setdefault(node, label)
    return labels


def words(text: str) -> set[str]:
    """The words of a label or a hover text, as a reader matches them: lower case, a line break and a possessive
    left out."""
    return set(WORD.findall(text.replace("<br/>", " ").replace("'s", "").lower()))


def section_ids(page: Path) -> set[str]:
    """The id of each section of a built page that its heading's own link gives."""
    return {found["id"] for found in SECTION_ID.finditer(page.read_text())}


def chart_problems(pages: Path, built: Path) -> list[str]:
    """How each chart the manual's pages under `pages` show falls short of a map whose every node links to its
    section in the manual built under `built`, with its full label as its hover text."""
    problems = [f"{LINKS}: links for {name}, which no page of the manual includes"
                for name in sorted(set(tomllib.loads((pages / LINKS).read_text())) - included(pages))]
    for where, shown_on, chart in charts(pages):
        nodes, labels, linked = chart_nodes(chart), chart_labels(chart), set()
        for line in chart.splitlines():
            if not line.strip().startswith("click "):
                continue
            click = CLICK.match(line)
            if click is None:
                problems.append(f"{where}: {line.strip()!r} is not a click line of the form the manual uses")
                continue
            linked.add(click["node"])
            if click["node"] not in nodes:
                problems.append(f"{where}: click line for {click['node']}, which is no node of the chart")
            elif missing := sorted(words(labels.get(click["node"], "")) - words(click["tip"])):
                problems.append(f"{where}: {click['node']}'s hover text {click['tip']!r} lacks "
                                f"{', '.join(missing)} of its label")
            if click["page"] == shown_on:
                problems.append(f"{where}: {click['node']} names {shown_on}, the page showing it; #{click['id']} "
                                "alone links a section of the same page")
            page = built / (click["page"] or shown_on)
            if not page.is_file():
                problems.append(f"{where}: {click['node']} links to {click['page']}, which the build lacks")
            elif click["id"] not in section_ids(page):
                problems.append(f"{where}: {click['node']} links to {click['page'] or shown_on}#{click['id']}, "
                                "no section's heading link")
        problems += [f"{where}: node {node} has no click line" for node in sorted(nodes - linked)]
    return problems


@pytest.fixture(scope="module")
def built(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """The manual as make manual builds it."""
    out = tmp_path_factory.mktemp("built")
    result = build(MANUAL, out)
    assert result.returncode == 0, result.stderr
    return out


@pytest.fixture
def pages(tmp_path: Path, built: Path) -> Path:
    """manual/'s pages, the files they include and the links it adds to them, copied, whose charts are whole maps
    before any plant."""
    root = repository_copy(tmp_path, sorted({*(p.relative_to(REPO_ROOT).as_posix() for p in MANUAL.glob("*.md")),
                                             *included(MANUAL), f"{MANUAL.name}/{LINKS}"}))
    assert chart_problems(root / "manual", built) == []
    return root / "manual"


def test_the_manuals_charts_are_maps_whose_every_link_the_build_holds(built: Path) -> None:
    shown = [where for where, _, _ in charts(MANUAL)]
    assert "manual/why.md chart 1" in shown and "method/decision-method.md chart 2" in shown, shown
    assert chart_problems(MANUAL, built) == []


def test_plant_an_anchor_no_section_holds_is_found(pages: Path, built: Path) -> None:
    plant(pages / "why.md", '"decision-method.html#carried"', '"decision-method.html#carry"')
    assert chart_problems(pages, built) == [
        "manual/why.md chart 1: V links to decision-method.html#carry, no section's heading link"]


def test_plant_an_anchor_no_section_holds_in_a_method_chart_is_found(pages: Path, built: Path) -> None:
    plant(pages / LINKS, '"#weigh"', '"#weight"')
    assert chart_problems(pages, built) == [
        "method/decision-method.md chart 2: S6 links to decision-method.html#weight, no section's heading link"]


def test_the_method_files_charts_hold_no_click_lines_and_the_built_pages_hold_every_one_the_manual_adds(
        built: Path) -> None:
    """The agents read the method files as text; the manual's readers get each link, which the build's include adds."""
    links = tomllib.loads((MANUAL / LINKS).read_text())
    assert set(links) == {"method/working-principles.md", "method/decision-method.md", "method/found-work.md"}
    for name, chart_lines in links.items():
        assert "\n    click " not in (REPO_ROOT / name).read_text(), name
        page = next(page for page in MANUAL.glob("*.md") if f"../{name}" in page.read_text())
        shown = html.unescape((built / f"{page.stem}.html").read_text())
        missing = [line for lines in chart_lines.values() for line in lines.splitlines() if line not in shown]
        assert missing == [], f"{page.stem}.html lacks {name}'s click lines"


def test_plant_a_method_charts_node_the_links_lack_is_found(pages: Path, built: Path) -> None:
    plant(pages.parent / "method" / "found-work.md", '    R --> S\n', '    R --> S\n    R --> Z["A step no link names"]\n')
    assert chart_problems(pages, built) == ["method/found-work.md chart 1: node Z has no click line"]


def test_plant_links_for_a_file_no_page_includes_are_found(pages: Path, built: Path) -> None:
    plant(pages / LINKS, '["method/found-work.md"]', '["method/found.md"]')
    assert chart_problems(pages, built)[0] == f"{LINKS}: links for method/found.md, which no page of the manual includes"


def test_plant_links_for_a_chart_the_file_lacks_are_refused(pages: Path) -> None:
    plant(pages / LINKS, '"chart 4"', '"chart 5"')
    with pytest.raises(ValueError, match=f"^{LINKS} names chart 5 of method/decision-method.md, which has 4 charts$"):
        charts(pages)


def test_plant_a_click_line_naming_the_page_showing_its_chart_is_found(pages: Path, built: Path) -> None:
    plant(pages / "governance.md", 'click ic href "#purpose"', 'click ic href "governance.html#purpose"')
    assert chart_problems(pages, built) == [
        "manual/governance.md chart 1: ic names governance.html, the page showing it; #purpose alone links a section "
        "of the same page"]


def test_plant_a_page_the_build_lacks_is_found(pages: Path, built: Path) -> None:
    plant(pages / "why.md", '"found-work.html#in-scope"', '"found.html#in-scope"')
    assert chart_problems(pages, built) == ["manual/why.md chart 2: F links to found.html, which the build lacks"]


def test_plant_a_click_line_naming_no_node_and_a_node_left_unlinked_are_found(pages: Path, built: Path) -> None:
    plant(pages / "why.md", "click V href", "click Vx href")
    assert chart_problems(pages, built) == ["manual/why.md chart 1: click line for Vx, which is no node of the chart",
                                            "manual/why.md chart 1: node V has no click line"]


def test_plant_hover_text_that_lacks_a_word_of_its_label_is_found(pages: Path, built: Path) -> None:
    plant(pages / "why.md", '#in-scope" "Additional work found?"', '#in-scope" "In scope"')
    assert chart_problems(pages, built) == [
        "manual/why.md chart 2: F's hover text 'In scope' lacks additional, found, work of its label"]
