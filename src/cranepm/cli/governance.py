"""Read a project's governance from its repository's GOVERNANCE.md.

The parse rule, one for every file:
- Sections are the level-2 headings `## Purpose`, `## Intent`, `## Objectives` and
  `## Scope` (case-insensitive). Other headings and their text are ignored, and so are
  HTML comments.
- Purpose, Intent and Objectives are lists of statements, one item each, named by a
  statement slug: `- user-intent-carries. text`, or for an objective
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

A project whose pointer names a GOVERNANCE.md in the workspace, in a folder absent from this machine
(`folder_absent`), a repository it never cloned, is not on this machine unless a marker elsewhere in the
workspace names it (cranepm/cli/nodes.py, domain_nodes): its governance is left unread, and the rest of
the project loads from the data home. A GOVERNANCE.md missing from a folder that is here is an error naming it.
"""

import re
from pathlib import Path
from typing import Any

from cranepm.cli.datahome import WORKSPACE_KEY, read_settings
from cranepm.cli.inputs import InputError, short
from cranepm.cli.reads import is_folder, read_text
from cranepm.domain.model import ID_PATTERN, Statement

REQUIRED = ("purpose", "intent", "objectives")  # a project exists only with all three
NOT_ON_THIS_MACHINE = "not on this machine"  # how CranePM marks a project whose governance folder is absent
SECTIONS = (*REQUIRED, "scope")
OPEN_QUESTIONS = "open questions"  # the one subsection of Scope
ITEM = re.compile(r"^\s*(?:[-*]|\d+[.)])\s+(.*)$")
STATEMENT = re.compile(r"^\s*[-*]\s+(.+?)\.\s+(.*)$")
CHECK = re.compile(r"^(.*?)\.?\s+Check:\s*(.*)$")
COMMENT = re.compile(r"<!--.*?-->", re.DOTALL)
WORKSPACE_PREFIX = f"{WORKSPACE_KEY}:"  # a pointer relative to the workspace starts with it


def governance_path(text: Any, where: str, home: Path | None = None, workspace: Path | None = None) -> Path:
    """The pointer's path, in one of its forms (`pointer_text` writes them): relative to the data home `home`, so a
    GOVERNANCE.md in the data home is found wherever a clone of it lies; after WORKSPACE_PREFIX, relative to the
    workspace, `workspace` or else the setting, so a project's GOVERNANCE.md is found wherever the workspace lies
    on each machine, as its places are; or absolute, or starting with `~` for the home folder."""
    if not isinstance(text, str) or not text:
        raise InputError(f"{where}: governance must be the path to a GOVERNANCE.md")
    if text.startswith(WORKSPACE_PREFIX):
        within = text.removeprefix(WORKSPACE_PREFIX)
        if not within or within.startswith(("/", "~")):
            raise InputError(f"{where}: governance path {text!r} names no path within the workspace after "
                             f"{WORKSPACE_PREFIX}, such as {WORKSPACE_PREFIX}code/demo/GOVERNANCE.md")
        folder = workspace if workspace is not None else read_settings().workspace
        if folder is None:
            raise InputError(f"{where}: governance path {text!r} is relative to the workspace, and no workspace is set; "
                             f"set {WORKSPACE_KEY}, the folder places are recorded relative to, in the settings")
        return folder.expanduser() / within
    if text.startswith("~") or text.startswith("/"):
        return Path(text).expanduser()
    if home is None:
        raise InputError(f"{where}: governance path {text!r} is relative to the data home, and no data home is "
                         "read here")
    return home / text


def pointer_text(governance: Path, data_home: Path, workspace: Path | None) -> str:
    """The pointer to `governance` as the project's node records it, the form that holds on every machine:
    relative to the data home when it lies there, so every clone of the data home finds it wherever the clone
    lies; else, when it lies in the workspace, relative to the workspace after WORKSPACE_PREFIX, so it is found
    wherever the workspace lies, as the project's places are; else under the home folder it starts with ~."""
    governance = governance.expanduser().resolve()
    if governance.is_relative_to(data_home.resolve()):
        return governance.relative_to(data_home.resolve()).as_posix()
    if workspace is not None and governance.is_relative_to(workspace.expanduser().resolve()):
        return WORKSPACE_PREFIX + governance.relative_to(workspace.expanduser().resolve()).as_posix()
    home = Path.home().resolve()
    return f"~/{governance.relative_to(home).as_posix()}" if governance.is_relative_to(home) else str(governance)


def recorded_pointer(text: str, data_home: Path, workspace: Path | None) -> str:
    """The pointer `text` as it is recorded (`pointer_text`): one that names a GOVERNANCE.md in the data home or
    the workspace by a path of the home folder or the disk is moved to the form relative to it; every other is
    kept as written."""
    if not text.startswith(("~", "/")):
        return text
    moved = pointer_text(Path(text), data_home, workspace)
    return text if moved.startswith(("~", "/")) else moved


def folder_absent(text: str, path: Path) -> bool:
    """Whether the pointer `text`, resolved to `path`, names a GOVERNANCE.md in the workspace whose folder is absent
    from this machine; the folder's absence is recorded, so its making, a clone arriving, rebuilds the store. A
    pointer in another form never names an absent repository: the data home's is here, and a `~` or absolute one
    is an old form `cranepm fmt` records relative to the workspace."""
    return text.startswith(WORKSPACE_PREFIX) and not path.is_file() and not is_folder(path.parent)


def read_governance_file(path: Path, where: str, text: str | None = None) -> dict[str, Any]:
    """The project fields a GOVERNANCE.md gives: purpose, intent, objectives (each holding a statement) and the
    two scope lists; `text`, when given, is read as the file's, the text a writer is about to write there."""
    if text is None and not path.is_file():
        raise InputError(f"{where}: governance file {short(path)} not found")
    sections = _sections(read_text(path) if text is None else text)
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
