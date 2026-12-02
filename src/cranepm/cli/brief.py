"""The `cranepm brief` text: what one task, group or project is for, when it runs, and what it depends on.

A task or group brief shows its header and its WHEN section as label-value rows, one field to a row,
each label padded so the colons align (`rows`); the other sections keep their own forms: WHY's prose,
DONE WHEN's text and the lists of what it waits on, what waits on it and its children.

A task not started names the command that starts it (START_COMMAND), which the commit convention
asks for before the work's first edit (docs/SPEC.md section 7).

Archived work (`State.archived`: a node that carries the archived flag, and every node beneath one)
is left out of what a brief lists, as the views leave it out, unless the brief is asked with
`archived`, or of an archived node itself, which is then briefed whole; a line says how many archived
items were left out and the flag that shows them (ARCHIVED_HINT). Totals the engine computes (a
project's percent complete and finish, a group's rolled-up dates) stay as computed, as the views show
them.

A brief is derived every time from the stored inputs and one engine run at the data date; it
persists nothing. Times are shown in the display zone, a setting (default America/New_York), which
the CLI builds and passes in.
"""

import math
from collections.abc import Callable, Iterable
from datetime import datetime, tzinfo

from cranepm import TECHNICAL_NAME
from cranepm.cli.inputs import short
from cranepm.domain.model import Group, Project, State, Status, Task
from cranepm.engine.critical_path import natural_key
from cranepm.engine.schedule import Schedule


START_COMMAND = TECHNICAL_NAME + " status {id} " + Status.IN_PROGRESS.value


ARCHIVED_FLAG = "--archived"
ARCHIVED_HINT = "{count} left out; " + ARCHIVED_FLAG + " shows them"


def left_out(state: State, subject: str | None, archived: bool) -> frozenset[str]:
    """The archived nodes left out of a report about `subject` (None: the whole plan): none when asked with
    `archived`, or when the subject is archived itself and so asked for by name."""
    return frozenset() if archived or subject in state.archived else state.archived


def archived_hint(count: int) -> list[str]:
    """The line saying how many archived items a report left out, after a blank line; none when it left
    out none."""
    noun = "archived item" if count == 1 else "archived items"
    return ["", ARCHIVED_HINT.format(count=f"{count} {noun}")] if count else []


class BriefError(ValueError):
    """An id the brief cannot resolve: it names no node, or not the kind asked for."""


def number(value: float) -> str:
    """Hours, float or percent without trailing zeros: 8, 4.5, 0.25, -1 (rounded to two places)."""
    text = f"{round(value, 2):.2f}".rstrip("0").rstrip(".")
    return "0" if text in ("-0", "") else text


def hours(value: float | None) -> str:
    return "none" if value is None else f"{number(value)} h"


def when(value: datetime | None, zone: tzinfo) -> str:
    """An instant in the display zone: `Mon 2026-11-16 15:00 EST`."""
    return "none" if value is None else value.astimezone(zone).strftime("%a %Y-%m-%d %H:%M %Z")


def yes(value: bool) -> str:
    return "yes" if value else "no"


ROW_SEPARATOR = " : "


def rows(fields: Iterable[tuple[str, str]]) -> list[str]:
    """Label-value rows, one field to a row, each label padded to the widest so the colons align:
    `Status    : not_started`."""
    fields = list(fields)
    width = max(len(label) for label, _ in fields)
    return [label.ljust(width) + ROW_SEPARATOR + value for label, value in fields]


