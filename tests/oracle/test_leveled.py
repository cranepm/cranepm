"""The leveled-schedule oracle holds on the fixture as the PyJobShop scheduler writes it, and catches each
planted breach."""

import copy
import json
from datetime import datetime
from typing import Any, Callable

import pytest

from cranepm.engine.pyjobshop_scheduler import PyJobShopScheduler
from cranepm.export.writer import export_json
from oracle.fixture import fixture
from oracle.leveled import invariant_breaches, placement_breaches

Change = Callable[[dict[str, dict[str, Any]]], None]


def _written() -> tuple[Any, Any, dict[str, Any]]:
    state, zones, data = fixture()
    dd = datetime.fromisoformat(data["dataDate"].replace("Z", "+00:00"))
    return state, zones, json.loads(export_json(state, PyJobShopScheduler().schedule(state, dd, zones)))


def _planted(change: Change) -> list[str]:
    state, zones, data = _written()
    planted = copy.deepcopy(data)
    change({t["id"]: t for t in planted["tasks"]})
    return placement_breaches(planted, state, zones) + invariant_breaches(planted, state, zones)


def test_the_scheduler_writes_the_fixture_as_hand_checked() -> None:
    _, _, data = fixture()
    assert _written()[2] == data


def test_the_fixture_holds_placement_and_the_invariants() -> None:
    state, zones, data = _written()
    assert placement_breaches(data, state, zones) == [] and invariant_breaches(data, state, zones) == []


def _overlap(t: dict[str, dict[str, Any]]) -> None:
    # kvksfbxw (the user, 8 h) moved onto wv0fmx0q's Monday morning, ignoring its predecessor.
    t["kvksfbxw"].update(start="2026-11-16T14:00:00Z", finish="2026-11-16T22:00:00Z")


def _unplaced(t: dict[str, dict[str, Any]]) -> None:
    t["qm4gpp99"].update(start=None, finish=None)


def _off_hours(t: dict[str, dict[str, Any]]) -> None:
    t["qm4gpp99"].update(start="2026-11-16T13:00:00Z", finish="2026-11-16T14:00:00Z")


def _too_short(t: dict[str, dict[str, Any]]) -> None:
    t["24z3375t"]["finish"] = "2026-11-19T15:00:00Z"


def _before_predecessor(t: dict[str, dict[str, Any]]) -> None:
    t["vzqq7f7r"].update(start="2026-11-18T14:00:00Z", finish="2026-11-18T20:00:00Z")


def _flip(t: dict[str, dict[str, Any]]) -> None:
    t["qm4gpp99"]["critical"] = True


def _critical_start_moved(t: dict[str, dict[str, Any]]) -> None:
    t["vzqq7f7r"].update(start="2026-11-18T20:15:00Z", finish="2026-11-19T18:15:00Z")


def _resumed_before_the_data_date(t: dict[str, dict[str, Any]]) -> None:
    t["j8x8j1cf"]["finish"] = "2026-11-13T18:00:00Z"


def _group(t: dict[str, dict[str, Any]]) -> None:
    t["hnc9x8q1"]["critical"] = False


@pytest.mark.parametrize("change, expected", [
    (_overlap, "human holds more than its capacity"),
    (_unplaced, "qm4gpp99 is open but not placed"),
    (_off_hours, "qm4gpp99 begins 2026-11-16T13:00Z, outside its working time"),
    (_too_short, "24z3375t spans"),
    (_before_predecessor, "vzqq7f7r begins 2026-11-18T14:00Z before a predecessor's finish"),
    (_flip, "(i) qm4gpp99"),
    (_critical_start_moved, "(ii) vzqq7f7r"),
    (_resumed_before_the_data_date, "j8x8j1cf begins"),
    (_group, "group hnc9x8q1"),
])
def test_each_planted_breach_is_caught(change: Change, expected: str) -> None:
    assert any(p.startswith(expected) for p in _planted(change))


def test_control_a_critical_task_starting_right_after_a_task_holding_its_resource_is_accepted() -> None:
    # s45tvwmk (the user) starts as kvksfbxw (the user) finishes: allowed by the resource link as by the dependency.
    assert not any(p.startswith("(ii) s45tvwmk") for p in _planted(lambda t: None))
