"""`cranepm estimate [type=<type> owner=<resource> hours=<hours>]`: the ratio of actual to estimated hours of the
plan's done tasks, by task type on each resource, by resource and over the plan, weighted toward recent work and
credibility-weighted toward no correction (cranepm/engine/estimator.py), as of the data date, and, given a new task's
type, owner and hours in the words of `cranepm add`, its suggested estimate. Nothing is written: an estimate changes
only by `cranepm add` or `cranepm edit`. The half-life is `user.toml`'s `[estimator] half_life_days`.

A done task's actual is its effort and its landing's time, its time on task (cranepm/engine/time_on_task.py
`of_task`), read as its brief reads it: the author date of each commit, on any local branch of a place of its project
on this machine, whose subject names it, a landing (cranepm/cli/status.py `CommitRead.lands`) apart from its work, and
its actual dates; its sessions split at its owner's gap threshold. Each repository's history is read once, in one git
log, and each project's places once. The report, in the display order of the engine's classes:

    ESTIMATES FROM ACTUALS: ...
    TYPE  RESOURCE  COUNTED  EFFECTIVE  ESTIMATED  EFFORT  OBSERVED  RATIO  MEDIAN  LANDED  LANDING
    <type>  <resource>  <counted>/<done>  <n>  <h>  <h>  <observed>  <ratio>  <median>  <landed>  <h>
    all     <resource>  ...
    all     all         ...
    SUGGESTED: <type> on <resource>, <hours> -> <suggested> (x <ratio>, <class>, <n> effective tasks); its landing
        apart, <h>, the median of <n> tasks landed, <class>

The suggestion is the work's own estimate: the landing is the machine's time, so it is named beside the hours, never
added to them.
"""

import tomllib
from collections import defaultdict
from collections.abc import Sequence
from pathlib import Path
from zoneinfo import ZoneInfo

from cranepm.cli import status
from cranepm.cli.brief import hours, number, table
from cranepm.cli.edit import assignments
from cranepm.cli.inputs import InputError, session_gap_hours
from cranepm.cli.reviews import repositories
from cranepm.cli.status import CommitRead
from cranepm.domain.model import State, Status
from cranepm.engine.critical_path import resource_slots, task_slots
from cranepm.engine.estimator import Actual, Basis, Calibration, Ratio
from cranepm.engine.time_on_task import of_task
from cranepm.export.terms import HUMAN_ROLE

COLUMNS = ("type", "resource", "counted", "effective", "estimated", "effort", "observed", "ratio", "median", "landed",
           "landing")
ALL = "all"  # the type column of a resource's ratio across its types, and both columns of the plan's
NEW_TASK_FIELDS = ("type", "owner", "hours")  # a new task's words, as `cranepm add` takes them


def user_inputs(home: Path) -> dict[str, object]:
    """The data home's `user.toml`, parsed; the data home's reader has checked it."""
    return tomllib.loads((home / "user.toml").read_text())


def actuals(state: State, home: Path, workspace: Path | None) -> list[Actual]:
    """Each done task's actual, its finish, its effort and its landing's time read from the commits of its project's
    places on this machine; the data home's own commits record the plan, so they count only through the task's actual
    dates."""
    user = user_inputs(home)
    zones = {a.timezone: ZoneInfo(a.timezone) for a in state.availabilities}
    slots = resource_slots(state, zones)
    places: dict[str, list[Path]] = {}
    named: dict[Path, dict[str, list[CommitRead]]] = {}
    found = []
    for task in state.tasks:
        if task.status is not Status.DONE:
            continue
        project = state.project_of[task.id]
        if project not in places:
            tops, _ = repositories(state, project, workspace, home)
            places[project] = [top for top in tops if top.resolve() != home.resolve()]
        reads = [read for top in places[project] for read in _named(named, top).get(task.id, ())]
        time = of_task(task, [r.at for r in reads if not r.lands], session_gap_hours(user, task.owner),
                       task_slots(task, slots, HUMAN_ROLE), [r.at for r in reads if r.lands])
        assert task.actual_finish is not None  # pragma: no mutate (narrows types only; a done task has finished)
        found.append(Actual(task.type, task.owner, task.actual_finish, task.hours,
                            None if time is None else time.effort_hours, None if time is None else time.landing_hours))
    return found


