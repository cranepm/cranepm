"""Every writer of the data home commits its own change there, and only it: of one node, `cranepm add`,
`cranepm edit`, `cranepm status` and `cranepm onboard` (`commit_node`, cranepm/cli/datahome.py); of a whole
file, `cranepm register` and `cranepm fmt` (`commit_file`).

Each test runs on the fixture as a data home in git, with the data home's pre-commit hook installed
and made to keep the nodes.jsonl it checked, so a test sees that the hook checked what was
committed. Another session's change is planted uncommitted: a task added by hand to the working
file. After each writer the commit holds the writer's node alone, and the working file holds both,
the other session's change still uncommitted. A writer of a node the working file holds otherwise
than the last commit is refused, with nothing written.
"""

import json
from pathlib import Path
from typing import Any

import pytest

from cranepm.cli.datahome import WORKSPACE_KEY, settings_path
from cranepm.cli.governance import WORKSPACE_PREFIX
from cranepm.cli.hook import HOOK
from cranepm.cli.nodes import MOVED_POINTER, canonical_text, parse
from datahome_builder import committed_data_home, group_record, records, update_node, write_records
from scratch_git import commit_all, git
from scratch_governance import FIXTURE_ROOT, PAPER, TALK
from conftest import cli

TASK = "kvksfbxw"  # Review analysis, not started
GROUP = "hnc9x8q1"  # Analysis
THEIRS = "w7x2q9rk"  # the other session's task, added by hand and left uncommitted


@pytest.fixture()
def home(tmp_path: Path) -> Path:
    """The fixture as a data home in git, its pre-commit hook installed and keeping, in `checked`, the
    nodes.jsonl each commit's check read."""
    built = committed_data_home(tmp_path / "data")
    hook = Path(git(built, "rev-parse", "--git-path", "hooks").strip())
    hook = (hook if hook.is_absolute() else built / hook) / "pre-commit"
    hook.parent.mkdir(parents=True, exist_ok=True)
    shebang, rest = HOOK.split("\n", 1)
    hook.write_text(f'{shebang}\ngit show :nodes.jsonl > "{tmp_path / "checked"}"\n{rest}')
    hook.chmod(0o755)
    return built


def theirs(home: Path) -> dict[str, Any]:
    """Plant the other session's change: a task added to the working file, uncommitted."""
    task = {**next(r for r in records(home) if r["id"] == TASK), "id": THEIRS, "title": "Another session's task"}
    write_records(home, [*records(home), task])
    return task


def committed(home: Path) -> list[dict[str, Any]]:
    return parse(git(home, "show", "HEAD:nodes.jsonl"), "HEAD")


def subject(home: Path) -> str:
    return git(home, "log", "-1", "--format=%s")


def body(home: Path) -> str:
    return git(home, "log", "-1", "--format=%b")


def left_uncommitted(home: Path) -> list[str]:
    """The working file's lines the last commit lacks: the changes left uncommitted."""
    last = set(git(home, "show", "HEAD:nodes.jsonl").splitlines())
    return [line for line in (home / "nodes.jsonl").read_text().splitlines() if line not in last]


def assert_only_theirs_left(home: Path, tmp_path: Path, mine: dict[str, Any], planted: dict[str, Any]) -> None:
    """The commit holds `mine` and not `planted`; the working file holds both, `planted` uncommitted; the
    hook checked the committed file, which is in its canonical form."""
    ids = {r["id"]: r for r in committed(home)}
    assert ids[mine["id"]] == mine and THEIRS not in ids
    assert left_uncommitted(home) == [canonical_text([planted]).strip()]
    assert git(home, "status", "--porcelain") == " M nodes.jsonl\n"   # nothing staged: the index is the commit
    assert (tmp_path / "checked").read_text() == git(home, "show", "HEAD:nodes.jsonl")


