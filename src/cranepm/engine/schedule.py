"""The `Scheduler` plug-in point and the schedule it returns.

A scheduler is a pure function of state, data date and zones: the same inputs give the same
schedule. The schedule holds derived values only; the inputs stay in the domain.
"""

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime, tzinfo
from enum import StrEnum
from typing import Protocol

from cranepm.domain.model import State, Status


class HoldKind(StrEnum):
    """How one task held another up."""

    DEPENDENCY = "dependency"
    RESOURCE = "resource"


@dataclass(frozen=True)
class HeldUp:
    """The task that held a task up, and how: by a dependency (its finish plus lag set the start)
    or by a resource (the task waited for that task to release a resource it shares). `resource`
    names the resource it waited for, a role's id or `category:<name>` for a category held one at a
    time; None for a dependency."""

    task: str
    by: HoldKind
    resource: str | None = None


@dataclass(frozen=True)
class TaskSchedule:
    """One task's computed values.

    For tasks: dates on working time, `late_finish` from the backward pass and
    `total_float_hours` between `finish` and `late_finish` in working hours; done
    tasks keep their actual dates and cancelled tasks have no dates; `status` is the
    input status. For groups: dates, late finish, hours and percent complete roll up
    from the tasks beneath, `critical` is true when any task beneath is critical, and
    `status` is derived from the tasks beneath.

    `binding_deadline` is the id of the task whose own deadline sets this task's late finish,
    directly or through its successors; None when the late finish comes from the project's finish,
    and for done and cancelled tasks and for groups.

    `segments` are the working intervals the schedule places an open task's remaining work in,
    from its start (its resume, for a task in progress) to its finish, one per run of working
    slots, in time order; none for a milestone, a done or cancelled task and a group.
    """

    id: str
    status: Status
    start: datetime | None
    finish: datetime | None
    late_finish: datetime | None
    total_float_hours: float | None
    critical: bool
    milestone: bool
    ready: bool
    percent_complete: float
    hours: float
    binding_deadline: str | None = None
    held_up_by: HeldUp | None = None
    lateness_hours: float | None = None
    late: bool = False
    baseline_finish: datetime | None = None
    slipped: bool = False
    segments: tuple[tuple[datetime, datetime], ...] = ()


@dataclass(frozen=True)
class ProjectSchedule:
    """A project's rollups over the tasks beneath it, each counted once: span, completion and percent
    complete."""

    id: str
    start: datetime | None
    finish: datetime | None
    complete: bool
    percent_complete: float


@dataclass(frozen=True)
class BlockOccurrence:
    """One occurrence of a fixed block: its title, the resource whose availability it removes, and
    its start and end in UTC."""

    title: str
    resource: str
    start: datetime
    end: datetime


@dataclass(frozen=True)
class AvailabilityInterval:
    """One run of a role's working time: the resource that can work in it, and its start and end in
    UTC."""

    resource: str
    start: datetime
    end: datetime


@dataclass(frozen=True)
class WeekHours:
    """One calendar week, Monday to Monday in the human's time zone: the human's hours in it by category,
    done (in the data date's week) and placed, and the hours left free, the human's working hours in it
    from the data date on less the hours placed for the human. A category with no hours in the week is
    absent."""

    start: datetime
    end: datetime
    categories: Mapping[str, float]
    free_hours: float


@dataclass(frozen=True)
class Schedule:
    """The computed values of one run. `weeks` is the span the calendar view covers: from the Monday
    that begins the data date's week to the Monday after the week of the latest finish, both
    midnights in the human's time zone. `today` holds the tasks working on the data date's day in
    the human's time zone, every class of work, in the order of their first working interval that
    day, then natural id order.
    `fixed_blocks` holds the occurrences of every fixed block overlapping the weeks, in start order,
    then resource, then title. `availability` holds each resource's runs of working time over the
    same weeks, its fixed blocks removed, cut at the weeks' edges, in start order, then resource.
    `weekly` holds each of the weeks with the human's hours in it (`WeekHours`), in order; none when
    no human has availability."""

    data_date: datetime
    tasks: Mapping[str, TaskSchedule]
    projects: Mapping[str, ProjectSchedule]
    weeks: tuple[datetime, datetime]
    today: tuple[str, ...] = ()
    fixed_blocks: tuple[BlockOccurrence, ...] = ()
    availability: tuple[AvailabilityInterval, ...] = ()
    weekly: tuple[WeekHours, ...] = ()


class Scheduler(Protocol):
    """Computes a schedule; a new scheduling behaviour is a new implementation."""

    def schedule(self, state: State, data_date: datetime, zones: Mapping[str, tzinfo]) -> Schedule:
        """Schedule `state` from `data_date`; `zones` maps each availability's zone name to its tzinfo."""
        ...
