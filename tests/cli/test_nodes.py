"""nodes.jsonl: the fixture's data home loads, each broken node is
rejected with a message naming its line and its node, and the canonical form is one form.

Each rejection is a planted error in an otherwise valid data home, so the positive control
(the data home loads) and the failures come from the same reader.
"""

import json
from pathlib import Path
from typing import Any

import pytest

from cranepm.cli.datahome import read_data_home
from cranepm.cli.inputs import InputError
from cranepm.cli.nodes import canonical_text, parse
from cranepm.domain.model import Status
from datahome_builder import FIXTURE_HOME, records, write_data_home
from scratch_governance import PAPER, ROOT, TALK, scratch_governance

USER = """
[[categories]]
name = "research"

[[task_types]]
name = "code"

[[resources]]
id = "human"
name = "Alex"
kind = "renewable"
unit = "hours"
capacity = 1
[resources.availability]
timezone = "America/New_York"
weekly = { mon = [["09:00", "17:00"]] }
"""

PROJECT = {"id": "aa000000", "kind": "project", "title": "A", "governance": scratch_governance("aa", [("why", "Why A.")]),
           "category": "research"}
TASK = {"id": "aa000001", "kind": "task", "title": "One", "parent": "aa000000", "serves": ["it-holds"], "purpose": "P",
        "acceptance_criteria": "C", "type": "code", "owner": "human", "hours": 2, "status": "not_started"}


def load(tmp_path: Path, *nodes: dict[str, Any], user: str = USER, text: str | None = None):  # type: ignore[no-untyped-def]
    home = tmp_path / "home"
    home.mkdir(exist_ok=True)
    (home / "user.toml").write_text(user)
    (home / "nodes.jsonl").write_text(text if text is not None else "".join(json.dumps(n) + "\n" for n in nodes))
    return read_data_home(home)


def test_the_fixture_data_home_loads() -> None:
    state = read_data_home(FIXTURE_HOME)
    assert [p.id for p in state.projects] == [PAPER, TALK, ROOT]
    assert {p.id: p.parent for p in state.projects} == {PAPER: ROOT, TALK: ROOT, ROOT: None}
    assert [g.id for g in state.groups] == ["hnc9x8q1"] and len(state.tasks) == 13
    by_id = {t.id: t for t in state.tasks}
    assert by_id["j8x8j1cf"].status is Status.IN_PROGRESS
    assert by_id["kvksfbxw"].dependencies[0].lag_hours == 2
    assert by_id["j8x8j1cf"].parent == "hnc9x8q1" and state.project_of["j8x8j1cf"] == PAPER


def test_a_valid_minimal_data_home_loads(tmp_path: Path) -> None:
    load(tmp_path, PROJECT, TASK)


@pytest.mark.parametrize(
    ("plant", "message"),
    [
        ({**TASK, "colour": "red"}, "line 2: task aa000001 (One): colour is not a field of a task"),
        ({**TASK, "status": "blocked"}, "line 2: task aa000001 (One): status: Input should be"),
        ({**TASK, "hours": 2.1}, "line 2: task aa000001 (One): hours: Input should be a multiple of 0.25"),
        ({**TASK, "hours": "2"}, "line 2: task aa000001 (One): hours: Input should be a valid number"),
        ({**TASK, "start_no_earlier_than": "2026-11-16T09:00:00"},
         "line 2: task aa000001 (One): start_no_earlier_than: String should match pattern"),
        ({**TASK, "start_no_earlier_than": "2026-11-16T09:00:00-05:00"},
         "line 2: task aa000001 (One): start_no_earlier_than: String should match pattern"),
        ({**TASK, "deadline": {"at": "2026-11-20T22:00:00Z", "kind": "firm"}},
         "line 2: task aa000001 (One): deadline.kind: Input should be 'hard' or 'soft'"),
        ({**TASK, "dependencies": [{"predecessor": "aa000009"}]}, "aa000001: unknown predecessor 'aa000009'"),
        ({**TASK, "owner": "carol"}, "aa000001: unknown owner 'carol'"),
        ({**TASK, "parent": "bb000000"}, "aa000001: unknown parent 'bb000000'"),
        ({k: v for k, v in TASK.items() if k != "parent"}, "line 2: task aa000001 (One): parent is required for a task"),
        ({**TASK, "remaining_hours": 1}, "aa000001: remaining hours are set exactly when the task is in progress"),
        ({k: v for k, v in TASK.items() if k != "title"}, "line 2: task aa000001: title is required for a task"),
        ({**TASK, "type": "coding"}, "aa000001: task type 'coding' is not registered"),
        ({**TASK, "id": "aa00001"}, "line 2: task aa00001 (One): id: String should match pattern"),
        ({**TASK, "id": "aa00000i"}, "line 2: task aa00000i (One): id: String should match pattern"),
        ({**TASK, "kind": "chore"}, "line 2: node aa000001 (One): kind must be project, group or task, got 'chore'"),
        ({**TASK, "serves": None}, "line 2: task aa000001 (One): serves is null; leave the field out instead"),
    ],
)
def test_a_broken_node_is_rejected_naming_its_line_and_node(tmp_path: Path, plant: dict[str, Any],
                                                             message: str) -> None:
    with pytest.raises(InputError) as raised:
        load(tmp_path, PROJECT, plant)
    assert message in str(raised.value)


