"""`cranepm status`: it sets a task's status, actual dates and remaining
work, refuses groups and projects, and commits the change in the fixture's data home, in git, with
the note in its message, that change alone, so a change the data home holds uncommitted stays
uncommitted (tests/cli/test_data_home_commits.py holds every writer's). Status from commits, which runs through it, is tests/cli/test_status_from_commits.py.
"""

import os
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

from cranepm import TECHNICAL_NAME
from cranepm.cli.datahome import DATA_KEY, WORKSPACE_KEY, settings_path
from cranepm.cli.nodes import named
from cranepm.cli.status import SAID, STATUSES
from datahome_builder import commit_all, records, write_data_home
from scratch_governance import PAPER

ROOT = Path(__file__).resolve().parents[2]
GIT_ENV = {"GIT_AUTHOR_NAME": "test", "GIT_AUTHOR_EMAIL": "test@example.invalid",
           "GIT_COMMITTER_NAME": "test", "GIT_COMMITTER_EMAIL": "test@example.invalid"}
TASK = "kvksfbxw"  # Review analysis, not started


def node(home: Path, ident: str) -> dict[str, Any]:
    return next(r for r in records(home) if r["id"] == ident)


def run(env: dict[str, str], *args: str | Path, cwd: Path = ROOT) -> subprocess.CompletedProcess[str]:
    return subprocess.run([str(a) for a in args], capture_output=True, text=True, env=env, cwd=cwd)


@pytest.fixture()
def env(tmp_path: Path) -> dict[str, str]:
    """A `cranepm` on PATH running this checkout, and settings naming the fixture, in git, as the data home."""
    home = write_data_home(tmp_path / "data")
    commit_all(home, "fixture as a data home")
    settings_path().write_text(f'{DATA_KEY} = "{home}"\n{WORKSPACE_KEY} = "{tmp_path}"\n')
    shim = tmp_path / "bin"
    shim.mkdir()
    (shim / TECHNICAL_NAME).write_text(f'#!/bin/sh\nexec "{sys.executable}" -m cranepm.cli.main "$@"\n')
    (shim / TECHNICAL_NAME).chmod(0o755)
    return {**os.environ, **GIT_ENV, "PATH": f"{shim}{os.pathsep}{os.environ['PATH']}",
            "PYTHONPATH": str(ROOT / "src")}


@pytest.fixture()
def home(env: dict[str, str], tmp_path: Path) -> Path:
    return tmp_path / "data"


def head(home: Path) -> str:
    return subprocess.run(["git", "-C", str(home), "log", "-1", "--format=%B"], capture_output=True, text=True).stdout


def status(env: dict[str, str], *args: str) -> subprocess.CompletedProcess[str]:
    return run(env, TECHNICAL_NAME, "status", *args)


# ----- the status command -----

def test_status_sets_a_task_in_progress_and_commits_it_with_the_note(env: dict[str, str], home: Path) -> None:
    result = status(env, TASK, "in_progress", "--at", "2026-11-16T15:00:00Z", "--note", "Started on the train.")
    assert result.returncode == 0, result.stderr
    raw = node(home, TASK)
    assert (raw["status"], raw["actual_start"], raw["remaining_hours"]) == ("in_progress", "2026-11-16T15:00:00Z", 8)
    assert head(home) == "chore(kvksfbxw): started, Review analysis\n\nStarted on the train.\n\n"
    assert run(env, "git", "-C", home, "status", "--porcelain").stdout == ""


def test_remaining_work_is_set_on_a_task_in_progress_and_its_start_kept(env: dict[str, str], home: Path) -> None:
    status(env, TASK, "in_progress", "--at", "2026-11-16T15:00:00Z")
    assert status(env, TASK, "remaining=3", "--at", "2026-11-17T15:00:00Z").returncode == 0
    raw = node(home, TASK)
    assert (raw["actual_start"], raw["remaining_hours"]) == ("2026-11-16T15:00:00Z", 3)
    assert head(home) == "chore(kvksfbxw): 3 h remaining\n\n"


def test_done_sets_the_finish_and_not_started_corrects_a_start_made_by_mistake(env: dict[str, str], home: Path) -> None:
    status(env, TASK, "done", "--at", "2026-11-16T15:00:00Z")
    raw = node(home, TASK)
    assert (raw["status"], raw["actual_start"], raw["actual_finish"]) == ("done", "2026-11-16T15:00:00Z",
                                                                          "2026-11-16T15:00:00Z")
    assert head(home) == "chore(kvksfbxw): done, Review analysis\n\n"
    status(env, TASK, "not_started")
    assert {"actual_start", "actual_finish", "remaining_hours"}.isdisjoint(node(home, TASK))


