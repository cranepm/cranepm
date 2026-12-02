"""The leveled-schedule oracle: the rules below, checked on an exported data file written from a
schedule that levels resources. It reads the file's own values and the State's
inputs, and imports nothing from `cranepm.engine`; working time comes from `oracle.worktime`.

- Placement: every open task is placed; a task works exactly its hours (its
  remaining hours when in progress) in slots where its resources are available, starting no
  earlier than the data date or, not started, its start-no-earlier-than date. A task in progress
  is placed from the data date on: its resume is its finish less its
  remaining working slots.
- Precedence: each open task starts no earlier than each predecessor's finish plus lag, counted
  on its own working slots, passing through cancelled predecessors.
- Capacity: no resource holds more than its capacity in any slot. A task holds its owner, and
  its category when that is held one at a time, from its start (or resume) to its finish,
  pauses included; a milestone holds nothing. The human's own task takes the whole of the
  human's capacity and attended agent work its attended share of it.
- Invariant (i): a task is critical exactly when its total float, in its working slots from
  finish to late finish, is zero or less.
- Invariant (ii), resource links included: every critical open task starts
  or resumes at a fixed time (the data date, its start-no-earlier-than date when not started, a
  done predecessor's finish plus lag), at the first slot where it can work at or after a
  predecessor's finish plus lag, or at the first slot where it can work after another task
  sharing a resource with it finishes. The links are derived here from the file's dates and the
  State's owners and categories, never read from the engine.
- Group rule: a group is critical when any task beneath it is.
"""

from datetime import datetime, tzinfo
from typing import Any, Mapping

from cranepm.domain.model import State

from oracle.recompute import Network
from oracle.worktime import QUARTER, WorkTime, grid_ceil

ATTENDED_WITH = "human"


def _t(text: str) -> datetime:
    return datetime.fromisoformat(text.replace("Z", "+00:00"))


def placed(row: Mapping[str, Any]) -> bool:
    return row["start"] is not None and row["finish"] is not None


def _slots(hours: float) -> int:
    return round(hours * 4)


class Leveled:
    """A data file read with its State: each open task's begin (start, or resume when in progress)
    and finish, and the resources each task holds."""

    def __init__(self, data: Mapping[str, Any], state: State, zones: Mapping[str, tzinfo]) -> None:
        self.data = data
        self.dd = grid_ceil(_t(data["dataDate"]))
        self.net = Network(state, _t(data["dataDate"]), zones)
        self.rows = {t["id"]: t for t in data["tasks"]}
        self.capacity = {r.id: float(r.capacity) for r in state.resources}
        share = next((r.attended_share for r in state.resources if r.id == ATTENDED_WITH), 0.5)
        held = {c.name for c in state.categories if c.one_at_a_time}
        category = {p.id: p.category for p in state.projects}
        for name in held:
            self.capacity[f"category:{name}"] = 1
        self.holds: dict[str, dict[str, float]] = {}
        for t in state.tasks:
            row = self.rows.get(t.id)
            if row is None or row["status"] in ("done", "cancelled") or self.work(t.id) == 0 or not placed(row):
                continue
            c = category[state.project_of[t.id]]
            holds = {t.owner: 1.0}
            if t.attended and t.owner != ATTENDED_WITH:
                holds[ATTENDED_WITH] = share
            if c in held:
                holds[f"category:{c}"] = 1.0
            self.holds[t.id] = holds

    def work(self, ident: str) -> int:
        row = self.rows[ident]
        return _slots(row["remainingHours"] if row["status"] == "in_progress" else row["hours"])

    def begin(self, ident: str) -> datetime:
        row = self.rows[ident]
        if row["status"] == "in_progress":
            work = self.work(ident)
            return self.net.work[ident].retreat(_t(row["finish"]), work) if work else _t(row["finish"])
        return _t(row["start"])

    def open_ids(self) -> list[str]:
        return [s for s in self.net.task_ids if self.rows[s]["status"] in ("not_started", "in_progress")]

    def bounds(self, ident: str) -> list[datetime]:
        """Each predecessor's finish plus lag on this task's working slots, through cancelled ones."""
        w = self.net.work

        def through(into: WorkTime, p: str, lag: int) -> list[datetime]:
            row = self.rows[p]
            if row["status"] == "cancelled":
                return [into.advance(x, lag) for q, l2 in self.net.preds[p].items() for x in through(w[p], q, l2)]
            return [into.advance(_t(row["finish"]), lag)]

        return [x for p, lag in self.net.preds[ident].items() for x in through(w[ident], p, lag)]


