"""Stopping and halting a lead's run, and a refused worker launch (cranepm/cli/runs.py, the guard in
cranepm/cli/guard.py, `cranepm run stop`, `halt` and `refused`). In a scratch data home, the fixture's, and a scratch
place of its paper, a lead's run claims the paper and starts workers on two of its tasks.

While the run runs, a worker's call that stays local passes. Once it is stopped, a worker may only wind down: commit
what it has and run `cranepm`, until the grace ends, and then only `cranepm`; every other call is refused, saying
what to do, and the main session's same calls pass; a wind-down shell command that passes is marked to be held
as any other worker's (cranepm/cli/hold.py), `cranepm` alone unmarked, and a refused one is never marked. Once halted, only `cranepm` passes, and no subagent ends or takes the claim, which it may once a stop's grace has
ended. A claim the guard cannot read refuses the call. Every subagent's Agent call is
refused in a stopped or halted run. A worker's launch is refused while no run claims the project, and a launch that
passes is recorded in the run, its task the prompt's first word; a helper's launch is neither refused nor recorded.
The session the human works in, running the workers itself, is held the same in its launches of a worker alone, where
the place turns dispatch on: refused while no run claims the project, while the run is stopped and while the guard
cannot read it, and recorded, so a halt holds the tasks it started; where dispatch is off, its launch passes and is not
recorded, as before, and only the setting's one value turns it on. `run stop` waits out the grace,
then names what is left to stop. `run halt` holds each open task the run started on one decision task of the
maintainer's, once however often it runs. A refused launch, read from the PermissionDenied hook's input, holds its
task on a decision task naming the refusal and its reason, typed as a decision where the registry holds that type;
after three in a row the guard refuses every launch, and once the maintainer rules on one of them launches pass
again; a launch that passes between refusals breaks the row. The plugin's PermissionDenied hook, run as Claude Code
runs it, holds the task. The plugin's PreToolUse hook, run as Claude Code runs it, takes the session's own launch of
a worker to the guard where dispatch is on, so one with no run claimed is refused, and runs no cranepm for the
session's other calls, nor for any where dispatch is off. Where dispatch is on, the session's launch of a worker is
refused while the run's workers still running fill the agents' capacity, naming it, and while the guard cannot read
it; the plugin's PreToolUse hook, run as Claude Code runs it on the final report a worker handed in, its input as
Claude Code sent it in a real session (HOOK_INPUTS), takes the worker off the count once, and a refused launch takes it
off, so a launch after either passes; a helper's report frees nothing, and neither does the same worker's SubagentStop
input, which names it among the session's background work still running, so a worker stopped before its report stays
counted. The plugin's PreToolUse hook passes a subagent's final report in a running, stopping or halted run, whether
or not its input names the worker, with dispatch on or off and with no cranepm on PATH, and takes the worker it names
off the count. A check fed by hand, not as the plugin's hook, answers as the hook would, a launch beyond the capacity
refused too, and records no launch, and a report fed by hand takes no worker off the count."""

import json
import os
import re
import subprocess
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from cranepm.cli import runs
from cranepm.cli.datahome import default_db
from cranepm.cli.guard import (DISPATCH_ENV, DISPATCH_ON, HANDBACK, HOOK_ENV, RUN_REASON, WORKER_AGENT, WORKER_ENV,
                                WORKER_KEY, decision, refusal)
from cranepm.cli.hold import PREFIX_ENV, can_hold, marks
from cranepm.cli.places import MARKER, marker_text
from conftest import cli, cranepm_on_path, as_program, settings_naming
from datahome_builder import FIXTURE_HOME, node, records, update_node, write_data_home
from scratch_git import commit_all, git
from scratch_governance import PAPER
from repository_files import PLUGIN, PLUGIN_HOOKS, SHELL_PREFIX
from session_machine import REPO_ROOT

