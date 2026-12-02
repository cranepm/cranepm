"""Contract tests: every file the export writes in
these tests validates against contract/dashboard-data.schema.json, and the validator
rejects planted errors, so a pass means something.
"""

import copy
import json
from dataclasses import replace
from datetime import datetime
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

import pytest
from jsonschema import Draft202012Validator

from cranepm.cli.datahome import read_data_home
from cranepm.cli.inputs import state_from_mapping
from cranepm.domain.model import Deadline, DeadlineKind, State
from cranepm.engine.baseline import freeze
from cranepm.engine.critical_path import CpmScheduler
from cranepm.engine.pyjobshop_scheduler import PyJobShopScheduler
from cranepm.export.writer import export_json
from datahome_builder import records, update_node, write_data_home, write_records
from scratch_governance import PAPER, fixture_home, scratch_governance
from scratch_governance import ROOT as FIXTURE_ROOT

ROOT = Path(__file__).resolve().parents[2]
SCHEMA = json.loads((ROOT / "contract" / "dashboard-data.schema.json").read_text())
FIXTURE_HOME = fixture_home()
DATA_DATE = datetime.fromisoformat("2026-11-16T14:00:00+00:00")
ZONES = {"America/New_York": ZoneInfo("America/New_York")}
VALIDATOR = Draft202012Validator(SCHEMA)


def exported(state: State) -> dict[str, Any]:
    text = export_json(state, CpmScheduler().schedule(state, DATA_DATE, ZONES))
    data: dict[str, Any] = json.loads(text)
    return data


def errors(data: dict[str, Any]) -> list[str]:
    return [e.message for e in VALIDATOR.iter_errors(data)]


WEEKDAYS = {d: [["09:00", "17:00"]] for d in ("mon", "tue", "wed", "thu", "fri")}
ARCHIVED_INPUTS: dict[str, Any] = {
    "categories": [{"name": "research"}, {"name": "admin"}],
    "task_types": [{"name": "code"}, {"name": "admin"}],
    "resources": [{"id": "human", "name": "Alex", "kind": "renewable", "unit": "hours", "capacity": 1,
                   "availability": {"timezone": "America/New_York", "weekly": WEEKDAYS}}],
    "nodes": [
        {"id": "aa000000", "kind": "project", "title": "A", "governance": scratch_governance("aa", [("why", "Why A.")]),
         "category": "research"},
        {"id": "9d000000", "kind": "project", "title": "Old", "governance": scratch_governance("old", [("why", "Why old.")]),
         "category": "admin", "archived": True},
        {"id": "9d000001", "kind": "task", "serves": ["it-holds"], "parent": "9d000000", "title": "Old work", "purpose": "P",
         "acceptance_criteria": "C", "type": "admin", "status": "not_started", "owner": "human", "hours": 4},
        {"id": "aa000001", "kind": "task", "serves": ["it-holds"], "parent": "aa000000", "title": "New work", "purpose": "P",
         "acceptance_criteria": "C", "type": "code", "status": "not_started", "owner": "human", "hours": 2,
         "dependencies": [{"predecessor": "9d000001", "lag_hours": 0}]},
    ],
}


def held(data: dict[str, Any]) -> dict[str, Any]:
    """The first task's `heldUpBy` in the file that holds one."""
    found: dict[str, Any] = next(t["heldUpBy"] for t in data["tasks"] if t["heldUpBy"] is not None)
    return found


def node(inputs: dict[str, Any], ident: str) -> dict[str, Any]:
    """The node `ident` among the inputs' nodes."""
    return next(n for n in inputs["nodes"] if n["id"] == ident)


def test_the_fixture_export_validates() -> None:
    assert errors(exported(read_data_home(FIXTURE_HOME))) == []


