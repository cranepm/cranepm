"""CHANGELOG.md's section for the package's version, its notes: the one home of the changelog's form. The release
workflow (.github/workflows/release.yml) prints a release's notes with it before anything is published, and makes
them the GitHub Release's, which Zenodo archives; tests/test_changelog.py holds the form in make full, and
a release's push heads its notes with it (`head`) once the release is public.

    python tests/changelog.py <version>

The changelog follows Keep a Changelog (https://keepachangelog.com/en/1.1.0/). Its first section is the one the
next release's notes are written in, headed UNRELEASED until a release stamps it with the version: a release's
version, YYYY.M.D.N, names its date, so its heading is `## [<version>] - <YYYY-MM-DD>` (`heading`). A package
whose version has that form has its section first, holding notes (`notes`); any other version, the source's before
a release, has the Unreleased section first, which may hold none yet, as it does once a release has taken its
notes (`section`). A release's section, once released, keeps the notes it was released with, and its entries
appear under no other heading (`kept`), since a release's stamp heads only the first section: a released entry left
under Unreleased would be announced again by the next release. A source's changelog takes a public release's notes
out of its Unreleased section into their own section below it (`head`). The releases a repository holds are those
its tags mark (`releases`). Standard library only: the release workflow runs it with Python alone.
"""

import re
import subprocess
import sys
from pathlib import Path
from session_machine import REPO_ROOT

CHANGELOG = REPO_ROOT / "CHANGELOG.md"
UNRELEASED = "## [Unreleased]"
DATED = re.compile(r"^(?P<year>\d{4})\.(?P<month>\d{1,2})\.(?P<day>\d{1,2})\.\d+$")  # a release's version form
SECTION = re.compile(r"^## ", re.M)
SUBSECTION = re.compile(r"^(?=### )", re.M)  # where a section's group of entries, such as `### Added`, starts
ENTRY = re.compile(r"^- .*?(?=^- |^#|\Z)", re.M | re.S)  # one entry of a section, to the next entry or heading
# The subject of a release's tag, or of its commit, `CranePM <version>`: how a tag not named by its version, as a
# source's release tag is, names the public release it marks.
TITLED = re.compile(r"^CranePM (\S+)$")


def heading(version: str) -> str:
    """The heading of `version`'s section: the release's, dated by its version, or UNRELEASED for any other."""
    dated = DATED.match(version)
    if dated is None:
        return UNRELEASED
    return f"## [{version}] - {dated['year']}-{int(dated['month']):02d}-{int(dated['day']):02d}"


def section(text: str, version: str) -> str:
    """The notes of `version`'s section, which must be the changelog `text`'s first, empty where it holds none;
    otherwise SystemExit, naming what the changelog holds instead."""
    found = sections(text)
    if not found:
        raise SystemExit(f"changelog: no section; the first must be headed {heading(version)!r}")
    first, body = found[0]
    if first != heading(version):
        raise SystemExit(f"changelog: the first section is headed {first!r}, not {heading(version)!r}")
    return body


def notes(text: str, version: str) -> str:
    """The notes of `version`'s section, as `section` reads them, which must hold some; otherwise SystemExit."""
    body = section(text, version)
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


def head(text: str, version: str, released_notes: str) -> str:
    """The changelog `text` with the release `version`'s notes, `released_notes`, the Unreleased section of the
    source it was released from, in their own section after the Unreleased one, which keeps every entry it holds
    besides them and drops a group of entries left empty; otherwise SystemExit, where a released entry is not in
    the Unreleased section as it was released, and so would be announced again, or the result breaks `kept`."""
    if not released_notes:
        raise SystemExit(f"changelog: {version} was released with no notes")
    found = SECTION.search(text)
    if found is None or not text[found.start():].startswith(UNRELEASED + "\n"):
        raise SystemExit(f"changelog: the first section is not headed {UNRELEASED!r}")
    preamble, rest = text[:found.start()], text[found.start() + len(UNRELEASED) + 1:]
    following = SECTION.search(rest)
    body, older = (rest[:following.start()], rest[following.start():]) if following else (rest, "")
    for entry in ENTRY.findall(released_notes):
        if entry.strip() not in body:
            raise SystemExit(f"changelog: {UNRELEASED!r} lacks an entry {version} was released with: "
                             f"{entry.splitlines()[0]!r}")
        line = entry.strip() + "\n"
        body = body.replace(line if line in body else entry.strip(), "", 1)
    groups = [re.sub(r"\n{3,}", "\n\n", group.strip()) for group in SUBSECTION.split(body)]
    left = "\n\n".join(group for group in groups if group and not (group.startswith("### ") and "\n" not in group))
    headed = (f"{preamble}{UNRELEASED}\n\n" + (f"{left}\n\n" if left else "") + f"{heading(version)}\n\n{released_notes}"
              + (f"\n{older}" if older else ""))
    kept(headed, {version: released_notes})
    return headed


def releases(repo: Path = REPO_ROOT) -> dict[str, str]:
    """Each release a tag of `repo` marks, its version to the notes it was released with: the first section of the
    tag's changelog, Unreleased in a source and dated in a release's copy. A tag marks a release when it is named by
    a dated version, as a release's copy names it, or its subject is the release's title (TITLED)."""
    def git(*args: str) -> str:
        return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, check=True).stdout

    found = {}
    for line in git("for-each-ref", "refs/tags", "--format=%(refname:short) %(contents:subject)").splitlines():
        tag, _, subject = line.partition(" ")
        titled = TITLED.match(subject)
        version = tag if DATED.match(tag) else titled[1] if titled is not None else None
        if version is not None and DATED.match(version):
            found[version] = sections(git("show", f"{tag}:{CHANGELOG.name}"))[0][1]
    return found


def main(argv: list[str]) -> None:
    if len(argv) != 1:
        raise SystemExit("usage: python tests/changelog.py <version>")
    sys.stdout.write(notes(CHANGELOG.read_text(), argv[0]))


if __name__ == "__main__":
    main(sys.argv[1:])
