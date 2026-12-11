"""The scheduler's objective, one term per tier, minimized in this order: hard-deadline lateness,
soft-deadline lateness, the shortfall of categories behind their weekly target, and each task's
finish. A new scheduling rule is a new term in `TIERS`, placed in its order.

- Lateness counts calendar slots past the deadline (a quarter of an hour each), so it is
  calendar hours times four; a deadline already passed counts from the deadline itself.
- Weekly targets: the week, the human's hours that count and the human's done hours in the week
  are counted as `engine.weeks` states, their one home. Shortfall is the target less
  the hours done in the data date's week and the hours placed in it from the data date on, never
  below zero; the objective weighs that week alone.
- Each task's finish, last, keeps work as early as it can be. Schedules whose finishes sum the
  same tie on it; the solver returns one of them, the same one for the same input
  (`engine.pyjobshop_scheduler`, Deterministic); which one, with the project finishes it sets, may
  differ once the model holds another task.
"""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import tzinfo

from ortools.sat.python.cp_model import LinearExpr, LinearExprT

from cranepm.domain.model import DeadlineKind
from cranepm.engine.slots import slot_floor
from cranepm.engine.translation import Translation
from cranepm.engine.weeks import QUARTERS, done_quarters, share, target_quarters, week_of

__all__ = ["TIERS", "Tier", "done_slots", "share", "target_quarters", "week_of", "weekly_shortfall"]

Term = Callable[[Translation, tzinfo], LinearExprT | None]


def hard_lateness(tr: Translation, zone: tzinfo) -> LinearExprT | None:
    """Calendar slots past each hard deadline, summed."""
    return _lateness(tr, DeadlineKind.HARD)


def soft_lateness(tr: Translation, zone: tzinfo) -> LinearExprT | None:
    """Calendar slots past each soft deadline, summed."""
    return _lateness(tr, DeadlineKind.SOFT)


def _lateness(tr: Translation, kind: DeadlineKind) -> LinearExprT | None:
    late = []
    for i in tr.open:
        deadline = tr.run.by_id[i].deadline
        if deadline is None or deadline.kind is not kind:
            continue
        due = slot_floor(deadline.at) - tr.dd
        slots = tr.model.new_int_var(0, tr.horizon + max(0, -due), f"late {i}")  # pragma: no mutate (a bound only: a wider one changes nothing)
        tr.model.add_max_equality(slots, [0, tr.tasks[i].end - due])
        late.append(slots)
    return LinearExpr.sum(late) if late else None


def weekly_shortfall(tr: Translation, zone: tzinfo) -> LinearExprT | None:
    """The human's quarter slots short of each category's weekly target in the data date's week, summed."""
    targets = {c.name: round(c.weekly_target_hours * 4) * QUARTERS for c in tr.run.state.categories
               if c.weekly_target_hours}
    human = tr.run.attended_with
    if not targets or human not in tr.run.resource_slots:
        return None
    week_start, week_end = week_of(tr.dd, zone)
    done = done_slots(tr, week_start)
    end = max(0, week_end - tr.dd)  # pragma: no mutate (equivalent: the data date lies in its own week, so this is never below 1)
    tables: dict[str, list[int]] = {}
    shortfalls = []
    for category, target in sorted(targets.items()):
        placed = []
        for i in tr.open:
            weight = target_quarters(tr.run.by_id[i], human, tr.attended_share)
            if tr.category_of[i] != category or weight == 0 or tr.work[i] == 0:
                continue
            slots = tr.run.task_slots[i]
            if slots.name not in tables:
                tables[slots.name] = [0]  # pragma: no mutate (equivalent: an offset common to the table cancels in through less before)
                for x in range(end):
                    tables[slots.name].append(tables[slots.name][-1] + slots.is_working(tr.dd + x))
            table, task = tables[slots.name], tr.tasks[i]
            in_week = table[-1]
            clamped = tr.model.new_int_var(0, end, f"week start {i}")
            tr.model.add_min_equality(clamped, [task.start, end])
            before = tr.model.new_int_var(0, in_week, f"week slots before {i}")
            tr.model.add_element(clamped, table, before)
            through = tr.model.new_int_var(0, in_week, f"week slots through {i}")
            tr.model.add_min_equality(through, [before + task.work, in_week])
            placed.append(weight * (through - before))
        short = tr.model.new_int_var(0, target, f"shortfall {category}")
        tr.model.add(short >= target - done.get(category, 0) - LinearExpr.sum(placed))
        shortfalls.append(short)
    return LinearExpr.sum(shortfalls)


def finishes(tr: Translation, zone: tzinfo) -> LinearExprT | None:
    """Every modelled task's end, and every lag's, summed: as early as each can be."""
    return LinearExpr.sum(tr.ends)


@dataclass(frozen=True)
class Tier:
    name: str
    term: Term


TIERS = (
    Tier("hard-deadline lateness", hard_lateness),
    Tier("soft-deadline lateness", soft_lateness),
    Tier("weekly-target shortfall", weekly_shortfall),
    Tier("finish", finishes),
)


def done_slots(tr: Translation, week_start: int) -> dict[str, int]:
    """The human's done quarter slots in the week before the data date, by category (`engine.weeks`)."""
    return done_quarters(tr.run, week_start)
