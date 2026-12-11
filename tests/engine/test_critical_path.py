"""The CPM scheduler against the hand-worked contract fixture, and the edge conventions.

The fixture's inputs are rebuilt as a domain State from the input fields of
contract/fixtures/minimal.json, each project's parent among them; every computed value must equal
the fixture's.
"""

from datetime import datetime, time, timezone
from itertools import takewhile
from zoneinfo import ZoneInfo
from pathlib import Path
from typing import Any

import pytest

from cranepm.domain.model import (
    Availability, AvailabilityException, Deadline, DeadlineKind, Dependency, FixedBlock, Group, Project, State, Status, Task,
    TimeRange,
)
from cranepm.engine import critical_path
from cranepm.engine.critical_path import CpmScheduler, Placement, _Edge, _Run
from cranepm.engine.slots import slot_floor
from cranepm.engine.errors import CycleError, SchedulingInputError
from cranepm.engine.schedule import HeldUp, HoldKind, Schedule
from state_builder import AGENTS, AROUND_THE_CLOCK, EVERY_DAY, HUMAN, NY, WEEKDAYS, ZONES, availability, task, utc
from registries import CATEGORIES, TASK_TYPES
from datahome_builder import FIXTURE_DATA
from session_machine import REPO_ROOT

RESOURCES = (HUMAN, AGENTS)
AVAILABILITIES = (availability("human"), availability("agents"))


def _instant(text: str | None) -> datetime | None:
    return None if text is None else datetime.fromisoformat(text.replace("Z", "+00:00"))


def fixture_state() -> tuple[State, datetime, dict[str, Any]]:
    data = FIXTURE_DATA
    tasks, groups = [], []
    for t in data["tasks"]:
        if t["kind"] == "group":
            groups.append(Group(t["id"], t["parent"] or t["project"], t["title"], t["purpose"]))
            continue
        status = Status(t["status"])
        tasks.append(Task(
            id=t["id"], parent=t["parent"] or t["project"], title=t["title"],
            purpose=t["purpose"], acceptance_criteria=t["acceptanceCriteria"], type=t["type"],
            status=status, owner=t["owner"], hours=t["hours"],
            remaining_hours=t["remainingHours"],
            deadline=None if t["deadline"] is None else Deadline(_instant(t["deadline"]["at"]), DeadlineKind(t["deadline"]["kind"])),  # type: ignore[arg-type]
            start_no_earlier_than=_instant(t["startNoEarlierThan"]),
            dependencies=tuple(Dependency(d["predecessor"], d["lagHours"]) for d in t["dependencies"]),
            actual_start=_instant(t["start"]) if status in (Status.DONE, Status.IN_PROGRESS) else None,
            actual_finish=_instant(t["finish"]) if status is Status.DONE else None,
        ))
    projects = tuple(Project(p["id"], p["name"], p["goal"], p["category"], parent=p["parent"])
                     for p in data["projects"])
    state = State(projects=projects, tasks=tuple(tasks), groups=tuple(groups), resources=RESOURCES,
                  availabilities=AVAILABILITIES, categories=CATEGORIES, task_types=TASK_TYPES)
    return state, _instant(data["dataDate"]), data  # type: ignore[return-value]


def _iso(value: datetime | None) -> str | None:
    return None if value is None else value.strftime("%Y-%m-%dT%H:%M:%SZ")


def mismatches(schedule: Schedule, data: dict[str, Any]) -> list[str]:
    found = []
    for t in data["tasks"]:
        got = schedule.tasks[t["id"]]
        computed = {
            "start": _iso(got.start), "finish": _iso(got.finish), "lateFinish": _iso(got.late_finish),
            "status": got.status.value, "critical": got.critical, "milestone": got.milestone, "ready": got.ready,
            "percentComplete": got.percent_complete, "hours": got.hours,
        }
        found += [f"{t['id']}.{k}: fixture {t[k]!r}, engine {v!r}" for k, v in computed.items() if t[k] != v]
    for p in data["projects"]:
        got_p = schedule.projects[p["id"]]
        computed_p = {"start": _iso(got_p.start), "finish": _iso(got_p.finish), "complete": got_p.complete,
                      "percentComplete": got_p.percent_complete}
        found += [f"{p['id']}.{k}: fixture {p[k]!r}, engine {v!r}" for k, v in computed_p.items() if p[k] != v]
    return found


def test_engine_reproduces_the_contract_fixture() -> None:
    state, data_date, data = fixture_state()
    assert mismatches(CpmScheduler().schedule(state, data_date, ZONES), data) == []


def test_output_order_is_nearest_project_then_natural_id() -> None:
    state, data_date, data = fixture_state()
    assert list(CpmScheduler().schedule(state, data_date, ZONES).tasks) == [t["id"] for t in data["tasks"]]


def test_a_variant_ignoring_lag_fails_the_fixture() -> None:
    class NoLag(_Run):
        def _edges(self) -> list[_Edge]:
            return [_Edge(e.predecessor, e.successor, 0) for e in super()._edges()]

    state, data_date, data = fixture_state()
    found = mismatches(NoLag(state, data_date, ZONES, "human").result(), data)
    assert any(m.startswith("kvksfbxw.start") for m in found)


def test_reordered_input_gives_the_same_schedule() -> None:
    state, data_date, _ = fixture_state()
    reordered = State(state.projects[::-1], state.tasks[::-1], state.resources[::-1], state.availabilities[::-1],
                      state.categories[::-1], state.task_types[::-1], state.groups[::-1])
    assert CpmScheduler().schedule(reordered, data_date, ZONES) == CpmScheduler().schedule(state, data_date, ZONES)


# ----- small networks -----


def group(ident: str, **kwargs: Any) -> Group:
    return Group(id=ident, parent=kwargs.pop("parent", ident.split("-")[0]), title=ident, **kwargs)


def run(*nodes: Task | Group, data_date: str = "2026-11-16T14:00",
        avail: tuple[Availability, ...] = AVAILABILITIES) -> Schedule:
    projects = tuple(Project(p, p, "g", "research") for p in sorted({n.id.split("-")[0] for n in nodes}))
    tasks = tuple(n for n in nodes if isinstance(n, Task))
    groups = tuple(n for n in nodes if isinstance(n, Group))
    return CpmScheduler().schedule(State(projects, tasks, RESOURCES, avail, categories=CATEGORIES, task_types=TASK_TYPES,
                                         groups=groups), utc(data_date), ZONES)


