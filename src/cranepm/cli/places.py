"""Places and markers: the places check and the nearest marker.

A place is a folder under the workspace, recorded in its project file as its path relative to the
workspace. Each place holds a marker, the file `.cranepm`, naming its project in one key:

    project = "<id>"

The project file and the marker are two records of one link. `cranepm load` searches the workspace for
markers (never inside `.git`, `node_modules` or a linked git worktree, which hold no place),
reconciles them with the places each project expects, and reports each disagreement; it never blocks
the load. The reconcile itself (`reconcile`) reads no files, so its rules are tested apart from the
search.

A place marked before the rename holds the marker under its old name, `.cpm` (OLD_MARKER). It is read
as the marker wherever the current one is absent, so a place nobody has onboarded again keeps its
project, and `cranepm onboard` moves it to the current name. The reading goes once no place holds
the old name.
"""

import os
import tomllib
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

from cranepm import TECHNICAL_NAME
from cranepm.cli.datahome import WORKSPACE_KEY
from cranepm.cli.inputs import short
from cranepm.domain.model import Project

MARKER = f".{TECHNICAL_NAME}"
OLD_MARKER = ".cpm"  # read where MARKER is absent, until no place holds it (module docstring)
NEVER_SEARCHED = {".git", "node_modules"}
GOVERNANCE_FILE = "GOVERNANCE.md"


@dataclass(frozen=True)
class Marker:
    """A marker found at `place` (relative to the workspace). `project` is the id it names, or None
    when it names none; `other_keys` are the keys it holds beside `project`; `problem` says why
    it could not be read, when it could not."""

    place: str
    project: str | None
    other_keys: tuple[str, ...] = ()
    problem: str = ""
    name: str = MARKER


def marker_text(project: str) -> str:
    """The marker naming `project`: its one key."""
    return f'project = "{project}"\n'


def read_marker(path: Path, place: str) -> Marker:
    """The marker file at `path`, found at `place`."""
    try:
        data = tomllib.loads(path.read_text())
    except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError) as error:
        return Marker(place, None, problem=f"cannot be read as TOML ({error})", name=path.name)
    project = data.get("project")
    other = tuple(sorted(k for k in data if k != "project"))
    if not isinstance(project, str) or not project:
        return Marker(place, None, other, name=path.name)
    return Marker(place, project, other, name=path.name)


def marker_file(folder: Path) -> Path | None:
    """The marker file in `folder`: MARKER, else one under OLD_MARKER; None when it holds neither."""
    for name in (MARKER, OLD_MARKER):
        if (folder / name).is_file():
            return folder / name
    return None


def is_linked_worktree(folder: Path) -> bool:
    """Whether `folder` is a linked git worktree: a copy of a repository checked out for a branch,
    whose tracked marker repeats the repository's own place. Its `.git` is a file naming a folder
    under the repository's `.git/worktrees`; a submodule's `.git` file names `.git/modules`, and a
    submodule, a repository of its own, may be a place."""
    dotgit = folder / ".git"
    if not dotgit.is_file():
        return False
    try:
        text = dotgit.read_text()
    except (OSError, UnicodeDecodeError):
        return False
    return text.startswith("gitdir:") and Path(text.removeprefix("gitdir:").strip()).parent.name == "worktrees"


def find_markers(workspace: Path) -> list[Marker]:
    """Every marker under `workspace`, by place."""
    found = []
    for folder, folders, files in os.walk(workspace):
        if is_linked_worktree(Path(folder)):
            folders[:] = []
            continue
        folders[:] = sorted(f for f in folders if f not in NEVER_SEARCHED)
        name = MARKER if MARKER in files else OLD_MARKER if OLD_MARKER in files else None
        if name is not None:
            place = Path(folder).relative_to(workspace).as_posix()
            found.append(read_marker(Path(folder) / name, place))
    return sorted(found, key=lambda m: m.place)


def nearest_marker(start: Path) -> tuple[Path, Marker] | None:
    """The marker in `start` or the nearest folder above it, with the folder that holds it."""
    for folder in (start, *start.parents):
        path = marker_file(folder)
        if path is not None:
            return folder, read_marker(path, str(folder))
    return None


def reconcile(projects: Iterable[Project], markers: Iterable[Marker], existing: set[str],
              workspace: Path) -> list[str]:
    """Each disagreement between the markers found and the places the projects expect, one line each.

    `existing` holds the expected places that are folders under `workspace`. A project's governance
    pointer must name a GOVERNANCE.md inside one of its places."""
    projects = list(projects)
    by_id = {p.id: p for p in projects}
    at_place = {m.place: m for m in markers}
    findings: list[str] = []
    for marker in at_place.values():
        where = f"marker {_marker_path(marker.place, marker.name)}"
        if marker.problem:
            findings.append(f"{where} {marker.problem}")
        elif marker.project is None:
            findings.append(f"{where} names no project; a marker holds project = \"<id>\"")
        elif marker.project not in by_id:
            findings.append(f"{where} names project {marker.project}, which is not in CranePM")
        if marker.other_keys:
            findings.append(f"{where} holds {', '.join(marker.other_keys)} beside project; "
                            "a marker holds project alone")
        owner = by_id.get(marker.project or "")
        if owner is not None and marker.place not in owner.places:
            unmarked = [p for p in owner.places if _names(at_place.get(p)) != owner.id]
            expected = ", ".join(unmarked or owner.places) or "no places"
            findings.append(f"project {owner.id}: marker at {marker.place} names it, but it expects {expected} "
                            "(a new or moved place)")
    for project in sorted(projects, key=lambda p: p.id):
        for place in project.places:
            marker = at_place.get(place)
            if place not in existing:
                findings.append(f"project {project.id}: expected place {place} is missing")
            elif marker is None:
                findings.append(f"project {project.id}: expected place {place} has no marker")
            elif marker.project is not None and marker.project != project.id:
                findings.append(f"project {project.id}: expected place {place} has a marker naming "
                                f"{marker.project}")
        findings += _governance(project, workspace)
    return findings


def check_places(projects: Iterable[Project], workspace: Path | None) -> list[str]:
    """The places check: search `workspace` for markers and reconcile them with the expected places. With no
    workspace set, nothing is searched and the one finding says where to set it."""
    projects = list(projects)
    if workspace is None:
        return [f"no workspace is set, so no place was checked; set {WORKSPACE_KEY}, the folder places are "
                "recorded relative to, in the settings"]
    if not workspace.is_dir():
        return [f"the workspace {short(workspace)} is not a folder; no marker was searched for", *reconcile(projects, [], set(), workspace)]
    expected = {place for p in projects for place in p.places}
    existing = {place for place in expected if (workspace / place).is_dir()}
    return reconcile(projects, find_markers(workspace), existing, workspace)


def _names(marker: Marker | None) -> str | None:
    return None if marker is None else marker.project


def _marker_path(place: str, name: str) -> str:
    return name if place == "." else f"{place}/{name}"


def _governance(project: Project, workspace: Path) -> list[str]:
    pointer = Path(project.governance_path)
    folders = [workspace / place for place in project.places]
    if pointer.name == GOVERNANCE_FILE and any(pointer.is_relative_to(f) for f in folders):
        return []
    return [f"project {project.id}: governance pointer {short(pointer)} is not a {GOVERNANCE_FILE} in one of its places "
            f"({', '.join(project.places) or 'none'})"]
