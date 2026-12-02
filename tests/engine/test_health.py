"""Health: late, will miss (hard apart from soft), at risk,
slipped and budgets, read from the schedule the engine computed.

The user works 09:00 to 17:00 New York time on weekdays; the data date is Tuesday 2026-11-17 09:00 New
York (14:00Z). The CPM pass places every task from the data date, side by side, so each value
below is worked by hand:

- a-0, 2.5 h, hard deadline Tuesday 11:00 (16:00Z): finishes Tuesday 11:30, half an hour past it,
  float -0.5.
- a-1, 2 h, hard deadline Monday 17:00 (22:00Z), already passed: finishes Tuesday 11:00, 18 calendar
  hours past it; its late finish is the deadline, 2 working hours before its finish: float -2.
- a-2, 16 h, hard deadline Wednesday 17:00: finishes on it, float 0.
- a-3, 4 h, no deadline: finishes Tuesday 13:00; its late finish is project a's finish, a-2's,
  Wednesday 17:00: float 12.
- a-4, 4 h, soft deadline Tuesday 17:00: finishes Tuesday 13:00, float 4.
- b-1, 24 h, soft deadline Wednesday 17:00: finishes Thursday 17:00, 24 calendar hours past it,
  8 working hours: float -8.
"""

from datetime import datetime, time, timezone
from zoneinfo import ZoneInfo

from cranepm.domain.model import (
    Availability, Baseline, BaselineDates, Category, Deadline, DeadlineKind, Project, Resource, ResourceKind,
    State, Status, Task, TimeRange, Usage,
)
from cranepm.engine.critical_path import CpmScheduler
from cranepm.engine.health import BudgetUse, health
from registries import TASK_TYPES

NY = ZoneInfo("America/New_York")
WEEKDAYS = tuple((TimeRange(time(9), time(17)),) if d < 5 else () for d in range(7))
DATA_DATE = datetime(2026, 11, 17, 14, tzinfo=timezone.utc)
BUDGET = Resource("claude", "Claude usage", ResourceKind.BUDGET, "dollars", 10)


def utc(text: str) -> datetime:
    return datetime.fromisoformat(text).replace(tzinfo=timezone.utc)


def task(ident: str, hours: float, deadline: str | None = None, kind: DeadlineKind = DeadlineKind.HARD,
         **fields: object) -> Task:
    return Task(ident, ident.split("-")[0], ident, "Why.", "Done.", "code", fields.pop("status", Status.NOT_STARTED),  # type: ignore[arg-type]
                "human", hours=hours, deadline=None if deadline is None else Deadline(utc(deadline), kind), **fields)  # type: ignore[arg-type]


TASKS = (
    task("a-0", 2.5, "2026-11-17T16:00"),
    task("a-1", 2, "2026-11-16T22:00", usage=(Usage("claude", 6),)),
    task("a-2", 16, "2026-11-18T22:00"),
    task("a-3", 4, usage=(Usage("claude", 3),)),
    task("a-4", 4, "2026-11-17T22:00", DeadlineKind.SOFT),
    task("a-5", 1, status=Status.CANCELLED, usage=(Usage("claude", 5),)),
    task("b-1", 24, "2026-11-18T22:00", DeadlineKind.SOFT),
)


def state(*tasks: Task, threshold: float = 8, budgets: tuple[Resource, ...] = (BUDGET,)) -> State:
    return State((Project("a", "A", "Goal.", "research"), Project("b", "B", "Goal.", "service")), tasks,
                 (Resource("human", "Alex", ResourceKind.RENEWABLE, "hours", 1), *budgets),
                 (Availability("human", "America/New_York", WEEKDAYS),),
                 categories=(Category("research"), Category("service")), task_types=TASK_TYPES,
                 at_risk_float_hours=threshold)


def checked(s: State, baseline: Baseline | None = None):  # type: ignore[no-untyped-def]
    return health(s, CpmScheduler().schedule(s, DATA_DATE, {"America/New_York": NY}), baseline)


def test_late_and_will_miss_hard_apart_from_soft_each_most_hours_past_first() -> None:
    found = checked(state(*TASKS))
    assert found.late == ("a-1",)
    assert found.will_miss_hard == ("a-1", "a-0")
    assert found.will_miss_soft == ("b-1",)
    assert [found.schedule.tasks[i].lateness_hours for i in ("a-1", "a-0", "b-1")] == [18, 0.5, 24]


def test_late_tasks_come_earliest_deadline_first() -> None:
    early = task("a-8", 1, "2026-11-16T15:00")
    assert checked(state(*TASKS, early)).late == ("a-8", "a-1")


def test_critical_is_every_open_task_with_no_float_least_float_first() -> None:
    assert checked(state(*TASKS)).critical == ("b-1", "a-1", "a-0", "a-2")


def test_at_risk_is_every_other_open_task_with_float_below_the_threshold_least_float_first() -> None:
    assert checked(state(*TASKS)).at_risk == ("a-4",)
    # At 13 working hours a-3's float of 12 is below it too, after a-4's 4.
    assert checked(state(*TASKS, threshold=13)).at_risk == ("a-4", "a-3")


def test_the_at_risk_threshold_comes_from_the_state_and_bounds_only_the_tasks_with_float() -> None:
    # At 4 working hours, a-4's float of 4 is not below it; the critical tasks stay critical.
    found = checked(state(*TASKS, threshold=4))
    assert (found.at_risk, found.critical) == ((), ("b-1", "a-1", "a-0", "a-2"))
    assert checked(state(*TASKS, threshold=0)).critical == ("b-1", "a-1", "a-0", "a-2")


def test_plant_a_done_task_with_no_float_is_never_at_risk_late_or_missing() -> None:
    done = task("a-6", 2, "2026-11-16T22:00", status=Status.DONE, actual_start=utc("2026-11-16T14:00"),
                actual_finish=utc("2026-11-17T14:00"))
    found = checked(state(*TASKS, done))
    assert "a-6" not in (*found.late, *found.will_miss_hard, *found.critical, *found.at_risk)


def test_slipped_compares_against_the_baseline_given_and_is_none_without_one() -> None:
    # a-2 finished an hour earlier in the baseline, a-4 28 hours earlier; b-1 later than now; a-3 as now.
    baseline = Baseline("b7plan00", "plan", DATA_DATE, DATA_DATE, None, False, {
        "a-2": BaselineDates(DATA_DATE, utc("2026-11-18T21:00")),
        "b-1": BaselineDates(DATA_DATE, utc("2026-11-20T22:00")),
        "a-3": BaselineDates(DATA_DATE, utc("2026-11-17T18:00")),
        "a-4": BaselineDates(DATA_DATE, utc("2026-11-16T14:00"))})
    assert checked(state(*TASKS), baseline).slipped == ("a-4", "a-2")
    assert checked(state(*TASKS)).slipped is None


def test_a_budgets_use_is_every_task_but_the_cancelled_ones_against_its_capacity() -> None:
    assert checked(state(*TASKS)).budgets == (BudgetUse("claude", 9, 10),)
    assert not checked(state(*TASKS)).budgets[0].over
    assert checked(state(*TASKS[:-2], task("a-7", 1, usage=(Usage("claude", 2),)))).budgets[0].over


def test_no_budget_resource_gives_no_budget_findings() -> None:
    plain = [t if not t.usage else Task(**{**t.__dict__, "usage": ()}) for t in TASKS]
    assert checked(state(*plain, budgets=())).budgets == ()


def test_the_weeks_are_the_schedules_weekly_hours() -> None:
    found = checked(state(*TASKS))
    assert found.weeks == found.schedule.weekly and len(found.weeks) == 1