@pytest.mark.parametrize(
    ("plant", "expected"),
    [
        (lambda d: d["tasks"][0].pop("title"), "'title' is a required property"),
        (lambda d: d["tasks"][0].update(shortName="x"), "Additional properties are not allowed"),
        (lambda d: d["tasks"][0].update(start="2026-11-16T09:00:00"), "is not valid under any of the given schemas"),
        (lambda d: d.update(dataDate="2026-11-16T14:00:00+00:00"), "does not match"),
        (lambda d: d["tasks"][0].update(status="blocked"), "'blocked' is not one of"),
        (lambda d: d.pop("today"), "'today' is a required property"),
        (lambda d: d["tasks"][0].pop("bindingDeadline"), "'bindingDeadline' is a required property"),
        (lambda d: d["tasks"][0].update(kind="project"), "'project' is not one of"),
        (lambda d: next(t for t in d["tasks"] if t["kind"] == "group").update(owner="human"), "is not of type 'null'"),
        (lambda d: next(t for t in d["tasks"] if t["kind"] == "group").update(type="analysis"),
         "is not of type 'null'"),
        (lambda d: next(t for t in d["tasks"] if t["kind"] == "task").update(owner=None), "is not one of"),
        (lambda d: next(t for t in d["tasks"] if t["kind"] == "task").update(acceptanceCriteria=None),
         "is not of type 'string'"),
        (lambda d: d.pop("baseline"), "'baseline' is a required property"),
        (lambda d: d.update(baseline={"name": "plan"}), "is not valid under any of the given schemas"),
        (lambda d: d["tasks"][0].pop("heldUpBy"), "'heldUpBy' is a required property"),
        (lambda d: d["tasks"][0].update(heldUpBy="Review analysis"), "is not valid under any of the given schemas"),
        (lambda d: held(d).update(kind="calendar"), "is not valid under any of the given schemas"),
        (lambda d: held(d).pop("kind"), "is not valid under any of the given schemas"),
        (lambda d: held(d).update(why="lag"), "is not valid under any of the given schemas"),
        (lambda d: held(d).update(task="Review analysis"), "is not valid under any of the given schemas"),
        (lambda d: held(d).update(resource="human"), "is not valid under any of the given schemas"),
        (lambda d: held(d).update(kind="resource"), "is not valid under any of the given schemas"),
        (lambda d: held(d).update(kind="resource", resource="research"), "is not valid under any of the given schemas"),
        (lambda d: d.pop("scheduleSpan"), "'scheduleSpan' is a required property"),
        (lambda d: d["scheduleSpan"].update(end="2026-11-23"), "does not match"),
        (lambda d: d["tasks"][0].pop("lateHours"), "'lateHours' is a required property"),
        (lambda d: d["tasks"][0].update(lateHours=-1), "is not valid under any of the given schemas"),
        (lambda d: d["tasks"][0].update(lateHours=0.1), "is not valid under any of the given schemas"),
        (lambda d: next(t for t in d["tasks"] if t["kind"] == "group").update(lateHours=0), "is not of type 'null'"),
        (lambda d: d["tasks"][0].update(slipped="no"), "is not of type 'boolean'"),
        (lambda d: next(t for t in d["tasks"] if t["kind"] == "group").update(attended=True), "False was expected"),
        (lambda d: next(t for t in d["tasks"] if t["kind"] == "group").update(late=True), "False was expected"),
        (lambda d: d["projects"][0].pop("parent"), "'parent' is a required property"),
        (lambda d: d["projects"][0].update(parent="fx-1"), "does not match"),
    ],
)
def test_a_planted_error_in_an_export_fails_validation(plant: Any, expected: str) -> None:
    data = copy.deepcopy(exported(read_data_home(FIXTURE_HOME)))
    plant(data)
    found = errors(data)
    assert len(found) == 1 and expected in found[0], found


def test_archived_projects_are_left_out_and_their_links_dropped() -> None:
    data = exported(state_from_mapping(ARCHIVED_INPUTS))
    assert errors(data) == []
    assert [p["id"] for p in data["projects"]] == ["aa000000"]
    assert [t["id"] for t in data["tasks"]] == ["aa000001"]
    assert data["tasks"][0]["dependencies"] == []
    # The archived predecessor still holds the dependency in the schedule: aa000001 starts after 9d000001's 4 h.
    assert data["tasks"][0]["start"] == "2026-11-16T18:00:00Z"


