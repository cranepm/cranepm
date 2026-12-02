"""`cranepm add` and `cranepm edit`: the writers of nodes.jsonl.

Every test runs on a data home built from the contract fixture in a temporary directory.
Each error test plants one error and checks that the command refuses it by name and keeps
nodes.jsonl byte for byte as it was.
"""

import json
import subprocess
import sys
from pathlib import Path

import pytest

from cranepm.cli.datahome import read_data_home
from datahome_builder import commit_all, extend_governance, point_governance, records, serve, write_data_home
from scratch_governance import PAPER

ROOT = Path(__file__).resolve().parents[2]
OBJECTIVES = [("renders", "The file renders.", "cranepm brief shows it.")]


def cli(*args: str | Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run([sys.executable, "-m", "cranepm.cli.main", *map(str, args)],
                          capture_output=True, text=True, cwd=ROOT)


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
    assert added == json.dumps({
        "id": ident, "kind": "task", "title": 'Write the "summary" table', "parent": "hnc9x8q1",
        "purpose": "So the brief shows it.", "acceptance_criteria": "The table renders.", "type": "code",
        "owner": "agents", "hours": 2, "status": "not_started",
        "deadline": {"at": "2027-01-11T17:00:00Z", "kind": "soft"},
        "dependencies": [{"predecessor": "kvksfbxw", "lag_hours": 1.5}, {"predecessor": "d370knsv"}],
        "serves": ["renders"],
    }, ensure_ascii=False)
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
    assert added[group.stdout.strip()] == {"id": group.stdout.strip(), "kind": "group", "title": "Extras", "parent": PAPER}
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


def test_a_data_home_that_does_not_load_takes_the_edit_that_mends_it(home: Path, tmp_path: Path) -> None:
    """A project whose GOVERNANCE.md is missing stops `cranepm load`; an edit that keeps the schema and the
    tree is still written, so the pointer can be mended."""
    current = next(r for r in records(home) if r["id"] == PAPER)["governance"]
    point_governance(home, PAPER, tmp_path / "nowhere" / "GOVERNANCE.md")
    commit_all(home, "the pointer goes astray")  # committed, so the edit mending it changes no uncommitted node
    assert cli("load", "--data-home", home, "--db", tmp_path / "s.db").returncode == 1
    broken = edit(home, "qm4gpp99", "parent=kvksfbxw")  # the tree is still checked
    assert broken.returncode == 1 and "a task has no children" in broken.stderr
    mended = edit(home, PAPER, f"governance={current}")
    assert mended.returncode == 0, mended.stderr
    assert cli("load", "--data-home", home, "--db", tmp_path / "s.db").returncode == 0
