"""`cranepm roadmap <project>`: a project's public roadmap, its groups as one Markdown table, for a page the project
publishes.

    cranepm roadmap <project> [--page <file.md>] [--data-date <instant>] [--db <store>]

The roadmap holds the project's own groups only, those whose nearest project it is and which are not archived, each
before the groups inside it, siblings by their scheduled start and then by title. A row gives the group's path of
titles, its status, derived from the tasks beneath it as the schedule derives it, and its purpose, the group's own
one-line description in the plan, its one home. Nothing else of the plan reaches it: no task's title or text, and no
id of any node, the project's and the groups' included.

The roadmap is published text, so it refuses to be written, naming each cause, when a group states no purpose or one
of more than a line, or when a title or purpose it would publish holds any of what stays private: a node id of the
plan or a saved baseline's id, in either case and inside longer text, as the no-user-data scan finds one; a path
into the home folder, written from `/` or from `~`; or a place of any project, by its path under the workspace or the
name of the repository that holds it (`private_names`). The plan is changed where the cause lies, with
`cranepm edit`, and the roadmap made again.

With `--page`, the table replaces what the page holds between its two markers (`BEGIN` and `END`), each on a line of
its own, once, in that order, and the rest of the page stays as it was; without, it is printed.
"""

import re
from collections import defaultdict
from collections.abc import Iterable
from pathlib import Path

from cranepm.cli.status import SAID
from cranepm.domain.model import Group, State
from cranepm.engine.schedule import Schedule

BEGIN, END = "<!-- BEGIN GENERATED ROADMAP -->", "<!-- END GENERATED ROADMAP -->"
HEADER = ("| Group | Status | Description |", "|---|---|---|")
HOME_PATH = re.compile(r"(?<![\w.])~/|\$HOME\b")


class RoadmapError(ValueError):
    """A roadmap that cannot be written: an id that names no project, published text that would carry what stays
    private, or a page without its markers."""


def private_names(state: State, workspace: Path | None) -> set[str]:
    """The names of the projects' places that stay private, lowercase: each place's path under the workspace, its
    absolute path, and the name of the repository holding it, the nearest folder at or above it under the workspace
    that holds `.git`, or the place's own folder name where none is on this machine."""
    names = set()
    for project in state.projects:
        for place in project.places:
            names.add(place.lower())
            if workspace is None:
                names.add(Path(place).name.lower())
                continue
            folder = workspace / place
            names.add(folder.as_posix().lower())
            repository = next((f for f in (folder, *folder.parents)
                               if f.is_relative_to(workspace) and f != workspace and (f / ".git").exists()), folder)
            names.add(repository.name.lower())
    return {name for name in names if name}


def ordered(groups: Iterable[Group], schedule: Schedule) -> list[tuple[Group, list[str]]]:
    """`groups`, each before the groups inside it, siblings by scheduled start and then title, each with its path of
    titles from the outermost of `groups`."""
    groups = list(groups)
    ids = {g.id for g in groups}
    inside = defaultdict(list)
    for g in groups:
        inside[g.parent if g.parent in ids else None].append(g)
    found: list[tuple[Group, list[str]]] = []

    def key(group: Group) -> tuple[bool, float, str]:
        start = schedule.tasks[group.id].start
        return start is None, 0.0 if start is None else start.timestamp(), group.title

    def walk(parent: str | None, path: list[str]) -> None:
        for g in sorted(inside[parent], key=key):
            found.append((g, [*path, g.title]))
            walk(g.id, [*path, g.title])

    walk(None, [])
    return found


def cell(text: str) -> str:
    """`text` as a Markdown table cell shows it: on one line, with the characters a table or a page reads escaped."""
    text = " ".join(text.split())
    for raw, safe in (("\\", "\\\\"), ("|", "\\|"), ("<", "&lt;"), ("*", "\\*"), ("_", "\\_")):
        text = text.replace(raw, safe)
    return text


def problems(rows: list[tuple[Group, list[str]]], ids: set[str], private: set[str]) -> list[str]:
    """Why each row cannot be published, a line each, naming the group by id, as the plan does: `ids` are the ids
    no text may hold, `private` the places' names."""
    found = []
    home = Path.home().as_posix().lower()
    for group, _ in rows:
        purpose = group.purpose or ""
        if not purpose.strip():
            found.append(f"group {group.id} ({group.title}) states no purpose, its public description")
        elif "\n" in purpose.strip():
            found.append(f"group {group.id} ({group.title}): its purpose is more than one line")
        for field, text in (("title", group.title), ("purpose", purpose)):
            lowered = text.lower()
            held = sorted({i for i in ids if i in lowered})
            held += sorted({n for n in private if n in lowered})
            if home in lowered or HOME_PATH.search(text):
                held.append("a path into the home folder")
            if held:
                found.append(f"group {group.id} ({group.title}): its {field} holds {', '.join(held)}, which stays private")
    return found


def roadmap(state: State, schedule: Schedule, project: str, ids: set[str], private: set[str]) -> str:
    """The roadmap table of `project` (the module's docstring), refused with every cause at once."""
    if not any(p.id == project for p in state.projects):
        raise RoadmapError(f"no project {project} in the plan")
    groups = [g for g in state.groups if state.project_of[g.id] == project and g.id not in state.archived]
    rows = ordered(groups, schedule)
    refused = problems(rows, ids, private)
    if refused:
        raise RoadmapError("the roadmap would publish what it must not; change the plan, then make it again:\n"
                           + "\n".join(refused))
    lines = [*HEADER, *(f"| {cell(' › '.join(path))} | {SAID[schedule.tasks[g.id].status.value]} | {cell(g.purpose or '')} |"
                        for g, path in rows)]
    return "\n".join(lines) + "\n"


def into_page(page: Path, table: str) -> str:
    """The text of `page` with `table` between its markers, refused when the page lacks either, holds one twice or
    holds them out of order."""
    lines = page.read_text().splitlines(keepends=True)
    marks = {mark: [i for i, line in enumerate(lines) if line.strip() == mark] for mark in (BEGIN, END)}
    if len(marks[BEGIN]) != 1 or len(marks[END]) != 1 or marks[BEGIN][0] > marks[END][0]:
        raise RoadmapError(f"{page} must hold the line {BEGIN} once and, after it, the line {END} once")
    begin, end = marks[BEGIN][0], marks[END][0]
    return "".join([*lines[:begin + 1], table, *lines[end:]])