def _project_node(ident: str, title: str, parent: str | None, archived: bool = False) -> dict[str, Any]:
    gov = scratch_governance(ident[:2], [("why", f"Why {title}.")])
    return {"id": ident, "kind": "project", "title": title, "governance": gov, "category": "research",
            **({"parent": parent} if parent else {}), **({"archived": True} if archived else {})}


def _work(ident: str, parent: str) -> dict[str, Any]:
    return {"id": ident, "kind": "task", "serves": ["it-holds"], "parent": parent, "title": f"Work {ident}",
            "purpose": "P", "acceptance_criteria": "C", "type": "code", "status": "not_started",
            "owner": "human", "hours": 2}


def test_each_project_carries_its_parent_in_the_file_and_one_beneath_an_archived_project_is_left_out() -> None:
    inputs = copy.deepcopy(ARCHIVED_INPUTS)
    inputs["nodes"] = [
        _project_node("r0000000", "Root", None),
        _project_node("a0000000", "Under the root", "r0000000"),
        {"id": "g0000000", "kind": "group", "title": "A group", "parent": "r0000000"},
        _work("g0000001", "g0000000"),
        _project_node("50000000", "Under the group", "g0000000"),
        {**_work("50000001", "50000000"), "status": "done", "actual_start": "2026-11-12T14:00:00Z",
         "actual_finish": "2026-11-12T16:00:00Z"},
        _project_node("0d000000", "Old", "r0000000", archived=True),
        _project_node("c0000000", "Under the old", "0d000000"),
    ]
    data = exported(state_from_mapping(inputs))
    assert errors(data) == []
    assert {p["id"]: p["parent"] for p in data["projects"]} == {
        "r0000000": None, "a0000000": "r0000000", "50000000": "g0000000"}
    # The root's two tasks are 2 h each, the one under the group's project done: half the work is done.
    assert {p["id"]: p["percentComplete"] for p in data["projects"]}["r0000000"] == 50


def test_a_live_subtree_beneath_an_archived_project_or_group_is_hidden_with_it(tmp_path: Path) -> None:
    """A node beneath an archived node is archived with it, so the dashboard file holds none of the whole
    subtree: the sub-project, its group and its tasks, and a project under an archived group; a
    dependency on a task in it is dropped. The plant, nothing archived, shows them all."""
    home = write_data_home(tmp_path / "home")
    beneath_project = ["9b000000", "9c000000", "9c000001", "9b000001"]
    beneath_group = ["9h000000", "9h000001"]
    added = [
        _project_node("9a000000", "Old line", FIXTURE_ROOT),
        _project_node("9b000000", "Live under the old line", "9a000000"),
        {"id": "9c000000", "kind": "group", "title": "Its group", "parent": "9b000000"},
        _work("9c000001", "9c000000"),
        _work("9b000001", "9b000000"),
        {"id": "9g000000", "kind": "group", "title": "Old group", "parent": PAPER},
        _project_node("9h000000", "Live under the old group", "9g000000"),
        _work("9h000001", "9h000000"),
        {**_work("9e000001", PAPER), "serves": ["contract-carries"],
         "dependencies": [{"predecessor": "9b000001"}]},
    ]
    write_records(home, [*records(home), *added])
    shown = exported(read_data_home(home))
    assert set(beneath_project + beneath_group) <= {p["id"] for p in shown["projects"]} | {
        t["id"] for t in shown["tasks"]}
    update_node(home, "9a000000", archived=True)
    update_node(home, "9g000000", archived=True)
    data = exported(read_data_home(home))
    assert errors(data) == []
    in_file = {p["id"] for p in data["projects"]} | {t["id"] for t in data["tasks"]}
    assert in_file.isdisjoint(["9a000000", "9g000000", *beneath_project, *beneath_group])
    assert next(t for t in data["tasks"] if t["id"] == "9e000001")["dependencies"] == []