def placement_breaches(data: Mapping[str, Any], state: State, zones: Mapping[str, tzinfo]) -> list[str]:
    """Placement, precedence and capacity (module docstring); empty when all hold."""
    lv = Leveled(data, state, zones)
    out: list[str] = []
    for s in lv.open_ids():
        row, w = lv.rows[s], lv.net.work[s]
        if not placed(row):
            out.append(f"{s} is open but not placed")
            continue
        begin, finish, work = lv.begin(s), _t(row["finish"]), lv.work(s)
        if begin < lv.dd:
            out.append(f"{s} begins {begin:%Y-%m-%dT%H:%MZ}, before the data date")
        task = lv.net.task[s]
        if row["status"] == "not_started" and task.start_no_earlier_than is not None \
                and begin < grid_ceil(task.start_no_earlier_than):
            out.append(f"{s} begins before its start-no-earlier-than date")
        if work:
            if not w.is_slot_start(begin):
                out.append(f"{s} begins {begin:%Y-%m-%dT%H:%MZ}, outside its working time")
            if w.count(begin, finish) != work:
                out.append(f"{s} spans {w.count(begin, finish) / 4:g} working hours for {work / 4:g} h of work")
            if not w.is_slot_start(finish - QUARTER):
                out.append(f"{s} finishes {row['finish']}, not at the end of a working slot")
        elif begin != finish:
            out.append(f"{s} is a milestone spanning {row['start']} to {row['finish']}")
        for b in lv.bounds(s):
            if begin < b:
                out.append(f"{s} begins {begin:%Y-%m-%dT%H:%MZ} before a predecessor's finish plus lag {b:%Y-%m-%dT%H:%MZ}")
    use: dict[tuple[str, datetime], float] = {}
    for s, holds in lv.holds.items():
        t, end = lv.begin(s), _t(lv.rows[s]["finish"])
        while t < end:
            for key, demand in holds.items():
                use[(key, t)] = use.get((key, t), 0.0) + demand
            t += QUARTER
    over = sorted({key for (key, _), used in use.items() if used > lv.capacity[key]})
    out += [f"{key} holds more than its capacity {lv.capacity[key]:g}" for key in over]
    return out


def invariant_breaches(data: Mapping[str, Any], state: State, zones: Mapping[str, tzinfo]) -> list[str]:
    """Invariants (i) and (ii), resource links included, and the group rule (module docstring)."""
    lv = Leveled(data, state, zones)
    out: list[str] = []
    for s in lv.open_ids():
        row, w = lv.rows[s], lv.net.work[s]
        if not placed(row) or row["lateFinish"] is None:
            continue
        total_float = w.count(_t(row["finish"]), _t(row["lateFinish"]))
        if row["critical"] != (total_float <= 0):
            out.append(f"(i) {s}: total float {total_float / 4:g} h but critical {row['critical']}")
        if not row["critical"]:
            continue
        times = [lv.dd, *lv.bounds(s)]
        task = lv.net.task[s]
        if row["status"] == "not_started" and task.start_no_earlier_than is not None:
            times.append(grid_ceil(task.start_no_earlier_than))
        milestone = lv.work(s) == 0
        allowed = set(times) if milestone else {w.first_at_or_after(x) for x in times}
        for other, keys in lv.holds.items():
            if other != s and set(keys) & set(lv.holds.get(s, ())):
                allowed.add(w.first_at_or_after(_t(lv.rows[other]["finish"])))
        begin = lv.begin(s)
        if begin not in allowed:
            out.append(f"(ii) {s} ({row['status']}): begins {begin:%Y-%m-%dT%H:%MZ}, not at a fixed time, after a "
                       "predecessor or after a task sharing its resource")
    kids: dict[str, list[str]] = {}
    for t in data["tasks"]:
        if t["parent"]:
            kids.setdefault(t["parent"], []).append(t["id"])

    def below(x: str) -> list[str]:
        return [x] if lv.rows[x]["kind"] == "task" else [y for c in kids.get(x, []) for y in below(c)]

    for g, row in lv.rows.items():
        if row["kind"] != "group":
            continue
        live = [lv.rows[x]["critical"] for x in below(g) if lv.rows[x]["status"] != "cancelled"]
        if row["critical"] != any(live):
            out.append(f"group {g}: critical {row['critical']} but a task beneath critical is {any(live)}")
    return out
