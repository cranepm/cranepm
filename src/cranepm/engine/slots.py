"""Working slots: when a resource can be scheduled, on the 15-minute grid.

Time is an index of 15-minute slots counted from the Unix epoch in UTC; slot `s`
covers the half-open interval [instant(s), instant(s + 1)). A *boundary* is a slot
index read as an instant between slots: a task that works slots 4 to 7 starts at
boundary 4 and finishes at boundary 8.

A resource's working slots are its weekly pattern, read in its local zone, minus
holidays, minus exception days (which replace the weekly pattern), minus fixed blocks,
one-off or recurring by iCalendar RRULE. The zone arrives as a `tzinfo` built outside
the engine; nothing here reads a file or the clock.
"""

from abc import ABC, abstractmethod
from collections.abc import Sequence
from datetime import date, datetime, timedelta, timezone, tzinfo
from bisect import bisect_left

from dateutil.rrule import rrule, rruleset, rrulestr

from cranepm.domain.model import Availability, FixedBlock, SLOTS_PER_HOUR
from cranepm.engine.holidays_us import is_federal_holiday

SLOT = timedelta(minutes=60 // SLOTS_PER_HOUR)
SLOTS_PER_DAY = 24 * SLOTS_PER_HOUR
EPOCH = datetime(1970, 1, 1, tzinfo=timezone.utc)
DEFAULT_SEARCH_DAYS = 5 * 366


class NoAvailabilityError(ValueError):
    """A search for working time ran past its horizon without finding any."""


def slot_floor(instant: datetime) -> int:
    """The slot containing `instant`."""
    return (instant - EPOCH) // SLOT


def slot_ceil(instant: datetime) -> int:
    """The first boundary at or after `instant`."""
    return -((EPOCH - instant) // SLOT)


def instant_of(boundary: int) -> datetime:
    """The UTC instant of a slot boundary."""
    return EPOCH + boundary * SLOT


def utc_day_of(slot: int) -> date:
    return instant_of(slot).date()


def _first_slot_of(day: date) -> int:
    return slot_floor(datetime(day.year, day.month, day.day, tzinfo=timezone.utc))


class WorkingSlots(ABC):
    """Navigation over a set of working slots, given the working slots of each UTC day."""

    def __init__(self, name: str, search_days: int = DEFAULT_SEARCH_DAYS) -> None:
        self.name = name
        self.search_days = search_days
        self._days: dict[date, tuple[int, ...]] = {}

    @abstractmethod
    def _compute_utc_day(self, day: date) -> tuple[int, ...]:
        """The sorted working slots inside UTC day `day`."""

    def utc_day(self, day: date) -> tuple[int, ...]:
        if day not in self._days:
            self._days[day] = self._compute_utc_day(day)
        return self._days[day]

    def is_working(self, slot: int) -> bool:
        day = self.utc_day(utc_day_of(slot))
        i = bisect_left(day, slot)
        return i < len(day) and day[i] == slot

    def first_at_or_after(self, boundary: int) -> int:
        """The first working slot at or after `boundary`."""
        day = utc_day_of(boundary)
        for _ in range(self.search_days):
            slots = self.utc_day(day)
            i = bisect_left(slots, boundary)
            if i < len(slots):
                return slots[i]
            day += timedelta(days=1)
        raise NoAvailabilityError(f"{self.name}: no working time within {self.search_days} days after {instant_of(boundary).isoformat()}")

    def last_before(self, boundary: int) -> int:
        """The last working slot that ends at or before `boundary`."""
        day = utc_day_of(boundary - 1)
        for _ in range(self.search_days):
            slots = self.utc_day(day)
            i = bisect_left(slots, boundary)
            if i > 0:
                return slots[i - 1]
            day -= timedelta(days=1)
        raise NoAvailabilityError(f"{self.name}: no working time within {self.search_days} days before {instant_of(boundary).isoformat()}")

    def advance(self, boundary: int, count: int) -> int:
        """The boundary after working `count` slots from `boundary`; `count` 0 keeps it as it is."""
        for _ in range(count):
            boundary = self.first_at_or_after(boundary) + 1
        return boundary

    def retreat(self, boundary: int, count: int) -> int:
        """The boundary `count` working slots before `boundary`; `count` 0 keeps it as it is."""
        for _ in range(count):
            boundary = self.last_before(boundary)
        return boundary

    def runs(self, start: int, end: int) -> list[tuple[int, int]]:
        """The maximal runs of working slots in [start, end), each as the boundaries it starts and ends at;
        a run across a UTC midnight is one run."""
        found: list[tuple[int, int]] = []
        day = utc_day_of(start)
        while _first_slot_of(day) < end:  # pragma: no mutate (equivalent at `<=`: a day starting at the end adds no slot inside it)
            for s in self.utc_day(day):
                if not start <= s < end:
                    continue
                if found and found[-1][1] == s:
                    found[-1] = (found[-1][0], s + 1)
                else:
                    found.append((s, s + 1))
            day += timedelta(days=1)
        return found

    def count(self, start: int, end: int) -> int:
        """Working slots in [start, end), negated when `end` is before `start`."""
        if end < start:
            return -self.count(end, start)
        total = 0
        day = utc_day_of(start)
        while _first_slot_of(day) < end:  # pragma: no mutate (equivalent: a day starting at `end` adds no slot, the filter below needs s < end)
            total += sum(1 for s in self.utc_day(day) if start <= s < end)
            day += timedelta(days=1)
        return total


class ResourceSlots(WorkingSlots):
    """The working slots of one resource's availability."""

    def __init__(self, availability: Availability, zone: tzinfo, search_days: int = DEFAULT_SEARCH_DAYS) -> None:
        super().__init__(availability.resource_id, search_days)
        self.availability = availability
        self.zone = zone
        self._exceptions = {e.day: e.ranges for e in availability.exceptions}
        self._blocks = [(b, _recurrence(b, zone)) for b in availability.fixed_blocks]
        self._local: dict[date, frozenset[int]] = {}

    def _local_day(self, day: date) -> frozenset[int]:
        if day in self._local:
            return self._local[day]
        if day in self._exceptions:
            ranges = self._exceptions[day]
        elif self.availability.holidays == "us-federal" and is_federal_holiday(day):
            ranges = ()
        else:
            ranges = self.availability.weekly[day.weekday()]
        slots: set[int] = set()
        for r in ranges:
            start = datetime.combine(day, r.start, tzinfo=self.zone)
            end = datetime.combine(day, r.end, tzinfo=self.zone)
            slots.update(range(slot_ceil(start), slot_floor(end)))
        if slots:
            slots -= self._blocked(min(slots), max(slots) + 1)  # pragma: no mutate (equivalent: a wider window blocks only slots that are not in `slots`)
        self._local[day] = frozenset(slots)
        return self._local[day]

    def occurrences(self, window_start: datetime, window_end: datetime) -> list[tuple[FixedBlock, datetime, datetime]]:
        """Each fixed block's occurrences that overlap [window_start, window_end), with their start and
        end in UTC; a recurring block keeps its wall-clock time in the resource's zone."""
        found: list[tuple[FixedBlock, datetime, datetime]] = []
        for block, rule in self._blocks:
            length = block.end - block.start
            if rule is None:
                starts: Sequence[datetime] = [block.start]
            else:
                local_from = (window_start - length).astimezone(self.zone)  # pragma: no mutate (equivalent: rrule compares aware instants, so the zone of the bound never decides)
                starts = rule.between(local_from, window_end.astimezone(self.zone), inc=True)  # pragma: no mutate (equivalent: `inc` and the zone of an aware bound never decide; an occurrence at either bound has no overlap and is skipped below)
            for occurrence in starts:
                occ_start, occ_end = occurrence.astimezone(timezone.utc), (occurrence + length).astimezone(timezone.utc)
                if occ_end <= window_start or occ_start >= window_end:
                    continue
                found.append((block, occ_start, occ_end))
        return found

    def _blocked(self, first: int, end: int) -> set[int]:
        """Slots in [first, end) that overlap a fixed block."""
        blocked: set[int] = set()
        for _, occ_start, occ_end in self.occurrences(instant_of(first), instant_of(end)):
            blocked.update(range(max(first, slot_floor(occ_start)), min(end, slot_ceil(occ_end))))
        return blocked

    def _compute_utc_day(self, day: date) -> tuple[int, ...]:
        first = _first_slot_of(day)
        last = first + SLOTS_PER_DAY
        slots: set[int] = set()
        # A local day can reach into the UTC day before it (zones east of UTC) or after it (west).
        for local_day in (day - timedelta(days=1), day, day + timedelta(days=1)):
            slots.update(s for s in self._local_day(local_day) if first <= s < last)
        return tuple(sorted(slots))


class IntersectionSlots(WorkingSlots):
    """Slots where every one of several resources is working (attended agent work)."""

    def __init__(self, parts: Sequence[WorkingSlots], search_days: int = DEFAULT_SEARCH_DAYS) -> None:
        super().__init__(" and ".join(p.name for p in parts), search_days)
        self.parts = tuple(parts)

    def _compute_utc_day(self, day: date) -> tuple[int, ...]:
        common = set(self.parts[0].utc_day(day))
        for part in self.parts[1:]:
            common &= set(part.utc_day(day))
        return tuple(sorted(common))


def _recurrence(block: FixedBlock, zone: tzinfo) -> rrule | rruleset | None:
    """A block's recurrence, expanded in the resource's local zone so it keeps its wall-clock time across DST."""
    if block.rrule is None:
        return None
    return rrulestr(block.rrule, dtstart=block.start.astimezone(zone))
