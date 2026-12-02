"""Property tests on random task networks.

Each example is a network from `property.networks.random_state(seed)`. The scheduler, PyJobShop
on CP-SAT, and the export run on it; the written file must validate against the schema, place
every open task within precedence, availability and capacity, satisfy invariants (i) and (ii)
with resource links and the group rule (`oracle.leveled`), and be deterministic. The CPM pass
alone, without leveling, still agrees with the independent recompute (`oracle.recompute`) and
satisfies the critical-path invariants (`oracle.invariants`). The scheduler's first stage starts
from a schedule of its model, whichever starting schedule it hints.
"""

import json
import os
import subprocess
import sys
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any
from unittest.mock import patch

from hypothesis import given, strategies as st
from jsonschema import Draft202012Validator
from ortools.sat.python import cp_model
from ortools.sat.python.cp_model import CpModel, CpSolver

from cranepm.engine.critical_path import CpmScheduler
from cranepm.engine.pyjobshop_scheduler import PyJobShopScheduler, SolverParameters
from cranepm.engine.translation import Translation
from cranepm.export.writer import export_json
from oracle.invariants import _t, check
from oracle.leveled import invariant_breaches, placement_breaches
from oracle.recompute import Network, mismatches
from oracle.worktime import QUARTER, WorkTime
from property.networks import random_state

ROOT = Path(__file__).resolve().parents[2]
SCHEMA = json.loads((ROOT / "contract" / "dashboard-data.schema.json").read_text())
SEEDS = st.integers(min_value=0, max_value=2**32 - 1)


def run(seed: int, scheduler: Any = None) -> tuple[Any, ...]:
    state, dd, zones = random_state(seed)
    text = export_json(state, (scheduler or PyJobShopScheduler()).schedule(state, dd, zones))
    return state, dd, zones, json.loads(text), text


# ----- checks used by the properties and their plants -----

def precedence_breaches(data: dict[str, Any], net: Network) -> list[str]:
    """A not-started task starts no earlier than each predecessor's finish plus lag (through cancelled ones)."""
    tasks = {t["id"]: t for t in data["tasks"]}
    w = net.work

    def bounds(into: WorkTime, p: str, lag: int) -> list[datetime]:
        if tasks[p]["status"] == "cancelled":
            return [into.advance(x, lag) for q, l2 in net.preds[p].items() for x in bounds(w[p], q, l2)]
        return [into.advance(_t(tasks[p]["finish"]), lag)]

    out = []
    for s in net.task_ids:
        t = tasks[s]
        if t["status"] != "not_started":
            continue
        for p, lag in net.preds[s].items():
            for b in bounds(w[s], p, lag):
                if _t(t["start"]) < b:
                    out.append(f"{s} starts {t['start']} before {p}'s finish plus lag {b}")
    return out


def availability_breaches(data: dict[str, Any], net: Network) -> list[str]:
    """Each scheduled task works exactly its hours, in slots where its resources are available."""
    out = []
    dd = _t(data["dataDate"])
    for t in data["tasks"]:
        s = t["id"]
        if s not in net.work or t["status"] in ("done", "cancelled") or t["milestone"] and t["status"] == "not_started":
            continue
        w = net.work[s]
        if t["status"] == "in_progress":
            begin, work = w.first_at_or_after(dd), t["remainingHours"]
        else:
            begin, work = _t(t["start"]), t["hours"]
            if not w.is_slot_start(begin):
                out.append(f"{s} starts at {t['start']}, outside its working time")
        if work and w.count(begin, _t(t["finish"])) != round(work * 4):
            out.append(f"{s} spans {w.count(begin, _t(t['finish'])) / 4:g} working hours for {work:g} h of work")
        if work and not w.is_slot_start(_t(t["finish"]) - QUARTER):
            out.append(f"{s} finishes at {t['finish']}, not at the end of a working slot")
    return out


# ----- every written file validates -----

@given(SEEDS)
def test_every_written_file_validates_against_the_schema(seed: int) -> None:
    *_, data, _ = run(seed)
    assert list(Draft202012Validator(SCHEMA).iter_errors(data)) == []


# ----- the scheduler agrees with the oracles -----

@given(SEEDS)
def test_every_open_task_is_placed_within_precedence_availability_and_capacity(seed: int) -> None:
    state, _, zones, data, _ = run(seed)
    assert placement_breaches(data, state, zones) == []