def test_today_segments_and_held_up_by_are_the_engines_as_worked_by_hand() -> None:
    # contract/fixtures/README.md, "The task that held each task up" and "Segments and today".
    data = exported(read_data_home(FIXTURE_HOME))
    tasks = {t["id"]: t for t in data["tasks"]}
    assert data["today"] == ["j8x8j1cf", "qm4gpp99", "wv0fmx0q", "f84kdjss", "kvksfbxw"]
    assert tasks["kvksfbxw"]["segments"] == [{"start": "2026-11-16T20:00:00Z", "end": "2026-11-16T22:00:00Z"},
                                             {"start": "2026-11-17T14:00:00Z", "end": "2026-11-17T20:00:00Z"}]
    assert {i: t["heldUpBy"] for i, t in tasks.items() if t["heldUpBy"] is not None} == {
        i: {"task": by, "kind": "dependency"} for i, by in {
            "kvksfbxw": "j8x8j1cf", "s45tvwmk": "kvksfbxw", "e3vnz0s7": "s45tvwmk", "24z3375t": "kvksfbxw",
            "vzqq7f7r": "s45tvwmk", "z4h6m1d6": "vzqq7f7r", "yqkddq13": "z4h6m1d6"}.items()}
    assert data["baseline"] is None and data["fixedBlocks"] == []
    assert not any(t["late"] or t["slipped"] or t["attended"] or t["baselineFinish"] for t in data["tasks"])


def test_a_baseline_is_named_and_a_task_finishing_later_has_slipped_with_its_baseline_finish() -> None:
    state = read_data_home(FIXTURE_HOME)
    plan = freeze(CpmScheduler().schedule(state, DATA_DATE, ZONES), "k7qdm3vx", "plan", DATA_DATE, None,
                  False)
    grown = replace(state, tasks=tuple(replace(t, hours=12) if t.id == "s45tvwmk" else t for t in state.tasks))
    data = json.loads(export_json(grown, CpmScheduler().schedule(grown, DATA_DATE, ZONES), plan))
    assert errors(data) == []
    assert data["baseline"] == {"name": "plan", "savedAt": "2026-11-16T14:00:00Z"}
    tasks = {t["id"]: t for t in data["tasks"]}
    assert (tasks["s45tvwmk"]["slipped"], tasks["s45tvwmk"]["baselineFinish"], tasks["s45tvwmk"]["finish"]) == (
        True, "2026-11-18T20:00:00Z", "2026-11-19T16:00:00Z")
    assert (tasks["wv0fmx0q"]["slipped"], tasks["wv0fmx0q"]["baselineFinish"]) == (False, "2026-11-16T18:00:00Z")


def test_a_late_task_and_attended_agent_work_are_written_from_the_inputs_and_the_engine() -> None:
    state = read_data_home(FIXTURE_HOME)
    tube_due = Deadline(datetime.fromisoformat("2026-11-13T22:00:00+00:00"), DeadlineKind.SOFT)
    changed = replace(state, tasks=tuple(replace(t, deadline=tube_due) if t.id == "qm4gpp99" else
                                         replace(t, attended=True) if t.id == "24z3375t" else t for t in state.tasks))
    tasks = {t["id"]: t for t in exported(changed)["tasks"]}
    assert [i for i, t in tasks.items() if t["late"]] == ["qm4gpp99"]
    assert [i for i, t in tasks.items() if t["attended"]] == ["24z3375t"]
    # contract/fixtures/README.md, "Late, slipped and attended": f84kdjss finishes 17 h past its soft deadline.
    # qm4gpp99, due Friday 13 November 22:00Z, finishes Monday 16 November 15:00Z, 65 calendar hours later: late,
    # and it will miss its deadline too.
    assert {i: t["lateHours"] for i, t in tasks.items() if t["lateHours"]} == {"f84kdjss": 17, "qm4gpp99": 65}


def test_a_task_waiting_only_for_a_busy_resource_is_written_as_held_by_a_resource() -> None:
    # As the scheduler places them: aa000001 is shorter, so it goes first; aa000002 has no predecessor
    # and waits for the human, who works aa000001 until 13:00 New York, 18:00 UTC.
    inputs = copy.deepcopy(ARCHIVED_INPUTS)
    inputs["nodes"] = [node(inputs, "aa000000"), {**node(inputs, "aa000001"), "hours": 4, "dependencies": []},
                       {**node(inputs, "aa000001"), "id": "aa000002", "title": "Longer work", "hours": 8,
                        "dependencies": []}]
    state = state_from_mapping(inputs)
    data = json.loads(export_json(state, PyJobShopScheduler().schedule(state, DATA_DATE, ZONES)))
    assert errors(data) == []
    tasks = {t["id"]: t for t in data["tasks"]}
    assert (tasks["aa000001"]["heldUpBy"], tasks["aa000002"]["heldUpBy"]) == (
        None, {"task": "aa000001", "kind": "resource", "resource": "human"})
    assert tasks["aa000002"]["start"] == "2026-11-16T18:00:00Z"


