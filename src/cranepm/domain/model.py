"""The domain's nouns: inputs only, validated at construction.

Derived values (dates, float, criticality, readiness, rollups) are not stored here; the engine
computes them every time. Instants are timezone-aware UTC datetimes; durations and lags are hours
on the 15-minute grid.
"""

from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta, tzinfo
from enum import StrEnum
import re

SLOTS_PER_HOUR = 4
ID_PATTERN = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
HOLIDAY_RULES = frozenset({"us-federal"})


class DomainError(ValueError):
    """An input breaks a rule of the domain model."""


class Status(StrEnum):
    NOT_STARTED = "not_started"
    IN_PROGRESS = "in_progress"
    DONE = "done"
    CANCELLED = "cancelled"


OPEN_STATUSES = (Status.NOT_STARTED, Status.IN_PROGRESS)  # a task whose work is still to do


class DeadlineKind(StrEnum):
    HARD = "hard"
    SOFT = "soft"


class ResourceKind(StrEnum):
    RENEWABLE = "renewable"
    BUDGET = "budget"


def _require_utc(name: str, value: datetime) -> None:
    if value.tzinfo is None or value.utcoffset() != timedelta(0):
        raise DomainError(f"{name} must be a UTC instant, got {value!r}")


def _require_grid_hours(name: str, hours: float) -> None:
    if hours < 0 or not float(hours * SLOTS_PER_HOUR).is_integer():
        raise DomainError(f"{name} must be a non-negative multiple of 0.25 h, got {hours}")


def _require_id(name: str, value: str) -> None:
    if not ID_PATTERN.match(value):
        raise DomainError(f"{name} {value!r} must be lowercase letters and digits joined by hyphens")


def _require_place(where: str, place: str) -> None:
    """A place is a folder's path relative to the workspace: `/`-separated names, none of them `.`
    or `..`; the workspace itself is `.`."""
    segments = place.split("/")
    if place != "." and (place.startswith("~") or any(s in ("", ".", "..") for s in segments)):
        raise DomainError(f"{where}: place {place!r} must be a folder's path relative to the workspace, "
                          "such as code/repo")


@dataclass(frozen=True)
class Usage:
    """A task's estimated consumption of a named budget resource, in that budget's unit."""

    resource: str
    amount: float

    def __post_init__(self) -> None:
        if self.amount < 0:
            raise DomainError(f"usage of {self.resource} must be non-negative, got {self.amount}")


@dataclass(frozen=True)
class Deadline:
    """A date plus hard or soft."""

    at: datetime
    kind: DeadlineKind

    def __post_init__(self) -> None:
        _require_utc("deadline", self.at)


@dataclass(frozen=True)
class Dependency:
    """Finish-to-start from a predecessor, with an optional lag."""

    predecessor: str
    lag_hours: float = 0.0

    def __post_init__(self) -> None:
        _require_grid_hours(f"lag after {self.predecessor}", self.lag_hours)


@dataclass(frozen=True)
class Category:
    """A registered project category and its two optional settings.

    Categories are a registry, their one home: a project names a registered category,
    and adding one is an explicit act, never a side effect of creating a project.
    """

    name: str
    one_at_a_time: bool = False
    weekly_target_hours: float | None = None

    def __post_init__(self) -> None:
        _require_id("category", self.name)
        if self.weekly_target_hours is not None and self.weekly_target_hours < 0:
            raise DomainError(f"category {self.name}: weekly target must be non-negative, got {self.weekly_target_hours}")


@dataclass(frozen=True)
class TaskType:
    """A registered task type; a task names one."""

    name: str

    def __post_init__(self) -> None:
        _require_id("task type", self.name)


@dataclass(frozen=True)
class Statement:
    """One governance statement, named by its statement slug so decisions cite it.

    `id` is the statement slug, e.g. tasks-name-goals. `check` is how to tell an objective
    holds; empty when not yet recorded, and always empty for purpose and intent statements.
    """

    id: str
    text: str
    check: str = ""

    def __post_init__(self) -> None:
        if not self.text:
            raise DomainError(f"governance statement {self.id}: text is required")