def test_output_order_puts_a_numbered_id_in_natural_order() -> None:
    # The fixture's ids sort the same as plain text, so they cannot pin natural
    # order; numbered ids (which the domain accepts) do: a-2 before a-10, then project b.
    assert list(run(task("b-1"), task("a-10"), task("a-2")).tasks) == ["a-2", "a-10", "b-1"]


def test_cycle_names_its_tasks_from_the_smallest_id() -> None:
    with pytest.raises(CycleError, match=r"dependency cycle: a-2 -> a-3 -> a-2") as caught:
        run(task("a-1"), task("a-2", after=(("a-3", 0),)), task("a-3", after=(("a-2", 0),)))
    assert caught.value.ids == ("a-2", "a-3")
    assert str(caught.value) == "dependency cycle: a-2 -> a-3 -> a-2"


def test_cycle_is_named_when_the_smallest_id_waits_downstream_of_it() -> None:
    with pytest.raises(CycleError, match=r"dependency cycle: a-2 -> a-3 -> a-2"):
        run(task("a-1", after=(("a-2", 0),)), task("a-2", after=(("a-3", 0),)), task("a-3", after=(("a-2", 0),)))


def test_cycle_is_written_from_predecessor_to_successor() -> None:
    with pytest.raises(CycleError, match=r"dependency cycle: a-1 -> a-2 -> a-3 -> a-1"):
        run(task("a-1", after=(("a-3", 0),)), task("a-2", after=(("a-1", 0),)), task("a-3", after=(("a-2", 0),)))


def test_dependency_on_own_group_is_a_cycle() -> None:
    with pytest.raises(CycleError, match="a-2"):
        run(group("a-1"), task("a-2", parent="a-1", after=(("a-1", 0),)))


def _state(*nodes: Task | Group, avail: tuple[Availability, ...] = AVAILABILITIES) -> State:
    projects = tuple(Project(p, p, "g", "research") for p in sorted({n.id.split("-")[0] for n in nodes}))
    return State(projects, tuple(n for n in nodes if isinstance(n, Task)), RESOURCES, avail, categories=CATEGORIES,
                 task_types=TASK_TYPES, groups=tuple(n for n in nodes if isinstance(n, Group)))


def test_the_network_check_names_a_cycle_without_placing_any_task() -> None:
    with pytest.raises(CycleError, match=r"dependency cycle: a-2 -> a-3 -> a-2"):
        critical_path.check_network(_state(task("a-1"), task("a-2", after=(("a-3", 0),)), task("a-3", after=(("a-2", 0),))), ZONES)


def test_the_network_check_passes_attended_agent_work_and_refuses_an_owner_with_no_availability() -> None:
    critical_path.check_network(_state(task("a-1", owner="agents", attended=True), task("a-2", after=(("a-1", 0),))), ZONES)
    with pytest.raises(SchedulingInputError, match="a-1: owner 'agents' has no availability"):
        critical_path.check_network(_state(task("a-1", owner="agents"), avail=(availability("human"),)), ZONES)
    with pytest.raises(SchedulingInputError, match="no zone given"):
        critical_path.check_network(_state(task("a-1")), {})


def test_deadline_on_a_non_working_day() -> None:
    saturday = Deadline(utc("2026-11-21T18:00"), DeadlineKind.HARD)
    late = run(task("a-1", deadline=saturday), task("a-2", hours=48, owner="agents")).tasks["a-1"].late_finish
    assert late == utc("2026-11-20T22:00")
    every_day = (availability("human", weekly=EVERY_DAY), availability("agents"))
    worked_weekend = run(task("a-1", deadline=saturday), task("a-2", hours=48, owner="agents"), avail=every_day).tasks["a-1"].late_finish
    assert worked_weekend == utc("2026-11-21T18:00")


def test_inherited_float_from_a_deadline_it_feeds() -> None:
    gate = Deadline(utc("2026-11-17T22:00"), DeadlineKind.HARD)
    s = run(task("a-1"), task("a-2", hours=0, after=(("a-1", 0),), deadline=gate), task("a-3", hours=24, owner="agents"))
    assert s.tasks["a-1"].total_float_hours == 8
    assert s.tasks["a-1"].late_finish == utc("2026-11-17T22:00")
    assert not s.tasks["a-1"].critical


def test_attended_agent_work_runs_only_where_the_human_is_available() -> None:
    early = Availability("agents", NY.key, tuple((TimeRange(time(6), time(22)),) for _ in range(7)))
    avail = (availability("human"), early)
    s = run(task("a-1", hours=2, owner="agents"), task("a-2", hours=2, owner="agents", attended=True),
            data_date="2026-11-16T11:00", avail=avail)
    assert s.tasks["a-1"].start == utc("2026-11-16T11:00")
    assert s.tasks["a-2"].start == utc("2026-11-16T14:00")


def test_w10_milestone_without_predecessor_sits_at_the_data_date() -> None:
    s = run(task("a-1", hours=0), data_date="2026-11-14T15:00")  # a Saturday
    assert s.tasks["a-1"].finish == s.tasks["a-1"].start == utc("2026-11-14T15:00")


def test_w10_data_date_outside_working_time_is_not_moved() -> None:
    s = run(task("a-1", hours=1), data_date="2026-11-14T15:07")
    assert s.data_date == utc("2026-11-14T15:07")
    assert s.tasks["a-1"].start == utc("2026-11-16T14:00")


def test_w10_snet_in_non_working_time_holds_work_until_the_next_working_slot() -> None:
    sunday = utc("2026-11-15T16:00")
    s = run(task("a-1", hours=1, start_no_earlier_than=sunday), task("a-2", hours=0, start_no_earlier_than=sunday),
            data_date="2026-11-13T14:00")
    assert s.tasks["a-1"].start == utc("2026-11-16T14:00")
    assert s.tasks["a-2"].finish == sunday


def test_lag_counts_on_the_successors_working_time() -> None:
    s = run(task("a-1", hours=7), task("a-2", hours=1, after=(("a-1", 2),)))
    assert s.tasks["a-1"].finish == utc("2026-11-16T21:00")
    assert s.tasks["a-2"].start == utc("2026-11-17T15:00")


def test_scheduler_satisfies_the_protocol() -> None:
    from cranepm.engine.schedule import Scheduler

    scheduler: Scheduler = CpmScheduler()
    assert critical_path.natural_key("fx-10") > critical_path.natural_key("fx-2")
    assert scheduler is not None


# ----- group status, derived from the tasks beneath it -----

