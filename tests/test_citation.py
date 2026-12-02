"""CITATION.cff, which GitHub's "Cite this repository" and Zenodo's archive of each release read, names the
package's version: its `version` is pyproject.toml's, in this repository and in its public copy, where a
release stamps both (tests/public_copy.py). The citation's name, description and repository are brand
placements, held by tests/test_brand.py; its author's address passes the personal-address scan only as the
maintainer's (tests/test_no_user_data.py).

CITATION.cff is also the one home of CranePM's DOI, Zenodo's concept DOI, which names each release Zenodo
archives: its `doi` and its DOI identifier agree, and every Zenodo DOI the README and the manual name is
that one, each read as a reader sees it, the manual's pages with what they include from the README and
each badge's address decoded. Each check is seen failing on a plant.
"""

import os
import re
import tomllib
from pathlib import Path
from urllib.parse import unquote

import pytest

import yaml

from public_copy import public_files

ROOT = Path(__file__).resolve().parents[1]
CITATION = "CITATION.cff"
VERSION_SOURCE = "pyproject.toml"
README = "README.md"
MANUAL = "manual/"  # the manual's pages, each a .md file under it
ZENODO_DOI = re.compile(r"10\.5281/zenodo\.\d+")
INCLUDE = re.compile(r"^```\{include\} (?P<target>\S+)\n(?P<options>(?::[\w-]+: .*\n)*)```", re.MULTILINE)


def version_problems(files: dict[str, Path]) -> list[str]:
    """How CITATION.cff's version differs from the package's, `files` naming each file to where it is read."""
    cited = yaml.safe_load(files[CITATION].read_text()).get("version")
    package = tomllib.loads(files[VERSION_SOURCE].read_text())["project"]["version"]
    if cited != package:
        return [f"{CITATION} names version {cited!r}, {VERSION_SOURCE} {package!r}"]
    return []


def test_the_citation_names_the_packages_version() -> None:
    assert version_problems({name: ROOT / name for name in (CITATION, VERSION_SOURCE)}) == []


def test_the_public_copy_cites_its_stamped_version() -> None:
    assert version_problems(public_files()) == []


def test_plant_a_citation_of_another_version_is_found(tmp_path: Path) -> None:
    files = {name: tmp_path / name for name in (CITATION, VERSION_SOURCE)}
    files[VERSION_SOURCE].write_text((ROOT / VERSION_SOURCE).read_text())
    files[CITATION].write_text((ROOT / CITATION).read_text())
    assert version_problems(files) == []  # the copy agrees before the plant
    package = tomllib.loads(files[VERSION_SOURCE].read_text())["project"]["version"]
    files[CITATION].write_text(files[CITATION].read_text().replace(f'version: "{package}"', 'version: "9.9.9"'))
    assert version_problems(files) == [f"{CITATION} names version '9.9.9', {VERSION_SOURCE} {package!r}"]


def include_target(name: str, match: re.Match[str]) -> str:
    """The path from the root of the file an `{include}` in the page `name` includes."""
    return os.path.normpath(os.path.join(os.path.dirname(name), match["target"]))


def rendered(files: dict[str, Path], name: str) -> str:
    """The text of the page `name` as a reader sees it: each `{include}` replaced by the text it includes,
    between its `start-after` and `end-before` markers, and each address decoded, as a badge's is."""
    text = files[name].read_text()

    def included(match: re.Match[str]) -> str:
        target = include_target(name, match)
        options = dict(re.findall(r"^:([\w-]+): (.*)$", match["options"], re.MULTILINE))
        body = files[target].read_text()
        if "start-after" in options:
            body = body.partition(options["start-after"])[2]
        if "end-before" in options:
            body = body.partition(options["end-before"])[0]
        return body

    return unquote(INCLUDE.sub(included, text))


