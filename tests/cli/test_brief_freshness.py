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
import sys
from pathlib import Path

import pytest

from conftest import scratch_workspace_line
from cranepm.cli.brief import ROW_SEPARATOR
from cranepm.cli.places import MARKER
from cranepm import TECHNICAL_NAME
from cranepm.cli.datahome import DATA_KEY, GOVERNANCE_SKILL, NO_DATA_HOME_YET, settings_path
from cranepm.cli.main import REBUILT
from datahome_builder import commit_all, point_governance, records, write_data_home
from scratch_governance import PAPER, scratch


def status_shown(text: str, status: str) -> bool:
    """Whether a task brief's Status row holds `status`, its label padded to any width."""
    return re.search(rf"^Status *{re.escape(ROW_SEPARATOR)}{status}$", text, re.M) is not None


ROOT = Path(__file__).resolve().parents[2]
GIT_ENV = {"GIT_AUTHOR_NAME": "test", "GIT_AUTHOR_EMAIL": "test@example.invalid",
           "GIT_COMMITTER_NAME": "test", "GIT_COMMITTER_EMAIL": "test@example.invalid"}
TASK = "kvksfbxw"  # Review analysis, not started, in the fixture paper
DATA_DATE = "2026-11-16T14:00:00Z"


@pytest.fixture()
def env(tmp_path: Path) -> dict[str, str]:
    """Settings naming the fixture, in git, as the data home, and a scratch default store."""
    home = write_data_home(tmp_path / "data")
    commit_all(home, "fixture as a data home")
    settings_path().write_text(f'{DATA_KEY} = "{home}"\n' + scratch_workspace_line())
    return {**os.environ, **GIT_ENV, "XDG_DATA_HOME": str(tmp_path / "share"), "PYTHONPATH": str(ROOT / "src")}


def store(env: dict[str, str]) -> Path:
    return Path(env["XDG_DATA_HOME"]) / TECHNICAL_NAME / f"{TECHNICAL_NAME}.db"


def cranepm(env: dict[str, str], *args: str | Path, cwd: Path = ROOT) -> subprocess.CompletedProcess[str]:
    result = subprocess.run([sys.executable, "-m", "cranepm.cli.main", *map(str, args)],
                            capture_output=True, text=True, env=env, cwd=cwd)
    assert result.returncode == 0, result.stderr
    return result


def loaded_then_done(env: dict[str, str]) -> None:
    """Build the default store, then mark the task done in the data home, with no load after it."""
    cranepm(env, "load")
    cranepm(env, "status", TASK, "done", "--at", DATA_DATE)


def test_a_status_change_shows_in_the_next_brief_with_no_load_between(env: dict[str, str]) -> None:
    loaded_then_done(env)
    first = cranepm(env, "brief", TASK, "--data-date", DATA_DATE)
    assert status_shown(first.stdout, "done")
    assert f"{TECHNICAL_NAME}: rebuilt the store, which was older than its inputs\n" in first.stderr


def test_a_store_no_older_than_the_data_home_is_read_with_no_rebuild(env: dict[str, str]) -> None:
    loaded_then_done(env)
    cranepm(env, "brief", TASK, "--data-date", DATA_DATE)
    built = store(env).stat().st_mtime_ns
    second = cranepm(env, "brief", TASK, "--data-date", DATA_DATE)
    assert status_shown(second.stdout, "done")
    assert second.stderr == ""
    assert store(env).stat().st_mtime_ns == built


def test_brief_here_rebuilds_a_store_older_than_the_data_home(env: dict[str, str], tmp_path: Path) -> None:
    place = tmp_path / "place"
    place.mkdir()
    (place / MARKER).write_text(f'project = "{PAPER}"\n')
    before = cranepm(env, "brief", "--here", "--data-date", DATA_DATE, cwd=place).stdout  # builds the missing store
    loaded_then_done(env)
    after = cranepm(env, "brief", "--here", "--data-date", DATA_DATE, cwd=place).stdout
    assert "· 7 open ·" in before and "· 6 open ·" in after


def test_planted_a_store_given_with_db_is_read_as_given_and_misses_the_change(env: dict[str, str]) -> None:
    loaded_then_done(env)
    stale = cranepm(env, "brief", TASK, "--db", store(env), "--data-date", DATA_DATE)
    assert status_shown(stale.stdout, "not_started")


def test_a_data_home_that_no_longer_loads_stops_the_brief_with_its_error(env: dict[str, str],
                                                                       tmp_path: Path) -> None:
    cranepm(env, "load")
    (tmp_path / "data" / "user.toml").write_text("not toml [")
    result = subprocess.run([sys.executable, "-m", "cranepm.cli.main", "brief", TASK, "--data-date", DATA_DATE],
                            capture_output=True, text=True, env=env, cwd=ROOT)
    assert result.returncode == 1
    assert "user.toml: not valid TOML" in result.stderr


