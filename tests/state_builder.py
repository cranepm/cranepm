"""The engine's values, built for tests: an instant, a task, an availability and a State, the one home of each, and
the world the engine tests share, the one home of each of its constants: the zone NY and ZONES, the map of it a
scheduler reads; the hours NINE_TO_FIVE, a week of them on WEEKDAYS or EVERY_DAY, and a week of every slot,
AROUND_THE_CLOCK; and the fixture's resources HUMAN and AGENTS, a variant of either made with dataclasses.replace.

A test file states what its own world adds, the projects, resources and calendars its State holds, once, by binding
`state` to it (`partial(state, resources=..., availabilities=...)`); `state` builds the rest. The fixture's
availability is contract/fixtures/README.md's.
"""

from collections.abc import Iterable, Mapping
from datetime import datetime, time, timezone
from typing import Any
from zoneinfo import ZoneInfo

from cranepm.domain.model import (Availability, Category, Deadline, DeadlineKind, Dependency, FixedBlock, Project,
                                  Resource, ResourceKind, State, Status, Task, TimeRange)
from registries import TASK_TYPES

NY = ZoneInfo("America/New_York")
ZONES = {NY.key: NY}  # the zones a scheduler reads, by the names availabilities give them
NINE_TO_FIVE = (TimeRange(time(9), time(17)),)
WEEKDAYS = tuple(NINE_TO_FIVE if d < 5 else () for d in range(7))
EVERY_DAY = tuple(NINE_TO_FIVE for _ in range(7))
AROUND_THE_CLOCK = tuple((TimeRange(time(0), time(23, 45)),) for _ in range(7))  # every slot of every day
HUMAN = Resource("human", "Alex", ResourceKind.RENEWABLE, "hours", 1)  # the fixture's human
AGENTS = Resource("agents", "Agents", ResourceKind.RENEWABLE, "hours", 5)  # the fixture's agents
RESEARCH_AND_SERVICE = (Category("research"), Category("service"))


def utc(text: str) -> datetime:
    """A UTC instant from 'YYYY-MM-DDTHH:MM'."""
    return datetime.fromisoformat(text).replace(tzinfo=timezone.utc)


def availability(resource: str = "human", weekly: tuple[tuple[TimeRange, ...], ...] = WEEKDAYS,
                 holidays: str | None = "us-federal", fixed_blocks: tuple[FixedBlock, ...] = ()) -> Availability:
    return Availability(resource_id=resource, timezone=NY.key, weekly=weekly,
                        holidays=holidays, fixed_blocks=fixed_blocks)


def task(ident: str, hours: float = 8, *, parent: str | None = None, owner: str = "human",
         after: str | Iterable[str | tuple[str, float]] = (), deadline: str | Deadline | None = None,
         kind: DeadlineKind = DeadlineKind.HARD, status: Status = Status.NOT_STARTED, title: str | None = None,
         purpose: str = "Why.", acceptance_criteria: str = "Done.", type: str = "code", **fields: Any) -> Task:
    """A task of `hours`, titled with its id, under `parent`, else the id's part before its first '-'; `after`, the
    predecessors it waits on, each an id or an id and its lag in hours; a `deadline` given as an instant's text is
    of `kind`. The other fields are Task's own."""
    predecessors = (after,) if isinstance(after, str) else tuple(after)
    return Task(ident, ident.split("-")[0] if parent is None else parent, ident if title is None else title, purpose,
                acceptance_criteria, type, status, owner, hours=hours,
                deadline=Deadline(utc(deadline), kind) if isinstance(deadline, str) else deadline,
                dependencies=tuple(Dependency(p) if isinstance(p, str) else Dependency(*p) for p in predecessors),
                **fields)


def state(*tasks: Task, projects: Iterable[Project] | None = None, project_category: Mapping[str, str] | None = None,
          resources: Iterable[Resource] = (HUMAN,), availabilities: Iterable[Availability] = (availability(),),
          categories: Iterable[Category] = RESEARCH_AND_SERVICE, **fields: Any) -> State:
    """A State of `tasks` under `projects`, else one project for each task's parent, titled with its id in capitals,
    in its `project_category`, research by default; the tests' task types; the other fields are State's own."""
    named = project_category or {}
    made = tuple(Project(p, p.upper(), "Goal.", named.get(p, "research")) for p in sorted({t.parent for t in tasks}))
    return State(made if projects is None else tuple(projects), tasks, tuple(resources), tuple(availabilities),
                 categories=tuple(categories), task_types=TASK_TYPES, **fields)
