"""Random task networks for the property tests, built from a seed so a failing case is one number.

A network has one to three projects, a later one sometimes under one or both earlier ones
(so a task can lie beneath a project by two paths), up to twelve tasks and up to three groups:
milestones, done, in-progress, cancelled and not-started tasks, lags, hard and soft
deadlines, start-no-earlier-than dates, dependencies across projects and on groups,
attended agent work at an attended share drawn from its four steps, random weekly patterns in one of three zones, US federal holidays or
none, an exception day, and a one-off or recurring fixed block. A group carries no
constraint or dependency of its own. Dependencies are
acyclic by construction: a task depends only on tasks, or groups, whose tasks all come
before it, and never on its own group. Archived projects are left out here; the export
tests cover them.

`sized_state` grows the same task draws to a network of any size under the user's own resources,
calendars and registries, for the scale benchmark (benchmarks/scale_benchmark.py).
"""

import random
from collections.abc import Callable
from dataclasses import replace
from datetime import date, datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo

from cranepm.domain.model import (
    Availability, AvailabilityException, Deadline, DeadlineKind, Dependency, FixedBlock, Group, Project, Resource,
    ResourceKind, State, Status, Task, TimeRange,
)

from registries import CATEGORIES, TASK_TYPES

UTC = timezone.utc
ZONE_NAMES = ("America/New_York", "Europe/Berlin", "UTC")
RESOURCES = (
    Resource("human", "Alex", ResourceKind.RENEWABLE, "hours", 1),
    Resource("agents", "Agents", ResourceKind.RENEWABLE, "hours", 5),
)


def _q(rng: random.Random, lo: int, hi: int) -> float:
    """A whole number of quarter hours in [lo, hi], as hours."""
    return rng.randint(lo, hi) / 4


