"""The root: the one project with no parent, above every other (cranepm/cli/datahome.py, `root_problem`).

`cranepm load`, and every writer, refuse a data home whose projects do not lead up to one root, saying
how to write it; a past revision, read by `cranepm diff`, is not held to it; `cranepm register` reads
only the registries, so a data home without its root can be mended. Every data home is a scratch copy
of the fixture's, whose root is FIXTURE_ROOT; expected text is written by hand.
"""

from pathlib import Path

from cranepm import TECHNICAL_NAME
from cranepm.cli.nodes import NODES_FILE
from datahome_builder import records, write_data_home, write_records
from scratch_git import commit_all
from scratch_governance import FIXTURE_ROOT, PAPER, TALK
from conftest import cli


def test_load_refuses_a_data_home_with_no_project_saying_how_to_write_its_root(tmp_path: Path) -> None:
    home = write_data_home(tmp_path / "data")
    write_records(home, [])
    result = cli("load", "--data-home", home, "--db", tmp_path / "s.db")
    assert result.returncode == 1
    assert (f"{TECHNICAL_NAME}: error: {home}: the data home has no root, the one project above all the others, "
            f"whose GOVERNANCE.md states the why of all your work; write its governance with "
            f"`{TECHNICAL_NAME} governance {home}`") in result.stderr
    assert not (tmp_path / "s.db").exists()


def test_load_refuses_two_projects_with_no_parent_naming_both(tmp_path: Path) -> None:
    home = write_data_home(tmp_path / "data")
    write_records(home, [{k: v for k, v in r.items() if k != "parent"} if r["id"] == TALK else r for r in records(home)])
    result = cli("load", "--data-home", home, "--db", tmp_path / "s.db")
    assert result.returncode == 1
    assert f"{home}: 2 projects have no parent ({TALK}, {FIXTURE_ROOT})" in result.stderr


def test_a_writer_refuses_a_second_top_project_and_keeps_the_file(tmp_path: Path) -> None:
    home = write_data_home(tmp_path / "data")
    before = (home / NODES_FILE).read_text()
    refused = cli("edit", PAPER, "parent=", "--data-home", home)
    assert refused.returncode == 1
    assert f"2 projects have no parent ({PAPER}, {FIXTURE_ROOT})" in refused.stderr
    assert (home / NODES_FILE).read_text() == before
    moved = cli("edit", PAPER, f"parent={TALK}", "--data-home", home)  # the control: a parent kept
    assert moved.returncode == 0, moved.stderr


def test_writers_mend_a_data_home_with_no_one_root_an_edit_at_a_time(tmp_path: Path) -> None:
    """Three projects with no parent: each edit giving one a parent is written, saying the root went
    unchecked, until the last gives the data home its root, and a change that breaks the rest is still refused."""
    home = write_data_home(tmp_path / "data")
    write_records(home, [{k: v for k, v in r.items() if not (k == "parent" and v == FIXTURE_ROOT)} for r in records(home)])
    commit_all(home, "three top projects")
    assert cli("edit", "kvksfbxw", "owner=nobody", "--data-home", home).returncode == 1  # the rest is checked
    first = cli("edit", TALK, f"parent={FIXTURE_ROOT}", "--data-home", home)
    assert first.returncode == 0, first.stderr
    assert (f"{TECHNICAL_NAME}: warning: the data home {home} does not load yet, so this change was checked as "
            f"`{TECHNICAL_NAME} load` reads it but for its root, which it waits on:\n  {home}: 3 projects have no parent"
            ) in first.stderr
    last = cli("edit", PAPER, f"parent={FIXTURE_ROOT}", "--data-home", home)
    assert last.returncode == 0 and "warning" not in last.stderr, last.stderr
    assert cli("load", "--data-home", home, "--db", tmp_path / "s.db").returncode == 0


def test_a_past_revision_with_no_root_is_still_read_by_diff(tmp_path: Path) -> None:
    home = write_data_home(tmp_path / "data")
    rooted = records(home)
    write_records(home, [{k: v for k, v in r.items() if not (k == "parent" and v == FIXTURE_ROOT)}
                         for r in rooted if r["id"] != FIXTURE_ROOT])
    before = commit_all(home, "two top projects, before the root")
    write_records(home, rooted)
    after = commit_all(home, "the root above them")
    result = cli("diff", before, after, "--data-home", home, "--data-date", "2026-11-16T14:00:00Z")
    assert result.returncode == 0, result.stderr


def test_register_reads_only_the_registries_so_a_data_home_without_its_root_can_be_mended(
        tmp_path: Path) -> None:
    home = write_data_home(tmp_path / "data")
    write_records(home, [])
    registered = cli("register", "category", "coastal", "--data-home", home)
    assert registered.returncode == 0, registered.stderr
    assert 'name = "coastal"' in (home / "user.toml").read_text()
