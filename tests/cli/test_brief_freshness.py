"""`cranepm brief` reads a store no older than its inputs: when a file `cranepm load` read to build the
default store, as the store records it, no longer matches the disk, the brief rebuilds the store once
before reading it, and otherwise reads it as it is. The record is every file load opens, a project's
GOVERNANCE.md as much as the data home's own files. A store given with --db is read as given; that path
is also the planted error that shows the check is what brings a status change into the brief.
"""

import json
import os
import re
import sqlite3
import subprocess
from pathlib import Path

import pytest

from conftest import cli, cranepm_program, as_program, settings_naming
from cranepm.cli.brief import ROW_SEPARATOR
from cranepm.cli.places import MARKER
from cranepm import TECHNICAL_NAME
from cranepm.cli.datahome import GOVERNANCE_SKILL, NO_DATA_HOME_YET, settings_path
from cranepm.cli.governance import WORKSPACE_PREFIX
from cranepm.cli.main import REBUILT
from datahome_builder import committed_data_home, point_governance, records, update_node
from scratch_git import commit_all
from scratch_governance import PAPER, run_scratch


def status_shown(text: str, status: str) -> bool:
    """Whether a task brief's Status row holds `status`, its label padded to any width."""
    return re.search(rf"^Status *{re.escape(ROW_SEPARATOR)}{status}$", text, re.M) is not None


TASK = "kvksfbxw"  # Review analysis, not started, in the fixture paper
DATA_DATE = "2026-11-16T14:00:00Z"


@pytest.fixture()
def env(tmp_path: Path) -> dict[str, str]:
    """Settings naming the fixture, in git, as the data home, and a scratch default store."""
    home = committed_data_home(tmp_path / "data")
    settings_naming(home)
    return {**os.environ, "XDG_DATA_HOME": str(tmp_path / "share")}


def store(env: dict[str, str]) -> Path:
    return Path(env["XDG_DATA_HOME"]) / TECHNICAL_NAME / f"{TECHNICAL_NAME}.db"


def loaded_then_done(env: dict[str, str]) -> None:
    """Build the default store, then mark the task done in the data home, with no load after it."""
    cli("load", env=env, check=True)
    cli("status", TASK, "done", "--at", DATA_DATE, env=env, check=True)


def test_a_status_change_shows_in_the_next_brief_with_no_load_between(env: dict[str, str]) -> None:
    loaded_then_done(env)
    first = cli("brief", TASK, "--data-date", DATA_DATE, env=env, check=True)
    assert status_shown(first.stdout, "done")
    assert f"{TECHNICAL_NAME}: rebuilt the store, which was older than its inputs\n" in first.stderr


def test_a_store_no_older_than_the_data_home_is_read_with_no_rebuild(env: dict[str, str]) -> None:
    loaded_then_done(env)
    cli("brief", TASK, "--data-date", DATA_DATE, env=env, check=True)
    built = store(env).stat().st_mtime_ns
    second = cli("brief", TASK, "--data-date", DATA_DATE, env=env, check=True)
    assert status_shown(second.stdout, "done")
    assert second.stderr == ""
    assert store(env).stat().st_mtime_ns == built


def test_brief_here_rebuilds_a_store_older_than_the_data_home(env: dict[str, str], tmp_path: Path) -> None:
    place = tmp_path / "place"
    place.mkdir()
    (place / MARKER).write_text(f'project = "{PAPER}"\n')
    before = cli("brief", "--here", "--data-date", DATA_DATE, cwd=place, env=env, check=True).stdout  # builds the missing store
    loaded_then_done(env)
    after = cli("brief", "--here", "--data-date", DATA_DATE, cwd=place, env=env, check=True).stdout
    assert "· 7 open ·" in before and "· 6 open ·" in after


def test_planted_a_store_given_with_db_is_read_as_given_and_misses_the_change(env: dict[str, str]) -> None:
    loaded_then_done(env)
    stale = cli("brief", TASK, "--db", store(env), "--data-date", DATA_DATE, env=env, check=True)
    assert status_shown(stale.stdout, "not_started")


