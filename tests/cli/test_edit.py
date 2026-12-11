"""`cranepm add` and `cranepm edit`: the writers of nodes.jsonl.

Every test runs on a data home built from the contract fixture in a temporary directory.
Each error test plants one error and checks that the command refuses it by name and keeps
nodes.jsonl byte for byte as it was. A purpose that holds a record's line, a choice taken for review or a finding, is
refused, naming the line and where it belongs, and a purpose holding the why alone, or an edit leaving it as it was, is
written.
"""

import json
import subprocess
from pathlib import Path

import pytest

from cranepm import TECHNICAL_NAME
from cranepm.cli.commits import DECISION_KEY, LEGACY_REVIEW_KEY
from cranepm.cli.datahome import read_data_home
from cranepm.cli.governance import WORKSPACE_PREFIX
from datahome_builder import (extend_governance, group_record, point_governance, records, serve, task_record, update_node,
                              write_data_home)
from scratch_git import commit_all, git
from scratch_governance import PAPER
from conftest import cli

OBJECTIVES = [("renders", "The file renders.", "cranepm brief shows it.")]


@pytest.fixture()
def home(tmp_path: Path) -> Path:
    built = write_data_home(tmp_path / "data")
    extend_governance(built, PAPER, tmp_path / "papers" / "fx", objectives=OBJECTIVES)
    serve(built, PAPER, ["renders"])
    commit_all(built, "fixture as a data home")
    return built


TASK_FIELDS = ('title=Write the "summary" table', "purpose=So the brief shows it.", "acceptance_criteria=The table renders.",
               "owner=agents", "hours=2")


def add(home: Path, *extra: str, task_type: str = "code") -> subprocess.CompletedProcess[str]:
    return cli("add", "task", *TASK_FIELDS, f"type={task_type}", *extra, "--data-home", home)


def test_add_task_writes_a_task_that_loads(home: Path) -> None:
    nodes = home / "nodes.jsonl"
    before = nodes.read_text()
    result = add(home, "parent=hnc9x8q1", "serves=renders", "dependencies=kvksfbxw:1.5,d370knsv",
                 'deadline={"at": "2027-01-11T17:00:00Z", "kind": "soft"}')
    assert result.returncode == 0, result.stderr
    ident = result.stdout.strip()
    assert len(ident) == 8 and ident not in before
    after = nodes.read_text().splitlines()
    added = next(line for line in after if json.loads(line)["id"] == ident)
    assert sorted(set(after) - {added}) == sorted(before.splitlines())   # every other line is kept as it was
    assert added == json.dumps(task_record(   # in nodes.jsonl's order, as task_record holds it
        ident, "hnc9x8q1", "renders", title='Write the "summary" table', purpose="So the brief shows it.",
        acceptance_criteria="The table renders.", owner="agents",
        deadline={"at": "2027-01-11T17:00:00Z", "kind": "soft"},
        dependencies=[{"predecessor": "kvksfbxw", "lag_hours": 1.5}, {"predecessor": "d370knsv"}]), ensure_ascii=False)
    assert [json.loads(line)["id"] for line in after] == sorted(json.loads(line)["id"] for line in after)
    loaded = {t.id: t for t in read_data_home(home).tasks}[ident]
    assert loaded.serves == ("renders",) and loaded.parent == "hnc9x8q1"


def test_add_group_and_project(home: Path, tmp_path: Path) -> None:
    group = cli("add", "group", f"parent={PAPER}", "title=Extras", "--data-home", home)
    assert group.returncode == 0, group.stderr
    governance = extend_governance(home, PAPER, tmp_path / "other")  # a second GOVERNANCE.md with a Purpose
    project = cli("add", "project", "title=Another", f"governance={governance}", "category=research",
                  f"parent={PAPER}", "--data-home", home)
    assert project.returncode == 0, project.stderr
    added = {r["id"]: r for r in records(home)}
    assert added[group.stdout.strip()] == group_record(group.stdout.strip(), "Extras", PAPER)
    assert added[project.stdout.strip()]["parent"] == PAPER
    assert {g.id for g in read_data_home(home).groups} == {"hnc9x8q1", group.stdout.strip()}


