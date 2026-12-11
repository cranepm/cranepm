"""Project governance: statements named by statement slugs, scope, the pointer to a repository's GOVERNANCE.md,
and tasks that name the objectives they serve.

Each check has a planted error that makes it fail, recorded in the commit that adds it.
"""

import re
from datetime import datetime, timezone
from pathlib import Path

import pytest

from cranepm import TECHNICAL_NAME
from cranepm.cli.datahome import WORKSPACE_KEY, settings_path
from cranepm.cli.governance import WORKSPACE_PREFIX, read_governance_file
from cranepm.cli.inputs import InputError, state_from_mapping
from cranepm.cli.nodes import MOVED_POINTER
from cranepm.domain.model import DomainError, Project, Statement
from datahome_builder import (group_record, point_governance, project_record, records, serve, task_record, update_node,
                              write_data_home)
from scratch_git import commit_all
from scratch_governance import PAPER, TALK, scratch_governance, write_governance
from conftest import cli
from session_machine import REPO_ROOT

DATA_DATE = "2026-11-16T14:00:00Z"
PURPOSE = [{"id": "why", "text": "A goal."}]

GOVERNANCE = """<!--
Spent-When: PERMANENT(a test file)
Supersedes: none
-->
# Governance of the demo

## Purpose
- lives-in-its-repo. Show that a project's governance can live
  in its own repository.
- citable. Keep its slugs citable.

## Intent
- small-increments. Small increments, each checked.

## Objectives
- read-at-load. The file is read at load. Every time. Check: cranepm load passes.
- brief-shows-all. The brief shows every section,
  continued on a second line.

## Scope
- The four sections.
### Open questions
- Whether a fifth section is needed.
"""


DEMO = "dem00000"  # the demo project's id
NAMED = f"project {DEMO} (Demo)"  # how a load error names it: its id and its title


def project(**fields: object) -> dict[str, object]:
    record = project_record(DEMO, "Demo", **{"governance": None, **fields})
    return {"categories": [{"name": "research"}], "nodes": [record]}


def only_project(**fields: object):  # type: ignore[no-untyped-def]
    return state_from_mapping(project(**fields)).projects[0]


def message(**fields: object) -> str:
    with pytest.raises(InputError) as raised:
        only_project(**fields)
    return str(raised.value)


@pytest.fixture()
def governance_file(tmp_path: Path) -> Path:
    path = tmp_path / "repo" / "GOVERNANCE.md"
    path.parent.mkdir()
    path.write_text(GOVERNANCE)
    return path


def governance_message(path: Path) -> str:
    """The reader's message for a project pointing to the GOVERNANCE.md at `path`."""
    with pytest.raises(InputError) as raised:
        only_project(governance=str(path))
    return str(raised.value)


@pytest.mark.parametrize("part", ["In", "Open", "Out", "Maybe"])
def test_scope_with_a_subsection_other_than_open_questions_is_rejected(part: str, governance_file: Path) -> None:
    """Scope holds its items directly under its heading, with Open questions its one subsection; an In
    heading over the items is rejected like any other subsection."""
    governance_file.write_text(GOVERNANCE.replace("### Open questions", f"### {part}"))
    assert governance_message(governance_file) == (
        f"{NAMED}: governance file {governance_file}: '## Scope' holds its items directly and allows only "
        f"'### Open questions', not '### {part}'")


def test_scope_items_alone_are_what_is_in(governance_file: Path) -> None:
    """A Scope with no Open questions subsection holds only what is in."""
    governance_file.write_text(GOVERNANCE.replace("### Open questions\n- Whether a fifth section is needed.\n", ""))
    demo = only_project(governance=str(governance_file))
    assert (demo.scope_in, demo.scope_open) == (("The four sections.",), ())


@pytest.mark.parametrize("slug", ["P1", "O1", "Dates-hold", "dates_hold", "dates--hold", "-dates", "dates hold"])
def test_a_slug_of_the_wrong_shape_is_rejected_naming_the_slug_form(slug: str, tmp_path: Path) -> None:
    path = write_governance(tmp_path / "repo", [("why", "A goal.")], objectives=[(slug, "It holds.", "")])
    assert governance_message(path) == (f"{NAMED}: governance file {path}: project {DEMO}: objective slug "
                                        f"{slug!r} must be lowercase letters and digits joined by hyphens")


def test_a_slug_twice_in_one_section_is_rejected(tmp_path: Path) -> None:
    path = write_governance(tmp_path / "repo", [("why", "A."), ("why", "B.")])
    assert governance_message(path) == (
        f"{NAMED}: governance file {path}: project {DEMO}: statement slug why appears twice (purpose)")


