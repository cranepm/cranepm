"""What-if: what moved between two schedules at one data
date: finish dates, tasks that newly will miss a deadline, and the human's weekly hours.

The user works 09:00 to 17:00 New York time on weekdays; the data date is Tuesday 2026-11-17 09:00 New
York. Worked by hand on the CPM pass: a-1 (10 h of research) runs Tuesday and Wednesday 09-11; b-1
(4 h of service, after a-1, hard deadline Wednesday 17:00) Wednesday 11-15. With a-1 at 20 h, a-1
runs to Thursday 13:00 and b-1 to Thursday 17:00, 24 hours past its deadline.
"""

from datetime import datetime, time, timezone
from zoneinfo import ZoneInfo

from cranepm.domain.model import (
    Availability, Category, Deadline, DeadlineKind, Dependency, Project, Resource, ResourceKind, State, Status, Task,
    TimeRange,
)
from cranepm.engine.critical_path import CpmScheduler
from cranepm.engine.whatif import FinishMoved, WeekMoved, WhatIf, what_if
from registries import TASK_TYPES

NY = ZoneInfo("America/New_York")
WEEKDAYS = tuple((TimeRange(time(9), time(17)),) if d < 5 else () for d in range(7))
DATA_DATE = datetime(2026, 11, 17, 14, tzinfo=timezone.utc)


def utc(text: str) -> datetime:
    return datetime.fromisoformat(text).replace(tzinfo=timezone.utc)


def task(ident: str, hours: float, after: str | None = None, deadline: str | None = None, owner: str = "human") -> Task:
    return Task(ident, ident.split("-")[0], ident, "Why.", "Done.", "code", Status.NOT_STARTED, owner, hours=hours,
                dependencies=() if after is None else (Dependency(after),),
                deadline=None if deadline is None else Deadline(utc(deadline), DeadlineKind.HARD))


def state(*tasks: Task) -> State:
    return State((Project("a", "A", "Goal.", "research"), Project("b", "B", "Goal.", "service")), tasks,
                 (Resource("human", "Alex", ResourceKind.RENEWABLE, "hours", 1),
                  Resource("agents", "Agents", ResourceKind.RENEWABLE, "sessions", 5)),
                 (Availability("human", "America/New_York", WEEKDAYS), Availability("agents", "America/New_York", WEEKDAYS)),
                 categories=(Category("research"), Category("service")), task_types=TASK_TYPES)


def tried(before: State, after: State) -> WhatIf:
    schedule = CpmScheduler().schedule
    return what_if(before, schedule(before, DATA_DATE, {"America/New_York": NY}),
                   after, schedule(after, DATA_DATE, {"America/New_York": NY}))


BEFORE = state(task("a-1", 10), task("b-1", 4, "a-1", "2026-11-18T22:00"))
LONGER = state(task("a-1", 20), task("b-1", 4, "a-1", "2026-11-18T22:00"))


def test_finish_dates_that_moved_each_before_and_after() -> None:
    assert tried(BEFORE, LONGER).finishes == (
        FinishMoved("a-1", utc("2026-11-18T16:00"), utc("2026-11-19T18:00")),
        FinishMoved("b-1", utc("2026-11-18T20:00"), utc("2026-11-19T22:00")))


def test_a_task_that_newly_will_miss_its_deadline() -> None:
    found = tried(BEFORE, LONGER)
    assert found.newly_will_miss == ("b-1",) and found.after.tasks["b-1"].lateness_hours == 24


def test_tasks_newly_missing_come_most_hours_past_first() -> None:
    # a-0, 1 h with a hard deadline Tuesday 09:30, finishes at 10:00 once it is 1 h: half an hour past.
    soon = task("a-0", 0.25, deadline="2026-11-17T14:30")
    later = task("a-0", 1, deadline="2026-11-17T14:30")
    assert tried(state(*BEFORE.tasks, soon), state(*LONGER.tasks, later)).newly_will_miss == ("b-1", "a-0")


def test_plant_a_task_already_missing_its_deadline_is_not_newly_missing() -> None:
    assert tried(LONGER, state(task("a-1", 24), task("b-1", 4, "a-1", "2026-11-18T22:00"))).newly_will_miss == ()
    # a-0 misses Tuesday 09:30 by half an hour at 1 h, and by an hour and a half at 2 h: missing already.
    assert tried(state(task("a-0", 1, deadline="2026-11-17T14:30")),
                 state(task("a-0", 2, deadline="2026-11-17T14:30"))).newly_will_miss == ()


def test_finish_dates_come_in_natural_id_order() -> None:
    before = state(task("a-2", 1), task("a-10", 1))
    after = state(task("a-2", 2), task("a-10", 2))
    assert [f.task for f in tried(before, after).finishes] == ["a-2", "a-10"]


def test_the_weekly_hours_that_moved_by_category_and_free() -> None:
    # Before: 10 h research, 4 h service, 18 of Tuesday to Friday's 32 h free; after: 20 h research, 8 h free.
    assert tried(BEFORE, LONGER).weeks == (WeekMoved(utc("2026-11-16T05:00"), {"research": (10, 20)}, (18, 8)),)


def test_an_added_task_is_listed_with_its_finish_and_nothing_else_moved() -> None:
    added = state(*BEFORE.tasks, task("a-2", 0))
    found = tried(BEFORE, added)
    assert found.finishes == (FinishMoved("a-2", None, DATA_DATE),)
    assert found.newly_will_miss == () and found.weeks == ()


def test_nothing_changed_moves_nothing() -> None:
    found = tried(BEFORE, BEFORE)
    assert (found.finishes, found.newly_will_miss, found.weeks) == ((), (), ())


LONGEST = state(task("a-1", 40), task("b-1", 4, "a-1", "2026-11-18T22:00"))


def test_a_week_only_the_changed_schedule_reaches_has_no_free_hours_before() -> None:
    # a-1 at 40 h runs to Monday 23rd and pushes b-1's service out of the week of the 16th; the current
    # schedule ends in that week.
    assert tried(BEFORE, LONGEST).weeks == (
        WeekMoved(utc("2026-11-16T05:00"), {"research": (10, 32), "service": (4, 0)}, (18, 0)),
        WeekMoved(utc("2026-11-23T05:00"), {"research": (0, 8), "service": (0, 4)}, (None, 20)))


def test_a_week_only_the_current_schedule_reaches_has_no_free_hours_after() -> None:
    assert tried(LONGEST, BEFORE).weeks[-1] == WeekMoved(utc("2026-11-23T05:00"), {"research": (8, 0), "service": (4, 0)},
                                                         (20, None))


def test_a_week_only_agents_work_in_is_listed_with_the_humans_free_hours() -> None:
    # 40 h of agent work, not attended, runs to Monday 23rd: no hours of the user's in that week, all 32 free.
    found = tried(BEFORE, state(*BEFORE.tasks, task("a-3", 40, owner="agents")))
    assert found.weeks == (WeekMoved(utc("2026-11-23T05:00"), {}, (None, 32)),)


def test_hours_moved_between_categories_show_though_the_free_hours_hold() -> None:
    # 6 h of research and 8 of service in place of 10 and 4: 14 h placed either way, 18 free.
    swapped = state(task("a-1", 6), task("b-1", 8, "a-1", "2026-11-18T22:00"))
    assert tried(BEFORE, swapped).weeks == (WeekMoved(utc("2026-11-16T05:00"), {"research": (10, 6), "service": (4, 8)},
                                                      (18, 18)),)
