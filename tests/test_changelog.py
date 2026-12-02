"""CHANGELOG.md has a section for the package's version, first, holding notes (tests/changelog.py holds the form):
before a release, the Unreleased section the next release's notes are written in; in a release's copy, and in
the public copy this repository's scans read (tests/public_copy.py), both stamped, that section with the
version's heading and date. A
release's checks run make full on the copy it would publish, so a release whose changelog lacks its section
stops there, before anything is published. Each check is seen failing on a plant.
"""

import tomllib
from pathlib import Path

import pytest

from changelog import UNRELEASED, heading, notes
from public_copy import public_files

ROOT = Path(__file__).resolve().parents[1]
CHANGELOG = "CHANGELOG.md"
VERSION_SOURCE = "pyproject.toml"


def version(files: dict[str, Path]) -> str:
    return str(tomllib.loads(files[VERSION_SOURCE].read_text())["project"]["version"])


def test_the_changelog_has_its_versions_section() -> None:
    """Unreleased before a release; the version's dated section in a release's copy, whose checks run here too."""
    assert notes((ROOT / CHANGELOG).read_text(), version({VERSION_SOURCE: ROOT / VERSION_SOURCE}))


def test_the_public_copy_has_its_versions_section_dated() -> None:
    files = public_files()
    stamped = version(files)
    assert heading(stamped) != UNRELEASED  # a dated version, as a release stamps
    assert notes(files[CHANGELOG].read_text(), stamped)


def test_a_releases_heading_is_dated_by_its_version() -> None:
    assert heading("2026.12.1.1") == "## [2026.12.1.1] - 2026-12-01"
    assert heading("2027.10.31.12") == "## [2027.10.31.12] - 2027-10-31"
    assert heading("0.1.0") == UNRELEASED


TEXT = f"# Changelog\n\nIntro.\n\n{UNRELEASED}\n\n### Added\n\n- A thing.\n\n## [2026.11.2.1] - 2026-11-02\n\n- Older.\n"
PLANTS = {
    "no section": ("0.1.0", "# Changelog\n\nIntro.\n"),
    "an empty section": ("0.1.0", f"# Changelog\n\n{UNRELEASED}\n\n## [2026.11.2.1] - 2026-11-02\n\n- Older.\n"),
    "the release's section missing": ("2026.12.1.1", TEXT),
    "the release's section not first": ("2026.12.1.1", TEXT.replace(UNRELEASED, "## [2026.11.30.1] - 2026-11-30")),
    "a wrong date": ("2026.12.1.1", TEXT.replace(UNRELEASED, "## [2026.12.1.1] - 2026-12-02")),
    "an unpadded date": ("2026.12.1.1", TEXT.replace(UNRELEASED, "## [2026.12.1.1] - 2026-12-1")),
}


def test_a_section_reads_its_notes() -> None:
    assert notes(TEXT, "0.1.0") == "### Added\n\n- A thing.\n"
    assert notes(TEXT.replace(UNRELEASED, heading("2026.12.1.1")), "2026.12.1.1") == "### Added\n\n- A thing.\n"


@pytest.mark.parametrize("plant", PLANTS)
def test_a_planted_fault_is_found(plant: str) -> None:
    planted_version, text = PLANTS[plant]
    with pytest.raises(SystemExit, match="^changelog: "):
        notes(text, planted_version)
