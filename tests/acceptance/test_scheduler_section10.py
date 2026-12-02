"""The acceptance cases against the PyJobShop scheduler, each with a planted
variant that must fail: availability, each part of the objective, lateness, determinism, and what held a
task up with the float its resource link carries.

The fixture's availability throughout: the user 09:00 to 17:00 New York on weekdays (14:00 to 22:00Z
in November), the agents the same unless a case says otherwise; data date Monday 2026-11-16
09:00 New York unless a case says otherwise.
"""

from dataclasses import replace
from datetime import datetime, time, timezone
from typing import Any
from zoneinfo import ZoneInfo

import pytest

from cranepm.domain.model import (
    Availability, Category, Deadline, DeadlineKind, Dependency, FixedBlock, Project, Resource, ResourceKind, State,
    Status, Task, TimeRange,
)
from cranepm.engine import critical_path
from cranepm.engine import objective
from cranepm.engine.objective import TIERS
from cranepm.engine.errors import SolverError
from cranepm.engine.pyjobshop_scheduler import PyJobShopScheduler, SolverParameters
from cranepm.engine.schedule import HeldUp, HoldKind, Schedule
from cranepm.engine.slots import slot_floor
from cranepm.engine.translation import Translation
from registries import TASK_TYPES

NY = "America/New_York"
ZONES = {NY: ZoneInfo(NY)}
RESOURCES = (Resource("human", "Alex", ResourceKind.RENEWABLE, "hours", 1),
             Resource("agents", "Agents", ResourceKind.RENEWABLE, "hours", 5))
NINE_TO_FIVE = tuple((TimeRange(time(9), time(17)),) if d < 5 else () for d in range(7))
EVERY_DAY = tuple((TimeRange(time(9), time(17)),) for _ in range(7))
MONDAY = "2026-11-16T14:00"


def utc(text: str) -> datetime:
    return datetime.fromisoformat(text).replace(tzinfo=timezone.utc)


def task(ident: str, hours: float = 8, owner: str = "human", deps: tuple[str, ...] = (), **kwargs: Any) -> Task:
    return Task(ident, kwargs.pop("parent", ident.split("-")[0]), ident, "Why.", "Done.", "code",
                kwargs.pop("status", Status.NOT_STARTED), owner, hours=hours,
                dependencies=tuple(Dependency(p) for p in deps), **kwargs)


def hard(at: str) -> Deadline:
    return Deadline(utc(at), DeadlineKind.HARD)


def soft(at: str) -> Deadline:
    return Deadline(utc(at), DeadlineKind.SOFT)


def state(*tasks: Task, human: Availability | None = None, agents_weekly=NINE_TO_FIVE,  # type: ignore[no-untyped-def]
          categories: tuple[Category, ...] = (Category("research"), Category("service")),
          project_category: dict[str, str] | None = None) -> State:
    names = sorted({t.parent for t in tasks})
    kinds = project_category or {}
    projects = tuple(Project(p, p.upper(), "Goal.", kinds.get(p, "research")) for p in names)
    availabilities = (human or Availability("human", NY, NINE_TO_FIVE), Availability("agents", NY, agents_weekly))
    return State(projects, tasks, RESOURCES, availabilities, categories=categories, task_types=TASK_TYPES)


def solve(s: State, data_date: str = MONDAY, scheduler: Any = None) -> Schedule:
    return (scheduler or PyJobShopScheduler()).schedule(s, utc(data_date), ZONES)


def span(schedule: Schedule, ident: str) -> tuple[datetime | None, datetime | None]:
    t = schedule.tasks[ident]
    return t.start, t.finish


# ----- Availability -----

def test_availability_a_task_spanning_a_weekend_pauses_across_it() -> None:
    s = state(task("a-1", hours=12))
    assert span(solve(s, "2026-11-20T14:00"), "a-1") == (utc("2026-11-20T14:00"), utc("2026-11-23T18:00"))


def test_availability_plant_with_weekends_worked_the_task_does_not_pause() -> None:
    s = state(task("a-1", hours=12), human=Availability("human", NY, EVERY_DAY))
    assert solve(s, "2026-11-20T14:00").tasks["a-1"].finish == utc("2026-11-21T18:00")


def test_availability_a_task_crossing_a_holiday_pauses_across_it() -> None:
    # Thanksgiving, Thursday 2026-11-26.
    s = state(task("a-1", hours=16))
    assert solve(s, "2026-11-25T14:00").tasks["a-1"].finish == utc("2026-11-27T22:00")