def _named(read: dict[Path, dict[str, list[CommitRead]]], top: Path) -> dict[str, list[CommitRead]]:
    """The commits of `top` naming each task, read once (`status.history`)."""
    if top not in read:
        by_task: dict[str, list[CommitRead]] = defaultdict(list)
        for commit in status.history(top):
            by_task[commit.task].append(commit)
        read[top] = by_task
    return read[top]


def new_task(words: Sequence[str], state: State) -> tuple[str, str, float] | None:
    """A new task's type, owner and hours from `words`, `field=value` as `cranepm add` takes them; None for none."""
    if not words:
        return None
    given = dict(assignments(words))
    missing = [f for f in NEW_TASK_FIELDS if f not in given]
    extra = [f for f in given if f not in NEW_TASK_FIELDS]
    if missing or extra:
        raise InputError(f"a new task's estimate takes {' '.join(f + '=...' for f in NEW_TASK_FIELDS)}; "
                         + (f"missing {', '.join(missing)}" if missing else f"not {', '.join(extra)}"))
    if given["type"] not in {t.name for t in state.task_types}:
        raise InputError(f"type {given['type']} is not a registered task type")
    if given["owner"] not in {r.id for r in state.resources}:
        raise InputError(f"owner {given['owner']} is not a resource")
    try:
        estimate = float(given["hours"])
    except ValueError as error:
        raise InputError(f"hours takes a number of hours, got {given['hours']!r}") from error
    if not estimate > 0:
        raise InputError(f"hours takes a number of hours above 0, got {given['hours']!r}")
    return given["type"], given["owner"], estimate


def render(calibration: Calibration, task: tuple[str, str, float] | None) -> str:
    """The estimator's report as text."""
    rows = [[t, r, *_cells(ratio)] for (t, r), ratio in calibration.by_type.items()]
    rows += [[ALL, r, *_cells(ratio)] for r, ratio in calibration.by_resource.items()]
    rows += [[ALL, ALL, *_cells(calibration.plan)]]
    out = [f"ESTIMATES FROM ACTUALS, as of {calibration.now:%Y-%m-%d %H:%M} UTC: each done task's effort, its time on "
           "task, over its estimated hours; counted, the done tasks whose commits show both above zero",
           f"Effective, the counted tasks' weights added, each halving every {number(calibration.half_life_days)} "
           "days since it finished; observed, their weighted effort over their weighted estimates",
           f"Ratio, the observed ratio weighted n/(n+{number(calibration.credibility_tasks)}) by the effective count n, "
           "the rest its parent's: its resource's, then the plan's, then 1, no correction",
           "Effort omits each task's landing, the machine's merge and check after its last work commit; landed, "
           "the done tasks a landing records, and landing, the median of their landings' times",
           "", *table(rows, COLUMNS)]
    if task is not None:
        type_, owner, given = task
        suggested, basis, landing = calibration.suggest(type_, owner, given)
        out += ["", f"SUGGESTED: {type_} on {owner}, {hours(given)} -> {hours(suggested)} {_basis(basis, landing)}"]
    return "\n".join(out) + "\n"


def _cells(ratio: Ratio) -> list[str]:
    return [f"{ratio.counted}/{ratio.done}", number(ratio.effective), hours(ratio.hours), hours(ratio.effort_hours),
            "none" if ratio.observed is None else number(ratio.observed), number(ratio.ratio),
            "none" if ratio.median is None else number(ratio.median), str(ratio.landed), hours(ratio.landing_hours)]


def _class_name(basis: Basis) -> str:
    return f"{basis.type or ALL} on {basis.resource or ALL}"


def _basis(basis: Basis, landing: Basis | None) -> str:
    """The class a suggestion is corrected by, and, apart from its hours, the landing the nearest class with a landed
    task took."""
    said = f"(x {number(basis.ratio.ratio)}, {_class_name(basis)}, {number(basis.ratio.effective)} effective tasks)"
    if landing is None:
        return f"{said}; no landing apart: no class it falls in has a landed task"
    assert landing.ratio.landing_hours is not None  # pragma: no mutate (narrows types only; it has a landed task)
    return (f"{said}; its landing apart, {hours(landing.ratio.landing_hours)}, the median of "
            f"{_tasks(landing.ratio.landed)} landed, {_class_name(landing)}")


def _tasks(count: int) -> str:
    return f"{count} task{'s' * (count != 1)}"