def test_every_task_ends_by_the_horizon_where_the_resources_breaks_are_modelled() -> None:
    # Network 237 of the deep run has a schedule with a lower sum of finishes that ends after the horizon; past
    # it no break is modelled, so a task placed there would work outside its working time.
    state, _, zones, data, _ = run(237)
    assert placement_breaches(data, state, zones) == []


def test_a_schedule_the_horizon_cuts_off_is_found_over_the_proven_horizon() -> None:
    # Network 237: inside the horizon of its placements and a day, the best schedule's finishes sum to 3687 slots and
    # it ends 2027-11-20T06:45Z; over the proven horizon a better one sums to 3605 and ends 2027-11-22T11:00Z.
    state, dd, zones = random_state(237)
    scheduler = PyJobShopScheduler()
    schedule = scheduler.schedule(state, dd, zones)
    assert (scheduler.stages[-1].status, scheduler.stages[-1].value) == ("OPTIMAL", 3687)
    assert [(st.tier, st.status) for st in scheduler.proving] == [(st.tier, "OPTIMAL") for st in scheduler.stages]
    assert scheduler.proving[-1].value == 3605 and scheduler.optimal
    assert scheduler.proving_completion is not None and scheduler.proving_completion.status == "OPTIMAL"  # the hint is whole
    assert max(p.finish for p in schedule.projects.values() if p.finish) == datetime(2027, 11, 22, 11, tzinfo=timezone.utc)


@given(SEEDS)
def test_invariants_i_and_ii_with_resource_links_and_the_group_rule_hold(seed: int) -> None:
    state, _, zones, data, _ = run(seed)
    assert invariant_breaches(data, state, zones) == []


@given(SEEDS)
def test_the_critical_path_pass_equals_the_independent_recompute(seed: int) -> None:
    state, _, zones, data, _ = run(seed, CpmScheduler())
    assert mismatches(data, state, zones) == []


@given(SEEDS)
def test_the_critical_path_pass_holds_invariants_i_and_ii_and_the_group_rule(seed: int) -> None:
    state, dd, zones, data, _ = run(seed, CpmScheduler())
    assert check(data, Network(state, dd, zones).work) == []


# ----- precedence and availability of the CPM pass, determinism -----

@given(SEEDS)
def test_the_critical_path_pass_holds_precedence(seed: int) -> None:
    state, dd, zones, data, _ = run(seed, CpmScheduler())
    assert precedence_breaches(data, Network(state, dd, zones)) == []


@given(SEEDS)
def test_the_critical_path_pass_schedules_nothing_outside_availability(seed: int) -> None:
    state, dd, zones, data, _ = run(seed, CpmScheduler())
    assert availability_breaches(data, Network(state, dd, zones)) == []


@given(SEEDS)
def test_the_same_state_and_data_date_give_the_same_bytes(seed: int) -> None:
    assert run(seed)[4] == run(seed)[4]


def test_output_is_the_same_under_different_hash_seeds() -> None:
    seeds = [str(s) for s in range(12)]
    outputs = []
    for hash_seed in ("0", "4242"):
        env = {**os.environ, "PYTHONHASHSEED": hash_seed, "PYTHONPATH": os.pathsep.join([str(ROOT / "tests"), str(ROOT / "src")])}
        done = subprocess.run([sys.executable, "-m", "property.networks", *seeds], env=env, cwd=ROOT,
                              capture_output=True, text=True, check=True)
        outputs.append(done.stdout)
    assert outputs[0] and outputs[0] == outputs[1]


# ----- plants: each check catches a scheduler that breaks its rule -----

class _IgnoringLag:
    """A planted scheduler that drops every lag before scheduling."""

    def schedule(self, state, data_date, zones):  # type: ignore[no-untyped-def]
        from dataclasses import replace
        tasks = tuple(replace(t, dependencies=tuple(replace(d, lag_hours=0.0) for d in t.dependencies)) for t in state.tasks)
        return CpmScheduler().schedule(replace(state, tasks=tasks), data_date, zones)


def _lag_network() -> tuple[Any, ...]:
    from cranepm.domain.model import Dependency, Project, State, Status, Task
    from property.networks import RESOURCES
    base, dd, zones = random_state(7)
    tasks = (
        Task("pa000001", "pa000000", "A", "Why.", "Done.", "code", Status.NOT_STARTED, "human", hours=20),
        Task("pa000002", "pa000000", "B", "Why.", "Done.", "code", Status.NOT_STARTED, "human", hours=2,
             dependencies=(Dependency("pa000001", 6),)),
    )
    state = State((Project("pa000000", "PA", "Goal.", "research"),), tasks, RESOURCES, base.availabilities,
                  categories=base.categories, task_types=base.task_types)
    return state, dd, zones


