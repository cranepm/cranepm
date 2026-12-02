"""The `cranepm health` text: what is wrong with the schedule, or about to be,
as the engine finds it, in the order `engine.health` gives, each task by its id with its title
beside it. Times are shown in the display zone, as `cranepm brief` shows them.

    HEALTH at <data date>, against baseline '<name>' (<id>), saved <when>
    LATE                                  <id>  <title>  <kind> deadline <when>
    WILL MISS: HARD DEADLINES             <id>  <title>  <h> h past its deadline <when>
    WILL MISS: SOFT DEADLINES             (the same)
    AT RISK: CRITICAL (NO FLOAT)          <id>  <title>  float <h> h, finish <when>
    AT RISK: UNDER <h> WORKING HOURS OF FLOAT  (the same)
    SLIPPED                               <id>  <title>  finish <a> -> <b> (+<h> h)
    BUDGETS                               <name>: <used> of <capacity> <unit>[, over by <x>]
    WEEKS: <HUMAN>'S HOURS ...            week of <Monday>: <category> <h> of <target> h, ...; <h> h free

A section with nothing in it says "none"; with no baseline saved, SLIPPED says so; with no budget
resource, BUDGETS says "none set". Archived tasks (`State.archived`) are left out of every section
that lists tasks, as the views leave them out, unless asked for with `archived`, and a last line says
how many were left out and the flag that shows them (cranepm/cli/brief.py's ARCHIVED_HINT); the
budgets and the weeks are totals of the schedule, which schedules archived work too, and stay as
computed, as the views show them.
"""

from datetime import tzinfo

from cranepm.cli.brief import archived_hint, hours, left_out, number, when
from cranepm.domain.model import Baseline, State
from cranepm.engine.health import Health
from cranepm.export.terms import human_name


def render(state: State, found: Health, baseline: Baseline | None, zone: tzinfo, archived: bool = False) -> str:
    """The health report as text, archived tasks left out unless `archived`."""
    schedule = found.schedule
    hidden = left_out(state, None, archived)
    dropped: set[str] = set()

    def shown(ids: tuple[str, ...]) -> list[str]:
        dropped.update(i for i in ids if i in hidden)
        return [i for i in ids if i not in hidden]

    titles = {t.id: t.title for t in state.tasks}
    deadlines = {t.id: t.deadline for t in state.tasks}
    against = ("no baseline saved" if baseline is None else
               f"against baseline {baseline.name!r} ({baseline.id}), saved {when(baseline.saved_at, zone)}")
    out = [f"HEALTH at {when(schedule.data_date, zone)}, {against}"]

    def section(title: str, lines: list[str], empty: str = "none") -> None:
        out.extend(["", title, *(f"- {line}" for line in lines)] if lines else ["", title, f"- {empty}"])

    def deadline(i: str) -> str:
        d = deadlines[i]
        assert d is not None
        return f"{d.kind.value} deadline {when(d.at, zone)}"

    def past(i: str) -> str:
        d = deadlines[i]
        assert d is not None
        return f"{i}  {titles[i]}  {hours(schedule.tasks[i].lateness_hours)} past its deadline {when(d.at, zone)}"

    section("LATE", [f"{i}  {titles[i]}  {deadline(i)}" for i in shown(found.late)])
    section("WILL MISS: HARD DEADLINES", [past(i) for i in shown(found.will_miss_hard)])
    section("WILL MISS: SOFT DEADLINES", [past(i) for i in shown(found.will_miss_soft)])
    def floating(i: str) -> str:
        return (f"{i}  {titles[i]}  float {hours(schedule.tasks[i].total_float_hours)}, "
                f"finish {when(schedule.tasks[i].finish, zone)}")

    section("AT RISK: CRITICAL (NO FLOAT)", [floating(i) for i in shown(found.critical)])
    section(f"AT RISK: UNDER {number(state.at_risk_float_hours)} WORKING HOURS OF FLOAT",
            [floating(i) for i in shown(found.at_risk)])
    if found.slipped is None:
        section("SLIPPED", [], "no baseline saved; save one with `cranepm baseline save <name>`, then `cranepm load`")
    else:
        section("SLIPPED", [_slipped(i, titles[i], found, zone) for i in shown(found.slipped)])
    units = {r.id: (r.name, r.unit) for r in state.resources}
    section("BUDGETS", [f"{units[b.resource][0]} ({b.resource}): {number(b.used)} of {b.capacity} "
                        f"{units[b.resource][1]}" + (f", over by {number(b.used - b.capacity)}" if b.over else "")
                        for b in found.budgets], "none set")
    targets = {c.name: c.weekly_target_hours for c in state.categories}
    weeks = []
    for w in found.weeks:
        named = sorted(set(w.categories) | {c for c, t in targets.items() if t})
        parts = [f"{c} {number(w.categories.get(c, 0))}" + (f" of {number(t)} h" if (t := targets.get(c)) else " h")
                 for c in named]
        weeks.append(f"week of {w.start.astimezone(zone).strftime('%a %Y-%m-%d')}: "
                     + (", ".join(parts) if parts else "no hours") + f"; {hours(w.free_hours)} free")
    section(f"WEEKS: {human_name(state).upper()}'S HOURS BY CATEGORY AGAINST ITS WEEKLY TARGET, AND THE HOURS FREE",
            weeks)
    out += archived_hint(len(dropped))
    return "\n".join(out) + "\n"


def _slipped(ident: str, title: str, found: Health, zone: tzinfo) -> str:
    t = found.schedule.tasks[ident]
    assert t.finish is not None and t.baseline_finish is not None
    later = (t.finish - t.baseline_finish).total_seconds() / 3600
    return f"{ident}  {title}  finish {when(t.baseline_finish, zone)} -> {when(t.finish, zone)} (+{number(later)} h)"
