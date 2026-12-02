"""CITATION.cff, which GitHub's "Cite this repository" and Zenodo's archive of each release read, names the
package's version: its `version` is pyproject.toml's, in this repository and in its public copy, where a
release stamps both (tests/public_copy.py). The citation's name, description and repository are brand
placements, held by tests/test_brand.py; its author's address passes the personal-address scan only as the
maintainer's (tests/test_no_user_data.py).
"""

import tomllib
from pathlib import Path

import yaml

from public_copy import public_files

ROOT = Path(__file__).resolve().parents[1]
CITATION = "CITATION.cff"
VERSION_SOURCE = "pyproject.toml"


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