FIRST = "f84kdjss"  # Collect conference dates: the agents', under the fixture paper
SECOND = "qm4gpp99"  # Order poster tube: the agents', under the fixture paper
THIRD = "j8x8j1cf"  # Run analysis: a task of the fixture paper
REASON = "[Destructive or Unwanted Actions] starting another agent"
HOOK_INPUTS = REPO_ROOT / "tests" / "fixtures" / "hook-inputs"  # hook inputs Claude Code sent, private values replaced
HANDBACK_INPUT = "subagent-handback.json"  # a worker's final report, its PreToolUse input
STOP_INPUT = "subagent-stop.json"  # the same worker's SubagentStop input, a second later
STAND_IN = "WORKTREE"  # the captured inputs' working folder, the worker's worktree, which a test gives


@pytest.fixture()
def place(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, as_the_plugins_hook: Path) -> Path:
    """A place of the fixture paper, the current folder, whose project a run has claimed, its data home named in
    the settings and its run file in the test's own state folder: a worker's worktree of the place, on a branch of
    its own, as a worker works in, since a worker's commit in the place's main checkout writes main. The guard runs
    there as the plugin's hook, as Claude Code runs it, so a launch that passes is recorded."""
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "share"))
    home = settings_naming(write_data_home(tmp_path / "data"))
    commit_all(home, "the plan")
    main, folder = tmp_path / "main", tmp_path / "place"
    main.mkdir()
    (main / MARKER).write_text(marker_text(PAPER))
    commit_all(main, "onboarded")
    git(main, "worktree", "add", "-q", "-b", "worktree-agent-a1", folder)
    monkeypatch.chdir(folder)
    assert cli("run", "start").returncode == 0
    return folder.resolve()


def folder() -> Path:
    return default_db().parent / runs.RUNS


def the_run() -> runs.Run:
    run = runs.of_project(folder(), PAPER)
    assert run is not None
    return run


def call(place: Path, tool: str, given: dict[str, object], *, by_agent: bool = True) -> dict[str, object]:
    made: dict[str, object] = {"tool_name": tool, "cwd": str(place), "tool_input": given}
    return {**made, WORKER_KEY: "a1b2"} if by_agent else made


def bash(place: Path, command: str, *, by_agent: bool = True) -> dict[str, object]:
    return call(place, "Bash", {"command": command}, by_agent=by_agent)


def launch(place: Path, task: str, agent: str = WORKER_AGENT, *, by_agent: bool = True) -> str:
    """The guard's answer to the lead's launch of an agent for `task`, or the session's own: nothing when it passes."""
    given = {"subagent_type": agent, "prompt": task, "description": task}
    return decision(json.dumps(call(place, "Agent", given, by_agent=by_agent)))


def refused(place: Path, task: str, agent: str = WORKER_AGENT) -> str:
    """`cranepm run record-refusal` on the PermissionDenied hook's input for the lead's launch of `agent` for `task`."""
    hook = {**call(place, "Agent", {"subagent_type": agent, "prompt": task}), "hook_event_name": "PermissionDenied",
            "reason": REASON}
    done = cli("run", "record-refusal", stdin=json.dumps(hook))
    assert done.returncode == 0, done.stderr
    return done.stdout


WIND_DOWN = ["git add -A", "git commit -m 'wip: where it stopped'", f"cd {Path('/tmp')} && cranepm report {FIRST}",
             "git commit -m \"$(cat <<'EOF'\nwip: where it stopped\n\nIt stopped at the tests.\nEOF\n)\"",
             "git commit -F /tmp/claude-501/message.txt"]
CLAIM = ["cranepm run end", "cranepm run start"]
WORK = ["make test", "python3 -c 'print(1)'", "cat > notes.md <<'EOF'\nok\nEOF", "cat <<'EOF'>notes.md\nok\nEOF",
        "git commit -m \"$(make test)\""]


