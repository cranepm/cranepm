"""`cranepm diff <rev-a> <rev-b>`: what a change to the inputs did to the network and the schedule.

Both revisions of the data home are scheduled at the same data date. The report lists,
section by section and each in id order, only what differs; identical revisions give
"no differences". Instants are written in UTC.

    TASKS ADDED / TASKS REMOVED      <id>  <title>      (groups and tasks)
    MOVED                            <id>  parent <a> -> <b>  /  project <a> -> <b>
    DEPENDENCIES ADDED / REMOVED     <predecessor> -> <successor>  lag <h> h
    LAG CHANGED                      <predecessor> -> <successor>  lag <a> h -> <b> h
    DATES                            <id>  start <a> -> <b>  finish <a> -> <b>   (only the dates that moved)
    CRITICAL                         <id>  <yes|no> -> <yes|no>
    BINDING DEADLINE                 <id>  <a> -> <b>
"""

from collections.abc import Iterable
from datetime import datetime

from cranepm.domain.model import State
from cranepm.engine.critical_path import natural_key
from cranepm.engine.schedule import Schedule


def _t(value: datetime | None) -> str:
    return "none" if value is None else value.strftime("%Y-%m-%dT%H:%M:%SZ")


def _n(value: float) -> str:
    text = f"{value:.2f}".rstrip("0").rstrip(".")
    return "0" if text == "-0" else text


def _yes(value: bool) -> str:
    return "yes" if value else "no"


def _ordered(ids: Iterable[str]) -> list[str]:
    return sorted(ids, key=natural_key)


def _edge_key(edge: tuple[str, str]) -> tuple[object, object]:
    return (natural_key(edge[0]), natural_key(edge[1]))


def compare(before: State, before_schedule: Schedule, after: State, after_schedule: Schedule) -> str:
    """The differences between two scheduled states, as text."""
    a_tasks = {n.id: n for n in (*before.groups, *before.tasks)}
    b_tasks = {n.id: n for n in (*after.groups, *after.tasks)}
    sections: list[tuple[str, list[str]]] = []

    sections.append(("TASKS ADDED", [f"{s}  {b_tasks[s].title}" for s in _ordered(b_tasks.keys() - a_tasks.keys())]))
    sections.append(("TASKS REMOVED", [f"{s}  {a_tasks[s].title}" for s in _ordered(a_tasks.keys() - b_tasks.keys())]))

    common = _ordered(a_tasks.keys() & b_tasks.keys())
    moved = []
    for s in common:
        a, b = a_tasks[s], b_tasks[s]
        if a.parent != b.parent:
            moved.append(f"{s}  parent {a.parent} -> {b.parent}")
        if before.project_of[s] != after.project_of[s]:
            moved.append(f"{s}  project {before.project_of[s]} -> {after.project_of[s]}")
    sections.append(("MOVED", moved))

    a_deps = {(d.predecessor, t.id): d.lag_hours for t in before.tasks for d in t.dependencies}
    b_deps = {(d.predecessor, t.id): d.lag_hours for t in after.tasks for d in t.dependencies}
    sections.append(("DEPENDENCIES ADDED", [f"{p} -> {s}  lag {_n(b_deps[(p, s)])} h"
                                            for p, s in sorted(b_deps.keys() - a_deps.keys(), key=_edge_key)]))
    sections.append(("DEPENDENCIES REMOVED", [f"{p} -> {s}  lag {_n(a_deps[(p, s)])} h"
                                              for p, s in sorted(a_deps.keys() - b_deps.keys(), key=_edge_key)]))
    sections.append(("LAG CHANGED", [f"{p} -> {s}  lag {_n(a_deps[(p, s)])} h -> {_n(b_deps[(p, s)])} h"
                                     for p, s in sorted(a_deps.keys() & b_deps.keys(), key=_edge_key)
                                     if a_deps[(p, s)] != b_deps[(p, s)]]))

    dates, critical, binding = [], [], []
    for s in common:
        was, now = before_schedule.tasks[s], after_schedule.tasks[s]
        moves = []
        if was.start != now.start:
            moves.append(f"start {_t(was.start)} -> {_t(now.start)}")
        if was.finish != now.finish:
            moves.append(f"finish {_t(was.finish)} -> {_t(now.finish)}")
        if moves:
            dates.append(f"{s}  " + "  ".join(moves))
        if was.critical != now.critical:
            critical.append(f"{s}  {_yes(was.critical)} -> {_yes(now.critical)}")
        if was.binding_deadline != now.binding_deadline:
            binding.append(f"{s}  {was.binding_deadline or 'none'} -> {now.binding_deadline or 'none'}")
    sections += [("DATES", dates), ("CRITICAL", critical), ("BINDING DEADLINE", binding)]

    shown = [(title, lines) for title, lines in sections if lines]
    if not shown:
        return "no differences\n"
    out: list[str] = []
    for title, lines in shown:
        out += ([""] if out else []) + [title] + [f"- {line}" for line in lines]
    return "\n".join(out) + "\n"
