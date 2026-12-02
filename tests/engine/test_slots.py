"""Working slots and the availability acceptance cases.

Each case is also run against a variant with its rule disabled (weekends worked,
holidays ignored, fixed blocks dropped, a fixed UTC offset instead of the zone);
the variant must give a different answer, which shows the test can fail.
"""

from datetime import date, datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo

import pytest

from cranepm.domain.model import Availability, AvailabilityException, FixedBlock, TimeRange
from cranepm.engine.slots import (
    NoAvailabilityError,
    ResourceSlots,
    IntersectionSlots,
    instant_of,
    slot_ceil,
    slot_floor,
)
from engine_builders import EVERY_DAY, NY, availability, utc


def finish_of(slots: ResourceSlots, start: datetime, hours: float) -> datetime:
    return instant_of(slots.advance(slot_ceil(start), int(hours * 4)))


def human(**kwargs: object) -> ResourceSlots:
    return ResourceSlots(availability(**kwargs), NY)  # type: ignore[arg-type]


def test_slot_arithmetic_round_trips() -> None:
    t = utc("2026-11-16T14:00")
    assert instant_of(slot_floor(t)) == t
    assert slot_ceil(t + timedelta(minutes=1)) == slot_floor(t) + 1
    assert slot_floor(t + timedelta(minutes=14)) == slot_floor(t)


def test_fixture_week_is_nine_to_five_new_york() -> None:
    day = human().utc_day(date(2026, 11, 16))
    assert (instant_of(day[0]), instant_of(day[-1] + 1)) == (utc("2026-11-16T14:00"), utc("2026-11-16T22:00"))
    assert len(day) == 32


def test_task_spanning_a_weekend() -> None:
    start, expected = utc("2026-11-20T14:00"), utc("2026-11-23T18:00")
    assert finish_of(human(), start, 12) == expected
    assert finish_of(human(weekly=EVERY_DAY), start, 12) != expected


def test_task_crossing_a_holiday() -> None:
    start, expected = utc("2026-11-25T14:00"), utc("2026-11-27T18:00")  # Thanksgiving, 26 November
    assert finish_of(human(), start, 12) == expected
    assert finish_of(human(holidays=None), start, 12) != expected


def test_fixed_block_inside_a_task() -> None:
    lunch = FixedBlock("Lunch with the group", utc("2026-11-16T17:00"), utc("2026-11-16T18:00"))
    start, expected = utc("2026-11-16T14:00"), utc("2026-11-17T15:00")
    assert finish_of(human(fixed_blocks=(lunch,)), start, 8) == expected
    assert finish_of(human(), start, 8) != expected


def test_weekly_recurring_block_keeps_local_time_across_dst() -> None:
    # 10:00 New York every Wednesday; first occurrence in daylight time (14:00Z).
    meeting = FixedBlock("Group meeting", utc("2026-10-28T14:00"), utc("2026-10-28T15:00"), rrule="FREQ=WEEKLY;BYDAY=WE")
    slots = human(fixed_blocks=(meeting,))
    assert not slots.is_working(slot_floor(utc("2026-11-04T15:00")))  # 10:00 EST is 15:00Z
    assert slots.is_working(slot_floor(utc("2026-11-04T14:00")))
    start, expected = utc("2026-11-18T14:00"), utc("2026-11-19T15:00")
    assert finish_of(slots, start, 8) == expected
    assert finish_of(human(), start, 8) != expected


def test_recurrence_ends_at_until() -> None:
    meeting = FixedBlock("Group meeting", utc("2026-11-04T15:00"), utc("2026-11-04T16:00"),
                         rrule="FREQ=WEEKLY;BYDAY=WE;UNTIL=20261111T235959Z")
    slots = human(fixed_blocks=(meeting,))
    assert not slots.is_working(slot_floor(utc("2026-11-11T15:00")))
    assert slots.is_working(slot_floor(utc("2026-11-18T15:00")))


def test_dst_transition_week() -> None:
    friday, monday = date(2026, 10, 30), date(2026, 11, 2)  # daylight time ends Sunday 1 November
    slots = human()
    assert instant_of(slots.utc_day(friday)[0]) == utc("2026-10-30T13:00")
    assert instant_of(slots.utc_day(monday)[0]) == utc("2026-11-02T14:00")
    fixed_offset = ResourceSlots(availability(), timezone(timedelta(hours=-5)))
    assert instant_of(fixed_offset.utc_day(friday)[0]) != utc("2026-10-30T13:00")


def test_exception_day_replaces_the_weekly_pattern() -> None:
    light = AvailabilityException(date(2026, 11, 17), (TimeRange(time(9), time(12)),))
    off = AvailabilityException(date(2026, 11, 18))
    a = Availability("human", "America/New_York", availability().weekly, exceptions=(light, off))
    slots = ResourceSlots(a, NY)
    assert len(slots.utc_day(date(2026, 11, 17))) == 12
    assert slots.utc_day(date(2026, 11, 18)) == ()


