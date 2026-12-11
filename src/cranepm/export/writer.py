"""Write the frontend data file (contract/dashboard-data.schema.json) from inputs and a schedule.

The export reads the domain's inputs and the engine's computed values and writes them into the
contract through models generated from the schema. Late, slipped, the task that held each task up
and the resource it waited for, each open task's lateness, each open task's segments, today, the
schedule's span, the fixed blocks and each role's availability come from the engine, computed
once; slipped and the baseline finish compare against the baseline given, the most recently saved,
and with none every task's are empty. Each group and task is carried under its nearest project, by
its id and its kind; its parent is named only when it is a group. Each project but the root carries
its parent, a project or a group, which is always in the file. Archived nodes are hidden: every node the state holds as
archived (`State.archived`), an archived node and every project, group and task beneath it, is left
out, and a dependency on a node left out is dropped; its effect is already in the computed dates.

Output is deterministic: projects by id, groups and tasks by nearest project then natural id
order, each task's dependencies with those of its own nearest project first and then the others,
each group in natural id order (projects by id), fields in schema order, two-space indent and a
final newline. A field the schema does not require is written only when set, so a dependency's
hold carries no `resource` key.
"""

import json
from datetime import datetime
from typing import Any

from cranepm.domain.model import Baseline, Group, State, Task
from cranepm.engine.baseline import compare
from cranepm.engine.critical_path import natural_key
from cranepm.engine.schedule import Schedule, TaskSchedule
from cranepm.export import contract_models as cm
from cranepm.export.terms import HUMAN_ROLE, human_name, instant

def build_data_file(state: State, schedule: Schedule, baseline: Baseline | None = None) -> cm.DashboardDataJson:
    """The contract's data file for `state` as scheduled in `schedule`, compared against `baseline`."""
    if baseline is not None:
        schedule = compare(schedule, baseline)
    shown_projects = sorted((p for p in state.projects if p.id not in state.archived), key=lambda p: p.id)
    project_order = {p.id: i for i, p in enumerate(shown_projects)}
    nodes = sorted((n for n in (*state.groups, *state.tasks) if n.id not in state.archived),
                   key=lambda n: (project_order[state.project_of[n.id]], natural_key(n.id)))
    shown = {n.id: state.project_of[n.id] for n in nodes}
    return cm.DashboardDataJson(
        dataDate=cm.Instant(instant(schedule.data_date)),  # type: ignore[arg-type]
        humanName=human_name(state),
        baseline=None if baseline is None else cm.BaselineRef(name=baseline.name,
                                                              savedAt=cm.Instant(instant(baseline.saved_at))),  # type: ignore[arg-type]
        projects=[_project(p.id, p.title, p.goal if p.on_this_machine else None, p.category, p.parent, schedule) for p in shown_projects],
        tasks=[_group(n, schedule, shown) if isinstance(n, Group) else _task(n, schedule, shown) for n in nodes],
        today=[i for i in schedule.today if i in shown],
        scheduleSpan=cm.ScheduleSpan(start=cm.Instant(instant(schedule.weeks[0])),  # type: ignore[arg-type]
                                     end=cm.Instant(instant(schedule.weeks[1]))),  # type: ignore[arg-type]
        fixedBlocks=[cm.FixedBlock(title=b.title, resource=b.resource,  # type: ignore[arg-type]
                                   start=cm.Instant(instant(b.start)), end=cm.Instant(instant(b.end)))  # type: ignore[arg-type]
                     for b in schedule.fixed_blocks],
        availability=[cm.AvailabilityInterval(resource=i.resource,  # type: ignore[arg-type]
                                              start=cm.Instant(instant(i.start)), end=cm.Instant(instant(i.end)))  # type: ignore[arg-type]
                      for i in schedule.availability],
    )


def _project(pid: str, name: str, goal: str | None, category: str, parent: str | None,
             schedule: Schedule) -> cm.Project:
    rollup = schedule.projects[pid]
    return cm.Project(
        id=pid, name=name, goal=goal, category=category, parent=parent, complete=rollup.complete,
        start=_optional_instant(rollup.start), finish=_optional_instant(rollup.finish),
        percentComplete=rollup.percent_complete,
    )