def test_only_an_objective_carries_a_check() -> None:
    goal = (Statement("why", "A goal."),)
    checked = (Statement("checked", "Text.", "Look."),)
    with pytest.raises(DomainError, match="^project demo: purpose statement checked cannot carry a check$"):
        Project("demo", "Demo", "Text.", "research", purpose=checked)
    with pytest.raises(DomainError, match="^project demo: intent statement checked cannot carry a check$"):
        Project("demo", "Demo", "A goal.", "research", purpose=goal, intent=checked)
    assert Project("demo", "Demo", "A goal.", "research", purpose=goal, objectives=checked).objectives == checked


def test_the_pointer_is_read_from_the_repository(governance_file: Path) -> None:
    demo = only_project(governance=str(governance_file))
    assert demo.purpose == (
        Statement("lives-in-its-repo", "Show that a project's governance can live in its own repository."),
        Statement("citable", "Keep its slugs citable."))
    assert demo.goal == "Show that a project's governance can live in its own repository. Keep its slugs citable."
    assert demo.intent == (Statement("small-increments", "Small increments, each checked."),)
    assert demo.objectives == (
        Statement("read-at-load", "The file is read at load. Every time", "cranepm load passes."),
        Statement("brief-shows-all", "The brief shows every section, continued on a second line."))
    assert (demo.scope_in, demo.scope_open) == (("The four sections.",), ("Whether a fifth section is needed.",))
    assert demo.governance_path == str(governance_file)


def test_a_file_repeating_a_slug_is_rejected_naming_it(governance_file: Path) -> None:
    governance_file.write_text(GOVERNANCE.replace("- brief-shows-all. The brief", "- citable. The brief"))
    with pytest.raises(InputError) as raised:
        only_project(governance=str(governance_file))
    assert str(raised.value) == (f"{NAMED}: governance file {governance_file}: "
                                 f"project {DEMO}: statement slug citable appears twice (purpose and objective)")


def test_a_malformed_slug_after_a_statement_is_rejected_not_merged_into_it(governance_file: Path) -> None:
    governance_file.write_text(GOVERNANCE.replace("- brief-shows-all. The brief", "- brief_shows_all. The brief"))
    with pytest.raises(InputError) as raised:
        only_project(governance=str(governance_file))
    assert str(raised.value) == (f"{NAMED}: governance file {governance_file}: project {DEMO}: objective slug "
                                 "'brief_shows_all' must be lowercase letters and digits joined by hyphens")


def test_cranepms_own_governance_file_loads() -> None:
    own = only_project(governance=str(REPO_ROOT / "GOVERNANCE.md"))
    assert own.purpose and own.objectives
    assert all(o.check for o in own.objectives)


def test_a_missing_governance_file_names_it(tmp_path: Path) -> None:
    missing = tmp_path / "nowhere" / "GOVERNANCE.md"
    with pytest.raises(InputError) as raised:
        only_project(governance=str(missing))
    assert str(raised.value) == f"{NAMED}: governance file {missing} not found; {MOVED_POINTER}"


# A project's governance comes only from the GOVERNANCE.md its pointer names:
# governance held in a node, or no pointer at all, is a load error naming the project and the fix.

FIX = ("it names no governance; write its GOVERNANCE.md in one of its places and point to it with "
       "`cranepm edit <id> governance=<path>/GOVERNANCE.md`")


def test_governance_held_in_a_node_is_rejected_naming_the_project(governance_file: Path) -> None:
    assert message(governance=str(governance_file), purpose=PURPOSE).splitlines() == [
        f"nodes: {NAMED}: purpose is not a field of a project"]
    assert message(governance=str(governance_file), intent=[{"id": "a-standard", "text": "Inline."}]).splitlines() == [
        f"nodes: {NAMED}: intent is not a field of a project"]
    assert message(governance={"purpose": PURPOSE}).startswith(f"nodes: {NAMED}: governance: Input should be a valid string")


def test_a_project_with_no_governance_pointer_is_rejected_naming_the_project_and_the_fix() -> None:
    assert message() == f"nodes: {NAMED}: {FIX}"


def test_the_old_goal_field_is_rejected_naming_the_project(governance_file: Path) -> None:
    assert message(governance=str(governance_file), goal="A goal.") == f"nodes: {NAMED}: goal is not a field of a project"