def test_a_stopped_run_holds_its_workers_to_their_wind_down_then_to_their_report(place: Path) -> None:
    assert all(refusal(bash(place, command)) is None for command in [*WIND_DOWN, *WORK])
    runs.stop(folder(), PAPER, datetime.now(timezone.utc))
    assert all(refusal(bash(place, command)) is None for command in WIND_DOWN)
    assert all(refusal(bash(place, command)) is not None for command in CLAIM)
    for command in WORK:
        reason = refusal(bash(place, command))
        assert reason is not None and reason.startswith(f"{RUN_REASON}is stopping") and "commit what you have" in reason
    assert refusal(call(place, "Edit", {"file_path": str(place / "notes.md")})) is not None
    assert all(refusal(bash(place, command, by_agent=False)) is None for command in WORK)
    denied = json.loads(decision(json.dumps(bash(place, "make test"))))["hookSpecificOutput"]
    assert denied["permissionDecisionReason"].startswith("Refused: the run is stopping")

    past = (datetime.now(timezone.utc) - runs.GRACE - timedelta(seconds=1)).strftime(runs.STAMP)
    runs.changed(folder(), PAPER, lambda run: replace(run, stopped=past))
    reason = refusal(bash(place, "git commit -m late"))
    assert reason is not None and "grace has ended" in reason and "return your report now" in reason
    assert refusal(bash(place, f"cranepm report {FIRST}")) is None
    assert refusal(bash(place, "cranepm run end")) is None


@pytest.mark.skipif(not can_hold(), reason="this system has no Seatbelt, so the guard marks nothing")
def test_a_stopped_runs_wind_down_is_marked_and_held_as_any_other_shell_command(place: Path, tmp_path: Path,
                                                                                monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "state"))
    monkeypatch.setenv(PREFIX_ENV, str(SHELL_PREFIX))
    runs.stop(folder(), PAPER, datetime.now(timezone.utc))
    assert decision(json.dumps(bash(place, "git commit -m 'wip: where it stopped'"))) == ""
    assert [json.loads(mark.read_text())["command"] for mark in marks()] == ["git commit -m 'wip: where it stopped'"]
    assert decision(json.dumps(bash(place, f"cranepm report {FIRST}"))) == ""  # alone, unheld, as in a running run
    assert len(marks()) == 1
    assert decision(json.dumps(bash(place, "make test"))) != ""  # refused by the run first, so never marked
    assert len(marks()) == 1


def test_a_halted_run_lets_its_workers_report_and_nothing_else(place: Path) -> None:
    runs.halt(folder(), PAPER, datetime.now(timezone.utc))
    for command in ["git commit -m x", *WORK]:
        reason = refusal(bash(place, command))
        assert reason is not None and reason.startswith(f"{RUN_REASON}is halted") and "uncommitted" in reason
    assert refusal(call(place, "Write", {"file_path": str(place / "notes.md")})) is not None
    assert refusal(bash(place, f"cranepm report {FIRST}")) is None
    for command in CLAIM:
        reason = refusal(bash(place, command))
        assert reason is not None and reason.startswith(f"{RUN_REASON}is halted")
        assert refusal(bash(place, command, by_agent=False)) is None
    assert refusal(bash(place, "git commit -m x", by_agent=False)) is None


def test_a_claim_the_guard_cannot_read_refuses_the_call(place: Path) -> None:
    (folder() / f"{PAPER}.json").write_text("{ not a claim")
    denied = json.loads(decision(json.dumps(bash(place, "git status"))))["hookSpecificOutput"]
    assert denied["permissionDecision"] == "deny" and "cannot read the run" in denied["permissionDecisionReason"]
    assert refusal(bash(place, "git status", by_agent=False)) is None


@pytest.mark.parametrize("state", [runs.stop, runs.halt])
def test_a_stopped_or_halted_run_starts_no_agent(place: Path, state: object) -> None:
    assert launch(place, FIRST) == "" and launch(place, "explore", "Explore") == ""
    state(folder(), PAPER, datetime.now(timezone.utc))  # type: ignore[operator]
    assert "start no agent" in launch(place, SECOND) and "start no agent" in launch(place, "explore", "Explore")


def test_a_worker_starts_only_in_a_run_which_records_its_launch(place: Path) -> None:
    assert launch(place, FIRST) == "" and launch(place, "look around", "Explore") == ""
    assert the_run().launches == [{"task": FIRST}]
    assert cli("run", "end").returncode == 0
    assert "is not claimed" in launch(place, SECOND)
    assert launch(place, "look around", "Explore") == ""


