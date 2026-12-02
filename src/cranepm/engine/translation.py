"""The translation between CranePM's state and PyJobShop's model on OR-Tools CP-SAT, and back. The
model is derived on every run and never stored.

- One grid slot is one solver time unit, and solver time 0 is the data date's boundary on the
  grid; every calendar fact comes from `engine.slots`, so CranePM's tested slot math stays the one
  home of availability.
- Each renewable resource a task occupies becomes a PyJobShop `Renewable` of its capacity,
  whose breaks are the runs of slots in which it is not available; a task allows breaks, so it
  pauses across them and works exactly its hours of working slots. Each category held one at a
  time is a `Renewable` of capacity 1 with no breaks.
- The human's capacity counts in quarters: the human's own task takes all four, and attended
  agent work its attended share of them, while it runs only where the agents and the human are
  both available. Every other task occupies its owner at demand 1. A milestone, and a cancelled
  task, which passes its dependencies through at zero duration, occupy no resource.
- Done tasks are not modelled: their finish plus lag sets an earliest start, as a
  start-no-earlier-than date does. Tasks in progress are placed like tasks not started, for
  their remaining hours.
- A cancelled task passes on, as in the CPM pass, its predecessors' latest finish plus lag,
  through cancelled ones. When no predecessor is open, what it passes on is known before the
  solve and may lie before the data date, where no solver task sits, so it sets its successors'
  earliest start as a done finish does, and its dependencies out are left out of the model; so
  are those of a cancelled task with no predecessor, which passes nothing on. Only a cancelled
  task with an open predecessor, whose finish is at or after the data date, passes on in the model.
- A dependency with lag is a wait task on the successor's working slots, at demand 0, between
  the two, so the lag counts on the successor's slots as the CPM pass counts it.
- The serial placement puts every task one after another in dependency order on its own slots;
  that placement is always feasible. The starting schedule, which the scheduler's first stage
  starts from, is the serial placement, or a schedule generation scheme's placement under a
  priority rule (`engine.generation`): LFT orders the tasks by their late finish from the CPM
  backward pass over the dependencies alone, EDD by the deadline that binds that late finish,
  the task's own or a successor's, with no deadline last and ties by late finish; both break
  remaining ties by the dependency order.
- Every task and every lag ends by the horizon; past it no break is modelled. The horizon is
  the later end of the two placements and a day, so it never cuts off the starting schedule,
  but it can cut off a schedule the objective prefers. The proven horizon (`proven_horizon`)
  cannot.
  Moving one task earlier alone, where precedence and capacity allow, lowers its finish and
  raises no tier, so in a schedule the objective prefers every task begins at its earliest
  start, or at the first slot where it can work at or after a predecessor's finish plus lag,
  or at or after the finish of a task that held a resource it needs in the slots it would move
  into. Followed back, those links reach an earliest start through distinct tasks and lags,
  each spanning at most its longest span on its own slots from any start. So every such
  schedule ends by the latest earliest start plus every task's and every lag's longest span,
  taken over the window that sum reaches; the proven horizon is that, or the later end of the
  two placements when later. A translation given a `horizon` takes it instead.
- Ids are visited in natural order and edges in their sorted order, so the same state builds
  the same model, variable for variable, whatever order the input lists them in.
"""

import math
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from typing import Literal

import numpy as np
from ortools.sat.python.cp_model import CpModel, IntVar
from pyjobshop import Model
from pyjobshop.solvers.ortools.CPModel import CPModel

from cranepm.domain.model import SLOTS_PER_HOUR, Status, Task
from cranepm.engine.critical_path import Placement, _Run, _slots
from cranepm.engine.generation import Job, Priority, Scheme, generate
from cranepm.engine.slots import WorkingSlots, slot_ceil, slot_floor, utc_day_of
from cranepm.engine.weeks import QUARTERS

SLOTS_PER_DAY = 24 * SLOTS_PER_HOUR

Rule = Literal["lft", "edd"]
Start = tuple[Scheme, Rule] | None  # a scheme under a priority rule, or None for the serial placement


@dataclass(frozen=True)
class SolverTask:
    """One CranePM task in the solver: its work in slots, and its start and end variables."""

    id: str
    work: int
    start: IntVar
    end: IntVar