def test_availability_plant_without_holidays_the_task_works_thanksgiving() -> None:
    s = state(task("a-1", hours=16), human=Availability("human", NY, NINE_TO_FIVE, holidays=None))
    assert solve(s, "2026-11-25T14:00").tasks["a-1"].finish == utc("2026-11-26T22:00")


LONG_AGENT_TASK = task("a-2", hours=48, owner="agents")  # holds the project's finish past the deadline


def test_availability_a_deadline_on_a_non_working_day_sets_the_late_finish_at_the_last_working_slot() -> None:
    s = state(task("a-1", deadline=hard("2026-11-21T18:00")), LONG_AGENT_TASK)
    t = solve(s).tasks["a-1"]
    assert (t.late_finish, t.total_float_hours) == (utc("2026-11-20T22:00"), 32)


def test_availability_plant_with_weekends_worked_the_late_finish_is_the_deadline() -> None:
    s = state(task("a-1", deadline=hard("2026-11-21T18:00")), LONG_AGENT_TASK, human=Availability("human", NY, EVERY_DAY))
    assert solve(s).tasks["a-1"].late_finish == utc("2026-11-21T18:00")


MEETING = FixedBlock("Meeting", utc("2026-11-16T16:00"), utc("2026-11-16T17:00"))


def test_availability_a_fixed_block_inside_a_task_adds_its_hour() -> None:
    s = state(task("a-1", hours=4), human=Availability("human", NY, NINE_TO_FIVE, fixed_blocks=(MEETING,)))
    assert span(solve(s), "a-1") == (utc("2026-11-16T14:00"), utc("2026-11-16T19:00"))


def test_availability_plant_without_the_block_the_task_takes_four_elapsed_hours() -> None:
    assert solve(state(task("a-1", hours=4))).tasks["a-1"].finish == utc("2026-11-16T18:00")


# ----- Objective: when capacity is short, work needed for a hard deadline goes first -----

def _objective_a() -> State:
    # a-1 is shorter, so placing it first gives the earlier finishes; a-2's hard deadline needs Monday.
    return state(task("a-1", hours=4), task("a-2", hours=8, deadline=hard("2026-11-16T22:00")))


def test_objective_a_hard_deadline_work_is_placed_first() -> None:
    s = solve(_objective_a())
    assert span(s, "a-2") == (utc("2026-11-16T14:00"), utc("2026-11-16T22:00"))
    assert s.tasks["a-2"].lateness_hours == 0


def test_objective_a_plant_without_the_hard_deadline_tier_the_deadline_is_missed() -> None:
    no_hard = PyJobShopScheduler(tiers=[t for t in TIERS if t.term is not objective.hard_lateness])
    # a-1 runs 09:00 to 13:00 New York, so a-2 ends Tuesday 13:00: 20 calendar hours past Monday 17:00.
    assert solve(_objective_a(), scheduler=no_hard).tasks["a-2"].lateness_hours == 20


# ----- Objective: every open task is placed, deadline-free work included -----

def test_objective_b_every_open_task_is_placed_deadline_free_work_included() -> None:
    s = solve(state(task("a-1", hours=4), task("a-2", hours=8, deadline=hard("2026-11-16T22:00")),
                    task("a-3", hours=2, owner="agents"), task("a-4", hours=0, deps=("a-1",))))
    assert all(t.start is not None and t.finish is not None for t in s.tasks.values())


# ----- Objective: weekly targets -----

DONE_SERVICE = task("b-1", status=Status.DONE, actual_start=utc("2026-11-16T14:00"), actual_finish=utc("2026-11-16T22:00"))
TARGETS = (Category("research", weekly_target_hours=8), Category("service", weekly_target_hours=8))
KINDS = {"a": "research", "b": "service"}
FRIDAY = "2026-11-20T14:00"


def _behind_and_ahead(*extra: Task) -> State:
    # Friday holds the week's last 8 working hours. Service has its 8 h done (ahead); research has none (behind).
    # b-2 is shorter, so the finish tier alone would place it first.
    return state(task("a-1", hours=8), task("b-2", hours=4), DONE_SERVICE, *extra,
                 categories=TARGETS, project_category=KINDS)


def test_objective_c_a_category_behind_its_weekly_target_is_favored() -> None:
    assert solve(_behind_and_ahead(), FRIDAY).tasks["a-1"].start == utc("2026-11-20T14:00")