@pytest.fixture()
def dispatch(monkeypatch: pytest.MonkeyPatch) -> None:
    """Dispatch on for the session, as the place's local Claude Code settings turn it on."""
    monkeypatch.setenv(DISPATCH_ENV, DISPATCH_ON)


def test_where_dispatch_is_off_the_sessions_own_launch_of_a_worker_passes_unrecorded(place: Path) -> None:
    assert launch(place, FIRST, by_agent=False) == ""
    assert the_run().launches == []
    runs.halt(folder(), PAPER, datetime.now(timezone.utc))
    assert launch(place, SECOND, by_agent=False) == ""
    runs.end(folder(), PAPER)
    assert launch(place, SECOND, by_agent=False) == ""
    assert "is not claimed" in launch(place, SECOND)  # a lead's launch is held, whatever the setting


@pytest.mark.parametrize("value", ["", "off", "1"])
def test_only_the_settings_one_value_turns_dispatch_on(place: Path, monkeypatch: pytest.MonkeyPatch, value: str) -> None:
    monkeypatch.setenv(DISPATCH_ENV, value)
    runs.end(folder(), PAPER)
    assert launch(place, FIRST, by_agent=False) == ""
    monkeypatch.setenv(DISPATCH_ENV, f" {DISPATCH_ON}\n")
    assert "is not claimed" in launch(place, FIRST, by_agent=False)


@pytest.mark.usefixtures("dispatch")
def test_the_sessions_own_launch_of_a_worker_is_held_to_its_run_as_a_leads(place: Path) -> None:
    assert launch(place, f"{FIRST}\n\nContext the brief may not hold yet.", by_agent=False) == ""
    assert launch(place, "look around", "Explore", by_agent=False) == ""
    assert the_run().launches == [{"task": FIRST}]
    runs.stop(folder(), PAPER, datetime.now(timezone.utc))
    stopped = launch(place, SECOND, by_agent=False)
    assert "is stopping: start no worker" in stopped and "start no agent" not in stopped
    assert launch(place, "look around", "Explore", by_agent=False) == ""
    assert refusal(bash(place, "make test", by_agent=False)) is None
    runs.end(folder(), PAPER)
    assert "is not claimed" in launch(place, SECOND, by_agent=False)
    (folder() / f"{PAPER}.json").write_text("{ not a claim")
    assert "cannot read the run" in launch(place, SECOND, by_agent=False)
    assert launch(place, "look around", "Explore", by_agent=False) == ""


def pre_tool_use(place: Path, hook_input: dict[str, object] | str, *, dispatch: bool, path: str,
                 compact: bool = False) -> subprocess.CompletedProcess[str]:
    """The plugin's PreToolUse hook, run as Claude Code runs it in the main session, with `path` its PATH and dispatch
    on or off as the place's local settings set it; `compact` gives the input JSON without blanks, and input given as
    text is given as it is."""
    [group] = PLUGIN_HOOKS["hooks"]["PreToolUse"]
    [entry] = group["hooks"]
    env = {key: value for key, value in os.environ.items() if key not in (WORKER_ENV, DISPATCH_ENV)}
    env |= {"CLAUDE_PLUGIN_ROOT": str(PLUGIN), "CLAUDE_PROJECT_DIR": str(place), "PATH": path}
    if dispatch:
        env[DISPATCH_ENV] = DISPATCH_ON
    given = (hook_input if isinstance(hook_input, str) else
             json.dumps(hook_input, separators=(",", ":")) if compact else json.dumps(hook_input))
    return subprocess.run(["sh", "-c", entry["command"]], input=given, capture_output=True, text=True, env=env, cwd=place)


def edit_call(place: Path) -> dict[str, object]:
    return call(place, "Edit", {"file_path": str(place / "notes.md")}, by_agent=False)


def started(place: Path, task: str) -> dict[str, object]:
    """The main session's launch of the plugin's worker for `task`, as the hook's input gives it."""
    given = {"subagent_type": WORKER_AGENT, "prompt": task, "description": task}
    return {**call(place, "Agent", given, by_agent=False), "hook_event_name": "PreToolUse"}


