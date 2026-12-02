"""The writers of the data home, `cranepm add`, `cranepm edit` and `cranepm status` with the post-commit
hook's `status --commit`, read, change, commit and write nodes.jsonl under one lock (`locked`,
cranepm/cli/datahome.py), so no write is lost.

Each test runs on the fixture as a data home in git, with the data home's pre-commit hook installed
and slowed by a second, so a writer's commit is long enough for another started with it to fall
inside it: without the lock, both read the same nodes and the later write drops the other's change.
A lock held past the bound refuses a writer with nothing written, and the hook's run fails open: the
commit it records stands, and a warning says how to record its effect. The lock is the kernel's, so a
writer killed while holding it frees it.
"""

import fcntl
import os
import signal
import subprocess
import sys
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

import pytest

from cranepm.cli import datahome
from cranepm.cli.hook import HOOK
from cranepm.cli.main import main
from cranepm.cli.nodes import parse
from datahome_builder import commit_all, git, records, write_data_home
from scratch_governance import PAPER

ROOT = Path(__file__).resolve().parents[2]
TASK = "kvksfbxw"  # Review analysis, not started
BOUND = 0.3  # seconds: the bound the tests of a held lock wait


def writer(*args: str | Path) -> subprocess.Popen[str]:
    return subprocess.Popen([sys.executable, "-m", "cranepm.cli.main", *map(str, args)], stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE, text=True, cwd=ROOT)


@pytest.fixture()
def home(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """The fixture as a data home in git, its pre-commit hook installed and taking a second."""
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "share"))
    built = write_data_home(tmp_path / "data")
    commit_all(built, "fixture as a data home")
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


def test_two_writers_started_at_once_both_land_each_in_its_own_commit(home: Path) -> None:
    head = git(home, "rev-parse", "HEAD").strip()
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
        home: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    monkeypatch.setattr(datahome, "LOCK_WAIT", BOUND)
    before, head = (home / "nodes.jsonl").read_bytes(), git(home, "rev-parse", "HEAD")
    with held(home):
        made = main(["edit", TASK, "hours=5", "--data-home", str(home)])
    error = capsys.readouterr().err
    assert made == 1
    assert (f"another cranepm command held the data home {home} for more than {BOUND:g} s "
            f"(the lock {datahome.lock_path(home)}), so nothing is written over what it writes; run this again "
            "once it finishes") in error
    assert (home / "nodes.jsonl").read_bytes() == before and git(home, "rev-parse", "HEAD") == head


def test_the_hooks_status_fails_open_past_the_bound_saying_how_to_record_the_commit(
        home: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    monkeypatch.setattr(datahome, "LOCK_WAIT", BOUND)
    work = tmp_path / "work"
    work.mkdir()
    git(work, "init", "-q", "-b", "main")
    git(work, "config", "user.email", "test@example.invalid")
    git(work, "config", "user.name", "test")
    (work / "a.txt").write_text("a\n")
    git(work, "add", "a.txt")
    git(work, "commit", "-q", "--no-verify", "-m", f"feat({TASK}): first pass")
    sha = git(work, "rev-parse", "HEAD").strip()
    before, head = (home / "nodes.jsonl").read_bytes(), git(home, "rev-parse", "HEAD")
    with held(home):
        made = main(["status", "--commit", "HEAD", "--repo", str(work), "--data-home", str(home)])
    error = capsys.readouterr().err
    assert made == 0   # the commit stands: the hook fails open
    assert f"cranepm: warning: another cranepm command held the data home {home} for more than {BOUND:g} s" in error
    assert (f"The commit stands; record its effect on {TASK} with "
            f"`cranepm status --commit {sha} --repo {work}`") in error
    assert (home / "nodes.jsonl").read_bytes() == before and git(home, "rev-parse", "HEAD") == head


def test_a_writer_killed_holding_the_lock_frees_it(home: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(datahome, "LOCK_WAIT", BOUND)
    holder = subprocess.Popen([sys.executable, "-c", (
        "import sys, time; from pathlib import Path; from cranepm.cli.datahome import locked\n"
        "with locked(Path(sys.argv[1])):\n    print('held', flush=True); time.sleep(60)"), str(home)],
        stdout=subprocess.PIPE, text=True, env={**os.environ, "PYTHONPATH": str(ROOT / "src")})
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
        home: Path, tmp_path: Path, isolated_settings: Path, monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str], writer_args: tuple[str, ...]) -> None:
    # Control: each runs and commits once the lock is free; held past the bound, each is refused with nothing written.
    store = tmp_path / "store.db"
    assert main(["load", "--data-home", str(home), "--db", str(store)]) == 0
    (isolated_settings / "notes").mkdir()
    if writer_args[0] == "fmt":   # a change of its own to commit: the last commit out of order, past the hook
        lines = (home / "nodes.jsonl").read_text().splitlines()
        (home / "nodes.jsonl").write_text("\n".join(reversed(lines)) + "\n")
        git(home, "commit", "-q", "--no-verify", "-am", "out of order")
    argv = [a.format(workspace=isolated_settings, store=store) for a in writer_args] + ["--data-home", str(home)]
    monkeypatch.setattr(datahome, "LOCK_WAIT", BOUND)
    snapshot = {p: p.read_bytes() for p in home.rglob("*") if p.is_file() and ".git" not in p.parts}
    head = git(home, "rev-parse", "HEAD")
    with held(home):
        assert main(argv) == 1
    assert "so nothing is written over what it writes" in capsys.readouterr().err
    assert {p: p.read_bytes() for p in home.rglob("*") if p.is_file() and ".git" not in p.parts} == snapshot
    assert git(home, "rev-parse", "HEAD") == head and list((isolated_settings / "notes").iterdir()) == []
    assert main(argv) == 0, capsys.readouterr().err
    assert git(home, "rev-parse", "HEAD") != head and git(home, "status", "--porcelain") == ""
