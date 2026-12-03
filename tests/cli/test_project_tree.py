"""The project tree.

Projects carry a parent and places; each place holds a marker naming its project; `cranepm load`
reconciles the markers with the places each project expects and reports every disagreement;
a parent cycle fails the load. Every test runs in a scratch workspace and a scratch data home.
Expected messages are written by hand, never from the command's output.
"""

import json
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

from cranepm.cli.places import MARKER
from cranepm import TECHNICAL_NAME
from cranepm.cli.datahome import read_data_home
from cranepm.domain.model import DomainError, Project
from cranepm.store.sqlite import SqliteRepository
from datahome_builder import commit_all, git, point_governance, records, update_node, write_data_home, write_records
from scratch_governance import FIXTURE_ZONE, PAPER, ROOT as FIXTURE_ROOT, TALK, fixture_golden, fixture_home, write_governance
from conftest import zone_named

MARKED_BEFORE = ".cpm"  # the marker's name before the rename, literal, as places marked then hold it

TOP = "tp000000"  # a project above the fixture's two, in the chain tests

ROOT = Path(__file__).resolve().parents[2]


def cli(*args: str | Path, cwd: Path = ROOT) -> subprocess.CompletedProcess[str]:
    return subprocess.run([sys.executable, "-m", "cranepm.cli.main", *map(str, args)],
                          capture_output=True, text=True, cwd=cwd)


def add_node(home: Path, record: dict[str, object]) -> None:
    """Add one node to the data home's nodes.jsonl."""
    write_records(home, [*records(home), record])


def nodes_file(home: Path) -> str:
    """How a load error names the data home's nodes.jsonl."""
    return f"{home}/nodes.jsonl"


def line_of(home: Path, ident: str) -> int:
    """The line of nodes.jsonl that holds the node `ident`."""
    return next(n for n, r in enumerate(records(home), start=1) if r["id"] == ident)


@pytest.fixture()
def home(tmp_path: Path) -> Path:
    return write_data_home(tmp_path / "data")


# A project's parent and places are inputs: read from the project's node, kept by the store.

def test_parent_and_places_are_read_and_stored(home: Path, tmp_path: Path) -> None:
    update_node(home, PAPER, parent=TALK, places=["papers/fx", "code/fx-analysis"])
    state = read_data_home(home)
    fx = next(p for p in state.projects if p.id == PAPER)
    assert (fx.parent, fx.places) == (TALK, ("papers/fx", "code/fx-analysis"))
    repository = SqliteRepository(tmp_path / "store.db")
    repository.replace_state(state)
    assert repository.load_state() == state


@pytest.mark.parametrize("place", ["/abs/path", "~/code/fx", "code/../fx", "code//fx", "code/fx/", "./code"])
def test_a_place_is_a_folder_relative_to_the_workspace(place: str) -> None:
    with pytest.raises(DomainError, match="relative to the workspace"):
        Project("fx", "Fixture", "why", "research", places=(place,))


def test_an_unknown_parent_fails_the_load_naming_it(home: Path, tmp_path: Path) -> None:
    update_node(home, PAPER, parent="zz000000")
    result = cli("load", "--data-home", home, "--db", tmp_path / "s.db")
    assert result.returncode == 1
    assert result.stderr.splitlines()[-1] == f"{TECHNICAL_NAME}: error: {nodes_file(home)}: {PAPER}: unknown parent 'zz000000'"


# Project tree: a parent cycle fails the load, naming the projects in it.

def test_project_tree_a_parent_cycle_fails_the_load_naming_its_projects(home: Path, tmp_path: Path) -> None:
    update_node(home, PAPER, parent=TALK)
    update_node(home, TALK, parent=PAPER)
    result = cli("load", "--data-home", home, "--db", tmp_path / "s.db")
    assert result.returncode == 1
    assert result.stderr.splitlines()[-1] == f"{TECHNICAL_NAME}: error: {nodes_file(home)}: parent cycle: {PAPER} -> {TALK} -> {PAPER}"
    assert not (tmp_path / "s.db").exists()


def test_project_tree_a_longer_parent_cycle_is_named_from_its_smallest_id() -> None:
    from cranepm.domain.model import Category, State
    projects = tuple(Project(pid, pid, "why", "research", parent=parent) for pid, parent in
                     (("top", None), ("c", "b"), ("b", "d"), ("d", "c"), ("a", "d")))
    with pytest.raises(DomainError, match=r"^parent cycle: b -> d -> c -> b$"):
        State(projects=projects, tasks=(), resources=(), categories=(Category("research"),))


