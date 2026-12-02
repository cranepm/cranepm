"""The schedule generation schemes (`engine.generation`) on jobs whose every slot works, so each
placement shows the scheme's own choice: what room a resource has, where a job goes when it has none,
and how the serial and parallel schemes differ (Kolisch's serial scheme places each job, first in
priority, at its first start with room; the parallel scheme starts jobs only at decision times)."""

from datetime import date, datetime, timezone

from cranepm.engine.generation import Job, _Profile, generate
from cranepm.engine.slots import WorkingSlots, slot_floor

ORIGIN = slot_floor(datetime(2026, 11, 16, tzinfo=timezone.utc))


class _From(WorkingSlots):
    """Every slot of each UTC day from its `first` slot on: from 0, a job spans exactly its work."""

    def __init__(self, first: int) -> None:
        super().__init__(f"from slot {first}")
        self.first = first

    def _compute_utc_day(self, day: date) -> tuple[int, ...]:
        midnight = slot_floor(datetime(day.year, day.month, day.day, tzinfo=timezone.utc))
        return tuple(range(midnight + self.first, midnight + 96))


EVERY = _From(0)


def job(ident: str, work: int, earliest: int = 0, holds: dict[str, int] | None = None,
        slots: WorkingSlots = EVERY) -> Job:
    """A job of `work` slots holding one slot of `r` unless `holds` says otherwise, from `earliest` slots past the origin."""
    return Job(ident, work, slots, {"r": 1} if holds is None else holds, ORIGIN + earliest, ())


def relative(placed: dict[str, tuple[int, int]]) -> dict[str, tuple[int, int]]:
    return {i: (s - ORIGIN, f - ORIGIN) for i, (s, f) in placed.items()}


# ----- the resource profile -----

def test_the_last_conflict_is_the_latest_over_every_held_resource() -> None:
    # `a` is full in slots 5 to 7 and `b` in slots 2 and 3; `a`, listed first, conflicts last.
    profile = _Profile(ORIGIN, {"a": 1, "b": 1})
    profile.book({"a": 1}, ORIGIN + 5, ORIGIN + 8)
    profile.book({"b": 1}, ORIGIN + 2, ORIGIN + 4)
    assert profile.last_conflict({"a": 1, "b": 1}, ORIGIN, ORIGIN + 10) == ORIGIN + 7
    assert profile.last_conflict({"b": 1}, ORIGIN, ORIGIN + 10) == ORIGIN + 3
    assert profile.last_conflict({"a": 1, "b": 1}, ORIGIN + 8, ORIGIN + 10) is None


def test_bookings_add_up_to_the_capacity() -> None:
    # Two jobs on a resource of capacity 2 fill it; a third finds no room.
    profile = _Profile(ORIGIN, {"r": 2})
    profile.book({"r": 1}, ORIGIN, ORIGIN + 4)
    assert profile.last_conflict({"r": 1}, ORIGIN, ORIGIN + 4) is None
    profile.book({"r": 1}, ORIGIN, ORIGIN + 4)
    assert profile.last_conflict({"r": 1}, ORIGIN, ORIGIN + 4) == ORIGIN + 3


# ----- the schemes -----

def _later_first() -> tuple[list[Job], dict[str, tuple[int, ...]]]:
    """`a`, first in priority, can start only at slot 1; `b` could start at once and is three slots long."""
    return [job("a", 2, earliest=1), job("b", 3)], {"a": (0,), "b": (1,)}


def test_the_serial_scheme_places_the_first_in_priority_first_and_the_next_after_it() -> None:
    # `a` takes slots 1 and 2; `b` has no room at slot 0, so it starts right after `a`'s last conflicting slot.
    jobs, priority = _later_first()
    assert relative(generate(jobs, priority, {"r": 1}, ORIGIN, "serial")) == {"a": (1, 3), "b": (3, 6)}


def test_the_parallel_scheme_starts_what_can_start_at_each_decision_time() -> None:
    # At slot 0 only `b` can start, so it does; `a` waits until `b` finishes.
    jobs, priority = _later_first()
    assert relative(generate(jobs, priority, {"r": 1}, ORIGIN, "parallel")) == {"b": (0, 3), "a": (3, 5)}


def test_a_milestone_sits_at_its_bound_even_outside_working_time() -> None:
    # The origin is midnight and the milestone's calendar works from 01:00: it holds nothing and takes no slot, so it
    # sits at the origin, its bound and the first decision time, not at the first working slot after it.
    milestone = job("m", 0, holds={}, slots=_From(4))
    for scheme in ("serial", "parallel"):
        assert relative(generate([milestone], {"m": (0,)}, {"r": 1}, ORIGIN, scheme)) == {"m": (0, 0)}  # type: ignore[arg-type]