@as_program  # the plugin's hook, run as Claude Code runs it, starts cranepm
@pytest.mark.parametrize("compact", [False, True])
def test_where_dispatch_is_on_the_plugins_hook_holds_the_sessions_launch_to_its_run(place: Path, tmp_path: Path,
                                                                                    compact: bool) -> None:
    path = f"{cranepm_on_path(tmp_path / 'bin')}:/usr/bin:/bin"
    passed = pre_tool_use(place, started(place, FIRST), dispatch=True, path=path, compact=compact)
    assert (passed.returncode, passed.stdout) == (0, ""), passed.stderr
    assert the_run().launches == [{"task": FIRST}]
    runs.end(folder(), PAPER)
    denied = pre_tool_use(place, started(place, SECOND), dispatch=True, path=path, compact=compact)
    assert denied.returncode == 0, denied.stderr
    out = json.loads(denied.stdout)["hookSpecificOutput"]
    assert out["permissionDecision"] == "deny" and "is not claimed" in out["permissionDecisionReason"]
    off = pre_tool_use(place, started(place, SECOND), dispatch=False, path=path, compact=compact)
    assert (off.returncode, off.stdout) == (0, "")


def test_the_plugins_hook_runs_cranepm_for_the_session_only_on_its_agent_calls_where_dispatch_is_on(place: Path) -> None:
    """With no cranepm on PATH, a call that would reach it is refused, so a call that passes ran none."""
    path = "/usr/bin:/bin"
    named = bash(place, 'echo \'"tool_name": "Agent"\'', by_agent=False)
    for hook_input in (bash(place, "make test", by_agent=False), named, edit_call(place)):
        for dispatch in (True, False):
            passed = pre_tool_use(place, hook_input, dispatch=dispatch, path=path)
            assert (passed.returncode, passed.stdout, passed.stderr) == (0, "", "")
    off = pre_tool_use(place, started(place, FIRST), dispatch=False, path=path)
    assert (off.returncode, off.stdout, off.stderr) == (0, "", "")
    for compact in (False, True):
        on = pre_tool_use(place, started(place, FIRST), dispatch=True, path=path, compact=compact)
        assert on.returncode == 2 and "not on PATH" in on.stderr and "launch of an agent" in on.stderr


AGENTS_TEXT = 'id = "agents"\nname = "Agents"\nkind = "renewable"\nunit = "hours"\ncapacity = 5\n'  # the fixture's


def agents_resource(place: Path, text: str) -> None:
    """The place's data home given the fixture's user.toml with its agents resource replaced by `text`, committed."""
    home = place.parent / "data"
    toml = (FIXTURE_HOME / "user.toml").read_text()
    assert AGENTS_TEXT in toml
    (home / "user.toml").write_text(toml.replace(AGENTS_TEXT, text))
    commit_all(home, "the agents resource changed")


def capacity(place: Path, workers: int) -> None:
    agents_resource(place, AGENTS_TEXT.replace("capacity = 5", f"capacity = {workers}"))


def plugin_hook(place: Path, event: str, hook_input: dict[str, object], path: str) -> subprocess.CompletedProcess[str]:
    """The plugin's one hook for `event`, run as Claude Code runs it in the session, dispatch on, given `hook_input`,
    with `path` its PATH."""
    [group] = PLUGIN_HOOKS["hooks"][event]
    [entry] = group["hooks"]
    env = {key: value for key, value in os.environ.items() if key not in (WORKER_ENV, DISPATCH_ENV)}
    env |= {"CLAUDE_PLUGIN_ROOT": str(PLUGIN), "CLAUDE_PROJECT_DIR": str(place), "PATH": path, DISPATCH_ENV: DISPATCH_ON}
    return subprocess.run(["sh", "-c", entry["command"]], input=json.dumps(hook_input), capture_output=True, text=True,
                          env=env, cwd=place)


def captured(place: Path, name: str, **changed: object) -> str:
    """The hook input Claude Code sent in a real session, kept as `name` in HOOK_INPUTS with its private values
    replaced, as it came: compact JSON, its worktree `place`; with `changed`, those fields changed, or removed where
    given None, the rest as it came."""
    text = (HOOK_INPUTS / name).read_text().strip().replace(json.dumps(STAND_IN), json.dumps(str(place)))
    if not changed:
        return text
    hook = json.loads(text) | changed
    return json.dumps({key: value for key, value in hook.items() if value is not None}, separators=(",", ":"))