def doi_problems(files: dict[str, Path]) -> list[str]:
    """How the DOIs that CITATION.cff, the README and the manual name differ from CITATION.cff's `doi`,
    `files` naming each file to where it is read."""
    citation = yaml.safe_load(files[CITATION].read_text())
    doi = citation.get("doi")
    identified = [entry.get("value") for entry in citation.get("identifiers") or [] if entry.get("type") == "doi"]
    problems = [] if identified == [doi] else [f"{CITATION} names doi {doi!r}, its identifiers {identified!r}"]
    pages = [README] + sorted(name for name in files if name.startswith(MANUAL) and name.endswith(".md"))
    named = {page: ZENODO_DOI.findall(rendered(files, page)) for page in pages}
    problems += [f"{page} names DOI {other!r}, {CITATION} {doi!r}"
                 for page in pages for other in sorted(set(named[page])) if other != doi]
    if not named[README]:
        problems.append(f"{README} names no DOI")
    if not any(named[page] for page in pages if page != README):
        problems.append("the manual names no DOI")
    return problems


def cited(root: Path) -> dict[str, Path]:
    """CITATION.cff, the README, the manual's pages and each file they include, by their path from `root`."""
    pages = [path.relative_to(root).as_posix() for path in (root / MANUAL).glob("*.md")]
    names = {CITATION, README, *pages}
    names |= {include_target(page, match) for page in pages for match in INCLUDE.finditer((root / page).read_text())}
    return {name: root / name for name in names}


def test_the_readme_and_the_manual_cite_the_citations_doi() -> None:
    assert doi_problems(cited(ROOT)) == []


def test_the_public_copy_cites_the_citations_doi() -> None:
    assert doi_problems(public_files()) == []


PLANTED_DOI = "10.5281/zenodo.24761367"  # a DOI of one release, the likeliest to be written in the DOI's place


@pytest.fixture
def copy(tmp_path: Path) -> dict[str, Path]:
    """A copy of CITATION.cff, the README and the manual's pages, which agree before any plant."""
    files = {}
    for name, path in cited(ROOT).items():
        (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
        files[name] = tmp_path / name
        files[name].write_text(path.read_text())
    assert doi_problems(files) == []
    return files


def plant(path: Path, old: str, new: str, count: int = -1) -> None:
    text = path.read_text()
    assert old in text
    path.write_text(text.replace(old, new, count))


def concept(files: dict[str, Path]) -> str:
    return str(yaml.safe_load(files[CITATION].read_text())["doi"])


def test_plant_another_doi_in_the_readmes_badge_row_is_found(copy: dict[str, Path]) -> None:
    # the first badge is the row's; its address names the DOI encoded, as shields.io reads it
    doi = concept(copy)
    plant(copy[README], doi.replace("/", "%2F"), PLANTED_DOI.replace("/", "%2F"), 1)
    assert doi_problems(copy) == [f"{README} names DOI {PLANTED_DOI!r}, {CITATION} {doi!r}"]


def test_plant_another_doi_in_the_readmes_citation_is_found_in_the_manual_that_includes_it(
        copy: dict[str, Path]) -> None:
    doi = concept(copy)
    plant(copy[README], f"[{doi}]", f"[{PLANTED_DOI}]")
    assert doi_problems(copy) == [f"{page} names DOI {PLANTED_DOI!r}, {CITATION} {doi!r}"
                                  for page in (README, "manual/index.md")]


def test_plant_another_doi_written_in_a_manual_page_is_found(copy: dict[str, Path]) -> None:
    doi = concept(copy)
    copy["manual/plan.md"].write_text(copy["manual/plan.md"].read_text() + f"\nCite {PLANTED_DOI}.\n")
    assert doi_problems(copy) == [f"manual/plan.md names DOI {PLANTED_DOI!r}, {CITATION} {doi!r}"]


def test_plant_another_doi_as_the_citations_identifier_is_found(copy: dict[str, Path]) -> None:
    doi = concept(copy)
    plant(copy[CITATION], f"value: {doi}", f"value: {PLANTED_DOI}")
    assert doi_problems(copy) == [f"{CITATION} names doi {doi!r}, its identifiers {[PLANTED_DOI]!r}"]


def test_plant_a_manual_that_includes_no_citation_is_found(copy: dict[str, Path]) -> None:
    index = copy["manual/index.md"].read_text()
    plant(copy["manual/index.md"], index[index.index("```{include} ../README.md\n:start-after: <!-- The manual includes the "
                                                     "citation"):], "")
    assert doi_problems(copy) == ["the manual names no DOI"]
