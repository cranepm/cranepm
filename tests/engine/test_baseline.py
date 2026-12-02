"""Comparing a schedule with a saved baseline: a task has slipped when
its finish is later than in the baseline; one on time, or earlier, or not in the baseline, has not."""

from datetime import datetime, timedelta, timezone

from cranepm.domain.model import Baseline, BaselineDates, Status
from cranepm.engine.baseline import compare, freeze
from cranepm.engine.schedule import Schedule, TaskSchedule

MONDAY = datetime(2026, 11, 16, 14, tzinfo=timezone.utc)


def at(hour: int) -> datetime:
    return MONDAY.replace(hour=hour)


def row(ident: str, finish: datetime | None) -> TaskSchedule:
    return TaskSchedule(ident, Status.NOT_STARTED, MONDAY, finish, None, None, False, False, False, 0, 1)


def schedule(**finishes: datetime | None) -> Schedule:
    return Schedule(MONDAY, {i: row(i, f) for i, f in finishes.items()}, {}, (MONDAY, MONDAY))


def test_a_frozen_schedule_compared_with_itself_has_nothing_slipped() -> None:
    s = schedule(a=at(15), b=at(16), c=None)
    base = freeze(s, "k7qdm3vx", "plan", MONDAY, "abc", False)
    assert (base.id, base.name, base.data_date, base.tasks["b"]) == ("k7qdm3vx", "plan", MONDAY, BaselineDates(MONDAY, at(16)))
    assert (base.data_home_commit, base.inputs_changed_since_commit) == ("abc", False)
    assert freeze(s, "k7qdm3vx", "plan", MONDAY, None, True).inputs_changed_since_commit is True
    compared = compare(s, base)
    assert [t.slipped for t in compared.tasks.values()] == [False, False, False]
    assert compared.tasks["b"].baseline_finish == at(16)


def test_later_slips_on_time_and_earlier_do_not_and_a_task_new_since_has_no_baseline_finish() -> None:
    base = Baseline("k7qdm3vx", "plan", MONDAY, MONDAY, None, False,
                    {"late": BaselineDates(MONDAY, at(15)), "same": BaselineDates(MONDAY, at(16)),
                     "early": BaselineDates(MONDAY, at(18)), "gone": BaselineDates(MONDAY, None)})
    compared = compare(schedule(late=at(17), same=at(16), early=at(17), gone=at(17), new=at(17)), base)
    assert {i: (t.slipped, t.baseline_finish) for i, t in compared.tasks.items()} == {
        "late": (True, at(15)), "same": (False, at(16)), "early": (False, at(18)), "gone": (False, None),
        "new": (False, None)}


def test_plant_a_baseline_one_slot_earlier_makes_the_on_time_task_slip() -> None:
    base = Baseline("k7qdm3vx", "plan", MONDAY, MONDAY, None, False, {"same": BaselineDates(MONDAY, at(16) - timedelta(minutes=15))})
    assert compare(schedule(same=at(16)), base).tasks["same"].slipped
