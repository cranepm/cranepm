"""Metamorphic tests, on the PyJobShop scheduler.

Reordering the input does not change the output. Adding a task with ample float off the
critical path, using no resource another task uses, keeps the other tasks placed as well as
before, when both schedules are proven optimal (`PyJobShopScheduler.optimal`): every tier's value
is the same, the finish tier's raised by the added task's own end alone. A solve the work limit
stops short of optimal may stop at a worse schedule once the model holds one more task. The
objective has ties: schedules whose finishes sum the same are equally good, and with one more
task in the model the solver may return another of them, with other project finishes.
"""

import json
import random
from dataclasses import replace
from typing import Any

import pytest
from hypothesis import assume, strategies as st

from cranepm.domain.model import Resource, ResourceKind, State, Status, Task
from cranepm.engine.pyjobshop_scheduler import PyJobShopScheduler
from cranepm.engine.slots import slot_ceil, slot_floor
from cranepm.export.writer import build_data_file, export_json, render
from property.networks import random_state
from property.parts import given_in_parts


def shuffled(state: State, rng: random.Random) -> State:
    def mix(items: tuple[Any, ...]) -> tuple[Any, ...]:
        out = list(items)
        rng.shuffle(out)
        return tuple(out)

    tasks = tuple(replace(t, dependencies=mix(t.dependencies)) for t in state.tasks)
    return replace(state, projects=mix(state.projects), tasks=mix(tasks), groups=mix(state.groups),
                   resources=mix(state.resources), availabilities=mix(state.availabilities))


@given_in_parts(st.integers(min_value=0, max_value=1000))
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


def _tier_values(scheduler: PyJobShopScheduler) -> dict[str, int]:
    """Each tier's value in the solve the last run's schedule came from (`PyJobShopScheduler`)."""
    return {st.tier: st.value for st in (scheduler.proving or scheduler.stages)}


def _grown_by_one_task(seed: int, quarters: int, owner: str) -> tuple[PyJobShopScheduler, PyJobShopScheduler, int] | None:
    """Network `seed` solved, then solved again with a task of `quarters` quarter hours, held by `owner`, added to its
    first project with a finish; the owner `extra` is a resource of the task's own, with the human's availability.
    Returns the two schedulers and the added task's end in the finish tier's slots, or None where the network has no
    project with a finish or the added task does not end before its project does (it has no ample float)."""
    state, dd, zones = random_state(seed)
    first = PyJobShopScheduler()
    projects = first.schedule(state, dd, zones).projects
    finished = sorted((pid, p.finish) for pid, p in projects.items() if p.finish is not None)
    if not finished:
        return None
    target, due = finished[0]
    extra = Task(f"{target[:2]}999999", target, "Extra", "Why.", "Done.", "code", Status.NOT_STARTED, owner, hours=quarters / 4)
    own = replace(next(a for a in state.availabilities if a.resource_id == "human"), resource_id="extra")
    grown = replace(state, tasks=state.tasks + (extra,), **({} if owner != "extra" else {
        "resources": state.resources + (Resource("extra", "Extra", ResourceKind.RENEWABLE, "hours", 1),),
        "availabilities": state.availabilities + (own,)}))
    second = PyJobShopScheduler()
    added = second.schedule(grown, dd, zones).tasks[extra.id].finish
    if added is None or added >= due:
        return None
    return first, second, slot_floor(added) - slot_ceil(dd)


def _placed_as_well(first: PyJobShopScheduler, second: PyJobShopScheduler, end: int) -> bool:
    """Whether the second solve placed the other tasks as well as the first: every tier's value the same, the finish
    tier's raised by the added task's end alone."""
    return _tier_values(second) == {**_tier_values(first), "finish": _tier_values(first)["finish"] + end}


@given_in_parts(st.integers(min_value=1, max_value=8))
def test_a_task_with_ample_float_off_the_critical_path_keeps_the_other_tasks_placed_as_well(seed: int, quarters: int) -> None:
    # The contract names only the two roles as owners, so the tiers are read from the schedulers themselves.
    grown = _grown_by_one_task(seed, quarters, "extra")
    assume(grown is not None and grown[0].optimal and grown[1].optimal)
    assert grown is not None and _placed_as_well(*grown)


@pytest.mark.parametrize("seed", [7626, 453462, 536872248])
def test_the_property_holds_where_an_equally_good_schedule_moved_a_project_finish(seed: int) -> None:
    # make deep's networks 7626, 453462 and 536872248, each with a half hour added on a resource of its own: both solves
    # proven optimal, the second returned another of the equally good placements of the other tasks, which moved a
    # project's finish (7626's pb000000 from 2027-02-09T15:00Z to 15:30Z).
    grown = _grown_by_one_task(seed, 2, "extra")
    assert grown is not None and grown[0].optimal and grown[1].optimal
    assert _placed_as_well(*grown)


def test_plant_the_same_task_on_the_humans_capacity_places_the_other_tasks_worse() -> None:
    # Control for the property above: network 5, with the added quarter hour held by the human, whom other tasks use,
    # ends before its project does, both solves proven optimal, and the other tasks' finishes sum one slot later.
    grown = _grown_by_one_task(5, 1, "human")
    assert grown is not None and grown[0].optimal and grown[1].optimal
    first, second, end = grown
    assert _tier_values(second)["finish"] - end == _tier_values(first)["finish"] + 1
