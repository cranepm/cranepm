"""Acceptance cases for inherited float and delegation, each with a planted variant that must
fail, run against the PyJobShop scheduler (`tests/acceptance/test_scheduler_section10.py` holds
the rest).

Cases carried elsewhere:
- a task spanning a weekend, a task crossing a holiday, a fixed block inside a task:
  tests/engine/test_slots.py (each with its rule disabled as the plant);
- a deadline on a non-working day: tests/engine/test_critical_path.py (weekends worked as the plant);
- an attended agent task scheduled only in the user's availability: tests/engine/test_critical_path.py.
"""

from datetime import datetime, time, timezone
from zoneinfo import ZoneInfo

from cranepm.domain.model import (
    Availability, Deadline, DeadlineKind, Dependency, Project, Resource, ResourceKind, State, Status, Task, TimeRange,
)
from cranepm.engine.pyjobshop_scheduler import PyJobShopScheduler
from cranepm.engine.schedule import Schedule
from registries import CATEGORIES, TASK_TYPES

NY = "America/New_York"
ZONES = {NY: ZoneInfo(NY)}
RESOURCES = (Resource("human", "Alex", ResourceKind.RENEWABLE, "hours", 1),
             Resource("agents", "Agents", ResourceKind.RENEWABLE, "hours", 5))
NINE_TO_FIVE = tuple((TimeRange(time(9), time(17)),) if d < 5 else () for d in range(7))
AROUND_THE_CLOCK = tuple((TimeRange(time(0), time(23, 45)),) for _ in range(7))


def utc(text: str) -> datetime:
    return datetime.fromisoformat(text).replace(tzinfo=timezone.utc)


def task(slug: str, owner: str = "human", hours: float = 8, deps: tuple[tuple[str, float], ...] = (),
         deadline: Deadline | None = None) -> Task:
    return Task(slug, "a", slug, "Why.", "Done.", "code", Status.NOT_STARTED, owner, hours=hours,
                deadline=deadline, dependencies=tuple(Dependency(p, lag) for p, lag in deps))


def schedule(*tasks: Task, agents_weekly=AROUND_THE_CLOCK, data_date: str = "2026-11-16T14:00") -> Schedule:  # type: ignore[no-untyped-def]
    state = State((Project("a", "A", "Goal.", "research"),), tasks, RESOURCES,
                  (Availability("human", NY, NINE_TO_FIVE), Availability("agents", NY, agents_weekly)),
                  categories=CATEGORIES, task_types=TASK_TYPES)
    return PyJobShopScheduler().schedule(state, utc(data_date), ZONES)


# ----- inherited float -----

GATE = Deadline(utc("2026-11-17T22:00"), DeadlineKind.HARD)


def _inherited(deadline: Deadline | None) -> Schedule:
    return schedule(task("a-1"), task("a-2", hours=0, deps=(("a-1", 0),), deadline=deadline),
                    task("a-3", hours=24, owner="agents"), agents_weekly=NINE_TO_FIVE)


def test_inherited_float_a_deadline_free_task_takes_the_float_of_the_milestone_it_feeds() -> None:
    a1 = _inherited(GATE).tasks["a-1"]
    assert (a1.total_float_hours, a1.late_finish) == (8, utc("2026-11-17T22:00"))


def test_inherited_float_plant_without_the_milestones_deadline_the_float_differs() -> None:
    assert _inherited(None).tasks["a-1"].total_float_hours != 8


# ----- delegation -----

def _delegated(agent_owner: str = "agents", reviewer: str = "human", agents_weekly=AROUND_THE_CLOCK) -> Schedule:  # type: ignore[no-untyped-def]
    return schedule(task("a-1", owner=agent_owner, hours=10),
                    task("a-2", owner=reviewer, hours=1, deps=(("a-1", 0),)),
                    agents_weekly=agents_weekly, data_date="2026-11-16T21:00")


def test_delegation_an_agent_task_finishes_overnight() -> None:
    # 16:00 New York Monday plus 10 h on agents' time, past the 15 minutes off at New York midnight.
    assert _delegated().tasks["a-1"].finish == utc("2026-11-17T07:15")


def test_delegation_plant_on_the_humans_hours_the_agent_task_does_not_finish_overnight() -> None:
    assert _delegated(agents_weekly=NINE_TO_FIVE).tasks["a-1"].finish != utc("2026-11-17T07:15")


def test_delegation_the_review_lands_in_the_humans_next_available_window() -> None:
    review = _delegated().tasks["a-2"]
    assert (review.start, review.finish) == (utc("2026-11-17T14:00"), utc("2026-11-17T15:00"))


def test_delegation_plant_a_review_owned_by_agents_starts_overnight() -> None:
    assert _delegated(reviewer="agents").tasks["a-2"].start == utc("2026-11-17T07:15")