class _Index:
    """Lookups over the state: tasks, groups, projects, children and successors."""

    def __init__(self, state: State) -> None:
        self.state = state
        self.tasks = {t.id: t for t in state.tasks}
        self.groups = {g.id: g for g in state.groups}
        self.projects = {p.id: p for p in state.projects}
        self.children: dict[str, list[Task | Group]] = {}
        self.successors: dict[str, list[tuple[Task, float]]] = {}
        for node in (*state.groups, *state.tasks):
            self.children.setdefault(node.parent, []).append(node)
        for task in state.tasks:
            for dependency in task.dependencies:
                self.successors.setdefault(dependency.predecessor, []).append((task, dependency.lag_hours))
        for listed in self.children.values():
            listed.sort(key=lambda n: natural_key(n.id))
        self.subprojects: dict[str, list[Project]] = {}
        for project in state.projects:
            if project.parent is not None:
                self.subprojects.setdefault(project.parent, []).append(project)
        for pairs in self.successors.values():
            pairs.sort(key=lambda pair: natural_key(pair[0].id))

    def beneath(self, ident: str) -> list[Task | Group | Project]:
        """The nodes whose parent `ident` is, in natural id order: its groups and tasks, and the projects
        it is a parent of."""
        nodes: list[Task | Group | Project] = [*self.children.get(ident, []), *self.subprojects.get(ident, [])]
        return sorted(nodes, key=lambda n: natural_key(n.id))

    def title(self, ident: str) -> str:
        node = self.tasks.get(ident) or self.groups.get(ident) or self.projects.get(ident)
        return "" if node is None else node.title

    def through_predecessors(self, task: Task) -> list[str]:
        """The predecessors a cancelled task passes through to, past further cancelled ones."""
        return self._through(task, lambda t: [d.predecessor for d in t.dependencies])

    def through_successors(self, task: Task) -> list[str]:
        """The successors a cancelled task passes through to, past further cancelled ones."""
        return self._through(task, lambda t: [s.id for s, _ in self.successors.get(t.id, [])])

    def _through(self, task: Task, step: Callable[[Task], Iterable[str]]) -> list[str]:
        found: set[str] = set()
        seen = {task.id}
        frontier = list(step(task))
        while frontier:
            ident = frontier.pop()
            if ident in seen or ident not in self.tasks:
                continue
            seen.add(ident)
            if self.tasks[ident].status is Status.CANCELLED:
                frontier.extend(step(self.tasks[ident]))
            else:
                found.add(ident)
        return sorted(found, key=natural_key)



def resolve(state: State, ident: str, *, as_task: bool = False, as_project: bool = False,
            store: str = "the store") -> str:
    """The kind of the node `ident` names: "task", "group" or "project". `as_task` asks for a task or a
    group, `as_project` for a project. `store` names the store in errors. Every id is unique across
    all nodes, so an id names one or none."""
    if not state.tasks and not state.groups and not state.projects:
        raise BriefError(f"{store} is empty; load inputs first with `cranepm load`")
    kind = ("task" if any(t.id == ident for t in state.tasks) else
            "group" if any(g.id == ident for g in state.groups) else
            "project" if any(p.id == ident for p in state.projects) else None)
    if as_task and kind not in ("task", "group"):
        raise BriefError(f"no task or group {ident} in {store}")
    if as_project and kind != "project":
        raise BriefError(f"no project {ident} in {store}")
    if kind is None:
        raise BriefError(f"no task, group or project {ident} in {store}")
    return kind


def task_brief(state: State, schedule: Schedule, ident: str, zone: tzinfo, archived: bool = False) -> str:
    """The brief of one task or group, as text. Its project is its nearest project, and its parent is
    named when it is a group. Archived predecessors and successors are left out unless `archived`."""
    index = _Index(state)
    hidden = left_out(state, ident, archived)
    if ident in index.groups:
        return _group_brief(index, schedule, index.groups[ident], zone, hidden)
    task = index.tasks[ident]
    computed = schedule.tasks[ident]
    project = index.projects[state.project_of[ident]]
    parent = index.groups.get(task.parent)
    float_hours = computed.total_float_hours

    remaining = "none" if task.remaining_hours is None else number(task.remaining_hours)
    header = [("Project", f"{project.id}  {project.title}"), ("Status", computed.status.value),
              ("Owner", task.owner), ("Type", task.type), ("Hours", number(computed.hours)),
              ("Remaining", remaining)]
    if computed.status is Status.NOT_STARTED:
        header.append(("To start", START_COMMAND.format(id=task.id)))
    if parent is not None:
        header.append(("Parent", f"{parent.id}  {parent.title}"))
    lines = [f"{task.id}  {task.title}", *rows(header)]

    lines += ["", "WHY", f"Purpose: {task.purpose}", f"Goal ({project.id}): {project.goal}"]
    objectives = {o.id: o for o in project.objectives}
    lines += ([f"Serves: {ident}. {objectives[ident].text}" for ident in task.serves if ident in objectives]
              or ["Serves: none"])
    if parent is not None and parent.purpose is not None:
        lines.append(f"Parent purpose ({parent.id}): {parent.purpose}")

    lines += ["", "DONE WHEN", task.acceptance_criteria]

    own = "none" if task.deadline is None else f"{task.deadline.kind.value} {when(task.deadline.at, zone)}"
    binding = "none"
    if computed.binding_deadline is not None:
        bound = index.tasks[computed.binding_deadline]
        if bound.deadline is not None:
            binding = (f"{bound.id}  {bound.title}  {bound.deadline.kind.value} "
                       f"{when(bound.deadline.at, zone)}")
    lines += ["", f"WHEN (data date {when(schedule.data_date, zone)})",
              *rows([("Start", when(computed.start, zone)),
                     ("Finish", when(computed.finish, zone)),
                     ("Late finish", when(computed.late_finish, zone)),
                     ("Float", hours(float_hours)),
                     ("Critical", yes(computed.critical)),
                     ("Ready", yes(computed.ready)),
                     ("Deadline", own),
                     ("Binding deadline", binding),
                     ("Start no earlier than", when(task.start_no_earlier_than, zone))])]

    dependencies = [d for d in task.dependencies if d.predecessor not in hidden]
    successors = [(s, lag) for s, lag in index.successors.get(ident, []) if s.id not in hidden]
    dropped = len(task.dependencies) - len(dependencies) + len(index.successors.get(ident, [])) - len(successors)
    if dependencies:
        lines += ["", "WAITS ON"]
        for dependency in sorted(dependencies, key=lambda d: natural_key(d.predecessor)):
            predecessor = index.tasks.get(dependency.predecessor)
            if predecessor is None:
                continue
            done = schedule.tasks[predecessor.id]
            lines.append(f"- {predecessor.id}  {predecessor.title}  [{done.status.value}]  "
                         f"finish {when(done.finish, zone)}  lag {hours(dependency.lag_hours)}")
            if done.status is Status.CANCELLED:
                lines.append(f"  Passes through to: {_listed(index.through_predecessors(predecessor))}")
            else:
                lines.append(f"  Purpose: {predecessor.purpose}")
                lines.append(f"  Done when: {predecessor.acceptance_criteria}")

    if successors:
        lines += ["", "WAITED ON BY"]
        for successor, lag in successors:
            later = schedule.tasks[successor.id]
            lines.append(f"- {successor.id}  {successor.title}  [{later.status.value}]  "
                         f"start {when(later.start, zone)}  lag {hours(lag)}")
            if later.status is Status.CANCELLED:
                lines.append(f"  Passes through to: {_listed(index.through_successors(successor))}")
            else:
                lines.append(f"  Purpose: {successor.purpose}")
    lines += archived_hint(dropped)
    return "\n".join(lines) + "\n"


