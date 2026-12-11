"""The human's hours by calendar week: each week of the
schedule holds the human's hours in it by category, done in the data date's week and placed, and the
hours the human has left free.

The user works 09:00 to 17:00 New York time on weekdays, with the US federal holidays (Thanksgiving,
Thursday 2026-11-26, among them); the data date is Tuesday 2026-11-17 09:00 New York (14:00Z). The
CPM pass places each chain one task after another, so every expected value is worked by hand
below, never read from the code's own output.
"""

from dataclasses import replace
from datetime import datetime, timezone

from cranepm.domain.model import Availability, Category, Project, State, Status, Task
from cranepm.engine.critical_path import CpmScheduler
from cranepm.engine.schedule import Schedule
from registries import TASK_TYPES
from state_builder import AGENTS, HUMAN, NY, WEEKDAYS, ZONES, task, utc

DATA_DATE = datetime(2026, 11, 17, 14, tzinfo=timezone.utc)


def scheduled(*tasks: Task, share: float = 0.5) -> Schedule:
    projects = (Project("a", "A", "Goal.", "research"), Project("b", "B", "Goal.", "service"))
    resources = (replace(HUMAN, attended_share=share), AGENTS)
    state = State(projects, tasks, resources,
                  (Availability("human", NY.key, WEEKDAYS), Availability("agents", NY.key, WEEKDAYS)),
                  categories=(Category("research", weekly_target_hours=8), Category("service")), task_types=TASK_TYPES)
    return CpmScheduler().schedule(state, DATA_DATE, ZONES)


def weeks(schedule: Schedule) -> list[tuple[str, dict[str, float], float]]:
    return [(w.start.astimezone(NY).date().isoformat(), dict(w.categories), w.free_hours) for w in schedule.weekly]


def test_a_week_holds_the_hours_placed_in_it_by_category_and_the_humans_hours_left_free() -> None:
    # a-1, 10 h of research, runs Tuesday 09-17 and Wednesday 09-11; b-1, 4 h of service, Wednesday 11-15.
    # From the data date the user has Tuesday to Friday, 32 h; with 14 placed, 18 are free.
    assert weeks(scheduled(task("a-1", 10), task("b-1", 4, after="a-1"))) == [
        ("2026-11-16", {"research": 10, "service": 4}, 18)]


def test_work_crossing_into_the_next_week_counts_in_each_week_its_hours_fall_in() -> None:
    # a-1, 40 h: Tuesday to Friday is 32 h, Monday 23rd the last 8. The second week has Thanksgiving off:
    # 32 working hours, 8 placed, 24 free.
    assert weeks(scheduled(task("a-1", 40))) == [
        ("2026-11-16", {"research": 32}, 0), ("2026-11-23", {"research": 8}, 24)]


def test_hours_done_in_the_data_dates_week_count_in_it_and_never_against_the_hours_left_free() -> None:
    # a-2, 3 h done on Monday 09-12, counts toward research; the user's free hours run from the data date on.
    done = task("a-2", 3, status=Status.DONE, actual_start=utc("2026-11-16T14:00"), actual_finish=utc("2026-11-16T17:00"))
    assert weeks(scheduled(task("a-1", 10), done)) == [("2026-11-16", {"research": 13}, 22)]


def test_attended_agent_work_counts_the_humans_attended_share_and_takes_it_from_his_free_hours() -> None:
    # 8 h of attended agent work on Tuesday, where agents and the user both work, at a quarter share: 2 h of the user's.
    assert weeks(scheduled(task("a-1", 8, owner="agents", attended=True), share=0.25)) == [
        ("2026-11-16", {"research": 2}, 30)]


def test_plant_agent_work_not_attended_counts_no_hours_of_the_humans() -> None:
    assert weeks(scheduled(task("a-1", 8, owner="agents"))) == [("2026-11-16", {}, 32)]


def test_a_category_with_no_hours_in_a_week_is_absent_from_it() -> None:
    # b-1 waits for a-1's 40 h, so its 4 h of service land in the second week only.
    assert weeks(scheduled(task("a-1", 40), task("b-1", 4, after="a-1"))) == [
        ("2026-11-16", {"research": 32}, 0), ("2026-11-23", {"research": 8, "service": 4}, 20)]


def test_a_week_runs_monday_to_monday_in_the_humans_zone_across_a_change_of_clocks() -> None:
    # Clocks go back on Sunday 2026-11-01: the week from Thursday 29 October opens Monday 26th at 04:00Z
    # (EDT) and closes Monday 2 November at 05:00Z (EST). 24 h from Thursday 09:00 fill Thursday, Friday and
    # Monday 2nd.
    state_date = datetime(2026, 10, 29, 13, tzinfo=timezone.utc)
    projects = (Project("a", "A", "Goal.", "research"),)
    state = State(projects, (task("a-1", 24),), (HUMAN,),
                  (Availability("human", NY.key, WEEKDAYS),), categories=(Category("research"),),
                  task_types=TASK_TYPES)
    found = CpmScheduler().schedule(state, state_date, ZONES).weekly
    assert [(w.start, w.end, dict(w.categories)) for w in found] == [
        (utc("2026-10-26T04:00"), utc("2026-11-02T05:00"), {"research": 16}),
        (utc("2026-11-02T05:00"), utc("2026-11-09T05:00"), {"research": 8})]