def test_an_add_on_a_clean_data_home_keeps_it_clean(home: Path) -> None:
    made = cli("add", "group", f"parent={PAPER}", "title=Extras", "--data-home", home)
    assert made.returncode == 0, made.stderr
    ident = made.stdout.strip()
    assert len(ident) == 8 and made.stdout == f"{ident}\n"   # the id alone, for a script to take
    assert f"added group {ident} (Extras); committed in the data home as " in made.stderr
    assert subject(home) == f"chore({ident}): added, Extras\n"
    assert git(home, "status", "--porcelain") == ""


def test_an_add_commits_its_node_alone_and_another_sessions_stays_uncommitted(home: Path, tmp_path: Path) -> None:
    planted = theirs(home)
    made = cli("add", "group", f"parent={PAPER}", "title=Extras", "--note", "Found along the way.", "--data-home", home)
    assert made.returncode == 0, made.stderr
    ident = made.stdout.strip()
    mine = next(r for r in records(home) if r["id"] == ident)
    assert_only_theirs_left(home, tmp_path, mine, planted)
    assert subject(home) == f"chore({ident}): added, Extras\n" and body(home).strip() == "Found along the way."
    assert "holds other uncommitted changes, left as they were: nodes.jsonl" in made.stderr


def test_an_edit_commits_its_change_alone_and_another_sessions_stays_uncommitted(home: Path, tmp_path: Path) -> None:
    planted = theirs(home)
    made = cli("edit", "f84kdjss", "title=Collect the conference dates", "--note", "Clearer.", "--data-home", home)
    assert made.returncode == 0, made.stderr
    assert "title; committed in the data home as " in made.stdout
    mine = next(r for r in records(home) if r["id"] == "f84kdjss")
    assert_only_theirs_left(home, tmp_path, mine, planted)
    assert subject(home) == "chore(f84kdjss): edited, Collect the conference dates\n"
    assert body(home).strip() == "Changed: title.\n\nClearer."


def test_an_edit_that_changes_nothing_writes_and_commits_nothing(home: Path) -> None:
    before = git(home, "rev-parse", "HEAD")
    made = cli("edit", TASK, "title=Review analysis", "--data-home", home)
    assert made.returncode == 0 and made.stdout.endswith(": nothing changed\n"), made.stderr
    assert git(home, "rev-parse", "HEAD") == before and git(home, "status", "--porcelain") == ""


def test_a_status_commits_its_change_alone_and_another_sessions_stays_uncommitted(home: Path, tmp_path: Path) -> None:
    planted = theirs(home)
    made = cli("status", TASK, "in_progress", "--at", "2026-11-16T15:00:00Z", "--data-home", home)
    assert made.returncode == 0, made.stderr
    mine = next(r for r in records(home) if r["id"] == TASK)
    assert mine["status"] == "in_progress"
    assert_only_theirs_left(home, tmp_path, mine, planted)
    assert subject(home) == f"chore({TASK}): started, Review analysis\n"


@pytest.mark.parametrize("command", [("edit", TASK, "hours=5"), ("status", TASK, "in_progress")],
                         ids=["edit", "status"])
def test_a_writer_of_a_node_holding_an_uncommitted_change_is_refused(home: Path, command: tuple[str, ...]) -> None:
    update_node(home, TASK, title="Review analysis, retitled by another session")
    before, head = (home / "nodes.jsonl").read_bytes(), git(home, "rev-parse", "HEAD")
    made = cli(*command, "--data-home", home)
    assert made.returncode == 1, made.stdout
    assert (f"task {TASK} (Review analysis, retitled by another session) holds an uncommitted change in the "
            "data home") in made.stderr and "nothing is written" in made.stderr
    assert (home / "nodes.jsonl").read_bytes() == before and git(home, "rev-parse", "HEAD") == head


