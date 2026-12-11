"""CHANGELOG.md's section for the package's version, its notes: the one home of the changelog's form. The release
workflow (.github/workflows/release.yml) prints a release's notes with it before anything is published, and makes
them the GitHub Release's, which Zenodo archives; tests/test_changelog.py holds the form in make full.

    python tests/changelog.py <version>

The changelog follows Keep a Changelog (https://keepachangelog.com/en/1.1.0/). Its first section is the one the
next release's notes are written in, headed UNRELEASED until a release stamps it with the version: a release's
version, YYYY.M.D.N, names its date, so its heading is `## [<version>] - <YYYY-MM-DD>` (`heading`). A package
whose version has that form has its section first; any other version, the source's before a release, has the
Unreleased section first. A release's section, once released, keeps the notes it was released with, and its entries
appear under no other heading (`kept`), since a release's stamp heads only the first section: a released entry left
under Unreleased would be announced again by the next release. Standard library only: the release workflow runs it
with Python alone.
"""

import re
import sys
from pathlib import Path
from session_machine import REPO_ROOT

CHANGELOG = REPO_ROOT / "CHANGELOG.md"
UNRELEASED = "## [Unreleased]"
DATED = re.compile(r"^(?P<year>\d{4})\.(?P<month>\d{1,2})\.(?P<day>\d{1,2})\.\d+$")  # a release's version form
SECTION = re.compile(r"^## ", re.M)
ENTRY = re.compile(r"^- .*?(?=^- |^#|\Z)", re.M | re.S)  # one entry of a section, to the next entry or heading


def heading(version: str) -> str:
    """The heading of `version`'s section: the release's, dated by its version, or UNRELEASED for any other."""
    dated = DATED.match(version)
    if dated is None:
        return UNRELEASED
    return f"## [{version}] - {dated['year']}-{int(dated['month']):02d}-{int(dated['day']):02d}"


def notes(text: str, version: str) -> str:
    """The notes of `version`'s section, which must be the changelog `text`'s first and hold some; otherwise
    SystemExit, naming what the changelog holds instead."""
    found = sections(text)
    if not found:
        raise SystemExit(f"changelog: no section; the first must be headed {heading(version)!r}")
    first, body = found[0]
    if first != heading(version):
        raise SystemExit(f"changelog: the first section is headed {first!r}, not {heading(version)!r}")
    if not body:
        raise SystemExit(f"changelog: the section {heading(version)!r} holds no notes")
    return body


def sections(text: str) -> list[tuple[str, str]]:
    """Each section of the changelog `text`, in order: its heading, and its notes, empty where it holds none."""
    found = []
    for section in SECTION.split(text)[1:]:
        first, _, body = ("## " + section).partition("\n")
        found.append((first.rstrip(), body.strip() + "\n" if body.strip() else ""))
    return found


def kept(text: str, released: dict[str, str]) -> None:
    """Each release of `released`, its version to the notes it was released with, keeps its section in the changelog
    `text`, holding those notes, and none of its entries stands under another heading; otherwise SystemExit, naming
    the release and where its notes went."""
    found = sections(text)
    by_heading = dict(found)
    for version, released_notes in released.items():
        own = heading(version)
        if own not in by_heading:
            raise SystemExit(f"changelog: no section {own!r}, for the notes {version} was released with")
        if by_heading[own] != released_notes:
            raise SystemExit(f"changelog: the section {own!r} differs from the notes {version} was released with")
        for entry in ENTRY.findall(released_notes):
            for other, body in found:
                if other != own and entry.strip() in body:
                    raise SystemExit(f"changelog: {other!r} holds an entry {version} was released with: "
                                     f"{entry.splitlines()[0]!r}")


def main(argv: list[str]) -> None:
    if len(argv) != 1:
        raise SystemExit("usage: python tests/changelog.py <version>")
    sys.stdout.write(notes(CHANGELOG.read_text(), argv[0]))


if __name__ == "__main__":
    main(sys.argv[1:])
