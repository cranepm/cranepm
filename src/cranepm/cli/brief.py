"""The `cranepm brief` text: what one task, group or project is for, when it runs, and what it depends on.

A task or group brief reads at a glance: prose where a person reads, one aligned block of facts to scan, and
pointers instead of copies. Its header, its READ FIRST and its WHEN section are label-value rows, one field to
a row, each label padded so the colons align (`rows`). The header leads with Status, Owner, HOURS_LABEL,
Project and Serves, the slugs of the objectives the task serves, then, when git holds them, its Outcome and
Review (`record`). WHY is the stored purpose alone, a task's why; DONE WHEN its conditions, one to a line
(`conditions`); GOAL its project's first purpose statement and a pointer to the rest (`goal_line`), which the
project brief shows whole; the lists of what it waits on, what waits on it and its children keep their forms.

A place brief (`place_brief`), what `cranepm brief --here` prints when a session starts, fits what a hook
passes into a session (HOOK_OUTPUT_CAP) and leads with what a session needs first; its project brief, one
command away, lists every open task. It holds the plan's state; the work steps live in the line onboard writes
in a place's agent instructions (cranepm/cli/work_steps.py AGENT_LINE), which reaches every session and subagent.

A task not started names the command that starts it (START_COMMAND), which the commit convention
asks for before the work's first edit (docs/SPEC.md section 7).

A task brief is the whole work order for whoever takes the task up (`read_first`): its READ FIRST section
points to where the work's principles live, the instruction files a place of its project holds (PLACE_FILES),
the GOVERNANCE.md of its project and of each project above it, named from the place that holds it, and the
working principles and the decision method (PRINCIPLES_POINTER); to the command that records work found along
the way as a task of its own (FOUND_WORK_COMMAND), to the command that corrects the task (CORRECT_COMMAND), and
to the command that assembles the worker's report (REPORT_COMMAND), each a work step of
cranepm/cli/work_steps.py, restating none of them; its OPEN QUESTIONS section lists the human's open tasks it waits on, directly or through other
unfinished tasks (`_Index.open_questions`), since what the human has yet to decide is what a
worker cannot settle alone.

Archived work (`State.archived`: a node that carries the archived flag, and every node beneath one)
is left out of what a brief lists, as the views leave it out, unless the brief is asked with
`archived`, or of an archived node itself, which is then briefed whole; a line says how many archived
items were left out and the flag that shows them (ARCHIVED_HINT). Totals the engine computes (a
project's percent complete and finish, a group's rolled-up dates) stay as computed, as the views show
them.

A brief is derived every time from the stored inputs and one engine run at the data date, and a task
brief's Outcome and Review from what git holds of the task, which the CLI reads and passes in; it persists
nothing. Times are shown in the display zone, a setting (default America/New_York), which
the CLI builds and passes in.
"""

import math
from collections.abc import Callable, Iterable
from datetime import datetime, tzinfo
from pathlib import Path

from cranepm import TECHNICAL_NAME
from cranepm.cli.governance import NOT_ON_THIS_MACHINE
from cranepm.cli.inputs import short
from cranepm.cli.work_steps import (
    BRIEF_COMMAND, CORRECT_COMMAND, FOUND_WORK_CLAUSE, FOUND_WORK_COMMAND, PLACE_FILES, REPORT_COMMAND, START_COMMAND,
    step,
)
from cranepm.domain.model import Group, Project, State, Status, Task
from cranepm.engine.critical_path import natural_key
from cranepm.engine.schedule import Schedule
from cranepm.export.terms import HUMAN_ROLE, human_name


PRINCIPLES_POINTER = ("the working principles and the decision method, working-principles.md and decision-method.md "
                      "in CranePM's Claude Code plugin; /cranepm:trace-decision runs the method")
FOUND_WORK_FRAME = "file it with "  # the brief's frame around the found-work step, an instruction to whoever reads it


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
HOURS_LABEL = "Est. Hours"  # the header's row of a task's or group's hours, an estimate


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

    def open_questions(self, task: Task, status: Callable[[str], Status]) -> list[Task]:
        """The human's open tasks `task` waits on: its predecessors, and theirs in turn through every
        predecessor not done, since a done task no longer holds anything back."""
        found: dict[str, Task] = {}
        seen = {task.id}
        frontier = [d.predecessor for d in task.dependencies]
        while frontier:
            ident = frontier.pop()
            if ident in seen or ident not in self.tasks:
                continue
            seen.add(ident)
            if status(ident) is Status.DONE:
                continue
            upstream = self.tasks[ident]
            if upstream.owner == HUMAN_ROLE and status(ident) in OPEN:
                found[ident] = upstream
            frontier.extend(d.predecessor for d in upstream.dependencies)
        return sorted(found.values(), key=lambda t: natural_key(t.id))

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


