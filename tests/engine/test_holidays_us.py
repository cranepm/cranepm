"""US federal holidays, against a hand-entered list of observed dates."""

from collections.abc import Iterator
from datetime import date

import pytest

from cranepm.engine.holidays_us import _last_weekday, is_federal_holiday, observed_holidays


@pytest.fixture(autouse=True)
def fresh_holiday_cache() -> Iterator[None]:
    """Compute the holidays inside each test: a cache filled earlier in the run would hide a broken rule."""
    observed_holidays.cache_clear()
    yield
    observed_holidays.cache_clear()

OBSERVED_2026 = {
    date(2026, 1, 1), date(2026, 1, 19), date(2026, 2, 16), date(2026, 5, 25), date(2026, 6, 19),
    date(2026, 7, 3), date(2026, 9, 7), date(2026, 10, 12), date(2026, 11, 11), date(2026, 11, 26),
    date(2026, 12, 25),
}
OBSERVED_2027 = {
    date(2027, 1, 1), date(2027, 1, 18), date(2027, 2, 15), date(2027, 5, 31), date(2027, 6, 18),
    date(2027, 7, 5), date(2027, 9, 6), date(2027, 10, 11), date(2027, 11, 11), date(2027, 11, 25),
    date(2027, 12, 24), date(2027, 12, 31),  # 31 December is New Year's Day 2028, a Saturday, observed
}


def test_observed_holidays_2026() -> None:
    assert observed_holidays(2026) == OBSERVED_2026


def test_observed_holidays_2027() -> None:
    assert observed_holidays(2027) == OBSERVED_2027


def test_saturday_holiday_is_not_itself_a_day_off() -> None:
    assert not is_federal_holiday(date(2026, 7, 4))
    assert is_federal_holiday(date(2026, 7, 3))


def test_last_weekday_of_a_month_for_any_month_and_weekday() -> None:
    # Memorial Day uses only May and Monday; the rule itself holds for every month and weekday.
    assert _last_weekday(2026, 12, 0) == date(2026, 12, 28)  # December rolls into the next year
    assert _last_weekday(2026, 5, 4) == date(2026, 5, 29)  # May 2026 ends on a Sunday
    assert _last_weekday(2026, 11, 4) == date(2026, 11, 27)  # November 2026 ends on a Monday
