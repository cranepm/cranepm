"""Health: what is wrong with a schedule, or about to be, read from the
values the engine already computed for it, never computed again.

- Late: an open task whose deadline, hard or soft, has passed (`TaskSchedule.late`), earliest
  deadline first.
- Will miss: an open task the schedule finishes past its deadline (`TaskSchedule.lateness_hours`
  above 0), a late task among them, as Today counts it; the hard deadlines apart from the soft
  ones, each most hours past first.
- At risk, under two headings: critical, an open task with no float (`TaskSchedule.critical`, total
  float zero or less), and then under the threshold, an open task whose total float, in working
  hours, is above zero and below the threshold (`State.at_risk_float_hours`); each least float first.
- Slipped: a task whose finish is later than in the compared baseline (`engine.baseline.compare`),
  most hours later first; None when no baseline is compared.
- Budgets: each budget resource's estimated use, every task's usage of it but the cancelled
  tasks', against its capacity; over when the use exceeds it.
- Weeks: the schedule's weeks with the human's hours (`Schedule.weekly`).
Lateness, late and float are set for open tasks alone, so done and cancelled tasks never appear.
Over-allocation is not reported: the scheduler never places work beyond a resource's capacity.
Ties fall to natural id order.
"""

from collections.abc import Callable, Iterable
from dataclasses import dataclass
from typing import Any

from cranepm.domain.model import Baseline, DeadlineKind, ResourceKind, State, Status
from cranepm.engine.baseline import compare
from cranepm.engine.critical_path import natural_key
from cranepm.engine.schedule import Schedule, WeekHours



@dataclass(frozen=True)
class BudgetUse:
    """A budget resource's estimated use against its capacity, in its unit."""

    resource: str
    used: float
    capacity: int

    @property
    def over(self) -> bool:
        return self.used > self.capacity


@dataclass(frozen=True)
class Health:
    """The tasks in each finding of health, by id, in the order the module docstring gives."""

    late: tuple[str, ...]
    will_miss_hard: tuple[str, ...]
    will_miss_soft: tuple[str, ...]
    critical: tuple[str, ...]
    at_risk: tuple[str, ...]
    slipped: tuple[str, ...] | None
    budgets: tuple[BudgetUse, ...]
    weeks: tuple[WeekHours, ...]
    schedule: Schedule


def health(state: State, schedule: Schedule, baseline: Baseline | None) -> Health:
    """The health of `schedule`, the schedule of `state`, compared against `baseline` when given."""
    if baseline is not None:
        schedule = compare(schedule, baseline)
    computed = {t.id: schedule.tasks[t.id] for t in state.tasks}
    deadlines = {t.id: d for t in state.tasks if (d := t.deadline) is not None}
    past = {i: h for i, c in computed.items() if (h := c.lateness_hours) is not None and h > 0}
    floats = {i: f for i, c in computed.items() if (f := c.total_float_hours) is not None}
    slips = {i: c.finish - c.baseline_finish for i, c in computed.items()
             if c.slipped and c.finish is not None and c.baseline_finish is not None}

    def ordered(ids: Iterable[str], key: Callable[[str], Any]) -> tuple[str, ...]:
        return tuple(sorted(ids, key=lambda i: (key(i), natural_key(i))))

    def missing(kind: DeadlineKind) -> tuple[str, ...]:
        return ordered((i for i in past if deadlines[i].kind is kind), lambda i: -past[i])

    budgets = tuple(BudgetUse(r.id, sum(u.amount for t in state.tasks if t.status is not Status.CANCELLED
                                        for u in t.usage if u.resource == r.id), r.capacity)
                    for r in state.resources if r.kind is ResourceKind.BUDGET)
    return Health(late=ordered((i for i, c in computed.items() if c.late), lambda i: deadlines[i].at),
                  will_miss_hard=missing(DeadlineKind.HARD), will_miss_soft=missing(DeadlineKind.SOFT),
                  critical=ordered((i for i in floats if computed[i].critical), floats.__getitem__),
                  at_risk=ordered((i for i in floats if not computed[i].critical
                                   and floats[i] < state.at_risk_float_hours), floats.__getitem__),
                  slipped=None if baseline is None else ordered(slips, lambda i: -slips[i]),
                  budgets=budgets, weeks=schedule.weekly, schedule=schedule)
