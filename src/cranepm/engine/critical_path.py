"""The critical path method on working time, without leveling.

Conventions, as `contract/fixtures/README.md` states them:

- Time is a grid of 15-minute slots (`engine.slots`). A task works only in slots
  where its owner is available, and for attended agent work where the human is available
  too. Durations and lags count working slots; a lag counts on the successor's slots.
- A start is the instant a task's first working slot begins; a finish is the instant
  its last working slot ends, so a task ending with the working day finishes at that
  day's end, not at the next day's start. A milestone (a task with zero hours) sits
  at one instant, written as a finish.
- Only remaining work is scheduled, from the data date. Done tasks keep their actual
  dates and have no late finish. A task in progress keeps its actual start and resumes
  at the first working slot at or after the data date for its remaining hours.
- Cancelled tasks are not scheduled; dependencies pass through them, in the forward
  pass at their predecessors' finish and in the backward pass at their successors'
  late start.
- A dependency on a group is a dependency on every task beneath it. A group carries no
  constraint of its own, so a task's deadline and start-no-earlier-than date are its own.
- Backward pass over the whole network: a task with successors takes the earliest of
  their late starts, less lag; a final task, one with no successor, takes its nearest
  project's finish (the latest finish among the tasks beneath that project that are
  not cancelled). A deadline caps the late finish when earlier. Total float is the working
  hours from finish to late finish; a task is critical when it is zero or less.
- The binding deadline of a task is the task whose own deadline sets its late finish, directly or
  carried back from a successor; none when the late finish comes from the project's finish. Among
  candidates for the late finish the earliest wins; on equal instants a deadline wins over the
  project's finish, and between deadlines the task first in natural id order wins.
- Groups are summaries: earliest start, latest finish, latest late finish, hours and percent
  complete over the tasks beneath that are not cancelled; critical when any task beneath is. A
  group's status is derived from the tasks beneath it: cancelled when it has tasks and every one is
  cancelled; done when every task is done or cancelled and at least one is done; in progress when
  any task has started or is done; otherwise not started, as a group with no task beneath it is.
- Ready is the spec's rule, its one home (docs/SPEC.md section 5, Ready); `_Run._ready` holds it.
- The passes run on any placement of the open tasks, the forward pass's own or a solver's
  (`dated`). A placement may add resource links: when a task waited for a resource another
  task held, the earlier task counts as its predecessor, at lag zero, and the backward pass
  runs over the dependencies and these links together.
- The task that held a task up is the predecessor whose finish plus lag set its start (passing
  through cancelled ones to the task that set theirs), the latest such boundary winning and, on
  equal boundaries, the id first in natural order; none when the data date or the
  start-no-earlier-than date is as late. A task placed later than its dependencies allow was held by
  a resource: the task, among those sharing a resource with it, after whose release it starts at its
  first working slot, with the resource full until then, named with that resource (a role's id, or
  `category:<name>` for a category held one at a time); the latest release wins, then the id first
  in natural order, then the resource first in text order. Every such task is a resource link.
- Lateness is the calendar hours an open task with a deadline is scheduled to finish past it, 0
  when it meets it; above 0 the task will miss its deadline. A done task's finish is its actual
  one, not the schedule's, so it has none. An open task is late when its deadline is before the
  data date.
- An open task's segments are the runs of its working slots from its start (its resume) to its
  finish. Today is the open tasks with a segment inside the data date's day in the human's time
  zone, in the order their first segment starts, then natural id order.
  The fixed blocks listed are the occurrences that overlap the schedule's weeks, from the Monday
  that begins the data date's week to the Monday after the week of the latest finish, both in the
  human's time zone.

On the slot grid, the data date and a start-no-earlier-than date round up to the next boundary,
and a deadline rounds down where it caps a late finish or measures lateness; a milestone sits at
its earliest boundary, even in non-working time.
"""

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from datetime import datetime, time, timedelta, timezone, tzinfo

