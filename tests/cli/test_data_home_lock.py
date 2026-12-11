"""The writers of the data home, `cranepm add`, `cranepm edit` and `cranepm status` with the post-commit
hook's `status --commit`, read, change, commit and write nodes.jsonl under one lock (`locked`,
cranepm/cli/datahome.py), so no write is lost; a decision's record, `cranepm status <id> unchanged`, commits under it
too.

Each test runs on the fixture as a data home in git, with the data home's pre-commit hook installed
and slowed by a second, so a writer's commit is long enough for another started with it to fall
inside it: without the lock, both read the same nodes and the later write drops the other's change.
A lock held past the bound refuses a writer with nothing written, and the hook's run fails open: the
commit it records stands, and a warning says how to record its effect. A lock this process may not open
for writing, as a worker's shell command held to its worktree finds it, is refused the same way, naming the
held shell. Onboarding holds the lock across the data home's commit and its place's, whose hooks take none for
that record of a project, so it waits on none of them. The lock is the kernel's, so a
writer killed while holding it frees it.
"""

import fcntl
import signal
import subprocess
import sys
import time
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

import pytest

from cranepm.cli import datahome
from cranepm.cli.commits import ACCEPTS_KEY, UNCHANGED
from cranepm.cli.hook import HOOK
from cranepm.cli.nodes import parse
from conftest import cli, cranepm_program, as_program, settings_naming
from datahome_builder import committed_data_home, records
from scratch_git import commit_file, git, head as head_of, new_repo
from scratch_governance import PAPER

TASK = "kvksfbxw"  # Review analysis, not started
BOUND = 0.3  # seconds: the bound the tests of a held lock wait


def writer(*args: str | Path) -> subprocess.Popen[str]:
    """A writer started as a program of its own, so two run at once."""
    return subprocess.Popen([*cranepm_program(), *map(str, args)], stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                            text=True)


@pytest.fixture()
def home(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """The fixture as a data home in git, its pre-commit hook installed and taking a second."""
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "share"))
    built = committed_data_home(tmp_path / "data")
    hook = Path(git(built, "rev-parse", "--git-path", "hooks").strip())
    hook = (hook if hook.is_absolute() else built / hook) / "pre-commit"
    hook.parent.mkdir(parents=True, exist_ok=True)
    shebang, rest = HOOK.split("\n", 1)
    hook.write_text(f"{shebang}\nsleep 1\n{rest}")
    hook.chmod(0o755)
    return built


@contextmanager
def held(home: Path) -> Iterator[None]:
    """The data home's lock, held by the test on a file handle of its own."""
    with datahome.lock_path(home).open("a") as handle:
        fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield


def test_the_lock_lies_in_the_git_directory_and_is_never_committed(home: Path) -> None:
    path = datahome.lock_path(home)
    assert path.resolve() == Path(git(home, "rev-parse", "--absolute-git-dir").strip()).resolve() / "cranepm.lock"
    with datahome.locked(home):
        assert path.exists()
    assert git(home, "status", "--porcelain") == ""


@as_program  # the subject is two processes writing at once
def test_two_writers_started_at_once_both_land_each_in_its_own_commit(home: Path) -> None:
    head = head_of(home)
    adding = writer("add", "group", f"parent={PAPER}", "title=Extras", "--data-home", home)
    starting = writer("status", TASK, "in_progress", "--at", "2026-11-16T15:00:00Z", "--data-home", home)
    added, started = adding.communicate(timeout=60), starting.communicate(timeout=60)
    assert adding.returncode == 0, added[1]
    assert starting.returncode == 0, started[1]
    ident = added[0].strip()
    working = {r["id"]: r for r in records(home)}
    assert ident in working and working[TASK]["status"] == "in_progress"   # both changes in the working file
    assert git(home, "show", "HEAD:nodes.jsonl") == (home / "nodes.jsonl").read_text()   # and committed
    assert git(home, "status", "--porcelain") == ""
    made = git(home, "log", "--format=%s", f"{head}..HEAD").splitlines()
    assert sorted(made) == sorted([f"chore({ident}): added, Extras", f"chore({TASK}): started, Review analysis"])
    for commit in git(home, "rev-list", f"{head}..HEAD").split():   # each commit changes its one node alone
        before = {r["id"]: r for r in parse(git(home, "show", f"{commit}~1:nodes.jsonl"), "before")}
        after = {r["id"]: r for r in parse(git(home, "show", f"{commit}:nodes.jsonl"), "after")}
        assert len({i for i in before.keys() | after.keys() if before.get(i) != after.get(i)}) == 1