def _family_state(*task_statuses: Status) -> State:
    children = []
    for i, st in enumerate(task_statuses, start=2):
        extra: dict[str, Any] = {}
        if st in (Status.DONE, Status.IN_PROGRESS):
            extra["actual_start"] = utc("2026-11-12T14:00")
        if st is Status.DONE:
            extra["actual_finish"] = utc("2026-11-12T22:00")
        if st is Status.IN_PROGRESS:
            extra["remaining_hours"] = 2
        children.append(task(f"a-{i}", parent="a-1", status=st, **extra))
    return State((Project("a", "a", "g", "research"),), tuple(children), RESOURCES, AVAILABILITIES, categories=CATEGORIES,
                 task_types=TASK_TYPES, groups=(group("a-1"),))


PARENT_CASES = [
    ((Status.CANCELLED, Status.CANCELLED), Status.CANCELLED),
    ((Status.DONE, Status.CANCELLED), Status.DONE),
    ((Status.DONE, Status.DONE), Status.DONE),
    ((Status.DONE, Status.NOT_STARTED), Status.IN_PROGRESS),
    ((Status.IN_PROGRESS, Status.NOT_STARTED), Status.IN_PROGRESS),
    ((Status.NOT_STARTED, Status.CANCELLED), Status.NOT_STARTED),
    ((), Status.NOT_STARTED),  # a group with no task beneath it has not started; it is not vacuously cancelled
]


def parent_status_mismatches(run_class: type[_Run]) -> list[str]:
    found = []
    for statuses, expected in PARENT_CASES:
        got = run_class(_family_state(*statuses), utc("2026-11-16T14:00"), ZONES, "human").result().tasks["a-1"].status
        if got is not expected:
            found.append(f"{[st.value for st in statuses]}: expected {expected.value}, got {got.value}")
    return found


def test_group_status_is_derived_from_its_tasks() -> None:
    assert parent_status_mismatches(_Run) == []


def test_a_variant_calling_a_group_of_done_tasks_not_started_fails() -> None:
    class Unstarted(_Run):
        def derived_status(self, slug: str) -> Status:
            if slug in self.groups:
                return Status.NOT_STARTED
            return super().derived_status(slug)

    found = parent_status_mismatches(Unstarted)
    assert "['done', 'done']: expected done, got not_started" in found


def test_a_variant_reading_an_empty_group_as_cancelled_fails() -> None:
    class Vacuous(_Run):
        def derived_status(self, slug: str) -> Status:
            if slug in self.groups and not self.tasks_under(slug):
                return Status.CANCELLED
            return super().derived_status(slug)

    assert "[]: expected not_started, got cancelled" in parent_status_mismatches(Vacuous)


def test_fixture_group_is_in_progress_from_its_tasks() -> None:
    state, data_date, _ = fixture_state()
    assert [g.id for g in state.groups] == ["hnc9x8q1"] and all(t.id != "hnc9x8q1" for t in state.tasks)
    assert CpmScheduler().schedule(state, data_date, ZONES).tasks["hnc9x8q1"].status is Status.IN_PROGRESS


# ----- cases that pin each rule a mutant could break -----

def test_natural_key_order() -> None:
    assert sorted(["p-b", "p-10", "p-2", "p-1"], key=critical_path.natural_key) == ["p-1", "p-2", "p-10", "p-b"]


def test_cycle_search_starts_from_the_smallest_id_in_natural_order() -> None:
    # Two cycles; in string order "a-10" would come first.
    with pytest.raises(CycleError) as caught:
        run(task("a-2", after=(("a-3", 0),)), task("a-3", after=(("a-2", 0),)),
            task("a-10", after=(("a-11", 0),)), task("a-11", after=(("a-10", 0),)))
    assert caught.value.ids == ("a-2", "a-3")


def test_cycle_search_follows_the_smallest_predecessor_in_natural_order() -> None:
    with pytest.raises(CycleError) as caught:
        run(task("a-1", after=(("a-2", 0), ("a-10", 0))), task("a-2", after=(("a-1", 0),)), task("a-10", after=(("a-1", 0),)))
    assert caught.value.ids == ("a-1", "a-2")


def test_cycle_is_rotated_to_its_smallest_id_in_natural_order() -> None:
    with pytest.raises(CycleError) as caught:
        run(task("a-2", after=(("a-10", 0),)), task("a-10", after=(("a-2", 0),)))
    assert str(caught.value) == "dependency cycle: a-2 -> a-10 -> a-2"


def _state(*tasks: Task, avail: tuple[Availability, ...] = AVAILABILITIES) -> State:
    projects = tuple(Project(p, p, "g", "research") for p in sorted({t.id.split("-")[0] for t in tasks}))
    return State(projects, tuple(tasks), RESOURCES, avail, categories=CATEGORIES, task_types=TASK_TYPES)


def test_a_missing_zone_is_named() -> None:
    with pytest.raises(critical_path.SchedulingInputError) as caught:
        CpmScheduler().schedule(_state(task("a-1")), utc("2026-11-16T14:00"), {})
    assert str(caught.value) == "no zone given for 'America/New_York' (availability of human)"


def test_an_owner_without_availability_is_named() -> None:
    with pytest.raises(critical_path.SchedulingInputError) as caught:
        run(task("a-1", owner="agents"), avail=(availability("human"),))
    assert str(caught.value) == "a-1: owner 'agents' has no availability"


def test_attended_work_without_the_humans_availability_is_named() -> None:
    with pytest.raises(critical_path.SchedulingInputError) as caught:
        run(task("a-1", owner="agents", attended=True), avail=(availability("agents"),))
    assert str(caught.value) == "a-1: attended work needs the availability of 'human'"


def test_a_dependency_on_a_group_waits_on_every_task_beneath_it_nested_groups_included() -> None:
    # g-3 sits in g-2 inside g-1 and runs Monday; g-9 depends on g-1, so it starts when g-3 ends.
    schedule = run(group("g-1"), group("g-2", parent="g-1"), task("g-3", parent="g-2"),
                   task("g-9", after=(("g-1", 0),)))
    assert schedule.tasks["g-9"].start == utc("2026-11-17T14:00")


def test_a_start_no_earlier_than_at_the_data_date_keeps_the_task_ready() -> None:
    assert run(task("a-1", start_no_earlier_than=utc("2026-11-16T14:00"))).tasks["a-1"].ready


def test_a_task_in_progress_keeps_its_actual_start_off_the_grid() -> None:
    started = utc("2026-11-13T14:07")
    schedule = run(task("a-1", status=Status.IN_PROGRESS, actual_start=started, remaining_hours=4))
    assert schedule.tasks["a-1"].start == started


