"""The estimator: the ratio of actual to estimated hours of done tasks, by task type and resource, weighted toward
recent work and toward no correction until the work counted earns one, and a new task's suggested estimate, its hours
corrected by that ratio, with the time its landing takes named apart.

An actual is one done task's type, its resource (its owner), when it finished, its estimated hours as written, its
effort, the time on task its records show (engine/time_on_task.py), or None when no record of its work was read, and
its landing's time, None for a task no landing records. Effort omits the landing: the landing is the machine's time,
the full check in its queue and the merge, not the worker's, so the ratio measures the work alone and the landing
stands beside it. A task counts toward a ratio when its estimate and its effort are both above zero: a task estimated
at no hours has no ratio, and an effort of none is a lone record, the work before it unseen, not work that took no
time. A task is landed when its landing's time was read.

- As of: the calibration is taken at an instant, its data date. A task finished after it is not yet done there.
- Weight: a task finished at the data date weighs 1, and its weight halves every half-life after, so recent work
  counts more than old work as estimates change.
- Classes: each task type on each resource, each resource across its types, and the whole plan.
- Observed: a class's weighted effort added over its weighted estimates added, so its tasks' hours, corrected, add up
  to the effort they took, which is what the schedule's dates add up. The median of its tasks' own ratios, unweighted,
  stands beside it, one long task moving it less.
- Effective count: a class's counted tasks' weights added, the work its observed ratio rests on.
- Ratio: credibility-weighted, z times the observed ratio plus 1 - z times its parent's ratio, z the effective count
  n over n + k, k the credibility tasks. A type on a resource's parent is its resource, a resource's the whole plan,
  and the plan's 1.0, no correction; so a class of no history takes its parent's ratio, and a plan of none suggests
  each estimate unchanged.
- Suggestion: a new task's hours times the ratio of the nearest class it falls in: its type on its resource, else
  its resource, else the plan. It falls on the scheduler's grid, the nearest slot, and is at least one slot, so a
  corrected task still holds its resource; a task of no hours, a milestone, stays one. Its landing is named apart,
  never added to its hours: the median landing time of the nearest class in that chain with a landed task.
- Backtest: the method run as of a cut-off, its ratios taken from the tasks finished by then, suggesting the hours of
  the counted tasks finished after it; their suggestions' error against their effort, beside their written
  estimates' error.

A pure function of the actuals: CranePM reads them from git and the plan, and nothing here writes an estimate.
"""

import math
import statistics
from collections import defaultdict
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from datetime import datetime

from cranepm.domain.model import SLOTS_PER_HOUR

HALF_LIFE_DAYS = 28.0  # the days after which a done task's weight halves, when the user sets none
CREDIBILITY_TASKS = 5.0  # k: the effective count at which a class's observed ratio and its parent's weigh alike
NO_CORRECTION = 1.0  # the ratio above the whole plan's: the estimate as written
SECONDS_PER_DAY = 86400


@dataclass(frozen=True)
class Actual:
    """One done task: its type, its resource, when it finished, its estimated hours as written, its effort, None when
    no record was read, and its landing's time, None when no landing was read."""

    type: str
    resource: str
    finished: datetime
    hours: float
    effort_hours: float | None
    landing_hours: float | None = None

    @property
    def counts(self) -> bool:
        """Whether it counts toward a ratio: its estimate and its effort both above zero."""
        return self.hours > 0 and self.effort_hours is not None and self.effort_hours > 0


@dataclass(frozen=True)
class Ratio:
    """A class's done tasks, those counted, their effective count, their estimates and their effort added, unweighted,
    their observed ratio, None when it counts none, its credibility-weighted ratio, and the median of their own
    ratios. Apart from them, its landed tasks and the median of their landings' times, None when it has none."""

    done: int
    counted: int
    effective: float
    hours: float
    effort_hours: float
    observed: float | None
    ratio: float
    median: float | None
    landed: int = 0
    landing_hours: float | None = None


@dataclass(frozen=True)
class Basis:
    """A class of the chain: a type on a resource, a resource across its types (type None), or the whole plan
    (both None)."""

    type: str | None
    resource: str | None
    ratio: Ratio


@dataclass(frozen=True)
class Calibration:
    """The ratios of each type on each resource, of each resource and of the whole plan, as of `now`, with the
    half-life and the credibility tasks they were taken with."""

    by_type: Mapping[tuple[str, str], Ratio]
    by_resource: Mapping[str, Ratio]
    plan: Ratio
    now: datetime
    half_life_days: float
    credibility_tasks: float

    def chain(self, type_: str, resource: str) -> list[Basis]:
        """The classes a new task of `type_` on `resource` falls in, nearest first: its type on its resource and its
        resource where they have done tasks, then the plan."""
        found = []
        own = self.by_type.get((type_, resource))
        if own is not None:
            found.append(Basis(type_, resource, own))
        pooled = self.by_resource.get(resource)
        if pooled is not None:
            found.append(Basis(None, resource, pooled))
        return [*found, Basis(None, None, self.plan)]

    def suggest(self, type_: str, resource: str, hours: float) -> tuple[float, Basis, Basis | None]:
        """A new task's suggested hours, the class whose ratio corrects them, and the class whose median landing is
        named apart, None when no class of its chain has a landed task; a task of no hours, a milestone, stays one."""
        chain = self.chain(type_, resource)
        landing = next((basis for basis in chain if basis.ratio.landing_hours is not None), None)
        if hours <= 0:
            return hours, chain[0], landing
        return on_the_grid(hours * chain[0].ratio.ratio), chain[0], landing