def _group_brief(index: _Index, schedule: Schedule, group: Group, zone: tzinfo, hidden: frozenset[str]) -> str:
    """The brief of one group: what it groups and why, its rolled-up state and its children, those in
    `hidden` left out. A group carries no owner, type, criteria or constraint of its own."""
    computed = schedule.tasks[group.id]
    project = index.projects[index.state.project_of[group.id]]
    parent = index.groups.get(group.parent)
    header = [("Project", f"{project.id}  {project.title}"), ("Status", computed.status.value),
              ("Hours", number(computed.hours))]
    if parent is not None:
        header.append(("Parent", f"{parent.id}  {parent.title}"))
    lines = [f"{group.id}  {group.title}  (group)", *rows(header)]
    lines += ["", "WHY", f"Purpose: {group.purpose or 'none'}", f"Goal ({project.id}): {project.goal}"]
    lines += ["", f"WHEN (data date {when(schedule.data_date, zone)})",
              *rows([("Start", when(computed.start, zone)),
                     ("Finish", when(computed.finish, zone)),
                     ("Late finish", when(computed.late_finish, zone)),
                     ("Critical", yes(computed.critical)),
                     ("Ready", yes(computed.ready))])]
    successors = [(s, lag) for s, lag in index.successors.get(group.id, []) if s.id not in hidden]
    children = [c for c in index.children.get(group.id, []) if c.id not in hidden]
    dropped = len(index.successors.get(group.id, [])) - len(successors) + len(index.children.get(group.id, [])) - len(children)
    if successors:
        lines += ["", "WAITED ON BY"]
        for successor, lag in successors:
            later = schedule.tasks[successor.id]
            lines.append(f"- {successor.id}  {successor.title}  [{later.status.value}]  "
                         f"start {when(later.start, zone)}  lag {hours(lag)}")
    lines += ["", "CHILDREN"]
    for child in children:
        below = schedule.tasks[child.id]
        lines.append(f"- {child.id}  {child.title}  [{below.status.value}]  "
                     f"{when(below.start, zone)} to {when(below.finish, zone)}")
    lines += archived_hint(dropped)
    return "\n".join(lines) + "\n"


def _listed(names: Iterable[str]) -> str:
    joined = ", ".join(names)
    return joined or "none"


TABLE_COLUMNS = ("id", "title", "owner", "status", "finish", "serves")
OPEN = (Status.NOT_STARTED, Status.IN_PROGRESS)
ALL_HINT = "--all lists every task, done and cancelled ones included"


