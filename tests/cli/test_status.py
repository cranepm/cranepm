"""`cranepm status`: it sets a task's status, actual dates and remaining
work, refuses groups and projects, and commits the change in the fixture's data home, in git, with
the note in its message, that change alone, so a change the data home holds uncommitted stays
uncommitted (tests/cli/test_data_home_commits.py holds every writer's). Status from commits, which runs through it, is tests/cli/test_status_from_commits.py.
`unchanged` commits its note alone, a decision's record that changes no node, checked as every writer's note is.
"""

import subprocess
from pathlib import Path

import pytest

from cranepm import TECHNICAL_NAME
from cranepm.cli.commits import ACCEPTS_KEY, FIELD_SEPARATOR, UNCHANGED
from cranepm.cli.nodes import named
from cranepm.cli.status import RECORDING, SAID, STATUSES
from conftest import cli, settings_naming
from datahome_builder import committed_data_home, node, update_node
from scratch_git import commit_all, git, head, last_message
from scratch_governance import PAPER

TASK = "kvksfbxw"  # Review analysis, not started


@pytest.fixture()
def home(tmp_path: Path) -> Path:
    """The fixture, in git, as the data home the settings name, with `tmp_path` as the workspace."""
    return settings_naming(committed_data_home(tmp_path / "data"), tmp_path)


def status(*args: str) -> subprocess.CompletedProcess[str]:
    return cli("status", *args)


# ----- the status command -----

def test_status_sets_a_task_in_progress_and_commits_it_with_the_note(home: Path) -> None:
    result = status(TASK, "in_progress", "--at", "2026-11-16T15:00:00Z", "--note", "Started on the train.")
    assert result.returncode == 0, result.stderr
    raw = node(home, TASK)
    assert (raw["status"], raw["actual_start"], raw["remaining_hours"]) == ("in_progress", "2026-11-16T15:00:00Z", 8)
    assert last_message(home) == "chore(kvksfbxw): started, Review analysis\n\nStarted on the train.\n\n"
    assert git(home, "status", "--porcelain") == ""


def test_remaining_work_is_set_on_a_task_in_progress_and_its_start_kept(home: Path) -> None:
    status(TASK, "in_progress", "--at", "2026-11-16T15:00:00Z")
    assert status(TASK, "remaining=3", "--at", "2026-11-17T15:00:00Z").returncode == 0
    raw = node(home, TASK)
    assert (raw["actual_start"], raw["remaining_hours"]) == ("2026-11-16T15:00:00Z", 3)
    assert last_message(home) == "chore(kvksfbxw): 3 h remaining\n\n"


def test_done_sets_the_finish_and_not_started_corrects_a_start_made_by_mistake(home: Path) -> None:
    status(TASK, "done", "--at", "2026-11-16T15:00:00Z")
    raw = node(home, TASK)
    assert (raw["status"], raw["actual_start"], raw["actual_finish"]) == ("done", "2026-11-16T15:00:00Z",
                                                                          "2026-11-16T15:00:00Z")
    assert last_message(home) == "chore(kvksfbxw): done, Review analysis\n\n"
    status(TASK, "not_started")
    assert {"actual_start", "actual_finish", "remaining_hours"}.isdisjoint(node(home, TASK))


@pytest.mark.parametrize("said", STATUSES)
def test_a_task_set_to_the_status_it_has_writes_nothing_and_says_so(home: Path,
                                                                     said: str) -> None:
    if said != "not_started":
        assert status(TASK, said, "--at", "2026-11-16T15:00:00Z").returncode == 0
    before, commit = (home / "nodes.jsonl").read_bytes(), last_message(home)
    result = status(TASK, said, "--at", "2026-11-17T15:00:00Z")
    assert result.returncode == 0, result.stderr
    assert result.stdout == f"{named(node(home, TASK))} is already {SAID[said]}; nothing changed\n"
    assert ((home / "nodes.jsonl").read_bytes(), last_message(home)) == (before, commit)


REMAINING = 3  # remaining hours a task in progress carries, kept by every way the warning names