@pytest.mark.parametrize(("extra", "task_type", "message"), [
    (("serves=renders",), "nope", "task type 'nope' is not registered"),
    (("serves=missing",), "code", f"serves missing, which is not an objective of project {PAPER}"),
    ((), "code", "serves is required"),
    (("serves=renders", "parent=hnc9x8q1", "dependencies=hnc9x8q1"), "code", "dependency cycle"),
    (("serves=renders", "parent=zzzzzzzz"), "code", "unknown parent 'zzzzzzzz'"),
    (("serves=renders", "parent=kvksfbxw"), "code", "its parent kvksfbxw is a task, and a task has no children"),
    (("serves=renders", "colour=red"), "code", "colour is not a field of a task"),
    (("serves=renders", "attended=yes"), "code", "attended takes true or false, got 'yes'"),
], ids=["unknown-type", "unknown-objective", "no-objective", "cycle", "unknown-parent", "task-parent",
        "outside-the-kind", "not-a-flag"])
def test_add_refuses_a_planted_error_and_writes_nothing(
        home: Path, extra: tuple[str, ...], task_type: str, message: str) -> None:
    nodes = home / "nodes.jsonl"
    before = nodes.read_text()
    result = add(home, f"parent={PAPER}", *extra, task_type=task_type) if not any(
        e.startswith("parent=") for e in extra) else add(home, *extra, task_type=task_type)
    assert result.returncode == 1, (result.stdout, result.stderr)
    assert message in result.stderr
    assert result.stdout == ""
    assert nodes.read_text() == before


# cranepm edit: one node changed in place, its id kept.

def edit(home: Path, ident: str, *fields: str) -> subprocess.CompletedProcess[str]:
    return cli("edit", ident, *fields, "--data-home", home)


def test_edit_sets_and_removes_fields_and_keeps_every_other_line(home: Path) -> None:
    nodes = home / "nodes.jsonl"
    before = nodes.read_text().splitlines()
    result = edit(home, "f84kdjss", "title=Collect the conference dates", "deadline=")
    assert result.returncode == 0, result.stderr
    assert result.stdout.startswith("edited task f84kdjss (Collect the conference dates): title, deadline; "
                                    "committed in the data home as ")
    after = nodes.read_text().splitlines()
    changed = [line for line in after if line not in before]
    assert len(changed) == 1 and json.loads(changed[0])["title"] == "Collect the conference dates"
    assert "deadline" not in json.loads(changed[0])
    assert {t.id: t for t in read_data_home(home).tasks}["f84kdjss"].deadline is None


@pytest.mark.parametrize(("fields", "message"), [
    (("id=k7qdm3vx",), "an id is stable forever and never changes"),
    (("kind=project",), "project hnc9x8q1 (Analysis): it names no governance"),
    (("kind=chore",), "kind must be project, group or task, got 'chore'"),
    (("owner=human",), "owner is not a field of a group"),
    (("parent=kvksfbxw",), "its parent kvksfbxw is a task, and a task has no children"),
    (("parent=hnc9x8q1",), "parent cycle: hnc9x8q1 -> hnc9x8q1"),
    (("title",), "'title' is not field=value"),
], ids=["id", "kind-without-fields", "unknown-kind", "outside-the-kind", "task-parent", "own-parent", "no-equals"])
def test_edit_refuses_a_planted_error_and_writes_nothing(home: Path, fields: tuple[str, ...], message: str) -> None:
    nodes = home / "nodes.jsonl"
    before = nodes.read_text()
    result = edit(home, "hnc9x8q1", *fields)
    assert result.returncode == 1, (result.stdout, result.stderr)
    assert message in result.stderr
    assert nodes.read_text() == before


