"""US federal holidays, the `us-federal` holiday list, the default of an availability.

Pure date arithmetic (5 U.S.C. 6103): eleven holidays, each on a fixed date or a
weekday of its month. A holiday falling on a Saturday is observed the Friday before,
one falling on a Sunday the Monday after. New Year's Day on a Saturday is therefore
observed on 31 December of the year before, so `observed_holidays(year)` can hold a
date of that year's 31 December for the next year's New Year's Day.
"""

from datetime import date, timedelta
from functools import cache

MONDAY, THURSDAY = 0, 3


def _nth_weekday(year: int, month: int, weekday: int, n: int) -> date:
    first = date(year, month, 1)
    return first + timedelta(days=(weekday - first.weekday()) % 7 + 7 * (n - 1))


def _last_weekday(year: int, month: int, weekday: int) -> date:
    following = date(year + (month == 12), month % 12 + 1, 1)
    last = following - timedelta(days=1)
    return last - timedelta(days=(last.weekday() - weekday) % 7)


def _observed(day: date) -> date:
    if day.weekday() == 5:
        return day - timedelta(days=1)
    if day.weekday() == 6:
        return day + timedelta(days=1)
    return day


def _actual_holidays(year: int) -> tuple[date, ...]:
    return (
        date(year, 1, 1),  # New Year's Day
        _nth_weekday(year, 1, MONDAY, 3),  # Birthday of Martin Luther King, Jr.
        _nth_weekday(year, 2, MONDAY, 3),  # Washington's Birthday
        _last_weekday(year, 5, MONDAY),  # Memorial Day
        date(year, 6, 19),  # Juneteenth National Independence Day
        date(year, 7, 4),  # Independence Day
        _nth_weekday(year, 9, MONDAY, 1),  # Labor Day
        _nth_weekday(year, 10, MONDAY, 2),  # Columbus Day
        date(year, 11, 11),  # Veterans Day
        _nth_weekday(year, 11, THURSDAY, 4),  # Thanksgiving Day
        date(year, 12, 25),  # Christmas Day
    )


@cache
def observed_holidays(year: int) -> frozenset[date]:
    """The observed federal holidays that fall within `year`."""
    candidates = [_observed(d) for y in (year, year + 1) for d in _actual_holidays(y)]
    return frozenset(d for d in candidates if d.year == year)


def is_federal_holiday(day: date) -> bool:
    """True when `day` is an observed US federal holiday."""
    return day in observed_holidays(day.year)