def test_every_broken_line_is_named_in_one_error(tmp_path: Path) -> None:
    with pytest.raises(InputError) as raised:
        load(tmp_path, {**PROJECT, "hours": 2}, {**TASK, "colour": "red"})
    assert str(raised.value).splitlines() == [
        f"{tmp_path}/home/nodes.jsonl line 1: project aa000000 (A): hours is not a field of a project",
        f"{tmp_path}/home/nodes.jsonl line 2: task aa000001 (One): colour is not a field of a task"]


def test_an_id_given_twice_is_rejected_naming_both_lines(tmp_path: Path) -> None:
    with pytest.raises(InputError, match="line 3: task aa000001 \\(One\\): its id is also on line 2"):
        load(tmp_path, PROJECT, TASK, TASK)


def test_a_line_that_is_not_json_is_rejected_naming_it(tmp_path: Path) -> None:
    with pytest.raises(InputError, match="nodes.jsonl line 1: not valid JSON"):
        load(tmp_path, text='{"id": "aa000000",\n')


def test_a_weekly_range_off_the_grid_is_rejected(tmp_path: Path) -> None:
    with pytest.raises(InputError, match="resource human availability weekly mon"):
        load(tmp_path, PROJECT, TASK, user=USER.replace('[["09:00", "17:00"]]', '[["09:10", "17:00"]]'))


def test_a_project_naming_an_unregistered_category_is_rejected(tmp_path: Path) -> None:
    with pytest.raises(InputError, match="project aa000000: category 'reserch' is not registered"):
        load(tmp_path, {**PROJECT, "category": "reserch"}, TASK)


def test_the_registries_load(tmp_path: Path) -> None:
    state = load(tmp_path, PROJECT, TASK, user=USER.replace(
        '[[categories]]\nname = "research"', '[[categories]]\nname = "research"\none_at_a_time = true\nweekly_target_hours = 10'))
    assert [(c.name, c.one_at_a_time, c.weekly_target_hours) for c in state.categories] == [("research", True, 10.0)]
    assert [t.name for t in state.task_types] == ["code"]


# The canonical form (cranepm/cli/nodes.py): one form for one content.

def test_the_fixture_is_in_its_canonical_form() -> None:
    text = (FIXTURE_HOME / "nodes.jsonl").read_text()
    assert canonical_text(parse(text, "fixture")) == text


def test_the_canonical_form_sorts_orders_and_drops_defaults() -> None:
    raw = {"status": "not_started", "hours": 2.0, "id": "aa000001", "kind": "task", "title": "One", "parent": "aa000000",
           "purpose": "P", "acceptance_criteria": "C", "type": "code", "owner": "human", "attended": False,
           "serves": [], "dependencies": [{"lag_hours": 0, "predecessor": "aa000002"}]}
    assert canonical_text([raw, PROJECT]).splitlines() == [
        json.dumps(PROJECT, ensure_ascii=False),
        '{"id": "aa000001", "kind": "task", "title": "One", "parent": "aa000000", "purpose": "P", '
        '"acceptance_criteria": "C", "type": "code", "owner": "human", "hours": 2, "status": "not_started", '
        '"dependencies": [{"predecessor": "aa000002"}]}']


