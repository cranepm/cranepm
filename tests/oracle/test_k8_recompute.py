"""The independent recompute agrees with the hand-worked fixture, and catches planted errors."""

import copy

from oracle.fixture import fixture
from oracle.recompute import mismatches


def test_k8_the_recompute_matches_the_fixture() -> None:
    state, zones, data = fixture()
    assert mismatches(data, state, zones) == []


def test_k8_plant_a_flipped_critical_flag_and_a_shifted_late_finish_are_flagged() -> None:
    state, zones, data = fixture()
    planted = copy.deepcopy(data)
    by_slug = {t["id"]: t for t in planted["tasks"]}
    by_slug["qm4gpp99"]["critical"] = True
    by_slug["e3vnz0s7"]["lateFinish"] = "2026-11-19T17:00:00Z"
    flagged = sorted(m.split(":")[0] for m in mismatches(planted, state, zones))
    assert flagged == ["e3vnz0s7.lateFinish", "qm4gpp99.critical"]


def test_k8_plant_a_missing_binding_deadline_is_flagged() -> None:
    state, zones, data = fixture()
    planted = copy.deepcopy(data)
    next(t for t in planted["tasks"] if t["id"] == "f84kdjss")["bindingDeadline"] = None
    assert [m.split(":")[0] for m in mismatches(planted, state, zones)] == ["f84kdjss.bindingDeadline"]