def test_edit_refuses_an_unknown_node(home: Path) -> None:
    result = edit(home, "zzzzzzzz", "title=x")
    assert result.returncode == 1 and f"no node zzzzzzzz in {home / 'nodes.jsonl'}" in result.stderr


def test_a_pointer_given_by_a_path_in_the_workspace_is_recorded_relative_to_it(
        home: Path, tmp_path: Path, isolated_settings: Path) -> None:
    """`cranepm add` and `cranepm edit` record a pointer naming a GOVERNANCE.md in the workspace by a path of the
    disk relative to the workspace, as `cranepm onboard` points one; the control, one outside it, as given."""
    current = Path(next(r for r in records(home) if r["id"] == PAPER)["governance"])
    inside, outside = isolated_settings / "code" / "fx" / "GOVERNANCE.md", tmp_path / "other" / "GOVERNANCE.md"
    for path in (inside, outside):
        path.parent.mkdir(parents=True)
        path.write_text(current.read_text())
    edited = edit(home, PAPER, f"governance={inside}")
    assert edited.returncode == 0, edited.stderr
    project = cli("add", "project", "title=Another", f"governance={inside}", "category=research",
                  f"parent={PAPER}", "--data-home", home)
    assert project.returncode == 0, project.stderr
    elsewhere = cli("add", "project", "title=Elsewhere", f"governance={outside}", "category=research",
                    f"parent={PAPER}", "--data-home", home)
    assert elsewhere.returncode == 0, elsewhere.stderr
    pointers = {r["id"]: r["governance"] for r in records(home) if r["kind"] == "project"}
    recorded = f"{WORKSPACE_PREFIX}code/fx/GOVERNANCE.md"
    assert (pointers[PAPER], pointers[project.stdout.strip()], pointers[elsewhere.stdout.strip()]) == (
        recorded, recorded, str(outside))


def test_a_data_home_that_does_not_load_takes_the_edit_that_mends_it(home: Path, tmp_path: Path) -> None:
    """A project whose GOVERNANCE.md is missing stops `cranepm load`; an edit the load would take but for
    that governance is still written, saying so, and the edit that mends the pointer is checked in full."""
    current = next(r for r in records(home) if r["id"] == PAPER)["governance"]
    astray = tmp_path / "nowhere" / "GOVERNANCE.md"
    point_governance(home, PAPER, astray)
    commit_all(home, "the pointer goes astray")  # committed, so the edit mending it changes no uncommitted node
    assert cli("load", "--data-home", home, "--db", tmp_path / "s.db").returncode == 1
    broken = edit(home, "qm4gpp99", "parent=kvksfbxw")  # the tree is still checked
    assert broken.returncode == 1 and "a task has no children" in broken.stderr
    unowned = edit(home, "qm4gpp99", "owner=nobody")  # and the rest of the load, but for the governance
    assert unowned.returncode == 1 and "unknown owner 'nobody'" in unowned.stderr
    meanwhile = edit(home, "qm4gpp99", "title=Order the poster tube")
    assert meanwhile.returncode == 0, meanwhile.stderr
    assert (f"{TECHNICAL_NAME}: warning: the data home {home} does not load yet, so this change was checked as "
            f"`{TECHNICAL_NAME} load` reads it but for the governance of its projects, which it waits on:\n"
            f"  project {PAPER}") in meanwhile.stderr and str(astray) in meanwhile.stderr
    mended = edit(home, PAPER, f"governance={current}")  # after it, the data home loads: checked in full
    assert mended.returncode == 0 and mended.stderr == "", mended.stderr
    assert cli("load", "--data-home", home, "--db", tmp_path / "s.db").returncode == 0


# The human's Thursday ending at 23:59, off the availability's 15-minute grid, as a871b5e wrote the agents' day.
OFF_THE_GRID = ('["09:00", "17:00"]], fri', '["09:00", "23:59"]], fri')
GRID_ERROR = "resource human availability weekly thu: time range bounds must be local times on the 15-minute grid"