def test_an_add_resting_on_an_uncommitted_node_is_refused(home: Path) -> None:
    group = group_record("g4h8n2pd", "Another session's group", PAPER)
    write_records(home, [*records(home), group])
    before, head = (home / "nodes.jsonl").read_bytes(), git(home, "rev-parse", "HEAD")
    made = cli("add", "group", "parent=g4h8n2pd", "title=Beneath it", "--data-home", home)
    assert made.returncode == 1, made.stdout
    assert "the change rests on nodes the data home" in made.stderr and "g4h8n2pd" in made.stderr
    assert (home / "nodes.jsonl").read_bytes() == before and git(home, "rev-parse", "HEAD") == head


def test_a_commit_the_hook_refuses_writes_nothing(home: Path, tmp_path: Path) -> None:
    hook = Path(git(home, "rev-parse", "--git-path", "hooks").strip())
    ((hook if hook.is_absolute() else home / hook) / "pre-commit").write_text("#!/bin/sh\necho refused >&2\nexit 1\n")
    before, head = (home / "nodes.jsonl").read_bytes(), git(home, "rev-parse", "HEAD")
    made = cli("edit", TASK, "hours=5", "--data-home", home)
    assert made.returncode == 1 and "the data home's commit failed, so nothing is written: refused" in made.stderr
    assert (home / "nodes.jsonl").read_bytes() == before and git(home, "rev-parse", "HEAD") == head
    assert git(home, "status", "--porcelain") == ""


# The writers of a whole file, `cranepm register` (user.toml) and `cranepm fmt` (nodes.jsonl), and onboard's
# write of a project's node, commit their own change alone, as the writers of one node do. A commit that
# changes no node names the root. (`cranepm baseline save` is tested in test_baselines.py.)

def test_a_register_commits_its_entry_alone_and_another_sessions_changes_stay_uncommitted(home: Path) -> None:
    planted = theirs(home)
    user = home / "user.toml"
    user.write_text(user.read_text() + '\n[[task_types]]\nname = "theirs"\n')   # another session's entry
    made = cli("register", "category", "outreach", "--weekly-target", "2", "--data-home", home)
    assert made.returncode == 0, made.stderr
    assert "registered category outreach in " in made.stdout and "; committed in the data home as " in made.stdout
    assert subject(home) == f"chore({FIXTURE_ROOT}): registered, category outreach\n"
    committed_user = git(home, "show", "HEAD:user.toml")
    assert committed_user.endswith('\n[[categories]]\nname = "outreach"\nweekly_target_hours = 2.0\n')
    assert 'name = "theirs"' not in committed_user and 'name = "theirs"' in user.read_text()
    assert user.read_text().endswith('name = "outreach"\nweekly_target_hours = 2.0\n')
    assert THEIRS not in {r["id"] for r in committed(home)} and planted in records(home)
    assert sorted(git(home, "status", "--porcelain").splitlines()) == [" M nodes.jsonl", " M user.toml"]


def test_a_register_already_made_commits_nothing(home: Path) -> None:
    head = git(home, "rev-parse", "HEAD")
    made = cli("register", "type", "code", "--data-home", home)
    assert made.returncode == 0 and made.stdout == "task type code is already registered\n", made.stderr
    assert git(home, "rev-parse", "HEAD") == head and git(home, "status", "--porcelain") == ""


def test_a_fmt_commits_the_last_commits_canonical_form_alone(home: Path, tmp_path: Path) -> None:
    lines = (home / "nodes.jsonl").read_text().splitlines()
    (home / "nodes.jsonl").write_text("\n".join(reversed(lines)) + "\n")   # out of order, committed past the hook
    git(home, "commit", "-q", "--no-verify", "-am", "out of order")
    planted = theirs(home)
    (home / "nodes.jsonl").write_text("\n".join(reversed((home / "nodes.jsonl").read_text().splitlines())) + "\n")
    made = cli("fmt", "--data-home", home)
    assert made.returncode == 0, made.stderr
    assert "wrote its canonical form" in made.stdout and "; committed in the data home as " in made.stdout
    assert subject(home) == f"chore({FIXTURE_ROOT}): formatted, nodes.jsonl in its canonical form\n"
    assert git(home, "show", "HEAD:nodes.jsonl") == canonical_text(parse("\n".join(lines), "fixture"))
    assert (tmp_path / "checked").read_text() == git(home, "show", "HEAD:nodes.jsonl")   # the hook checked it
    assert left_uncommitted(home) == [canonical_text([planted]).strip()]
    assert (home / "nodes.jsonl").read_text() == canonical_text(records(home))
    assert git(home, "status", "--porcelain") == " M nodes.jsonl\n"


