"""Baselines: freeze a schedule's dates, and compare a schedule with a frozen copy.

A task has slipped when its scheduled finish is later than its finish in the baseline; a task the
baseline does not hold, or one with no finish in either, has not. Done tasks compare their actual
finish. Groups compare their rolled-up finish as tasks do. Nothing here reads a file or the clock:
the id, the name, the moment of saving and the data home's commit arrive as arguments.
"""

from dataclasses import replace
from datetime import datetime

from cranepm.domain.model import Baseline, BaselineDates
from cranepm.engine.schedule import Schedule


def freeze(schedule: Schedule, ident: str, name: str, saved_at: datetime, data_home_commit: str | None,
           inputs_changed_since_commit: bool) -> Baseline:
    """A frozen copy of `schedule`'s dates, with id `ident`, under `name`."""
    return Baseline(id=ident, name=name, saved_at=saved_at, data_date=schedule.data_date, data_home_commit=data_home_commit,
                    inputs_changed_since_commit=inputs_changed_since_commit,
                    tasks={i: BaselineDates(t.start, t.finish) for i, t in schedule.tasks.items()})


def compare(schedule: Schedule, baseline: Baseline) -> Schedule:
    """`schedule` with each task's baseline finish and whether it has slipped against `baseline`."""
    tasks = {}
    for ident, t in schedule.tasks.items():
        dates = baseline.tasks.get(ident)
        before = None if dates is None else dates.finish
        tasks[ident] = replace(t, baseline_finish=before,
                               slipped=before is not None and t.finish is not None and t.finish > before)
    return replace(schedule, tasks=tasks)