def _group(group: Group, schedule: Schedule, shown: dict[str, str]) -> cm.Task:
    """A group's row: its values roll up from the tasks beneath it, and it carries no type, owner,
    criteria, constraint or remaining hours of its own."""
    computed = schedule.tasks[group.id]
    return cm.Task(
        id=group.id, kind="group", project=shown[group.id],  # type: ignore[arg-type]
        parent=group.parent if group.parent in shown else None, title=group.title,
        purpose=group.purpose, acceptanceCriteria=None, type=None,
        status=computed.status.value,  # type: ignore[arg-type]
        owner=None, attended=False, hours=computed.hours, remainingHours=None, deadline=None, startNoEarlierThan=None,
        dependencies=[], start=_optional_instant(computed.start), finish=_optional_instant(computed.finish),
        lateFinish=_optional_instant(computed.late_finish), bindingDeadline=None, heldUpBy=None,
        critical=computed.critical, late=False, lateHours=None, slipped=computed.slipped,
        baselineFinish=_optional_instant(computed.baseline_finish),
        milestone=computed.milestone, ready=computed.ready, percentComplete=computed.percent_complete, segments=[],
    )


def _task(task: Task, schedule: Schedule, shown: dict[str, str]) -> cm.Task:
    computed = schedule.tasks[task.id]
    project_id = shown[task.id]
    deadline = None
    if task.deadline is not None:
        deadline = cm.Deadline(at=cm.Instant(instant(task.deadline.at)), kind=task.deadline.kind.value)  # type: ignore[arg-type]
    return cm.Task(
        id=task.id, kind="task", project=project_id,  # type: ignore[arg-type]
        parent=task.parent if task.parent in shown else None, title=task.title,
        purpose=task.purpose, acceptanceCriteria=task.acceptance_criteria,
        type=task.type,  # type: ignore[arg-type]
        status=computed.status.value,  # type: ignore[arg-type]
        owner=task.owner,  # type: ignore[arg-type]
        attended=task.attended,
        hours=computed.hours,
        remainingHours=task.remaining_hours,  # type: ignore[arg-type]
        deadline=deadline,
        startNoEarlierThan=_optional_instant(task.start_no_earlier_than),
        dependencies=[cm.Dependency(predecessor=d.predecessor, lagHours=d.lag_hours)
                      for d in sorted(task.dependencies,
                                      key=lambda d: (shown.get(d.predecessor) != project_id,
                                                     natural_key(d.predecessor)))
                      if d.predecessor in shown],
        start=_optional_instant(computed.start), finish=_optional_instant(computed.finish),
        lateFinish=_optional_instant(computed.late_finish),
        bindingDeadline=computed.binding_deadline if computed.binding_deadline in shown else None,
        heldUpBy=_held_up_by(computed, shown),
        critical=computed.critical, late=computed.late, lateHours=computed.lateness_hours, slipped=computed.slipped,
        baselineFinish=_optional_instant(computed.baseline_finish),
        milestone=computed.milestone, ready=computed.ready, percentComplete=computed.percent_complete,
        segments=[cm.Segment(start=cm.Instant(instant(a)), end=cm.Instant(instant(b)))  # type: ignore[arg-type]
                  for a, b in computed.segments],
    )


def _held_up_by(computed: TaskSchedule, shown: dict[str, str]) -> cm.HeldUp | None:
    """The task that held this one up, and how, when it is in the file, with the resource it waited
    for when held by a resource."""
    held = computed.held_up_by
    if held is None or held.task not in shown:
        return None
    if held.resource is None:
        return cm.HeldUp(task=held.task, kind=held.by.value)  # type: ignore[arg-type]
    return cm.HeldUp(task=held.task, kind=held.by.value, resource=held.resource)  # type: ignore[arg-type]


def _optional_instant(value: datetime | None) -> cm.Instant | None:
    text = instant(value)
    return None if text is None else cm.Instant(text)


def render(data_file: cm.DashboardDataJson) -> str:
    """The data file as JSON text: whole numbers without a decimal point, so equal files are equal bytes."""
    return json.dumps(_whole_numbers(data_file.model_dump(mode="json", exclude_unset=True)), indent=2, ensure_ascii=False) + "\n"


def _whole_numbers(value: Any) -> Any:
    if isinstance(value, float) and value.is_integer():
        return int(value)
    if isinstance(value, dict):
        return {k: _whole_numbers(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_whole_numbers(v) for v in value]
    return value


def export_json(state: State, schedule: Schedule, baseline: Baseline | None = None) -> str:
    """Build and render the data file in one step."""
    return render(build_data_file(state, schedule, baseline))