def plant_off_the_grid(home: Path, tmp_path: Path) -> None:
    user = home / "user.toml"
    user.write_text(user.read_text().replace(*OFF_THE_GRID, 1))


def plant_an_unknown_owner(home: Path, tmp_path: Path) -> None:
    update_node(home, "kvksfbxw", owner="nobody")


def plant_an_unknown_owner_behind_missing_governance(home: Path, tmp_path: Path) -> None:
    point_governance(home, PAPER, tmp_path / "nowhere" / "GOVERNANCE.md")
    plant_an_unknown_owner(home, tmp_path)


@pytest.mark.parametrize(("plant", "message"), [
    (plant_off_the_grid, GRID_ERROR),
    (plant_an_unknown_owner, "kvksfbxw: unknown owner 'nobody'"),
    (plant_an_unknown_owner_behind_missing_governance, "kvksfbxw: unknown owner 'nobody'"),
], ids=["user-toml", "node", "node-behind-governance"])
def test_a_data_home_that_does_not_load_for_another_reason_takes_no_change(  # type: ignore[no-untyped-def]
        home: Path, tmp_path: Path, plant, message: str) -> None:
    """A data home the load refuses for a user.toml or a node, even with a project's governance awaited too,
    refuses every writer with nothing written, naming the load's error: the change cannot be checked."""
    plant(home, tmp_path)
    head = commit_all(home, "the planted error, committed")
    nodes = (home / "nodes.jsonl").read_text()
    refused = edit(home, "qm4gpp99", "title=Order the poster tube")
    assert refused.returncode == 1
    assert (f"{TECHNICAL_NAME}: error: the data home {home} does not load as it is, so nothing is written until it is "
            "mended:\n") in refused.stderr and message in refused.stderr
    assert (home / "nodes.jsonl").read_text() == nodes
    assert git(home, "rev-parse", "HEAD").strip() == head


def test_control_the_same_edit_in_a_data_home_that_loads_is_written(home: Path) -> None:
    written = edit(home, "qm4gpp99", "title=Order the poster tube")
    assert written.returncode == 0 and "warning" not in written.stderr, written.stderr


# A data home broken in several nodes, as a governance revision made outside CranePM makes it: the objective its
# open tasks serve is gone from the file. Each writer checks the data home as it will be once it writes, so the
# edits that mend it are taken one at a time, and an edit that mends none of it, or adds to it, is refused.

PAPER_OPEN = ("24z3375t", "e3vnz0s7", "f84kdjss", "j8x8j1cf", "kvksfbxw", "qm4gpp99", "s45tvwmk")  # its open tasks


def gone(task: str) -> str:
    return f"{task}: serves renders, which is not an objective of project {PAPER}, its nearest project"


@pytest.fixture()
def retired(home: Path, tmp_path: Path) -> Path:
    """`home` with the objective renders taken out of PAPER's GOVERNANCE.md, which every open task of PAPER serves."""
    governance = tmp_path / "papers" / "fx" / "GOVERNANCE.md"
    governance.write_text("".join(line for line in governance.read_text().splitlines(keepends=True)
                                  if not line.startswith("- renders. ")))
    assert cli("load", "--data-home", home, "--db", tmp_path / "s.db").returncode == 1
    return home


def test_an_edit_that_mends_one_broken_node_of_several_is_written_naming_what_stays(retired: Path) -> None:
    mended = edit(retired, "qm4gpp99", "serves=contract-carries")
    assert mended.returncode == 0, mended.stderr
    assert "this change mends part of what keeps the data home" in mended.stderr
    assert gone("kvksfbxw") in mended.stderr and gone("qm4gpp99") not in mended.stderr
    assert git(retired, "log", "-1", "--format=%s").strip() == "chore(qm4gpp99): edited, Order poster tube"