def test_a_project_whose_tasks_are_all_done_is_complete() -> None:
    done = task("a-1", status=Status.DONE, actual_start=utc("2026-11-12T14:00"), actual_finish=utc("2026-11-12T22:00"))
    assert run(done).projects["a"].complete


def test_results_carry_their_own_keys() -> None:
    state, data_date, _ = fixture_state()
    schedule = CpmScheduler().schedule(state, data_date, ZONES)
    assert all(t.id == ident for ident, t in schedule.tasks.items())
    assert all(p.id == pid for pid, p in schedule.projects.items())


def test_readiness_waits_on_every_predecessor_behind_cancelled_ones() -> None:
    # x-9 waits on x-1 (not started) and, through cancelled x-2 and x-3, on done x-4.
    cancelled = {"status": Status.CANCELLED}
    schedule = run(
        task("x-1"),
        task("x-2", after=(("x-4", 0),), **cancelled),
        task("x-3", after=(("x-4", 0),), **cancelled),
        task("x-4", status=Status.DONE, actual_start=utc("2026-11-12T14:00"), actual_finish=utc("2026-11-12T22:00")),
        task("x-9", after=(("x-1", 0), ("x-2", 0), ("x-3", 0))),
    )
    assert not schedule.tasks["x-9"].ready



# ----- ready, as the spec states it -----

SPEC = REPO_ROOT / "docs" / "SPEC.md"
MONDAY, OFF_GRID, SATURDAY = "2026-11-16T14:00", "2026-11-16T14:05", "2026-11-21T14:00"  # 09:00, 09:05 and Saturday in New York
DONE = {"status": Status.DONE, "actual_start": utc("2026-11-12T14:00"), "actual_finish": utc("2026-11-12T22:00")}
STARTED = {"status": Status.IN_PROGRESS, "actual_start": utc("2026-11-13T14:00"), "remaining_hours": 4}
CANCELLED = {"status": Status.CANCELLED}


def snet(text: str) -> dict[str, datetime]:
    return {"start_no_earlier_than": utc(text)}


# Each clause of the spec's Ready, with the plans the code must find ready under it and those it must not, each plan
# the node read, its nodes and its data date. A group's status is derived from the tasks beneath it, and the data date
# rounds up to the 15-minute grid (section 5, Edges of the grid), so their plans sit under the clauses they refine.
READY_CLAUSES: tuple[tuple[str, tuple[tuple[str, tuple[Task | Group, ...], str], ...],
                       tuple[tuple[str, tuple[Task | Group, ...], str], ...]], ...] = (
    ("it hasn't started",
     (("r-9", (task("r-9"),), MONDAY),
      ("r-g", (group("r-g"), task("r-0"), task("r-1", parent="r-g", after="r-0")), MONDAY)),
     (("r-9", (task("r-9", **STARTED),), MONDAY), ("r-9", (task("r-9", **DONE),), MONDAY),
      ("r-9", (task("r-9", **CANCELLED),), MONDAY),
      ("r-g", (group("r-g"), task("r-1", parent="r-g", **STARTED), task("r-2", parent="r-g")), MONDAY),
      ("r-g", (group("r-g"), task("r-1", parent="r-g", **DONE)), MONDAY))),
    ('its "not before" date, if it has one, has come',
     (("r-9", (task("r-9", **snet("2026-11-16T13:00")),), MONDAY), ("r-9", (task("r-9", **snet(MONDAY)),), MONDAY),
      ("r-9", (task("r-9", **snet("2026-11-16T14:15")),), OFF_GRID)),
     (("r-9", (task("r-9", **snet("2026-11-16T14:15")),), MONDAY),
      ("r-9", (task("r-9", **snet("2026-11-16T14:16")),), OFF_GRID))),
    ("every task it waits on is done",
     (("r-9", (task("r-1", **DONE), task("r-9", after="r-1")), MONDAY),),
     (("r-9", (task("r-1"), task("r-9", after="r-1")), MONDAY),
      ("r-9", (task("r-1", **STARTED), task("r-9", after="r-1")), MONDAY))),
    ("Waiting on a group means waiting on every task in it",
     (("r-9", (group("r-g"), task("r-1", parent="r-g", **DONE), task("r-2", parent="r-g", **DONE),
               task("r-9", after="r-g")), MONDAY),),
     (("r-9", (group("r-g"), task("r-1", parent="r-g", **DONE), task("r-2", parent="r-g"),
               task("r-9", after="r-g")), MONDAY),)),
    ("a cancelled task passes its own waits on",
     (("r-9", (task("r-1", **DONE), task("r-2", after="r-1", **CANCELLED), task("r-9", after="r-2")), MONDAY),),
     (("r-9", (task("r-1"), task("r-2", after="r-1", **CANCELLED), task("r-9", after="r-2")), MONDAY),)),
    ("Ready ignores lag",
     (("r-9", (task("r-1", **DONE), task("r-9", after=(("r-1", 40),))), MONDAY),), ()),
    ("people's availability",
     (("r-9", (task("r-9"),), SATURDAY), ("r-9", (task("r-9", owner="agents", **snet(SATURDAY)),), SATURDAY)), ()),
    ("and resources",
     (("r-1", (task("r-1"), task("r-9")), MONDAY), ("r-9", (task("r-1"), task("r-9")), MONDAY)), ()),
)


def spec_ready(spec: Path = SPEC) -> str:
    """The spec's statement of ready, its item **Ready** (docs/SPEC.md section 5), its lines joined: the item's own
    line, and each line after it that is blank or indented, up to the next item."""
    lines = spec.read_text().splitlines()
    first = next(n for n, line in enumerate(lines) if line.startswith("- **Ready**:"))
    rest = list(takewhile(lambda line: not line or line.startswith(" "), lines[first + 1:]))
    return " ".join([lines[first], *rest])


def ready_drift(statement: str) -> list[str]:
    """Where the spec's statement and the code's rule part: each clause the statement lacks, and each plan the code
    finds ready, or not, against its clause."""
    broken = []
    for clause, ready, unready in READY_CLAUSES:
        broken += [] if clause in statement else [f"spec: no {clause!r}"]
        for expected, plans in ((True, ready), (False, unready)):
            broken += [f"code: {ident} {'not ' if expected else ''}ready under {clause!r}"
                       for ident, nodes, data_date in plans if run(*nodes, data_date=data_date).tasks[ident].ready is not expected]
    return broken


def test_the_spec_states_ready_as_the_code_holds_it() -> None:
    assert ready_drift(spec_ready()) == []