def test_projects_naming_no_governance_fail_the_load_naming_every_such_project(tmp_path: Path) -> None:
    home = write_data_home(tmp_path / "data")
    for pid in (PAPER, TALK):
        update_node(home, pid, governance=None)
    result = cli("load", "--data-home", home, "--db", tmp_path / "s.db")
    assert result.returncode == 1
    errors = [line for line in result.stderr.splitlines() if line.startswith(f"{TECHNICAL_NAME}: error: ")]
    line = {r["id"]: n for n, r in enumerate(records(home), start=1)}
    assert errors == [
        f"{TECHNICAL_NAME}: error: {home}/nodes.jsonl line {line[PAPER]}: project {PAPER} (Fixture paper): {FIX}",
        f"{TECHNICAL_NAME}: error: {home}/nodes.jsonl line {line[TALK]}: project {TALK} (Fixture talk): {FIX}",
    ]
    assert not (tmp_path / "s.db").exists()


# A relative pointer names a file in the data home: read with no data home, it is refused saying so; read
# in one, it is that file, wherever the data home lies.
def test_a_relative_pointer_is_refused_where_no_data_home_is_read() -> None:
    assert message(governance="repo/GOVERNANCE.md") == (
        f"{NAMED}: governance path 'repo/GOVERNANCE.md' is relative to the data home, and no data home is read here")


def test_a_relative_pointer_names_the_file_in_the_data_home(governance_file: Path) -> None:
    home = governance_file.parent.parent
    project_read = state_from_mapping(project(governance="repo/GOVERNANCE.md"), home=home).projects[0]
    assert project_read.governance_path == str(home / "repo" / "GOVERNANCE.md")


# A pointer after WORKSPACE_PREFIX names a file in the workspace the settings name, as a place does, so it is found
# wherever the workspace lies on each machine; with no workspace set it is refused saying so.
def test_a_pointer_relative_to_the_workspace_names_the_file_in_the_workspace(isolated_settings: Path) -> None:
    (isolated_settings / "repo").mkdir()
    (isolated_settings / "repo" / "GOVERNANCE.md").write_text(GOVERNANCE)
    demo = only_project(governance=f"{WORKSPACE_PREFIX}repo/GOVERNANCE.md")
    assert demo.governance_path == str(isolated_settings / "repo" / "GOVERNANCE.md")
    assert demo.purpose[0].id == "lives-in-its-repo"


def test_a_pointer_relative_to_the_workspace_is_refused_where_no_workspace_is_set() -> None:
    settings_path().write_text("")
    assert message(governance=f"{WORKSPACE_PREFIX}repo/GOVERNANCE.md") == (
        f"{NAMED}: governance path '{WORKSPACE_PREFIX}repo/GOVERNANCE.md' is relative to the workspace, and no "
        f"workspace is set; set {WORKSPACE_KEY}, the folder places are recorded relative to, in the settings")


@pytest.mark.parametrize("within", ["", "/repo/GOVERNANCE.md", "~/repo/GOVERNANCE.md"])
def test_a_pointer_relative_to_the_workspace_names_a_path_within_it(within: str) -> None:
    assert message(governance=f"{WORKSPACE_PREFIX}{within}") == (
        f"{NAMED}: governance path '{WORKSPACE_PREFIX}{within}' names no path within the workspace after "
        f"{WORKSPACE_PREFIX}, such as {WORKSPACE_PREFIX}code/demo/GOVERNANCE.md")


def test_a_file_without_a_purpose_is_rejected_naming_it(governance_file: Path) -> None:
    governance_file.write_text(GOVERNANCE.replace("## Purpose", "## Why"))
    with pytest.raises(InputError) as raised:
        only_project(governance=str(governance_file))
    assert str(raised.value) == (f"{NAMED}: governance file {governance_file} has no '## Purpose' statement (- a-slug. "
                                 "text); a project states its purpose, intent and objectives")


def test_a_purpose_heading_with_no_statement_fails_the_load_naming_the_project(tmp_path: Path) -> None:
    governance = tmp_path / "repo" / "GOVERNANCE.md"
    governance.parent.mkdir()
    governance.write_text("# Governance\n\n## Purpose\n\n## Intent\n- small-increments. Small increments.\n\n"
                          "## Objectives\n- contract-carries. The contract carries it.\n")
    home = write_data_home(tmp_path / "data")
    point_governance(home, PAPER, governance)
    result = cli("load", "--data-home", home, "--db", tmp_path / "s.db")
    assert result.returncode == 1
    assert result.stderr.splitlines()[-1] == (
        f"{TECHNICAL_NAME}: error: project {PAPER} (Fixture paper): governance file {governance} has no '## Purpose' statement "
        "(- a-slug. text); a project states its purpose, intent and objectives")
    assert not (tmp_path / "s.db").exists()