def test_paths_under_the_home_folder_show_from_tilde_and_the_rebuilt_store_says_so_in_short_lines(
        env: dict[str, str], tmp_path: Path) -> None:
    """With HOME the scratch folder holding the data home and the store, each message that names one shows
    it from ~, and the rebuild a stale store takes is said in short lines (REBUILT). The plant, HOME
    elsewhere, shows the same messages with the full paths."""
    home = {**env, "HOME": str(tmp_path.resolve())}
    loaded = cranepm(home, "load")
    assert loaded.stdout == f"loaded 3 projects, 1 group and 13 tasks into ~/share/{TECHNICAL_NAME}/{TECHNICAL_NAME}.db\n"
    cranepm(home, "status", TASK, "done", "--at", DATA_DATE)
    rebuilt = cranepm(home, "brief", TASK, "--data-date", DATA_DATE)
    said = rebuilt.stderr.split(f"{TECHNICAL_NAME}: rebuilt", 1)[1].splitlines()  # after the places check's lines
    assert said == [" the store, which was older than its inputs", "  from ~/data",
                    "  loaded 3 projects, 1 group and 13 tasks", f"  into ~/share/{TECHNICAL_NAME}/{TECHNICAL_NAME}.db"]
    assert rebuilt.stderr.endswith(REBUILT.format(home="~/data", loaded="3 projects, 1 group and 13 tasks",
                                                  store=f"~/share/{TECHNICAL_NAME}/{TECHNICAL_NAME}.db") + "\n")
    assert cranepm(home, "fmt", "--check").stdout == "~/data/nodes.jsonl: nothing to change\n"
    settings_path().write_text(f'{DATA_KEY} = "{tmp_path / "missing"}"\n' + scratch_workspace_line())
    missing = subprocess.run([sys.executable, "-m", "cranepm.cli.main", "fmt"], capture_output=True, text=True,
                             env=home, cwd=ROOT)
    assert missing.stderr == f"{TECHNICAL_NAME}: error: {NO_DATA_HOME_YET} ~/missing: in Claude Code, type {GOVERNANCE_SKILL} to make it\n"
    elsewhere = {**env, "HOME": str(tmp_path / "elsewhere")}
    missing = subprocess.run([sys.executable, "-m", "cranepm.cli.main", "fmt"], capture_output=True, text=True,
                             env=elsewhere, cwd=ROOT)
    assert missing.stderr == (f"{TECHNICAL_NAME}: error: {NO_DATA_HOME_YET} {(tmp_path / 'missing').resolve()}: in Claude Code, type "
                              f"{GOVERNANCE_SKILL} to make it\n")


OBJECTIVE = "contract-carries"  # the objective TASK serves, stated in the fixture paper's GOVERNANCE.md
EDITED = "The contract carries the paper's schedule, its goal and every edit to its governance."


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
    cranepm(env, "load")
    return copy


def test_an_edit_to_a_projects_governance_shows_in_the_next_brief_with_no_load_between(
        env: dict[str, str], tmp_path: Path) -> None:
    """A project's GOVERNANCE.md lies outside the data home, and load reads it, so its edit makes the store
    stale. The plant, the check comparing only the data home's own files, misses the edit."""
    governance = governance_of_its_own(env, tmp_path)
    text = governance.read_text()
    stated = next(line for line in text.splitlines() if line.startswith(f"- {OBJECTIVE}. "))
    governance.write_text(text.replace(stated, f"- {OBJECTIVE}. {EDITED}"))
    brief = cranepm(env, "brief", TASK, "--data-date", DATA_DATE)
    assert EDITED in brief.stdout
    assert f"{TECHNICAL_NAME}: rebuilt the store" in brief.stderr


def test_a_projects_governance_gone_stops_the_next_brief_naming_it(env: dict[str, str], tmp_path: Path) -> None:
    governance = governance_of_its_own(env, tmp_path)
    governance.unlink()
    result = subprocess.run([sys.executable, "-m", "cranepm.cli.main", "brief", TASK, "--data-date", DATA_DATE],
                            capture_output=True, text=True, env=env, cwd=ROOT)
    assert result.returncode == 1
    assert f"governance file {governance} not found" in result.stderr


def test_a_store_that_keeps_no_record_of_its_inputs_is_rebuilt(env: dict[str, str]) -> None:
    """A store written before the record was kept has no table of it, and is older than every input."""
    cranepm(env, "load")
    connection = sqlite3.connect(store(env))
    connection.execute("DROP TABLE inputs_read")
    connection.commit()
    connection.close()
    assert f"{TECHNICAL_NAME}: rebuilt the store" in cranepm(env, "brief", TASK, "--data-date", DATA_DATE).stderr


# Run `cranepm load` with an audit hook that lists every file it opens, and print the list.
OPENED = """
import json, sys
opened = []
sys.addaudithook(lambda event, args: opened.append(args[0]) if event == "open" and isinstance(args[0], str) else None)
from cranepm.cli.main import main
main(["load"])
print(json.dumps(opened))
"""


def test_every_file_load_opens_is_in_the_stores_record(env: dict[str, str], tmp_path: Path) -> None:
    """The record is what load opens, not a list kept beside it: every file `cranepm load` opens in the
    scratch folders that hold this plan, other than the settings and the store itself, is in the
    store's record. The plant, a reader
    in load's path reading a file outside the record (a GOVERNANCE.md read with Path.read_text), is a
    file load reads that no record names, and fails here."""
    governance_of_its_own(env, tmp_path)
    run = subprocess.run([sys.executable, "-c", OPENED], capture_output=True, text=True, env=env, cwd=ROOT)
    assert run.returncode == 0, run.stderr
    opened = {Path(p).resolve() for p in json.loads(run.stdout.splitlines()[-1])}
    connection = sqlite3.connect(store(env))
    record = {Path(row[0]).resolve() for row in connection.execute("SELECT path FROM inputs_read")}
    connection.close()
    scratch_folders = {tmp_path.resolve(), scratch().resolve()}  # every input this test's plan has, and its store
    inputs = {p for p in opened if scratch_folders & set(p.parents)
              and p != settings_path().resolve() and not p.name.startswith(store(env).name)}
    assert (tmp_path / "paper" / "GOVERNANCE.md").resolve() in inputs  # the check sees load's reads at all
    assert inputs <= record, inputs - record
