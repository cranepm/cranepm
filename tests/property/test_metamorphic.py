"""Metamorphic tests, on the PyJobShop scheduler.

Reordering the input does not change the output. Adding a task with ample float off the
critical path, using no resource another task uses, does not change any project's finish, when
both schedules are proven optimal (`PyJobShopScheduler.optimal`): a solve the work limit stops
short of optimal may stop at a different schedule once the model holds one more task.
"""

import json
import random
from dataclasses import replace
from typing import Any

from hypothesis import assume, given, strategies as st

from cranepm.domain.model import Resource, ResourceKind, State, Status, Task
from cranepm.engine.pyjobshop_scheduler import PyJobShopScheduler
from cranepm.export.writer import build_data_file, export_json, render
from property.networks import random_state

SEEDS = st.integers(min_value=0, max_value=2**32 - 1)


def shuffled(state: State, rng: random.Random) -> State:
    def mix(items: tuple[Any, ...]) -> tuple[Any, ...]:
        out = list(items)
        rng.shuffle(out)
        return tuple(out)

    tasks = tuple(replace(t, dependencies=mix(t.dependencies)) for t in state.tasks)
    return replace(state, projects=mix(state.projects), tasks=mix(tasks), groups=mix(state.groups),
                   resources=mix(state.resources), availabilities=mix(state.availabilities))


@given(SEEDS, st.integers(min_value=0, max_value=1000))
def test_reordering_the_input_does_not_change_the_output(seed: int, shuffle_seed: int) -> None:
    state, dd, zones = random_state(seed)
    other = shuffled(state, random.Random(shuffle_seed))
    assert export_json(other, PyJobShopScheduler().schedule(other, dd, zones)) == export_json(state, PyJobShopScheduler().schedule(state, dd, zones))


def _export_in_input_order(state: State, dd: Any, zones: Any) -> str:
    """A planted export that writes groups and tasks in the order the input lists them."""
    data = build_data_file(state, PyJobShopScheduler().schedule(state, dd, zones))
    position = {n.id: i for i, n in enumerate((*state.groups, *state.tasks))}
    data.tasks.sort(key=lambda t: position[t.id])
    return render(data)


def test_plant_an_export_in_input_order_fails_the_reordering_test() -> None:
    state, dd, zones = next((s, d, z) for s, d, z in map(random_state, range(100)) if len(s.tasks) >= 3)
    other = replace(state, tasks=tuple(reversed(state.tasks)))
    assert _export_in_input_order(other, dd, zones) != _export_in_input_order(state, dd, zones)


@given(SEEDS, st.integers(min_value=1, max_value=8))
def test_a_task_with_ample_float_off_the_critical_path_changes_no_project_finish(seed: int, quarters: int) -> None:
    # The added task holds a resource of its own, with the human's availability; the contract names only
    # the two roles as owners, so the finishes are read from the schedule itself.
    state, dd, zones = random_state(seed)
    first = PyJobShopScheduler()
    before = first.schedule(state, dd, zones)
    finishes = {pid: p.finish for pid, p in before.projects.items()}
    target = next((pid for pid, f in sorted(finishes.items()) if f is not None), None)
    assume(target is not None)
    extra = Task(f"{target[:2]}999999", target, "Extra", "Why.", "Done.", "code", Status.NOT_STARTED, "extra", hours=quarters / 4)
    own = replace(next(a for a in state.availabilities if a.resource_id == "human"), resource_id="extra")
    grown = replace(state, tasks=state.tasks + (extra,),
                    resources=state.resources + (Resource("extra", "Extra", ResourceKind.RENEWABLE, "hours", 1),),
                    availabilities=state.availabilities + (own,))
    second = PyJobShopScheduler()
    after = second.schedule(grown, dd, zones)
    added = after.tasks[extra.id].finish
    assume(added is not None and added < finishes[target])  # ample float: it ends before its project does
    assume(first.optimal and second.optimal)
    assert {pid: p.finish for pid, p in after.projects.items()} == finishes


def test_plant_the_same_task_on_the_humans_capacity_changes_a_project_finish() -> None:
    # Control for the test above: network 5, with the added quarter hour held by the human, whom other tasks
    # use, ends before its project does and still moves a project's finish.
    state, dd, zones = random_state(5)
    before = PyJobShopScheduler().schedule(state, dd, zones)
    finishes = {pid: p.finish for pid, p in before.projects.items()}
    target = next(pid for pid, f in sorted(finishes.items()) if f is not None)
    extra = Task(f"{target[:2]}999999", target, "Extra", "Why.", "Done.", "code", Status.NOT_STARTED, "human", hours=0.25)
    after = PyJobShopScheduler().schedule(replace(state, tasks=state.tasks + (extra,)), dd, zones)
    added = after.tasks[extra.id].finish
    assert added is not None and added < finishes[target]
    assert {pid: p.finish for pid, p in after.projects.items()} != finishes