class Translation:
    """A CranePM run's open and cancelled tasks as a PyJobShop model on CP-SAT (module docstring);
    `start` names the starting schedule, and `horizon`, when given, is the horizon."""

    def __init__(self, run: _Run, start: Start = None, horizon: int | None = None) -> None:
        self.run = run
        self.dd = run.dd
        by_id = run.by_id
        self.modelled = [i for i in run.task_ids if by_id[i].status is not Status.DONE]
        self.open = [i for i in self.modelled if by_id[i].status is not Status.CANCELLED]
        self.work = {i: self._work_of(by_id[i]) for i in self.modelled}
        self.done_finish = {i: slot_ceil(by_id[i].actual_finish) for i in run.task_ids  # type: ignore[arg-type]
                            if by_id[i].status is Status.DONE}
        self.passes, self.known = self._passes()
        self.earliest = self._earliest()
        self.category_of = run.category_of
        self.attended_share = run.attended_share
        one_at_a_time = {c.name for c in run.state.categories if c.one_at_a_time}
        self.holds = {i: self._holds(by_id[i], one_at_a_time) for i in self.modelled}
        self.capacity = {r.id: r.capacity * (QUARTERS if r.id == run.attended_with else 1) for r in run.state.resources}
        self.capacity |= {k: 1 for k in sorted({k for ks in self.holds.values() for k in ks if k.startswith("category:")})}
        self.serial = self._serial()
        self.starting = self._starting(start)
        self.placed = max([self.dd, *(f for placement in (self.serial, self.starting) for _, f in placement.values())])
        self.horizon = self.placed + SLOTS_PER_DAY - self.dd if horizon is None else horizon
        self._build()

    # ----- what each task is -----

    def _work_of(self, task: Task) -> int:
        if task.status is Status.CANCELLED:
            return 0
        if task.status is Status.IN_PROGRESS:
            assert task.remaining_hours is not None  # pragma: no mutate (narrows types only; the domain model guarantees it)
            return _slots(task.remaining_hours)
        return _slots(task.hours)

    def _holds(self, task: Task, one_at_a_time: set[str]) -> dict[str, int]:
        """The resources a task holds while it runs, with its demand on each (module docstring)."""
        if self.work[task.id] == 0:
            return {}
        human = self.run.attended_with
        holds = {task.owner: QUARTERS if task.owner == human else 1}
        if task.attended and task.owner != human:
            holds[human] = round(self.attended_share * QUARTERS)
        category = self.category_of[task.id]
        if category in one_at_a_time:
            holds[f"category:{category}"] = 1
        return holds

    def slot_resources(self, ident: str) -> tuple[str, ...]:
        """The resources whose working slots a task works in: its owner, and the human too for
        attended agent work (`_Run._slots_for`)."""
        task = self.run.by_id[ident]
        if task.attended and task.owner != self.run.attended_with:
            return (task.owner, self.run.attended_with)
        return (task.owner,)

    def _earliest(self) -> dict[str, int]:
        """Each modelled task's earliest start, relative to the data date: its start-no-earlier-than
        date, and each finish known before the solve (`known`) plus lag on the task's own slots."""
        run = self.run
        earliest = {i: 0 for i in self.modelled}
        for e in run.edges:
            if e.predecessor in self.known and e.successor in earliest:
                bound = run.task_slots[e.successor].advance(self.known[e.predecessor], e.lag)
                earliest[e.successor] = max(earliest[e.successor], bound - self.dd)
        for i in self.modelled:
            snet = run.by_id[i].start_no_earlier_than
            if snet is not None and run.by_id[i].status is Status.NOT_STARTED:
                earliest[i] = max(earliest[i], slot_ceil(snet) - self.dd)
        return earliest

    def _passes(self) -> tuple[set[str], dict[str, int]]:
        """The modelled tasks that constrain their successors in the model, and the finishes known
        before the solve (module docstring): every task not cancelled passes, and a cancelled task
        with a predecessor that passes; a done task's finish is known, and so is what a cancelled
        task with no predecessor that passes carries on from its known ones, on its own slots."""
        run, found, known = self.run, set(), dict(self.done_finish)
        for i in run.order:
            if i not in self.work:
                continue
            if run.by_id[i].status is not Status.CANCELLED or any(e.predecessor in found for e in run.pred[i]):
                found.add(i)
                continue
            carried = [run.task_slots[i].advance(known[e.predecessor], e.lag) for e in run.pred[i] if e.predecessor in known]
            if carried:
                known[i] = max(carried)
        return found, known

    def _serial(self) -> dict[str, tuple[int, int]]:
        """The serial placement (module docstring): each modelled task's start and finish boundaries,
        every task with work after the one before it, in dependency order, on its own slots."""
        run, cursor = self.run, self.dd
        finish: dict[str, int] = {}
        placed: dict[str, tuple[int, int]] = {}
        for i in run.order:
            if i not in self.work:
                continue
            slots = run.task_slots[i]
            bounds = [self.dd + self.earliest[i]]
            bounds += [slots.advance(finish[e.predecessor], e.lag) for e in run.pred[i] if e.predecessor in self.passes]
            if self.work[i] == 0:
                placed[i] = (max(bounds), max(bounds))
            else:
                first = slots.first_at_or_after(max([cursor, *bounds]))
                placed[i] = (first, slots.advance(first, self.work[i]))
                cursor = placed[i][1]
            finish[i] = placed[i][1]
        return placed

    # ----- the starting schedule -----

    def _starting(self, start: Start) -> dict[str, tuple[int, int]]:
        """The placement the first stage starts from (module docstring): the serial placement, or
        `start`'s scheme under its rule."""
        if start is None:
            return self.serial
        scheme, rule = start
        return generate(self._jobs(), self._priority(rule), self.capacity, self.dd, scheme)

    def _jobs(self) -> list[Job]:
        """Each modelled task as the schemes see it: its earliest start, which holds each finish
        known before the solve plus lag, and each modelled predecessor that constrains it."""
        run = self.run
        return [Job(i, self.work[i], run.task_slots[i], self.holds[i], self.dd + self.earliest[i],
                    tuple((e.predecessor, e.lag) for e in run.pred[i] if e.predecessor in self.passes))
                for i in self.modelled]

    def _priority(self, rule: Rule) -> dict[str, Priority]:
        """Each modelled task's key under `rule`, lowest first (module docstring); a cancelled task,
        which has no late finish, comes after every task that has one."""
        run = self.run
        late_finish, _ = run.backward(run.forward()[1])
        position = {i: k for k, i in enumerate(run.order)}
        lft = {i: math.inf if (f := late_finish[i]) is None else f for i in self.modelled}
        if rule == "lft":
            return {i: (lft[i], position[i]) for i in self.modelled}
        return {i: (self._due(run.binding[i]), lft[i], position[i]) for i in self.modelled}

    def _due(self, binding: str | None) -> float:
        """The deadline of the task whose deadline binds a late finish, as a boundary; infinity, after
        every deadline, for none."""
        deadline = None if binding is None else self.run.by_id[binding].deadline
        return math.inf if deadline is None else slot_floor(deadline.at)

    def proven_horizon(self) -> int:
        """The proven horizon (module docstring), found over a window grown until the bound it gives
        lies inside it."""
        run = self.run
        counts: dict[str, tuple[WorkingSlots, list[int]]] = {}
        spans = [(i, self.work[i]) for i in self.modelled]
        spans += [(e.successor, e.lag) for e in run.edges if e.predecessor in self.passes and e.successor in self.work]
        for i, work in spans:
            if work:
                slots = run.task_slots[i]
                counts.setdefault(slots.name, (slots, []))[1].append(work)
        fixed = self.dd + max(self.earliest.values(), default=0)  # pragma: no mutate (equivalent at default=1: with no modelled task no span is added and `placed` is at least the data date)
        end = self.placed
        while (bound := fixed + sum(longest_spans(slots, works, self.dd, end) for slots, works in counts.values())) > end:
            end = bound
        return end - self.dd

    # ----- the model -----

    def _build(self) -> None:
        run, horizon = self.run, self.horizon
        model = Model()
        used = sorted({r for i in self.modelled for r in self.slot_resources(i)})
        renewables = {r: model.add_renewable(self.capacity[r], breaks=breaks(run.resource_slots[r], self.dd, horizon))
                      for r in used}
        for key in sorted(k for k in self.capacity if k.startswith("category:")):
            renewables[key] = model.add_renewable(1)
        solver_tasks = {}
        for i in self.modelled:
            task = model.add_task(earliest_start=self.earliest[i], latest_end=horizon, allow_breaks=True)
            solver_tasks[i] = task
            if self.work[i] == 0:
                model.add_mode(task, [], 0)
                continue
            slot_resources = self.slot_resources(i)
            resources = [*slot_resources, *(k for k in self.holds[i] if k.startswith("category:"))]
            demands = [self.holds[i].get(r, 0) for r in resources]
            model.add_mode(task, [renewables[r] for r in resources], self.work[i], demands)
        waits = []
        for e in run.edges:
            if e.predecessor not in self.passes or e.successor not in solver_tasks:
                continue
            before, after = solver_tasks[e.predecessor], solver_tasks[e.successor]
            if e.lag == 0:
                model.add_end_before_start(before, after)
                continue
            wait = model.add_task(latest_end=horizon, allow_breaks=True)  # pragma: no mutate (equivalent without latest_end: a lag ends before its successor starts, which ends by the horizon)
            model.add_mode(wait, [renewables[r] for r in self.slot_resources(e.successor)], e.lag)
            model.add_end_before_start(before, wait)
            model.add_end_before_start(wait, after)
            waits.append(wait)
        model.set_objective(weight_makespan=0)  # pragma: no mutate (equivalent: each stage replaces PyJobShop's objective with its own)
        self.cp = CPModel(model.data())
        index = {id(t): k for k, t in enumerate(model.tasks)}
        variables = self.cp.variables.task_vars
        self.tasks = {i: SolverTask(i, self.work[i], variables[index[id(t)]].start, variables[index[id(t)]].end)
                      for i, t in solver_tasks.items()}
        self.ends: list[IntVar] = [variables[index[id(t)]].end for t in [*solver_tasks.values(), *waits]]

    @property
    def model(self) -> CpModel:
        return self.cp.model  # type: ignore[no-any-return]

    # ----- and back -----

    def placement(self, value: Mapping[str, tuple[int, int]]) -> tuple[dict[str, int | None], dict[str, int | None], Placement]:
        """Start and finish boundaries for every task, from each modelled task's solved (start, end):
        done tasks keep their actual dates and cancelled tasks have none."""
        run = self.run
        start: dict[str, int | None] = {}
        finish: dict[str, int | None] = {}
        for i in run.task_ids:
            task = run.by_id[i]
            if task.status is Status.DONE:
                assert task.actual_start is not None  # pragma: no mutate (narrows types only; the domain model guarantees it)
                start[i], finish[i] = slot_floor(task.actual_start), self.done_finish[i]
            elif task.status is Status.CANCELLED:
                start[i] = finish[i] = None
            else:
                s, e = value[i]
                start[i], finish[i] = s + self.dd, e + self.dd
        placed = Placement(
            start={i: v for i, v in start.items() if v is not None},
            finish={i: v for i, v in finish.items() if v is not None},
            holds={i: h for i, h in self.holds.items() if h},
            capacity=self.capacity,
        )
        return start, finish, placed


