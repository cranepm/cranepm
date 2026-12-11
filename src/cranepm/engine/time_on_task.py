"""Time on task: a task's actual effort, elapsed and working time, from the instants its work was recorded at.

The instants are what the record holds of a task's work: its actual start and finish and the author date of each
commit naming it, which the CLI reads from git and the data home and passes in. They group into work sessions: in
time order, a gap between two instants longer than the gap threshold of the task's owner, a setting of its resource,
ends one session and starts the next, and a gap no longer than it keeps them in one (`sessions`). A session runs from
its first instant to its last, so one instant alone is a session of no length: the work before a session's first
record is not seen.

- effort: the sessions' lengths added, the time the record shows the task worked;
- elapsed: the wall-clock time from the first instant to the last;
- working: the working time of the task's own calendar, the slots its owner can work in and, for attended
  work, the human too, the slots its estimated hours are placed in, inside that span. Effort can pass it, since
  work recorded outside the owner's working hours counts as effort and adds no working time.

A task's landing is apart from them: the merge that lands a finished worker's branch on its place's main branch, and
the full check that runs before it, is the machine's time, not the worker's. Its records are the landings' own
instants, and the task's close, which a landing sets, so for a landed task the three figures are taken on its work's
instants alone, its commits and its actual start, and its actual finish counts only for a task no landing records
(`of_task`). The landing's time is the time from each landing back to the last work commit before it, added (`landing`).

Each is in hours. A pure function of the instants, the threshold and the task's working slots: it reads no clock,
so an open task's time runs to its last record.
"""

from collections.abc import Iterable
from dataclasses import dataclass, replace
from datetime import datetime, timedelta

from cranepm.domain.model import Task
from cranepm.engine.slots import WorkingSlots, instant_of, slot_ceil, slot_floor

HOUR = timedelta(hours=1)


@dataclass(frozen=True)
class Session:
    """One work session: its first and its last instant."""

    start: datetime
    end: datetime

    @property
    def hours(self) -> float:
        return (self.end - self.start) / HOUR


@dataclass(frozen=True)
class TimeOnTask:
    """A task's sessions, in time order, and its effort, elapsed and working time, in hours; and its landing's time,
    in hours, None for a task no landing records."""

    sessions: tuple[Session, ...]
    effort_hours: float
    elapsed_hours: float
    working_hours: float
    landing_hours: float | None = None


def sessions(instants: Iterable[datetime], gap_hours: float) -> tuple[Session, ...]:
    """The work sessions of `instants`: a gap longer than `gap_hours` between two in time order starts a new one."""
    gap = timedelta(hours=gap_hours)
    found: list[Session] = []
    for instant in sorted(instants):
        if found and instant - found[-1].end <= gap:
            found[-1] = Session(found[-1].start, instant)
        else:
            found.append(Session(instant, instant))
    return tuple(found)


def working_hours_between(slots: WorkingSlots, start: datetime, end: datetime) -> float:
    """The working time of `slots` inside [start, end], in hours, to the second: each run of working slots
    clipped to the span, which each run of the slots from the span's first to its last overlaps."""
    total = timedelta()
    for first, last in slots.runs(slot_floor(start), slot_ceil(end)):
        total += min(end, instant_of(last)) - max(start, instant_of(first))
    return total / HOUR


def time_on_task(instants: Iterable[datetime], gap_hours: float, slots: WorkingSlots) -> TimeOnTask | None:
    """The time on task the recorded `instants` show, its sessions split at gaps longer than `gap_hours` and its
    working time counted in the task's working `slots`; None when there is no instant."""
    found = sessions(instants, gap_hours)
    if not found:
        return None
    start, end = found[0].start, found[-1].end
    return TimeOnTask(found, sum(s.hours for s in found), (end - start) / HOUR, working_hours_between(slots, start, end))


def landing(work: Iterable[datetime], landings: Iterable[datetime]) -> float | None:
    """The landing's time of a task whose work was committed at `work` and landed at `landings`, in hours: from each
    landing back to the last work commit before it, added; None when no landing has a work commit before it."""
    done = sorted(work)
    gaps = [at - max(w for w in done if w <= at) for at in sorted(landings) if done and done[0] <= at]
    return sum(gaps, timedelta()) / HOUR if gaps else None


def of_task(task: Task, commits: Iterable[datetime], gap_hours: float, slots: WorkingSlots,
            landings: Iterable[datetime] = ()) -> TimeOnTask | None:
    """`task`'s time on task, its records the author date of each commit of its places naming it that does its work,
    `commits`, and its actual start and, unless a landing records it, its actual finish; with its landing's time from
    the author dates of the commits landing it, `landings`. None when no commit names it, since its actual dates
    alone record its plan, not its work."""
    named, landed = list(commits), list(landings)
    if not named and not landed:
        return None
    dates = (task.actual_start,) if landed else (task.actual_start, task.actual_finish)
    found = time_on_task([*named, *(at for at in dates if at is not None)], gap_hours, slots)
    return None if found is None else replace(found, landing_hours=landing(named, landed))
