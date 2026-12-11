"""`cranepm roadmap <project>` (cranepm/cli/roadmap.py): a project's own groups, not archived, each before the groups
inside it, as a table of path, status and purpose, and nothing else of the plan: no task's title and no node's id, the
project's and the groups' included. The plant adds to the fixture's paper, whose group Analysis is in progress, an
outer group holding a group whose one task is done, an archived group, and a group of the talk; the paper's place, a
repository of its own in the workspace, names what stays private. Each refusal is planted on that clean plan, and the
clean plan is the refusals' control.
"""

import json
from pathlib import Path

import pytest

from cranepm.cli.roadmap import BEGIN, END, into_page
from conftest import cli, settings_naming
from datahome_builder import group_record, records, task_record, update_node, write_data_home, write_records
from scratch_git import commit_all
from scratch_governance import PAPER, TALK
from session_machine import REPO_ROOT

DATA_DATE = "2026-11-16T14:00:00Z"
ANALYSIS = "hnc9x8q1"  # the fixture's group under the paper, in progress
OUTER, INNER, OLD, TALKS = "9r000000", "9r000001", "9r000002", "9r000003"
SHIPPED, OLD_TASK, TALK_TASK = "9r000010", "9r000011", "9r000012"
REPOSITORY = "paper-dev"  # the repository holding the paper's place
ROWS = ["| Group | Status | Description |", "|---|---|---|",
        "| Release | done | Put the paper's results where readers find them. |",
        "| Release › Preprint | done | A preprint anyone can read. |",
        "| Analysis | in progress | Turn the sources into the result the draft reports. |"]  # Release started first


def planted(tmp_path: Path, **purposes: str | None) -> Path:
    """The plant loaded into a store, with the groups' purposes `purposes` give by id in place of their own."""
    workspace = tmp_path / "work"
    (workspace / REPOSITORY / ".git").mkdir(parents=True)
    home = write_data_home(tmp_path / "data")
    settings_naming(home, workspace)
    write_records(home, [*records(home),
                         group_record(OUTER, "Release", PAPER, purpose="Put the paper's results where readers find them."),
                         group_record(INNER, "Preprint", OUTER, purpose="A preprint anyone can read."),
                         task_record(SHIPPED, INNER, "contract-carries", title="Post the secret preprint", status="done",
                                     actual_start="2026-11-02T14:00:00Z", actual_finish="2026-11-02T16:00:00Z"),
                         group_record(OLD, "Old plans", PAPER, purpose="Plans set aside.", archived=True),
                         task_record(OLD_TASK, OLD, "contract-carries"),
                         group_record(TALKS, "Talks", TALK, purpose="The talk's own work."),
                         task_record(TALK_TASK, TALKS, "talk-given")])
    update_node(home, PAPER, places=[f"{REPOSITORY}/manuscript"])
    for ident, purpose in purposes.items():
        update_node(home, ident, purpose=purpose)
    commit_all(home, "the plant")
    db = tmp_path / "store.db"
    loaded = cli("load", "--data-home", home, "--db", db)
    assert loaded.returncode == 0, loaded.stderr
    return db


def roadmap(db: Path, *args: str | Path) -> tuple[int, str, str]:
    result = cli("roadmap", PAPER, *args, "--db", db, "--data-date", DATA_DATE)
    return result.returncode, result.stdout, result.stderr


def test_the_roadmap_shows_the_projects_own_groups_and_nothing_else_of_the_plan(tmp_path: Path) -> None:
    db = planted(tmp_path)
    code, out, err = roadmap(db)
    assert (code, err) == (0, "")
    assert out.splitlines() == ROWS
    nodes = [json.loads(line) for line in (tmp_path / "data" / "nodes.jsonl").read_text().splitlines()]
    assert len(nodes) > 10  # positive control on the ids looked for
    assert [n["id"] for n in nodes if n["id"] in out.lower()] == []
    assert [n["title"] for n in nodes if n["kind"] == "task" and n["title"] in out] == []
    assert "Old plans" not in out and "Talks" not in out