def _weekly(rng: random.Random) -> tuple[tuple[TimeRange, ...], ...]:
    while True:
        days = []
        for _ in range(7):
            if rng.random() < 0.3:
                days.append(())
                continue
            ranges = []
            cursor = rng.randint(0, 40)  # quarter hours from midnight
            for _ in range(rng.choice((1, 1, 2))):
                length = rng.randint(4, 36)
                end = cursor + length
                if end > 95:
                    break
                ranges.append(TimeRange(time(cursor // 4, cursor % 4 * 15), time(end // 4, end % 4 * 15)))
                cursor = end + rng.randint(1, 16)
            days.append(tuple(ranges))
        weekly_quarters = sum((r.end.hour * 4 + r.end.minute // 15) - (r.start.hour * 4 + r.start.minute // 15)
                              for d in days for r in d)
        if weekly_quarters >= 40:  # at least ten working hours a week
            return tuple(days)


def _availability(rng: random.Random, rid: str, dd: datetime) -> Availability:
    zone_name = rng.choice(ZONE_NAMES + ("America/New_York",))
    exceptions = ()
    if rng.random() < 0.3:
        day = (dd + timedelta(days=rng.randint(0, 10))).date()
        exceptions = (AvailabilityException(day, () if rng.random() < 0.5 else (TimeRange(time(10), time(12)),)),)
    blocks = ()
    if rng.random() < 0.5:
        start = dd + timedelta(minutes=15 * rng.randint(-20, 400))
        length = timedelta(minutes=15 * rng.randint(2, 12))
        rule = rng.choice((None, None, "FREQ=WEEKLY;COUNT=6", "FREQ=DAILY;COUNT=5"))
        blocks = (FixedBlock("Block", start, start + length, rule),)
    return Availability(rid, zone_name, _weekly(rng), rng.choice(("us-federal", None)), exceptions, blocks)


def _weekly_overlap_quarters(a: Availability, b: Availability) -> int:
    """Quarter hours a week both weekly patterns share; zero across different zones."""
    if a.timezone != b.timezone:
        return 0

    def quarters(ranges: tuple[TimeRange, ...]) -> set[int]:
        return {q for r in ranges for q in range(r.start.hour * 4 + r.start.minute // 15, r.end.hour * 4 + r.end.minute // 15)}

    return sum(len(quarters(x) & quarters(y)) for x, y in zip(a.weekly, b.weekly))


def _constraints(rng: random.Random, dd: datetime, chance: float) -> tuple[Deadline | None, datetime | None]:
    deadline = snet = None
    if rng.random() < chance:
        at = dd + timedelta(minutes=15 * rng.randint(-8 * 4, 4 * 24 * 30))
        deadline = Deadline(at, rng.choice((DeadlineKind.HARD, DeadlineKind.SOFT)))
    if rng.random() < chance * 0.7:
        snet = dd + timedelta(minutes=15 * rng.randint(-8 * 4, 4 * 24 * 20))
    return deadline, snet


def _task(rng: random.Random, s: str, parent: str, dd: datetime, attended_possible: bool,
          deps: Callable[[str], tuple[Dependency, ...]], task_type: str = "code") -> Task:
    """One task drawn from `rng`: its status, owner, hours, actual dates, constraints and, last, its
    dependencies, drawn by `deps`."""
    status = rng.choices(list(Status), weights=(55, 15, 15, 15))[0]
    owner = rng.choice(("human", "agents"))
    attended = attended_possible and owner == "agents" and rng.random() < 0.3
    hours = 0.0 if rng.random() < 0.15 else _q(rng, 1, 64)
    remaining = actual_start = actual_finish = None
    if status is Status.DONE:
        actual_finish = dd - timedelta(minutes=15 * rng.randint(0, 4 * 24 * 10))
        actual_start = actual_finish - timedelta(minutes=15 * rng.randint(0, 4 * 24 * 5))
    elif status is Status.IN_PROGRESS:
        hours = max(hours, 0.25)
        remaining = _q(rng, 0, int(hours * 4))
        actual_start = dd - timedelta(minutes=15 * rng.randint(1, 4 * 24 * 10))
    deadline, snet = _constraints(rng, dd, 0.3)
    return Task(
        id=s, parent=parent, title=f"Task {s}", purpose=f"Why {s}.", acceptance_criteria=f"{s} done.",
        type=task_type, status=status, owner=owner, hours=hours,
        remaining_hours=remaining, deadline=deadline, start_no_earlier_than=snet,
        dependencies=deps(s), attended=attended, actual_start=actual_start, actual_finish=actual_finish,
    )


def random_state(seed: int) -> tuple[State, datetime, dict[str, ZoneInfo]]:
    """A valid State, its data date (on the 15-minute grid) and its zones, all from `seed`."""
    rng = random.Random(seed)
    dd = datetime(2026, 1, 1, tzinfo=UTC) + timedelta(minutes=15 * rng.randint(0, 4 * 24 * 700))
    project_ids = ["pa000000", "pb000000", "pc000000"][: rng.randint(1, 3)]
    # Each project draws a chance for every earlier one, so each seed keeps the network the tests name it by,
    # and keeps the first drawn as its one parent.
    projects = tuple(Project(pid, pid.upper(), f"Goal of {pid}.", rng.choice(("research", "service")),
                             parent=next(iter([q for q in project_ids[:i] if rng.random() < 0.4]), None))
                     for i, pid in enumerate(project_ids))

    n_tasks = rng.randint(1, 12)
    n_parents = rng.randint(0, min(3, n_tasks))
    numbers = {pid: 0 for pid in project_ids}

    def slug(pid: str) -> str:
        """A task id in the one form: the project's two letters and a six-digit number."""
        numbers[pid] += 1
        return f"{pid[:2]}{numbers[pid]:06d}"

    task_project = [rng.choice(project_ids) for _ in range(n_tasks)]
    task_ids = [slug(pid) for pid in task_project]
    parent_of: dict[str, str] = {}
    parent_slugs: list[tuple[str, str]] = []
    for _ in range(n_parents):
        pid = rng.choice(project_ids)
        members = [s for s, p in zip(task_ids, task_project) if p == pid and s not in parent_of]
        if not members:
            continue
        ps = slug(pid)
        parent_slugs.append((ps, pid))
        for s in rng.sample(members, rng.randint(1, len(members))):
            parent_of[s] = ps
    index = {s: i for i, s in enumerate(task_ids)}
    tasks_of: dict[str, list[str]] = {s: [s] for s in task_ids}
    for ps, _ in parent_slugs:
        tasks_of[ps] = [s for s in task_ids if parent_of.get(s) == ps]
    parent_slugs = [(ps, pid) for ps, pid in parent_slugs if tasks_of[ps]]

    def related(a: str, b: str) -> bool:
        return bool(set(tasks_of[a]) & set(tasks_of[b]))

    all_slugs = task_ids + [ps for ps, _ in parent_slugs]

    def deps_for(x: str, chance: float) -> tuple[Dependency, ...]:
        first = min(index[s] for s in tasks_of[x])
        pool = [y for y in all_slugs if not related(x, y) and max(index[s] for s in tasks_of[y]) < first]
        chosen = [y for y in pool if rng.random() < chance][:3]
        return tuple(Dependency(y, 0 if rng.random() < 0.6 else _q(rng, 1, 32)) for y in chosen)

    availabilities = (_availability(rng, "human", dd), _availability(rng, "agents", dd))
    attended_possible = _weekly_overlap_quarters(*availabilities) >= 16
    tasks = [_task(rng, s, parent_of.get(s, pid), dd, attended_possible, lambda s: deps_for(s, 0.25))
             for s, pid in zip(task_ids, task_project)]
    groups = tuple(Group(id=ps, parent=pid, title=f"Summary {ps}", purpose=f"Why {ps}.") for ps, pid in parent_slugs)
    human = replace(RESOURCES[0], attended_share=rng.choice((0.25, 0.5, 0.75, 1.0)))  # drawn last: earlier draws stand
    state = State(projects=projects, tasks=tuple(tasks), groups=groups, resources=(human, RESOURCES[1]),
                  availabilities=availabilities, categories=CATEGORIES, task_types=TASK_TYPES)
    zones = {a.timezone: ZoneInfo(a.timezone) for a in availabilities}
    return state, dd, zones


TASKS_PER_PROJECT = 20  # about the user's own project tree: 146 tasks in 8 projects
LETTERS = "abcdefghjkmnpqrstvwxyz"  # Crockford's base32 letters


def sized_state(seed: int, n_tasks: int, user: State, dd: datetime) -> State:
    """A network of `n_tasks` tasks under `user`'s resources, availability and registries, at data date
    `dd`, for the scale benchmark.

    Each task is drawn as `random_state` draws one (`_task`). The tasks fall in projects of about
    `TASKS_PER_PROJECT` each, in order; a project's category is, three times in four, one with a weekly
    target, else any registered one. A task depends, each with chance one in four and at most three, on
    the ten tasks before it in its project, and with chance one in twenty on an earlier task of another
    project; acyclic by construction. No groups."""
    rng = random.Random(seed)
    n_projects = max(1, round(n_tasks / TASKS_PER_PROJECT))
    names = [c.name for c in user.categories]
    targeted = [c.name for c in user.categories if c.weekly_target_hours] or names
    project_ids = [f"{a}{b}000000" for a in LETTERS for b in LETTERS][:n_projects]
    projects = tuple(Project(pid, pid.upper(), f"Goal of {pid}.",
                             rng.choice(targeted) if rng.random() < 0.75 else rng.choice(names))
                     for pid in project_ids)
    owner = {i: project_ids[i * n_projects // n_tasks] for i in range(n_tasks)}
    numbers = {pid: 0 for pid in project_ids}
    ids = []
    for i in range(n_tasks):
        numbers[owner[i]] += 1
        ids.append(f"{owner[i][:2]}{numbers[owner[i]]:06d}")
    index = {s: i for i, s in enumerate(ids)}

    def lag() -> float:
        return 0 if rng.random() < 0.6 else _q(rng, 1, 32)

    def deps(s: str) -> tuple[Dependency, ...]:
        i = index[s]
        same = [j for j in range(max(0, i - 10), i) if owner[j] == owner[i]]
        chosen = [ids[j] for j in same if rng.random() < 0.25][:3]
        other = [j for j in range(i) if owner[j] != owner[i]]
        if other and rng.random() < 0.05:
            chosen.append(ids[rng.choice(other)])
        return tuple(Dependency(y, lag()) for y in chosen)

    human = next(a for a in user.availabilities if a.resource_id == "human")
    agents = next(a for a in user.availabilities if a.resource_id == "agents")
    attended_possible = _weekly_overlap_quarters(human, agents) >= 16
    task_type = user.task_types[0].name
    tasks = tuple(_task(rng, s, owner[index[s]], dd, attended_possible, deps, task_type) for s in ids)
    return replace(user, projects=projects, tasks=tasks, groups=())


def export_text(seed: int) -> str:
    """The data file the scheduler and export write for the network of `seed`."""
    from cranepm.engine.pyjobshop_scheduler import PyJobShopScheduler
    from cranepm.export.writer import export_json

    state, dd, zones = random_state(seed)
    return export_json(state, PyJobShopScheduler().schedule(state, dd, zones))


if __name__ == "__main__":
    import sys

    for arg in sys.argv[1:]:
        sys.stdout.write(export_text(int(arg)))
