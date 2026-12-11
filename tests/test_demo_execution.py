"""demo/execution.py, the demonstration of governance-driven execution: `setup` writes the example and sets the
toolkit's place up as an evaluator's, and `verify` shows each of the five steps of a run from git, the data home
and the session's transcript, with none shown for a task the run never worked.

The live run needs a model, so the run here is scripted as the session and its worker make it: `cranepm run start`
in the place, the worker's branch in a linked worktree with one commit carrying a Decision record, its check
recorded with `cranepm record-check`, `cranepm merge` landing it, `cranepm run end`, and a transcript holding the
run's claim, as `run start` printed it, and the worker's launch, as Claude Code returns it. Each step's plant is
named where the test makes it, and each plant is caught by its own step alone.
"""

import importlib.util
import json
import os
import shlex
import subprocess
import sys
from collections.abc import Iterator
from pathlib import Path
from types import ModuleType

import pytest

from cranepm.cli.guard import DISPATCH_ENV, DISPATCH_ON, WORKER_AGENT
from cranepm.cli.onboard import AGENTS_FILE
from cranepm.cli.places import MARKER, read_marker
from cranepm.cli.report import CHECKS_REF
from cranepm.cli.runs import PROCESS_ENV
from conftest import as_program, cli, cranepm_on_path
from scratch_git import git
from session_machine import REPO_ROOT

pytestmark = as_program

SCRIPT = REPO_ROOT / "demo" / "execution.py"
AGENT = "a1b2c3d4e5f6a7b8c"  # the worker's agent id, as Claude Code names a subagent
MODEL = "claude-example-model"  # the model the scripted transcript records
FORMAT_KEYS = {"gauge", "start", "interval_s", "units"}  # the header keys the samples' README states
COLUMNS = "sample,pressure"  # the column line it states


def load() -> ModuleType:
    spec = importlib.util.spec_from_file_location("demo_execution", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


demo = load()
READER = ("import pathlib\n\n\ndef pressures(path):\n"
          "    rows = [line for line in pathlib.Path(path).read_text().splitlines() if not line.startswith('#')][1:]\n"
          "    return [float(p) if p else None for _, p in (row.split(',') for row in rows)]\n")
READER_TEST = ("import pathlib\nimport unittest\n\nfrom gauge import pressures\n\n\n"
               "class Reads(unittest.TestCase):\n    def test_the_samples_load(self):\n"
               f"        samples = pathlib.Path(__file__).parents[1] / '{demo.SAMPLES}'\n"
               "        self.assertEqual(pressures(samples / 'fg-102.csv')[3:6], [9.112, None, 9.018])\n")


def program(*args: str | Path, path: Path) -> subprocess.CompletedProcess[str]:
    """The demonstration's script, as an evaluator runs it, with `cranepm` on PATH from `path`."""
    env = {**os.environ, "PATH": f"{path}{os.pathsep}{os.environ['PATH']}"}
    return subprocess.run([sys.executable, str(SCRIPT), *map(str, args)], capture_output=True, text=True, env=env)


def transcript(path: Path, claimed: str, launched: bool = True) -> Path:
    """A session's transcript as Claude Code keeps it: `cranepm run start` and what it printed, then, when
    `launched`, the worker's launch on the task and Claude Code's result naming the agent."""
    def use(ident: str, name: str, given: dict) -> dict:
        return {"type": "assistant", "timestamp": "2026-12-15T10:00:00Z", "version": "2.1.0",
                "message": {"model": MODEL, "content": [{"type": "tool_use", "id": ident, "name": name, "input": given}]}}

    def result(ident: str, text: str) -> dict:
        return {"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": ident,
                                                         "content": [{"type": "text", "text": text}]}]}}
    lines = [use("t1", "Bash", {"command": "cranepm run start"}), result("t1", claimed)]
    if launched:
        lines += [use("t2", "Agent", {"subagent_type": WORKER_AGENT, "isolation": "worktree", "prompt": demo.TASK}),
                  result("t2", f"Async agent launched successfully.\nagentId: {AGENT} (internal ID)")]
    path.write_text("".join(json.dumps(line) + "\n" for line in lines))
    return path