def test_the_captured_stop_lists_the_stopping_worker_as_still_running(place: Path) -> None:
    """Why no SubagentStop hook counts a worker's end: the input Claude Code sent when the worker that had just handed
    in its report stopped names that worker among the session's background tasks still running."""
    reported, stopped = json.loads(captured(place, HANDBACK_INPUT)), json.loads(captured(place, STOP_INPUT))
    assert (reported["tool_name"], reported["agent_type"], stopped["agent_type"]) == (HANDBACK, WORKER_AGENT, WORKER_AGENT)
    assert [(task["id"], task["type"], task["status"]) for task in stopped["background_tasks"]] == [
        (reported[WORKER_KEY], "subagent", "running")]
    assert stopped[WORKER_KEY] == reported[WORKER_KEY]


@as_program  # the plugin's hooks, run as Claude Code runs them, start cranepm
def test_where_dispatch_is_on_a_launch_beyond_the_agents_capacity_is_refused_until_a_worker_reports(place: Path,
                                                                                                  tmp_path: Path) -> None:
    capacity(place, 2)
    path = f"{cranepm_on_path(tmp_path / 'bin')}:/usr/bin:/bin"

    def start(task: str) -> str:
        done = pre_tool_use(place, started(place, task), dispatch=True, path=path)
        assert done.returncode == 0, done.stderr
        return done.stdout

    assert start(FIRST) == "" and start(SECOND) == ""
    out = json.loads(start(THIRD))["hookSpecificOutput"]
    assert out["permissionDecision"] == "deny"
    assert out["permissionDecisionReason"] == ("Refused: the run has 2 workers still running, and the agents' capacity, "
                                               "the most at once, is 2 (capacity of the agents resource in user.toml): "
                                               "start the next worker once one of them returns.")
    assert [launch["task"] for launch in the_run().launches] == [FIRST, SECOND]

    helper = pre_tool_use(place, captured(place, HANDBACK_INPUT, agent_type="Explore"), dispatch=True, path=path)
    assert (helper.returncode, helper.stdout, the_run().ended) == (0, "", [])  # a helper's report frees nothing
    assert "SubagentStop" not in PLUGIN_HOOKS["hooks"]
    stopped = cli("run", "record-worker-end", stdin=captured(place, STOP_INPUT))  # as a plugin installed before runs it
    assert (stopped.returncode, stopped.stdout, stopped.stderr, the_run().ended) == (0, "", "", [])
    assert start(THIRD) != ""  # a worker stopped before its report stays on the count
    for _ in range(2):  # a worker's report seen twice takes it off the count once
        reported = pre_tool_use(place, captured(place, HANDBACK_INPUT), dispatch=True, path=path)
        assert (reported.returncode, reported.stdout, reported.stderr) == (0, "", "")
    assert the_run().ended == [json.loads(captured(place, HANDBACK_INPUT))[WORKER_KEY]]
    assert start(THIRD) == ""
    assert "2 workers still running" in start(FIRST)

    denied = plugin_hook(place, "PermissionDenied", {**started(place, THIRD), "hook_event_name": "PermissionDenied",
                                                     "reason": REASON}, path)  # auto mode refused it, so it never ran
    assert denied.returncode == 0 and denied.stdout.startswith(f"held {THIRD} on the decision"), denied.stderr
    assert start(FIRST) == ""
    assert "2 workers still running" in start(SECOND)