def _check_statement_slugs(sections: dict[str, tuple[Statement, ...]], where: str) -> None:
    """Each statement slug well formed and unique across the whole governance; only objectives carry a check.

    A statement removed in revision retires its slug, never reused, because tasks may cite it.
    """
    seen: dict[str, str] = {}
    for section, statements in sections.items():
        for statement in statements:
            _require_id(f"{where}: {section} slug", statement.id)
            if statement.id in seen:
                places = section if seen[statement.id] == section else f"{seen[statement.id]} and {section}"
                raise DomainError(f"{where}: statement slug {statement.id} appears twice ({places})")
            seen[statement.id] = section
            if statement.check and section != "objective":
                raise DomainError(f"{where}: {section} statement {statement.id} cannot carry a check")


@dataclass(frozen=True)
class Project:
    """A project: a node of kind project, a why: id, title, governance, category,
    parent, places and an archived flag.

    Its governance is its purpose, intent, objectives and scope, each statement named by a
    statement slug unique across the governance so decisions cite it; intent holds the
    project's own principles and each objective names its check. `goal` is the name the
    contract uses for the purpose: the purpose statements joined with a space.
    `governance_path` names the GOVERNANCE.md it was read from, its governance's one home.
    `parent` is the id of the one node it is part of, a project or a group, for every project but
    the root, whose parent is None (`check_tree`);
    `places` are the folders its work lives in, each a path relative to the workspace, where a marker
    names this project. `on_this_machine` is false for a project whose GOVERNANCE.md lies in a folder
    absent from this machine, a repository it never cloned: its governance is unread, so it holds no
    statement, its goal is empty, and its tasks' objectives are not checked against it.
    """

    id: str
    title: str
    goal: str
    category: str
    archived: bool = False
    purpose: tuple[Statement, ...] = ()
    intent: tuple[Statement, ...] = ()
    objectives: tuple[Statement, ...] = ()
    scope_in: tuple[str, ...] = ()
    scope_open: tuple[str, ...] = ()
    governance_path: str = ""
    parent: str | None = None
    places: tuple[str, ...] = ()
    on_this_machine: bool = True

    def __post_init__(self) -> None:
        _require_id("project id", self.id)
        where = f"project {self.id}"
        if not self.on_this_machine and (self.goal or self.purpose or self.intent or self.objectives
                                         or self.scope_in or self.scope_open):
            raise DomainError(f"{where} is not on this machine, so its governance is unread and it holds none")
        if self.parent is not None:
            _require_id(f"{where}: parent", self.parent)
        if self.parent == self.id:
            raise DomainError(f"{where} cannot be its own parent")
        for place in self.places:
            _require_place(where, place)
        if len(set(self.places)) != len(self.places):
            raise DomainError(f"{where} lists a place twice")
        _check_statement_slugs({"purpose": self.purpose, "intent": self.intent, "objective": self.objectives}, where)
        if self.purpose and self.goal != " ".join(s.text for s in self.purpose):
            raise DomainError(f"{where}: goal must be the purpose statements joined with a space")

    @property
    def objective_ids(self) -> set[str]:
        return {o.id for o in self.objectives}


@dataclass(frozen=True)
class Group:
    """A group: a node of kind group, a grouping of work with no why of its own.

    `parent` is the id of the one node it is part of, a project or a group; its nearest project
    is the first project the parent links lead up to (`State.project_of`). It carries a title
    and, when it states one, a purpose, and nothing else: its status, dates and totals roll up
    from the tasks beneath it in the engine.
    """

    id: str
    parent: str
    title: str
    purpose: str | None = None
    archived: bool = False

    def __post_init__(self) -> None:
        _require_id("group id", self.id)
        _require_id(f"group {self.id}: parent", self.parent)
        if self.parent == self.id:
            raise DomainError(f"group {self.id} cannot be its own parent")