def test_a_spec_whose_ready_lacks_a_clause_is_found() -> None:
    statement = spec_ready().replace("Waiting on a group means waiting on every task in it", "It waits on what it names")
    assert ready_drift(statement) == ["spec: no 'Waiting on a group means waiting on every task in it'"]


# ----- binding deadline -----

def test_the_fixture_binding_deadlines() -> None:
    state, data_date, data = fixture_state()
    schedule = CpmScheduler().schedule(state, data_date, ZONES)
    assert {s: t.binding_deadline for s, t in schedule.tasks.items()} == {
        t["id"]: t["bindingDeadline"] for t in data["tasks"]}


def test_a_deadline_free_task_inherits_the_deadline_it_feeds() -> None:
    hard = Deadline(utc("2026-11-17T18:00"), DeadlineKind.HARD)
    s = run(task("a-1"), task("a-2", after=(("a-1", 0),), deadline=hard))
    assert s.tasks["a-2"].binding_deadline == "a-2"
    assert s.tasks["a-1"].binding_deadline == "a-2"
    assert s.tasks["a-1"].critical and s.tasks["a-1"].total_float_hours is not None
    assert s.tasks["a-1"].total_float_hours < 0


def test_a_binding_deadline_passes_through_a_cancelled_task() -> None:
    # a-3 runs Tue 14:00 to 22:00Z; its soft deadline Tue 18:00Z is earlier, so it binds.
    soft = Deadline(utc("2026-11-17T18:00"), DeadlineKind.SOFT)
    s = run(task("a-1"), task("a-2", after=(("a-1", 0),), status=Status.CANCELLED),
            task("a-3", after=(("a-2", 0),), deadline=soft))
    assert s.tasks["a-1"].binding_deadline == "a-3"
    assert s.tasks["a-2"].binding_deadline is None


def test_no_deadline_binds_when_the_project_finish_is_earlier() -> None:
    late = Deadline(utc("2026-11-30T22:00"), DeadlineKind.HARD)
    s = run(task("a-1"), task("a-2", after=(("a-1", 0),), deadline=late))
    assert s.tasks["a-1"].binding_deadline is None and s.tasks["a-2"].binding_deadline is None


def test_a_deadline_equal_to_the_project_finish_binds() -> None:
    # a-1: 8 h from Mon 14:00Z, finishing Mon 22:00Z, which is also the project's finish.
    exact = Deadline(utc("2026-11-16T22:00"), DeadlineKind.SOFT)
    assert run(task("a-1", deadline=exact)).tasks["a-1"].binding_deadline == "a-1"


def test_equal_deadlines_bind_in_natural_id_order() -> None:
    same = Deadline(utc("2026-11-17T18:00"), DeadlineKind.HARD)
    s = run(task("a-1"), task("a-10", after=(("a-1", 0),), deadline=same), task("a-2", after=(("a-1", 0),), deadline=same))
    assert s.tasks["a-1"].binding_deadline == "a-2"


def test_an_own_deadline_equal_to_a_successor_constraint_binds_in_natural_id_order() -> None:
    # a-2 runs Tue 14:00 to 22:00Z and its deadline Tue 22:00Z binds it, so a-1 must finish by Tue 14:00Z.
    # a-1's own deadline is that same instant; natural order picks a-1 over a-2, although a-2's constraint comes first.
    s = run(task("a-1", deadline=Deadline(utc("2026-11-17T14:00"), DeadlineKind.SOFT)),
            task("a-2", after=(("a-1", 0),), deadline=Deadline(utc("2026-11-17T22:00"), DeadlineKind.HARD)))
    assert s.tasks["a-2"].binding_deadline == "a-2"
    assert s.tasks["a-1"].binding_deadline == "a-1"


# ----- what held each task up, lateness and late -----

def test_the_fixture_tasks_are_held_up_by_their_latest_predecessor_through_cancelled_ones() -> None:
    state, data_date, _ = fixture_state()
    held = {s: t.held_up_by for s, t in CpmScheduler().schedule(state, data_date, ZONES).tasks.items()
            if t.held_up_by is not None}
    dependency = HoldKind.DEPENDENCY
    # s45tvwmk waits on cancelled jn5w539n, whose pass kvksfbxw's finish sets; f84kdjss waits on its own date.
    assert held == {"24z3375t": HeldUp("kvksfbxw", dependency), "e3vnz0s7": HeldUp("s45tvwmk", dependency),
                    "kvksfbxw": HeldUp("j8x8j1cf", dependency), "s45tvwmk": HeldUp("kvksfbxw", dependency),
                    "vzqq7f7r": HeldUp("s45tvwmk", dependency), "yqkddq13": HeldUp("z4h6m1d6", dependency),
                    "z4h6m1d6": HeldUp("vzqq7f7r", dependency)}


def test_of_two_predecessors_the_later_holds_and_a_tie_goes_to_the_first_id() -> None:
    s = run(task("a-1", hours=4), task("a-2", hours=4, owner="agents"), task("a-3", hours=2, owner="agents"),
            task("a-4", hours=1, after=(("a-1", 0), ("a-3", 0))), task("a-5", hours=1, after=(("a-1", 0), ("a-2", 0))))
    assert (s.tasks["a-4"].held_up_by, s.tasks["a-5"].held_up_by) == (
        HeldUp("a-1", HoldKind.DEPENDENCY), HeldUp("a-1", HoldKind.DEPENDENCY))


def test_through_a_cancelled_task_the_later_of_its_predecessors_holds() -> None:
    # a-3, cancelled, follows a-1 (Monday 09:00 to 17:00) and a-2 (the agents, 09:00 to 11:00); a-4 after a-3
    # starts Tuesday 09:00, held by a-1, whose finish a-3 passes on.
    s = run(task("a-1"), task("a-2", hours=2, owner="agents"),
            task("a-3", after=(("a-1", 0), ("a-2", 0)), status=Status.CANCELLED), task("a-4", after=(("a-3", 0),)))
    assert s.tasks["a-4"].held_up_by == HeldUp("a-1", HoldKind.DEPENDENCY)


def test_a_task_whose_predecessors_finished_before_the_data_date_is_held_up_by_none() -> None:
    done = task("a-1", status=Status.DONE, actual_start=utc("2026-11-12T14:00"), actual_finish=utc("2026-11-12T22:00"))
    assert run(done, task("a-2", after=(("a-1", 0),))).tasks["a-2"].held_up_by is None