def test_a_fmt_moves_each_projects_parents_to_parent_and_commits_it_alone(home: Path, tmp_path: Path) -> None:
    """parents, the list that named a project's parent before parent did, committed past the hook: fmt moves
    one id to parent and drops an empty list, commits that through the hook, and the data home loads."""
    rooted = records(home)
    old = [{**{k: v for k, v in r.items() if k != "parent"}, "parents": [r["parent"]] if "parent" in r else []}
           if r["kind"] == "project" else r for r in rooted]
    (home / "nodes.jsonl").write_text("".join(json.dumps(r) + "\n" for r in old))
    git(home, "commit", "-q", "--no-verify", "-am", "projects carry parents")
    loaded = cli("load", "--data-home", home, "--db", tmp_path / "s.db")
    assert loaded.returncode == 1 and "parents is not a field of a project" in loaded.stderr
    made = cli("fmt", "--data-home", home)
    assert made.returncode == 0, made.stderr
    assert "3 projects' parents moved to parent" in made.stdout, made.stdout
    assert subject(home) == (f"chore({FIXTURE_ROOT}): formatted, nodes.jsonl in its canonical form; "
                             "3 projects' parents moved to parent\n")
    assert git(home, "show", "HEAD:nodes.jsonl") == canonical_text(rooted)
    assert (tmp_path / "checked").read_text() == git(home, "show", "HEAD:nodes.jsonl")   # the hook checked it
    assert git(home, "status", "--porcelain") == ""
    loaded = cli("load", "--data-home", home, "--db", tmp_path / "s.db")
    assert loaded.returncode == 0, loaded.stderr


def test_a_fmt_refuses_a_project_whose_parents_name_two_and_writes_nothing(home: Path) -> None:
    """The control: a parents holding two ids names no one parent, so fmt moves nothing and names it."""
    update_node(home, PAPER, parent=None, parents=[FIXTURE_ROOT, "xxxxxxxx"])
    git(home, "commit", "-q", "--no-verify", "-am", "two parents")
    before, head = (home / "nodes.jsonl").read_bytes(), git(home, "rev-parse", "HEAD")
    made = cli("fmt", "--data-home", home)
    assert made.returncode == 1
    assert f"project {PAPER} (Fixture paper): parents is not a field of a project" in made.stderr
    assert (home / "nodes.jsonl").read_bytes() == before and git(home, "rev-parse", "HEAD") == head


# A project's governance pointer by a path of the disk is lost when the workspace moves, as on a machine whose
# workspace lies elsewhere: fmt makes each one naming a GOVERNANCE.md in the workspace relative to it, so the data
# home loads once the workspace moves, as its places do. A pointer outside the workspace, the root's, is kept.
def move_workspace(workspace: Path, to: Path) -> None:
    """Move the workspace folder to `to`, and the settings with it."""
    workspace.rename(to)
    settings_path().write_text(f'{WORKSPACE_KEY} = "{to}"\n')