# Project tree: the work is one tree. Each test writes the error into a data
# home and runs `cranepm load` on it.

def errors_of(result: subprocess.CompletedProcess[str]) -> list[str]:
    """The load's error lines; the load must have failed and written no store."""
    assert result.returncode == 1, result.stdout
    return [line for line in result.stderr.splitlines() if line.startswith(f"{TECHNICAL_NAME}: error: ")]


@pytest.mark.parametrize(("ident", "fields", "problems"), [
    ("j8x8j1cf", {"parent": ["hnc9x8q1", PAPER]},
     [f"parent: Input should be a valid string (got ['hnc9x8q1', '{PAPER}'])"]),
    ("hnc9x8q1", {"parent": None, "parents": [PAPER, TALK]},
     ["parent is required for a group", "parents is not a field of a group"]),
], ids=["task", "group"])
def test_project_tree_a_task_or_group_with_two_parents_fails_the_load_naming_it(
        home: Path, tmp_path: Path, ident: str, fields: dict[str, object], problems: list[str]) -> None:
    update_node(home, ident, **fields)
    named = {"j8x8j1cf": "task j8x8j1cf (Run analysis)", "hnc9x8q1": "group hnc9x8q1 (Analysis)"}[ident]
    assert errors_of(cli("load", "--data-home", home, "--db", tmp_path / "s.db")) == [
        f"{TECHNICAL_NAME}: error: {nodes_file(home)} line {line_of(home, ident)}: {named}: {problem}" for problem in problems]
    assert not (tmp_path / "s.db").exists()


@pytest.mark.parametrize(("ident", "field", "value", "named"), [
    (PAPER, "purpose", "Why", f"project {PAPER} (Fixture paper)"),
    ("hnc9x8q1", "owner", "human", "group hnc9x8q1 (Analysis)"),
    ("d370knsv", "places", ["papers/fx"], "task d370knsv (Gather sources)"),
], ids=["project", "group", "task"])
def test_project_tree_a_field_outside_a_nodes_kind_fails_the_load_naming_the_node(
        home: Path, tmp_path: Path, ident: str, field: str, value: object, named: str) -> None:
    """A node carries no field outside its kind's."""
    update_node(home, ident, **{field: value})
    assert errors_of(cli("load", "--data-home", home, "--db", tmp_path / "s.db")) == [
        f"{TECHNICAL_NAME}: error: {nodes_file(home)} line {line_of(home, ident)}: {named}: {field} is not a field of a "
        f"{named.split()[0]}"]
    assert not (tmp_path / "s.db").exists()


@pytest.mark.parametrize(("ident", "field", "named"), [
    (PAPER, "category", f"project {PAPER} (Fixture paper)"),
    ("hnc9x8q1", "parent", "group hnc9x8q1 (Analysis)"),
    ("d370knsv", "acceptance_criteria", "task d370knsv (Gather sources)"),
], ids=["project", "group", "task"])
def test_project_tree_a_required_field_missing_fails_the_load_naming_the_node(
        home: Path, tmp_path: Path, ident: str, field: str, named: str) -> None:
    """Each kind's required fields are present."""
    update_node(home, ident, **{field: None})
    assert errors_of(cli("load", "--data-home", home, "--db", tmp_path / "s.db")) == [
        f"{TECHNICAL_NAME}: error: {nodes_file(home)} line {line_of(home, ident)}: {named}: {field} is required for a "
        f"{named.split()[0]}"]
    assert not (tmp_path / "s.db").exists()


def test_project_tree_a_project_with_hours_fails_the_load_naming_it(home: Path, tmp_path: Path) -> None:
    update_node(home, PAPER, hours=8)
    assert errors_of(cli("load", "--data-home", home, "--db", tmp_path / "s.db")) == [
        f"{TECHNICAL_NAME}: error: {nodes_file(home)} line {line_of(home, PAPER)}: project {PAPER} (Fixture paper): "
        "hours is not a field of a project"]


def test_project_tree_a_task_with_governance_fails_the_load_naming_it(home: Path, tmp_path: Path) -> None:
    governance = write_governance(tmp_path / "gather", [("why", "Gather the sources.")])
    update_node(home, "d370knsv", governance=str(governance))
    assert errors_of(cli("load", "--data-home", home, "--db", tmp_path / "s.db")) == [
        f"{TECHNICAL_NAME}: error: {nodes_file(home)} line {line_of(home, 'd370knsv')}: task d370knsv (Gather sources): "
        "governance is not a field of a task"]