def test_plant_a_line_out_of_its_canonical_form_differs(tmp_path: Path) -> None:
    home = write_data_home(tmp_path / "data")
    lines = (home / "nodes.jsonl").read_text().splitlines()
    swapped = "\n".join([lines[1], lines[0], *lines[2:]]) + "\n"
    assert canonical_text(records(home)) != swapped
    assert canonical_text(parse(swapped, "planted")) == (home / "nodes.jsonl").read_text()


# The domain's kinds carry the node schema's fields.

SCHEMA = json.loads((Path(__file__).resolve().parents[2] / "contract" / "nodes.schema.json").read_text())
# A project's governance is read from its GOVERNANCE.md: the domain holds the pointer's path and what it read.
PROJECT_READ = {"governance": "governance_path"}
PROJECT_FROM_GOVERNANCE = {"goal", "purpose", "intent", "objectives", "scope_in", "scope_open"}


def field_gaps(schema: dict[str, Any]) -> list[str]:
    from dataclasses import fields

    from cranepm.domain.model import Group, Project, Task

    gaps = []
    for kind, cls in (("Project", Project), ("Group", Group), ("Task", Task)):
        wanted = {PROJECT_READ.get(f, f) for f in schema["$defs"][kind]["properties"]} - {"kind"}
        have = {f.name for f in fields(cls)} - (PROJECT_FROM_GOVERNANCE if cls is Project else set())
        gaps += [f"{kind}: schema field {f} has no domain field" for f in sorted(wanted - have)]
        gaps += [f"{kind}: domain field {f} is not in the schema" for f in sorted(have - wanted)]
    return gaps


def test_the_domain_kinds_carry_exactly_the_schemas_fields() -> None:
    assert field_gaps(SCHEMA) == []


def test_plant_a_schema_field_the_domain_lacks_is_caught() -> None:
    planted = json.loads(json.dumps(SCHEMA))
    planted["$defs"]["Group"]["properties"]["deadline"] = {"type": "string"}
    assert field_gaps(planted) == ["Group: schema field deadline has no domain field"]


# `cranepm fmt`: writes the canonical form; --check reports what would change and changes nothing.

def fmt(home: Path, *args: str):  # type: ignore[no-untyped-def]
    import subprocess
    import sys
    return subprocess.run([sys.executable, "-m", "cranepm.cli.main", "fmt", "--data-home", str(home), *args],
                          capture_output=True, text=True)


def test_fmt_check_reports_nothing_to_change_on_the_canonical_form(tmp_path: Path) -> None:
    home = write_data_home(tmp_path / "data")
    result = fmt(home, "--check")
    assert result.returncode == 0 and result.stdout == f"{home / 'nodes.jsonl'}: nothing to change\n"


def test_plant_fmt_check_catches_a_line_out_of_form_and_fmt_restores_it(tmp_path: Path) -> None:
    home = write_data_home(tmp_path / "data")
    canonical = (home / "nodes.jsonl").read_text()
    lines = canonical.splitlines()
    planted = json.dumps(json.loads(lines[1]), indent=None, separators=(",", ":"))
    (home / "nodes.jsonl").write_text("\n".join([lines[0], planted, *lines[2:]]) + "\n")
    checked = fmt(home, "--check")
    assert checked.returncode == 1 and "not in its canonical form" in checked.stderr
    assert json.loads(lines[1])["id"] in checked.stderr
    assert (home / "nodes.jsonl").read_text() != canonical  # --check changed nothing
    assert fmt(home).returncode == 0
    assert (home / "nodes.jsonl").read_text() == canonical


def test_fmt_refuses_a_file_that_breaks_the_schema_and_changes_nothing(tmp_path: Path) -> None:
    home = write_data_home(tmp_path / "data")
    text = (home / "nodes.jsonl").read_text().replace('"kind": "group"', '"kind": "group", "owner": "human"')
    (home / "nodes.jsonl").write_text(text)
    result = fmt(home)
    assert result.returncode == 1 and "group hnc9x8q1 (Analysis): owner is not a field of a group" in result.stderr
    assert (home / "nodes.jsonl").read_text() == text
