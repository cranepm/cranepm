"""`cranepm what-if <change> [then <change> ...]`: make proposed changes to a copy
of the data home's nodes, schedule the copy and the nodes as they are at one data date, and print what
moved (`engine.whatif`). Nothing is written: the data home and the store stay as they are.

Each change is written in the words of `cranepm add` or `cranepm edit`, and read by their own parser and
their own code (`cranepm.cli.edit`), so trying a change and making it read alike and cannot drift apart:

    cranepm what-if edit k7qdm3vx hours=40 then add task parent=pr0j3ct1 title="Referee report" hours=6 ...

A node a change adds takes an id drawn for this run only. The report, each task by its id with its
title beside it, in the display zone:

    WHAT IF at <data date>: <the changes as given>
    FINISH DATES       <id>  <title>  <before> -> <after> (<+/-h> h), or: added, finish <after>
    NEWLY WILL MISS    <id>  <title>  <h> h past its <kind> deadline <when>
    WEEKLY HOURS       week of <Monday>: <category> <before> -> <after> h, ..., free <before> -> <after> h

A section with nothing in it says "none". A week one schedule does not reach, as it ends before it,
shows its free hours there as "not scheduled".
"""

import argparse
from collections.abc import Sequence
from datetime import tzinfo
from typing import Any

from cranepm.cli.brief import hours, number, when
from cranepm.cli.edit import with_added, with_edited
from cranepm.cli.inputs import InputError
from cranepm.domain.model import State
from cranepm.engine.whatif import WhatIf

JOIN = "then"
VERBS = ("add", "edit")


def changes(words: Sequence[str], parser: argparse.ArgumentParser) -> list[argparse.Namespace]:
    """The changes in `words`, split at each `then`, each parsed by `parser`, CranePM's own, as `cranepm add` or
    `cranepm edit` parses it. What-if's own options (`--data-home`, `--data-date`) are its own wherever they
    stand, so a change carries only its words."""
    found: list[list[str]] = [[]]
    for word in words:
        if word == JOIN:
            found.append([])
        else:
            found[-1].append(word)
    parsed = []
    for change in found:
        if not change or change[0] not in VERBS:
            shown = " ".join(change) or "nothing"
            raise InputError(f"each change is `add <kind> field=value ...` or `edit <id> field=value ...`, "
                             f"joined by `{JOIN}`; got {shown!r}")
        parsed.append(parser.parse_args(change))
    return parsed


def changed(records: list[dict[str, Any]], made: Sequence[argparse.Namespace], taken: set[str],
            where: str) -> list[dict[str, Any]]:
    """`records` with each change made in turn, as `cranepm add` and `cranepm edit` make it, nothing written."""
    for change in made:
        if change.command == "add":
            records, _ = with_added(records, change.kind, change.fields, taken)
        else:
            records, _, _ = with_edited(records, change.id, change.fields, where)
    return records


def render(words: Sequence[str], before: State, after: State, moved: WhatIf, zone: tzinfo) -> str:
    """The what-if report as text."""
    titles = {t.id: t.title for t in (*before.tasks, *after.tasks)}
    deadlines = {t.id: t.deadline for t in after.tasks}
    out = [f"WHAT IF at {when(moved.after.data_date, zone)}: {' '.join(words)}"]

    def section(title: str, lines: list[str]) -> None:
        out.extend(["", title, *(f"- {line}" for line in lines or ["none"])])

    finishes = []
    for f in moved.finishes:
        if f.before is None:
            finishes.append(f"{f.task}  {titles[f.task]}  added, finish {when(f.after, zone)}")
            continue
        shift = "" if f.after is None else f" ({(f.after - f.before).total_seconds() / 3600:+g} h)"
        finishes.append(f"{f.task}  {titles[f.task]}  {when(f.before, zone)} -> {when(f.after, zone)}{shift}")
    section("FINISH DATES", finishes)
    missing = []
    for i in moved.newly_will_miss:
        d = deadlines[i]
        assert d is not None
        missing.append(f"{i}  {titles[i]}  {hours(moved.after.tasks[i].lateness_hours)} past its {d.kind.value} "
                       f"deadline {when(d.at, zone)}")
    section("NEWLY WILL MISS", missing)
    weeks = []
    for w in moved.weeks:
        parts = [f"{c} {number(a)} -> {number(b)} h" for c, (a, b) in w.categories.items()]
        if w.free[0] != w.free[1]:
            parts.append("free " + " -> ".join("not scheduled" if f is None else number(f) for f in w.free) + " h")
        weeks.append(f"week of {w.start.astimezone(zone).strftime('%a %Y-%m-%d')}: " + ", ".join(parts))
    section("WEEKLY HOURS", weeks)
    return "\n".join(out) + "\n"
