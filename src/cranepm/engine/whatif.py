"""What-if: what moved between the current schedule and the schedule of a
copy of the state with proposed changes made, both at one data date, read from the values the engine
computed for each, never computed again.

- Finish dates: each task in both whose finish moved, and each task the changes added, with its
  finish; in natural id order. A task the changes removed is not listed.
- Newly will miss: each open task the changed schedule finishes past its deadline
  (`TaskSchedule.lateness_hours` above 0) that the current schedule did not, an added one included;
  most hours past first, then natural id order.
- Weekly hours: each week of either schedule whose human hours differ, by category and free hours
  (`Schedule.weekly`), a category absent from a week counting as zero there. A schedule's weeks end
  with the week of its latest finish, so a week only one schedule reaches has no free hours in the
  other (None), and its categories count as zero there.
"""

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime

from cranepm.domain.model import State
from cranepm.engine.critical_path import natural_key
from cranepm.engine.schedule import Schedule, WeekHours


@dataclass(frozen=True)
class FinishMoved:
    """A task's finish before and after the changes; `before` is None for a task the changes added."""

    task: str
    before: datetime | None
    after: datetime | None


@dataclass(frozen=True)
class WeekMoved:
    """One week's human hours before and after the changes: each category whose hours differ, as
    (before, after), and the free hours before and after, None in a schedule that does not reach the week."""

    start: datetime
    categories: Mapping[str, tuple[float, float]]
    free: tuple[float | None, float | None]


@dataclass(frozen=True)
class WhatIf:
    """What moved (module docstring)."""

    finishes: tuple[FinishMoved, ...]
    newly_will_miss: tuple[str, ...]
    weeks: tuple[WeekMoved, ...]
    after: Schedule


def what_if(before_state: State, before: Schedule, after_state: State, after: Schedule) -> WhatIf:
    """What moved from `before`, the schedule of `before_state`, to `after`, that of `after_state`."""
    was = {t.id for t in before_state.tasks}
    now = sorted((t.id for t in after_state.tasks), key=natural_key)
    finishes = tuple(FinishMoved(i, before.tasks[i].finish if i in was else None, after.tasks[i].finish)
                     for i in now if i not in was or before.tasks[i].finish != after.tasks[i].finish)
    past = {i: h for i in now if (h := after.tasks[i].lateness_hours) is not None and h > 0}
    missed = {i for i in was if (h := before.tasks[i].lateness_hours) is not None and h > 0}
    newly = tuple(sorted((i for i in past if i not in missed), key=lambda i: (-past[i], natural_key(i))))
    return WhatIf(finishes, newly, _weeks(before.weekly, after.weekly), after)


def _weeks(before: tuple[WeekHours, ...], after: tuple[WeekHours, ...]) -> tuple[WeekMoved, ...]:
    was = {w.start: w for w in before}
    now = {w.start: w for w in after}
    found = []
    for start in sorted(was.keys() | now.keys()):
        a, b = was.get(start), now.get(start)
        a_hours = {} if a is None else a.categories
        b_hours = {} if b is None else b.categories
        moved = {c: (a_hours.get(c, 0.0), b_hours.get(c, 0.0)) for c in sorted(a_hours.keys() | b_hours.keys())
                 if a_hours.get(c) != b_hours.get(c)}  # a category with no hours is absent
        free = (None if a is None else a.free_hours, None if b is None else b.free_hours)
        if moved or free[0] != free[1]:
            found.append(WeekMoved(start, moved, free))
    return tuple(found)
