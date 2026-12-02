"""CHANGELOG.md's section for the package's version, its notes: the one home of the changelog's form. The release
workflow (.github/workflows/release.yml) prints a release's notes with it before anything is published, and makes
them the GitHub Release's, which Zenodo archives; tests/test_changelog.py holds the form in make full.

    python tests/changelog.py <version>

The changelog follows Keep a Changelog (https://keepachangelog.com/en/1.1.0/). Its first section is the one the
next release's notes are written in, headed UNRELEASED until a release stamps it with the version: a release's
version, YYYY.M.D.N, names its date, so its heading is `## [<version>] - <YYYY-MM-DD>` (`heading`). A package
whose version has that form has its section first; any other version, the source's before a release, has the
Unreleased section first. Standard library only: the release workflow runs it with Python alone.
"""

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CHANGELOG = ROOT / "CHANGELOG.md"
UNRELEASED = "## [Unreleased]"
DATED = re.compile(r"^(?P<year>\d{4})\.(?P<month>\d{1,2})\.(?P<day>\d{1,2})\.\d+$")  # a release's version form
SECTION = re.compile(r"^## ", re.M)


def heading(version: str) -> str:
    """The heading of `version`'s section: the release's, dated by its version, or UNRELEASED for any other."""
    dated = DATED.match(version)
    if dated is None:
        return UNRELEASED
    return f"## [{version}] - {dated['year']}-{int(dated['month']):02d}-{int(dated['day']):02d}"


def notes(text: str, version: str) -> str:
    """The notes of `version`'s section, which must be the changelog `text`'s first and hold some; otherwise
    SystemExit, naming what the changelog holds instead."""
    sections = SECTION.split(text)[1:]
    if not sections:
        raise SystemExit(f"changelog: no section; the first must be headed {heading(version)!r}")
    first, _, body = ("## " + sections[0]).partition("\n")
    if first.rstrip() != heading(version):
        raise SystemExit(f"changelog: the first section is headed {first.rstrip()!r}, not {heading(version)!r}")
    if not body.strip():
        raise SystemExit(f"changelog: the section {heading(version)!r} holds no notes")
    return body.strip() + "\n"


def main(argv: list[str]) -> None:
    if len(argv) != 1:
        raise SystemExit("usage: python tests/changelog.py <version>")
    sys.stdout.write(notes(CHANGELOG.read_text(), argv[0]))


if __name__ == "__main__":
    main(sys.argv[1:])