# Project tree: a project has one parent, the root none, named by its one field parent. A project that
# names two fails the load, naming it, and `cranepm add` and `cranepm edit` refuse to give a project a second
# parent, writing nothing. TOP above SIDE_A and SIDE_B, each with one parent; NESTED under SIDE_A.
SIDE_A, SIDE_B, NESTED = "sa000000", "sb000000", "sn000000"
NOT_ONE_ID = "parent: String should match pattern '^[0-9a-hjkmnp-tv-z]{8}$'"


def two_parents(pid: str, first: str, second: str) -> str:
    """The error naming a project whose parent names two ids, as `cranepm add` and `cranepm edit` read them,
    written by hand."""
    return f"project {pid} (Survey): {NOT_ONE_ID} (got '{first},{second}')"


def write_project(home: Path, folder: Path, pid: str, parent: str | None, *tasks: dict[str, object]) -> None:
    governance = write_governance(folder / pid, [("why", f"Why {pid}.")])
    add_node(home, {"id": pid, "kind": "project", "title": f"Project {pid}", "governance": str(governance),
                    "category": "research", **({"parent": parent} if parent else {})})
    for task in tasks:
        add_node(home, task)


def one_task(ident: str, parent: str, done: bool) -> dict[str, object]:
    status: dict[str, object] = ({"status": "done", "actual_start": "2026-11-12T14:00:00Z",
                                  "actual_finish": "2026-11-12T18:00:00Z"} if done else {"status": "not_started"})
    return {"id": ident, "kind": "task", "title": f"Task {ident}", "parent": parent, "purpose": "P",
            "acceptance_criteria": "C", "type": "code", "owner": "human", "hours": 4, "serves": ["it-holds"], **status}


def test_project_tree_a_project_with_two_parents_fails_the_load_naming_it(home: Path, tmp_path: Path) -> None:
    write_project(home, tmp_path, TOP, FIXTURE_ROOT)
    write_project(home, tmp_path, SIDE_A, TOP)
    write_project(home, tmp_path, SIDE_B, TOP)
    write_project(home, tmp_path, NESTED, SIDE_A, one_task("sn000001", NESTED, done=False))
    update_node(home, NESTED, parent=[SIDE_A, SIDE_B])
    assert errors_of(cli("load", "--data-home", home, "--db", tmp_path / "s.db")) == [
        f"{TECHNICAL_NAME}: error: {nodes_file(home)} line {line_of(home, NESTED)}: project {NESTED} (Project {NESTED}): "
        f"parent: Input should be a valid string (got ['{SIDE_A}', '{SIDE_B}'])"]
    assert not (tmp_path / "s.db").exists()
    update_node(home, NESTED, parent=SIDE_A)  # the control: one parent loads
    loaded = cli("load", "--data-home", home, "--db", tmp_path / "s.db")
    assert loaded.returncode == 0, loaded.stderr


def test_project_tree_a_project_carrying_parents_fails_the_load_naming_it_and_parent(home: Path, tmp_path: Path) -> None:
    """parents, the field that named a project's parent before parent did, is a field outside a project's kind,
    and the error names the field that holds it now."""
    update_node(home, PAPER, parent=None, parents=[FIXTURE_ROOT])
    assert errors_of(cli("load", "--data-home", home, "--db", tmp_path / "s.db")) == [
        f"{TECHNICAL_NAME}: error: {nodes_file(home)} line {line_of(home, PAPER)}: project {PAPER} (Fixture paper): "
        "parents is not a field of a project; a project names its one parent in parent, and `cranepm fmt` moves a "
        "parents holding one id to it"]
    assert not (tmp_path / "s.db").exists()
    update_node(home, PAPER, parent=FIXTURE_ROOT, parents=None)  # the control: parent loads
    loaded = cli("load", "--data-home", home, "--db", tmp_path / "s.db")
    assert loaded.returncode == 0, loaded.stderr


def test_project_tree_add_refuses_a_project_with_two_parents_and_writes_nothing(home: Path, tmp_path: Path) -> None:
    commit_all(home, "the fixture")
    before, head = (home / "nodes.jsonl").read_text(), git(home, "rev-parse", "HEAD")
    governance = write_governance(tmp_path / "survey", [("why", "Why the survey.")])
    words = ("add", "project", "title=Survey", f"governance={governance}", "category=research")
    refused = cli(*words, f"parent={PAPER},{TALK}", "--data-home", home)
    assert refused.returncode == 1
    ident = re.search(r"error: project (\S+) \(Survey\): parent: ", refused.stderr)
    assert ident is not None, refused.stderr
    assert refused.stderr.splitlines()[-1] == f"{TECHNICAL_NAME}: error: {two_parents(ident.group(1), PAPER, TALK)}"
    assert ((home / "nodes.jsonl").read_text(), git(home, "rev-parse", "HEAD")) == (before, head)
    added = cli(*words, f"parent={PAPER}", "--data-home", home)  # the control: one parent is added
    assert added.returncode == 0, added.stderr