def breaks(slots: WorkingSlots, dd: int, horizon: int) -> list[tuple[int, int]]:
    """The maximal runs of slots in [dd, dd + horizon) that are not working, relative to `dd`."""
    found: list[tuple[int, int]] = []
    cursor = dd
    day = utc_day_of(dd)
    while _first_boundary(day) < dd + horizon:  # pragma: no mutate (equivalent at `<=`: a day starting at the horizon adds no slot inside it)
        for s in slots.utc_day(day):
            if s < dd or s >= dd + horizon:  # pragma: no mutate (equivalent at `>`: the slot at the horizon closes the same last break)
                continue
            if s > cursor:
                found.append((cursor - dd, s - dd))
            cursor = s + 1
        day += timedelta(days=1)
    if cursor < dd + horizon:
        found.append((cursor - dd, horizon))
    return found


def longest_spans(slots: WorkingSlots, works: Sequence[int], start: int, end: int) -> int:
    """For each count in `works`, the longest it takes to work that many of `slots` from any start in
    [start, end], summed. The longest comes from `start` itself or from just after a working slot:
    across a gap a later start ends no later, and inside a run a later start ends at least as much later."""
    working = [s for a, b in slots.runs(start, end) for s in range(a, b)]
    inside, cursor = len(working), end
    for _ in range(max(works)):
        working.append(cursor := slots.first_at_or_after(cursor))
        cursor += 1
    at = np.array(working)
    return sum(max([int(at[n - 1]) + 1 - start, *(at[n:n + inside] - at[:inside]).tolist()]) for n in works)


def _first_boundary(day: date) -> int:
    """The boundary at the start of UTC day `day`."""
    return slot_ceil(datetime(day.year, day.month, day.day, tzinfo=timezone.utc))


def values(solved: Sequence[SolverTask], value: Callable[[IntVar], int]) -> dict[str, tuple[int, int]]:
    """Each task's solved (start, end), read through `value`, a solver's value function."""
    return {t.id: (value(t.start), value(t.end)) for t in solved}
