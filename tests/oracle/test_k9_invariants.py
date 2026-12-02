"""The critical-path invariants (i) and (ii) and the group rule (oracle/invariants.py) hold on the
fixture, and each planted breach is caught."""

import copy
from typing import Any

import pytest

from oracle.fixture import fixture, work_of
from oracle.invariants import check


def _planted(change) -> list[str]:  # type: ignore[no-untyped-def]
    state, zones, data = fixture()
    planted = copy.deepcopy(data)
    change({t["id"]: t for t in planted["tasks"]})
    return check(planted, work_of(state, zones, planted))


def test_k9_the_fixture_holds_both_invariants_and_the_group_rule() -> None:
    state, zones, data = fixture()
    assert check(data, work_of(state, zones, data)) == []


def _flip(t: dict[str, Any]) -> None:
    t["qm4gpp99"]["critical"] = True


def _start_late(t: dict[str, Any]) -> None:
    t["24z3375t"]["start"] = "2026-11-17T21:00:00Z"


def _resume_late(t: dict[str, Any]) -> None:
    t["j8x8j1cf"]["finish"] = "2026-11-16T19:00:00Z"


def _group(t: dict[str, Any]) -> None:
    t["hnc9x8q1"]["critical"] = False


def _after_done(t: dict[str, Any]) -> None:
    t["f84kdjss"]["dependencies"] = [{"predecessor": "d370knsv", "lagHours": 10}]
    t["f84kdjss"]["startNoEarlierThan"] = None
    t["f84kdjss"]["start"] = "2026-11-16T17:00:00Z"


def _one_slot_after_driven_start(t: dict[str, Any]) -> None:
    # vzqq7f7r's latest predecessor, s45tvwmk, finishes at 2026-11-18T20:00:00Z, a working slot of the agents.
    t["vzqq7f7r"]["start"] = "2026-11-18T20:15:00Z"


@pytest.mark.parametrize("change, expected", [
    (_flip, "(i) qm4gpp99"),
    (_one_slot_after_driven_start, "(ii) vzqq7f7r"),
    (_start_late, "(ii) 24z3375t"),
    (_resume_late, "(ii) j8x8j1cf"),
    (_group, "group hnc9x8q1"),
    (_after_done, "(ii) f84kdjss"),
])
def test_k9_plants_are_caught(change, expected: str) -> None:  # type: ignore[no-untyped-def]
    assert any(p.startswith(expected) for p in _planted(change))


def test_k9_control_a_start_at_a_done_predecessors_finish_plus_lag_is_accepted() -> None:
    def at_lag(t: dict[str, Any]) -> None:
        _after_done(t)
        t["f84kdjss"]["start"] = "2026-11-16T16:00:00Z"
    assert not any(p.startswith("(ii) f84kdjss") for p in _planted(at_lag))