@pytest.mark.parametrize("said, kept", [("done", "finish"), ("in_progress", "start")])
def test_an_at_the_status_does_not_use_warns_naming_ways_that_change_the_date_and_lose_nothing(
        home: Path, said: str, kept: str) -> None:
    status(TASK, "in_progress", f"remaining={REMAINING}", "--at", "2026-11-15T15:00:00Z")
    if said == "done":
        assert status(TASK, said, "--at", "2026-11-16T15:00:00Z").returncode == 0
    recorded = node(home, TASK)[f"actual_{kept}"]
    before, commit = (home / "nodes.jsonl").read_bytes(), last_message(home)
    result = status(TASK, said, "--at", "2026-11-17T15:00:00Z")
    assert result.returncode == 0, result.stderr
    assert result.stdout == f"{named(node(home, TASK))} is already {SAID[said]}; nothing changed\n"
    ways = [f"{TECHNICAL_NAME} edit {TASK} actual_{kept}=2026-11-17T15:00:00Z"]
    if said == "done":
        ways.append(f"{TECHNICAL_NAME} status {TASK} in_progress` then `{TECHNICAL_NAME} status {TASK} done --at 2026-11-17T15:00:00Z")
    assert result.stderr == (
        f"{TECHNICAL_NAME}: warning: {named(node(home, TASK))} keeps its {kept}, {recorded}, so "
        f"--at 2026-11-17T15:00:00Z is not used; to change its {kept}, run " + ", or ".join(f"`{w}`" for w in ways) + "\n")
    assert ((home / "nodes.jsonl").read_bytes(), last_message(home)) == (before, commit)
    kept_before = {k: v for k, v in node(home, TASK).items() if k != f"actual_{kept}"}
    warned = head(home)
    for way in ways:  # each way named, run from the state the warning was given in, moves the date alone
        git(home, "reset", "-q", "--hard", warned)
        for command in way.split("` then `"):
            program, *words = command.split()
            assert program == TECHNICAL_NAME and cli(*words).returncode == 0
        raw = node(home, TASK)
        assert raw[f"actual_{kept}"] == "2026-11-17T15:00:00Z"
        assert {k: v for k, v in raw.items() if k != f"actual_{kept}"} == kept_before


def test_an_at_the_status_uses_says_nothing_more(home: Path) -> None:
    status(TASK, "in_progress", "--at", "2026-11-16T15:00:00Z")
    result = status(TASK, "done", "--at", "2026-11-17T15:00:00Z")
    assert (result.returncode, result.stderr) == (0, "")
    result = status(TASK, "done", "--at", "2026-11-17T15:00:00Z")
    assert (result.returncode, result.stderr) == (0, "")


@pytest.mark.parametrize("args, reason", [
    ((PAPER, "done"), "a project's status is derived from the tasks beneath it"),
    (("hnc9x8q1", "done"), "a group's status is derived from the tasks beneath it"),
    ((TASK, "remaining=3"), "remaining hours belong to a task in progress"),
    ((TASK, "finished"), "'finished' is neither a status"),
])
def test_status_refuses_groups_projects_and_words_it_does_not_take(home: Path,
                                                                   args: tuple[str, ...], reason: str) -> None:
    before = (home / "nodes.jsonl").read_bytes()
    result = status(*args)
    assert result.returncode == 1 and reason in result.stderr, result.stderr
    assert (home / "nodes.jsonl").read_bytes() == before


def test_a_data_home_with_uncommitted_changes_commits_the_status_alone_and_keeps_the_rest(
        home: Path) -> None:
    (home / "user.toml").write_text((home / "user.toml").read_text() + "\n# Alex's edit in progress\n")
    result = status(TASK, "in_progress", "--at", "2026-11-16T15:00:00Z", "--note", "A note.")
    assert result.returncode == 0, result.stderr
    assert node(home, TASK)["status"] == "in_progress"
    assert last_message(home) == "chore(kvksfbxw): started, Review analysis\n\nA note.\n\n"
    assert git(home, "status", "--porcelain") == " M user.toml\n"
    assert "holds other uncommitted changes, left as they were: user.toml" in result.stderr


# ----- a decision's record, with no change to a node -----

def accepted(commit: str) -> str:
    """A note keeping a choice taken for review: its prose quoting the answer, and its Accepts naming `commit`."""
    return f"Kept at review.\n\n> accept\n\n{ACCEPTS_KEY} : {commit[:7]}{FIELD_SEPARATOR}the choice kept"


