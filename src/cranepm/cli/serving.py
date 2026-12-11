"""The objectives a project's open tasks serve, against the objectives its GOVERNANCE.md holds.

An open task names at least one objective it serves, each one its nearest project's governance holds
(cranepm/domain/model.py `Task`); a done or cancelled task keeps what it served. A revision of a governance
that retires an objective, or a GOVERNANCE.md changed by hand, a revert or a pull, can leave open tasks
serving objectives the file no longer holds (`off_objectives`): `cranepm governance --revise` names each and
asks which objectives it serves now, re-pointing them from the answers' SERVES_KEY (`Repointing`), and
`cranepm status`, reopening a closed task whose objectives are gone, asks the same (`reopen_problem`).

Each reads the data home's nodes as records alone, never as the loaded state, so it answers while the data
home does not load, which is when it is needed.
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from cranepm import TECHNICAL_NAME
from cranepm.cli.inputs import InputError, short
from cranepm.cli.nodes import NODES_FILE, named
from cranepm.domain.model import OPEN_STATUSES, NodeKind, check_tree

SERVES_KEY = "serves"  # the answers' key that gives an open task the objectives it serves, by its id
OPEN = tuple(str(s) for s in OPEN_STATUSES)


def objectives_in(text: str) -> tuple[str, ...]:
    """The slugs of the objectives a GOVERNANCE.md's text holds, in its order."""
    from cranepm.cli.governance import statements_in
    return tuple(slug for slug, (section, _, _) in statements_in(text).items() if section == "objectives")


def nearest_projects(records: Sequence[Mapping[str, Any]]) -> dict[str, str]:
    """Each group's and task's nearest project, from the records' parent links."""
    kinds = {r["id"]: NodeKind(r["kind"]) for r in records}
    return check_tree(kinds, {r["id"]: r.get("parent") for r in records})[0]


def off_objectives(records: Sequence[Mapping[str, Any]], project: str,
                   objectives: Sequence[str]) -> list[Mapping[str, Any]]:
    """The open tasks whose nearest project is `project` that serve an objective outside `objectives`, or none."""
    nearest = nearest_projects(records)
    return [r for r in records if r["kind"] == "task" and nearest.get(r["id"]) == project and r["status"] in OPEN
            and (not r.get("serves") or any(s not in objectives for s in r["serves"]))]


def answered(raw: Any, where: str) -> dict[str, tuple[str, ...]]:
    """The answers' SERVES_KEY: an object giving each task, by its id, the objectives it serves, a list of slugs."""
    if not isinstance(raw, Mapping) or not all(isinstance(k, str) and isinstance(v, list)
                                               and all(isinstance(s, str) for s in v) for k, v in raw.items()):
        raise InputError(f"{where}: {SERVES_KEY} is an object giving each open task, by its id, the objectives it "
                         'serves: {"<task id>": ["<objective>", ...]}')
    return {ident: tuple(slugs) for ident, slugs in raw.items()}


def _listed(slugs: Sequence[str]) -> str:
    return ", ".join(slugs) if slugs else "none"


@dataclass(frozen=True)
class Repointing:
    """The open tasks of `project` that serve objectives outside `objectives`, the objectives its GOVERNANCE.md
    will hold, and the answers' `given`, checked: `records` with each answered task serving what it was given, and
    each change, the task's record before and after. `changes` is empty when nothing is answered."""

    project: str
    objectives: tuple[str, ...]
    off: tuple[Mapping[str, Any], ...]
    given: Mapping[str, tuple[str, ...]]
    records: tuple[dict[str, Any], ...]
    changes: tuple[tuple[dict[str, Any], dict[str, Any]], ...]

    @property
    def unanswered(self) -> list[Mapping[str, Any]]:
        return [r for r in self.off if r["id"] not in self.given]

    def question(self, retires: bool) -> str:
        """The open tasks to re-point, each with what it serves and what the answers give it, as the person reads
        them; empty when there are none."""
        if not self.off and not self.given:
            return ""
        whose = "the revision retires" if retires else "its GOVERNANCE.md no longer holds"
        off = {r["id"] for r in self.off}
        rows = [r for r in self.records if r["id"] in off or r["id"] in self.given]
        return (f"Open tasks of project {self.project} to serve objectives the file holds, since they serve an "
                f"objective {whose} or none: the answers' {SERVES_KEY} gives each the objectives it serves, "
                f'{{"<task id>": ["<objective>", ...]}}, from {_listed(self.objectives)}. Done and cancelled tasks '
                "keep what they served.\n"
                + "".join(f"- {r['id']}  {r['title']}: serves {_listed(self._before(r['id']))}; "
                          + (f"answered {_listed(self.given[r['id']])}" if r["id"] in self.given else "not yet answered")
                          + "\n" for r in rows))

    def _before(self, ident: str) -> list[str]:
        return next((list(b.get("serves", [])) for b, _ in self.changes if b["id"] == ident),
                    next((list(r.get("serves", [])) for r in self.records if r["id"] == ident), []))

    def traced(self) -> str:
        """Each change, a line, for the commit that records it."""
        return "".join(f"- {a['id']}  {a['title']}: serves {_listed(a['serves'])}; served "
                       f"{_listed(b.get('serves', []))}.\n" for b, a in self.changes)


