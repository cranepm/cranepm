"""The recompute oracle: an independent recompute of start, finish, late finish and critical.

It reads a domain State, a data date and the zones, and applies the scheduling rules
as contract/fixtures/README.md works them by hand: working time on the owner's
availability (and the user's too for attended agent work); done tasks keep their actual
dates; a task in progress resumes at the data date for its remaining hours; cancelled
tasks pass dependencies through; a dependency on a group is a dependency on every task
beneath it, and a group carries no constraint of its own; a forward and a backward pass
over the whole network, a final task anchored at its nearest project's finish (the latest
finish of the tasks beneath that project, each once, found here by walking every parent
link up from each task) or its deadline when earlier; total float in working
slots from finish to late finish, critical when zero or less; groups roll up.
The binding deadline of a task is the task whose own deadline sets its late finish,
directly or carried back from a successor; none when the project's finish sets it.
Among candidates the earliest wins; on equal instants a deadline beats the project's
finish, and between deadlines the id first in natural order wins.
It imports nothing from `cranepm.engine`.
"""

from datetime import datetime, timedelta, tzinfo
from typing import Any, Mapping

from cranepm.domain.model import State, Status

from oracle.worktime import UTC, WorkTime, build_worktime, grid_ceil, grid_floor

ATTENDED_WITH = "human"


def _iso(t: datetime | None) -> str | None:
    return None if t is None else t.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


class Network:
    """The tasks of a State with their expanded dependencies and working time."""

    def __init__(self, state: State, data_date: datetime, zones: Mapping[str, tzinfo]) -> None:
        self.state = state
        self.dd = grid_ceil(data_date)
        self.task = {t.id: t for t in state.tasks}
        self.parent_of = {**{g.id: g.parent for g in state.groups}, **{t.id: t.parent for t in state.tasks}}
        self.project_parent = {p.id: p.parent for p in state.projects}
        self.kids: dict[str, list[str]] = {g.id: [] for g in state.groups}
        for child, parent in self.parent_of.items():
            if parent in self.kids:
                self.kids[parent].append(child)
        self.task_ids = list(self.task)
        instants = [self.dd]
        for t in state.tasks:
            instants += [x for x in (t.actual_start, t.actual_finish, t.start_no_earlier_than) if x is not None]
            if t.deadline is not None:
                instants.append(t.deadline.at)
        lo, hi = min(instants) - timedelta(days=60), max(instants) + timedelta(days=500)
        own = {a.resource_id: build_worktime(a, zones[a.timezone], lo, hi) for a in state.availabilities}
        self.work: dict[str, WorkTime] = {}
        for s in self.task_ids:
            t = self.task[s]
            w = own[t.owner]
            if t.attended and t.owner != ATTENDED_WITH:
                w = w.intersect(own[ATTENDED_WITH])
            self.work[s] = w
        self.preds: dict[str, dict[str, int]] = {s: {} for s in self.task_ids}
        for task_id in self.task_ids:
            for dep in self.task[task_id].dependencies:
                for p in self.tasks_below(dep.predecessor):
                    lag = round(dep.lag_hours * 4)
                    self.preds[task_id][p] = max(self.preds[task_id].get(p, 0), lag)
        self.succs: dict[str, dict[str, int]] = {s: {} for s in self.task_ids}
        for s, ps in self.preds.items():
            for p, lag in ps.items():
                self.succs[p][s] = lag
        self.order = self._order()

    def nearest_project(self, ident: str) -> str:
        """The first project up the one line of parent links from a task or a group."""
        current = self.parent_of[ident]
        while current in self.parent_of:
            current = self.parent_of[current]
        return current

    def projects_above(self, ident: str) -> set[str]:
        """Every project above a task, up its one line of parent links."""
        found: set[str] = set()
        node: str | None = self.nearest_project(ident)
        while node is not None:
            if node in self.parent_of:
                node = self.parent_of[node]
            else:
                found.add(node)
                node = self.project_parent[node]
        return found

    def tasks_below(self, slug: str) -> list[str]:
        """A task itself, or every task beneath a group; none beneath an empty group."""
        if slug in self.task:
            return [slug]
        return [task_id for c in self.kids[slug] for task_id in self.tasks_below(c)]

    def _order(self) -> list[str]:
        done: list[str] = []
        state: dict[str, int] = {}

        def visit(s: str) -> None:
            if state.get(s) == 2:
                return
            if state.get(s) == 1:
                raise AssertionError(f"cycle through {s}")
            state[s] = 1
            for p in sorted(self.preds[s]):
                visit(p)
            state[s] = 2
            done.append(s)

        for s in sorted(self.task_ids):
            visit(s)
        return done

    def deadline(self, slug: str) -> tuple[datetime, str] | None:
        """The task's own deadline, with its id."""
        t = self.task[slug]
        return None if t.deadline is None else (grid_floor(t.deadline.at), t.id)

    def snet(self, slug: str) -> datetime | None:
        t = self.task[slug]
        return None if t.start_no_earlier_than is None else grid_ceil(t.start_no_earlier_than)


def _natural(slug: str) -> tuple[tuple[int, int, str], ...]:
    return tuple((0, int(part), "") if part.isdigit() else (1, 0, part) for part in slug.split("-"))