def test_lateness_is_calendar_hours_past_the_deadline_and_late_is_a_deadline_passed() -> None:
    passed = Deadline(utc("2026-11-13T22:00"), DeadlineKind.SOFT)
    missed = Deadline(utc("2026-11-16T18:00"), DeadlineKind.HARD)
    s = run(task("a-1", deadline=passed), task("a-2", hours=8, owner="agents", deadline=missed),
            task("a-3", hours=1, owner="agents", deadline=missed), task("a-4"))
    assert {i: (t.lateness_hours, t.late) for i, t in s.tasks.items()} == {
        "a-1": (72, True), "a-2": (4, False), "a-3": (0, False), "a-4": (None, False)}


def test_a_done_task_has_no_lateness_though_it_finished_past_its_deadline() -> None:
    # Lateness is of the schedule's finish; a done task's finish is its actual
    # one. The same deadline on an open task, finishing Monday 22:00Z, is 100 calendar hours past Thursday 18:00Z.
    due = Deadline(utc("2026-11-12T18:00"), DeadlineKind.HARD)
    s = run(task("a-1", status=Status.DONE, actual_start=utc("2026-11-12T14:00"), actual_finish=utc("2026-11-12T22:00"), deadline=due), task("a-2", deadline=due))
    assert (s.tasks["a-1"].lateness_hours, s.tasks["a-2"].lateness_hours) == (None, 100)


def test_a_task_in_progress_is_held_up_by_a_predecessor_done_at_the_data_date() -> None:
    done = task("a-1", status=Status.DONE, actual_start=utc("2026-11-13T14:00"), actual_finish=utc("2026-11-16T14:00"))
    started = task("a-2", after=(("a-1", 0),), status=Status.IN_PROGRESS, remaining_hours=2, actual_start=utc("2026-11-13T15:00"))
    assert run(done, started).tasks["a-2"].held_up_by == HeldUp("a-1", HoldKind.DEPENDENCY)


def test_a_predecessor_ending_with_the_day_holds_up_the_task_starting_the_next_morning() -> None:
    s = run(task("a-1"), task("a-2", after=(("a-1", 0),)))
    assert (s.tasks["a-2"].start, s.tasks["a-2"].held_up_by) == (utc("2026-11-17T14:00"),
                                                                HeldUp("a-1", HoldKind.DEPENDENCY))


def test_of_predecessors_finishing_together_the_first_in_natural_order_holds() -> None:
    # a-2 and a-10 both finish Monday 22:00Z; natural order puts a-2 first, plain text a-10.
    s = run(task("a-2"), task("a-10"), task("a-11", after=(("a-2", 0), ("a-10", 0)), owner="agents"),
            avail=(availability("human", EVERY_DAY), availability("agents", EVERY_DAY)))
    assert s.tasks["a-11"].held_up_by == HeldUp("a-2", HoldKind.DEPENDENCY)


def test_a_deadline_at_the_data_date_has_not_passed() -> None:
    at_now = Deadline(utc("2026-11-16T14:00"), DeadlineKind.SOFT)
    assert run(task("a-1", deadline=at_now)).tasks["a-1"].late is False


# ----- what held a task up, on a placement written by hand -----

def _placed(holds: dict[str, dict[str, int]], spans: dict[str, tuple[str, str]], waiting: str,
            capacity: dict[str, int] | None = None) -> HeldUp | None:
    """The hold-up of `waiting` on a hand-written placement of human tasks free to start Monday 09:00."""
    r = _Run(_state(*(task(i, hours=1) for i in sorted(spans))), utc("2026-11-16T14:00"), ZONES, "human")
    start = {i: slot_floor(utc(a)) for i, (a, _) in spans.items()}
    finish = {i: slot_floor(utc(b)) for i, (_, b) in spans.items()}
    placement = Placement(start, finish, holds, capacity or {"human": 4})
    held, _ = r.held_up(start, finish, placement)  # type: ignore[arg-type]
    return held[waiting]


def test_a_task_finished_one_slot_before_the_release_is_not_counted_busy() -> None:
    # a-1 and a-2 each take half of the human; a-2 ends a slot before a-1 does. a-3, also half, would have fit
    # beside a-1 alone, so a-1 did not hold it up.
    held = _placed({"a-1": {"human": 2}, "a-2": {"human": 2}, "a-3": {"human": 2}},
                   {"a-1": ("2026-11-16T14:00", "2026-11-16T18:00"), "a-2": ("2026-11-16T14:00", "2026-11-16T17:45"),
                    "a-3": ("2026-11-16T18:00", "2026-11-16T19:00")}, "a-3")
    assert held is None


def test_of_two_releases_before_one_start_the_later_holds() -> None:
    # a-1 releases the human at Monday 22:00Z, a-2 (placed overnight by hand) at Tuesday 14:00Z; a-3 starts then.
    held = _placed({"a-1": {"human": 4}, "a-2": {"human": 4}, "a-3": {"human": 4}},
                   {"a-1": ("2026-11-16T21:00", "2026-11-16T22:00"), "a-2": ("2026-11-17T13:00", "2026-11-17T14:00"),
                    "a-3": ("2026-11-17T14:00", "2026-11-17T15:00")}, "a-3")
    assert held == HeldUp("a-2", HoldKind.RESOURCE, "human")


RESEARCH = "category:research"


def test_a_resource_hold_names_the_resource_that_was_full_not_another_the_tasks_share() -> None:
    # a-1 and a-2 each take half of the human and the one research slot; a-2 starts as a-1 releases them. The human had
    # room for both halves, so research, full, is the resource that held a-2 up.
    held = _placed({"a-1": {"human": 2, RESEARCH: 1}, "a-2": {"human": 2, RESEARCH: 1}},
                   {"a-1": ("2026-11-16T14:00", "2026-11-16T15:00"), "a-2": ("2026-11-16T15:00", "2026-11-16T16:00")},
                   "a-2", {"human": 4, RESEARCH: 1})
    assert held == HeldUp("a-1", HoldKind.RESOURCE, RESEARCH)


def test_of_two_full_resources_one_release_frees_the_hold_names_the_first_in_text_order() -> None:
    # a-1 takes all of the human and the research slot; a-2 needs both. "category:research" is before "human".
    held = _placed({"a-1": {"human": 4, RESEARCH: 1}, "a-2": {"human": 4, RESEARCH: 1}},
                   {"a-1": ("2026-11-16T14:00", "2026-11-16T15:00"), "a-2": ("2026-11-16T15:00", "2026-11-16T16:00")},
                   "a-2", {"human": 4, RESEARCH: 1})
    assert held == HeldUp("a-1", HoldKind.RESOURCE, RESEARCH)