def test_edits_that_mend_a_broken_home_one_node_at_a_time_leave_it_loading(retired: Path, tmp_path: Path) -> None:
    for task in PAPER_OPEN:
        assert edit(retired, task, "serves=contract-carries").returncode == 0
    last = edit(retired, "qm4gpp99", "title=Order the poster tube")  # the home loads, so an edit is checked in full
    assert last.returncode == 0 and last.stderr == "", last.stderr
    assert cli("load", "--data-home", retired, "--db", tmp_path / "s.db").returncode == 0


@pytest.mark.parametrize(("fields", "said"), [
    (("title=Order the poster tube",), "so nothing is written until it is mended"),
    (("serves=contract-carries", "owner=nobody"), "this change adds to what keeps it from loading"),
], ids=["mends-none", "mends-one-adds-one"])
def test_an_edit_that_mends_none_of_a_broken_home_or_adds_to_it_is_refused_naming_what_stays(
        retired: Path, fields: tuple[str, ...], said: str) -> None:
    nodes, head = (retired / "nodes.jsonl").read_text(), git(retired, "rev-parse", "HEAD")
    refused = edit(retired, "qm4gpp99", *fields)
    assert refused.returncode == 1 and said in refused.stderr
    assert gone("kvksfbxw") in refused.stderr
    assert (retired / "nodes.jsonl").read_text() == nodes and git(retired, "rev-parse", "HEAD") == head


RECORD_HELD = ("which belongs in the record of the commit or the note that makes it, given with --note or in the commit "
               "that closes the task")


@pytest.mark.parametrize("held", [f"{LEGACY_REVIEW_KEY}: scope | no guard built", f"{DECISION_KEY} : review | scope | x",
                                  "Finding (no gap remains): every path is checked", "Findings: none"],
                         ids=["older-review-key", "decision", "finding", "findings"])
def test_a_purpose_holding_a_record_is_refused_naming_the_line_and_writes_nothing(home: Path, held: str) -> None:
    nodes, head = (home / "nodes.jsonl").read_text(), git(home, "rev-parse", "HEAD").strip()
    added = cli("add", "task", *[f for f in TASK_FIELDS if not f.startswith("purpose=")], "type=code",
                f"purpose=So the brief shows it.\n{held}", "parent=hnc9x8q1", "serves=renders", "--data-home", home)
    assert added.returncode == 1 and added.stdout == "", (added.stdout, added.stderr)
    assert f"its purpose holds the line {held!r}, {RECORD_HELD}" in added.stderr
    edited = edit(home, "f84kdjss", f"purpose=Know the dates. {held}")
    assert edited.returncode == 1, (edited.stdout, edited.stderr)
    assert "task f84kdjss" in edited.stderr and f"the line {f'Know the dates. {held}'!r}, {RECORD_HELD}" in edited.stderr
    assert (home / "nodes.jsonl").read_text() == nodes and git(home, "rev-parse", "HEAD").strip() == head


def test_control_a_purpose_holding_its_why_alone_or_left_as_it_was_is_written(home: Path) -> None:
    added = add(home, "parent=hnc9x8q1", "serves=renders")  # "So the brief shows it."
    assert added.returncode == 0, added.stderr
    assert edit(home, "f84kdjss", "purpose=Know the decision dates; findings come later.").returncode == 0
    named_in_passing = (f"purpose=A {DECISION_KEY} line, a {LEGACY_REVIEW_KEY} line or a Finding label belongs in the "
                        "record of the commit that makes it.")
    assert edit(home, "f84kdjss", named_in_passing).returncode == 0
    update_node(home, "f84kdjss", purpose=f"Know the dates. {LEGACY_REVIEW_KEY}: scope | x")  # written before the check
    commit_all(home, "a purpose written before the check")
    kept = edit(home, "f84kdjss", "title=Collect the conference dates")
    assert kept.returncode == 0, kept.stderr
    assert {t.id: t for t in read_data_home(home).tasks}["f84kdjss"].title == "Collect the conference dates"
