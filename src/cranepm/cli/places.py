"""Places and markers: the places check and the nearest marker.

A place is a folder under the workspace, recorded in its project file as its path relative to the
workspace. Each place holds a marker, the file `.cranepm`, naming its project in its one required key, and,
in a repository whose decisions are recorded in the decision record's form (cranepm/cli/decisions.py), two
more, and, in a place whose branches `cranepm merge` lands, a third and a fourth (MARKER_KEYS):

    project = "<id>"
    principles = "<path>"    the place's principles brief, relative to the place, whose principles and kinds
                             a decision's record may name beside the working principles'
    cutover = "<commit>"     the repository's first commit in the decision record's form; the commits before
                             it are read in the older form
    check = "<command>"      the command that must pass on a branch before `cranepm merge` lands it, run by the
                             shell in the place (cranepm/cli/merge.py)
    exhaustive = "<command>" the place's exhaustive tier, which `cranepm merge` runs once after a run given
                             several branches lands any, on the main branch as the run left it

The project file and the marker are two records of one link. `cranepm load` searches the workspace for
markers (never inside `.git`, `node_modules` or a linked git worktree, which hold no place),
reconciles them with the places each project expects, and reports each disagreement; it never blocks
the load. The reconcile itself (`reconcile`) reads no files, so its rules are tested apart from the
search. It also reports each place whose git config names a commit template that is not there
(`stale_templates`), as when the place's folder moved after `cranepm onboard` wrote the template's
absolute path, so `git commit` with no message fails until onboarding sets the path again.
"""

import os
import re
import subprocess
import tomllib
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

from cranepm import TECHNICAL_NAME
from cranepm.cli.datahome import WORKSPACE_KEY, data_home_env
from cranepm.cli.inputs import short
from cranepm.domain.model import Project

MARKER = f".{TECHNICAL_NAME}"
NEVER_SEARCHED = {".git", "node_modules"}
PROJECT_KEY, PRINCIPLES_KEY, CUTOVER_KEY, CHECK_KEY = "project", "principles", "cutover", "check"
EXHAUSTIVE_KEY = "exhaustive"
MARKER_KEYS = (PROJECT_KEY, PRINCIPLES_KEY, CUTOVER_KEY, CHECK_KEY, EXHAUSTIVE_KEY)  # every key a marker may hold
GOVERNANCE_FILE = "GOVERNANCE.md"


@dataclass(frozen=True)
class Marker:
    """A marker found at `place` (relative to the workspace). `project` is the id it names, or None
    when it names none; `principles`, `cutover`, `check` and `exhaustive` the values of those keys, when it holds them; `other_keys`
    the keys it holds outside MARKER_KEYS; `problem` says why it could not be read, when it could not."""

    place: str
    project: str | None
    other_keys: tuple[str, ...] = ()
    problem: str = ""
    principles: str | None = None
    cutover: str | None = None
    check: str | None = None
    exhaustive: str | None = None


def marker_text(project: str) -> str:
    """The marker naming `project`: its one key."""
    return f'project = "{project}"\n'


_PROJECT_LINE = re.compile(rf"^[ \t]*\"?{PROJECT_KEY}\"?[ \t]*=.*(\n|$)", re.M)


def marked(text: str | None, project: str) -> str | None:
    """Marker `text` naming `project`, every other key it holds kept: `text` itself when it names `project`, its project
    key set when it names none, and marker_text(project) when there is no marker or it cannot be read as TOML, since
    it then holds no key to keep. None when its project key cannot be set keeping the others, as when its value
    spans lines."""
    if text is None:
        return marker_text(project)
    try:
        data = tomllib.loads(text)
    except tomllib.TOMLDecodeError:
        return marker_text(project)
    if data.get(PROJECT_KEY) == project:
        return text
    made = marker_text(project) + (_PROJECT_LINE.sub("", text, count=1) if PROJECT_KEY in data else text)
    try:
        return made if tomllib.loads(made) == {**data, PROJECT_KEY: project} else None
    except tomllib.TOMLDecodeError:
        return None