def test_project_tree_edit_refuses_a_second_parent_and_writes_nothing(home: Path) -> None:
    commit_all(home, "the fixture")
    before, head = (home / "nodes.jsonl").read_text(), git(home, "rev-parse", "HEAD")
    refused = cli("edit", PAPER, f"parent={FIXTURE_ROOT},{TALK}", "--data-home", home)
    assert refused.returncode == 1
    assert refused.stderr.splitlines()[-1] == (
        f"{TECHNICAL_NAME}: error: project {PAPER} (Fixture paper): {NOT_ONE_ID} (got '{FIXTURE_ROOT},{TALK}')")
    assert ((home / "nodes.jsonl").read_text(), git(home, "rev-parse", "HEAD")) == (before, head)
    moved = cli("edit", PAPER, f"parent={TALK}", "--data-home", home)  # the control: one parent, moved
    assert moved.returncode == 0, moved.stderr


# A project brief's table holds the tasks its counts count: each group, and each
# project beneath it, is a heading over its tasks, and only when a task is beneath it.

GROUP = "gr000000"


def table_ids_and_open_count(brief: str) -> tuple[list[str], int, int]:
    """The ids of the open table's rows, the number of task rows (a row with an owner), and the open count."""
    table = brief.split("OPEN TASKS\n", 1)[1].split("\n\n", 1)[0].splitlines()[2:]
    ids = [row.split()[0] for row in table]
    task_rows = sum(1 for row in table if " human " in row or " agents " in row)
    open_count = int(brief.split(" open · ", 1)[0].rsplit("· ", 1)[1])
    return ids, task_rows, open_count


def tree_brief(home: Path, tmp_path: Path) -> str:
    write_project(home, tmp_path, TOP, FIXTURE_ROOT, one_task("tp000001", TOP, done=False))
    add_node(home, {"id": GROUP, "kind": "group", "title": "Extras", "parent": TOP})
    add_node(home, one_task("gr000001", GROUP, done=False))
    write_project(home, tmp_path, SIDE_A, TOP, one_task("sa000001", SIDE_A, done=False))
    write_project(home, tmp_path, SIDE_B, TOP)
    write_project(home, tmp_path, NESTED, SIDE_A, one_task("sn000001", NESTED, done=False))
    db = tmp_path / "s.db"
    assert cli("load", "--data-home", home, "--db", db).returncode == 0
    return cli("brief", TOP, "--project", "--db", db, "--data-date", "2026-11-16T14:00:00Z").stdout


def test_a_project_brief_shows_groups_and_projects_beneath_as_headings_so_its_table_and_counts_agree(
        home: Path, tmp_path: Path) -> None:
    brief = tree_brief(home, tmp_path)
    ids, task_rows, open_count = table_ids_and_open_count(brief)
    assert ids == [GROUP, "gr000001", SIDE_A, "sa000001", NESTED, "sn000001", "tp000001"]
    assert task_rows == open_count == 4
    assert re.search(rf"\n{SIDE_A} +Project {SIDE_A} \(project\)\n", brief)  # a project beneath is marked
    assert SIDE_B not in brief.split("OPEN TASKS", 1)[1]  # a project with no task beneath it is no heading


def test_plant_a_table_of_only_the_projects_own_tasks_is_caught(home: Path, tmp_path: Path) -> None:
    """A planted table of the project's own groups and tasks, none from the projects beneath."""
    brief = tree_brief(home, tmp_path)
    kept = [line for line in brief.splitlines() if not any(i in line for i in (SIDE_A, "sa000001", NESTED, "sn000001"))
            or not line.startswith((" ", "s"))]
    _, task_rows, open_count = table_ids_and_open_count("\n".join(kept) + "\n")
    assert task_rows != open_count


