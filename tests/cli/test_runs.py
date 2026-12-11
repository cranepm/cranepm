"""`cranepm run start`, `end` and `list` (cranepm/cli/runs.py): one lead runs a project at a time. In a scratch
data home and a scratch place, a git repository whose tracked marker names the project, a lead's run claims the
project in a run file beside the store, never in the data home, and prints the run's start; a second claim is
refused, naming the session that holds it, while the first is live, and claims again once the holder's
`run end` releases it, which another session's `run end` cannot. A claim whose process has exited, or whose
process id now names another process, is stale and cleared by the next claim. `run list` names each live run,
and given a folder only those whose project has a place in the git repository that holds it, from any
worktree of it. A process's start is read as `ps` shows it."""

import json
import os
import subprocess
import sys
from pathlib import Path
from typing import NamedTuple

import pytest

from cranepm import TECHNICAL_NAME
from cranepm.cli.places import MARKER, marker_text
from cranepm.cli.runs import PROCESS_ENV, RUNS, SESSION_ENV, process_started
from conftest import cli
from datahome_builder import write_data_home
from scratch_git import commit_all, git

PROJECT = "p7k2m9qa"
OTHER = "q8w3n4rt"


class Scene(NamedTuple):
    place: Path  # a repository holding the project's marker, a folder of which is the current one
    runs: Path  # the run files' folder
    home: Path  # the data home
    revision: str  # the data home's revision

    def claim(self) -> Path:
        return self.runs / f"{PROJECT}.json"


@pytest.fixture()
def scene(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Scene:
    """The scene, with this process the claiming one, in session lead-a."""
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "share"))
    home = write_data_home(tmp_path / "data")
    revision = commit_all(home, "the plan")
    place = tmp_path / "place"
    (place / "sub").mkdir(parents=True)
    (place / MARKER).write_text(marker_text(PROJECT))
    commit_all(place, "onboarded")
    monkeypatch.chdir(place / "sub")
    as_session(monkeypatch, "lead-a", os.getpid())
    return Scene(place.resolve(), tmp_path / "share" / TECHNICAL_NAME / RUNS, home, revision)


def as_session(monkeypatch: pytest.MonkeyPatch, session: str, process: int) -> None:
    monkeypatch.setenv(SESSION_ENV, session)
    monkeypatch.setenv(PROCESS_ENV, str(process))


def run(*args: str) -> tuple[int, str, str]:
    """`cranepm run *args`: its exit status, then what it printed and its errors."""
    done = cli("run", *args)
    return done.returncode, done.stdout, done.stderr


def start(scene: Scene) -> tuple[int, str, str]:
    return run("start", "--data-home", str(scene.home))


def test_a_claim_holds_the_run_and_a_second_is_refused_until_the_holder_ends_it(
        scene: Scene, monkeypatch: pytest.MonkeyPatch) -> None:
    code, out, _ = start(scene)
    assert code == 0
    assert out.splitlines()[-1] == f"the run's start, the data home's revision: {scene.revision}"
    claim = json.loads(scene.claim().read_text())
    assert {k: claim[k] for k in ("project", "place", "session", "process", "revision")} == {
        "project": PROJECT, "place": str(scene.place), "session": "lead-a", "process": os.getpid(),
        "revision": scene.revision}
    assert not list(scene.home.glob(f"**/{PROJECT}.json"))

    as_session(monkeypatch, "lead-b", os.getpid())
    code, out, err = start(scene)
    assert (code, out) == (1, "")
    assert f"project {PROJECT} is claimed by the run of session lead-a" in err and "starts nothing" in err
    code, _, err = run("end")
    assert code == 1 and "session lead-a" in err and "its claim stays" in err
    assert scene.claim().is_file()

    as_session(monkeypatch, "lead-a", os.getpid())
    assert run("end")[:2] == (0, f"released project {PROJECT}: the run of session lead-a has ended\n")
    assert not scene.claim().exists()
    assert run("end")[:2] == (0, f"no run claims project {PROJECT}\n")
    as_session(monkeypatch, "lead-b", os.getpid())
    assert start(scene)[0] == 0


def test_a_claim_whose_process_has_exited_or_was_replaced_is_stale_and_cleared(
        scene: Scene, monkeypatch: pytest.MonkeyPatch) -> None:
    session = subprocess.Popen(["sleep", "60"])
    as_session(monkeypatch, "lead-a", session.pid)
    assert start(scene)[0] == 0
    as_session(monkeypatch, "lead-b", os.getpid())
    assert start(scene)[0] == 1
    session.kill()
    session.wait()
    code, out, _ = start(scene)
    assert code == 0
    assert out.splitlines()[0] == (f"cleared the stale claim on project {PROJECT} of session lead-a, whose process "
                                   f"{session.pid} has exited")
    assert json.loads(scene.claim().read_text())["session"] == "lead-b"

    reused = json.loads(scene.claim().read_text()) | {"process_started": "Thu Jan  1 00:00:00 1970"}
    scene.claim().write_text(json.dumps(reused))
    as_session(monkeypatch, "lead-c", os.getpid())
    code, out, _ = start(scene)
    assert code == 0 and out.startswith("cleared the stale claim") and "session lead-b" in out


def test_run_list_names_the_live_runs_of_the_projects_placed_in_a_repository(
        scene: Scene, tmp_path: Path) -> None:
    assert start(scene)[0] == 0
    started = json.loads(scene.claim().read_text())["started"]
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    (elsewhere / MARKER).write_text(marker_text(OTHER))
    commit_all(elsewhere, "another project's place")
    worktree = tmp_path / "worktree"
    git(scene.place, "worktree", "add", "-q", "-b", "side", str(worktree))

    listed = (f"project {PROJECT} is claimed by the run of session lead-a (process {os.getpid()}), started "
              f"{started} in {scene.place}, at the data home's revision {scene.revision}\n")
    assert run("list")[:2] == (0, listed)
    assert run("list", str(scene.place))[:2] == (0, listed)
    assert run("list", str(worktree))[:2] == (0, listed)
    assert run("list", str(elsewhere))[:2] == (0, "")
    code, _, err = run("list", str(tmp_path))
    assert code == 1 and "in no git repository" in err


def test_a_claim_outside_any_place_is_refused(scene: Scene,
                                              monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.chdir(tmp_path)
    code, _, err = start(scene)
    assert code == 1 and "is in no place of a project" in err
    assert not list(scene.runs.glob("*.json"))


@pytest.mark.skipif(sys.platform != "darwin", reason="macOS reads the process table through libproc")
def test_a_process_start_read_from_the_process_table_is_the_one_ps_shows() -> None:
    try:
        shown = subprocess.run(["ps", "-o", "lstart=", "-p", str(os.getpid())], capture_output=True, text=True,
                               env={**os.environ, "LC_ALL": "C"}, check=True)
    except (OSError, subprocess.CalledProcessError) as error:
        pytest.skip(f"ps cannot run here, as in a worker's held shell, where a setuid program may not: {error}")
    assert process_started(os.getpid()) == shown.stdout.strip()
    assert process_started(2**22 + 7) is None
