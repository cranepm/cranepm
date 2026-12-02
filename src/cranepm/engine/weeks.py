"""The human's hours by calendar week: the one home of how they are counted, which the objective
weighs for the data date's week and the schedule reports for every week.

- A week is the calendar week, Monday to Sunday, in the human's time zone, the zone of the human's
  availability (`week_of`).
- Only the human's hours count: all of the human's own tasks' hours, and the attended share of attended
  agent work. They are counted in quarter slots (`QUARTERS` per slot), so a share in steps of 25%
  stays whole (`target_quarters`).
- Done hours in the week: each counted task, done or in progress, lays its done hours on its
  own working slots backward from its actual finish (or the data date) to its actual start, at
  most the working slots there, and counts those inside the week before the data date, at its
  share. When the human's done hours in the week would exceed the human's working hours there,
  those hours are shared among the categories in proportion to their done hours, by the
  largest-remainder rule, ties to the category first by name (`done_quarters`, `share`).
- A week of the schedule (`weekly_hours`) holds the human's hours in it by category: the done hours
  for the data date's week, and for every week the hours its open tasks' segments place in it; and
  the human's hours left free, the human's working hours in the week from the data date on less the hours
  placed for the human there, whatever their category.
"""

from collections.abc import Mapping
from datetime import date, datetime, time, timedelta, tzinfo
from typing import TYPE_CHECKING

from cranepm.domain.model import SLOTS_PER_HOUR, Status, Task
from cranepm.engine.schedule import WeekHours
from cranepm.engine.slots import instant_of, slot_ceil, slot_floor

if TYPE_CHECKING:
    from cranepm.engine.critical_path import _Run

QUARTERS = 4  # the human's capacity, counted in quarters (attended shares are steps of 25%)


def target_quarters(task: Task, human: str, attended_share: float) -> int:
    """The quarters of each of a task's slots that count toward its category's weekly target: all four
    for the human's own task, the attended share for attended agent work, none for other work."""
    if task.owner == human:
        return QUARTERS
    if task.attended:
        return round(attended_share * QUARTERS)
    return 0


def week_of(boundary: int, zone: tzinfo) -> tuple[int, int]:
    """The calendar week, Monday 00:00 to the next Monday 00:00 in `zone`, that holds `boundary`."""
    local = instant_of(boundary).astimezone(zone).date()
    monday = local - timedelta(days=local.weekday())
    return _midnight(monday, zone), _midnight(monday + timedelta(days=7), zone)


def _midnight(day: date, zone: tzinfo) -> int:
    return slot_floor(datetime.combine(day, time(0), tzinfo=zone))


def done_quarters(run: "_Run", week_start: int) -> dict[str, int]:
    """The human's done quarter slots in the week before the data date, by category (module docstring)."""
    human = run.attended_with
    own = run.resource_slots.get(human)
    if own is None:
        return {}
    counted: dict[str, int] = {}
    for i in run.task_ids:
        task = run.by_id[i]
        weight = target_quarters(task, human, run.attended_share)
        if weight == 0 or task.status not in (Status.DONE, Status.IN_PROGRESS) or task.actual_start is None:
            continue
        if task.status is Status.DONE:
            assert task.actual_finish is not None  # pragma: no mutate (narrows types only; the domain model guarantees it)
            work, end = _whole(task.hours), slot_ceil(task.actual_finish)
        else:
            assert task.remaining_hours is not None  # pragma: no mutate (narrows types only; the domain model guarantees it)
            work, end = _whole(task.hours) - _whole(task.remaining_hours), run.dd
        begin, end = slot_floor(task.actual_start), min(end, run.dd)
        if end <= week_start:  # pragma: no mutate (equivalent at `<`: a task ending at the week's start lays no slot inside it)
            continue
        slots, cursor, inside = run.task_slots[i], end, 0
        for _ in range(work):
            cursor = slots.last_before(cursor)
            if cursor < begin:
                break
            inside += week_start <= cursor
        if inside:
            category = run.category_of[i]
            counted[category] = counted.get(category, 0) + weight * inside
    return share(counted, own.count(week_start, run.dd) * QUARTERS)


def _whole(hours: float) -> int:
    return round(hours * 4)


def share(counted: Mapping[str, int], room: int) -> dict[str, int]:
    """Done slots by category, scaled down to `room` slots when they exceed it: in proportion, by
    the largest-remainder rule, ties to the category first by name."""
    total = sum(counted.values())
    if total <= room:  # pragma: no mutate (equivalent at `<`: at total == room each category's floor is its own count)
        return dict(counted)
    floors = {c: n * room // total for c, n in counted.items()}
    left = room - sum(floors.values())
    order = sorted(counted, key=lambda c: (-(counted[c] * room % total), c))
    for c in order[:left]:
        floors[c] += 1
    return floors


def weekly_hours(run: "_Run", segments: Mapping[str, tuple[tuple[datetime, datetime], ...]],
                 weeks: tuple[datetime, datetime]) -> tuple[WeekHours, ...]:
    """Every week in `weeks` (the schedule's span, Monday to Monday in the human's zone), with the human's
    hours in it by category and the hours left free (module docstring); none without a human with
    availability. `segments` are each task's working intervals, as the schedule places them, none for a
    task not open."""
    human = run.attended_with
    own = run.resource_slots.get(human)
    if own is None:
        return ()
    weighted = [(run.category_of[i], weight, [(slot_floor(a), slot_floor(b)) for a, b in segments[i]])
                for i in run.task_ids if (weight := target_quarters(run.by_id[i], human, run.attended_share))]
    found = []
    week_start, last = slot_floor(weeks[0]), slot_floor(weeks[1])
    while week_start < last:
        week_end = week_of(week_start, run.human_zone)[1]
        quarters = done_quarters(run, week_start)  # empty for a week after the data date's: done work ends by it
        placed = 0
        for category, weight, runs in weighted:
            inside = weight * sum(max(0, min(b, week_end) - max(a, week_start)) for a, b in runs)
            if inside:
                quarters[category] = quarters.get(category, 0) + inside
                placed += inside
        free = own.count(max(week_start, run.dd), week_end) * QUARTERS - placed
        found.append(WeekHours(instant_of(week_start), instant_of(week_end),
                               {c: _hours(q) for c, q in sorted(quarters.items()) if q}, _hours(free)))
        week_start = week_end
    return tuple(found)


def _hours(quarters: int) -> float:
    return quarters / (QUARTERS * SLOTS_PER_HOUR)