def test_project_tree_a_group_that_becomes_a_project_keeps_its_id_and_its_children(home: Path, tmp_path: Path) -> None:
    """A group becomes a project when its kind changes and its governance is
    written; its id and its children stay as they are. Here hnc9x8q1 (Analysis, two tasks) becomes a project."""
    governance = write_governance(tmp_path / "analysis", [("figures-hold", "The figures the draft reports hold.")],
                                  objectives=[("contract-carries", "The contract carries the analysis.", "")])
    before = records(home)  # its tasks serve contract-carries, which its governance carries down from the paper's
    children = sorted(r["id"] for r in before if r.get("parent") == "hnc9x8q1")
    assert children == ["j8x8j1cf", "kvksfbxw"]
    edited = cli("edit", "hnc9x8q1", "kind=project", "purpose=",
                 f"governance={governance}", "category=research", "--data-home", home)
    assert edited.returncode == 0, edited.stderr
    after = records(home)
    assert [r["id"] for r in after] == [r["id"] for r in before]  # no node added, removed or given a new id
    assert sorted(r["id"] for r in after if r.get("parent") == "hnc9x8q1") == children
    assert [r for r in after if r["id"] != "hnc9x8q1"] == [r for r in before if r["id"] != "hnc9x8q1"]
    loaded = cli("load", "--data-home", home, "--db", tmp_path / "s.db")
    assert loaded.returncode == 0, loaded.stderr
    state = read_data_home(home)
    assert "hnc9x8q1" in {p.id for p in state.projects} and "hnc9x8q1" not in {g.id for g in state.groups}
    assert {state.project_of[c] for c in children} == {"hnc9x8q1"}
    assert all(PAPER in state.above[c] for c in children)


def test_project_tree_serves_naming_an_objective_of_a_project_other_than_the_nearest_fails_the_load(
        home: Path, tmp_path: Path) -> None:
    """j8x8j1cf's nearest project is PAPER, through its group hnc9x8q1; PAPER sits under TALK,
    whose objective talk-given j8x8j1cf names. It serves PAPER's objectives, so the load fails."""
    update_node(home, PAPER, parent=TALK)
    update_node(home, "j8x8j1cf", serves=["talk-given"])
    assert errors_of(cli("load", "--data-home", home, "--db", tmp_path / "s.db")) == [
        f"{TECHNICAL_NAME}: error: {nodes_file(home)}: j8x8j1cf: serves talk-given, which is not an objective of project {PAPER}, "
        "its nearest project"]


# The places check: `cranepm load` reconciles the markers under the workspace with the expected places,
# reports each disagreement, and still loads.

def place(workspace: Path, relative: str, marker: str | None = None) -> Path:
    """Make the folder `relative` under `workspace`, with a marker holding `marker` when given."""
    folder = workspace / relative
    folder.mkdir(parents=True, exist_ok=True)
    if marker is not None:
        (folder / MARKER).write_text(marker)
    return folder


FX_GOVERNANCE = (fixture_home().parent / "fx" / "GOVERNANCE.md").read_text()  # the fixture paper's governance


def places_lines(result: subprocess.CompletedProcess[str]) -> list[str]:
    """The places check's reports but the one every test shares, on the root's governance, which lives in
    the fixture's scratch data home, outside any place; the load must still have succeeded."""
    assert result.returncode == 0, result.stderr
    assert result.stdout.startswith("loaded 3 projects, 1 group and 13 tasks")
    lines = [line for line in result.stderr.splitlines() if line.startswith(f"{TECHNICAL_NAME}: places: ")]
    root_elsewhere = (f"{TECHNICAL_NAME}: places: project {FIXTURE_ROOT}: governance pointer "
                      f"{fixture_home() / 'GOVERNANCE.md'} is not a GOVERNANCE.md in one of its places (none)")
    assert root_elsewhere in lines
    return [line for line in lines if line != root_elsewhere]


def load(home: Path, tmp_path: Path) -> subprocess.CompletedProcess[str]:
    return cli("load", "--data-home", home, "--db", tmp_path / "s.db")


@pytest.fixture()
def marked(home: Path, isolated_settings: Path) -> Path:
    """fx expects papers/fx, which holds its marker and its GOVERNANCE.md; tk expects nothing."""
    workspace = isolated_settings
    folder = place(workspace, "papers/fx", f'project = "{PAPER}"\n')
    (folder / "GOVERNANCE.md").write_text(FX_GOVERNANCE)
    update_node(home, PAPER, places=["papers/fx"])
    point_governance(home, PAPER, folder / "GOVERNANCE.md")
    return workspace


def tk_elsewhere(places: str = "none") -> str:
    """The report on tk's governance, which lives in the fixture's scratch folder, outside its places."""
    return (f"{TECHNICAL_NAME}: places: project {TALK}: governance pointer {fixture_home().parent / 'tk' / 'GOVERNANCE.md'} "
            f"is not a GOVERNANCE.md in one of its places ({places})")


def test_places_check_a_project_tree_that_matches_the_disk_reports_only_tk_governance_outside_its_places(
        home: Path, marked: Path, tmp_path: Path) -> None:
    assert places_lines(load(home, tmp_path)) == [tk_elsewhere()]