def on_the_grid(hours: float) -> float:
    """`hours` at the nearest slot of the scheduler's grid, and at least one slot."""
    return max(1, round(hours * SLOTS_PER_HOUR)) / SLOTS_PER_HOUR


def weight(actual: Actual, now: datetime, half_life_days: float) -> float:
    """A done task's weight as of `now`: 1 when it finished then, halving every `half_life_days` before."""
    age_days = (now - actual.finished).total_seconds() / SECONDS_PER_DAY
    return float(0.5 ** (age_days / half_life_days))


def calibrate(actuals: Iterable[Actual], now: datetime, half_life_days: float = HALF_LIFE_DAYS,
              credibility_tasks: float = CREDIBILITY_TASKS) -> Calibration:
    """The ratios of the `actuals` finished by `now`, by type on resource, by resource and over the plan."""
    by_type: dict[tuple[str, str], list[Actual]] = defaultdict(list)
    by_resource: dict[str, list[Actual]] = defaultdict(list)
    done = [actual for actual in actuals if actual.finished <= now]
    for actual in done:
        by_type[(actual.type, actual.resource)].append(actual)
        by_resource[actual.resource].append(actual)

    def ratio(of: list[Actual], parent: float) -> Ratio:
        return _ratio(of, parent, now, half_life_days, credibility_tasks)

    plan = ratio(done, NO_CORRECTION)
    resources = {r: ratio(v, plan.ratio) for r, v in sorted(by_resource.items())}
    types = {(t, r): ratio(v, resources[r].ratio) for (t, r), v in sorted(by_type.items())}
    return Calibration(types, resources, plan, now, half_life_days, credibility_tasks)


def _ratio(actuals: list[Actual], parent: float, now: datetime, half_life_days: float, k: float) -> Ratio:
    counted = [a for a in actuals if a.counts]
    weights = [weight(a, now, half_life_days) for a in counted]
    effective = sum(weights)
    weighted_hours = sum(w * a.hours for w, a in zip(weights, counted, strict=True))
    weighted_effort = sum(w * (a.effort_hours or 0) for w, a in zip(weights, counted, strict=True))
    observed = weighted_effort / weighted_hours if counted else None
    credibility = effective / (effective + k)
    own = [(a.effort_hours or 0) / a.hours for a in counted]
    landings = [a.landing_hours for a in actuals if a.landing_hours is not None]
    return Ratio(len(actuals), len(counted), effective, sum(a.hours for a in counted),
                 sum(a.effort_hours or 0 for a in counted), observed,
                 parent if observed is None else credibility * observed + (1 - credibility) * parent,
                 statistics.median(own) if own else None, len(landings),
                 statistics.median(landings) if landings else None)


@dataclass(frozen=True)
class Backtest:
    """The method as of `cutoff`: the counted tasks finished by then that its ratios rest on, and the counted tasks
    finished after it, their estimates as written, their suggestions and their effort, each added; and the median of
    each task's factor off, its larger hours over its smaller, for its estimate and for its suggestion."""

    cutoff: datetime
    trained: int
    tested: int
    estimated: float
    suggested: float
    effort_hours: float
    estimated_factor: float | None
    suggested_factor: float | None

    @property
    def estimated_error(self) -> float | None:
        """How far the tested tasks' estimates as written, added, are from their effort, as a share of it."""
        return abs(self.estimated - self.effort_hours) / self.effort_hours if self.tested else None

    @property
    def suggested_error(self) -> float | None:
        """How far the tested tasks' suggestions, added, are from their effort, as a share of it."""
        return abs(self.suggested - self.effort_hours) / self.effort_hours if self.tested else None


def backtest(actuals: Iterable[Actual], cutoff: datetime, half_life_days: float = HALF_LIFE_DAYS,
             credibility_tasks: float = CREDIBILITY_TASKS) -> Backtest:
    """Calibrate on the `actuals` finished by `cutoff` alone, and suggest each counted task finished after it from its
    type, its resource and its estimate as written."""
    every = list(actuals)
    calibration = calibrate(every, cutoff, half_life_days, credibility_tasks)
    tested = [a for a in every if a.counts and a.finished > cutoff]
    suggested = [calibration.suggest(a.type, a.resource, a.hours)[0] for a in tested]
    efforts = [a.effort_hours or 0 for a in tested]
    return Backtest(cutoff, calibration.plan.counted, len(tested), sum(a.hours for a in tested), sum(suggested),
                    sum(efforts), _median_factor([a.hours for a in tested], efforts),
                    _median_factor(suggested, efforts))


def _median_factor(predicted: list[float], effort: list[float]) -> float | None:
    """The median of each prediction's factor off its effort, its larger over its smaller; None for none."""
    logs = [abs(math.log(p / e)) for p, e in zip(predicted, effort, strict=True)]
    return math.exp(statistics.median(logs)) if logs else None