def test_a_lock_held_past_the_bound_refuses_a_writer_with_nothing_written(
        home: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(datahome, "LOCK_WAIT", BOUND)
    before, head = (home / "nodes.jsonl").read_bytes(), git(home, "rev-parse", "HEAD")
    with held(home):
        made = cli("edit", TASK, "hours=5", "--data-home", home)
    error = made.stderr
    assert made.returncode == 1
    assert (f"another cranepm command held the data home {home} for more than {BOUND:g} s "
            f"(the lock {datahome.lock_path(home)}), so nothing is written over what it writes; run this again "
            "once it finishes") in error
    assert (home / "nodes.jsonl").read_bytes() == before and git(home, "rev-parse", "HEAD") == head


def test_a_decision_record_waits_for_the_lock_and_past_the_bound_is_refused_with_nothing_written(
        home: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(datahome, "LOCK_WAIT", BOUND)
    head = git(home, "rev-parse", "HEAD")
    argv = ("status", TASK, UNCHANGED, "--note", f"Kept.\n\n{ACCEPTS_KEY} : {head[:7]} | kept", "--data-home", home)
    with held(home):
        refused = cli(*argv)
    assert refused.returncode == 1 and "so nothing is written over what it writes" in refused.stderr
    assert git(home, "rev-parse", "HEAD") == head
    cli(*argv, check=True)  # control: with the lock free, it commits
    assert git(home, "rev-parse", "HEAD~1") == head


def test_the_hooks_status_fails_open_past_the_bound_saying_how_to_record_the_commit(
        home: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(datahome, "LOCK_WAIT", BOUND)
    work = new_repo(tmp_path / "work")
    sha = commit_file(work, "a.txt", "a\n", f"feat({TASK}): first pass")
    before, head = (home / "nodes.jsonl").read_bytes(), git(home, "rev-parse", "HEAD")
    with held(home):
        made = cli("status", "--commit", "HEAD", "--repo", work, "--data-home", home)
    error = made.stderr
    assert made.returncode == 0   # the commit stands: the hook fails open
    assert f"cranepm: warning: another cranepm command held the data home {home} for more than {BOUND:g} s" in error
    assert (f"The commit stands; record its effect on {TASK} with "
            f"`cranepm status --commit {sha} --repo {work}`") in error
    assert (home / "nodes.jsonl").read_bytes() == before and git(home, "rev-parse", "HEAD") == head


def test_the_hooks_status_fails_open_where_the_lock_may_not_be_written_naming_the_held_shell(
        home: Path, tmp_path: Path) -> None:
    work = new_repo(tmp_path / "work")
    sha = commit_file(work, "a.txt", "a\n", f"feat({TASK}): first pass")
    before, head = (home / "nodes.jsonl").read_bytes(), git(home, "rev-parse", "HEAD")
    lock = datahome.lock_path(home)
    lock.touch()
    lock.chmod(0o444)  # as a worker's held shell finds it: a file this process may not open for writing
    try:
        made = cli("status", "--commit", "HEAD", "--repo", work, "--data-home", home)
    finally:
        lock.chmod(0o644)
    error = made.stderr
    assert made.returncode == 0   # the commit stands: the hook fails open
    assert f"cranepm: warning: this process may not write the data home {home} (the lock {lock})" in error
    assert "held to its worktree" in error and f"`cranepm status --commit {sha} --repo {work}`" in error
    assert (home / "nodes.jsonl").read_bytes() == before and git(home, "rev-parse", "HEAD") == head


@as_program  # the subject is a process killed while it holds the lock
def test_a_writer_killed_holding_the_lock_frees_it(home: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(datahome, "LOCK_WAIT", BOUND)
    holder = subprocess.Popen([*cranepm_program(
        "import sys, time; from pathlib import Path; from cranepm.cli.datahome import locked\n"
        "with locked(Path(sys.argv[1])):\n    print('held', flush=True); time.sleep(60)"), str(home)],
        stdout=subprocess.PIPE, text=True)
    assert holder.stdout is not None and holder.stdout.readline() == "held\n"
    with pytest.raises(datahome.DataHomeLocked):
        with datahome.locked(home):
            pass
    holder.send_signal(signal.SIGKILL)
    holder.wait(timeout=10)
    with datahome.locked(home):
        pass


@pytest.mark.parametrize("writer_args", [
    ("register", "category", "outreach"),
    ("fmt",),
    ("onboard", "{workspace}/notes", "--project", PAPER),
    ("baseline", "save", "weekly", "--data-date", "2026-11-16T14:00:00Z", "--db", "{store}"),
], ids=["register", "fmt", "onboard", "baseline-save"])
def test_each_writer_of_a_whole_file_and_onboard_wait_for_the_lock(
        home: Path, tmp_path: Path, isolated_settings: Path, monkeypatch: pytest.MonkeyPatch, writer_args: tuple[str, ...]) -> None:
    # Control: each runs and commits once the lock is free; held past the bound, each is refused with nothing written.
    # Onboarding's place is a repository whose hooks read the data home the settings name, so once installed they run
    # on the place's record, and the place's own pre-commit hook writes whether the lock is held while it is made.
    store = tmp_path / "store.db"
    cli("load", "--data-home", home, "--db", store, check=True)
    settings_naming(home)
    notes, at_commit = new_repo(isolated_settings / "notes"), tmp_path / "lock-at-the-place-commit"
    pre_commit = notes / ".git" / "hooks" / "pre-commit"
    pre_commit.write_text(f"#!{sys.executable}\nimport fcntl\nwith open({str(datahome.lock_path(home))!r}, 'a') as lock:\n"
                          "    try:\n        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)\n        held = 'free'\n"
                          f"    except BlockingIOError:\n        held = 'held'\nopen({str(at_commit)!r}, 'w').write(held)\n")
    pre_commit.chmod(0o755)
    place = {p: p.read_bytes() for p in notes.rglob("*") if p.is_file()}
    if writer_args[0] == "fmt":   # a change of its own to commit: the last commit out of order, past the hook
        lines = (home / "nodes.jsonl").read_text().splitlines()
        (home / "nodes.jsonl").write_text("\n".join(reversed(lines)) + "\n")
        git(home, "commit", "-q", "--no-verify", "-am", "out of order")
    argv = [a.format(workspace=isolated_settings, store=store) for a in writer_args] + ["--data-home", str(home)]
    bound = datahome.LOCK_WAIT  # the bound the place's hooks wait, in processes of their own
    monkeypatch.setattr(datahome, "LOCK_WAIT", BOUND)
    snapshot = {p: p.read_bytes() for p in home.rglob("*") if p.is_file() and ".git" not in p.parts}
    head = git(home, "rev-parse", "HEAD")
    with held(home):
        refused = cli(*argv)
    assert refused.returncode == 1 and "so nothing is written over what it writes" in refused.stderr
    assert {p: p.read_bytes() for p in home.rglob("*") if p.is_file() and ".git" not in p.parts} == snapshot
    assert git(home, "rev-parse", "HEAD") == head and {p: p.read_bytes() for p in notes.rglob("*") if p.is_file()} == place
    started = time.monotonic()
    cli(*argv, check=True)
    took = time.monotonic() - started
    assert git(home, "rev-parse", "HEAD") != head and git(home, "status", "--porcelain") == ""
    if writer_args[0] == "onboard":  # the place's record, made under the lock, its hooks run and waiting on none
        assert git(notes, "log", "-1", "--format=%s").startswith(f"chore({PAPER}): onboarded, ")
        assert (notes / ".git" / "hooks" / "post-commit").is_file() and at_commit.read_text() == "held"
        assert took < bound / 3, took