def test_a_resource_hold_on_a_category_is_written_with_the_category_and_a_dependency_with_no_resource() -> None:
    # The research category held one at a time: aa000002, the agents', waits for the user's aa000001 to release it.
    inputs = copy.deepcopy(ARCHIVED_INPUTS)
    inputs["categories"] = [{"name": "research", "one_at_a_time": True}, {"name": "admin"}]
    agents = {"id": "agents", "name": "Agents", "kind": "renewable", "unit": "sessions", "capacity": 5,
              "availability": {"timezone": "America/New_York", "weekly": WEEKDAYS}}
    inputs["resources"] = [*inputs["resources"], agents]
    inputs["nodes"] = [node(inputs, "aa000000"), {**node(inputs, "aa000001"), "hours": 4, "dependencies": []},
                       {**node(inputs, "aa000001"), "id": "aa000002", "title": "Agents' work", "hours": 8,
                        "owner": "agents", "dependencies": []},
                       {**node(inputs, "aa000001"), "id": "aa000003", "title": "After", "hours": 1,
                        "dependencies": [{"predecessor": "aa000002", "lag_hours": 0}]}]
    state = state_from_mapping(inputs)
    text = export_json(state, PyJobShopScheduler().schedule(state, DATA_DATE, ZONES))
    data = json.loads(text)
    assert errors(data) == []
    tasks = {t["id"]: t for t in data["tasks"]}
    assert tasks["aa000002"]["heldUpBy"] == {"task": "aa000001", "kind": "resource", "resource": "category:research"}
    assert tasks["aa000003"]["heldUpBy"] == {"task": "aa000002", "kind": "dependency"}
    assert '"resource": null' not in text


def test_the_file_carries_the_schedules_span_as_the_engine_computes_it() -> None:
    # contract/fixtures/README.md, "The schedule's span and availability".
    assert exported(read_data_home(FIXTURE_HOME))["scheduleSpan"] == {"start": "2026-11-16T05:00:00Z",
                                                                       "end": "2026-11-23T05:00:00Z"}


def test_a_done_task_carries_no_late_hours_though_it_finished_past_its_deadline() -> None:
    # A done task's finish is its actual one, not the schedule's: d370knsv, done Thursday 12 November 22:00Z, given a
    # deadline a day earlier, still carries null.
    state = read_data_home(FIXTURE_HOME)
    due = Deadline(datetime.fromisoformat("2026-11-11T22:00:00+00:00"), DeadlineKind.HARD)
    changed = replace(state, tasks=tuple(replace(t, deadline=due) if t.id == "d370knsv" else t for t in state.tasks))
    tasks = {t["id"]: t for t in exported(changed)["tasks"]}
    assert (tasks["d370knsv"]["status"], tasks["d370knsv"]["lateHours"]) == ("done", None)


def test_a_task_held_up_by_one_in_an_archived_project_is_written_as_held_by_none() -> None:
    data = exported(state_from_mapping(ARCHIVED_INPUTS))
    assert data["tasks"][0]["heldUpBy"] is None and data["tasks"][0]["start"] == "2026-11-16T18:00:00Z"


def test_remaining_hours_are_set_exactly_on_tasks_in_progress() -> None:
    """A group carries no remaining hours, and a task carries them exactly while in progress (schema, remainingHours)."""
    data = exported(read_data_home(FIXTURE_HOME))
    assert any(t["kind"] == "group" and t["status"] == "in_progress" for t in data["tasks"])
    for t in data["tasks"]:
        task_in_progress = t["kind"] == "task" and t["status"] == "in_progress"
        assert (t["remainingHours"] is not None) == task_in_progress, t["id"]