def test_unchanged_commits_the_note_alone_and_changes_no_node(home: Path) -> None:
    before, parent = (home / "nodes.jsonl").read_bytes(), head(home)
    result = status(TASK, UNCHANGED, "--note", accepted(parent))
    assert result.returncode == 0, result.stderr
    assert result.stdout.startswith(f"chore({TASK}): {UNCHANGED}, Review analysis; committed in the data home as ")
    assert last_message(home) == f"chore({TASK}): {UNCHANGED}, Review analysis\n\n{accepted(parent)}\n\n"
    assert git(home, "rev-parse", "HEAD~1").strip() == parent
    assert git(home, "rev-parse", "HEAD^{tree}") == git(home, "rev-parse", f"{parent}^{{tree}}")
    assert (home / "nodes.jsonl").read_bytes() == before and node(home, TASK)["status"] == "not_started"
    assert git(home, "status", "--porcelain") == ""


@pytest.mark.parametrize("args, reason", [
    ((TASK, UNCHANGED), f"the note is a decision's record, its trailer block holding one of: {', '.join(RECORDING)}"),
    ((TASK, UNCHANGED, "--note", "Prose alone."), "the note is a decision's record"),
    ((TASK, UNCHANGED, "in_progress", "--note", "{record}"), "give it alone"),
    ((TASK, UNCHANGED, "--at", "2026-11-16T15:00:00Z", "--note", "{record}"), "give it alone"),
    ((TASK, UNCHANGED, "--note", accepted("abcdef1")), "which is no commit on this repository's main branch"),
    ((PAPER, UNCHANGED, "--note", "{record}"), "a project's status is derived from the tasks beneath it"),
], ids=["no-note", "no-record", "with-a-status", "with-at", "no-such-commit", "a-project"])
def test_unchanged_refuses_anything_but_a_record_alone(home: Path, args: tuple[str, ...], reason: str) -> None:
    before = head(home)
    result = status(*(a.format(record=accepted(before)) for a in args))
    assert result.returncode == 1 and reason in result.stderr, result.stderr
    assert head(home) == before and git(home, "status", "--porcelain") == ""


# ----- reopening a closed task whose objectives are gone -----
# A done or cancelled task keeps what it served; reopened, it serves objectives its project's governance holds now,
# so the status command asks for them, naming the governance's objectives, and serves= gives them.

CLOSED = "d370knsv"  # Gather sources, done


def test_reopening_a_done_task_whose_objective_is_gone_asks_for_the_governances_objectives(home: Path) -> None:
    update_node(home, CLOSED, serves=["retired-objective"])
    commit_all(home, "the paper's governance retired the objective the done task served")
    before = head(home)
    asked = status(CLOSED, "in_progress")
    assert asked.returncode == 1
    assert (f"{named(node(home, CLOSED))} served retired-objective, which its project {PAPER}'s governance no longer "
            f"holds; reopened, it serves objectives the governance holds now. Give them with serves=, "
            f"`{TECHNICAL_NAME} status {CLOSED} in_progress serves=<objective>,...`, from: contract-carries") in asked.stderr
    assert head(home) == before
    given = status(CLOSED, "in_progress", "serves=contract-carries")
    assert given.returncode == 0, given.stderr
    assert node(home, CLOSED)["serves"] == ["contract-carries"] and node(home, CLOSED)["status"] == "in_progress"


def test_reopening_a_done_task_serving_none_asks_too(home: Path) -> None:
    asked = status(CLOSED, "not_started")
    assert asked.returncode == 1 and f"serves no objective of its project {PAPER}" in asked.stderr


def test_control_reopening_a_done_task_whose_objectives_hold_asks_nothing(home: Path) -> None:
    update_node(home, CLOSED, serves=["contract-carries"])
    commit_all(home, "the done task serves an objective the governance holds")
    reopened = status(CLOSED, "in_progress")
    assert reopened.returncode == 0, reopened.stderr


@pytest.mark.parametrize("words", [("done", "serves=contract-carries"), ("in_progress", "serves=")],
                         ids=["closing", "empty"])
def test_serves_goes_with_a_status_that_opens_the_task_and_names_one_or_more(home: Path, words: tuple[str, ...]) -> None:
    refused = status(TASK, *words)
    assert refused.returncode == 1 and "a done or cancelled task keeps what it served" in refused.stderr
