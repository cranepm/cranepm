"""Read a project's governance from its repository's GOVERNANCE.md.

The parse rule, one for every file:
- Sections are the level-2 headings `## Purpose`, `## Intent`, `## Objectives` and
  `## Scope` (case-insensitive). Other headings and their text are ignored, and so are
  HTML comments.
- Purpose, Intent and Objectives are lists of statements, one item each, named by a
  statement slug: `- intent-carries. text`, or for an objective
  `- dates-hold. text. Check: how to tell it holds` (the Check part is optional). The
  slug is everything after the bullet up to the first `. `, so a bullet line holding a
  `. ` starts a new item; any other line continues the item before it. Slugs are
  checked by the domain: lowercase letters and digits joined by hyphens, unique across
  all three sections. Each of the three needs at least one statement: a project exists
  only with its purpose, intent and objectives.
- Scope holds what is in as a list of items (`-`, `*` or a number) directly under
  `## Scope`, and the open questions as a list of items under its one subsection,
  `### Open questions`. Any other subsection, and text in Scope that is not an item, is an
  error.

Any other shape fails with a message naming the file.
"""

import re
from pathlib import Path
from typing import Any

from cranepm.cli.inputs import InputError, short
from cranepm.cli.reads import read_text
from cranepm.domain.model import ID_PATTERN, Statement

REQUIRED = ("purpose", "intent", "objectives")  # a project exists only with all three
SECTIONS = (*REQUIRED, "scope")
OPEN_QUESTIONS = "open questions"  # the one subsection of Scope
ITEM = re.compile(r"^\s*(?:[-*]|\d+[.)])\s+(.*)$")
STATEMENT = re.compile(r"^\s*[-*]\s+(.+?)\.\s+(.*)$")
CHECK = re.compile(r"^(.*?)\.?\s+Check:\s*(.*)$")
COMMENT = re.compile(r"<!--.*?-->", re.DOTALL)


def governance_path(text: Any, where: str, home: Path | None = None) -> Path:
    """The pointer's path: absolute, starting with `~` for the home folder, or relative to the data home
    `home`, so a GOVERNANCE.md in the data home is found wherever a clone of it lies."""
    if not isinstance(text, str) or not text:
        raise InputError(f"{where}: governance must be the path to a GOVERNANCE.md")
    if text.startswith("~") or text.startswith("/"):
        return Path(text).expanduser()
    if home is None:
        raise InputError(f"{where}: governance path {text!r} is relative to the data home, and no data home is "
                         "read here")
    return home / text


def read_governance_file(path: Path, where: str) -> dict[str, Any]:
    """The project fields a GOVERNANCE.md gives: purpose, intent, objectives (each holding a statement) and the
    two scope lists."""
    if not path.is_file():
        raise InputError(f"{where}: governance file {short(path)} not found")
    sections = _sections(read_text(path))
    fields: dict[str, Any] = {
        name: _statements(sections.get(name, []), name == "objectives", path, where, f"## {name.title()}")
        for name in REQUIRED
    }
    missing = [f"'## {name.title()}'" for name in REQUIRED if not fields[name]]
    if missing:
        raise InputError(f"{where}: governance file {short(path)} has no {' or '.join(missing)} statement (- a-slug. text); "
                         "a project states its purpose, intent and objectives")
    fields.update(_scope(sections.get("scope", []), path, where))
    return fields


def _sections(text: str) -> dict[str, list[str]]:
    """The lines of each section the parse rule reads, by its name in lowercase, comments removed."""
    sections: dict[str, list[str]] = {}
    current: str | None = None
    for line in COMMENT.sub("", text).splitlines():
        heading = re.match(r"^##\s+(.+?)\s*$", line)
        if heading and not line.startswith("###"):
            name = heading.group(1).strip().lower()
            current = name if name in SECTIONS else None
            if current is not None:
                sections[current] = []
            continue
        if current is not None:
            sections[current].append(line)
    return sections


def statements_in(text: str) -> dict[str, tuple[str, str, str]]:
    """Each statement a GOVERNANCE.md's text holds, by its slug: its section, its text and an objective's check.
    Read leniently, so every version of the file in its history gives its slugs, whatever form it held then:
    a line in Purpose, Intent or Objectives that starts no statement and continues none is passed over."""
    found: dict[str, tuple[str, str, str]] = {}
    for name, lines in _sections(text).items():
        raw: dict[str, str] = {}
        slug = ""
        for line in lines if name in REQUIRED else []:
            match = STATEMENT.match(line)
            if match and ID_PATTERN.match(match.group(1)):
                slug = match.group(1)
                raw[slug] = " ".join(match.group(2).split())
            elif slug and line.strip() and not ITEM.match(line) and not line.startswith("#"):
                raw[slug] = f"{raw[slug]} {' '.join(line.split())}"
            else:
                slug = ""
        for key, words in raw.items():
            check = CHECK.match(words) if name == "objectives" else None
            found[key] = (name, check.group(1).strip(), check.group(2).strip()) if check else (name, words, "")
    return found


def _statements(lines: list[str], objective: bool, path: Path, where: str, section: str) -> list[Statement]:
    raw: list[list[str]] = []
    for line in lines:
        if not line.strip() or line.startswith("#"):
            continue
        match = STATEMENT.match(line)
        if match:
            raw.append([match.group(1), " ".join(match.group(2).split())])
        elif raw:
            raw[-1][1] = f"{raw[-1][1]} {' '.join(line.split())}"
        else:
            raise InputError(f"{where}: governance file {short(path)}: '{section}' must be a list of statements, "
                             "'- a-slug. text'")
    statements = []
    for ident, text in raw:
        check = ""
        if objective:
            found = CHECK.match(text)
            if found:
                text, check = found.group(1).strip(), found.group(2).strip()
        try:
            statements.append(Statement(ident, text, check))
        except ValueError as error:
            raise InputError(f"{where}: governance file {short(path)}: {error}") from error
    return statements


def _items(lines: list[str], path: Path, where: str, section: str) -> list[str]:
    items: list[str] = []
    for line in lines:
        if not line.strip() or line.startswith("#"):
            continue
        match = ITEM.match(line)
        if match:
            items.append(" ".join(match.group(1).split()))
        elif items:
            items[-1] = f"{items[-1]} {' '.join(line.split())}"
        else:
            raise InputError(f"{where}: governance file {short(path)}: '{section}' must be a list of items")
    return items


def _scope(lines: list[str], path: Path, where: str) -> dict[str, list[str]]:
    chunks: dict[str, list[str]] = {"scope_in": [], "scope_open": []}
    current = "scope_in"
    for line in lines:
        sub = re.match(r"^###\s+(.+?)\s*$", line)
        if sub:
            if sub.group(1).strip().lower() != OPEN_QUESTIONS:
                raise InputError(f"{where}: governance file {short(path)}: '## Scope' holds its items directly and allows "
                                 "only '### Open questions', not '### {}'".format(sub.group(1)))
            current = "scope_open"
            continue
        chunks[current].append(line)
    return {key: _items(chunk, path, where, "## Scope") for key, chunk in chunks.items()}