def test_a_data_home_that_no_longer_loads_stops_the_brief_with_its_error(env: dict[str, str],
                                                                       tmp_path: Path) -> None:
    cli("load", env=env, check=True)
    (tmp_path / "data" / "user.toml").write_text("not toml [")
    result = cli("brief", TASK, "--data-date", DATA_DATE, env=env)
    assert result.returncode == 1
    assert "user.toml: not valid TOML" in result.stderr


def test_paths_under_the_home_folder_show_from_tilde_and_the_rebuilt_store_says_so_in_short_lines(
        env: dict[str, str], tmp_path: Path) -> None:
    """With HOME the scratch folder holding the data home and the store, each message that names one shows
    it from ~, and the rebuild a stale store takes is said in short lines (REBUILT). The plant, HOME
    elsewhere, shows the same messages with the full paths."""
    home = {**env, "HOME": str(tmp_path.resolve())}
    loaded = cli("load", env=home, check=True)
    assert loaded.stdout == f"loaded 3 projects, 1 group and 13 tasks into ~/share/{TECHNICAL_NAME}/{TECHNICAL_NAME}.db\n"
    cli("status", TASK, "done", "--at", DATA_DATE, env=home, check=True)
    rebuilt = cli("brief", TASK, "--data-date", DATA_DATE, env=home, check=True)
    said = rebuilt.stderr.split(f"{TECHNICAL_NAME}: rebuilt", 1)[1].splitlines()  # after the places check's lines
    assert said == [" the store, which was older than its inputs", "  from ~/data",
                    "  loaded 3 projects, 1 group and 13 tasks", f"  into ~/share/{TECHNICAL_NAME}/{TECHNICAL_NAME}.db"]
    assert rebuilt.stderr.endswith(REBUILT.format(home="~/data", loaded="3 projects, 1 group and 13 tasks",
                                                  store=f"~/share/{TECHNICAL_NAME}/{TECHNICAL_NAME}.db") + "\n")
    assert cli("fmt", "--check", env=home, check=True).stdout == "~/data/nodes.jsonl: nothing to change\n"
    settings_naming(tmp_path / "missing")
    missing = cli("fmt", env=home)
    assert missing.stderr == f"{TECHNICAL_NAME}: error: {NO_DATA_HOME_YET} ~/missing: in Claude Code, type {GOVERNANCE_SKILL} to make it\n"
    elsewhere = {**env, "HOME": str(tmp_path / "elsewhere")}
    missing = cli("fmt", env=elsewhere)
    assert missing.stderr == (f"{TECHNICAL_NAME}: error: {NO_DATA_HOME_YET} {(tmp_path / 'missing').resolve()}: in Claude Code, type "
                              f"{GOVERNANCE_SKILL} to make it\n")


EDITED = "The contract carries the paper's schedule, its goal and every edit to its governance."


def edited_goal(text: str) -> str:
    """A GOVERNANCE.md's text with its first purpose statement, the goal a task brief's GOAL shows, made EDITED."""
    lines = text.splitlines(keepends=True)
    first = next(i for i, line in enumerate(lines) if line.startswith("- ") and i > lines.index("## Purpose\n"))
    lines[first] = lines[first].split(". ", 1)[0] + f". {EDITED}\n"
    return "".join(lines)


def governance_of_its_own(env: dict[str, str], tmp_path: Path) -> Path:
    """Point the fixture paper to a copy of its GOVERNANCE.md in this test's folder, the shared one
    staying unwritten, commit, and build the default store; returns the copy."""
    home = tmp_path / "data"
    shared = Path(next(r for r in records(home) if r["id"] == PAPER)["governance"])
    copy = tmp_path / "paper" / "GOVERNANCE.md"
    copy.parent.mkdir()
    copy.write_text(shared.read_text())
    point_governance(home, PAPER, copy)
    commit_all(home, "the paper's governance of its own")
    cli("load", env=env, check=True)
    return copy


def test_an_edit_to_a_projects_governance_shows_in_the_next_brief_with_no_load_between(
        env: dict[str, str], tmp_path: Path) -> None:
    """A project's GOVERNANCE.md lies outside the data home, and load reads it, so its edit makes the store
    stale. The plant, the check comparing only the data home's own files, misses the edit."""
    governance = governance_of_its_own(env, tmp_path)
    governance.write_text(edited_goal(governance.read_text()))
    brief = cli("brief", TASK, "--data-date", DATA_DATE, env=env, check=True)
    assert EDITED in brief.stdout
    assert f"{TECHNICAL_NAME}: rebuilt the store" in brief.stderr