@dataclass(frozen=True)
class Task:
    """A task: a node of kind task, a step of doing, with one parent.

    `parent` is the id of the node it is part of, a project or a group; its nearest project is
    the first project the parent links lead up to (`State.project_of`). A task has no children.
    `owner` is the resource the task occupies; `hours` is its duration in working time (the
    estimate); `usage` is its estimated consumption of budget resources, absent counting as
    zero; its actual dates and remaining hours follow its status. `serves` names the statement
    slugs of its nearest project's objectives the task serves, so a decision trace can cite
    them; an open task whose nearest project's governance has objectives names at least one, each
    an objective that governance holds now. A done or cancelled task keeps what it served, which
    its commits record with the governance's blob, and is not checked against the objectives the
    governance holds now (`State`).
    """

    id: str
    parent: str
    title: str
    purpose: str
    acceptance_criteria: str
    type: str
    status: Status
    owner: str
    hours: float = 0.0
    usage: tuple[Usage, ...] = ()
    remaining_hours: float | None = None
    deadline: Deadline | None = None
    start_no_earlier_than: datetime | None = None
    dependencies: tuple[Dependency, ...] = ()
    attended: bool = False
    actual_start: datetime | None = None
    actual_finish: datetime | None = None
    serves: tuple[str, ...] = ()
    archived: bool = False

    def __post_init__(self) -> None:
        _require_id("task id", self.id)
        _require_id(f"task {self.id}: parent", self.parent)
        if len(set(self.serves)) != len(self.serves):
            raise DomainError(f"task {self.id} lists an objective it serves twice")
        if self.parent == self.id:
            raise DomainError(f"task {self.id} cannot be its own parent")
        predecessors = [d.predecessor for d in self.dependencies]
        if self.id in predecessors:
            raise DomainError(f"task {self.id} cannot depend on itself")
        if len(set(predecessors)) != len(predecessors):
            raise DomainError(f"task {self.id} lists a predecessor twice")
        for name, instant in (
            ("start-no-earlier-than", self.start_no_earlier_than),
            ("actual start", self.actual_start),
            ("actual finish", self.actual_finish),
        ):
            if instant is not None:
                _require_utc(f"{self.id} {name}", instant)
        _require_grid_hours(f"{self.id} hours", self.hours)
        if self.remaining_hours is not None:
            _require_grid_hours(f"{self.id} remaining hours", self.remaining_hours)
        budgets = [u.resource for u in self.usage]
        if len(set(budgets)) != len(budgets):
            raise DomainError(f"task {self.id} lists usage of one budget twice")
        self._check_status_fields()

    def _check_status_fields(self) -> None:
        s, ident = self.status, self.id
        if (self.remaining_hours is not None) != (s is Status.IN_PROGRESS):
            raise DomainError(f"{ident}: remaining hours are set exactly when the task is in progress")
        if s is Status.NOT_STARTED and (self.actual_start or self.actual_finish):
            raise DomainError(f"{ident}: a task not started has no actual dates")
        if s is Status.IN_PROGRESS and (self.actual_start is None or self.actual_finish is not None):
            raise DomainError(f"{ident}: a task in progress has an actual start and no actual finish")
        if s is Status.DONE and (self.actual_start is None or self.actual_finish is None):
            raise DomainError(f"{ident}: a done task has an actual start and an actual finish")
        if self.actual_start and self.actual_finish and self.actual_finish < self.actual_start:
            raise DomainError(f"{ident}: actual finish is before actual start")


ATTENDED_SHARES = (0.25, 0.5, 0.75, 1.0)
AT_RISK_FLOAT_HOURS = 8.0  # the at-risk threshold's default, in working hours


@dataclass(frozen=True)
class Resource:
    """A resource: renewable capacity per slot, or a budget per period.

    `attended_share` is a setting of the human role: the share of the human's capacity attended
    agent work takes while it runs, in steps of 25%, 50% by default. Other resources carry the
    default and nothing reads it.
    """

    id: str
    name: str
    kind: ResourceKind
    unit: str
    capacity: int
    attended_share: float = 0.5

    def __post_init__(self) -> None:
        _require_id("resource id", self.id)
        if self.capacity < 1:
            raise DomainError(f"resource {self.id} needs a capacity of at least 1")
        if self.attended_share not in ATTENDED_SHARES:
            raise DomainError(f"resource {self.id}: attended share must be 0.25, 0.5, 0.75 or 1, "
                              f"got {self.attended_share}")


DAY_END = time(0)
"""A range's end at the day's end, the next day's midnight: held as 00:00, which no other end can be, and
written `"24:00"`."""
DAY_END_TEXT = "24:00"


def _clock(text: str, is_end: bool) -> time:
    """A range bound from its `"HH:MM"` text: 24:00 ends a day, read alike on every Python, and only ends a range."""
    if text[:2] != DAY_END_TEXT[:2]:
        value = time.fromisoformat(text)
        if is_end and value == DAY_END:
            raise DomainError(f"a time range ends at {text}, the day's start; the day's end is {DAY_END_TEXT}")
        return value
    if time.fromisoformat("00" + text[2:]) != time(0):
        raise DomainError(f"{text} lies past the day's end, {DAY_END_TEXT}")
    if not is_end:
        raise DomainError(f"a time range cannot start at {text}, the day's end; the next day starts at 00:00")
    return DAY_END