def test_plant_a_scheduler_ignoring_lag_breaks_precedence() -> None:
    state, dd, zones = _lag_network()
    good = json.loads(export_json(state, CpmScheduler().schedule(state, dd, zones)))
    bad = json.loads(export_json(state, _IgnoringLag().schedule(state, dd, zones)))
    net = Network(state, dd, zones)
    assert precedence_breaches(good, net) == []
    assert precedence_breaches(bad, net) != []


def test_plant_a_schedule_ignoring_availability_is_caught() -> None:
    state, dd, zones = _lag_network()
    data = json.loads(export_json(state, CpmScheduler().schedule(state, dd, zones)))
    net = Network(state, dd, zones)
    assert availability_breaches(data, net) == []
    planted = json.loads(json.dumps(data))
    for t in planted["tasks"]:  # wall-clock hours from the start, as if every hour were working time
        t["finish"] = (_t(t["start"]) + timedelta(hours=t["hours"])).strftime("%Y-%m-%dT%H:%M:%SZ")
    assert availability_breaches(planted, net) != []


# ----- the first stage starts from a schedule: each starting schedule, hinted -----

STARTS = (None, ("serial", "lft"), ("parallel", "lft"), ("serial", "edd"), ("parallel", "edd"))


class _Recording(PyJobShopScheduler):
    """The scheduler, unchanged, keeping the translation of its last run."""

    def _solve(self, tr, zone):  # type: ignore[no-untyped-def]
        self.translated = tr
        return super()._solve(tr, zone)


class _FirstStage(Exception):
    """Raised by the solve of the first stage once its model is copied, so no stage runs."""


def first_hint_breaches(state: Any, dd: datetime, zones: Any, scheduler: _Recording | None = None,
                        completion_finds_nothing: bool = False) -> list[str]:
    """What keeps the first stage's hint from being a schedule of the model that stage solves: a task whose
    start or end it does not hint, a variable it does not hint when the completion solved, or no assignment
    of the model with every hinted variable at its value. With `completion_finds_nothing`, the starting
    schedule's completion reports that it ended short of a solution."""
    first: list[CpModel] = []

    class FirstModel(CpSolver):
        def solve(self, model, *args, **kwargs):  # type: ignore[no-untyped-def]
            if not model.has_objective():  # the starting schedule's completion, which solves
                status = super().solve(model, *args, **kwargs)
                return cp_model.UNKNOWN if completion_finds_nothing else status
            first.append(model.clone())
            raise _FirstStage

    scheduler = scheduler or _Recording()
    with patch("cranepm.engine.pyjobshop_scheduler.CpSolver", FirstModel):
        try:
            scheduler.schedule(state, dd, zones)
        except _FirstStage:
            pass
    if not first:  # no open task, so no stage
        return []
    model, tr = first[0], scheduler.translated
    hint = dict(zip(model.proto.solution_hint.vars, model.proto.solution_hint.values))
    out = [f"{i} has no hinted {part}" for i, t in tr.tasks.items()
           for part, var in (("start", t.start), ("end", t.end)) if var.index not in hint]
    if scheduler.completion is not None and scheduler.completion.status == "OPTIMAL":
        out += [f"variable {k} has no hint" for k in range(len(model.proto.variables)) if k not in hint]
    if out:
        return out
    model.clear_objective()
    for index, value in hint.items():
        model.add(model.get_int_var_from_proto_index(index) == value)
    solver = CpSolver()
    SolverParameters().apply(solver)
    status = solver.status_name(solver.solve(model))
    return [] if status in ("OPTIMAL", "FEASIBLE") else [f"the hint is no schedule of the model: {status}"]


@given(SEEDS)
def test_the_first_stage_starts_from_a_schedule_of_its_model_whichever_start_it_takes(seed: int) -> None:
    for start in STARTS:
        scheduler = _Recording(start=start)
        assert first_hint_breaches(*random_state(seed), scheduler=scheduler) == [], start
        assert scheduler.completion is None or scheduler.completion.status == "OPTIMAL", start  # the hint is whole


class _NoSerialHint(_Recording):
    """A planted scheduler whose first stage starts from nothing."""

    def _start_from(self, tr: Translation) -> None:
        pass


