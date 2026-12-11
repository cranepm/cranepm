"""`cranepm check-found <task> --by <finder> --since <revision>`: whether the plan shows a task a worker found in
scope, so the lead may start it without the maintainer.

The rule, and the flow of found work it sits in, live in method/found-work.md. The task `<task>`, found
by the worker of the task `<finder>` during a run that started at the data home's `<revision>`, is checked against
the anchors `anchors` gives, read from the plan at the run's start, in four checks (CHECKS): project and parent,
objectives, owner and hours, the cap being the agents resource's found_task_max_hours in user.toml. Place and
objectives hold together, against one anchor; the two are reported against the first anchor that passes both, else
the first that passes the first, else the finder, so a planted fault fails its own check alone.

It prints one line per check, then the verdict: START, every check holds; or HELD, naming the checks that fail. It
exits 0 on START and 1 on HELD, as on any error, so a lead that cannot run it holds the task.
"""

import tomllib
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

from cranepm.cli.datahome import read_data_home, read_data_home_at
from cranepm.cli.inputs import FOUND_TASK_MAX_HOURS, InputError, found_task_max_hours
from cranepm.domain.model import State, Task
from cranepm.export.terms import AGENTS_ROLE

PLACE = "project and parent"
OBJECTIVES = "objectives"
OWNER = "owner"
HOURS = "hours"
CHECKS = (PLACE, OBJECTIVES, OWNER, HOURS)  # the checks a found task passes for the lead to start it, in order
PASS, FAIL = "pass", "fail"
START, HELD = "START", "HELD"


@dataclass(frozen=True)
class Check:
    name: str
    holds: bool
    detail: str


def _task(state: State, ident: str, role: str, at: str = "") -> Task:
    for task in state.tasks:
        if task.id == ident:
            return task
    raise InputError(f"{role} {ident} is not a task in the data home{f' at {at}' if at else ''}")


def _listed(values: Iterable[str]) -> str:
    return ", ".join(sorted(values)) or "none"


def _hours(value: float) -> str:
    return f"{value:g} h"


def anchors(start: State, task: Task, finder: str, since: str) -> list[Task]:
    """What the found task `task` may be checked against, as the plan `start` held them at the run's start: the
    finder, then each earlier task of the finder's project the found task waits on, in the order it lists them."""
    by = _task(start, finder, "the finding task", since)
    held = {t.id: t for t in start.tasks}
    project = start.project_of[by.id]
    earlier = [held[d.predecessor] for d in task.dependencies
               if d.predecessor in held and d.predecessor != by.id and start.project_of[d.predecessor] == project]
    return [by, *earlier]


def checks(now: State, start: State, found: str, finder: str, cap: float | None, since: str) -> list[Check]:
    """The four checks of the task `found`, filed by the worker of `finder`, against the plan `now`, with its
    anchors read from `start`, the plan at the run's start, the revision `since`, and the found-task cap `cap`."""
    task = _task(now, found, "the found task")
    project = now.project_of[task.id]
    candidates = anchors(start, task, finder, since)

    def placed(a: Task) -> bool:
        return start.project_of[a.id] == project and a.parent == task.parent

    def covered(a: Task) -> bool:
        return set(task.serves) <= set(a.serves)

    both = [a for a in candidates if placed(a) and covered(a)]
    sited = [a for a in candidates if placed(a)]
    anchor = (both or sited or candidates)[0]
    role = {a.id: "it waits on" for a in candidates[1:]} | {finder: "found it"}

    def where(a: Task) -> str:
        return f"{a.id}, which {role[a.id]}, was under {a.parent} in project {start.project_of[a.id]}"

    place = Check(PLACE, bool(sited), f"under {task.parent} in project {project}; at {since}, "
                  + "; ".join(where(a) for a in (sited[:1] or candidates)))
    new = set(task.serves) - set(anchor.serves)
    objectives = Check(OBJECTIVES, not new,
                       f"serves {_listed(task.serves)}; {anchor.id}, which {role[anchor.id]}, served "
                       f"{_listed(anchor.serves)} at {since}" + (f", so not {_listed(new)}" if new else ""))
    owner = Check(OWNER, task.owner == AGENTS_ROLE, f"owned by {task.owner}")
    within = cap is not None and task.hours <= cap
    hours = Check(HOURS, within, f"{_hours(task.hours)}; " + (
        f"no cap is set: {FOUND_TASK_MAX_HOURS} on the {AGENTS_ROLE} resource in user.toml" if cap is None
        else f"the cap is {_hours(cap)} ({FOUND_TASK_MAX_HOURS}, user.toml)"))
    return [place, objectives, owner, hours]


def render(found: Task, results: list[Check]) -> str:
    width = max(len(name) for name in CHECKS)
    lines = [f"{found.id}  {found.title}", ""]
    lines += [f"{c.name:<{width}}  {PASS if c.holds else FAIL}  {c.detail}" for c in results]
    failed = [c.name for c in results if not c.holds]
    lines.append("")
    lines.append(f"{START}: every check holds; the lead may start it once it is READY, and the maintainer reviews it "
                 "after" if not failed else
                 f"{HELD}: {', '.join(failed)} {'fails' if len(failed) == 1 else 'fail'}; it waits on the run's record "
                 "for the maintainer's acceptance")
    return "\n".join(lines) + "\n"


def check_found(home: Path, found: str, finder: str, since: str) -> tuple[str, bool]:
    """The report on the task `found`, found by the worker of `finder` in the run that started at the data home's
    revision `since`, and whether it is held."""
    now = read_data_home(home)
    start = read_data_home_at(home, since)
    cap = found_task_max_hours(tomllib.loads((home / "user.toml").read_text()))
    results = checks(now, start, found, finder, cap, since)
    return render(_task(now, found, "the found task"), results), not all(c.holds for c in results)