@pytest.mark.parametrize("ident, purpose, cause", [
    (OUTER, None, f"group {OUTER} (Release) states no purpose"),
    (OUTER, "   ", f"group {OUTER} (Release) states no purpose"),
    (INNER, "One line,\nthen another.", f"group {INNER} (Preprint): its purpose is more than one line"),
    (INNER, f"Follows task {SHIPPED.upper()}.", f"its purpose holds {SHIPPED}"),
    (INNER, f"See x{ANALYSIS}y.", f"its purpose holds {ANALYSIS}"),
    (INNER, f"Kept in {REPOSITORY.upper()}.", f"its purpose holds {REPOSITORY}"),
    (INNER, "Notes in ~/drafts.", "its purpose holds a path into the home folder"),
    (INNER, f"Notes in {Path.home()}/drafts.", "its purpose holds a path into the home folder"),
])
def test_plant_published_text_that_stays_private_is_refused_naming_its_group(tmp_path: Path, ident: str,
                                                                              purpose: str | None, cause: str) -> None:
    db = planted(tmp_path, **{ident: purpose})
    code, out, err = roadmap(db)
    assert (code, out) == (1, "")
    assert cause in err


def test_plant_a_group_whose_title_holds_an_id_is_refused(tmp_path: Path) -> None:
    db = planted(tmp_path)
    home = tmp_path / "data"
    update_node(home, INNER, title=f"Preprint {TALK_TASK}")
    commit_all(home, "an id in a title")
    assert cli("load", "--data-home", home, "--db", db).returncode == 0
    code, _, err = roadmap(db)
    assert code == 1 and f"its title holds {TALK_TASK}" in err


def test_the_page_takes_the_table_between_its_markers_and_keeps_the_rest(tmp_path: Path) -> None:
    db = planted(tmp_path)
    page = tmp_path / "roadmap.md"
    page.write_text(f"# Roadmap\n\nBefore.\n\n{BEGIN}\nA placeholder.\n{END}\n\nAfter.\n")
    code, out, err = roadmap(db, "--page", page)
    assert (code, err) == (0, "") and "wrote the roadmap of 3 groups" in out
    written = page.read_text()
    assert written == f"# Roadmap\n\nBefore.\n\n{BEGIN}\n" + "\n".join(ROWS) + f"\n{END}\n\nAfter.\n"
    assert roadmap(db, "--page", page)[0] == 0 and page.read_text() == written  # made again, the same


@pytest.mark.parametrize("text", ["# Roadmap\n", f"{BEGIN}\n", f"{END}\n{BEGIN}\n", f"{BEGIN}\n{END}\n{BEGIN}\n{END}\n"])
def test_plant_a_page_without_its_markers_once_and_in_order_is_refused_and_left_as_it_was(tmp_path: Path,
                                                                                         text: str) -> None:
    db = planted(tmp_path)
    page = tmp_path / "roadmap.md"
    page.write_text(text)
    code, _, err = roadmap(db, "--page", page)
    assert code == 1 and BEGIN in err and page.read_text() == text


def test_plant_a_refused_roadmap_keeps_the_page_as_it_was(tmp_path: Path) -> None:
    db = planted(tmp_path, **{OUTER: None})
    page = tmp_path / "roadmap.md"
    page.write_text(f"{BEGIN}\n{END}\n")
    assert roadmap(db, "--page", page)[0] == 1 and page.read_text() == f"{BEGIN}\n{END}\n"


def test_an_id_that_names_no_project_is_refused(tmp_path: Path) -> None:
    db = planted(tmp_path)
    result = cli("roadmap", ANALYSIS, "--db", db, "--data-date", DATA_DATE)
    assert result.returncode == 1 and f"no project {ANALYSIS}" in result.stderr


def test_the_manuals_roadmap_page_holds_the_markers_the_command_fills() -> None:
    page = REPO_ROOT / "manual" / "roadmap.md"
    before, _, after = page.read_text().partition(BEGIN)
    filled = into_page(page, "| a table |\n")
    assert filled.startswith(before + BEGIN + "\n| a table |\n" + END)
    assert filled.endswith(after.partition(END)[2])