def test_dependencies_are_written_own_project_first_then_by_id_whatever_the_input_order() -> None:
    inputs = copy.deepcopy(ARCHIVED_INPUTS)
    node(inputs, "9d000000")["archived"] = False
    inputs["nodes"] += [
        {"id": "aa000002", "kind": "task", "serves": ["it-holds"], "parent": "aa000000", "title": "More", "purpose": "P",
         "acceptance_criteria": "C", "type": "code", "status": "not_started", "owner": "human", "hours": 1},
        {"id": "aa000010", "kind": "task", "serves": ["it-holds"], "parent": "aa000000", "title": "Last", "purpose": "P",
         "acceptance_criteria": "C", "type": "code", "status": "not_started", "owner": "human", "hours": 1,
         "dependencies": [{"predecessor": "9d000001", "lag_hours": 0}, {"predecessor": "aa000002", "lag_hours": 0},
                          {"predecessor": "aa000001", "lag_hours": 0}]},
    ]
    task = next(t for t in exported(state_from_mapping(inputs))["tasks"] if t["id"] == "aa000010")
    assert [d["predecessor"] for d in task["dependencies"]] == ["aa000001", "aa000002", "9d000001"]


def test_a_binding_deadline_in_an_archived_project_is_written_as_null() -> None:
    # aa000001 feeds 9d000001, whose hard deadline Mon 15:00Z binds; 9d000001's project is archived, so it is not
    # in the file.
    inputs = copy.deepcopy(ARCHIVED_INPUTS)
    old, new = node(inputs, "9d000001"), node(inputs, "aa000001")
    old["dependencies"] = [{"predecessor": "aa000001", "lag_hours": 0}]
    old["deadline"] = {"at": "2026-11-16T15:00:00Z", "kind": "hard"}
    new.pop("dependencies")
    state = state_from_mapping(inputs)
    computed = CpmScheduler().schedule(state, DATA_DATE, ZONES)
    assert computed.tasks["aa000001"].binding_deadline == "9d000001"
    data = exported(state)
    assert errors(data) == []
    assert [t["bindingDeadline"] for t in data["tasks"]] == [None]


def _tree_inputs() -> dict[str, Any]:
    """A project under the project aa000000 holding a group with one task, and a task directly under it."""
    inputs = copy.deepcopy(ARCHIVED_INPUTS)
    node(inputs, "9d000000").update(archived=False, parent="aa000000")
    inputs["nodes"] += [
        {"id": "9d000002", "kind": "group", "parent": "9d000000", "title": "Group", "purpose": "P"},
        {"id": "9d000003", "kind": "task", "serves": ["it-holds"], "parent": "9d000002", "title": "Grouped work", "purpose": "P",
         "acceptance_criteria": "C", "type": "admin", "status": "not_started", "owner": "human", "hours": 2},
    ]
    return inputs


def test_an_archived_group_hides_itself_and_the_tasks_beneath_it() -> None:
    """Archived nodes are hidden from views; the plant, the same group not archived, shows."""
    shown = [t["id"] for t in exported(state_from_mapping(_tree_inputs()))["tasks"]]
    assert {"9d000002", "9d000003"} <= set(shown)
    inputs = _tree_inputs()
    node(inputs, "9d000002")["archived"] = True
    data = exported(state_from_mapping(inputs))
    assert errors(data) == []
    assert [t["id"] for t in data["tasks"]] == [i for i in shown if i not in ("9d000002", "9d000003")]


def test_each_node_is_carried_under_its_nearest_project_naming_only_a_group_as_its_parent() -> None:
    """The contract carries each group and task under its nearest project; a
    node's parent names its group, and is null when its parent is its project."""
    data = exported(state_from_mapping(_tree_inputs()))
    assert errors(data) == []
    carried = {t["id"]: (t["project"], t["parent"]) for t in data["tasks"]}
    assert carried == {"9d000001": ("9d000000", None), "9d000002": ("9d000000", None),
                       "9d000003": ("9d000000", "9d000002"), "aa000001": ("aa000000", None)}