def test_navigation_is_consistent() -> None:
    slots = human()
    friday_end = slot_ceil(utc("2026-11-20T22:00"))
    assert instant_of(slots.first_at_or_after(friday_end)) == utc("2026-11-23T14:00")
    assert instant_of(slots.last_before(slot_ceil(utc("2026-11-23T14:00")))) == utc("2026-11-20T21:45")
    start = slot_ceil(utc("2026-11-20T14:00"))
    end = slots.advance(start, 48)
    assert slots.retreat(end, 48) == start
    assert slots.count(start, end) == 48
    assert slots.count(end, start) == -48


def test_intersection_is_where_both_work() -> None:
    early = Availability("agents", "America/New_York", tuple((TimeRange(time(6), time(12)),) if d < 5 else () for d in range(7)))
    both = IntersectionSlots([human(), ResourceSlots(early, NY)])
    day = both.utc_day(date(2026, 11, 16))
    assert (instant_of(day[0]), instant_of(day[-1] + 1)) == (utc("2026-11-16T14:00"), utc("2026-11-16T17:00"))


def test_no_availability_is_an_error_not_a_hang() -> None:
    never = ResourceSlots(availability(weekly=tuple(() for _ in range(7))), NY, search_days=30)
    with pytest.raises(NoAvailabilityError, match="human: no working time within 30 days"):
        never.first_at_or_after(slot_ceil(utc("2026-11-16T14:00")))


# ----- cases that pin each rule a mutant could break -----

def test_last_before_searches_from_the_slot_before_the_boundary() -> None:
    one_day = ResourceSlots(availability(), NY, search_days=1)
    tuesday_midnight = slot_ceil(utc("2026-11-17T00:00"))
    assert instant_of(one_day.last_before(tuesday_midnight)) == utc("2026-11-16T21:45")


def test_last_before_names_the_resource_and_horizon_when_nothing_is_found() -> None:
    never = ResourceSlots(availability(weekly=tuple(() for _ in range(7))), NY, search_days=30)
    with pytest.raises(NoAvailabilityError) as caught:
        never.last_before(slot_ceil(utc("2026-11-16T14:00")))
    assert str(caught.value) == "human: no working time within 30 days before 2026-11-16T14:00:00+00:00"


EVENINGS = tuple((TimeRange(time(18), time(22)),) for _ in range(7))


def test_count_across_utc_midnight_counts_each_slot_once() -> None:
    evenings = ResourceSlots(availability(weekly=EVENINGS), NY)
    start, end = slot_ceil(utc("2026-11-16T23:00")), slot_ceil(utc("2026-11-17T03:00"))
    assert evenings.count(start, end) == 16
    assert evenings.is_working(slot_floor(utc("2026-11-17T00:00")))


def test_a_zone_east_of_utc_works_its_local_morning_in_the_previous_utc_day() -> None:
    tokyo = ZoneInfo("Asia/Tokyo")
    early = Availability("human", "Asia/Tokyo", tuple((TimeRange(time(0), time(2)),) for _ in range(7)), holidays=None)
    day = ResourceSlots(early, tokyo).utc_day(date(2026, 11, 16))
    # Tokyo's 17 November 00:00 to 02:00 is 16 November 15:00 to 17:00Z.
    assert (instant_of(day[0]), instant_of(day[-1] + 1)) == (utc("2026-11-16T15:00"), utc("2026-11-16T17:00"))


def test_every_occurrence_of_a_recurring_block_is_removed() -> None:
    # Two stand-ups a day, 08:00 and 12:00 New York. The 08:00 one ends exactly when work starts.
    standups = FixedBlock("Stand-ups", utc("2026-11-16T13:00"), utc("2026-11-16T14:00"), rrule="FREQ=DAILY;BYHOUR=8,12")
    slots = human(fixed_blocks=(standups,))
    assert slots.is_working(slot_floor(utc("2026-11-17T14:00")))
    assert not slots.is_working(slot_floor(utc("2026-11-17T17:00")))
    assert slots.is_working(slot_floor(utc("2026-11-17T16:45")))


def test_intersection_names_both_resources_and_its_horizon() -> None:
    never = ResourceSlots(Availability("agents", "America/New_York", tuple(() for _ in range(7))), NY)
    both = IntersectionSlots([human(), never], search_days=1)
    with pytest.raises(NoAvailabilityError) as caught:
        both.first_at_or_after(slot_ceil(utc("2026-11-16T14:00")))
    assert str(caught.value) == "human and agents: no working time within 1 days after 2026-11-16T14:00:00+00:00"