@dataclass(frozen=True)
class TimeRange:
    """A local time range within one day, on the 15-minute grid. An end of `DAY_END` runs to the day's end."""

    start: time
    end: time

    def __post_init__(self) -> None:
        for t in (self.start, self.end):
            if t.tzinfo is not None or t.second or t.microsecond or t.minute % 15:
                raise DomainError(f"time range bounds must be local times on the 15-minute grid, got {t}")
        if self.end != DAY_END and self.end <= self.start:
            raise DomainError(f"time range ends at or before it starts: {self.start} to {self.end}")

    @classmethod
    def from_text(cls, start: str, end: str) -> "TimeRange":
        """A range from its bounds' `"HH:MM"` text, whose end may be 24:00, the day's end."""
        return cls(_clock(start, is_end=False), _clock(end, is_end=True))

    def text(self) -> tuple[str, str]:
        """The range's bounds as `"HH:MM"` text, which `from_text` reads back."""
        return self.start.strftime("%H:%M"), DAY_END_TEXT if self.end == DAY_END else self.end.strftime("%H:%M")

    def on(self, day: date, zone: tzinfo) -> tuple[datetime, datetime]:
        """The range's start and end on a local day, in `zone`; the day's end is the next day's midnight."""
        end_day = day + timedelta(days=1) if self.end == DAY_END else day
        return datetime.combine(day, self.start, tzinfo=zone), datetime.combine(end_day, self.end, tzinfo=zone)


@dataclass(frozen=True)
class AvailabilityException:
    """One day whose working ranges replace the weekly pattern; no ranges is a day off."""

    day: date
    ranges: tuple[TimeRange, ...] = ()


@dataclass(frozen=True)
class FixedBlock:
    """A one-off or recurring event that removes availability.

    `rrule` holds an iCalendar RRULE as text; the engine expands it in the availability's zone.
    """

    title: str
    start: datetime
    end: datetime
    rrule: str | None = None

    def __post_init__(self) -> None:
        _require_utc(f"fixed block {self.title!r} start", self.start)
        _require_utc(f"fixed block {self.title!r} end", self.end)
        if self.end <= self.start:
            raise DomainError(f"fixed block {self.title!r} ends at or before it starts")


@dataclass(frozen=True)
class Availability:
    """When one resource can be scheduled.

    `weekly` holds seven tuples of local ranges, Monday first, in the zone named by
    `timezone`; the zone itself is built outside the engine.
    """

    resource_id: str
    timezone: str
    weekly: tuple[tuple[TimeRange, ...], ...]
    holidays: str | None = "us-federal"
    exceptions: tuple[AvailabilityException, ...] = ()
    fixed_blocks: tuple[FixedBlock, ...] = ()

    def __post_init__(self) -> None:
        if len(self.weekly) != 7:
            raise DomainError(f"availability of {self.resource_id} needs seven weekdays, got {len(self.weekly)}")
        if not self.timezone:
            raise DomainError(f"availability of {self.resource_id} needs a time zone")
        if self.holidays is not None and self.holidays not in HOLIDAY_RULES:
            raise DomainError(f"unknown holiday rule {self.holidays!r}")
        days = [e.day for e in self.exceptions]
        if len(set(days)) != len(days):
            raise DomainError(f"availability of {self.resource_id} lists an exception day twice")


@dataclass(frozen=True)
class BaselineDates:
    """One task's dates in a saved baseline: its start and finish, None where it had none."""

    start: datetime | None
    finish: datetime | None


@dataclass(frozen=True)
class Baseline:
    """A frozen copy of a schedule: its id, of the one form nodes carry, the name the user gives it,
    which may repeat, when it was saved, the data date it was scheduled at, the data home's commit its
    inputs came from (None outside git) and whether the inputs differed from that commit, and each
    task's dates as the schedule gave them, kept because re-solving old inputs on newer code need not
    give the same."""

    id: str
    name: str
    saved_at: datetime
    data_date: datetime
    data_home_commit: str | None
    inputs_changed_since_commit: bool
    tasks: Mapping[str, BaselineDates]

    def __post_init__(self) -> None:
        _require_id("baseline id", self.id)
        _require_id("baseline name", self.name)
        _require_utc("baseline saved at", self.saved_at)
        _require_utc("baseline data date", self.data_date)
        for ident, dates in self.tasks.items():
            for instant in (dates.start, dates.finish):
                if instant is not None:
                    _require_utc(f"baseline {ident}", instant)


