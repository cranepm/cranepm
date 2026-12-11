"""Time on task (cranepm/engine/time_on_task.py): a task's records grouped into work sessions at its owner's gap
threshold, and its effort, elapsed and working time, each against values worked out by hand on New York's
09:00 to 17:00 weekdays, the US federal holidays off (14:00 to 22:00 UTC in November and December).

Each case has its control: a gap equal to the threshold keeps one session and a minute more splits it; a lone
record is a session of no length; work recorded outside the working hours adds effort and no working time; a span
across a weekend and a holiday counts only the working days; a record off the slot grid is counted to the second,
not to the slot; a task no landing records counts its close and shows no landing."""

from datetime import timedelta

from cranepm.domain.model import Status
from cranepm.engine.slots import IntersectionSlots, ResourceSlots
from cranepm.engine.time_on_task import Session, landing, of_task, sessions, time_on_task, working_hours_between
from state_builder import EVERY_DAY, NY, availability, task, utc

WEEKDAYS_NY = ResourceSlots(availability(), NY)  # 09:00 to 17:00 New York, weekdays, US federal holidays off


def test_a_gap_equal_to_the_threshold_keeps_one_session_and_a_longer_one_splits_it() -> None:
    joined = [utc("2026-11-25T14:00"), utc("2026-11-25T16:00")]
    assert sessions(joined, 2) == (Session(*joined),)
    split = [utc("2026-11-25T14:00"), utc("2026-11-25T16:01")]
    assert sessions(split, 2) == (Session(split[0], split[0]), Session(split[1], split[1]))
    assert sessions(split, 2.25) == (Session(*split),)  # the threshold is the resource's: a longer one joins them


def test_sessions_take_the_records_in_time_order_each_instant_once() -> None:
    late, early, middle = utc("2026-11-25T20:00"), utc("2026-11-25T14:00"), utc("2026-11-25T15:00")
    assert sessions([late, early, middle, early], 2) == (Session(early, middle), Session(late, late))
    assert sessions([], 2) == ()


def test_a_human_task_across_a_holiday_and_a_weekend_matches_the_hand_worked_values() -> None:
    """Wed 25 November 09:00 EST to Mon 30 November 10:30 EST, Thanksgiving on Thursday 26th, gap 2 h.

    Sessions: 14:00-17:00 (the 2 h gap to 17:00 joins), 19:15-20:00, a lone 02:00 on the 27th (Thanksgiving
    evening, outside the hours), 14:30-15:30 on the 30th: 3 + 0.75 + 0 + 1 = 4.75 h of effort. Elapsed: 5 days and
    1.5 h, 121.5 h. Working: Wednesday's 8 h, Thursday none, Friday 8 h, the weekend none, Monday 14:00-15:30,
    1.5 h: 17.5 h."""
    records = [utc(t) for t in ("2026-11-25T14:00", "2026-11-25T15:00", "2026-11-25T17:00", "2026-11-25T19:15",
                                "2026-11-25T20:00", "2026-11-27T02:00", "2026-11-30T14:30", "2026-11-30T15:30")]
    found = time_on_task(records, 2, WEEKDAYS_NY)
    assert found is not None
    assert [(s.start, s.end) for s in found.sessions] == [
        (utc("2026-11-25T14:00"), utc("2026-11-25T17:00")), (utc("2026-11-25T19:15"), utc("2026-11-25T20:00")),
        (utc("2026-11-27T02:00"), utc("2026-11-27T02:00")), (utc("2026-11-30T14:30"), utc("2026-11-30T15:30"))]
    assert (found.effort_hours, found.elapsed_hours, found.working_hours) == (4.75, 121.5, 17.5)
    every_day = ResourceSlots(availability(weekly=EVERY_DAY, holidays=None), NY)  # the control: no day off
    assert time_on_task(records, 2, every_day).working_hours == 8 * 5 + 1.5  # type: ignore[union-attr]


def test_effort_recorded_outside_the_working_hours_adds_no_working_time() -> None:
    evening = [utc("2026-11-25T23:00"), utc("2026-11-26T01:00")]  # Wednesday 18:00 to 20:00 EST
    found = time_on_task(evening, 2, WEEKDAYS_NY)
    assert found is not None and (found.effort_hours, found.elapsed_hours, found.working_hours) == (2, 2, 0)


def test_working_time_is_counted_to_the_second_off_the_slot_grid() -> None:
    start, end = utc("2026-11-25T14:07"), utc("2026-11-25T14:52")
    assert working_hours_between(WEEKDAYS_NY, start, end) == 0.75
    assert working_hours_between(WEEKDAYS_NY, utc("2026-11-25T21:50"), utc("2026-11-25T22:20")) == timedelta(minutes=10) / timedelta(hours=1)
    assert working_hours_between(WEEKDAYS_NY, start, start) == 0


def test_attended_work_counts_the_calendar_both_resources_share() -> None:
    agents = ResourceSlots(availability("agents", weekly=EVERY_DAY, holidays=None), NY)
    friday_to_monday = [utc("2026-12-04T14:00"), utc("2026-12-07T14:45")]
    assert time_on_task(friday_to_monday, 100, agents).working_hours == 8 * 3 + 0.75  # type: ignore[union-attr]
    shared = IntersectionSlots([agents, WEEKDAYS_NY])
    assert time_on_task(friday_to_monday, 100, shared).working_hours == 8.75  # type: ignore[union-attr]


def test_no_record_gives_no_time_on_task() -> None:
    assert time_on_task([], 2, WEEKDAYS_NY) is None


def test_a_landed_task_s_effort_omits_its_landing_and_its_close_and_its_landing_stands_apart() -> None:
    """A task started 14:00 UTC Wed 25 November, its work committed at 14:30 and 15:00, landed at 15:15, which closes
    it: effort, elapsed and working time 14:00-15:00, 1 h each; its landing 15:00-15:15, 0.25 h. The control: the
    same records with no landing count the close, 14:00-15:15, 1.25 h, and show no landing."""
    work, landed = [utc("2026-11-25T14:30"), utc("2026-11-25T15:00")], utc("2026-11-25T15:15")
    done = task("p-t", 2, owner="agents", status=Status.DONE, actual_start=utc("2026-11-25T14:00"), actual_finish=landed)
    found = of_task(done, work, 2, WEEKDAYS_NY, [landed])
    assert found is not None
    assert (found.effort_hours, found.elapsed_hours, found.working_hours, found.landing_hours) == (1, 1, 1, 0.25)
    unlanded = of_task(done, work, 2, WEEKDAYS_NY)
    assert unlanded is not None and (unlanded.effort_hours, unlanded.landing_hours) == (1.25, None)


def test_each_landing_counts_back_to_the_last_work_commit_before_it() -> None:
    """Work at 14:00 and 14:30, landed at 14:45; reopened, work at 16:00, landed again at 16:30: 0.25 + 0.5 h. A
    landing no work commit precedes measures nothing, and with none measured the landing is None."""
    work = [utc("2026-11-25T14:30"), utc("2026-11-25T14:00"), utc("2026-11-25T16:00")]
    assert landing(work, [utc("2026-11-25T16:30"), utc("2026-11-25T14:45")]) == 0.75
    assert landing(work, [utc("2026-11-25T13:00"), utc("2026-11-25T14:45")]) == 0.25
    assert landing(work, [utc("2026-11-25T13:00")]) is None
    assert landing([], [utc("2026-11-25T14:45")]) is None
    assert landing(work, []) is None