def repointing(records: Sequence[dict[str, Any]], project: str, objectives: Sequence[str],
               given: Mapping[str, tuple[str, ...]], home: Path | None) -> Repointing:
    """The open tasks of `project` serving objectives outside `objectives`, and the answers' `given` checked and
    made: each names an open task of `project` and one or more of `objectives`, each once. Refused, naming every
    answer that breaks it: a done or cancelled task keeps what it served."""
    label = short(home / NODES_FILE) if home is not None else NODES_FILE
    nearest = nearest_projects(records)
    by_id = {r["id"]: r for r in records}
    problems = []
    for ident, slugs in given.items():
        raw = by_id.get(ident)
        if raw is None or raw["kind"] != "task":
            problems.append(f"{SERVES_KEY} {ident}: no task {ident} in {label}")
        elif nearest.get(ident) != project:
            problems.append(f"{SERVES_KEY} {ident}: {named(raw)} is a task of project {nearest.get(ident)}, not of "
                            f"{project}, whose governance this is")
        elif raw["status"] not in OPEN:
            problems.append(f"{SERVES_KEY} {ident}: {named(raw)} is {raw['status']}, and a done or cancelled task "
                            "keeps what it served")
        elif not slugs or len(set(slugs)) != len(slugs):
            problems.append(f"{SERVES_KEY} {ident}: give the objectives it serves, one or more, each once")
        problems += [f"{SERVES_KEY} {ident}: {slug} is no objective of the file, whose objectives are "
                     f"{_listed(objectives)}" for slug in slugs if slug not in objectives]
    if problems:
        raise InputError("the answers' " + SERVES_KEY + " cannot be written:\n" + "\n".join(problems))
    changes = [(r, {**r, SERVES_KEY: list(given[r["id"]])}) for r in records
               if r["id"] in given and list(r.get(SERVES_KEY, [])) != list(given[r["id"]])]
    after = {b["id"]: a for b, a in changes}
    return Repointing(project, tuple(objectives), tuple(off_objectives(records, project, objectives)), dict(given),
                      tuple(after.get(r["id"], r) for r in records), tuple(changes))


def reopen_problem(home: Path, records: Sequence[Mapping[str, Any]], before: Mapping[str, Any],
                   after: Mapping[str, Any]) -> str | None:
    """Why reopening the closed task `before` as `after` asks for the objectives it serves: it serves an objective
    its nearest project's GOVERNANCE.md no longer holds, or none, naming those it holds and how to give them; None
    when it opens no closed task, serves objectives the file holds, or the file is not read on this machine."""
    if before["status"] in OPEN or after["status"] not in OPEN:
        return None
    project = next((r for r in records if r["id"] == nearest_projects(records).get(after["id"])), None)
    objectives = None if project is None else _objectives_of(project, home)
    if project is None or objectives is None or (after.get(SERVES_KEY)
                                                 and all(s in objectives for s in after[SERVES_KEY])):
        return None
    gone = [s for s in after.get(SERVES_KEY, []) if s not in objectives]
    said = (f"served {_listed(gone)}, which its project {project['id']}'s governance no longer holds" if gone
            else f"serves no objective of its project {project['id']}")
    return (f"{named(after)} {said}; reopened, it serves objectives the governance holds now. Give them with "
            f"{SERVES_KEY}=, `{TECHNICAL_NAME} status {after['id']} {after['status']} {SERVES_KEY}=<objective>,...`, "
            f"from: {_listed(objectives)}")


def _objectives_of(project: Mapping[str, Any], home: Path) -> tuple[str, ...] | None:
    """The objectives the project's GOVERNANCE.md holds, None when its folder is not on this machine or it has
    no governance to read."""
    from cranepm.cli.governance import folder_absent, governance_path
    from cranepm.cli.reads import read_text
    pointer = project.get("governance")
    if not isinstance(pointer, str):
        return None
    path = governance_path(pointer, named(project), home)
    if folder_absent(pointer, path) or not path.is_file():
        return None
    return objectives_in(read_text(path))