from cranepm.domain.model import SLOTS_PER_HOUR, State, Status, Task
from cranepm.engine.errors import CycleError, SchedulingInputError
from cranepm.engine.schedule import AvailabilityInterval, BlockOccurrence, HeldUp, HoldKind, ProjectSchedule, Schedule, TaskSchedule
from cranepm.engine.slots import (
    IntersectionSlots, ResourceSlots, WorkingSlots, instant_of, slot_ceil, slot_floor, utc_day_of,
)
from cranepm.engine.weeks import weekly_hours


def natural_key(ident: str) -> tuple[tuple[int, int, str], ...]:
    """Order ids so that `a-2` comes before `a-10`."""
    return tuple((0, int(part), "") if part.isdigit() else (1, 0, part) for part in ident.split("-"))  # pragma: no mutate (equivalent tags: only digits-before-words decides; test_natural_key_order pins it)


def _slots(hours: float) -> int:
    return round(hours * SLOTS_PER_HOUR)


@dataclass(frozen=True)
class _Edge:
    predecessor: str
    successor: str
    lag: int


@dataclass(frozen=True)
class Placement:
    """Where the open tasks run, as slot boundaries: each task's start (its resume for a task in
    progress) and finish, and, for each task, the resources it holds with its demand on each (its
    owner, the human's attended share for attended agent work, and its category when that is
    held one at a time), with each resource's capacity in the same units; a task holding no
    resource, such as a milestone, is absent from `holds`. A resource's key is its id or
    `category:<name>`."""

    start: Mapping[str, int]
    finish: Mapping[str, int]
    holds: Mapping[str, Mapping[str, int]]
    capacity: Mapping[str, int]


class CpmScheduler:
    """Forward and backward passes over working slots; no resource leveling."""

    def __init__(self, attended_with: str = "human") -> None:
        self.attended_with = attended_with

    def schedule(self, state: State, data_date: datetime, zones: Mapping[str, tzinfo]) -> Schedule:
        return _Run(state, data_date, zones, self.attended_with).result()


def check_network(state: State, zones: Mapping[str, tzinfo], attended_with: str = "human") -> None:
    """The checks a run makes before it places any task, with nothing placed or solved: a dependency
    cycle raises `CycleError` naming its tasks, and an owner with no availability, or a zone not
    given, raises `SchedulingInputError`."""
    _Run(state, instant_of(0), zones, attended_with)  # pragma: no mutate (equivalent: the data date decides nothing a run checks before placing)


def resource_slots(state: State, zones: Mapping[str, tzinfo]) -> dict[str, WorkingSlots]:
    """The working slots of each resource with an availability, by its id; `zones` maps each availability's zone
    name to its tzinfo, and a zone not given raises `SchedulingInputError`."""
    result: dict[str, WorkingSlots] = {}
    for a in state.availabilities:
        if a.timezone not in zones:
            raise SchedulingInputError(f"no zone given for {a.timezone!r} (availability of {a.resource_id})")
        result[a.resource_id] = ResourceSlots(a, zones[a.timezone])
    return result


def task_slots(task: Task, slots: Mapping[str, WorkingSlots], attended_with: str) -> WorkingSlots:
    """The slots `task` can work in, of the resources' `slots`: its owner's, and for attended work those
    `attended_with`, the human, can work in too; an owner, or for attended work the human, with no slots raises
    `SchedulingInputError`."""
    owner = slots.get(task.owner)
    if owner is None:
        raise SchedulingInputError(f"{task.id}: owner {task.owner!r} has no availability")
    if not task.attended or task.owner == attended_with:
        return owner
    companion = slots.get(attended_with)
    if companion is None:
        raise SchedulingInputError(f"{task.id}: attended work needs the availability of {attended_with!r}")
    return IntersectionSlots([owner, companion])