def task_brief(state: State, schedule: Schedule, ident: str, zone: tzinfo, archived: bool = False,
               workspace: Path | None = None, record: Iterable[tuple[str, str]] = ()) -> str:
    """The brief of one task or group, as text. Its project is its nearest project, and its parent is
    named when it is a group. Archived predecessors and successors are left out unless `archived`. A
    task's places are looked for under `workspace`, the folder they are recorded relative to; with none,
    READ FIRST names the places alone. `record` is what git holds of the task, its Outcome and Review rows
    (cranepm/cli/main.py `task_record`), shown in the header after Serves."""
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
    header = [("Status", computed.status.value), ("Owner", task.owner), (HOURS_LABEL, number(computed.hours)),
              ("Project", f"{project.id}  {project.title}"), ("Serves", _listed(task.serves)), *record]
    if parent is not None:
        header.append(("Parent", f"{parent.id}  {parent.title}"))
    header += [("Type", task.type), ("Remaining", remaining)]
    if computed.status is Status.NOT_STARTED:
        header.append(("To start", step(START_COMMAND, task.id)))
    lines = [f"{task.id}  {task.title}", *rows(header)]

    lines += ["", "WHY", task.purpose]
    lines += ["", "DONE WHEN", *(f"- {condition}" for condition in conditions(task.acceptance_criteria))]
    lines += ["", "GOAL", goal_line(project)]
    lines += ["", "READ FIRST", *read_first(index, task, project, workspace)]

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

    questions = [t for t in index.open_questions(task, lambda i: schedule.tasks[i].status) if t.id not in hidden]
    if questions:
        lines += ["", f"OPEN QUESTIONS, waiting on {human_name(state)}"]
        for question in questions:
            lines.append(f"- {question.id}  {question.title}  [{schedule.tasks[question.id].status.value}]")
            lines.append(f"  Purpose: {question.purpose}")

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


def goal(project: Project) -> str:
    """A project's goal, or, for a project not on this machine, that its governance is unread."""
    if project.on_this_machine:
        return project.goal
    return f"unread: the project is {NOT_ON_THIS_MACHINE}, so its GOVERNANCE.md, {short(project.governance_path)}, is not read"


def goal_line(project: Project) -> str:
    """A task or group brief's GOAL: its project's first purpose statement, and, when the purpose holds more, how
    many more and the project's brief, which shows the whole goal; for a project not on this machine, `goal`."""
    if not project.on_this_machine or not project.purpose:
        return goal(project)
    more = len(project.purpose) - 1
    return project.purpose[0].text + (f" (+{more} more: {step(BRIEF_COMMAND, project.id)})" if more else "")


def conditions(criteria: str) -> list[str]:
    """A task's done-when as its conditions: the text split at each "; " outside parentheses, so a list in
    parentheses stays with the condition that holds it."""
    found, depth, start = [], 0, 0
    for i, char in enumerate(criteria):
        depth += {"(": 1, ")": -1}.get(char, 0)
        if depth == 0 and criteria.startswith("; ", i):
            found.append(criteria[start:i])
            start = i + 2
    return [c.strip() for c in [*found, criteria[start:]] if c.strip()]


def read_first(index: _Index, task: Task, project: Project, workspace: Path | None) -> list[str]:
    """The READ FIRST rows of a task brief, labels aligned: where the work's principles live, how work found along
    the way is recorded and how its report is made, as pointers. Place: each place of the project, with the
    PLACE_FILES it holds when `workspace` is known, first, so the paths after it can name a file in it by the place's
    folder (`_in_place`). Governance: the GOVERNANCE.md of the task's project, then of each project above it.
    Principles: PRINCIPLES_POINTER. Found work: FOUND_WORK_COMMAND in its FOUND_WORK_FRAME. Correct:
    CORRECT_COMMAND. Report: REPORT_COMMAND."""
    chain = [project, *_ancestors(project, index)]
    fields: list[tuple[str, str]] = []
    folders: list[Path] = []
    for place in project.places:
        if workspace is None:
            fields.append(("Place", place))
            continue
        folder = workspace / place
        folders.append(folder)
        held = [name for name in PLACE_FILES if (folder / name).is_file()]
        fields.append(("Place", short(folder) + (f": {', '.join(held)}" if held else
                                                 "" if folder.is_dir() else f": {NOT_ON_THIS_MACHINE}")))
    if not project.places:
        fields.append(("Place", "none"))
    governance = [_in_place(p.governance_path, folders) for p in chain if p.governance_path]
    fields += [("Governance", ", then ".join(governance) or "none"),
               ("Principles", PRINCIPLES_POINTER),
               ("Found work", f"{FOUND_WORK_FRAME}{FOUND_WORK_COMMAND}, {FOUND_WORK_CLAUSE}"),
               ("Correct", f"{step(CORRECT_COMMAND, task.id)}, when the task itself is wrong"),
               ("Report", f"{step(REPORT_COMMAND, task.id)}, in the place the work is committed in; "
                          "add where the work stopped and why, if it stopped")]
    return rows(fields)