class _SerialIgnoringLag(Translation):
    """A planted translation whose serial placement drops every lag."""

    def _serial(self) -> dict[str, tuple[int, int]]:
        pred = self.run.pred
        self.run.pred = {i: [replace(e, lag=0) for e in edges] for i, edges in pred.items()}
        try:
            return super()._serial()
        finally:
            self.run.pred = pred


def test_a_completion_that_finds_nothing_still_hints_the_starting_schedules_starts_and_ends() -> None:
    scheduler = _Recording()
    assert first_hint_breaches(*_lag_network(), scheduler=scheduler, completion_finds_nothing=True) == []
    assert scheduler.completion is not None and scheduler.completion.status == "UNKNOWN"


def test_the_solve_reports_its_starting_schedules_completion() -> None:
    from cranepm.engine.pyjobshop_scheduler import StageReport
    scheduler = PyJobShopScheduler()
    scheduler.schedule(*_lag_network())
    assert scheduler.completion is not None and scheduler.completion.deterministic_seconds > 0
    assert scheduler.completion == StageReport("starting schedule", "OPTIMAL", 0, 0.0, scheduler.completion.deterministic_seconds)


def test_a_solve_with_no_term_to_minimize_reports_no_stage_and_no_completion() -> None:
    from cranepm.domain.model import Status
    state, dd, zones = _lag_network()
    done = replace(state.tasks[0], status=Status.DONE, actual_start=dd - timedelta(days=3), actual_finish=dd - timedelta(days=1))
    scheduler = PyJobShopScheduler(tiers=())
    scheduler.schedule(replace(state, tasks=(done,)), dd, zones)
    assert (scheduler.stages, scheduler.completion) == ([], None)


def test_plant_a_first_stage_with_no_hint_is_caught() -> None:
    assert first_hint_breaches(*_lag_network(), scheduler=_NoSerialHint()) != []


def test_plant_a_serial_placement_ignoring_lag_is_no_schedule() -> None:
    planted = _Recording(start=None)
    planted.translation = _SerialIgnoringLag
    assert first_hint_breaches(*_lag_network(), scheduler=_Recording(start=None)) == []
    assert first_hint_breaches(*_lag_network(), scheduler=planted) == ["the hint is no schedule of the model: INFEASIBLE"]


class _GeneratedHoldingNothing(Translation):
    """A planted translation whose schedule generation schemes see no task holding any resource."""

    def _jobs(self):  # type: ignore[no-untyped-def]
        return [replace(job, holds={}) for job in super()._jobs()]


def _two_of_the_humans_tasks() -> tuple[Any, ...]:
    """Two independent tasks of the user's, the second with the earlier deadline: capacity binds."""
    from cranepm.domain.model import Deadline, DeadlineKind, Project, State, Status, Task
    from property.networks import RESOURCES
    base, dd, zones = random_state(7)
    tasks = (
        Task("pa000001", "pa000000", "A", "Why.", "Done.", "code", Status.NOT_STARTED, "human", hours=20),
        Task("pa000002", "pa000000", "B", "Why.", "Done.", "code", Status.NOT_STARTED, "human", hours=2,
             deadline=Deadline(dd + timedelta(days=1), DeadlineKind.SOFT)),
    )
    state = State((Project("pa000000", "PA", "Goal.", "research"),), tasks, RESOURCES, base.availabilities,
                  categories=base.categories, task_types=base.task_types)
    return state, dd, zones


def test_plant_a_generated_placement_that_breaks_capacity_is_no_schedule() -> None:
    for start in STARTS[1:]:
        planted = _Recording(start=start)
        planted.translation = _GeneratedHoldingNothing
        assert first_hint_breaches(*_two_of_the_humans_tasks(), scheduler=_Recording(start=start)) == [], start
        assert first_hint_breaches(*_two_of_the_humans_tasks(), scheduler=planted) == [
            "the hint is no schedule of the model: INFEASIBLE"], start


def _first_of_two(start: Any) -> str:
    """Which of `_two_of_the_humans_tasks` the starting schedule `start` places first."""
    from cranepm.engine.critical_path import _Run
    state, dd, zones = _two_of_the_humans_tasks()
    tr = Translation(_Run(state, dd, zones, "human"), start)
    return min(tr.starting, key=lambda i: tr.starting[i])