class _Run:
    def __init__(self, state: State, data_date: datetime, zones: Mapping[str, tzinfo], attended_with: str) -> None:
        self.state = state
        self.data_date = data_date
        self.dd = slot_ceil(data_date)
        self.by_id = {t.id: t for t in state.tasks}
        self.groups = {g.id: g for g in state.groups}
        self.project_ids = {p.id for p in state.projects}
        self.children: dict[str, list[str]] = {g.id: [] for g in state.groups}
        for ident, parent in [*((g.id, g.parent) for g in state.groups), *((t.id, t.parent) for t in state.tasks)]:
            if parent in self.children:
                self.children[parent].append(ident)
        self.task_ids = sorted(self.by_id, key=natural_key)  # pragma: no mutate (equivalent: every use of `task_ids` is order-free or re-sorted)
        self.resource_slots = resource_slots(state, zones)
        self.attended_with = attended_with
        self.human_zone = human_zone(state, zones, attended_with)
        self.edges = self._edges()
        self.succ: dict[str, list[_Edge]] = {s: [] for s in self.task_ids}
        self.pred: dict[str, list[_Edge]] = {s: [] for s in self.task_ids}
        for e in self.edges:
            self.succ[e.predecessor].append(e)
            self.pred[e.successor].append(e)
        self.order = self._topological_order()
        self.task_slots = {s: self._slots_for(self.by_id[s]) for s in self.task_ids}
        categories = {p.id: p.category for p in state.projects}
        self.category_of = {t.id: categories[state.project_of[t.id]] for t in state.tasks}
        human = next((r for r in state.resources if r.id == attended_with), None)
        self.attended_share = 0.5 if human is None else human.attended_share  # pragma: no mutate (0.5 serves a state with no human, where no attended task can be placed)

    # ----- structure -----

    def _slots_for(self, task: Task) -> WorkingSlots:
        return task_slots(task, self.resource_slots, self.attended_with)

    def tasks_under(self, ident: str) -> list[str]:
        """The tasks beneath a group, or the task itself."""
        if ident in self.by_id:
            return [ident]
        return [task_id for child in self.children[ident] for task_id in self.tasks_under(child)]

    def _edges(self) -> list[_Edge]:
        lags: dict[tuple[str, str], int] = {}
        for task_id in self.task_ids:
            for dep in self.by_id[task_id].dependencies:
                for p in self.tasks_under(dep.predecessor):
                    if p == task_id:
                        raise CycleError((task_id,))
                    key = (p, task_id)
                    lags[key] = max(lags.get(key, 0), _slots(dep.lag_hours))
        return [_Edge(p, s, lag) for (p, s), lag in sorted(lags.items(), key=lambda kv: (natural_key(kv[0][0]), natural_key(kv[0][1])))]  # pragma: no mutate (equivalent: edge order never decides; passes take max and min, the cycle search takes min)

    def _topological_order(self) -> list[str]:
        indegree = {s: len(self.pred[s]) for s in self.task_ids}
        ready = sorted((s for s, d in indegree.items() if d == 0), key=natural_key)  # pragma: no mutate (equivalent: any topological order gives the same passes)
        order: list[str] = []
        while ready:
            current = ready.pop(0)
            order.append(current)
            for e in self.succ[current]:
                indegree[e.successor] -= 1
                if indegree[e.successor] == 0:
                    ready.append(e.successor)
                    ready.sort(key=natural_key)  # pragma: no mutate (equivalent: any topological order gives the same passes)
        if len(order) < len(self.task_ids):
            raise CycleError(self._find_cycle(set(self.task_ids) - set(order)))
        return order

    def _find_cycle(self, remaining: set[str]) -> tuple[str, ...]:
        """A cycle among the tasks the topological order left out, from predecessor to successor.

        Every task left out has a predecessor also left out, so walking predecessors from any
        of them revisits a task; a task downstream of a cycle may have no successor left out.
        """
        path: list[str] = []
        seen: dict[str, int] = {}
        current = min(remaining, key=natural_key)
        while current not in seen:
            seen[current] = len(path)
            path.append(current)
            current = min((e.predecessor for e in self.pred[current] if e.predecessor in remaining), key=natural_key)
        cycle = path[seen[current]:][::-1]
        first = cycle.index(min(cycle, key=natural_key))
        return tuple(cycle[first:] + cycle[:first])

    def _deadline(self, ident: str) -> tuple[int, str] | None:
        """A task's own deadline, as a boundary, with the task's id."""
        task = self.by_id[ident]
        return None if task.deadline is None else (slot_floor(task.deadline.at), ident)

    def _snet(self, ident: str) -> int | None:
        """A task's own start-no-earlier-than date, as a boundary; None for a group, which carries none."""
        task = self.by_id.get(ident)
        return None if task is None or task.start_no_earlier_than is None else slot_ceil(task.start_no_earlier_than)

    # ----- passes -----

    def forward(self) -> tuple[dict[str, int | None], dict[str, int | None]]:
        """Early start and finish boundaries; None for cancelled tasks."""
        start: dict[str, int | None] = {}
        finish: dict[str, int | None] = {}
        pass_through: dict[str, int | None] = {}
        for ident in self.order:
            task, slots = self.by_id[ident], self.task_slots[ident]
            constraints = []
            for e in self.pred[ident]:
                cancelled = self.by_id[e.predecessor].status is Status.CANCELLED
                before = pass_through[e.predecessor] if cancelled else finish[e.predecessor]
                if before is not None:
                    constraints.append(slots.advance(before, e.lag))
            if task.status is Status.CANCELLED:
                pass_through[ident] = max(constraints) if constraints else None
                start[ident] = finish[ident] = None
                continue
            if task.status is Status.DONE:
                assert task.actual_start is not None and task.actual_finish is not None  # pragma: no mutate (narrows types only; the domain model guarantees both)
                start[ident], finish[ident] = slot_floor(task.actual_start), slot_ceil(task.actual_finish)
                continue
            if task.status is Status.IN_PROGRESS:
                assert task.actual_start is not None and task.remaining_hours is not None  # pragma: no mutate (narrows types only; the domain model guarantees both)
                start[ident] = self.dd  # resumes from the data date; `held_up` reads it, the result shows the actual start
                finish[ident] = slots.advance(self.dd, _slots(task.remaining_hours))
                continue
            snet = self._snet(ident)
            earliest = max([self.dd, *constraints, *([snet] if snet is not None else [])])
            if task.hours == 0:
                start[ident] = finish[ident] = earliest
            else:
                first = slots.first_at_or_after(earliest)
                start[ident], finish[ident] = first, slots.advance(first, _slots(task.hours))
        return start, finish

    def backward(self, finish: Mapping[str, int | None],
                 links: Iterable[_Edge] = ()) -> tuple[dict[str, int | None], dict[str, int | None]]:
        """Late finish and late start boundaries over the dependencies and the resource `links`;
        None for done and cancelled tasks.

        Also records each task's binding deadline in `self.binding` (None when none binds).
        """
        succ = {s: list(edges) for s, edges in self.succ.items()}
        for link in links:
            succ[link.predecessor].append(link)
        project_finish: dict[str, int] = {}
        for ident in self.task_ids:
            f = finish[ident]
            if f is not None:
                for pid in self.state.above[ident] & self.project_ids:
                    project_finish[pid] = max(project_finish.get(pid, f), f)
        late_finish: dict[str, int | None] = {}
        late_start: dict[str, int | None] = {}
        pass_through: dict[str, tuple[int, str | None] | None] = {}
        self.binding: dict[str, str | None] = {}
        for ident in reversed(self._order_with(succ)):
            task, slots = self.by_id[ident], self.task_slots[ident]
            if task.status is Status.DONE:
                late_finish[ident] = late_start[ident] = None
                self.binding[ident] = None
                continue
            constraints: list[tuple[int, str | None]] = []
            for e in succ[ident]:
                successor = self.by_id[e.successor]
                if successor.status is Status.DONE:
                    continue
                if successor.status is Status.CANCELLED:
                    carried = pass_through[e.successor]
                    if carried is not None:
                        constraints.append((self.task_slots[e.successor].retreat(carried[0], e.lag), carried[1]))
                    continue
                after = late_start[e.successor]
                if after is not None:
                    constraints.append((self.task_slots[e.successor].retreat(after, e.lag), self.binding[e.successor]))
            if task.status is Status.CANCELLED:
                pass_through[ident] = _earliest(constraints) if constraints else None
                late_finish[ident] = late_start[ident] = None
                self.binding[ident] = None
                continue
            anchor: list[tuple[int, str | None]] = [(project_finish[self.state.project_of[ident]], None)]
            candidates = constraints if constraints else anchor
            deadline = self._deadline(ident)
            if deadline is not None:
                candidates = [*candidates, deadline]
            lf, self.binding[ident] = _earliest(candidates)
            if task.hours == 0 and task.status is Status.NOT_STARTED:
                late_finish[ident] = late_start[ident] = lf
                continue
            lf = slots.last_before(lf) + 1
            work = task.remaining_hours if task.status is Status.IN_PROGRESS else task.hours
            assert work is not None
            late_finish[ident], late_start[ident] = lf, slots.retreat(lf, _slots(work))
        return late_finish, late_start

    def _order_with(self, succ: Mapping[str, list[_Edge]]) -> list[str]:
        """A topological order over the dependencies and resource links. Edges at a done task are
        left out: the backward pass neither reads a done successor nor dates a done task, and a done
        task's dates need not follow its dependencies. Every other edge runs from a placed finish to
        a start no earlier, and a link from a task with work, so together they close no cycle."""
        live = {s: [e for e in edges if Status.DONE not in (self.by_id[s].status, self.by_id[e.successor].status)]
                for s, edges in succ.items()}
        indegree = {s: 0 for s in self.task_ids}
        for edges in live.values():
            for e in edges:
                indegree[e.successor] += 1
        ready = sorted((s for s, d in indegree.items() if d == 0), key=natural_key)  # pragma: no mutate (equivalent: any topological order gives the same passes)
        order: list[str] = []
        while ready:
            current = ready.pop(0)
            order.append(current)
            for e in live[current]:
                indegree[e.successor] -= 1
                if indegree[e.successor] == 0:
                    ready.append(e.successor)
                    ready.sort(key=natural_key)  # pragma: no mutate (equivalent: any topological order gives the same passes)
        return order

    # ----- what held each task up -----

    def _dependency_bounds(self, finish: Mapping[str, int | None]) -> dict[str, list[tuple[int, str]]]:
        """For each task, every predecessor's finish plus lag on the task's slots, named by the task
        whose finish it is: through a cancelled predecessor, the task whose finish set its pass."""
        through: dict[str, tuple[int, str] | None] = {}
        bounds: dict[str, list[tuple[int, str]]] = {}
        for ident in self.order:
            slots = self.task_slots[ident]
            found: list[tuple[int, str]] = []
            for e in self.pred[ident]:
                if self.by_id[e.predecessor].status is Status.CANCELLED:
                    before = through[e.predecessor]
                else:
                    done_at = finish[e.predecessor]
                    assert done_at is not None  # pragma: no mutate (narrows types only: every task not cancelled has a finish)
                    before = (done_at, e.predecessor)
                if before is not None:
                    found.append((slots.advance(before[0], e.lag), before[1]))
            bounds[ident] = found
            if self.by_id[ident].status is Status.CANCELLED:
                through[ident] = _latest(found)
        return bounds

    def held_up(self, start: Mapping[str, int | None], finish: Mapping[str, int | None],
                placement: Placement | None = None) -> tuple[dict[str, HeldUp | None], list[_Edge]]:
        """The task that held each open task up, and the resource links (module docstring)."""
        bounds = self._dependency_bounds(finish)
        held: dict[str, HeldUp | None] = {}
        links: list[_Edge] = []
        for ident in self.task_ids:
            task = self.by_id[ident]
            begin = start[ident]
            if task.status not in (Status.NOT_STARTED, Status.IN_PROGRESS):
                held[ident] = None
                continue
            assert begin is not None  # pragma: no mutate (narrows types only: every open task has a start)
            slots = self.task_slots[ident]
            fixed = [self.dd, *([snet] if (snet := self._snet(ident)) is not None and task.status is Status.NOT_STARTED else [])]
            earliest = max([*fixed, *(b for b, _ in bounds[ident])])
            allowed = slots.first_at_or_after(earliest)
            if begin <= allowed:
                by = _latest([b for b in bounds[ident] if b[0] == earliest])
                held[ident] = None if by is None else HeldUp(by[1], HoldKind.DEPENDENCY)
                continue
            releases = [] if placement is None else self._releases(ident, begin, placement)  # pragma: no mutate (CPM's own placement starts each task where its dependencies allow, so it never reaches here)
            for other in dict.fromkeys(other for _, other, _ in releases):
                links.append(_Edge(other, ident, 0))
            last = min(releases, key=lambda r: (-r[0], natural_key(r[1]), r[2]), default=None)
            held[ident] = None if last is None else HeldUp(last[1], HoldKind.RESOURCE, last[2])
        return held, links

    def _releases(self, ident: str, begin: int, placement: Placement) -> list[tuple[int, str, str]]:
        """The tasks sharing a resource with `ident` after whose release it starts at its first
        working slot, the resource too full in the slot before the release to take `ident`: each
        release, its task and the resource's key."""
        slots, found = self.task_slots[ident], []
        for key, demand in placement.holds.get(ident, {}).items():  # pragma: no mutate (the default serves a milestone placed late, which a finished solve never does)
            users = [s for s in self.task_ids if key in placement.holds.get(s, {}) and s != ident]
            for other in users:
                released = placement.finish[other]
                if released > begin or slots.first_at_or_after(released) != begin:
                    continue
                busy = sum(placement.holds[s][key] for s in users
                           if placement.start[s] <= released - 1 < placement.finish[s])
                if busy + demand > placement.capacity[key]:
                    found.append((released, other, key))
        return sorted(set(found))

    # ----- derived values -----

    def _resolved_predecessors(self, ident: str) -> set[str]:
        """Tasks this task waits on, passing through cancelled ones; none for a group, which carries no dependency."""
        found: set[str] = set()
        task = self.by_id.get(ident)
        pending = [] if task is None else [d.predecessor for d in task.dependencies]
        visited: set[str] = set()
        while pending:
            p = pending.pop()
            if p in visited:
                continue
            visited.add(p)  # pragma: no mutate (equivalent: `found` is a set and the network is acyclic, so revisits change nothing)
            for task_id in self.tasks_under(p):
                if self.by_id[task_id].status is Status.CANCELLED:
                    pending.extend(d.predecessor for d in self.by_id[task_id].dependencies)
                else:
                    found.add(task_id)
        return found

    def derived_status(self, ident: str) -> Status:
        """A task's input status, or a group's status derived from the tasks beneath it."""
        if ident in self.by_id:
            return self.by_id[ident].status
        statuses = [self.by_id[task_id].status for task_id in self.tasks_under(ident)]
        if statuses and all(s is Status.CANCELLED for s in statuses):
            return Status.CANCELLED
        if Status.DONE in statuses and all(s in (Status.DONE, Status.CANCELLED) for s in statuses):
            return Status.DONE
        if any(s in (Status.IN_PROGRESS, Status.DONE) for s in statuses):
            return Status.IN_PROGRESS
        return Status.NOT_STARTED

    def _ready(self, ident: str) -> bool:
        if self.derived_status(ident) is not Status.NOT_STARTED:
            return False
        snet = self._snet(ident)
        if snet is not None and snet > self.dd:
            return False
        return all(self.by_id[p].status is Status.DONE for p in self._resolved_predecessors(ident))

    def _done_hours(self, task: Task) -> float:
        if task.status is Status.DONE:
            return task.hours
        if task.status is Status.IN_PROGRESS:
            assert task.remaining_hours is not None
            return max(task.hours - task.remaining_hours, 0.0)
        return 0.0

    def _percent(self, task_ids: Iterable[str]) -> float:
        counted = [self.by_id[s] for s in task_ids if self.by_id[s].status is not Status.CANCELLED]
        total = sum(t.hours for t in counted)
        return 100.0 * sum(self._done_hours(t) for t in counted) / total if total else 0.0

    def _lateness_hours(self, task: Task, finish: int | None) -> float | None:
        """Calendar hours an open task's scheduled finish lands past its deadline, 0 when met; None
        without a deadline, and for a done or cancelled task."""
        if task.deadline is None or finish is None or task.status not in (Status.NOT_STARTED, Status.IN_PROGRESS):
            return None
        return max(0, finish - slot_floor(task.deadline.at)) / SLOTS_PER_HOUR

    def _late(self, task: Task) -> bool:
        """An open task whose deadline, hard or soft, is before the data date."""
        return (task.status in (Status.NOT_STARTED, Status.IN_PROGRESS) and task.deadline is not None
                and task.deadline.at < self.data_date)

    def result(self) -> Schedule:
        """The schedule on the forward pass's own placement: CPM without leveling."""
        start, finish = self.forward()
        return self.dated(start, finish)

    def dated(self, start: Mapping[str, int | None], finish: Mapping[str, int | None],
              placement: Placement | None = None) -> Schedule:
        """The schedule for a placement: the forward pass's own, or a solver's with the resources
        each task holds (`placement`), whose waits become resource links."""
        held, links = self.held_up(start, finish, placement)
        late_finish, _ = self.backward(finish, links)
        tasks: dict[str, TaskSchedule] = {}
        for ident in self.task_ids:
            task = self.by_id[ident]
            s, f, lf = start[ident], finish[ident], late_finish[ident]
            float_slots = self.task_slots[ident].count(f, lf) if f is not None and lf is not None else None
            tasks[ident] = TaskSchedule(
                id=ident,
                status=self.derived_status(ident),
                start=task.actual_start if task.status is Status.IN_PROGRESS else _instant(s),
                finish=_instant(f),
                late_finish=_instant(lf),
                total_float_hours=None if float_slots is None else float_slots / SLOTS_PER_HOUR,
                critical=float_slots is not None and float_slots <= 0,
                milestone=task.hours == 0,
                ready=self._ready(ident),
                percent_complete=self._percent([ident]),
                hours=task.hours,
                binding_deadline=self.binding[ident],
                held_up_by=held[ident],
                lateness_hours=self._lateness_hours(task, f),
                late=self._late(task),
                segments=self._segments(ident, s, f),
            )
        for ident in sorted(self.groups, key=natural_key):  # pragma: no mutate (equivalent: the result is re-sorted below)
            below = [tasks[task_id] for task_id in self.tasks_under(ident) if self.by_id[task_id].status is not Status.CANCELLED]
            tasks[ident] = TaskSchedule(
                id=ident,
                status=self.derived_status(ident),
                start=min((t.start for t in below if t.start is not None), default=None),
                finish=max((t.finish for t in below if t.finish is not None), default=None),
                late_finish=max((t.late_finish for t in below if t.late_finish is not None), default=None),
                total_float_hours=None,
                critical=any(t.critical for t in below),
                milestone=False,
                ready=self._ready(ident),
                percent_complete=self._percent(self.tasks_under(ident)),
                hours=sum(t.hours for t in below),
            )
        projects: dict[str, ProjectSchedule] = {}
        for p in sorted(self.state.projects, key=lambda p: p.id):
            beneath = [s for s in self.task_ids if p.id in self.state.above[s]]
            live = [tasks[s] for s in beneath if self.by_id[s].status is not Status.CANCELLED]
            projects[p.id] = ProjectSchedule(
                id=p.id,
                start=min((t.start for t in live if t.start is not None), default=None),
                finish=max((t.finish for t in live if t.finish is not None), default=None),
                complete=bool(beneath) and all(self.by_id[s].status in (Status.DONE, Status.CANCELLED) for s in beneath),
                percent_complete=self._percent(beneath),
            )
        ordered = {s: tasks[s] for s in sorted(tasks, key=lambda s: (self.state.project_of[s], natural_key(s)))}
        weeks = self._weeks(tasks)
        return Schedule(data_date=self.data_date, tasks=ordered, projects=projects, weeks=weeks, today=self._today(tasks),
                        fixed_blocks=self._fixed_blocks(*weeks), availability=self._availability(*weeks),
                        weekly=weekly_hours(self, {i: tasks[i].segments for i in self.task_ids}, weeks))

    # ----- the day and the weeks -----

    def _segments(self, ident: str, start: int | None, finish: int | None) -> tuple[tuple[datetime, datetime], ...]:
        """The runs of an open task's working slots in [start, finish), as UTC instants."""
        if self.by_id[ident].status not in (Status.NOT_STARTED, Status.IN_PROGRESS):
            return ()
        assert start is not None and finish is not None  # pragma: no mutate (narrows types only: every open task has a start and a finish)
        slots = self.task_slots[ident]
        runs: list[list[int]] = []
        slot = slots.first_at_or_after(start)
        while slot < finish:
            if runs and runs[-1][1] == slot:
                runs[-1][1] = slot + 1
            else:
                runs.append([slot, slot + 1])
            slot = slots.first_at_or_after(slot + 1)
        return tuple((instant_of(a), instant_of(b)) for a, b in runs)

    def _local_midnight(self, day_of: datetime, days: int) -> datetime:
        """The human's midnight `days` days after the local day holding `day_of`."""
        local = day_of.astimezone(self.human_zone).date() + timedelta(days=days)
        return datetime.combine(local, time(), tzinfo=self.human_zone)

    def _today(self, tasks: Mapping[str, TaskSchedule]) -> tuple[str, ...]:
        """The tasks working on the data date's day in the human's zone, by their first start that day. Every
        segment starts at or after the data date, so a task works that day when its first one starts before
        the next midnight."""
        end = self._local_midnight(self.data_date, 1)
        first = {i: tasks[i].segments[0][0] for i in self.task_ids if tasks[i].segments and tasks[i].segments[0][0] < end}
        return tuple(sorted(first, key=lambda i: (first[i], natural_key(i))))

    def _weeks(self, tasks: Mapping[str, TaskSchedule]) -> tuple[datetime, datetime]:
        """The schedule's weeks: from the Monday that begins the data date's week to the Monday after the
        week of the latest finish, both midnights in the human's zone (Schedule)."""
        monday = self.data_date.astimezone(self.human_zone).weekday()
        begin = self._local_midnight(self.data_date, -monday)
        last = max([self.data_date, *(t.finish for t in tasks.values() if t.finish is not None)])
        end = self._local_midnight(last, 7 - last.astimezone(self.human_zone).weekday())
        return begin, end

    def _fixed_blocks(self, begin: datetime, end: datetime) -> tuple[BlockOccurrence, ...]:
        """Every fixed block's occurrences that overlap [begin, end)."""
        found = [BlockOccurrence(block.title, resource, occ_start, occ_end)
                 for resource, slots in self.resource_slots.items() if isinstance(slots, ResourceSlots)
                 for block, occ_start, occ_end in slots.occurrences(begin, end)]
        return tuple(sorted(found, key=lambda b: (b.start, b.resource, b.title)))

    def _availability(self, begin: datetime, end: datetime) -> tuple[AvailabilityInterval, ...]:
        """Each resource's runs of working time inside [begin, end)."""
        found = [AvailabilityInterval(resource, instant_of(a), instant_of(b))
                 for resource, slots in self.resource_slots.items()
                 for a, b in slots.runs(slot_ceil(begin), slot_floor(end))]
        return tuple(sorted(found, key=lambda i: (i.start, i.resource)))


def human_zone(state: State, zones: Mapping[str, tzinfo], human: str) -> tzinfo:
    """The human's time zone, from the human's availability; UTC without one."""
    for a in state.availabilities:
        if a.resource_id == human:
            return zones[a.timezone]
    return timezone.utc


def _latest(candidates: list[tuple[int, str]]) -> tuple[int, str] | None:
    """The latest boundary, named by its task; on equal boundaries the id first in natural order."""
    if not candidates:
        return None
    return min(candidates, key=lambda c: (-c[0], natural_key(c[1])))


def _earliest(candidates: list[tuple[int, str | None]]) -> tuple[int, str | None]:
    """The earliest late-finish candidate; on equal instants a deadline beats the project's finish (None),
    and between deadlines the id first in natural order wins."""
    return min(candidates, key=lambda c: (c[0], c[1] is None, natural_key(c[1]) if c[1] is not None else ()))


def _instant(boundary: int | None) -> datetime | None:
    return None if boundary is None else instant_of(boundary)