@pytest.fixture(scope="module")
def ran(tmp_path_factory: pytest.TempPathFactory) -> Iterator[tuple[Path, Path, str]]:
    """The demonstration set up by its script, and a run made in it as the session and its worker make one; the
    folder, the session's transcript, and what `cranepm run start` printed in it."""
    scratch = tmp_path_factory.mktemp("demo")
    folder, shim = scratch / "demo", cranepm_on_path(scratch / "bin")
    set_up = program("setup", folder, path=shim)
    assert set_up.returncode == 0, set_up.stderr
    assert f"cd {folder / demo.EXAMPLE / demo.PLACE}\n  {demo.launch(folder)}\n" in set_up.stdout
    place = folder / demo.EXAMPLE / demo.PLACE
    with pytest.MonkeyPatch.context() as patch:
        for name, value in {**demo.local_env(folder), PROCESS_ENV: str(os.getpid()),
                            "PATH": f"{shim}{os.pathsep}{os.environ['PATH']}"}.items():
            patch.setenv(name, value)
        claimed = cli("run", "start", cwd=place, check=True).stdout
        branch = f"worktree-agent-{AGENT}"
        tree = place / ".claude" / "worktrees" / f"agent-{AGENT}"
        git(place, "worktree", "add", "-q", "-b", branch, str(tree), demo.MAIN)
        (tree / "gauge.py").write_text(READER)
        (tree / demo.TESTS / "test_gauge.py").write_text(READER_TEST)
        blob = git(place, "rev-parse", "HEAD:GOVERNANCE.md").strip()
        git(tree, "add", "-A")
        git(tree, "commit", "-q", "-m", f"feat({demo.TASK}): read the field gauges' pressure files\n\n"
            "A missed sample reads as None.\n\n"
            "Objectives:\n- field-ready : the reader loads the field trial's sample files\n\n"
            f"Serves         : workspace:{demo.PLACE.as_posix()}/GOVERNANCE.md@{blob} | field-ready\n"
            f"Decision       : take | agent | a missed sample reads as None\n")
        checked = subprocess.run(demo.CHECK.split(), cwd=tree, capture_output=True, text=True)  # its reader's test
        assert checked.returncode == 0, checked.stderr   # loads the place's samples, so it shows they are there
        cli("record-check", demo.CHECK, cwd=tree, check=True)
        cli("merge", branch, cwd=place, check=True)
        cli("run", "end", cwd=place, check=True)
        yield folder, transcript(scratch / "session.jsonl", claimed), claimed