# A project exists only with its purpose, intent and objectives: a GOVERNANCE.md
# missing any one of the three, or holding its heading with no statement, fails `cranepm load`, naming
# the project and the section.

FULL = ("# Governance\n\n## Purpose\n- why. A goal.\n\n## Intent\n- small-increments. Small increments.\n\n"
        "## Objectives\n- contract-carries. The contract carries it.\n")


@pytest.mark.parametrize("section", ["Purpose", "Intent", "Objectives"])
@pytest.mark.parametrize("how", ["missing", "empty"])
def test_a_governance_missing_a_section_fails_the_load_naming_the_project(section: str, how: str,
                                                                          tmp_path: Path) -> None:
    governance = tmp_path / "repo" / "GOVERNANCE.md"
    governance.parent.mkdir()
    statement = next(line for line in FULL.splitlines() if line.startswith("- ") and
                     FULL.index(line) > FULL.index(f"## {section}"))
    text = FULL.replace(f"{statement}\n", "")
    governance.write_text(text.replace(f"## {section}\n", "") if how == "missing" else text)
    home = write_data_home(tmp_path / "data")
    point_governance(home, PAPER, governance)
    result = cli("load", "--data-home", home, "--db", tmp_path / "s.db")
    assert result.returncode == 1
    assert [line for line in result.stderr.splitlines() if line.startswith(f"{TECHNICAL_NAME}: error: ")] == [
        f"{TECHNICAL_NAME}: error: project {PAPER} (Fixture paper): governance file {governance} has no '## {section}' statement "
        "(- a-slug. text); a project states its purpose, intent and objectives"]
    assert not (tmp_path / "s.db").exists()


def test_a_governance_holding_all_three_loads(tmp_path: Path) -> None:
    """The control for the test above: the same file with all three sections loads."""
    governance = tmp_path / "repo" / "GOVERNANCE.md"
    governance.parent.mkdir()
    governance.write_text(FULL)
    home = write_data_home(tmp_path / "data")
    point_governance(home, PAPER, governance)
    result = cli("load", "--data-home", home, "--db", tmp_path / "s.db")
    assert result.returncode == 0, result.stderr


def test_scope_text_that_is_not_an_item_is_rejected_naming_the_file(governance_file: Path) -> None:
    governance_file.write_text(GOVERNANCE.replace("## Scope\n", "## Scope\nWhat the work covers.\n"))
    with pytest.raises(InputError) as raised:
        read_governance_file(governance_file, "project demo")
    assert str(raised.value) == f"project demo: governance file {governance_file}: '## Scope' must be a list of items"


def test_objectives_without_slugs_are_rejected_naming_the_file(governance_file: Path) -> None:
    governance_file.write_text(GOVERNANCE.replace("- read-at-load. The file is read at load.", "The file is read at load."))
    with pytest.raises(InputError, match=re.escape(
            f"governance file {governance_file}: '## Objectives' must be a list of statements, '- a-slug. text'")):
        read_governance_file(governance_file, "project demo")


TASK = task_record("dem00001", DEMO, title="T", hours=1)


def with_task(**task_fields: object) -> dict[str, object]:
    inputs = project(governance=scratch_governance("demo", [("why", "A goal.")], [("a-standard", "A standard.")],
                                                   [("holds", "It holds.", "")]))
    inputs["task_types"] = [{"name": "code"}]
    inputs["resources"] = [{"id": "human", "name": "Alex", "kind": "renewable", "unit": "hours", "capacity": 1}]
    inputs["nodes"].append({**TASK, **task_fields})  # type: ignore[attr-defined]
    return inputs


def test_a_task_serves_an_objective_of_its_project() -> None:
    assert state_from_mapping(with_task(serves=["holds"])).tasks[0].serves == ("holds",)


# serves is required for every open task, since every project has objectives; a done or
# cancelled task, and a group, may leave it empty.

SERVES_REQUIRED = ("nodes: serves is required: an open task whose nearest project's governance has objectives "
                   "names the objectives it serves, and these name none:")


@pytest.mark.parametrize("status", ["not_started", "in_progress"])
def test_an_open_task_serving_no_objective_fails_naming_it_with_its_title(status: str) -> None:
    extra: dict[str, object] = ({"actual_start": "2026-11-16T14:00:00Z", "remaining_hours": 1}
                                if status == "in_progress" else {})
    with pytest.raises(InputError) as raised:
        state_from_mapping(with_task(status=status, **extra))
    assert str(raised.value) == f"{SERVES_REQUIRED}\ndem00001  T (project {DEMO})"


