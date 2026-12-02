"""Working time for the oracles, written apart from `cranepm.engine`.

A resource's working time is a sorted list of the UTC instants at which its working
15-minute slots begin: the weekly pattern read in the
resource's zone, a whole day off on an observed US federal holiday, an exception day
replacing the weekly pattern, and every slot that overlaps a fixed block removed.
Nothing here imports the engine; it reads the domain's input types only.
"""

from bisect import bisect_left, bisect_right
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone, tzinfo

from dateutil.rrule import rrulestr

from cranepm.domain.model import Availability

QUARTER = timedelta(minutes=15)
UTC = timezone.utc
_EPOCH = datetime(2000, 1, 1, tzinfo=UTC)


def grid_floor(t: datetime) -> datetime:
    return t - (t - _EPOCH) % QUARTER


def grid_ceil(t: datetime) -> datetime:
    rest = (t - _EPOCH) % QUARTER
    return t if not rest else t + (QUARTER - rest)


# ----- US federal holidays, observed (5 U.S.C. 6103), written for the oracle -----

def _weekday_in_month(year: int, month: int, weekday: int, which: int) -> date:
    """The `which`-th given weekday of a month; `which` -1 is the last."""
    if which > 0:
        d = date(year, month, 1)
        while d.weekday() != weekday:
            d += timedelta(days=1)
        return d + timedelta(weeks=which - 1)
    d = date(year + 1, 1, 1) - timedelta(days=1) if month == 12 else date(year, month + 1, 1) - timedelta(days=1)
    while d.weekday() != weekday:
        d -= timedelta(days=1)
    return d


def federal_days_off(year: int) -> set[date]:
    """Observed federal holidays falling in `year` (a Saturday holiday moves to Friday, a Sunday one to Monday)."""
    found: set[date] = set()
    for y in (year - 1, year, year + 1):
        fixed = [date(y, 1, 1), date(y, 6, 19), date(y, 7, 4), date(y, 11, 11), date(y, 12, 25)]
        floating = [
            _weekday_in_month(y, 1, 0, 3), _weekday_in_month(y, 2, 0, 3), _weekday_in_month(y, 5, 0, -1),
            _weekday_in_month(y, 9, 0, 1), _weekday_in_month(y, 10, 0, 2), _weekday_in_month(y, 11, 3, 4),
        ]
        for d in fixed + floating:
            observed = d - timedelta(days=1) if d.weekday() == 5 else d + timedelta(days=1) if d.weekday() == 6 else d
            if observed.year == year:
                found.add(observed)
    return found


# ----- working time -----

@dataclass
class WorkTime:
    """Working slot starts, sorted, over a window of days; queries outside the window fail loudly."""

    starts: list[datetime]
    lo: datetime
    hi: datetime

    def _guard(self, t: datetime) -> None:
        if not (self.lo <= t <= self.hi):
            raise AssertionError(f"oracle window {self.lo}..{self.hi} too small for {t}")

    def is_slot_start(self, t: datetime) -> bool:
        i = bisect_left(self.starts, t)
        return i < len(self.starts) and self.starts[i] == t

    def first_at_or_after(self, t: datetime) -> datetime:
        self._guard(t)
        i = bisect_left(self.starts, t)
        if i == len(self.starts):
            raise AssertionError(f"no working time after {t} in the oracle window")
        return self.starts[i]

    def advance(self, t: datetime, slots: int) -> datetime:
        """The end of the `slots`-th working slot beginning at or after `t`; `t` itself when `slots` is 0."""
        if slots == 0:
            return t
        self._guard(t)
        i = bisect_left(self.starts, t) + slots - 1
        if i >= len(self.starts):
            raise AssertionError(f"oracle window too small advancing {slots} slots from {t}")
        return self.starts[i] + QUARTER

    def retreat(self, t: datetime, slots: int) -> datetime:
        """The start of the `slots`-th working slot ending at or before `t`; `t` itself when `slots` is 0."""
        if slots == 0:
            return t
        self._guard(t)
        i = bisect_right(self.starts, t - QUARTER) - slots
        if i < 0:
            raise AssertionError(f"oracle window too small retreating {slots} slots from {t}")
        return self.starts[i]

    def last_end_at_or_before(self, t: datetime) -> datetime:
        return self.retreat(t, 1) + QUARTER

    def count(self, a: datetime, b: datetime) -> int:
        """Working slots beginning in [a, b), negated when b is before a."""
        if b < a:
            return -self.count(b, a)
        return bisect_left(self.starts, b) - bisect_left(self.starts, a)

    def intersect(self, other: "WorkTime") -> "WorkTime":
        common = sorted(set(self.starts) & set(other.starts))
        return WorkTime(common, max(self.lo, other.lo), min(self.hi, other.hi))


def build_worktime(availability: Availability, zone: tzinfo, lo: datetime, hi: datetime) -> WorkTime:
    """The working time of one availability over [lo, hi], with a day's margin either side."""
    first_day = (lo - timedelta(days=2)).date()
    last_day = (hi + timedelta(days=2)).date()
    exceptions = {e.day: e.ranges for e in availability.exceptions}
    holidays: set[date] = set()
    if availability.holidays == "us-federal":
        for y in range(first_day.year, last_day.year + 1):
            holidays |= federal_days_off(y)
    starts: set[datetime] = set()
    day = first_day
    while day <= last_day:
        if day in exceptions:
            ranges = exceptions[day]
        elif day in holidays:
            ranges = ()
        else:
            ranges = availability.weekly[day.weekday()]
        for r in ranges:
            begin = grid_ceil(datetime.combine(day, r.start, tzinfo=zone).astimezone(UTC))
            end = grid_floor(datetime.combine(day, r.end, tzinfo=zone).astimezone(UTC))
            t = begin
            while t < end:
                starts.add(t)
                t += QUARTER
        day += timedelta(days=1)
    window_lo = datetime.combine(first_day, datetime.min.time(), tzinfo=UTC) - timedelta(days=1)
    window_hi = datetime.combine(last_day, datetime.min.time(), tzinfo=UTC) + timedelta(days=2)
    for block in availability.fixed_blocks:
        length = block.end - block.start
        if block.rrule is None:
            occurrences = [block.start]
        else:
            rule = rrulestr(block.rrule, dtstart=block.start.astimezone(zone))
            occurrences = rule.between((window_lo - length).astimezone(zone), window_hi.astimezone(zone), inc=True)
        for occ in occurrences:
            b0, b1 = occ.astimezone(UTC), (occ + length).astimezone(UTC)
            starts = {s for s in starts if not (s < b1 and s + QUARTER > b0)}
    margin = timedelta(days=1)
    return WorkTime(sorted(starts), datetime.combine(first_day, datetime.min.time(), tzinfo=UTC) + margin,
                    datetime.combine(last_day, datetime.min.time(), tzinfo=UTC))