@pytest.fixture()
def in_demo(ran: tuple[Path, Path, str], monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> tuple[Path, Path, str]:
    """The test's calls, cranepm's and git's, pointed at the demonstration's settings."""
    folder = ran[0]
    for name, value in demo.local_env(folder).items():
        monkeypatch.setenv(name, value)
    monkeypatch.setenv("PATH", f"{cranepm_on_path(tmp_path / 'bin')}{os.pathsep}{os.environ['PATH']}")
    return ran


def test_setup_refuses_a_folder_holding_files(tmp_path: Path) -> None:
    (tmp_path / "kept.txt").write_text("the evaluator's\n")
    refused = program("setup", tmp_path, path=cranepm_on_path(tmp_path / "bin"))
    assert refused.returncode == 1
    assert "already holds files" in refused.stderr
    assert sorted(p.name for p in tmp_path.iterdir()) == ["bin", "kept.txt"]


def test_the_printed_launch_sets_cranepms_folders_in_the_shell_that_starts_claude() -> None:
    """Claude Code takes no XDG_* variable from a place's settings file, so the launch sets them before `claude`,
    each a word of its own however the folder is named."""
    folder = Path("/the evaluator's demo")
    place = folder / demo.EXAMPLE / demo.PLACE
    printed = demo.live_step(folder, place).splitlines()
    cd = printed.index(f"  cd {shlex.quote(str(place))}")
    assert shlex.split(printed[cd + 1]) == [*(f"{name}={value}" for name, value in demo.local_env(folder).items()),
                                           "claude"]
    assert shlex.split(printed[cd])[1] == str(place)


def test_each_sample_file_follows_the_format_its_readme_states() -> None:
    """The four header keys, the column line, then each sample numbered from 0 with a decimal pressure or none."""
    samples = SCRIPT.parent / demo.SAMPLES
    readme = (samples / "README.md").read_text()
    assert all(f"`{key}`" in readme for key in FORMAT_KEYS) and f"`{COLUMNS}`" in readme
    files = sorted(samples.glob("*.csv"))
    assert [f"`{p.name}`" in readme for p in files] == [True] * len(files) != []
    for sample in files:
        lines = sample.read_text().splitlines()
        header = [line for line in lines if line.startswith("# ")]
        assert {line[2:].split(": ", 1)[0] for line in header} == FORMAT_KEYS, sample.name
        assert lines[len(header)] == COLUMNS, sample.name
        rows = [row.split(",") for row in lines[len(header) + 1:]]
        assert [int(number) for number, _ in rows] == list(range(len(rows))), sample.name
        assert all(pressure == "" or float(pressure) > 0 for _, pressure in rows), sample.name


def test_setup_readies_the_place_and_verify_shows_each_step_for_the_run_and_none_for_the_control(
        in_demo: tuple[Path, Path, str], tmp_path: Path) -> None:
    folder, session, _ = in_demo
    place = folder / demo.EXAMPLE / demo.PLACE
    assert read_marker(place / MARKER, str(place)).check == demo.CHECK
    assert json.loads((place / demo.SETTINGS).read_text())["env"] == {DISPATCH_ENV: DISPATCH_ON}
    assert git(place, "status", "--porcelain").strip() == ""   # the settings and the worktrees are ignored
    assert git(folder / demo.EXAMPLE / demo.DATA_HOME, "status", "--porcelain").strip() == ""
    committed = git(place, "ls-tree", "--name-only", f"{demo.MAIN}:{demo.SAMPLES}").split()
    assert committed == sorted(p.name for p in (SCRIPT.parent / demo.SAMPLES).iterdir())
    assert demo.SAMPLES_NOTE in (place / AGENTS_FILE).read_text()
    kept = tmp_path / "evidence"
    verified = program("verify", folder, "--transcript", session, "--keep", kept, path=tmp_path / "bin")
    assert verified.returncode == 0, verified.stdout + verified.stderr
    for step in demo.STEPS:
        assert f"shown    {step}: " in verified.stdout
        assert f"missing  {step}: " in verified.stdout   # the control's
    assert sorted(p.name for p in kept.iterdir()) == ["data-home-log.txt", "place-log.txt", "run.txt",
                                                      "transcript.jsonl", "verify.txt"]
    assert f"model: {MODEL}" in (kept / "run.txt").read_text()
    assert f"{demo.CHECK}{demo.NOTE_PASSED}" in (kept / "place-log.txt").read_text()   # the recorded check


def missing(folder: Path, session: Path, scratch: Path) -> list[str]:
    """The steps `verify` finds missing for the run's task."""
    calls = demo.events(session)
    return [r.step for r in demo.shown(folder, demo.TASK, calls, scratch) if not r.held]


def test_each_planted_fault_is_caught_by_its_own_step(in_demo: tuple[Path, Path, str], tmp_path: Path) -> None:
    folder, session, claimed = in_demo
    place, home = folder / demo.EXAMPLE / demo.PLACE, folder / demo.EXAMPLE / demo.DATA_HOME
    assert missing(folder, session, tmp_path) == []
    delegation, tracing, verification, integration, completion = demo.STEPS
    # The plant: a session that claimed the run but launched no worker.
    unlaunched = transcript(tmp_path / "unlaunched.jsonl", claimed, launched=False)
    assert missing(folder, unlaunched, tmp_path) == [delegation]
    work, merge = git(place, "rev-parse", "main^2").strip(), git(place, "rev-parse", "main").strip()
    # The plant: the worker's commit without its Decision record.
    untraced = git(place, "commit-tree", f"{work}^{{tree}}", "-p", f"{work}^", "-m",
                   f"feat({demo.TASK}): read the field gauges' pressure files").strip()
    git(place, "replace", work, untraced)
    assert missing(folder, session, tmp_path) == [tracing]
    git(place, "replace", "-d", work)
    # The plant: the worker's check never recorded.
    note = git(place, "notes", f"--ref={CHECKS_REF}", "show", work)
    git(place, "notes", f"--ref={CHECKS_REF}", "remove", work)
    assert missing(folder, session, tmp_path) == [verification]
    git(place, "notes", f"--ref={CHECKS_REF}", "add", "-m", note.strip(), work)
    # The plant: the landing's commit without the trailer that closes the task.
    message = git(place, "log", "-1", "--format=%B", merge).replace("Task-Status", "Status")
    unclosed = git(place, "commit-tree", f"{merge}^{{tree}}", "-p", f"{merge}^1", "-p", work, "-m", message).strip()
    git(place, "replace", merge, unclosed)
    assert missing(folder, session, tmp_path) == [integration]
    git(place, "replace", "-d", merge)
    # The plant: the data home's record closing the task, from the landing, never made.
    close = git(home, "log", "-1", "--format=%H", "--fixed-strings", f"--grep=chore({demo.TASK}): done").strip()
    unrecorded = git(home, "commit-tree", f"{close}^{{tree}}", "-p", f"{close}^", "-m", "chore: elsewhere").strip()
    git(home, "replace", close, unrecorded)
    assert missing(folder, session, tmp_path) == [completion]
    git(home, "replace", "-d", close)
    assert missing(folder, session, tmp_path) == []