def test_a_priority_rule_places_the_task_with_the_earlier_late_finish_or_deadline_first() -> None:
    # B's deadline sets its late finish and binds it; A's late finish is the project's finish, later.
    assert _first_of_two(None) == "pa000001"  # the serial placement: dependency order, A first
    assert [_first_of_two(start) for start in STARTS[1:]] == ["pa000002"] * 4


def _the_humans_week(*tasks: Any) -> tuple[Any, ...]:
    """`tasks`, all in one project, with the user and the agents 09:00 to 17:00 New York on weekdays, from Monday
    16 November 2026, 09:00 New York."""
    from datetime import time, timezone
    from zoneinfo import ZoneInfo
    from cranepm.domain.model import Availability, Project, State, TimeRange
    from property.networks import RESOURCES
    from registries import CATEGORIES, TASK_TYPES
    weekdays = tuple((TimeRange(time(9), time(17)),) if d < 5 else () for d in range(7))
    availability = tuple(Availability(r, "America/New_York", weekdays) for r in ("human", "agents"))
    state = State((Project("pa000000", "PA", "Goal.", "research"),), tasks, RESOURCES, availability,
                  categories=CATEGORIES, task_types=TASK_TYPES)
    return state, datetime(2026, 11, 16, 14, tzinfo=timezone.utc), {"America/New_York": ZoneInfo("America/New_York")}


def _the_humans(ident: str, hours: float, **kwargs: Any) -> Any:
    from cranepm.domain.model import Dependency, Status, Task
    after = kwargs.pop("after", ())
    return Task(ident, "pa000000", ident, "Why.", "Done.", "code", kwargs.pop("status", Status.NOT_STARTED), "human",
                hours=hours, dependencies=tuple(Dependency(p) for p in after), **kwargs)


def _starting(network: tuple[Any, ...], start: Any) -> Translation:
    from cranepm.engine.critical_path import _Run
    state, dd, zones = network
    return Translation(_Run(state, dd, zones, "human"), start)


def test_lft_puts_the_earlier_late_finish_first_and_edd_the_earlier_binding_deadline() -> None:
    # A, two hours, then B, 24; C, two hours, alone, due Wednesday 17:00. A's late finish is B's late start, Monday
    # 11:00, from the project's finish on Thursday; C's is its deadline. No deadline binds A, so EDD puts C first.
    from cranepm.domain.model import Deadline, DeadlineKind
    network = _the_humans_week(_the_humans("pa000001", 2), _the_humans("pa000002", 24, after=("pa000001",)),
                         _the_humans("pa000003", 2, deadline=Deadline(datetime(2026, 11, 18, 22, tzinfo=timezone.utc), DeadlineKind.SOFT)))
    for scheme in ("serial", "parallel"):
        assert min(_starting(network, (scheme, "lft")).starting.items(), key=lambda kv: kv[1])[0] == "pa000001", scheme
        assert min(_starting(network, (scheme, "edd")).starting.items(), key=lambda kv: kv[1])[0] == "pa000003", scheme


def test_the_serial_scheme_fills_the_gap_before_a_later_start_and_the_parallel_does_not() -> None:
    # X, first in priority by its deadline, may start only at 10:00; Y, three hours, could start at 09:00. The
    # serial scheme places X at 10:00 and Y after it, at 12:00; the parallel starts Y at 09:00 and X after it.
    from cranepm.domain.model import Deadline, DeadlineKind
    network = _the_humans_week(_the_humans("pa000001", 2, start_no_earlier_than=datetime(2026, 11, 16, 15, tzinfo=timezone.utc),
                               deadline=Deadline(datetime(2026, 11, 16, 22, tzinfo=timezone.utc), DeadlineKind.SOFT)),
                         _the_humans("pa000002", 3))
    starts = {scheme: _starting(network, (scheme, "edd")).starting["pa000001"][0] for scheme in ("serial", "parallel")}
    dd = _starting(network, None).dd
    assert {scheme: (s - dd) / 4 for scheme, s in starts.items()} == {"serial": 1.0, "parallel": 3.0}


def test_a_cancelled_task_comes_after_every_task_with_a_late_finish_under_either_rule() -> None:
    from cranepm.domain.model import Status
    network = _the_humans_week(_the_humans("pa000001", 0, status=Status.CANCELLED), _the_humans("pa000002", 8))
    for rule in ("lft", "edd"):
        keys = _starting(network, None)._priority(rule)  # type: ignore[arg-type]
        assert keys["pa000001"] > keys["pa000002"], rule