def test_of_two_tasks_releasing_together_the_first_id_holds_whatever_its_resource() -> None:
    # a-1 releases the human and a-2 the research slot at 15:00Z; a-3 needs both. a-1 is first in natural order,
    # though its resource, "human", is after "category:research" in text order.
    held = _placed({"a-1": {"human": 4}, "a-2": {RESEARCH: 1}, "a-3": {"human": 4, RESEARCH: 1}},
                   {"a-1": ("2026-11-16T14:00", "2026-11-16T15:00"), "a-2": ("2026-11-16T14:00", "2026-11-16T15:00"),
                    "a-3": ("2026-11-16T15:00", "2026-11-16T16:00")}, "a-3", {"human": 4, RESEARCH: 1})
    assert held == HeldUp("a-1", HoldKind.RESOURCE, "human")


def test_a_dependency_hold_names_no_resource() -> None:
    held = run(task("a-1"), task("a-2", after=(("a-1", 0),))).tasks["a-2"].held_up_by
    assert held is not None and held.resource is None


# ----- segments, today and fixed blocks -----

def test_segments_are_the_runs_of_working_time_across_a_weekend_and_a_fixed_block() -> None:
    meeting = FixedBlock("meeting", utc("2026-11-23T16:00"), utc("2026-11-23T17:00"))
    avail = (availability("human", fixed_blocks=(meeting,)), availability("agents"))
    # Friday 15:00 New York: 2 h on Friday, 2 h and 5 h on Monday around the meeting, the last hour on Tuesday.
    s = run(task("a-1", hours=10), data_date="2026-11-20T20:00", avail=avail)
    assert s.tasks["a-1"].segments == ((utc("2026-11-20T20:00"), utc("2026-11-20T22:00")),
                                       (utc("2026-11-23T14:00"), utc("2026-11-23T16:00")),
                                       (utc("2026-11-23T17:00"), utc("2026-11-23T22:00")),
                                       (utc("2026-11-24T14:00"), utc("2026-11-24T15:00")))


def test_a_task_in_progress_has_segments_from_its_resume_and_closed_work_has_none() -> None:
    s = run(task("a-1", hours=8, status=Status.IN_PROGRESS, remaining_hours=4, actual_start=utc("2026-11-13T14:00")),
            task("a-2", hours=0, after=(("a-1", 0),)), task("a-3", status=Status.DONE, actual_start=utc("2026-11-12T14:00"), actual_finish=utc("2026-11-12T22:00")),
            task("a-4", status=Status.CANCELLED), group("a-5"), task("a-6", hours=1, parent="a-5"))
    assert s.tasks["a-1"].start == utc("2026-11-13T14:00")
    assert s.tasks["a-1"].segments == ((utc("2026-11-16T14:00"), utc("2026-11-16T18:00")),)
    assert [s.tasks[i].segments for i in ("a-2", "a-3", "a-4", "a-5")] == [(), (), (), ()]


def test_today_holds_the_tasks_working_on_the_data_dates_day_in_start_order() -> None:
    s = run(task("a-1", hours=4), task("a-2", hours=2, owner="agents"), task("a-3", after=(("a-1", 0),)),
            task("a-4", hours=1, owner="agents", start_no_earlier_than=utc("2026-11-17T14:00")),
            task("a-5", hours=0, after=(("a-2", 0),)), task("a-6", hours=1, owner="agents", start_no_earlier_than=utc("2026-11-16T15:00")))
    assert s.today == ("a-1", "a-2", "a-6", "a-3")


def test_today_is_the_humans_day_in_his_time_zone() -> None:
    nights = Availability("agents", NY.key, AROUND_THE_CLOCK)
    s = run(task("a-1", hours=1, owner="agents", start_no_earlier_than=utc("2026-11-17T04:00")),
            task("a-2", hours=1, owner="agents", start_no_earlier_than=utc("2026-11-17T05:00")),
            avail=(availability("human"), nights))
    assert s.today == ("a-1",)  # 23:00 Monday in New York is today; 00:00 Tuesday is not


def test_fixed_blocks_are_the_occurrences_over_the_schedules_weeks() -> None:
    human_blocks = (
        FixedBlock("before the week", utc("2026-11-13T15:00"), utc("2026-11-13T16:00")),
        FixedBlock("ends as the week begins", utc("2026-11-16T04:00"), utc("2026-11-16T05:00")),
        FixedBlock("sunday night", utc("2026-11-16T04:00"), utc("2026-11-16T05:00"), "FREQ=WEEKLY"),
        FixedBlock("meeting", utc("2026-11-16T15:00"), utc("2026-11-16T16:00")),
        FixedBlock("dojo", utc("2026-11-18T23:00"), utc("2026-11-19T00:30"), "FREQ=WEEKLY"),
        FixedBlock("starts as the weeks end", utc("2026-11-30T05:00"), utc("2026-11-30T06:00")),
    )
    agents_blocks = (FixedBlock("maintenance", utc("2026-11-17T15:00"), utc("2026-11-17T16:00")),)
    avail = (availability("human", fixed_blocks=human_blocks), availability("agents", fixed_blocks=agents_blocks))
    s = run(task("a-1", hours=48), data_date="2026-11-17T14:00", avail=avail)
    assert s.tasks["a-1"].finish == utc("2026-11-24T22:00")
    # The weeks run from Monday 16 November 05:00Z to Monday 30 November 05:00Z (midnights in New York).
    assert s.weeks == (utc("2026-11-16T05:00"), utc("2026-11-30T05:00"))
    assert [(b.title, b.resource, b.start, b.end) for b in s.fixed_blocks] == [
        ("meeting", "human", utc("2026-11-16T15:00"), utc("2026-11-16T16:00")),
        ("maintenance", "agents", utc("2026-11-17T15:00"), utc("2026-11-17T16:00")),
        ("dojo", "human", utc("2026-11-18T23:00"), utc("2026-11-19T00:30")),
        ("sunday night", "human", utc("2026-11-23T04:00"), utc("2026-11-23T05:00")),
        ("dojo", "human", utc("2026-11-25T23:00"), utc("2026-11-26T00:30")),
        ("sunday night", "human", utc("2026-11-30T04:00"), utc("2026-11-30T05:00")),
    ]
    assert {b.start.tzinfo for b in s.fixed_blocks} == {b.end.tzinfo for b in s.fixed_blocks} == {timezone.utc}


