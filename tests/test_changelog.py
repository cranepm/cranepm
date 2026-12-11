"""CHANGELOG.md has a section for the package's version, first, holding notes (tests/changelog.py holds the form):
before a release, the Unreleased section the next release's notes are written in; in a release's copy, and in
the public copy this repository's scans read (tests/public_copy.py), both stamped, that section with the
version's heading and date. A
release's checks run make full on the copy it would publish, so a release whose changelog lacks its section
stops there, before anything is published. Each check is seen failing on a plant. Two branches' entries merge by
union (.gitattributes), so the file checked here is the file that lands; tests/cli/test_merge.py lands two.
Each release the repository's tags mark keeps, under its own heading, the notes it was released with, read from
the tag's changelog, so no release's notes wait under Unreleased for the next release's stamp to announce again.
"""

import re
import tomllib
from pathlib import Path

import pytest

from changelog import DATED, UNRELEASED, heading, kept, notes, sections
from public_copy import public_files
from scratch_git import commit_file, git, new_repo
from session_machine import REPO_ROOT

CHANGELOG = "CHANGELOG.md"
VERSION_SOURCE = "pyproject.toml"
# The subject of a release's tag, or of its commit, `CranePM <version>`: how a tag not named by its version, as a
# source's release tag is, names the public release it marks.
TITLED = re.compile(r"^CranePM (\S+)$")


def version(files: dict[str, Path]) -> str:
    return str(tomllib.loads(files[VERSION_SOURCE].read_text())["project"]["version"])


def test_the_changelog_has_its_versions_section() -> None:
    """Unreleased before a release; the version's dated section in a release's copy, whose checks run here too."""
    assert notes((REPO_ROOT / CHANGELOG).read_text(), version({VERSION_SOURCE: REPO_ROOT / VERSION_SOURCE}))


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


def releases(repo: Path = REPO_ROOT) -> dict[str, str]:
    """Each release a tag of `repo` marks, its version to the notes it was released with: the first section of the
    tag's changelog, Unreleased in a source and dated in a release's copy. A tag marks a release when it is named by
    a dated version, as a release's copy names it, or its subject is the release's title (TITLED)."""
    found = {}
    for line in git(repo, "for-each-ref", "refs/tags", "--format=%(refname:short) %(contents:subject)").splitlines():
        tag, _, subject = line.partition(" ")
        titled = TITLED.match(subject)
        version = tag if DATED.match(tag) else titled[1] if titled is not None else None
        if version is not None and DATED.match(version):
            found[version] = sections(git(repo, "show", f"{tag}:{CHANGELOG}"))[0][1]
    return found


def test_each_release_keeps_the_notes_it_was_released_with() -> None:
    released = releases()
    assert released, "no tag marks a release, so nothing was checked"
    kept((REPO_ROOT / CHANGELOG).read_text(), released)


RELEASED = {"2026.11.2.1": "- Older.\n"}
OLDER = "## [2026.11.2.1] - 2026-11-02\n\n- Older.\n"
KEPT_PLANTS = {
    "a release's entries left under Unreleased": TEXT.replace(OLDER, "").replace("- A thing.\n", "- A thing.\n- Older.\n"),
    "a release's entry under Unreleased as well": TEXT.replace("- A thing.\n", "- A thing.\n- Older.\n"),
    "a new entry under a release's heading": TEXT.replace("- Older.\n", "- Older.\n- Newer.\n"),
}


def test_a_changelog_keeping_each_release_passes() -> None:
    kept(TEXT, RELEASED)


@pytest.mark.parametrize("plant", KEPT_PLANTS)
def test_a_planted_entry_under_the_wrong_heading_is_found(plant: str) -> None:
    with pytest.raises(SystemExit, match="^changelog: "):
        kept(KEPT_PLANTS[plant], RELEASED)


def test_the_tags_name_each_release(tmp_path: Path) -> None:
    """A tag named by its version (a release's copy's) and one whose subject titles it (a source's) both mark a
    release; any other tag marks none."""
    repo = new_repo(tmp_path / "repo", hooks=False)
    commit_file(repo, CHANGELOG, TEXT, "CranePM 2026.11.2.1", hooks=False)
    git(repo, "tag", "2026.11.2.1", hooks=False)
    git(repo, "tag", "-a", "v2.0.0", "-m", "CranePM 2026.11.2.2", hooks=False)
    git(repo, "tag", "-a", "v1.0.0", "-m", "an earlier tag", hooks=False)
    assert releases(repo) == {version: "### Added\n\n- A thing.\n" for version in ("2026.11.2.1", "2026.11.2.2")}