def test_a_workspace_set_elsewhere_shows_its_governance_in_the_next_brief_with_no_load_between(
        env: dict[str, str], tmp_path: Path) -> None:
    """A pointer relative to the workspace resolves through the settings, so they are among load's inputs: set to
    another folder, holding a GOVERNANCE.md of its own, the next brief reads that one, though the first is
    unchanged. The plant, the settings read outside the record, keeps the first."""
    home = tmp_path / "data"
    shared = Path(next(r for r in records(home) if r["id"] == PAPER)["governance"]).read_text()
    for folder, text in (("first", shared), ("second", edited_goal(shared))):
        (tmp_path / folder / "paper").mkdir(parents=True)
        (tmp_path / folder / "paper" / "GOVERNANCE.md").write_text(text)
    update_node(home, PAPER, governance=f"{WORKSPACE_PREFIX}paper/GOVERNANCE.md")
    commit_all(home, "the paper's governance relative to the workspace")
    settings_naming(home, tmp_path / "first")
    assert EDITED not in cli("brief", TASK, "--data-date", DATA_DATE, env=env, check=True).stdout
    settings_naming(home, tmp_path / "second")
    brief = cli("brief", TASK, "--data-date", DATA_DATE, env=env, check=True)
    assert EDITED in brief.stdout
    assert f"{TECHNICAL_NAME}: rebuilt the store" in brief.stderr


def test_a_projects_governance_gone_stops_the_next_brief_naming_it(env: dict[str, str], tmp_path: Path) -> None:
    governance = governance_of_its_own(env, tmp_path)
    governance.unlink()
    result = cli("brief", TASK, "--data-date", DATA_DATE, env=env)
    assert result.returncode == 1
    assert f"governance file {governance} not found" in result.stderr


def test_a_store_that_keeps_no_record_of_its_inputs_is_rebuilt(env: dict[str, str]) -> None:
    """A store written before the record was kept has no table of it, and is older than every input."""
    cli("load", env=env, check=True)
    connection = sqlite3.connect(store(env))
    connection.execute("DROP TABLE inputs_read")
    connection.commit()
    connection.close()
    assert f"{TECHNICAL_NAME}: rebuilt the store" in cli("brief", TASK, "--data-date", DATA_DATE, env=env, check=True).stderr


# Run `cranepm load` with an audit hook that lists every file it opens, and print the list.
OPENED = """
import json, sys
opened = []
sys.addaudithook(lambda event, args: opened.append(args[0]) if event == "open" and isinstance(args[0], str) else None)
from cranepm.cli.main import main
main(["load"])
print(json.dumps(opened))
"""


@as_program  # an audit hook stays for the life of its process, so load runs in a fresh one
def test_every_file_load_opens_is_in_the_stores_record(env: dict[str, str], tmp_path: Path) -> None:
    """The record is what load opens, not a list kept beside it: every file `cranepm load` opens in the
    scratch folders that hold this plan, other than the settings and the store itself, is in the
    store's record. The plant, a reader
    in load's path reading a file outside the record (a GOVERNANCE.md read with Path.read_text), is a
    file load reads that no record names, and fails here."""
    governance_of_its_own(env, tmp_path)
    run = subprocess.run(cranepm_program(OPENED), capture_output=True, text=True, env=env)
    assert run.returncode == 0, run.stderr
    opened = {Path(p).resolve() for p in json.loads(run.stdout.splitlines()[-1])}
    connection = sqlite3.connect(store(env))
    record = {Path(row[0]).resolve() for row in connection.execute("SELECT path FROM inputs_read")}
    connection.close()
    scratch_folders = {tmp_path.resolve(), run_scratch().resolve()}  # every input this test's plan has, and its store
    inputs = {p for p in opened if scratch_folders & set(p.parents)
              and p != settings_path().resolve() and not p.name.startswith(store(env).name)}
    assert (tmp_path / "paper" / "GOVERNANCE.md").resolve() in inputs  # the check sees load's reads at all
    assert inputs <= record, inputs - record