@dataclass(frozen=True)
class State:
    """Every input the engine schedules from, checked for references across nouns.

    The projects, groups and tasks are the nodes of one tree, each of the kind it declares: every id
    is unique across all three, a project has one parent or none, a group or a task exactly one, no
    node's parent is a task, and the parent links form no cycle (`check_tree`). `project_of` maps
    each group and task to its nearest project, and `above` maps each node to every node above it, its
    one line of parent links up to the root; both are derived here from the parent links, never
    entered. `archived` holds every archived node: each node that carries the archived flag, and every
    node beneath one, archived with it, a fact derived from the tree and written into no node.

    The checks of each task, against its project's objectives, the registries, the resources and
    the tasks it depends on, name every break, a line each, in one error, so each can be mended in
    one pass and a change that mends one is seen to (cranepm/cli/datahome.py `checked_nodes`).

    `at_risk_float_hours` is the threshold health reads: an open task whose total float is below it,
    in working hours, is at risk; 8 by default.
    """

    projects: tuple[Project, ...]
    tasks: tuple[Task, ...]
    resources: tuple[Resource, ...]
    availabilities: tuple[Availability, ...] = field(default=())
    categories: tuple[Category, ...] = field(default=())
    task_types: tuple[TaskType, ...] = field(default=())
    groups: tuple[Group, ...] = field(default=())
    at_risk_float_hours: float = AT_RISK_FLOAT_HOURS
    project_of: Mapping[str, str] = field(init=False, compare=False, repr=False)
    above: Mapping[str, frozenset[str]] = field(init=False, compare=False, repr=False)
    archived: frozenset[str] = field(init=False, compare=False, repr=False)

    def __post_init__(self) -> None:
        if not self.at_risk_float_hours >= 0:
            raise DomainError(f"the at-risk threshold must be a non-negative number of working hours, "
                              f"got {self.at_risk_float_hours}")
        category_names = _unique("category", [c.name for c in self.categories])
        type_names = _unique("task type", [t.name for t in self.task_types])
        for p in self.projects:
            if p.category not in category_names:
                raise DomainError(f"project {p.id}: category {p.category!r} is not registered")
        _unique("node id", [p.id for p in self.projects] + [g.id for g in self.groups] + [t.id for t in self.tasks])
        kinds = {**{p.id: NodeKind.PROJECT for p in self.projects}, **{g.id: NodeKind.GROUP for g in self.groups},
                 **{t.id: NodeKind.TASK for t in self.tasks}}
        links = {**{p.id: p.parent for p in self.projects}, **{g.id: g.parent for g in self.groups},
                 **{t.id: t.parent for t in self.tasks}}
        project_of, above = check_tree(kinds, links)
        object.__setattr__(self, "project_of", project_of)
        object.__setattr__(self, "above", above)
        flagged = ({p.id for p in self.projects if p.archived} | {g.id for g in self.groups if g.archived}
                   | {t.id for t in self.tasks if t.archived})
        object.__setattr__(self, "archived", frozenset(n for n in kinds if n in flagged or above[n] & flagged))
        projects = {p.id: p for p in self.projects}
        group_ids = {g.id for g in self.groups}
        task_ids = {t.id for t in self.tasks}
        resource_ids = _unique("resource id", [r.id for r in self.resources])
        resources = {r.id: r for r in self.resources}
        _unique("availability resource", [a.resource_id for a in self.availabilities])
        for a in self.availabilities:
            if a.resource_id not in resource_ids:
                raise DomainError(f"availability names unknown resource {a.resource_id!r}")
        problems: list[str] = []  # every task's break, a line each, so each is named and each mend is seen
        for t in self.tasks:
            nearest = projects[project_of[t.id]]
            if t.status in OPEN_STATUSES and nearest.on_this_machine:
                problems += [f"{t.id}: serves {objective}, which is not an objective of project {nearest.id}, its "
                             "nearest project" for objective in t.serves if objective not in nearest.objective_ids]
            if t.type not in type_names:
                problems.append(f"{t.id}: task type {t.type!r} is not registered")
            owner = resources.get(t.owner)
            if owner is None:
                problems.append(f"{t.id}: unknown owner {t.owner!r}")
            elif owner.kind is not ResourceKind.RENEWABLE:
                problems.append(f"{t.id}: owner {t.owner!r} is a budget, not a resource a task can occupy")
            for u in t.usage:
                budget = resources.get(u.resource)
                if budget is None:
                    problems.append(f"{t.id}: usage of unknown resource {u.resource!r}")
                elif budget.kind is not ResourceKind.BUDGET:
                    problems.append(f"{t.id}: usage names {u.resource!r}, which is not a budget resource")
            problems += [f"{t.id}: unknown predecessor {dep.predecessor!r}; a predecessor is a task or a group"
                         for dep in t.dependencies if dep.predecessor not in task_ids | group_ids]
        problems += _serves_required(projects, self.tasks, project_of)
        if problems:
            raise DomainError("\n".join(problems))