def _in_place(path: str, folders: list[Path]) -> str:
    """`path` named from the place of `folders` that holds it, by the place's folder name, as READ FIRST's Place row
    has just given the place in full; a path in no place, from ~."""
    for folder in folders:
        if Path(path).is_relative_to(folder):
            return str(Path(folder.name) / Path(path).relative_to(folder))
    return short(path)


def _group_brief(index: _Index, schedule: Schedule, group: Group, zone: tzinfo, hidden: frozenset[str]) -> str:
    """The brief of one group: what it groups and why, its rolled-up state and its children, those in
    `hidden` left out. A group carries no owner, type, criteria or constraint of its own."""
    computed = schedule.tasks[group.id]
    project = index.projects[index.state.project_of[group.id]]
    parent = index.groups.get(group.parent)
    header = [("Status", computed.status.value), (HOURS_LABEL, number(computed.hours)),
              ("Project", f"{project.id}  {project.title}")]
    if parent is not None:
        header.append(("Parent", f"{parent.id}  {parent.title}"))
    lines = [f"{group.id}  {group.title}  (group)", *rows(header)]
    lines += ["", "WHY", group.purpose or "none", "", "GOAL", goal_line(project)]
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
    hidden = left_out(state, project_id, archived)
    every = [t for t in state.tasks if project_id in state.above[t.id]]
    beneath = [t for t in every if t.id not in hidden]
    lines = [*_project_state(index, schedule, project_id, zone, beneath), _goal_row(index, project_id),
             *_part_of(index, project_id)]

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
    lines += ["", "TASKS" if all_tasks else "OPEN TASKS", *(table(rows) if rows else ["none"])]
    if not all_tasks:
        lines += ["", ALL_HINT]
    lines += archived_hint(len(every) - len(beneath))
    return "\n".join(lines) + "\n"


HOOK_OUTPUT_CAP = 10_000
"""The most of one hook's output Claude Code passes into a session, in characters: past it the session receives a
2 KB preview and a file path in place of the output (seen 2026-12-05). A place brief is measured in UTF-8 bytes,
which are never fewer than its characters."""
LIST_ROWS = 10  # the most rows a list of a place brief shows; its project brief lists every open task
PLACE_POINTER = (TECHNICAL_NAME + " brief {id} lists its {open} open tasks; " + TECHNICAL_NAME
                 + " brief <id> briefs one")