def read_marker(path: Path, place: str) -> Marker:
    """The marker file at `path`, found at `place`."""
    try:
        data = tomllib.loads(path.read_text())
    except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError) as error:
        return Marker(place, None, problem=f"cannot be read as TOML ({error})")
    project = data.get(PROJECT_KEY)
    other = tuple(sorted(k for k in data if k not in MARKER_KEYS))
    given = {k: data[k] for k in MARKER_KEYS[1:] if isinstance(data.get(k), str) and data[k]}
    return Marker(place, project if isinstance(project, str) and project else None, other, **given)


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
        if MARKER in files:
            place = Path(folder).relative_to(workspace).as_posix()
            found.append(read_marker(Path(folder) / MARKER, place))
    return sorted(found, key=lambda m: m.place)


def nearest_marker(start: Path) -> tuple[Path, Marker] | None:
    """The marker in `start` or the nearest folder above it, with the folder that holds it."""
    for folder in (start, *start.parents):
        path = folder / MARKER
        if path.is_file():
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
        where = f"marker {_marker_path(marker.place)}"
        if marker.problem:
            findings.append(f"{where} {marker.problem}")
        elif marker.project is None:
            findings.append(f"{where} names no project; a marker holds project = \"<id>\"")
        elif marker.project not in by_id:
            findings.append(f"{where} names project {marker.project}, which is not in CranePM")
        if marker.other_keys:
            findings.append(f"{where} holds {', '.join(marker.other_keys)}; a marker holds "
                            f"{', '.join(MARKER_KEYS)} alone")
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
    return reconcile(projects, find_markers(workspace), existing, workspace) + stale_templates(projects, existing,
                                                                                              workspace)


def stale_templates(projects: Iterable[Project], existing: set[str], workspace: Path) -> list[str]:
    """Each place in `existing` whose repository's own git config names a commit template that is not a file, with the
    onboarding that sets it again; a template two places of one repository share is named once, at the first place.
    The places' configs are read at once, one git each (`_template`)."""
    from concurrent.futures import ThreadPoolExecutor
    held = [(project.id, place) for project in sorted(projects, key=lambda p: p.id)
            for place in sorted(set(project.places) & existing)]
    with ThreadPoolExecutor() as pool:
        templates = list(pool.map(lambda pair: _template(workspace / pair[1]), held))
    findings: list[str] = []
    named: set[Path] = set()
    for (project, place), template in zip(held, templates):
        if template is None or template.is_file() or template in named:
            continue
        named.add(template)
        findings.append(f"project {project}: place {place} names the commit template {short(template)}, which is "
                        f"missing, so git commit with no message fails (a moved folder); "
                        f"`{TECHNICAL_NAME} onboard {short(workspace / place)} --project {project}` sets it again")
    return findings


def _template(folder: Path) -> Path | None:
    """The commit template `folder`'s repository's own git config names, or None when it is no repository or names
    none. git runs with none of the variables a hook's git sets (`data_home_env`), so it reads this config."""
    found = subprocess.run(["git", "-C", str(folder), "config", "--local", "--type=path", "--get", "commit.template"],
                           capture_output=True, text=True, env=data_home_env())
    value = found.stdout.strip()
    return folder / value if found.returncode == 0 and value else None  # an absolute value stands as it is


def _names(marker: Marker | None) -> str | None:
    return None if marker is None else marker.project


def _marker_path(place: str) -> str:
    return MARKER if place == "." else f"{place}/{MARKER}"


def _governance(project: Project, workspace: Path) -> list[str]:
    pointer = Path(project.governance_path)
    folders = [workspace / place for place in project.places]
    if pointer.name == GOVERNANCE_FILE and any(pointer.is_relative_to(f) for f in folders):
        return []
    return [f"project {project.id}: governance pointer {short(pointer)} is not a {GOVERNANCE_FILE} in one of its places "
            f"({', '.join(project.places) or 'none'})"]