def test_project_tree_a_moved_place_is_reported_with_both_paths(home: Path, marked: Path, tmp_path: Path) -> None:
    place(marked, "talks/tk", f'project = "{TALK}"\n')
    update_node(home, TALK, places=["talks/tk"])
    assert places_lines(load(home, tmp_path)) == [tk_elsewhere("talks/tk")]
    (marked / "talks" / "tk").rename(marked / "talks" / "tk-moved")
    assert places_lines(load(home, tmp_path)) == [
        f"{TECHNICAL_NAME}: places: project {TALK}: marker at talks/tk-moved names it, but it expects talks/tk (a new or moved "
        "place)",
        f"{TECHNICAL_NAME}: places: project {TALK}: expected place talks/tk is missing",
        tk_elsewhere("talks/tk"),
    ]


def test_project_tree_a_marker_naming_no_project_is_reported(home: Path, marked: Path, tmp_path: Path) -> None:
    place(marked, "code/stray", 'project = "nope"\n')
    place(marked, "code/empty", f'owner = "{PAPER}"\n')
    assert places_lines(load(home, tmp_path)) == [
        f'{TECHNICAL_NAME}: places: marker code/empty/{MARKER} names no project; a marker holds project = "<id>"',
        f"{TECHNICAL_NAME}: places: marker code/empty/{MARKER} holds owner beside project; a marker holds project alone",
        f"{TECHNICAL_NAME}: places: marker code/stray/{MARKER} names project nope, which is not in CranePM",
        tk_elsewhere(),
    ]


def test_places_check_a_place_marked_under_the_old_name_is_its_place(home: Path, marked: Path, tmp_path: Path) -> None:
    # A place marked before the rename, not onboarded since, keeps its project; where both names stand, the current wins.
    (marked / "papers" / "fx" / MARKER).rename(marked / "papers" / "fx" / MARKED_BEFORE)
    assert places_lines(load(home, tmp_path)) == [tk_elsewhere()]
    (marked / "papers" / "fx" / MARKER).write_text('project = "nope"\n')
    assert places_lines(load(home, tmp_path))[0] == (
        f"{TECHNICAL_NAME}: places: marker papers/fx/{MARKER} names project nope, which is not in CranePM")


def test_planted_a_marker_under_another_name_is_no_marker(home: Path, marked: Path, tmp_path: Path) -> None:
    # The control: only the two names are read, so the check above could have found the place unmarked.
    (marked / "papers" / "fx" / MARKER).rename(marked / "papers" / "fx" / ".cpmx")
    assert places_lines(load(home, tmp_path))[0] == (
        f"{TECHNICAL_NAME}: places: project {PAPER}: expected place papers/fx has no marker")


def test_project_tree_an_expected_place_with_no_marker_is_reported(home: Path, marked: Path, tmp_path: Path) -> None:
    (marked / "papers" / "fx" / MARKER).unlink()
    place(marked, "talks/tk")
    update_node(home, TALK, places=["talks/tk"])
    assert places_lines(load(home, tmp_path)) == [
        f"{TECHNICAL_NAME}: places: project {PAPER}: expected place papers/fx has no marker",
        f"{TECHNICAL_NAME}: places: project {TALK}: expected place talks/tk has no marker",
        tk_elsewhere("talks/tk"),
    ]


def test_project_tree_a_marker_with_a_second_key_is_reported(home: Path, marked: Path, tmp_path: Path) -> None:
    (marked / "papers" / "fx" / MARKER).write_text(f'project = "{PAPER}"\nparents = ["{TALK}"]\n')
    assert places_lines(load(home, tmp_path)) == [
        f"{TECHNICAL_NAME}: places: marker papers/fx/{MARKER} holds parents beside project; a marker holds project alone",
        tk_elsewhere(),
    ]


def test_places_check_a_place_two_projects_expect_is_reported(home: Path, marked: Path, tmp_path: Path) -> None:
    update_node(home, TALK, places=["papers/fx"])
    assert places_lines(load(home, tmp_path)) == [
        f"{TECHNICAL_NAME}: places: project {TALK}: expected place papers/fx has a marker naming {PAPER}",
        tk_elsewhere("papers/fx"),
    ]


def test_places_check_markers_inside_git_internals_are_not_searched(home: Path, marked: Path, tmp_path: Path) -> None:
    place(marked, "papers/fx/.git/refs", 'project = "nope"\n')
    assert places_lines(load(home, tmp_path)) == [tk_elsewhere()]