def _pick(candidates: list[tuple[datetime, str | None]]) -> tuple[datetime, str | None]:
    """Earliest instant; then a deadline before the project's finish (None); then natural slug order."""
    return min(candidates, key=lambda c: (c[0], c[1] is None, _natural(c[1]) if c[1] else ()))


def recompute(state: State, data_date: datetime, zones: Mapping[str, tzinfo]) -> dict[str, dict[str, Any]]:
    """slug -> {start, finish, lateFinish, critical} as the contract writes them, for every task."""
    n = Network(state, data_date, zones)
    T, W = n.task, n.work
    S: dict[str, datetime | None] = {}
    F: dict[str, datetime | None] = {}
    through: dict[str, datetime | None] = {}
    for s in n.order:
        t, w = T[s], W[s]
        bounds = []
        for p, lag in n.preds[s].items():
            before = through[p] if T[p].status is Status.CANCELLED else F[p]
            if before is not None:
                bounds.append(w.advance(before, lag))
        if t.status is Status.CANCELLED:
            through[s] = max(bounds) if bounds else None
            S[s] = F[s] = None
        elif t.status is Status.DONE:
            assert t.actual_start and t.actual_finish
            S[s], F[s] = grid_floor(t.actual_start), grid_ceil(t.actual_finish)
        elif t.status is Status.IN_PROGRESS:
            assert t.actual_start and t.remaining_hours is not None
            S[s], F[s] = t.actual_start, w.advance(n.dd, round(t.remaining_hours * 4))
        else:
            earliest = max([n.dd, *bounds] + ([n.snet(s)] if n.snet(s) else []))  # type: ignore[list-item]
            if t.hours == 0:
                S[s] = F[s] = earliest
            else:
                first = w.first_at_or_after(earliest)
                S[s], F[s] = first, w.advance(first, round(t.hours * 4))
    project_end: dict[str, datetime] = {}
    for s in n.task_ids:
        f = F[s]
        if f is not None:
            for pid in n.projects_above(s):
                project_end[pid] = max(project_end.get(pid, f), f)
    LF: dict[str, datetime | None] = {}
    LS: dict[str, datetime | None] = {}
    BD: dict[str, str | None] = {}
    back: dict[str, tuple[datetime, str | None] | None] = {}
    for s in reversed(n.order):
        t, w = T[s], W[s]
        bounds: list[tuple[datetime, str | None]] = []
        for q, lag in n.succs[s].items():
            if T[q].status is Status.DONE:
                continue
            if T[q].status is Status.CANCELLED:
                carried = back[q]
                if carried is not None:
                    bounds.append((W[q].retreat(carried[0], lag), carried[1]))
            elif LS[q] is not None:
                bounds.append((W[q].retreat(LS[q], lag), BD[q]))  # type: ignore[arg-type]
        BD[s] = None
        if t.status is Status.CANCELLED:
            back[s] = _pick(bounds) if bounds else None
            LF[s] = LS[s] = None
            continue
        if t.status is Status.DONE:
            LF[s] = LS[s] = None
            continue
        candidates = bounds or [(project_end[n.nearest_project(s)], None)]
        d = n.deadline(s)
        if d is not None:
            candidates = [*candidates, d]
        lf, BD[s] = _pick(candidates)
        if t.hours == 0 and t.status is Status.NOT_STARTED:
            LF[s] = LS[s] = lf
            continue
        lf = w.last_end_at_or_before(lf)
        work = t.remaining_hours if t.status is Status.IN_PROGRESS else t.hours
        assert work is not None
        LF[s], LS[s] = lf, w.retreat(lf, round(work * 4))
    out: dict[str, dict[str, Any]] = {}
    for s in n.task_ids:
        f, lf = F[s], LF[s]
        crit = f is not None and lf is not None and W[s].count(f, lf) <= 0
        out[s] = {"start": _iso(S[s]), "finish": _iso(f), "lateFinish": _iso(lf), "critical": crit,
                  "bindingDeadline": BD[s]}
    for p in n.kids:
        below = [out[x] for x in n.tasks_below(p) if T[x].status is not Status.CANCELLED]
        starts = [x["start"] for x in below if x["start"]]
        ends = [x["finish"] for x in below if x["finish"]]
        lates = [x["lateFinish"] for x in below if x["lateFinish"]]
        out[p] = {"start": min(starts) if starts else None, "finish": max(ends) if ends else None,
                  "lateFinish": max(lates) if lates else None, "critical": any(x["critical"] for x in below),
                  "bindingDeadline": None}
    return out


def mismatches(data: Mapping[str, Any], state: State, zones: Mapping[str, tzinfo]) -> list[str]:
    """Where an exported data file disagrees with the recompute on start, finish, lateFinish, critical or
    bindingDeadline (a binding task not in the file, its project archived, is written as null)."""
    dd = datetime.fromisoformat(data["dataDate"].replace("Z", "+00:00"))
    expected = recompute(state, dd, zones)
    in_file = {t["id"] for t in data["tasks"]}
    for values in expected.values():
        if values["bindingDeadline"] not in in_file:
            values["bindingDeadline"] = None
    found = []
    for t in data["tasks"]:
        for key in ("start", "finish", "lateFinish", "critical", "bindingDeadline"):
            if t[key] != expected[t["id"]][key]:
                found.append(f"{t['id']}.{key}: file {t[key]!r}, recomputed {expected[t['id']][key]!r}")
    return found