class NodeKind(StrEnum):
    """The kind each node declares."""

    PROJECT = "project"
    GROUP = "group"
    TASK = "task"


def check_tree(kinds: Mapping[str, NodeKind], links: Mapping[str, str | None]) -> tuple[dict[str, str],
                                                                                    dict[str, frozenset[str]]]:
    """The tree's rules, from each node's kind and its parent's id alone, None for a project with no
    parent: every parent is a node; no node's parent is a task, since a task is a step of doing and has
    no children; the parent links form no cycle. Returns each group's and task's nearest project and
    each node's nodes above. Every node has one parent or none by its shape, so every node has one line
    of parent links, which reaches a project once these hold."""
    for node in sorted(links):
        parent = links[node]
        if parent is None:
            continue
        if parent not in kinds:
            raise DomainError(f"{node}: unknown parent {parent!r}")
        if kinds[parent] is NodeKind.TASK:
            raise DomainError(f"{node}: its parent {parent} is a task, and a task has no children; "
                              f"make {parent} a group, or give {node} another parent")
    _check_parent_cycles(links)
    project_ids = {n for n, k in kinds.items() if k is NodeKind.PROJECT}
    return _nearest_projects(links, project_ids), _nodes_above(links)


def _unique(name: str, values: list[str]) -> set[str]:
    seen: set[str] = set()
    for v in values:
        if v in seen:
            raise DomainError(f"duplicate {name} {v!r}")
        seen.add(v)
    return seen


def _check_parent_cycles(links: Mapping[str, str | None]) -> None:
    """Parent links form no cycle. A cycle fails naming its nodes in order, from child to parent,
    starting from the smallest id, as a dependency cycle does."""
    done: set[str] = set()

    def visit(node: str, path: list[str]) -> None:
        if node in path:
            cycle = path[path.index(node):]
            first = cycle.index(min(cycle))
            cycle = cycle[first:] + cycle[:first]
            raise DomainError("parent cycle: " + " -> ".join(cycle + cycle[:1]))
        if node in done:
            return
        parent = links[node]
        if parent is not None:
            visit(parent, path + [node])
        done.add(node)

    for node in sorted(links):
        visit(node, [])


def _nearest_projects(links: Mapping[str, str | None], project_ids: set[str]) -> dict[str, str]:
    """Each group's and task's nearest project: the first project its one line of parent links
    leads up to. The links are known to name nodes and to form no cycle, and every node but a
    project has one parent, so the line always reaches one."""
    nearest: dict[str, str] = {}
    for start in links:
        if start in project_ids:
            continue
        current = links[start]
        while current is not None and current not in project_ids:
            current = links[current]
        if current is not None:
            nearest[start] = current
    return nearest


def _nodes_above(links: Mapping[str, str | None]) -> dict[str, frozenset[str]]:
    """Every node above each node: its one line of parent links, up to the root."""
    above: dict[str, frozenset[str]] = {}

    def of(node: str) -> frozenset[str]:
        if node not in above:
            parent = links[node]
            above[node] = frozenset() if parent is None else frozenset({parent} | of(parent))
        return above[node]

    for node in links:
        of(node)
    return above


def _serves_required(projects: Mapping[str, Project], tasks: tuple[Task, ...],
                     project_of: Mapping[str, str]) -> list[str]:
    """Every open task whose nearest project's governance has objectives names the objectives it serves. The lines
    naming each that names none, with its title, after a line saying why; none when there are none."""
    missing = [t for t in tasks if projects[project_of[t.id]].objectives and not t.serves
               and t.status in OPEN_STATUSES]
    if not missing:
        return []
    return ["serves is required: an open task whose nearest project's governance has objectives names the "
            "objectives it serves, and these name none:",
            *(f"{t.id}  {t.title} (project {project_of[t.id]})" for t in missing)]