def test_a_fmt_makes_each_pointer_in_the_workspace_relative_to_it_so_a_moved_workspace_loads(
        home: Path, tmp_path: Path, isolated_settings: Path) -> None:
    workspace, moved = isolated_settings, tmp_path / "moved"
    for pid in (PAPER, TALK):
        current = Path(next(r for r in records(home) if r["id"] == pid)["governance"])
        (workspace / pid).mkdir()
        (workspace / pid / "GOVERNANCE.md").write_text(current.read_text())
        update_node(home, pid, governance=str(workspace / pid / "GOVERNANCE.md"))
    root_pointer = next(r for r in records(home) if r["id"] == FIXTURE_ROOT)["governance"]
    commit_all(home, "pointers by a path of the disk")
    move_workspace(workspace, moved)  # the control: before fmt, the moved workspace loses both
    lost = cli("load", "--data-home", home, "--db", tmp_path / "s.db")
    assert lost.returncode == 1 and lost.stderr.count(MOVED_POINTER) == 2, lost.stderr
    move_workspace(moved, workspace)
    made = cli("fmt", "--data-home", home)
    assert made.returncode == 0, made.stderr
    assert "; 2 governance pointers made relative to the workspace or the data home" in made.stdout, made.stdout
    pointers = {r["id"]: r["governance"] for r in committed(home) if r["kind"] == "project"}
    assert (pointers[PAPER], pointers[TALK], pointers[FIXTURE_ROOT]) == (
        f"{WORKSPACE_PREFIX}{PAPER}/GOVERNANCE.md", f"{WORKSPACE_PREFIX}{TALK}/GOVERNANCE.md", root_pointer)
    assert git(home, "status", "--porcelain") == ""
    assert cli("fmt", "--data-home", home, "--check").returncode == 0  # nothing left to move
    move_workspace(workspace, moved)
    loaded = cli("load", "--data-home", home, "--db", tmp_path / "s.db")
    assert loaded.returncode == 0, loaded.stderr


def test_a_fmt_of_an_uncommitted_change_alone_writes_it_and_commits_nothing(home: Path) -> None:
    theirs(home)
    (home / "nodes.jsonl").write_text("\n".join(reversed((home / "nodes.jsonl").read_text().splitlines())) + "\n")
    head = git(home, "rev-parse", "HEAD")
    made = cli("fmt", "--data-home", home)
    assert made.returncode == 0, made.stderr
    assert made.stdout.endswith("; the lines it rewrote are an uncommitted change in the data home, so nothing is "
                                "committed\n")
    assert git(home, "rev-parse", "HEAD") == head
    assert (home / "nodes.jsonl").read_text() == canonical_text(records(home))


def test_an_onboard_commits_its_projects_change_alone(home: Path, tmp_path: Path, isolated_settings: Path) -> None:
    planted = theirs(home)
    folder = isolated_settings / "notes"
    folder.mkdir()
    made = cli("onboard", folder, "--project", PAPER, "--data-home", home)
    assert made.returncode == 0, made.stderr
    assert "committed the project's change in the data home as " in made.stdout
    assert subject(home) == "chore(0ga8bnxh): onboarded, Fixture paper\n"
    assert body(home).strip() == ("Changed: places.\n\nThe folder notes is a place of project 0ga8bnxh (Fixture "
                                  "paper), by cranepm onboard.")
    mine = next(r for r in records(home) if r["id"] == PAPER)
    assert mine["places"][-1] == "notes"
    assert_only_theirs_left(home, tmp_path, mine, planted)
    assert (folder / ".cranepm").exists()


def test_an_onboard_of_a_project_holding_an_uncommitted_change_writes_nothing(home: Path, isolated_settings: Path) -> None:
    update_node(home, PAPER, title="Fixture paper, retitled by another session")
    folder = isolated_settings / "notes"
    folder.mkdir()
    before, head = (home / "nodes.jsonl").read_bytes(), git(home, "rev-parse", "HEAD")
    made = cli("onboard", folder, "--project", PAPER, "--data-home", home)
    assert made.returncode == 1 and "holds an uncommitted change in the data home" in made.stderr, made.stdout
    assert (home / "nodes.jsonl").read_bytes() == before and git(home, "rev-parse", "HEAD") == head
    assert list(folder.iterdir()) == []   # the marker too: the commit comes first