@as_program  # the plugin's hook, run as Claude Code runs it, starts cranepm
@pytest.mark.parametrize("state", [None, runs.stop, runs.halt])
def test_the_plugins_hook_passes_every_handback_and_takes_the_worker_off_the_count(place: Path, tmp_path: Path,
                                                                                  monkeypatch: pytest.MonkeyPatch,
                                                                                  state: object) -> None:
    """In a running, stopping or halted run, the worker's report passes, naming the worker or not, with dispatch on or
    off, and with no cranepm on PATH; the captured report takes its worker off the count, and one naming no worker, or
    fed by hand, takes none off."""
    if state is not None:
        state(folder(), PAPER, datetime.now(timezone.utc))  # type: ignore[operator]
    path = f"{cranepm_on_path(tmp_path / 'bin')}:/usr/bin:/bin"
    worker = json.loads(captured(place, HANDBACK_INPUT))[WORKER_KEY]
    unnamed = json.loads(captured(place, HANDBACK_INPUT, **{WORKER_KEY: None}))  # given with blanks, as hooks may be
    for hook_input, dispatch in ((captured(place, HANDBACK_INPUT), True), (unnamed, False)):
        done = pre_tool_use(place, hook_input, dispatch=dispatch, path=path)
        assert (done.returncode, done.stdout, done.stderr) == (0, "", "")
    unguarded = pre_tool_use(place, captured(place, HANDBACK_INPUT, **{WORKER_KEY: "a1"}), dispatch=True,
                             path="/usr/bin:/bin")
    assert (unguarded.returncode, unguarded.stdout, unguarded.stderr) == (0, "", "")
    monkeypatch.delenv(HOOK_ENV)  # fed by hand, from a session's shell
    assert decision(captured(place, HANDBACK_INPUT, **{WORKER_KEY: "a2"})) == ""
    assert the_run().ended == [worker]


@pytest.mark.usefixtures("dispatch")
def test_the_agents_capacity_holds_the_sessions_own_launches_and_refuses_one_it_cannot_read(place: Path) -> None:
    capacity(place, 1)
    assert launch(place, FIRST, by_agent=False) == ""
    assert "has 1 worker still running" in launch(place, SECOND, by_agent=False)
    assert launch(place, "look around", "Explore", by_agent=False) == ""  # a helper is neither counted nor held
    assert the_run().running() == 1
    agents_resource(place, AGENTS_TEXT.replace('"agents"', '"robots"'))
    assert "user.toml holds no agents resource" in launch(place, SECOND, by_agent=False)
    agents_resource(place, AGENTS_TEXT.replace("capacity = 5", "capacity = 'five'"))
    assert "the guard cannot read" in launch(place, SECOND, by_agent=False)
    assert the_run().running() == 1


@pytest.mark.usefixtures("dispatch")
def test_a_check_fed_by_hand_answers_as_the_hook_and_records_no_launch(place: Path, monkeypatch: pytest.MonkeyPatch,
                                                                     as_the_plugins_hook: Path) -> None:
    capacity(place, 1)
    monkeypatch.delenv(HOOK_ENV)  # a check fed by hand, from a session's shell, as on 2026-12-08
    assert launch(place, FIRST, by_agent=False) == "" and launch(place, FIRST) == ""
    assert the_run().launches == []
    monkeypatch.setenv(HOOK_ENV, str(as_the_plugins_hook))  # the same launch, as Claude Code runs the hook
    assert launch(place, FIRST, by_agent=False) == ""
    assert the_run().launches == [{"task": FIRST}]
    monkeypatch.delenv(HOOK_ENV)
    assert "has 1 worker still running" in launch(place, SECOND, by_agent=False)  # the hook's answer, unrecorded
    assert the_run().launches == [{"task": FIRST}]