def git(folder: Path, *args: str) -> None:
    env = {**os.environ, "GIT_AUTHOR_NAME": "test", "GIT_AUTHOR_EMAIL": "test@example.invalid",
           "GIT_COMMITTER_NAME": "test", "GIT_COMMITTER_EMAIL": "test@example.invalid"}
    subprocess.run(["git", "-C", str(folder), *args], check=True, capture_output=True, env=env)


def test_places_check_a_marker_in_a_linked_git_worktree_is_not_searched(
        home: Path, marked: Path, tmp_path: Path) -> None:
    # fx's place is a repository tracking its marker; a worktree of it, beside it or deeper, repeats
    # the marker for a branch and is no place.
    repo = marked / "papers" / "fx"
    git(repo, "init", "-q")
    git(repo, "add", MARKER, "GOVERNANCE.md")
    git(repo, "commit", "-q", "-m", "fx")
    git(repo, "worktree", "add", "-q", str(marked / "papers" / "fx-branch"))
    git(repo, "worktree", "add", "-q", str(marked / "worktrees.noindex" / "deep" / "fx-other"))
    assert (marked / "papers" / "fx-branch" / MARKER).is_file()
    assert places_lines(load(home, tmp_path)) == [tk_elsewhere()]


def test_places_check_a_submodule_is_still_searched(home: Path, marked: Path, tmp_path: Path) -> None:
    # A submodule's .git file names .git/modules: a repository of its own, which may be a place.
    sub = place(marked, "papers/fx/vendored", 'project = "nope"\n')
    (sub / ".git").write_text("gitdir: ../.git/modules/vendored\n")
    assert places_lines(load(home, tmp_path)) == [
        f"{TECHNICAL_NAME}: places: marker papers/fx/vendored/{MARKER} names project nope, which is not in CranePM",
        tk_elsewhere(),
    ]


def test_places_check_a_governance_pointer_outside_the_places_is_reported(
        home: Path, marked: Path, tmp_path: Path) -> None:
    elsewhere = place(tmp_path, "elsewhere") / "GOVERNANCE.md"
    elsewhere.write_text(FX_GOVERNANCE)
    point_governance(home, PAPER, elsewhere)
    assert places_lines(load(home, tmp_path)) == [
        f"{TECHNICAL_NAME}: places: project {PAPER}: governance pointer {elsewhere} is not a GOVERNANCE.md in one of its places "
        "(papers/fx)",
        tk_elsewhere(),
    ]


# serves: an open task whose nearest project's governance has objectives names the objectives it serves;
# one that names none fails the load, and every such task is named with its title.

def test_open_tasks_serving_no_objective_fail_the_load_naming_each_with_its_title(home: Path, tmp_path: Path) -> None:
    for task in ("vzqq7f7r", "wv0fmx0q", "yqkddq13", "z4h6m1d6"):  # the talk's open tasks, which serve talk-given
        update_node(home, task, serves=None)
    result = load(home, tmp_path)
    assert result.returncode == 1
    assert [line for line in result.stderr.splitlines() if line.startswith(f"{TECHNICAL_NAME}: error: ")] == [
        f"{TECHNICAL_NAME}: error: {nodes_file(home)}: serves is required: an open task whose nearest project's governance has "
        "objectives names the objectives it serves, and these name none:",
        f"{TECHNICAL_NAME}: error: vzqq7f7r  Make slides (project {TALK})",
        f"{TECHNICAL_NAME}: error: wv0fmx0q  Draft talk outline (project {TALK})",
        f"{TECHNICAL_NAME}: error: yqkddq13  Talk at group meeting (project {TALK})",
        f"{TECHNICAL_NAME}: error: z4h6m1d6  Rehearse talk (project {TALK})",
    ]
    assert not (tmp_path / "s.db").exists()


# The brief's chain: a project brief names the project's parent and lists the chain of its
# parents to the top of the tree, nearest first, each with its places and governance pointer.

def add_top_project(home: Path, workspace: Path) -> Path:
    """The project TOP, the data home's root in place of the fixture's, whose place is the workspace itself and
    whose GOVERNANCE.md is there; returns that file."""
    governance = write_governance(workspace, [("whole", "Know the whole.")], [("one-structure", "One structure.")])
    kept = [r for r in records(home) if r["id"] != FIXTURE_ROOT]
    write_records(home, [{**r, "parent": TOP} if r.get("parent") == FIXTURE_ROOT else r for r in kept])
    add_node(home, {"id": TOP, "kind": "project", "title": "The science", "governance": str(governance),
                    "category": "research", "places": ["."]})
    return governance