def test_done_and_cancelled_tasks_and_groups_need_no_serves() -> None:
    finished = "2026-11-16T14:00:00Z"
    for fields in ({"status": "done", "actual_start": finished, "actual_finish": finished}, {"status": "cancelled"}):
        assert state_from_mapping(with_task(**fields)).tasks[0].serves == ()
    inputs = with_task(serves=["holds"], parent="dem00002")
    inputs["nodes"].append(group_record("dem00002", "Group", DEMO))  # type: ignore[attr-defined]
    state = state_from_mapping(inputs)
    assert [t.serves for t in state.tasks] == [("holds",)] and [g.id for g in state.groups] == ["dem00002"]


@pytest.mark.parametrize("slug", ["missing", "why", "a-standard"])
def test_a_task_serving_a_slug_that_is_no_objective_is_rejected_naming_task_slug_and_project(slug: str) -> None:
    with pytest.raises(InputError) as raised:
        state_from_mapping(with_task(serves=[slug]))
    assert str(raised.value) == (f"nodes: dem00001: serves {slug}, which is not an objective of project {DEMO}, "
                                 "its nearest project")


# A done or cancelled task keeps what it served, which its commits record with the governance's blob: a revision
# that retires an objective keeps it as it was, and the load checks only open tasks against the objectives now held.

FINISHED = "2026-11-16T14:00:00Z"


@pytest.mark.parametrize("fields", [{"status": "done", "actual_start": FINISHED, "actual_finish": FINISHED},
                                    {"status": "cancelled"}], ids=["done", "cancelled"])
def test_a_closed_task_keeps_an_objective_its_governance_no_longer_holds(fields: dict[str, object]) -> None:
    assert state_from_mapping(with_task(serves=["retired-objective"], **fields)).tasks[0].serves == ("retired-objective",)


def test_every_task_break_is_named_in_one_error_a_line_each() -> None:
    inputs = with_task(serves=["gone-one", "holds", "gone-two"], owner="nobody")
    inputs["nodes"].append(task_record("dem00002", DEMO, title="U", hours=1, type="essay",  # type: ignore[attr-defined]
                                       dependencies=[{"predecessor": "dem00009"}]))
    with pytest.raises(InputError) as raised:
        state_from_mapping(inputs)
    assert str(raised.value) == (
        f"nodes: dem00001: serves gone-one, which is not an objective of project {DEMO}, its nearest project\n"
        f"dem00001: serves gone-two, which is not an objective of project {DEMO}, its nearest project\n"
        "dem00001: unknown owner 'nobody'\n"
        "dem00002: task type 'essay' is not registered\n"
        "dem00002: unknown predecessor 'dem00009'; a predecessor is a task or a group\n"
        f"{SERVES_REQUIRED.removeprefix('nodes: ')}\ndem00002  U (project {DEMO})")


def test_the_briefs_show_statements_checks_and_serves(tmp_path: Path, governance_file: Path) -> None:
    home = write_data_home(tmp_path / "data")
    point_governance(home, PAPER, governance_file)
    serve(home, PAPER, ["read-at-load"])
    update_node(home, "kvksfbxw", serves=["brief-shows-all"])
    commit_all(home, "fx points to its repository's governance")
    db = tmp_path / "s.db"
    loaded = cli("load", "--data-home", home, "--db", db)
    assert loaded.returncode == 0, loaded.stderr
    brief = cli("brief", PAPER, "--as-project", "--db", db, "--data-date", DATA_DATE).stdout
    assert f"\ngovernance: {governance_file} · purpose 2 · intent 1 · objectives 2\n" in brief
    row = next(line for line in brief.splitlines() if line.strip().startswith("kvksfbxw "))
    assert row.endswith("  brief-shows-all")
    task = cli("brief", "kvksfbxw", "--db", db, "--data-date", DATA_DATE).stdout
    assert re.search(r"^Serves +: brief-shows-all$", task, re.M)
    # the goal's first statement, continued on a second line, and the brief that shows the rest
    assert f"\nGOAL\nShow that a project's governance can live in its own repository. (+1 more: {TECHNICAL_NAME} brief {PAPER})\n" in task
    assert ("\ngoal: Show that a project's governance can live in its own repository. Keep its slugs citable.\n"
            in brief)