def project_brief(state: State, schedule: Schedule, project_id: str, zone: tzinfo, all_tasks: bool = False,
                  archived: bool = False) -> str:
    """The brief of one project: a header naming the project, its parent, its places, its
    governance pointer with the number of statements in each section, and its state; the chain of
    its parents to the top of the tree; then the open tasks beneath it as a table, or every task
    beneath it with `all_tasks`. Done and cancelled tasks otherwise appear only in the counts. The
    counts are of the tasks beneath the project, which carry the work, and the table lists the same
    tasks, each once, since each node has one parent: each group, and each project
    beneath it, is a summary, shown as an uncounted heading, its id and title (a project's marked
    "(project)"), over the rows beneath it, and only when a row is beneath it. Archived tasks are left
    out of the counts and the table unless `archived`, and a line says how many."""
    index = _Index(state)
    project = index.projects[project_id]
    rollup = schedule.projects[project_id]
    hidden = left_out(state, project_id, archived)
    every = [t for t in state.tasks if project_id in state.above[t.id]]
    beneath = [t for t in every if t.id not in hidden]
    counts = {status: sum(1 for t in beneath if schedule.tasks[t.id].status is status) for status in Status}
    finish = "none" if rollup.finish is None else rollup.finish.astimezone(zone).strftime("%a %Y-%m-%d")
    lines = [*_project_header(project, index),
             f"state: {math.floor(rollup.percent_complete)}% · {counts[Status.DONE]} done · "
             f"{counts[Status.NOT_STARTED] + counts[Status.IN_PROGRESS]} open · "
             f"{counts[Status.CANCELLED]} cancelled · finish {finish}"]
    ancestors = _ancestors(project, index)
    if ancestors:
        lines += ["", "PART OF"]
        for ancestor in ancestors:
            header = _project_header(ancestor, index)
            lines += [f"- {header[0].removeprefix('PROJECT ')}", *(f"  {line}" for line in header[1:])]

    def walk(ident: str, depth: int) -> list[list[str]]:
        found: list[list[str]] = []
        for child in index.beneath(ident):
            if child.id in hidden:
                continue
            if isinstance(child, Task):
                computed = schedule.tasks[child.id]
                if all_tasks or computed.status in OPEN:
                    finished = ("none" if computed.finish is None
                                else computed.finish.astimezone(zone).strftime("%Y-%m-%d"))
                    found.append(["  " * depth + child.id, child.title, child.owner, computed.status.value, finished,
                                  _listed(child.serves)])
                continue
            below = walk(child.id, depth + 1)
            if below:
                title = child.title if isinstance(child, Group) else f"{child.title} (project)"
                found += [["  " * depth + child.id, title, *[""] * (len(TABLE_COLUMNS) - 2)], *below]
        return found

    rows = walk(project_id, 0)
    lines += ["", "TASKS" if all_tasks else "OPEN TASKS", *(_table(rows) if rows else ["none"])]
    if not all_tasks:
        lines += ["", ALL_HINT]
    lines += archived_hint(len(every) - len(beneath))
    return "\n".join(lines) + "\n"


def _project_header(project: Project, index: _Index) -> list[str]:
    """A project's id, title and category, its parent, its places and its governance pointer."""
    return [f"PROJECT {project.id} · {project.title} · {project.category}",
            f"part of: {project.parent or '(top level)'}",
            f"places: {', '.join(project.places) or 'none'}",
            f"governance: {short(project.governance_path)} · purpose {len(project.purpose)} · intent {len(project.intent)} · "
            f"objectives {len(project.objectives)}"]


def _ancestors(project: Project, index: _Index) -> list[Project]:
    """The projects above `project`, nearest first: its one line of parent links to the top of the
    tree. A group on the way is passed through to the project above it."""
    found: list[Project] = []
    ident = project.parent
    while ident is not None:
        if ident in index.groups:
            ident = index.groups[ident].parent
            continue
        found.append(index.projects[ident])
        ident = index.projects[ident].parent
    return found


def _table(rows: list[list[str]]) -> list[str]:
    """Rows under the column names and a rule, each column as wide as its widest cell; the last
    column is not padded, and a row whose last cells are empty (a heading) ends at its last text."""
    widths = [max(len(cell) for cell in column) for column in zip(TABLE_COLUMNS, *rows)]

    def line(cells: Iterable[str]) -> str:
        cells = list(cells)
        return ("  ".join(c.ljust(w) for c, w in zip(cells[:-1], widths)) + "  " + cells[-1]).rstrip()

    return [line(TABLE_COLUMNS), "  ".join("─" * w for w in widths), *(line(r) for r in rows)]