def test_with_no_task_the_fixed_blocks_cover_the_data_dates_week() -> None:
    dojo = FixedBlock("dojo", utc("2026-11-18T23:00"), utc("2026-11-19T00:30"), "FREQ=WEEKLY")
    s = run(task("a-1", status=Status.CANCELLED), data_date="2026-11-17T14:00",
            avail=(availability("human", fixed_blocks=(dojo,)), availability("agents")))
    assert [b.start for b in s.fixed_blocks] == [utc("2026-11-18T23:00")]
    assert s.weeks == (utc("2026-11-16T05:00"), utc("2026-11-23T05:00"))


def test_the_human_zone_is_utc_without_the_humans_availability() -> None:
    state = _state(task("a-1", owner="agents"), avail=(availability("agents"),))
    assert critical_path.human_zone(state, ZONES, "human") is timezone.utc
    assert critical_path.human_zone(_state(task("a-1")), ZONES, "human") is NY


TOKYO = ZoneInfo("Asia/Tokyo")


def test_the_day_and_the_weeks_are_the_humans_in_a_zone_other_than_new_york() -> None:
    # The user in Tokyo (UTC+9), agents on UTC. The data date 2026-11-16T16:00Z is Tuesday 01:00 in Tokyo
    # (Monday 11:00 in New York), so today runs from 2026-11-16T15:00Z to 2026-11-17T15:00Z, and the week
    # from Monday 00:00 in Tokyo, 2026-11-15T15:00Z. The last finish, 2026-11-17T16:00Z, is Wednesday
    # 01:00 in Tokyo, so the weeks end on Monday 23 November 00:00 in Tokyo, 2026-11-22T15:00Z.
    blocks = (FixedBlock("sunday in tokyo", utc("2026-11-15T14:00"), utc("2026-11-15T15:00")),
              FixedBlock("monday in tokyo", utc("2026-11-15T15:00"), utc("2026-11-15T16:00")),
              FixedBlock("sunday night in tokyo", utc("2026-11-22T14:00"), utc("2026-11-22T15:00")),
              FixedBlock("the next monday in tokyo", utc("2026-11-22T15:00"), utc("2026-11-22T16:00")))
    the_human = Availability("human", "Asia/Tokyo", EVERY_DAY, fixed_blocks=blocks)
    agents = Availability("agents", "UTC", AROUND_THE_CLOCK)
    s = CpmScheduler().schedule(
        _state(task("a-1", hours=1, owner="agents", start_no_earlier_than=utc("2026-11-17T06:00")),
               task("a-2", hours=2, owner="agents", start_no_earlier_than=utc("2026-11-17T14:00")),
               task("a-3", hours=1, owner="agents", start_no_earlier_than=utc("2026-11-17T15:00")),
               avail=(the_human, agents)),
        utc("2026-11-16T16:00"), {"Asia/Tokyo": TOKYO, "UTC": ZoneInfo("UTC")})
    assert s.tasks["a-2"].segments == ((utc("2026-11-17T14:00"), utc("2026-11-17T16:00")),)
    assert s.today == ("a-1", "a-2")  # a-2 runs on past Tokyo's midnight; a-3 starts at it
    assert [b.title for b in s.fixed_blocks] == ["monday in tokyo", "sunday night in tokyo"]
    assert s.weeks == (utc("2026-11-15T15:00"), utc("2026-11-22T15:00"))


def test_availability_is_each_roles_runs_of_working_time_over_the_schedules_weeks() -> None:
    # Data date Tuesday 24 November; the weeks run from Monday 23 November 05:00Z to Monday 30 November 05:00Z.
    # The user: weekdays 9 to 5 in New York less Thanksgiving (Thursday 26), a light Friday (9 to 12) and a meeting
    # on Tuesday 11:00 to 12:00. The agents work every hour of every day in UTC, so the weeks cut their
    # first run at Monday 05:00Z and their last at Monday 30 November 05:00Z.
    meeting = FixedBlock("meeting", utc("2026-11-24T16:00"), utc("2026-11-24T17:00"))
    the_human = Availability("human", NY.key, WEEKDAYS, fixed_blocks=(meeting,),
                       exceptions=(AvailabilityException(datetime(2026, 11, 27).date(), (TimeRange(time(9), time(12)),)),))
    agents = Availability("agents", "UTC", AROUND_THE_CLOCK, holidays=None)
    s = CpmScheduler().schedule(_state(task("a-1", hours=1), avail=(the_human, agents)), utc("2026-11-24T14:00"),
                                {**ZONES, "UTC": ZoneInfo("UTC")})
    by = {r: [(i.start, i.end) for i in s.availability if i.resource == r] for r in ("human", "agents")}
    assert by["human"] == [(utc("2026-11-23T14:00"), utc("2026-11-23T22:00")),
                           (utc("2026-11-24T14:00"), utc("2026-11-24T16:00")),
                           (utc("2026-11-24T17:00"), utc("2026-11-24T22:00")),
                           (utc("2026-11-25T14:00"), utc("2026-11-25T22:00")),
                           (utc("2026-11-27T14:00"), utc("2026-11-27T17:00"))]
    assert by["agents"] == [(utc("2026-11-23T05:00"), utc("2026-11-23T23:45")),
                            *((utc(f"2026-11-{d}T00:00"), utc(f"2026-11-{d}T23:45")) for d in range(24, 30)),
                            (utc("2026-11-30T00:00"), utc("2026-11-30T05:00"))]
    assert [(i.start, i.resource) for i in s.availability] == sorted((i.start, i.resource) for i in s.availability)
    assert {i.start.tzinfo for i in s.availability} == {timezone.utc}


def test_availability_is_one_run_across_a_utc_midnight_and_orders_roles_at_one_start() -> None:
    # 17:00 to 22:00 in New York is 22:00Z to 03:00Z: one run, though it crosses midnight in UTC. Both roles
    # start at once, the agents listed first.
    evenings = tuple((TimeRange(time(17), time(22)),) if d < 5 else () for d in range(7))
    s = run(task("a-1", hours=1), data_date="2026-11-20T22:00",
            avail=(availability("human", weekly=evenings), availability("agents", weekly=evenings)))
    assert [(i.resource, i.start, i.end) for i in s.availability] == [
        ("agents", utc("2026-11-16T22:00"), utc("2026-11-17T03:00")),
        ("human", utc("2026-11-16T22:00"), utc("2026-11-17T03:00")),
        *((r, utc(f"2026-11-{d}T22:00"), utc(f"2026-11-{d + 1}T03:00")) for d in range(17, 21) for r in ("agents", "human")),
    ]