@pytest.mark.parametrize("said", STATUSES)
def test_a_task_set_to_the_status_it_has_writes_nothing_and_says_so(env: dict[str, str], home: Path,
                                                                     said: str) -> None:
    if said != "not_started":
        assert status(env, TASK, said, "--at", "2026-11-16T15:00:00Z").returncode == 0
    before, commit = (home / "nodes.jsonl").read_bytes(), head(home)
    result = status(env, TASK, said, "--at", "2026-11-17T15:00:00Z")
    assert result.returncode == 0, result.stderr
    assert result.stdout == f"{named(node(home, TASK))} is already {SAID[said]}; nothing changed\n"
    assert ((home / "nodes.jsonl").read_bytes(), head(home)) == (before, commit)


REMAINING = 3  # remaining hours a task in progress carries, kept by every way the warning names


@pytest.mark.parametrize("said, kept", [("done", "finish"), ("in_progress", "start")])
def test_an_at_the_status_does_not_use_warns_naming_ways_that_change_the_date_and_lose_nothing(
        env: dict[str, str], home: Path, said: str, kept: str) -> None:
    status(env, TASK, "in_progress", f"remaining={REMAINING}", "--at", "2026-11-15T15:00:00Z")
    if said == "done":
        assert status(env, TASK, said, "--at", "2026-11-16T15:00:00Z").returncode == 0
    recorded = node(home, TASK)[f"actual_{kept}"]
    before, commit = (home / "nodes.jsonl").read_bytes(), head(home)
    result = status(env, TASK, said, "--at", "2026-11-17T15:00:00Z")
    assert result.returncode == 0, result.stderr
    assert result.stdout == f"{named(node(home, TASK))} is already {SAID[said]}; nothing changed\n"
    ways = [f"{TECHNICAL_NAME} edit {TASK} actual_{kept}=2026-11-17T15:00:00Z"]
    if said == "done":
        ways.append(f"{TECHNICAL_NAME} status {TASK} in_progress` then `{TECHNICAL_NAME} status {TASK} done --at 2026-11-17T15:00:00Z")
    assert result.stderr == (
        f"{TECHNICAL_NAME}: warning: {named(node(home, TASK))} keeps its {kept}, {recorded}, so "
        f"--at 2026-11-17T15:00:00Z is not used; to change its {kept}, run " + ", or ".join(f"`{w}`" for w in ways) + "\n")
    assert ((home / "nodes.jsonl").read_bytes(), head(home)) == (before, commit)
    kept_before = {k: v for k, v in node(home, TASK).items() if k != f"actual_{kept}"}
    warned = run(env, "git", "-C", home, "rev-parse", "HEAD").stdout.strip()
    for way in ways:  # each way named, run from the state the warning was given in, moves the date alone
        assert run(env, "git", "-C", home, "reset", "-q", "--hard", warned).returncode == 0
        for command in way.split("` then `"):
            assert run(env, *command.split()).returncode == 0
        raw = node(home, TASK)
        assert raw[f"actual_{kept}"] == "2026-11-17T15:00:00Z"
        assert {k: v for k, v in raw.items() if k != f"actual_{kept}"} == kept_before


def test_an_at_the_status_uses_says_nothing_more(env: dict[str, str], home: Path) -> None:
    status(env, TASK, "in_progress", "--at", "2026-11-16T15:00:00Z")
    result = status(env, TASK, "done", "--at", "2026-11-17T15:00:00Z")
    assert (result.returncode, result.stderr) == (0, "")
    result = status(env, TASK, "done", "--at", "2026-11-17T15:00:00Z")
    assert (result.returncode, result.stderr) == (0, "")


@pytest.mark.parametrize("args, reason", [
    ((PAPER, "done"), "a project's status is derived from the tasks beneath it"),
    (("hnc9x8q1", "done"), "a group's status is derived from the tasks beneath it"),
    ((TASK, "remaining=3"), "remaining hours belong to a task in progress"),
    ((TASK, "finished"), "'finished' is neither a status"),
])
def test_status_refuses_groups_projects_and_words_it_does_not_take(env: dict[str, str], home: Path,
                                                                   args: tuple[str, ...], reason: str) -> None:
    before = (home / "nodes.jsonl").read_bytes()
    result = status(env, *args)
    assert result.returncode == 1 and reason in result.stderr, result.stderr
    assert (home / "nodes.jsonl").read_bytes() == before


def test_a_data_home_with_uncommitted_changes_commits_the_status_alone_and_keeps_the_rest(
        env: dict[str, str], home: Path) -> None:
    (home / "user.toml").write_text((home / "user.toml").read_text() + "\n# Alex's edit in progress\n")
    result = status(env, TASK, "in_progress", "--at", "2026-11-16T15:00:00Z", "--note", "A note.")
    assert result.returncode == 0, result.stderr
    assert node(home, TASK)["status"] == "in_progress"
    assert head(home) == "chore(kvksfbxw): started, Review analysis\n\nA note.\n\n"
    assert run(env, "git", "-C", home, "status", "--porcelain").stdout == " M user.toml\n"
    assert "holds other uncommitted changes, left as they were: user.toml" in result.stderr