def test_objective_c_plant_without_the_weekly_tier_the_category_ahead_goes_first() -> None:
    no_weekly = PyJobShopScheduler(tiers=[t for t in TIERS if t.term is not objective.weekly_shortfall])
    assert solve(_behind_and_ahead(), FRIDAY, no_weekly).tasks["b-2"].start == utc("2026-11-20T14:00")


def test_objective_f_agents_hours_do_not_count_toward_a_weekly_target() -> None:
    # An agents' research task placed this Friday would meet research's target if agents counted.
    s = solve(_behind_and_ahead(task("a-3", hours=8, owner="agents")), FRIDAY)
    assert (s.tasks["a-3"].finish, s.tasks["a-1"].start) == (utc("2026-11-20T22:00"), utc("2026-11-20T14:00"))


def test_objective_f_plant_counting_agents_hours_lets_the_category_ahead_go_first(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(objective, "target_quarters", lambda task, human, share: 4)
    s = solve(_behind_and_ahead(task("a-3", hours=8, owner="agents")), FRIDAY)
    assert s.tasks["b-2"].start == utc("2026-11-20T14:00")


# ----- Delegation: attended agent work takes its attended share of the user's capacity -----

def _attended_and_own(share: float = 0.5) -> State:
    # Two attended agent tasks and one of the user's own, 4 h each, all free to start Monday 09:00 New York.
    the_human = Resource("human", "Alex", ResourceKind.RENEWABLE, "hours", 1, attended_share=share)
    s = state(task("a-1", hours=4, owner="agents", attended=True), task("a-2", hours=4, owner="agents", attended=True),
              task("a-3", hours=4))
    return replace(s, resources=(the_human, RESOURCES[1]))


def test_delegation_attended_work_at_a_half_share_runs_two_at_once_and_his_own_work_waits() -> None:
    s = solve(_attended_and_own())
    assert [s.tasks[i].start for i in ("a-1", "a-2", "a-3")] == [utc("2026-11-16T14:00")] * 2 + [utc("2026-11-16T18:00")]


def test_delegation_attended_work_at_a_whole_share_runs_one_at_a_time() -> None:
    s = solve(_attended_and_own(share=1.0))
    starts = sorted(s.tasks[i].start for i in ("a-1", "a-2", "a-3"))  # type: ignore[type-var]
    assert starts == [utc("2026-11-16T14:00"), utc("2026-11-16T18:00"), utc("2026-11-17T14:00")]


AROUND_THE_CLOCK = tuple((TimeRange(time(0), time(23, 45)),) for _ in range(7))


def test_delegation_an_attended_agent_task_runs_only_in_the_humans_availability() -> None:
    # From Monday 16:00 New York: one hour on Monday, three on Tuesday morning, though agents work all night.
    s = solve(state(task("a-1", hours=4, owner="agents", attended=True), agents_weekly=AROUND_THE_CLOCK), "2026-11-16T21:00")
    assert span(s, "a-1") == (utc("2026-11-16T21:00"), utc("2026-11-17T17:00"))


def test_delegation_plant_the_same_task_unattended_runs_overnight() -> None:
    s = solve(state(task("a-1", hours=4, owner="agents"), agents_weekly=AROUND_THE_CLOCK), "2026-11-16T21:00")
    assert s.tasks["a-1"].finish == utc("2026-11-17T01:00")


class _AttendedTakesNothing(Translation):
    """A planted translation in which attended agent work takes none of the user's capacity."""

    def _holds(self, task: Task, one_at_a_time: set[str]) -> dict[str, int]:
        holds = super()._holds(task, one_at_a_time)
        if task.attended:
            holds.pop("human", None)
        return holds


def test_delegation_plant_attended_work_taking_nothing_lets_his_own_work_run_beside_it() -> None:
    planted = PyJobShopScheduler()
    planted.translation = _AttendedTakesNothing
    assert solve(_attended_and_own(), scheduler=planted).tasks["a-3"].start == utc("2026-11-16T14:00")


# ----- Objective: the human's attended share counts toward a weekly target -----

def _attended_toward_target() -> State:
    # Friday holds the week's last 8 h. Research (target 4 h) can be met only by a-1, attended agent work,
    # 8 h at a half share: 4 h of the user's. Service (target 1 h) by b-1, 4 h of the user's own. Attended work and the
    # user's own work cannot share a slot, so one of them waits for Monday: a-1 first falls 1 h short, b-1 first 2 h.
    return state(task("a-1", hours=8, owner="agents", attended=True), task("b-1", hours=4),
                 categories=(Category("research", weekly_target_hours=4), Category("service", weekly_target_hours=1)),
                 project_category=KINDS)


def test_objective_f_the_humans_attended_share_counts_toward_its_categorys_target() -> None:
    assert solve(_attended_toward_target(), FRIDAY).tasks["a-1"].start == utc("2026-11-20T14:00")


def test_objective_f_plant_counting_only_his_own_work_puts_his_own_task_first(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(objective, "target_quarters", lambda task, human, share: 4 if task.owner == human else 0)
    assert solve(_attended_toward_target(), FRIDAY).tasks["b-1"].start == utc("2026-11-20T14:00")


# ----- Soft deadlines: below hard ones, above weekly targets and finishes -----

def _soft_first() -> State:
    return state(task("a-1", hours=4), task("a-2", hours=8, deadline=soft("2026-11-16T22:00")))


def test_a_soft_deadline_is_met_ahead_of_earlier_finishes() -> None:
    assert solve(_soft_first()).tasks["a-2"].lateness_hours == 0


def test_plant_without_the_soft_deadline_tier_the_soft_deadline_is_missed() -> None:
    no_soft = PyJobShopScheduler(tiers=[t for t in TIERS if t.term is not objective.soft_lateness])
    assert solve(_soft_first(), scheduler=no_soft).tasks["a-2"].lateness_hours == 20


# ----- Weekly targets: the stage's value, in quarter slots -----

def _weekly(*tasks: Task, data_date: str = MONDAY, categories: tuple[Category, ...] = (), kinds: dict[str, str] | None = None,
            human: Availability | None = None, agents: Availability | None = None,
            share: float = 0.5) -> int:
    s = state(*tasks, categories=categories, project_category=kinds, human=human)
    the_human = Resource("human", "Alex", ResourceKind.RENEWABLE, "hours", 1, attended_share=share)
    if agents is not None:
        s = replace(s, availabilities=(s.availabilities[0], agents))
    s = replace(s, resources=(the_human, RESOURCES[1]))
    scheduler = PyJobShopScheduler()
    scheduler.schedule(s, utc(data_date), {**ZONES, "UTC": timezone.utc})
    return next(st.value for st in scheduler.stages if st.tier == "weekly-target shortfall")


def test_weekly_shortfall_is_zero_when_the_target_is_met() -> None:
    assert _weekly(task("a-1", hours=8), task("b-2", hours=4), DONE_SERVICE, data_date=FRIDAY, categories=TARGETS,
                   kinds=KINDS) == 0


def test_weekly_shortfall_counts_a_category_with_nothing_done_in_full() -> None:
    # The attended-share case above: a-1 first meets research; service's 1 h target (16 quarter slots) is unmet.
    assert _weekly(task("a-1", hours=8, owner="agents", attended=True), task("b-1", hours=4), data_date=FRIDAY,
                   categories=(Category("research", weekly_target_hours=4), Category("service", weekly_target_hours=1)),
                   kinds=KINDS) == 16


def test_weekly_shortfall_counts_every_task_of_a_category_whatever_its_place_or_size() -> None:
    # Research (project b, after a in id order) is met by b-1 (2 h), b-2 (a quarter hour) and b-3, attended
    # agent work at a quarter share (2 h, half an hour of the user's): 2.75 h.
    assert _weekly(task("a-1", hours=1), task("b-1", hours=2), task("b-2", hours=0.25),
                   task("b-3", hours=2, owner="agents", attended=True),
                   categories=(Category("research", weekly_target_hours=2.75), Category("service")),
                   kinds={"a": "service", "b": "research"}, share=0.25) == 0


def test_weekly_shortfall_on_a_weekend_with_no_working_hour_left_is_the_whole_target() -> None:
    assert _weekly(task("a-1", hours=8), data_date="2026-11-21T15:00",
                   categories=(Category("research", weekly_target_hours=8), Category("service"))) == 8 * 16


def test_the_week_is_the_humans_in_his_zone_not_utcs_nor_the_agents() -> None:
    # Monday 04:00Z is Sunday 23:00 in New York, the end of a week with no working hour left: research's 8 h
    # are all short. Read in UTC (the agents' zone here), the week would start Monday and hold the user's 8 h.
    agents = Availability("agents", "UTC", NINE_TO_FIVE)
    assert _weekly(task("a-1", hours=8), data_date="2026-11-16T04:00", agents=agents,
                   categories=(Category("research", weekly_target_hours=8), Category("service"))) == 8 * 16


# ----- Category holding: a category held one at a time is a resource of capacity 1 -----

HELD = (Category("research", one_at_a_time=True), Category("service"))


def test_a_category_held_one_at_a_time_runs_one_task_at_a_time_whoever_owns_it() -> None:
    s = solve(state(task("a-1", hours=4), task("a-2", hours=8, owner="agents"), categories=HELD))
    assert [span(s, i) for i in ("a-1", "a-2")] == [(utc("2026-11-16T14:00"), utc("2026-11-16T18:00")),
                                                    (utc("2026-11-16T18:00"), utc("2026-11-17T18:00"))]
    assert s.tasks["a-2"].held_up_by == HeldUp("a-1", HoldKind.RESOURCE, "category:research")


def test_plant_a_category_not_held_lets_both_run_at_once() -> None:
    s = solve(state(task("a-1", hours=4), task("a-2", hours=8, owner="agents")))
    assert s.tasks["a-2"].start == utc("2026-11-16T14:00")


# ----- Capacity: the agents' sessions -----

def test_the_agents_run_five_tasks_at_a_time_and_the_sixth_waits() -> None:
    s = solve(state(*(task(f"a-{k}", hours=2 if k < 6 else 4, owner="agents") for k in range(1, 7))))
    starts = sorted(s.tasks[f"a-{k}"].start for k in range(1, 7))  # type: ignore[type-var]
    assert starts == [utc("2026-11-16T14:00")] * 5 + [utc("2026-11-16T16:00")]


# ----- Edges of the model -----

def test_a_state_with_no_human_schedules_the_agents_work() -> None:
    s = State((Project("a", "A", "Goal.", "research"),), (task("a-1", hours=2, owner="agents"),), (RESOURCES[1],),
              (Availability("agents", NY, NINE_TO_FIVE),), categories=(Category("research"),), task_types=TASK_TYPES)
    assert solve(s).tasks["a-1"].finish == utc("2026-11-16T16:00")


def test_a_cancelled_task_with_no_predecessor_passes_no_lag_on_through_another() -> None:
    # c-1 and c-2 are cancelled; c-1 has no predecessor, so neither holds a-3, whatever the lag after c-2.
    cancelled = {"status": Status.CANCELLED}
    s = solve(state(task("a-1", **cancelled), task("a-2", deps=("a-1",), **cancelled),
                    replace(task("a-3", hours=2), dependencies=(Dependency("a-2", 5),))))
    assert s.tasks["a-3"].start == utc("2026-11-16T14:00")


def test_a_cancelled_task_after_a_done_one_passes_its_finish_on_from_before_the_data_date() -> None:
    # Network 473431 of the deep property run, shrunk by hand. a-1 finished
    # Wednesday 17:00 New York and a-2, cancelled, passes that finish on: a-3's four working hours of lag after it
    # end Thursday 13:00, before the data date, so a-3, critical, starts at the data date, not four hours after it.
    done = {"status": Status.DONE, "actual_start": utc("2026-11-11T14:00"), "actual_finish": utc("2026-11-11T22:00")}
    s = solve(state(task("a-1", **done), task("a-2", deps=("a-1",), status=Status.CANCELLED),
                    replace(task("a-3", hours=2), dependencies=(Dependency("a-2", 4),))))
    assert span(s, "a-3") == (utc("2026-11-16T14:00"), utc("2026-11-16T16:00"))
    assert s.tasks["a-3"].critical


def test_a_cancelled_task_after_a_done_one_passes_its_finish_on_past_the_data_date() -> None:
    # a-1 finished Friday 15:00 New York; a-2, cancelled, passes that on, and a-3's four working hours of lag after it
    # run Friday 15:00 to 17:00 and Monday 09:00 to 11:00, so a-3 starts Monday 11:00, two hours after the data date.
    done = {"status": Status.DONE, "actual_start": utc("2026-11-13T14:00"), "actual_finish": utc("2026-11-13T20:00")}
    s = solve(state(task("a-1", **done), task("a-2", deps=("a-1",), status=Status.CANCELLED),
                    replace(task("a-3", hours=2), dependencies=(Dependency("a-2", 4),))))
    assert span(s, "a-3") == (utc("2026-11-16T16:00"), utc("2026-11-16T18:00"))


def test_many_equal_quarter_hour_tasks_are_scheduled_and_fit_the_horizon() -> None:
    # Forty quarter hours of the user's work: ten hours, so they run into Tuesday. At a work limit of 2 deterministic
    # seconds the forty equal tasks spend it all in presolve's symmetry work and no schedule is found.
    s = solve(state(*(task(f"a-{k}", hours=0.25) for k in range(1, 41))))
    assert max(t.finish for t in s.tasks.values() if t.finish is not None) == utc("2026-11-17T16:00")


def test_a_start_no_earlier_than_date_holds_a_task_up_and_no_resource_does() -> None:
    # a-2 starts at its own date, Monday 18:00Z, just as a-1 releases the human: its date held it, not a-1.
    s = solve(state(task("a-1", hours=4), task("a-2", hours=4, start_no_earlier_than=utc("2026-11-16T18:00"))))
    assert (s.tasks["a-2"].start, s.tasks["a-2"].held_up_by) == (utc("2026-11-16T18:00"), None)


# ----- Objective: an unmeetable or passed hard deadline still yields a schedule, the miss in hours -----

@pytest.mark.parametrize("deadline, lateness", [
    ("2026-11-16T18:00", 4),    # unmeetable: 8 h of work from 09:00 ends 17:00 New York
    ("2026-11-13T22:00", 72),   # already passed: the Friday before, 72 calendar hours before Monday 22:00Z
])
def test_objective_d_a_hard_deadline_no_schedule_meets_still_yields_one_with_the_miss_in_hours(
        deadline: str, lateness: float) -> None:
    t = solve(state(task("a-1", deadline=hard(deadline)))).tasks["a-1"]
    assert (t.finish, t.lateness_hours) == (utc("2026-11-16T22:00"), lateness)


class _HardAsConstraint(Translation):
    """A planted translation that makes each hard deadline a constraint."""

    def _build(self) -> None:
        super()._build()
        for i in self.open:
            d = self.run.by_id[i].deadline
            if d is not None and d.kind is DeadlineKind.HARD:
                self.model.add(self.tasks[i].end <= slot_floor(d.at) - self.dd)


def test_objective_d_plant_a_hard_deadline_as_a_constraint_yields_no_schedule() -> None:
    planted = PyJobShopScheduler()
    planted.translation = _HardAsConstraint
    with pytest.raises(SolverError, match="no schedule within the work limit of 10 deterministic seconds: "
                                           "the hard-deadline lateness stage ended INFEASIBLE"):
        solve(state(task("a-1", deadline=hard("2026-11-16T18:00"))), scheduler=planted)


# ----- Objective: a task in progress yields to a task whose deadline needs its slots -----

def _in_progress_and_deadline() -> State:
    started = task("a-1", status=Status.IN_PROGRESS, remaining_hours=8, actual_start=utc("2026-11-13T14:00"))
    return state(started, task("a-2", deadline=hard("2026-11-16T22:00")))


def test_objective_e_a_task_in_progress_yields_to_a_deadline_that_needs_its_slots() -> None:
    s = solve(_in_progress_and_deadline())
    assert span(s, "a-2") == (utc("2026-11-16T14:00"), utc("2026-11-16T22:00"))
    assert (s.tasks["a-1"].start, s.tasks["a-1"].finish) == (utc("2026-11-13T14:00"), utc("2026-11-17T22:00"))


class _PinnedInProgress(Translation):
    """A planted translation that pins each task in progress to the data date."""

    def _build(self) -> None:
        super()._build()
        for i in self.open:
            if self.run.by_id[i].status is Status.IN_PROGRESS:
                self.model.add(self.tasks[i].start <= 0)


def test_objective_e_plant_pinning_tasks_in_progress_makes_the_deadline_wait() -> None:
    planted = PyJobShopScheduler()
    planted.translation = _PinnedInProgress
    assert solve(_in_progress_and_deadline(), scheduler=planted).tasks["a-2"].lateness_hours == 24


# ----- Late: an open task whose deadline has passed -----

def _late_cases() -> Schedule:
    return solve(state(task("a-1", hours=2, deadline=soft("2026-11-13T22:00")),       # passed: late
                       task("a-2", hours=8, deadline=soft("2026-11-16T15:00")),       # ahead, but missed: not late
                       task("a-3", hours=1, owner="agents", deadline=hard("2026-11-20T22:00")),  # on time
                       task("a-4", hours=1, status=Status.DONE, actual_start=utc("2026-11-12T14:00"),
                            actual_finish=utc("2026-11-12T15:00"), deadline=hard("2026-11-10T22:00"))))


def test_late_an_open_task_past_its_deadline_is_late_and_one_ahead_of_it_is_not() -> None:
    s = _late_cases()
    assert {i: t.late for i, t in s.tasks.items()} == {"a-1": True, "a-2": False, "a-3": False, "a-4": False}


def test_late_plant_late_read_from_the_finish_flags_the_task_whose_deadline_is_ahead(
        monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(critical_path._Run, "_late", lambda self, t: t.deadline is not None and t.status is not Status.DONE
                        and t.deadline.at < datetime(2026, 11, 17, tzinfo=timezone.utc))
    assert _late_cases().tasks["a-2"].late


# ----- What held a task up, and the float a resource link carries -----

def _waits_for_the_human() -> Schedule:
    # a-1 is shorter, so it goes first; a-2 has no predecessor and waits only for the human.
    return solve(state(task("a-1", hours=4), task("a-2", hours=8, deadline=hard("2026-11-17T22:00"))))


def test_a_task_waiting_only_for_a_busy_resource_is_held_up_by_the_task_holding_it() -> None:
    s = _waits_for_the_human()
    assert span(s, "a-2") == (utc("2026-11-16T18:00"), utc("2026-11-17T18:00"))
    assert s.tasks["a-2"].held_up_by == HeldUp("a-1", HoldKind.RESOURCE, "human")
    assert s.tasks["a-1"].held_up_by is None


def test_the_resource_link_carries_the_wait_into_the_earlier_tasks_float() -> None:
    # a-2 is a final task, so its late finish is the project's finish and it is critical; through the link
    # a-1's late finish is a-2's late start, Monday 18:00Z, so a-1 is critical too, where alone it has 8 h.
    t = _waits_for_the_human().tasks["a-1"]
    assert (t.late_finish, t.total_float_hours, t.critical) == (utc("2026-11-16T18:00"), 0, True)


def test_plant_without_resource_links_the_float_ignores_the_wait(monkeypatch: pytest.MonkeyPatch) -> None:
    held_up = critical_path._Run.held_up
    monkeypatch.setattr(critical_path._Run, "held_up", lambda self, s, f, p=None: (held_up(self, s, f, p)[0], []))
    assert _waits_for_the_human().tasks["a-1"].total_float_hours == 8


def test_plant_a_task_that_waits_for_nothing_is_not_held_by_a_resource() -> None:
    # Control: on the agents' five sessions both run at once, and neither holds the other up.
    s = solve(state(task("a-1", hours=4, owner="agents"), task("a-2", hours=8, owner="agents")))
    assert s.tasks["a-2"].held_up_by is None and s.tasks["a-2"].start == utc("2026-11-16T14:00")


def test_only_the_task_whose_release_frees_the_resource_holds_a_task_up() -> None:
    # The user: a-1 (2 h) from 09:00 New York; a-2 waits for agents' x-1 and runs 11:00 to 13:00; a-3 (4 h) then
    # waits for the human. a-2 held a-3 up; a-1, released at 11:00 with the human busy after, did not, so a-1 is a final
    # task with float to the project's finish, Monday 22:00Z: 6 h.
    s = solve(state(task("a-1", hours=2), task("a-2", hours=2, deps=("x-1",)), task("a-3", hours=4),
                    task("x-1", hours=2, owner="agents")))
    assert [s.tasks[i].start for i in ("a-1", "a-2", "a-3")] == [utc("2026-11-16T14:00"), utc("2026-11-16T16:00"),
                                                                  utc("2026-11-16T18:00")]
    assert (s.tasks["a-2"].held_up_by, s.tasks["a-3"].held_up_by) == (HeldUp("x-1", HoldKind.DEPENDENCY),
                                                                      HeldUp("a-2", HoldKind.RESOURCE, "human"))
    assert s.tasks["a-1"].total_float_hours == 6


def test_a_quarter_hour_task_holds_up_the_task_after_it() -> None:
    s = solve(state(task("a-1", hours=0.25), task("a-2", hours=1)))
    assert s.tasks["a-2"].held_up_by == HeldUp("a-1", HoldKind.RESOURCE, "human")


def test_a_resource_with_room_left_holds_no_task_up() -> None:
    # The human at a whole attended share: a-6 (attended, 5 h) waits for the human's own a-5 (4 h, shorter, so first). Four
    # agents' tasks run beside a-5 and leave a fifth session free, so they did not hold a-6 up.
    the_human = Resource("human", "Alex", ResourceKind.RENEWABLE, "hours", 1, attended_share=1.0)
    agents = tuple(task(f"a-{k}", hours=4, owner="agents") for k in range(1, 5))
    s = replace(state(*agents, task("a-5", hours=4), task("a-6", hours=5, owner="agents", attended=True)),
                resources=(the_human, RESOURCES[1]))
    t = solve(s).tasks["a-6"]
    assert (t.start, t.held_up_by) == (utc("2026-11-16T18:00"), HeldUp("a-5", HoldKind.RESOURCE, "human"))


# ----- Determinism: two solves of one input give the same schedule -----

def _ties() -> State:
    # Four equal tasks on the human: every order has the same finishes, so only the search picks one.
    return state(*(task(f"a-{k}", hours=2) for k in range(1, 5)))


def test_determinism_two_solves_of_one_input_give_the_same_schedule() -> None:
    assert solve(_ties()) == solve(_ties())


def _order(schedule: Schedule) -> tuple[str, ...]:
    return tuple(sorted(schedule.tasks, key=lambda i: schedule.tasks[i].start or datetime.min))


class _OrderChangesEachRun(Translation):
    """A planted translation that builds the model in an order that changes from one run to the next,
    as iterating a set under a changing hash seed would; the single-worker search follows build order."""

    runs = 0

    def __init__(self, run: Any, start: Any = None, horizon: int | None = None) -> None:
        if horizon is None:  # a run's solve over the proven horizon takes the order its first solve took
            type(self).runs += 1
            if type(self).runs % 2:
                run.task_ids = list(reversed(run.task_ids))
        super().__init__(run, start, horizon)


def test_determinism_plant_a_model_built_in_a_changing_order_changes_the_schedule() -> None:
    planted = PyJobShopScheduler()
    planted.translation = _OrderChangesEachRun
    assert _order(solve(_ties(), scheduler=planted)) != _order(solve(_ties(), scheduler=planted))


def test_the_solve_reports_each_stage_of_the_objective() -> None:
    # a-2 Monday 09:00 to 17:00 New York (end 32), a-1 Tuesday 09:00 to 13:00 (end 96 + 16 = 112): 144.
    scheduler = PyJobShopScheduler()
    solve(_objective_a(), scheduler=scheduler)
    assert [(st.tier, st.status, st.value, st.bound) for st in scheduler.stages] == [
        ("hard-deadline lateness", "OPTIMAL", 0, 0), ("finish", "OPTIMAL", 144, 144)]
    assert all(st.deterministic_seconds >= 0 for st in scheduler.stages)


def test_the_solver_runs_on_one_worker_with_a_fixed_seed_and_a_work_limit() -> None:
    from ortools.sat.python.cp_model import CpSolver
    solver = CpSolver()
    SolverParameters(work_limit=3.5, random_seed=7).apply(solver)
    p = solver.parameters
    assert (p.num_workers, p.interleave_search, p.random_seed, p.max_deterministic_time, p.max_time_in_seconds) == (
        1, False, 7, 3.5, float("inf"))


def test_several_workers_take_turns_under_interleaved_search() -> None:
    from ortools.sat.python.cp_model import CpSolver
    solver = CpSolver()
    SolverParameters(workers=2).apply(solver)
    assert (solver.parameters.num_workers, solver.parameters.interleave_search) == (2, True)


def test_a_stage_the_work_limit_ends_short_of_optimal_still_gives_its_schedule() -> None:
    # Network 23 at two hundredths of a deterministic second: a stage ends FEASIBLE.
    from property.networks import random_state
    network, dd, zones = random_state(23)
    scheduler = PyJobShopScheduler(SolverParameters(work_limit=0.02))
    scheduler.schedule(network, dd, zones)
    assert "FEASIBLE" in [st.status for st in scheduler.stages]
    assert (scheduler.proving, scheduler.proving_completion, scheduler.optimal) == ([], None, False)  # not proven, so no solve over the proven horizon


def test_plant_a_work_limit_too_short_for_any_schedule_is_reported() -> None:
    from property.networks import random_state
    network, dd, zones = random_state(12)
    with pytest.raises(SolverError, match="no schedule within the work limit of 1e-06 deterministic seconds"):
        PyJobShopScheduler(SolverParameters(work_limit=1e-6)).schedule(network, dd, zones)
