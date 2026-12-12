"""CHANGELOG.md has a section for the package's version, first (tests/changelog.py holds the form): before a
release, the Unreleased section the next release's notes are written in, which holds none yet once a release has
taken them, and so does the public copy this repository's scans read (tests/public_copy.py), stamped with a
version no release takes; in a release's copy, that section with the version's heading and date, holding notes. A
release's checks run make full on the copy it would publish, so a release whose changelog lacks its section, or
whose section is empty, stops there, before anything is published. Each check is seen failing on a plant. Two branches' entries merge by
union (.gitattributes), so the file checked here is the file that lands; tests/cli/test_merge.py lands two.
Each release the repository's tags mark keeps, under its own heading, the notes it was released with, read from
the tag's changelog, so no release's notes wait under Unreleased for the next release's stamp to announce again;
a release's push heads them so (tests/changelog.py `head`) once the release is public.
"""

import tomllib
from pathlib import Path

import pytest

from changelog import UNRELEASED, head, heading, kept, notes, releases, section
from public_copy import UNRELEASED as SCAN_STAMP, public_files
from scratch_git import commit_file, git, new_repo
from session_machine import REPO_ROOT

CHANGELOG = "CHANGELOG.md"
VERSION_SOURCE = "pyproject.toml"


def version(files: dict[str, Path]) -> str:
    return str(tomllib.loads(files[VERSION_SOURCE].read_text())["project"]["version"])


def opening(text: str, of: str) -> str:
    """The first section's notes for the version `of`: a release's must hold some (`notes`); the section the next
    release's are written in, Unreleased or the scans' stamp of it, may hold none yet (`section`)."""
    return section(text, of) if heading(of) == UNRELEASED or of == SCAN_STAMP else notes(text, of)


def test_the_changelog_has_its_versions_section() -> None:
    """Unreleased before a release; the version's dated section in a release's copy, whose checks run here too."""
    opening((REPO_ROOT / CHANGELOG).read_text(), version({VERSION_SOURCE: REPO_ROOT / VERSION_SOURCE}))


def test_the_public_copy_has_its_versions_section_dated() -> None:
    files = public_files()
    stamped = version(files)
    assert heading(stamped) != UNRELEASED  # a dated version, as a release stamps
    opening(files[CHANGELOG].read_text(), stamped)


def test_only_a_releases_section_must_hold_notes() -> None:
    """Negative control: the section the next release's notes are written in, empty, passes, as Unreleased and as
    the scans' stamp of it; a release's empty section is a plant below."""
    empty = f"# Changelog\n\n{UNRELEASED}\n\n## [2026.11.2.1] - 2026-11-02\n\n- Older.\n"
    assert opening(empty, "0.1.0") == ""
    assert opening(empty.replace(UNRELEASED, heading(SCAN_STAMP)), SCAN_STAMP) == ""
    with pytest.raises(SystemExit, match="holds no notes"):
        opening(empty.replace(UNRELEASED, heading("2026.12.1.1")), "2026.12.1.1")


def test_a_releases_heading_is_dated_by_its_version() -> None:
    assert heading("2026.12.1.1") == "## [2026.12.1.1] - 2026-12-01"
    assert heading("2027.10.31.12") == "## [2027.10.31.12] - 2027-10-31"
    assert heading("0.1.0") == UNRELEASED


TEXT = f"# Changelog\n\nIntro.\n\n{UNRELEASED}\n\n### Added\n\n- A thing.\n\n## [2026.11.2.1] - 2026-11-02\n\n- Older.\n"
PLANTS = {
    "no section": ("0.1.0", "# Changelog\n\nIntro.\n"),
    "a release's empty section": ("2026.12.1.1", TEXT.replace(f"{UNRELEASED}\n\n### Added\n\n- A thing.\n", "## [2026.12.1.1] - 2026-12-01\n")),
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


# A source's changelog after a release built from it: an entry landed since among the released ones, a group of
# entries the release lacks, and the older release below.
LANDED = TEXT.replace("- A thing.\n", "- A thing.\n- Landed since.\n").replace(
    f"\n{OLDER}", f"\n### Fixed\n\n- A fix since.\n\n{OLDER}")
HEADED = (f"# Changelog\n\nIntro.\n\n{UNRELEASED}\n\n### Added\n\n- Landed since.\n\n### Fixed\n\n- A fix since.\n\n"
          f"## [2026.12.1.1] - 2026-12-01\n\n### Added\n\n- A thing.\n\n{OLDER}")
RELEASE_NOTES = "### Added\n\n- A thing.\n"  # TEXT's Unreleased section, as a release built from it took it


def test_a_public_releases_notes_are_headed_below_unreleased() -> None:
    """Its notes, as the source released them, take their own section; Unreleased keeps what landed since, and a
    group of entries left empty goes, so the changelog keeps each release and holds the next one's notes open."""
    released = {**RELEASED, "2026.12.1.1": RELEASE_NOTES}
    alone = head(TEXT, "2026.12.1.1", RELEASE_NOTES)
    assert alone == TEXT.replace(f"{UNRELEASED}\n\n### Added\n\n- A thing.\n\n",
                                 f"{UNRELEASED}\n\n## [2026.12.1.1] - 2026-12-01\n\n### Added\n\n- A thing.\n\n")
    kept(alone, released)
    assert section(alone, "0.1.0") == ""  # Unreleased open, with no notes yet
    assert head(LANDED, "2026.12.1.1", RELEASE_NOTES) == HEADED
    kept(HEADED, released)
    assert section(HEADED, "0.1.0") == "### Added\n\n- Landed since.\n\n### Fixed\n\n- A fix since.\n"


HEAD_PLANTS = {
    "a released entry edited since": (TEXT.replace("- A thing.", "- A thing, edited."), RELEASE_NOTES, "lacks an entry"),
    "no Unreleased section first": (TEXT.replace(UNRELEASED, "## [2026.11.30.1] - 2026-11-30"), RELEASE_NOTES,
                                    "is not headed"),
    "a release with no notes": (TEXT, "", "released with no notes"),
}


@pytest.mark.parametrize("plant", HEAD_PLANTS)
def test_a_planted_fault_stops_the_heading(plant: str) -> None:
    text, released_notes, said = HEAD_PLANTS[plant]
    with pytest.raises(SystemExit, match=f"^changelog: .*{said}"):
        head(text, "2026.12.1.1", released_notes)