CHAIN = f"""
PART OF
- {TALK} · Fixture talk · service
  part of: {TOP}
  places: talks/tk
  governance: {{tk}} · purpose 1 · intent 1 · objectives 1
- {TOP} · The science · research
  part of: (top level)
  places: .
  governance: {{top}} · purpose 1 · intent 1 · objectives 1
"""


def test_a_project_brief_shows_the_chain_of_its_parents(home: Path, tmp_path: Path) -> None:
    top = add_top_project(home, tmp_path / "workspace")
    update_node(home, PAPER, parent=TALK, places=["papers/fx"])
    update_node(home, TALK, parent=TOP, places=["talks/tk"])
    db = tmp_path / "s.db"
    assert cli("load", "--data-home", home, "--db", db).returncode == 0
    brief = cli("brief", PAPER, "--project", "--db", db, "--data-date", "2026-11-16T14:00:00Z").stdout
    assert brief.startswith(f"PROJECT {PAPER} · Fixture paper · research\npart of: {TALK}\nplaces: papers/fx\n")
    chain = CHAIN.format(tk=fixture_home().parent / "tk" / "GOVERNANCE.md", top=top)
    assert chain + "\nOPEN TASKS\n" in brief


# Session start: `cranepm brief --here` walks up from the current folder to the nearest marker and
# prints its project's brief; outside any marker it prints nothing.

GOLDENS = ROOT / "tests" / "fixtures" / "briefs"
FIXTURE_HOME = fixture_home()
DATA_DATE = "2026-11-16T14:00:00Z"


@pytest.fixture()
def fixture_store(tmp_path: Path) -> Path:
    db = tmp_path / "store.db"
    assert cli("load", "--data-home", FIXTURE_HOME, "--db", db).returncode == 0
    return db


@zone_named(FIXTURE_ZONE)
def test_project_tree_brief_here_from_a_nested_folder_finds_the_places_marker(
        fixture_store: Path, isolated_settings: Path) -> None:
    folder = place(isolated_settings, "papers/fx", f'project = "{PAPER}"\n')
    nested = place(folder, "drafts/figures")
    result = cli("brief", "--here", "--db", fixture_store, "--data-date", DATA_DATE, cwd=nested)
    assert result.returncode == 0, result.stderr
    assert result.stdout == fixture_golden(GOLDENS / f"project-{PAPER}.txt")


def test_project_tree_brief_here_outside_any_marker_prints_nothing(fixture_store: Path, isolated_settings: Path) -> None:
    place(isolated_settings, "papers/fx", f'project = "{PAPER}"\n')
    outside = place(isolated_settings, "papers/other/notes")
    result = cli("brief", "--here", "--db", fixture_store, "--data-date", DATA_DATE, cwd=outside)
    assert (result.returncode, result.stdout, result.stderr) == (0, "", "")


def test_brief_here_needs_no_store_outside_a_marker(tmp_path: Path, isolated_settings: Path) -> None:
    outside = place(isolated_settings, "elsewhere")
    result = cli("brief", "--here", "--db", tmp_path / "absent" / "store.db", cwd=outside)
    assert (result.returncode, result.stdout) == (0, "")
    assert not (tmp_path / "absent").exists()


def test_brief_here_at_a_marker_naming_no_project_in_the_store_says_so(
        fixture_store: Path, isolated_settings: Path) -> None:
    folder = place(isolated_settings, "code/stray", 'project = "nope"\n')
    result = cli("brief", "--here", "--db", fixture_store, cwd=folder)
    assert result.returncode == 0
    assert result.stdout == (f"{TECHNICAL_NAME}: the marker {folder / MARKER} names project nope, which is not in the store "
                             f"at {fixture_store}\n")


def test_brief_here_reads_a_marker_under_the_old_name(fixture_store: Path, isolated_settings: Path) -> None:
    # A session starting in a place marked before the rename still learns its project; the message names the file read.
    folder = place(isolated_settings, "code/stray")
    (folder / MARKED_BEFORE).write_text('project = "nope"\n')
    result = cli("brief", "--here", "--db", fixture_store, cwd=folder)
    assert result.stdout == (f"{TECHNICAL_NAME}: the marker {folder / MARKED_BEFORE} names project nope, which is not in the "
                             f"store at {fixture_store}\n")
    (folder / MARKED_BEFORE).rename(folder / ".cpmx")  # the control: a file of another name is no marker
    assert cli("brief", "--here", "--db", fixture_store, cwd=folder).stdout == ""


def test_brief_takes_an_id_or_here() -> None:
    assert cli("brief").returncode == 2
    assert cli("brief", PAPER, "--here").returncode == 2
