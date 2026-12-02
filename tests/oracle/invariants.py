"""The checker of the critical-path invariants on an exported data file.

(i) A task is critical exactly when its total float is zero or less.
(ii) Every critical task that has not started starts at a fixed time (the data date,
its start-no-earlier-than date, or a done predecessor's finish plus lag) or at the first
slot where it can work at or after a predecessor's finish plus lag; every critical task
in progress resumes at the first slot at or after the data date where its resources are
available. "Where it can work" is the task's own working slots: its owner's, and the
user's too for attended agent work; lag counts on the successor's working slots.
Group rule: float and criticality apply to tasks; a group is
critical when any task beneath it is.

The checker reads the file's own values, not a recompute. Working time per task comes
from the oracle (`oracle.worktime`); a dependency on a group applies to every task beneath
it, a group carries no constraint of its own, and cancelled predecessors pass
through.
"""

from datetime import datetime
from typing import Any, Mapping

from oracle.worktime import WorkTime, grid_ceil


def _t(text: str) -> datetime:
    return datetime.fromisoformat(text.replace("Z", "+00:00"))


def check(data: Mapping[str, Any], work: Mapping[str, WorkTime]) -> list[str]:
    """Every breach of (i), (ii) and the group rule in `data`; empty when all hold."""
    tasks = {t["id"]: t for t in data["tasks"]}
    kids: dict[str, list[str]] = {s: [] for s in tasks}
    for t in tasks.values():
        if t["parent"]:
            kids[t["parent"]].append(t["id"])
    task_ids = [s for s, t in tasks.items() if t["kind"] == "task"]
    dd = grid_ceil(_t(data["dataDate"]))

    def chain(slug: str) -> list[dict[str, Any]]:
        out, t = [], tasks[slug]
        while True:
            out.append(t)
            if not t["parent"]:
                return out
            t = tasks[t["parent"]]

    def below(slug: str) -> list[str]:
        return [slug] if tasks[slug]["kind"] == "task" else [x for c in kids[slug] for x in below(c)]

    preds: dict[str, dict[str, int]] = {s: {} for s in task_ids}
    for task_id in task_ids:
        for holder in chain(task_id):
            for dep in holder["dependencies"]:
                for p in below(dep["predecessor"]):
                    preds[task_id][p] = max(preds[task_id].get(p, 0), round(dep["lagHours"] * 4))

    def finishes_plus_lag(into: WorkTime, p: str, lag: int) -> list[datetime]:
        """A predecessor's finish plus lag, passing through cancelled predecessors."""
        t = tasks[p]
        if t["status"] == "cancelled":
            return [into.advance(x, lag) for q, l2 in preds[p].items() for x in finishes_plus_lag(work[p], q, l2)]
        return [into.advance(_t(t["finish"]), lag)]

    problems: list[str] = []
    for s in task_ids:
        t = tasks[s]
        if t["status"] in ("done", "cancelled"):
            continue
        w = work[s]
        total_float = w.count(_t(t["finish"]), _t(t["lateFinish"]))
        if t["critical"] != (total_float <= 0):
            problems.append(f"(i) {s}: total float {total_float / 4:g} h but critical {t['critical']}")
        if not t["critical"]:
            continue
        if t["status"] == "in_progress":
            resume = w.advance(dd, round(t["remainingHours"] * 4))
            if _t(t["finish"]) != resume:
                problems.append(f"(ii) {s} (in_progress): finish {t['finish']}, but resuming at the data date gives {resume}")
            continue
        times = [dd]
        snets = [_t(x["startNoEarlierThan"]) for x in chain(s) if x["startNoEarlierThan"]]
        if snets:
            times.append(grid_ceil(max(snets)))
        for p, lag in preds[s].items():
            times += finishes_plus_lag(w, p, lag)
        allowed = set(times) if t["milestone"] else {w.first_at_or_after(x) for x in times}
        if _t(t["start"]) not in allowed:
            shown = sorted(a.strftime("%Y-%m-%dT%H:%M:%SZ") for a in allowed)
            problems.append(f"(ii) {s} (not_started): start {t['start']} not in allowed {shown}")
    for p, k in kids.items():
        if tasks[p]["kind"] != "group":
            continue
        live = [tasks[x]["critical"] for x in below(p) if tasks[x]["status"] != "cancelled"]
        if tasks[p]["critical"] != any(live):
            problems.append(f"group {p}: critical {tasks[p]['critical']} but a task beneath critical is {any(live)}")
    return problems