def place_brief(state: State, schedule: Schedule, project_id: str, zone: tzinfo, budget: int = HOOK_OUTPUT_CAP,
                archived: bool = False) -> str:
    """The brief a session-start hook prints for a place, `cranepm brief --here`: what a session needs
    first, in at most `budget` bytes. Its project's header and state line, as its project brief has them,
    and its goal; the projects it is part of (PART OF); then the work that can be taken up now, three
    lists each in the order the schedule starts its tasks: IN PROGRESS and READY, the work of every owner
    but the human in progress or ready to start, and WAITS ON <the human's name>, the human's work in
    progress or ready to start, ready as docs/SPEC.md section 5 states it (Ready). Each list's heading counts its tasks, and how many it shows when it shows
    fewer; the lists show a row each in turn, at most LIST_ROWS each, while the brief fits in `budget`.
    The last line points to the project brief, which lists every open task, and to a task's brief.
    Archived tasks are left out unless `archived`, and a line says how many. A header too long for
    `budget` alone keeps its lines while they fit, then the pointer."""
    index = _Index(state)
    hidden = left_out(state, project_id, archived)
    every = [t for t in state.tasks if project_id in state.above[t.id]]
    beneath = [t for t in every if t.id not in hidden]
    head = [*_project_state(index, schedule, project_id, zone, beneath), _goal_row(index, project_id),
            *_part_of(index, project_id)]
    computed = schedule.tasks
    now = sorted((t for t in beneath if computed[t.id].status is Status.IN_PROGRESS or computed[t.id].ready),
                 key=lambda t: (computed[t.id].start is None, computed[t.id].start or schedule.data_date,
                                natural_key(t.id)))
    lists = [("IN PROGRESS", [t for t in now if t.owner != HUMAN_ROLE and computed[t.id].status is Status.IN_PROGRESS]),
             ("READY", [t for t in now if t.owner != HUMAN_ROLE and computed[t.id].ready]),
             (f"WAITS ON {human_name(state).upper()}", [t for t in now if t.owner == HUMAN_ROLE])]
    open_count = sum(1 for t in beneath if computed[t.id].status in OPEN)
    tail = ["", PLACE_POINTER.format(id=project_id, open=open_count), *archived_hint(len(every) - len(beneath))]

    def row(task: Task) -> str:
        finish = computed[task.id].finish
        return (f"- {task.id}  {task.title}  [{computed[task.id].status.value}]  "
                f"finish {'none' if finish is None else finish.astimezone(zone).strftime('%Y-%m-%d')}  "
                f"serves {_listed(task.serves)}")

    def text(shown: list[int]) -> str:
        lines = list(head)
        for (heading, tasks), count in zip(lists, shown):
            counted = f"{count} of {len(tasks)}" if count < len(tasks) else str(len(tasks))
            lines += ["", f"{heading} · {counted}", *(row(t) for t in tasks[:count])]
        return "\n".join([*lines, *tail]) + "\n"

    def fits(brief: str) -> bool:
        return len(brief.encode()) <= budget

    shown, limits = [0] * len(lists), [min(LIST_ROWS, len(tasks)) for _, tasks in lists]
    while shown != limits:
        for i in range(len(lists)):
            if shown[i] < limits[i]:
                shown[i] += 1
                if not fits(text(shown)):
                    shown[i] -= 1
                    limits[i] = shown[i]
    if fits(text(shown)):
        return text(shown)
    kept: list[str] = []
    for line in head:
        if not fits("\n".join([*kept, line, *tail]) + "\n"):
            break
        kept.append(line)
    return "\n".join([*kept, *tail]) + "\n"


def _project_state(index: _Index, schedule: Schedule, project_id: str, zone: tzinfo, beneath: list[Task]) -> list[str]:
    """A project's header and its state line: percent complete, the done, open and cancelled counts of the
    tasks `beneath` it, and its finish."""
    rollup = schedule.projects[project_id]
    counts = {status: sum(1 for t in beneath if schedule.tasks[t.id].status is status) for status in Status}
    finish = "none" if rollup.finish is None else rollup.finish.astimezone(zone).strftime("%a %Y-%m-%d")
    return [*_project_header(index.projects[project_id], index),
            f"state: {math.floor(rollup.percent_complete)}% · {counts[Status.DONE]} done · "
            f"{counts[Status.NOT_STARTED] + counts[Status.IN_PROGRESS]} open · "
            f"{counts[Status.CANCELLED]} cancelled · finish {finish}"]


def _goal_row(index: _Index, project_id: str) -> str:
    """A project brief's and a place brief's goal line, after the state line: the project's whole goal."""
    return f"goal: {goal(index.projects[project_id])}"


def _part_of(index: _Index, project_id: str) -> list[str]:
    """The PART OF section, after a blank line: each project above this one, nearest first, with its header;
    none for the root."""
    ancestors = _ancestors(index.projects[project_id], index)
    lines = ["", "PART OF"] if ancestors else []
    for ancestor in ancestors:
        header = _project_header(ancestor, index)
        lines += [f"- {header[0].removeprefix('PROJECT ')}", *(f"  {line}" for line in header[1:])]
    return lines


def _project_header(project: Project, index: _Index) -> list[str]:
    """A project's id, title and category, its parent, its places and its governance pointer."""
    return [f"PROJECT {project.id} · {project.title} · {project.category}",
            f"part of: {project.parent or '(top level)'}",
            f"places: {', '.join(project.places) or 'none'}",
            f"governance: {short(project.governance_path)} · " + (
                f"purpose {len(project.purpose)} · intent {len(project.intent)} · objectives {len(project.objectives)}"
                if project.on_this_machine else f"{NOT_ON_THIS_MACHINE}, unread")]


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


def table(rows: list[list[str]], columns: tuple[str, ...] = TABLE_COLUMNS) -> list[str]:
    """Rows under the column names and a rule, each column as wide as its widest cell; the last
    column is not padded, and a row whose last cells are empty (a heading) ends at its last text."""
    widths = [max(len(cell) for cell in column) for column in zip(columns, *rows)]

    def line(cells: Iterable[str]) -> str:
        cells = list(cells)
        return ("  ".join(c.ljust(w) for c, w in zip(cells[:-1], widths)) + "  " + cells[-1]).rstrip()

    return [line(columns), "  ".join("─" * w for w in widths), *(line(r) for r in rows)]