def test_run_stop_waits_out_the_grace_then_names_what_is_left_to_stop(place: Path,
                                                                       monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(runs, "GRACE", timedelta(0))
    done = cli("run", "stop")
    assert done.returncode == 0, done.stderr
    first, last = done.stdout.splitlines()
    assert first.startswith(f"stopped the run of project {PAPER}: no worker starts") and "waiting for it" in first
    assert last.startswith("the grace has ended: stop each worker") and "run end" in last
    assert the_run().state == runs.STOPPING


@pytest.mark.usefixtures("dispatch")
def test_run_halt_holds_each_open_task_the_run_started_on_one_decision(place: Path) -> None:
    home = place.parent / "data"
    assert launch(place, f"{FIRST} with context after its id", by_agent=False) == ""
    assert launch(place, SECOND) == ""
    update_node(home, SECOND, status="cancelled")
    commit_all(home, "the second is cancelled")
    done = cli("run", "halt")
    assert done.returncode == 0, done.stderr
    assert "stop every worker it started at once" in done.stdout and "issue 82104" in done.stdout
    [held] = [r for r in records(home) if r.get("title", "").startswith("Review the work the run of")]
    assert (held["owner"], held["status"], held["type"]) == ("human", "not_started", node(home, FIRST)["type"])
    assert held["id"] in [d["predecessor"] for d in node(home, FIRST)["dependencies"]]
    assert held["id"] not in [d["predecessor"] for d in node(home, SECOND).get("dependencies", [])]
    assert f"each task it started, {FIRST}, waits on the decision {held['id']}" in done.stdout
    assert the_run().state == runs.HALTED
    again = cli("run", "halt")
    assert again.returncode == 0 and "wait already on the open decision" in again.stdout
    assert len([r for r in records(home) if r["id"] == held["id"]]) == 1


def test_a_refused_launch_holds_its_task_and_three_in_a_row_stop_the_runs_launches(place: Path) -> None:
    home = place.parent / "data"
    (home / "user.toml").write_text((home / "user.toml").read_text() + '\n[[task_types]]\nname = "decision"\n')
    commit_all(home, "a decision type")
    assert refused(place, "look around", "Explore") == ""
    assert launch(place, FIRST) == ""
    said = refused(place, FIRST)
    decisions = [d["predecessor"] for d in node(home, FIRST)["dependencies"]]
    first = node(home, decisions[-1])
    assert said == f"held {FIRST} on the decision {first['id']}, for the refusal of its launch\n"
    assert (first["owner"], first["type"], first["title"]) == ("human", "decision", f"Rule on the refused start of {FIRST}")
    assert REASON in first["purpose"]
    assert the_run().launches == [{"task": FIRST, "refused": REASON, "decision": first["id"]}]

    for task in (SECOND, THIRD):
        assert launch(place, task) == ""
        said = refused(place, f"{task}\n\nContext after its id")
    assert "3 launches in a row are refused" in said
    stopped = launch(place, FIRST)
    assert "refused by Claude Code's permission classifier" in stopped and first["id"] in stopped
    assert launch(place, "look around", "Explore") == ""

    update_node(home, first["id"], status="cancelled")
    commit_all(home, "the maintainer rules on the first refusal")
    assert launch(place, FIRST) == ""


def test_a_launch_that_passes_breaks_the_row_of_refusals(place: Path) -> None:
    for task in (FIRST, SECOND):
        assert launch(place, task) == ""
        refused(place, task)
    assert launch(place, THIRD) == ""
    refused(place, FIRST)
    assert len(the_run().refusals_in_a_row()) == 1
    assert launch(place, SECOND) == ""


@as_program  # the plugin's hook, run as Claude Code runs it, starts cranepm
def test_the_plugins_permission_denied_hook_holds_the_refused_task(place: Path, tmp_path: Path) -> None:
    [group] = PLUGIN_HOOKS["hooks"]["PermissionDenied"]
    assert re_match(group["matcher"], "Agent") and not re_match(group["matcher"], "Edit")
    [entry] = group["hooks"]
    assert launch(place, FIRST) == ""
    hook = {**call(place, "Agent", {"subagent_type": WORKER_AGENT, "prompt": FIRST}),
            "hook_event_name": "PermissionDenied", "reason": REASON}
    env = {**os.environ, "CLAUDE_PLUGIN_ROOT": str(PLUGIN), "CLAUDE_PROJECT_DIR": str(place),
           "PATH": f"{cranepm_on_path(tmp_path / 'bin')}:/usr/bin:/bin"}
    done = subprocess.run(["sh", "-c", entry["command"]], input=json.dumps(hook), capture_output=True, text=True,
                          env=env, cwd=place)
    assert done.returncode == 0, done.stderr
    assert done.stdout.startswith(f"held {FIRST} on the decision")
    assert the_run().launches[0]["refused"] == REASON


def re_match(pattern: str, tool: str) -> bool:
    return re.search(pattern, tool) is not None
