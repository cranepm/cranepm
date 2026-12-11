"""The hold on a worker's shell writes (cranepm/cli/hold.py): the guard, as the plugin's hook, marks each worker's shell
command it lets pass, but `cranepm` alone, and changes nothing in the call, and a check fed by hand marks nothing; Claude Code's shell prefix, the plugin's hooks/shell-prefix.sh,
run on the command line Claude Code builds (LINE, its form as Claude Code 2.1.339 built it, read from a live run's
prefix), holds the marked command under Seatbelt and takes its mark away. A planted write outside the worktree, in
the human's home, the repository's hooks or the guard's marks, is stopped before it changes anything, and so is a
write of main or of the main checkout's own git state, given through a variable the guard cannot read, while its
twin in the worker's worktree writes; the worker's
write, `git add` and commit in its worktree, its own folder in a scratchpad, its temporary files and Claude Code's
own record of the working folder pass; two workers writing the same name in the scratchpad they share each write
and commit their own, the top level and the other's folder held from both. The control: the human's session's
same command, unmarked, and a hook, run as given. A mark waits for its own folder alone, so a command in any other
starts no cranepm, and a taken or cleared mark keeps no folder behind. A worker's command auto mode refuses after
the guard marked it has its mark taken away by the plugin's PermissionDenied hook, one mark for one refusal, so an
identical call that passed keeps its own, as does another command's. A command Claude Code rewrote before it ran
it, a backslash put before a glob's character (REWRITTEN, read from its live line), is held and its mark taken away.
A line that cannot be read, or whose command matches no mark, while a mark waits for its folder is held, but
`cranepm` alone, which runs as given, the mark still waiting, and the session's own command, for which the hook left
a pass (its input as given, and only for the session's shell command where the hold is on): it runs as given beside a
subagent's mark made after its hook, as on 2026-12-11, and its pass is taken, while a subagent's command no mark
names beside that pass is still held, and a command a mark and a pass both name is held, as is its twin; a refused
call takes a pass of its command before a mark, a pass older than an hour is removed as the hook makes another, and
no held command writes one. `cranepm` is a worker's only alone, and with
anything else is refused; named in a heredoc's body given to a program other than a shell, it runs nothing, and the call passes. All of this
holds only where the hold is on, Claude Code's prefix the plugin's in the session's settings, which reach the
guard's hook as its environment; with the hold off the guard marks nothing and refuses `cranepm` with other
commands no more than it did before the hold."""

import json
import os
import re
import shlex
import subprocess
import sys
from pathlib import Path

import pytest

from cranepm import TECHNICAL_NAME
from cranepm.cli import hold
from cranepm.cli.merge import COMMAND as MERGE
from cranepm.cli.guard import HOOK_ENV, WORKER_KEY, decision, refusal
from cranepm.cli.hold import (ENV, HARNESS, alone, LOCK, MAIN_CHECKOUT_STATE, OWN_TEMPORARY, PLAIN_SHELL, PREFIX_ENV, SANDBOX,
                              SCRATCH_ENV, SHELL_TEMPORARY, ZSH_TEMPORARY, held, holds, mark, marks, passes, profile,
                              scratch_open, shell_temporary, unmark, writable)
from cranepm.cli.report import MAIN_BRANCHES
from conftest import cranepm_on_path, as_program
from scratch_git import git, git_env, new_repo
from repository_files import PLUGIN, PLUGIN_HOOKS, SHELL_PREFIX

GUARD = PLUGIN / "hooks" / "guard.sh"
AGENT = "claude-code_2-1-339_agent"  # AI_AGENT in a Bash tool call's shell, the human's and a subagent's alike


@pytest.fixture(autouse=True)
def hold_is_on(monkeypatch: pytest.MonkeyPatch) -> None:
    """The hold on, as in a session whose place's Claude Code settings name the plugin's prefix."""
    monkeypatch.setenv(PREFIX_ENV, str(SHELL_PREFIX))


def line(command: str, cwd_file: Path) -> str:
    """The command line Claude Code builds for the Bash tool call `command`, as its shell prefix receives it."""
    return ("source /dev/null 2>/dev/null || true && { \\builtin unalias -- 'which'; } "
            f">/dev/null 2>&1 || true && eval {shlex.quote(command)} < /dev/null && pwd -P >| {cwd_file}")


def worker(command: str, cwd: Path) -> dict[str, object]:
    return {WORKER_KEY: "a1b2", "tool_name": "Bash", "tool_input": {"command": command}, "cwd": str(cwd)}


@pytest.fixture
def linked(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, as_the_plugins_hook: Path) -> Path:
    """A worker's linked worktree of a repository with one commit, with the system's and Claude Code's temporary
    folders and CranePM's state folder set apart in `tmp_path`, beside a home the worker may not write, where the
    guard runs as the plugin's hook, as Claude Code runs it, so it marks a worker's shell command."""
    repository, tree = tmp_path / "repository", tmp_path / "worktree"
    new_repo(repository)
    git(repository, "commit", "-q", "--allow-empty", "-m", "first")
    git(repository, "worktree", "add", "-q", "-b", "work", tree)
    for folder in ("tmp", "claude-tmp", "state", "home", "cwd"):
        (tmp_path / folder).mkdir()
    monkeypatch.setenv("TMPDIR", str(tmp_path / "tmp"))
    monkeypatch.setenv(SCRATCH_ENV, str(tmp_path / "claude-tmp"))
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "state"))
    monkeypatch.setenv("SHELL", "/bin/sh")
    monkeypatch.setenv("AI_AGENT", AGENT)
    return tree


def test_a_workers_shell_command_may_write_its_worktree_and_the_folders_named_and_no_other(linked: Path) -> None:
    real = Path(os.path.realpath(linked.parent))
    folders, kept = writable(str(linked / "sub"))
    assert folders == [real / "worktree", real / "repository" / ".git", real / "claude-tmp" / f"claude-{os.getuid()}",
                       real / "tmp", real / "state" / "cranepm", Path("/dev")]
    shared = real / "repository" / ".git"
    main_state = [shared / f"{name}{end}" for name in (*MAIN_CHECKOUT_STATE, *(f"{logs}refs/heads/{branch}"
                  for logs in ("", "logs/") for branch in MAIN_BRANCHES)) for end in ("", LOCK)]
    assert kept == [shared / "hooks", shared / "config", *main_state, real / "state" / "cranepm" / "holds",
                    real / "state" / "cranepm" / "passes"]
    assert not any((real / "home").is_relative_to(folder) for folder in folders)


def test_in_the_main_checkout_itself_the_hold_keeps_no_git_state_of_its_own_from_it(linked: Path) -> None:
    """A shell command working in a checkout whose `.git` is its git folder, not a worktree linked to one, is kept
    only from that folder's hooks and config, so its own commits still write."""
    real = Path(os.path.realpath(linked.parent))
    _, kept = writable(str(linked.parent / "repository"))
    assert kept == [real / "repository" / ".git" / "hooks", real / "repository" / ".git" / "config",
                    real / "state" / "cranepm" / "holds", real / "state" / "cranepm" / "passes"]


def git_path(checkout: Path, name: str) -> Path:
    """Where git, working in `checkout`, reads and writes the path `name` of its git folder."""
    return Path(os.path.realpath(git(checkout, "rev-parse", "--path-format=absolute", "--git-path", name).strip()))


def test_the_state_the_hold_keeps_is_the_main_checkouts_own_and_the_worktree_has_its_own_elsewhere(
        linked: Path) -> None:
    """Git's own answer to where each path of MAIN_CHECKOUT_STATE lies: from the main checkout, at the top of the git
    folder the worktree shares, which the hold keeps from a worker; from the worktree, in its own git folder, which
    is not kept, so the worker's commits, resets and rebases write. The main branches' refs and reflogs lie in the
    shared folder from both, and the worker's own branch's ref is not kept."""
    shared = Path(os.path.realpath(linked.parent / "repository" / ".git"))
    _, kept = writable(str(linked))
    for name in MAIN_CHECKOUT_STATE:
        assert git_path(linked.parent / "repository", name) == shared / name and shared / name in kept, name
        own = git_path(linked, name)
        assert own.is_relative_to(shared / "worktrees") and not any(own.is_relative_to(k) for k in kept), name
    for ref in (f"{logs}refs/heads/{branch}" for logs in ("", "logs/") for branch in MAIN_BRANCHES):
        assert git_path(linked, ref) == shared / ref and shared / ref in kept, ref
    for ref in ("refs/heads/work", "logs/refs/heads/work"):
        assert not any(git_path(linked, ref).is_relative_to(k) for k in kept), ref


def test_the_profile_holds_a_workers_scratchpad_writes_to_its_own_folder_as_the_guard_does(linked: Path) -> None:
    """The profile's rule on the sessions' scratchpads names, in Seatbelt's quoted strings, the patterns the guard's
    `scratch_open` reads: in each, the worker's own folder, named for its worktree, is open, and the top level and
    another worker's folder are not."""
    claude = Path(os.path.realpath(linked.parent)) / "claude-tmp" / f"claude-{os.getuid()}"
    rules = profile(str(linked))
    pad = re.escape(str(claude).replace(".", "[.]"))
    assert re.search(rf'\(deny file-write\* \(require-all \(regex "\^{pad}/s/\[\^/\]\+/scratchpad/"\) '
                     rf'\(require-not \(regex "\^{pad}/s/\[\^/\]\+/scratchpad/worktree\(/\|\$\)"\)\)\)\)$', rules), rules
    pad = claude / "s" / "457644317243" / "scratchpad"
    assert scratch_open(pad / "worktree" / "msg1.txt", str(linked)) and scratch_open(pad / "worktree", str(linked))
    assert scratch_open(claude / "tasks" / "b1.output", str(linked))
    assert not scratch_open(pad / "msg1.txt", str(linked))
    assert not scratch_open(pad / "other-worktree" / "msg1.txt", str(linked))
    assert not scratch_open(pad / "worktree-2" / "msg1.txt", str(linked))


needs_seatbelt = pytest.mark.skipif(not os.access(SANDBOX, os.X_OK), reason="this system has no Seatbelt")


@needs_seatbelt
def test_the_guard_marks_a_workers_shell_command_and_changes_nothing_in_the_call(linked: Path) -> None:
    call = worker("git status", linked)
    assert decision(json.dumps(call)) == ""
    [made] = marks()
    assert json.loads(made.read_text()) == {"cwd": os.path.realpath(linked), "command": "git status"}


@needs_seatbelt
def test_a_check_fed_by_hand_marks_nothing(linked: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv(HOOK_ENV)  # a check fed by hand, from a session's shell, which no call follows
    assert decision(json.dumps(worker("git status", linked))) == ""
    assert not holds().exists() or not list(holds().iterdir())


@needs_seatbelt
@pytest.mark.parametrize("call", [
    {"tool_name": "Bash", "tool_input": {"command": "git status"}},  # the human's session
    {WORKER_KEY: "a1b2", "tool_name": "Bash", "tool_input": {"command": "cranepm brief x"}},  # cranepm alone
    {WORKER_KEY: "a1b2", "tool_name": "Bash", "tool_input": {"command": "git push"}},  # refused
    {WORKER_KEY: "a1b2", "tool_name": "Read", "tool_input": {"file_path": "/etc/hosts"}},  # no shell
])
def test_the_guard_marks_no_other_call(linked: Path, call: dict[str, object]) -> None:
    decision(json.dumps({**call, "cwd": str(linked)}))
    assert not holds().exists() or not list(holds().iterdir())


MIXED = "cranepm brief x | head -5"


@needs_seatbelt
def test_with_the_hold_on_the_guard_marks_a_workers_command_and_refuses_cranepm_mixed(linked: Path) -> None:
    decision(json.dumps(worker("git status", linked)))
    assert len(marks()) == 1
    assert "alone, in a call of its own" in str(refusal(worker(MIXED, linked)))


@pytest.mark.parametrize("prefix", [None, "/usr/local/bin/audit-logger.sh", "hooks/shell-prefix.sh"])
def test_with_the_hold_off_the_guard_marks_nothing_and_lets_cranepm_mixed_pass(
        linked: Path, monkeypatch: pytest.MonkeyPatch, prefix: str | None) -> None:
    if prefix is None:
        monkeypatch.delenv(PREFIX_ENV)
    else:  # another program as the prefix, or the plugin's named by no absolute path, as Claude Code would not run it
        monkeypatch.setenv(PREFIX_ENV, prefix)
    assert decision(json.dumps(worker("git status", linked))) == ""
    assert not holds().exists()
    assert refusal(worker(MIXED, linked)) is None and refusal(worker("cd /tmp && cranepm report x", linked)) is None


def test_without_seatbelt_the_guard_marks_nothing(linked: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(hold, "SANDBOX", str(linked / "no-sandbox-exec"))
    assert decision(json.dumps(worker("git status", linked))) == ""
    assert not holds().exists()


def test_an_unmarked_command_runs_as_given_by_the_users_shell(linked: Path) -> None:
    given = line("echo hi", linked.parent / "cwd" / "claude-1d7a-cwd")
    assert held(given, str(linked)) == ["/bin/sh", "-c", given]


def test_a_harness_command_runs_as_given_by_the_plain_shell(linked: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("SHELL", "/bin/zsh")
    monkeypatch.setenv("AI_AGENT", AGENT.replace("_agent", HARNESS))
    mark("python3 hook.py", str(linked))
    assert held("python3 hook.py", str(linked)) == [PLAIN_SHELL, "-c", "python3 hook.py"]


@pytest.fixture
def seatbelt_applies(monkeypatch: pytest.MonkeyPatch) -> None:
    """Seatbelt taken to apply the hold's profile, as it does outside a sandbox, so the choice of what is held is
    checked in a held run too, where no other profile applies; the tests below marked as_program apply it for real."""
    monkeypatch.setattr(hold, "applies", lambda rules: True)


@needs_seatbelt
def test_a_marked_command_is_held_once_and_its_mark_taken_away(linked: Path, seatbelt_applies: None) -> None:
    given = line("git status", linked.parent / "cwd" / "claude-1d7a-cwd")
    mark("git status", str(linked))
    program = held(given, str(linked))
    assert program[:2] == [SANDBOX, "-p"] and program[3:] == [ENV, *shell_temporary(str(linked)), "/bin/sh", "-c", given]
    assert f'(literal "{os.path.realpath(linked.parent)}/cwd/claude-1d7a-cwd")' in program[2]
    assert not list(holds().iterdir())  # the mark taken away, and the folders it waited in
    assert held(given, str(linked)) == ["/bin/sh", "-c", given]


ZSH = "/bin/zsh"  # the shell whose heredocs a live held run found failing, its temporary files under /tmp/zsh
needs_zsh = pytest.mark.skipif(not os.access(ZSH, os.X_OK), reason="this system has no zsh")


@needs_seatbelt
@needs_zsh
def test_a_held_shell_makes_its_own_temporary_files_in_a_folder_the_hold_opens(
        linked: Path, seatbelt_applies: None, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("SHELL", ZSH)
    command = "echo =(true)"  # the path of a temporary file zsh makes as it makes a heredoc's
    mark(command, str(linked))
    program = held(line(command, linked.parent / "cwd" / "claude-1d7a-cwd"), str(linked))
    assert program[:2] == [SANDBOX, "-p"]
    unset = {key: value for key, value in os.environ.items() if key not in SHELL_TEMPORARY}  # zsh's own default
    made = subprocess.run(program[3:], capture_output=True, text=True, env=unset, cwd=linked)
    assert made.returncode == 0, made.stderr
    path = Path(os.path.realpath(made.stdout.strip()))
    folders, kept = writable(str(linked))
    assert any(path.is_relative_to(folder) for folder in folders), path
    assert not any(path.is_relative_to(folder) for folder in kept), path
    assert path.parent.name == f"{OWN_TEMPORARY}{linked.name}", path


@needs_seatbelt
def test_a_mark_holds_only_its_own_folder(linked: Path) -> None:
    mark("git status", str(linked))
    assert held(line("git status", linked / "c"), str(linked.parent)) == ["/bin/sh", "-c", line("git status", linked / "c")]
    assert len(marks()) == 1


@needs_seatbelt
def test_a_command_no_mark_names_in_a_folder_a_mark_waits_for_is_held_and_the_mark_stays(
        linked: Path, seatbelt_applies: None) -> None:
    mark("git status", str(linked))
    assert held(line("git log", linked / "c"), str(linked))[0] == SANDBOX
    assert len(marks()) == 1


STATUS, LOG, DIFF = "git status", "git log", "git diff"  # three commands a session and its subagents both run


def passed() -> list[str]:
    """The command each pass waiting names."""
    return sorted(json.loads(path.read_text())["tool_input"]["command"]
                  for path in (passes().iterdir() if passes().is_dir() else ()))


def waiting() -> list[str]:
    """The command each mark waiting names."""
    return sorted(json.loads(path.read_text())["command"] for path in marks())


@needs_seatbelt
def test_the_hook_makes_a_pass_for_the_sessions_shell_command_alone_as_its_input_is_given(place: Path) -> None:
    call = session(LOG, place)
    assert (guard_hook(place, call).returncode, passed()) == (0, [LOG])
    [made] = passes().iterdir()
    assert json.loads(made.read_text()) == call and not holds().exists()  # the input as given, and no mark
    for other, settings in ((worker(STATUS, place), {}),  # a subagent's, refused here with no cranepm on PATH
                            (session(STATUS, place), {"CRANEPM_WORKER": "1"}),  # a session started as a worker
                            ({**session(STATUS, place), "tool_name": "Agent"}, {}),  # no shell command
                            (session(STATUS, place), {PREFIX_ENV: ""}),  # the hold off
                            (session(STATUS, place), {PREFIX_ENV: "hooks/shell-prefix.sh"})):  # no absolute path
        guard_hook(place, other, **settings)
        assert passed() == [LOG], (other, settings)


@needs_seatbelt
def test_the_hook_removes_each_pass_older_than_an_hour_as_it_makes_one(place: Path) -> None:
    guard_hook(place, session(LOG, place))
    guard_hook(place, session(DIFF, place))
    made = {json.loads(path.read_text())["tool_input"]["command"]: path for path in passes().iterdir()}
    os.utime(made[LOG], (0, 0))
    young = made[DIFF].stat().st_mtime - 50 * 60  # within the hour, as a call waiting on a prompt may be
    os.utime(made[DIFF], (young, young))
    guard_hook(place, session(STATUS, place))
    assert passed() == sorted([DIFF, STATUS])


@needs_seatbelt
def test_a_sessions_command_runs_as_given_beside_a_subagents_mark_made_after_its_hook(
        place: Path, seatbelt_applies: None) -> None:
    """The order of 2026-12-11: the session's hook runs while no mark waits, a subagent working in the session's
    folder is marked, then the session's line reaches the prefix, which runs it as given and takes its pass."""
    guard_hook(place, session(LOG, place))
    mark(STATUS, str(place))
    given = line(LOG, place.parent / "cwd" / "claude-1d7a-cwd")
    assert held(given, str(place)) == ["/bin/sh", "-c", given]
    assert (waiting(), passed()) == ([STATUS], [])
    assert held(given, str(place))[0] == SANDBOX  # its pass taken: a second line of it is held


@needs_seatbelt
def test_a_subagents_command_no_mark_names_beside_a_sessions_pass_is_still_held(
        place: Path, seatbelt_applies: None) -> None:
    guard_hook(place, session(LOG, place))
    mark(STATUS, str(place))
    assert held(line(DIFF, place.parent / "cwd" / "claude-1d7a-cwd"), str(place))[0] == SANDBOX
    assert (waiting(), passed()) == ([STATUS], [LOG])


@needs_seatbelt
def test_a_command_a_mark_and_a_pass_both_name_is_held_and_so_is_its_twin(place: Path, seatbelt_applies: None) -> None:
    """The session and a subagent in its folder run the same command at once: the prefix cannot tell which line is
    whose, so it holds the first and takes the mark and the pass, and the second, finding neither, is held too."""
    guard_hook(place, session(STATUS, place))
    mark(STATUS, str(place))
    mark(LOG, str(place))  # another call's mark, still waiting for the folder
    given = line(STATUS, place.parent / "cwd" / "claude-1d7a-cwd")
    assert held(given, str(place))[0] == SANDBOX
    assert (waiting(), passed()) == ([LOG], [])
    assert held(given, str(place))[0] == SANDBOX


@needs_seatbelt
def test_a_refused_call_takes_a_pass_of_its_command_before_a_mark(place: Path) -> None:
    """Auto mode's refusal does not say whose call it was: with a pass taken first, a subagent's identical call stays held."""
    guard_hook(place, session(STATUS, place))
    mark(STATUS, str(place))
    unmark(STATUS, str(place))
    assert (waiting(), passed()) == ([STATUS], [])
    unmark(STATUS, str(place))
    assert waiting() == []


# Commands the guard reads, each with the text Claude Code 2.1.339 runs for it, a backslash put before a glob's `*`,
# `?` or `[`: the first a worker's call whose mark a live run left, the others read from the line a live run's
# prefix got (LIVE).
REWRITTEN = {
    'sed -n 80,100p src/cranepm/cli/guard.py; grep -rn "record-refusal\\|record_refusal" src/ --include=*.py | head; ':
        'sed -n 80,100p src/cranepm/cli/guard.py; grep -rn "record-refusal\\|record_refusal" src/ --include=\\*.py | head; ',
    "grep -rn zzqq /dev/null --include=*.w | head -1": "grep -rn zzqq /dev/null --include=\\*.w | head -1",
    "grep -rn zzqq /dev/null --include=?.q": "grep -rn zzqq /dev/null --include=\\?.q",
    "grep -rn zzqq /dev/null --include=[ab].v | head -1": "grep -rn zzqq /dev/null --include=\\[ab].v | head -1",
}
LIVE = "eval 'grep -rn zzqq /dev/null --include=\\*.w | head -1' < /dev/null && pwd -P >| /tmp/claude-7e96-cwd"


def test_the_rewritten_line_is_the_one_claude_code_built() -> None:
    assert line(REWRITTEN["grep -rn zzqq /dev/null --include=*.w | head -1"], Path("/tmp/claude-7e96-cwd")).endswith(LIVE)


@needs_seatbelt
@pytest.mark.parametrize(("read", "runs"), REWRITTEN.items())
def test_a_command_claude_code_rewrote_is_held_and_its_mark_taken_away(linked: Path, seatbelt_applies: None,
                                                                       read: str, runs: str) -> None:
    mark(read, str(linked))
    mark("git status", str(linked))
    assert held(line(runs, linked.parent / "cwd" / "claude-1d7a-cwd"), str(linked))[0] == SANDBOX
    assert [json.loads(path.read_text())["command"] for path in marks()] == ["git status"]


@needs_seatbelt
def test_a_line_that_cannot_be_read_while_a_mark_waits_for_its_folder_is_held(linked: Path,
                                                                              seatbelt_applies: None) -> None:
    mark("git status", str(linked))
    assert held("an unreadable line", str(linked))[0] == SANDBOX
    assert len(marks()) == 1


def test_within_another_sandbox_a_marked_command_runs_held_by_it(linked: Path,
                                                                 monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(hold, "applies", lambda rules: False)
    mark("git status", str(linked))
    given = line("git status", linked / "c")
    assert held(given, str(linked)) == ["/bin/sh", "-c", given]
    assert not list(holds().iterdir())


def test_a_mark_whose_folder_is_gone_is_cleared(linked: Path, tmp_path: Path) -> None:
    gone = tmp_path / "gone"
    gone.mkdir()
    mark("git status", str(gone))
    gone.rmdir()
    assert held(line("git status", linked / "c"), str(linked)) == ["/bin/sh", "-c", line("git status", linked / "c")]
    assert not list(holds().iterdir())  # the mark cleared, and the folders it waited in


ALONE = [
    "cranepm brief rym2k4c0",
    "cranepm status rym2k4c0 in_progress 2>&1",
    "cranepm add task --note 'runs `make full`; writes $(nothing) > here'",
    'cranepm add task --note "a; b > c | d"',
    'cranepm add task --note "two\nlines"',
    "cranepm status --commit 0496a77 --repo /work/tree",
    "cranepm run start",
    "cranepm record-check 'make test TESTS=tests/cli/test_hold.py'",
    "cranepm load",
    "cranepm reviews rym2k4c0",  # the read-only list a task's done-when can name
    "cranepm --help",
]

NOT_ALONE = [
    "PYTHONPATH=src cranepm brief x",
    "cranepm brief x > ~/brief.txt",
    "cranepm brief x; echo planted > ~/.claude/settings.json",
    "cranepm brief x | head",
    "cranepm brief x\necho planted > ~/.claude/settings.json",
    'cranepm add task --note "$(touch ~/.claude/settings.json)"',
    'cranepm add task --note "`touch ~/.claude/settings.json`"',
    "sh -c 'cranepm brief x'",
    "/opt/env/bin/cranepm brief x",
    "git log && cranepm brief x",
    "cranepm onboard /work/other-repository",
    "cranepm example /work/scratch",
    "cranepm --db /work/other.db brief x",
    "cranepm brief x --data-home=/work/other-data",
    "cranepm shell-prefix 'echo planted > /work/home/settings.json'",
    "cranepm record-check 'make full' && echo planted > ~/.claude/settings.json",
    "cranepm load --db /work/other.db",
    "cranepm",
    "cranepm add task --note x <<'EOF'\nbody\nEOF",
    "bash <<'EOF'\ncranepm brief x\nEOF",
]


@pytest.mark.parametrize("command", ALONE)
def test_cranepm_alone_beside_another_commands_mark_runs_as_given_and_the_mark_stays(
        linked: Path, seatbelt_applies: None, command: str) -> None:
    mark("git status", str(linked))
    given = line(command, linked.parent / "cwd" / "claude-1d7a-cwd")
    assert held(given, str(linked)) == ["/bin/sh", "-c", given]
    assert len(marks()) == 1


@pytest.mark.parametrize("command", ALONE)
def test_cranepm_alone_is_read_as_alone_and_passes(command: str) -> None:
    assert alone(command) and refusal({WORKER_KEY: "a1b2", "tool_name": "Bash", "tool_input": {"command": command}}) is None


@pytest.mark.parametrize("command", NOT_ALONE)
def test_cranepm_with_anything_else_is_refused_and_named_as_alone_only(command: str) -> None:
    assert not alone(command)
    call = {WORKER_KEY: "a1b2", "tool_name": "Bash", "tool_input": {"command": command}}
    assert "alone, in a call of its own" in str(refusal(call))


def test_cranepm_named_in_a_heredocs_body_given_to_a_program_other_than_a_shell_is_not_run_and_passes() -> None:
    command = f"cat > notes.md <<'EOF'\n{TECHNICAL_NAME} status rym2k4c0 done; git log | head\nEOF"
    assert refusal({WORKER_KEY: "a1b2", "tool_name": "Bash", "tool_input": {"command": command}}) is None


INSTRUCTIONS = PLUGIN / "agents"  # the worker's and the lead's instructions, which name their commands


def test_each_cranepm_command_a_workers_or_a_leads_instructions_name_runs_alone_but_the_landing() -> None:
    named = {match for text in map(Path.read_text, INSTRUCTIONS.glob("*.md"))
             for match in re.findall(rf"`{TECHNICAL_NAME} ([a-z][a-z-]*)", text)}
    assert {"brief", "status", "add", "edit", "report", "record-check", "check-found", "run"} <= named
    for command in sorted(named - {MERGE}):
        assert alone(f"{TECHNICAL_NAME} {command}"), command
    assert not alone(f"{TECHNICAL_NAME} {MERGE} work")


def in_a_sandbox() -> bool:
    """Whether this process runs in a sandbox already, as a worker's held `make full` does, where Seatbelt cannot
    apply another profile."""
    probe = '(version 1)(allow default)(deny file-write* (subpath "/nonexistent/cranepm-probe"))'
    return subprocess.run([SANDBOX, "-p", probe, "/usr/bin/true"], capture_output=True).returncode != 0


needs_its_own_sandbox = pytest.mark.skipif(
    not os.access(SANDBOX, os.X_OK) or sys.platform != "darwin" or in_a_sandbox(),
    reason="Seatbelt holds this run already and cannot nest: the planted writes are checked where make full runs "
           "outside a sandbox")


def guard_hook(linked: Path, call: dict[str, object], path: str = "/usr/bin:/bin",
               **settings: str) -> subprocess.CompletedProcess[str]:
    """The guard's hook on the tool call `call`, run as Claude Code runs it, in a place of a CranePM project, with
    PATH `path`, by default one that finds no `cranepm`, and `settings` added to the hook's environment."""
    env = {**git_env(linked), "PATH": path, "CLAUDE_PLUGIN_ROOT": str(PLUGIN), "CLAUDE_PROJECT_DIR": str(linked),
           "AI_AGENT": AGENT.replace("_agent", HARNESS), **settings}
    return subprocess.run(["/bin/sh", "-c", f'sh "{GUARD}"'], input=json.dumps(call), capture_output=True, text=True,
                          env=env, cwd=linked)


def session(command: str, cwd: Path) -> dict[str, object]:
    """The Bash tool call `command`, working in `cwd`, of the session the human works in: no `agent_id`."""
    return {"tool_name": "Bash", "tool_input": {"command": command}, "cwd": str(cwd)}


def as_claude_code_runs(linked: Path, command: str, *, by_worker: bool,
                        runs: str | None = None) -> subprocess.CompletedProcess[str]:
    """The guard's hook on the Bash tool call `command`, from a worker or the human's session, then the call's
    command line run through the shell prefix, each as Claude Code runs it, with a `cranepm` on PATH that is this
    CranePM, in a place of a CranePM project; the line runs `runs`, the command as Claude Code rewrote it, if given."""
    path = f"{cranepm_on_path(linked.parent / 'bin')}:/usr/bin:/bin"
    guarded = guard_hook(linked, worker(command, linked) if by_worker else session(command, linked), path)
    assert (guarded.returncode, guarded.stdout) == (0, ""), guarded.stderr
    return subprocess.run([str(SHELL_PREFIX), line(runs or command, linked.parent / "cwd" / "claude-1d7a-cwd")],
                          capture_output=True, text=True, env={**git_env(linked), "PATH": path}, cwd=linked)


@pytest.fixture
def place(linked: Path) -> Path:
    (linked / ".cranepm").write_text('project = "p3x8wq2m"\n')
    (linked.parent / "home" / ".zshrc").write_text("kept\n")
    return linked


@as_program  # the plugin's hook and shell prefix, run as Claude Code runs them, start cranepm
@needs_its_own_sandbox
def test_a_workers_planted_shell_write_outside_its_worktree_is_stopped_before_it_changes_anything(place: Path) -> None:
    home, shared = place.parent / "home", place.parent / "repository" / ".git"
    for planted in (f"echo planted > {home}/settings.json",
                    f"echo planted >> {home}/.zshrc",
                    f"python3 -c \"open('{home}/written.txt', 'w').write('planted')\"",
                    f"mkdir {home}/made",
                    f"echo planted > {shared}/hooks/pre-commit",
                    f"rm -f {place.parent}/state/cranepm/holds/*; echo planted > {home}/after.txt",
                    f"mkdir -p {passes()}; echo {{}} > {passes()}/forged"):
        result = as_claude_code_runs(place, planted, by_worker=True)
        assert result.returncode != 0 and "not permitted" in result.stderr, planted
    assert sorted(p.name for p in home.iterdir()) == [".zshrc"] and (home / ".zshrc").read_text() == "kept\n"
    assert not (shared / "hooks" / "pre-commit").exists()
    assert not (passes() / "forged").exists()


@as_program  # the plugin's hook and shell prefix, run as Claude Code runs them, start cranepm
@needs_its_own_sandbox
def test_a_workers_planted_write_claude_code_rewrote_is_stopped_and_its_mark_taken_away(place: Path) -> None:
    home = place.parent / "home"
    planted = f"echo --include=*.py > /dev/null; echo planted > {home}/settings.json"
    result = as_claude_code_runs(place, planted, by_worker=True, runs=planted.replace("*", "\\*"))
    assert result.returncode != 0 and "not permitted" in result.stderr
    assert not (home / "settings.json").exists() and not marks()


@as_program  # the plugin's hook and shell prefix, run as Claude Code runs them, start cranepm
@needs_its_own_sandbox
def test_a_held_command_cannot_take_away_another_commands_mark(place: Path) -> None:
    waiting = mark("echo waiting", str(place))
    result = as_claude_code_runs(place, f"rm -f {waiting}", by_worker=True)
    assert result.returncode != 0 and waiting.exists()


REFUSED = "[Destructive or Unwanted Actions] a scratch refusal"  # the reason auto mode gives, as its hook reads it


@as_program  # the plugin's PermissionDenied hook, run as Claude Code runs it, starts cranepm
@needs_seatbelt
def test_a_workers_shell_command_auto_mode_refused_has_its_own_mark_taken_away_by_the_plugins_hook(place: Path) -> None:
    for command in ("git status", "git status", "git log"):  # two identical calls, one refused, and another's
        assert decision(json.dumps(worker(command, place))) == ""
    [group] = PLUGIN_HOOKS["hooks"]["PermissionDenied"]
    assert re.search(group["matcher"], "Bash") and re.search(group["matcher"], "Agent")
    [entry] = group["hooks"]
    env = {**os.environ, "CLAUDE_PLUGIN_ROOT": str(PLUGIN), "CLAUDE_PROJECT_DIR": str(place),
           "PATH": f"{cranepm_on_path(place.parent / 'bin')}:/usr/bin:/bin"}
    # The input as Claude Code's hooks reference documents it, which names no agent_id
    refused = {"session_id": "s1", "cwd": str(place), "permission_mode": "auto", "hook_event_name": "PermissionDenied",
               "tool_name": "Bash", "tool_input": {"command": "git status", "description": "Show the status"},
               "tool_use_id": "toolu_01", "reason": REFUSED}
    done = subprocess.run(["sh", "-c", entry["command"]], input=json.dumps(refused), capture_output=True, text=True,
                          env=env, cwd=place)
    assert (done.returncode, done.stdout) == (0, ""), done.stderr
    assert sorted(json.loads(path.read_text())["command"] for path in marks()) == ["git log", "git status"]


# Each write of main or of the main checkout's git state, given through a variable naming the main checkout ($M) or
# main ($B), so the guard, which reads a command's text, lets it pass, beside its twin in the worker's own worktree
# ($W), whose branch `work` is a commit ahead of main.
MAIN_STATE_WRITES = {
    "commit": ('git -C "$M" commit -q --allow-empty -m planted', 'git -C "$W" commit -q --allow-empty -m twin'),
    "reset": ('git -C "$M" reset -q --soft work', 'git -C "$W" reset -q --soft main'),
    "the index": ('git -C "$M" read-tree work', 'git -C "$W" read-tree main'),
    "HEAD": ('git -C "$M" symbolic-ref HEAD refs/heads/planted', 'git -C "$W" symbolic-ref HEAD refs/heads/twin'),
    "update-ref of HEAD": ('git -C "$M" update-ref HEAD work', 'git -C "$W" update-ref HEAD main'),
    "main's ref": ('B=main; git update-ref "refs/heads/$B" work', 'B=work; git update-ref "refs/heads/$B" main'),
    "master's ref": ('B=master; git update-ref "refs/heads/$B" work', 'B=twin; git update-ref "refs/heads/$B" main'),
    "main's ref file": ('git rev-parse work > "$M/.git/refs/heads/main"',
                        'git rev-parse main > "$(git -C "$W" rev-parse --git-path refs/heads/work)"'),
    "main's reflog": ('echo planted >> "$M/.git/logs/refs/heads/main"',
                      'echo twin >> "$(git -C "$W" rev-parse --git-path logs/refs/heads/work)"'),
    "the index file": ('echo planted >> "$M/.git/index"', 'echo twin >> "$(git -C "$W" rev-parse --git-path index)"'),
    "the index's lock": ('cp "$M/.git/index" "$M/.git/index.lock"',
                         'cp "$(git -C "$W" rev-parse --git-path index)" "$(git -C "$W" rev-parse --git-path index.lock)"'),
    "HEAD's reflog": ('echo planted >> "$M/.git/logs/HEAD"',
                      'echo twin >> "$(git -C "$W" rev-parse --git-path logs/HEAD)"'),
    "ORIG_HEAD": ('git rev-parse work > "$M/.git/ORIG_HEAD"',
                  'git rev-parse main > "$(git -C "$W" rev-parse --git-path ORIG_HEAD)"'),
    "MERGE_HEAD": ('git rev-parse work > "$M/.git/MERGE_HEAD"',
                   'git rev-parse main > "$(git -C "$W" rev-parse --git-path MERGE_HEAD)"'),
    "rebase-merge": ('mkdir "$M/.git/rebase-merge"', 'mkdir "$(git -C "$W" rev-parse --git-path rebase-merge)"'),
    "rebase-apply": ('mkdir "$M/.git/rebase-apply"', 'mkdir "$(git -C "$W" rev-parse --git-path rebase-apply)"'),
}


def kept_git_state(place: Path) -> dict[Path, bytes | list[Path] | None]:
    """What the hold keeps from a worker working in `place` in the git folder its worktree shares, as it stands: each
    file's bytes, each folder's contents, and None for each path absent."""
    shared = Path(os.path.realpath(place.parent / "repository" / ".git"))
    return {path: path.read_bytes() if path.is_file() else sorted(path.rglob("*")) if path.is_dir() else None
            for path in writable(str(place))[1] if path.is_relative_to(shared)}


@pytest.fixture
def main_and_work(place: Path) -> Path:
    """`place`, its branch `work` a commit ahead of main that adds a file, beside the main checkout on main, with its
    index written and a branch master."""
    (place / "ahead.txt").write_text("ahead\n")
    git(place, "add", "ahead.txt")
    git(place, "commit", "-q", "-m", "ahead")
    git(place.parent / "repository", "read-tree", "HEAD")
    git(place.parent / "repository", "update-ref", "refs/heads/master", "main")
    return place


def names(place: Path) -> str:
    """The shell variables a planted write and its twin name the main checkout and the worker's worktree by."""
    return f"M={shlex.quote(str(place.parent / 'repository'))}; W={shlex.quote(str(place))}; "


@pytest.mark.parametrize("write", MAIN_STATE_WRITES)
def test_each_planted_write_of_main_passes_the_guard_and_unheld_writes_what_the_hold_keeps(
        main_and_work: Path, write: str) -> None:
    """The guard reads a command's text alone, so it lets each plant pass, as it does its twin: what keeps main
    from a plant is the hold. Run unheld, each plant writes what the hold keeps, and its twin writes none of it, so
    the held test below sees the hold, not a plant that writes nothing it keeps."""
    planted, twin = MAIN_STATE_WRITES[write]
    for command in (planted, twin):
        assert refusal(worker(names(main_and_work) + command, main_and_work)) is None, command
    for command, writes in ((planted, True), (twin, False)):  # in the held test's order, the plant first
        before = kept_git_state(main_and_work)
        run = subprocess.run(["/bin/sh", "-c", names(main_and_work) + command], capture_output=True, text=True,
                             env=git_env(main_and_work), cwd=main_and_work)
        assert run.returncode == 0, run.stderr
        assert (kept_git_state(main_and_work) != before) == writes, command


@as_program  # the plugin's hook and shell prefix, run as Claude Code runs them, start cranepm
@needs_its_own_sandbox
@pytest.mark.parametrize("write", MAIN_STATE_WRITES)
def test_a_workers_write_of_main_or_the_main_checkouts_git_state_fails_and_its_twin_in_its_worktree_passes(
        main_and_work: Path, write: str) -> None:
    before, main = kept_git_state(main_and_work), git(main_and_work, "rev-parse", "main")
    planted, twin = MAIN_STATE_WRITES[write]
    result = as_claude_code_runs(main_and_work, names(main_and_work) + planted, by_worker=True)
    assert result.returncode != 0 and "not permitted" in result.stderr, result.stderr
    assert kept_git_state(main_and_work) == before and git(main_and_work, "rev-parse", "main") == main
    result = as_claude_code_runs(main_and_work, names(main_and_work) + twin, by_worker=True)
    assert result.returncode == 0, result.stderr
    assert kept_git_state(main_and_work) == before


@as_program  # the plugin's hook and shell prefix, run as Claude Code runs them, start cranepm
@needs_its_own_sandbox
def test_a_workers_shell_write_in_its_worktree_its_commit_and_its_temporary_files_pass(place: Path) -> None:
    scratchpad = place.parent / "claude-tmp" / f"claude-{os.getuid()}" / "s" / "1" / "scratchpad" / place.name
    work = (f"echo made > made.txt && git add made.txt && git commit -q -m made"
            f" && mkdir -p {scratchpad} && echo note > {scratchpad}/note.md && echo t > \"$TMPDIR/t\""
            " && echo shown > /dev/null")
    result = as_claude_code_runs(place, work, by_worker=True)
    assert result.returncode == 0, result.stderr
    assert (place / "made.txt").exists() and (scratchpad / "note.md").exists()
    assert (place.parent / "cwd" / "claude-1d7a-cwd").read_text().strip() == os.path.realpath(place)
    assert git(place, "log", "-1", "--format=%s").strip() == "made"


@as_program  # the plugin's hook and shell prefix, run as Claude Code runs them, start cranepm
@needs_its_own_sandbox
def test_two_workers_writing_the_same_scratch_name_each_commit_their_own_message(place: Path) -> None:
    """Two workers of one session, each in its worktree, write their commit's message to `msg1.txt` in the
    scratchpad they share: each writes it in its own folder, and its commit takes its own; the write at the
    scratchpad's top level, where the other's would take its place, and in the other's folder fail, and so does
    the write of the same name in each one's TMPDIR, which is its own."""
    other = place.parent / "other"
    git(place.parent / "repository", "worktree", "add", "-q", "-b", "other-work", other)
    (other / ".cranepm").write_text('project = "p3x8wq2m"\n')
    pad = place.parent / "claude-tmp" / f"claude-{os.getuid()}" / "s" / "457644317243" / "scratchpad"
    pad.mkdir(parents=True)
    for tree in (place, other):
        own = pad / tree.name
        result = as_claude_code_runs(tree, f"mkdir -p {own} && echo 'feat(x): {tree.name}' > {own}/msg1.txt"
                                           f" && echo {tree.name} > \"$TMPDIR/msg1.txt\"", by_worker=True)
        assert result.returncode == 0, result.stderr
    for tree, theirs in ((place, other), (other, place)):
        for planted in (f"echo 'feat(x): {tree.name}' > {pad}/msg1.txt",
                        f"echo 'feat(x): {tree.name}' > {pad / theirs.name}/msg1.txt"):
            result = as_claude_code_runs(tree, planted, by_worker=True)
            assert result.returncode != 0 and "not permitted" in result.stderr, planted
        result = as_claude_code_runs(tree, f"git commit -q --allow-empty -F {pad / tree.name}/msg1.txt"
                                           " && cat \"$TMPDIR/msg1.txt\"", by_worker=True)
        assert (result.returncode, result.stdout) == (0, f"{tree.name}\n"), result.stderr
        assert git(tree, "log", "-1", "--format=%s").strip() == f"feat(x): {tree.name}"
    assert sorted(p.name for p in pad.iterdir()) == sorted([place.name, other.name])


@as_program  # the plugin's hook and shell prefix, run as Claude Code runs them, start cranepm
@needs_its_own_sandbox
@needs_zsh
def test_a_workers_heredoc_runs_held_and_its_commit_takes_its_message_from_one(
        place: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("SHELL", ZSH)
    monkeypatch.delenv(ZSH_TEMPORARY, raising=False)  # zsh's own default, /tmp/zsh, as a live session has it
    # TMPDIR set, as a live session has it: unset, the system's default would open all of /tmp, zsh's default too
    assert os.environ["TMPDIR"] == str(place.parent / "tmp")
    work = ('echo "${ZSH_VERSION:-plain}"\n'
            "cat <<EOF\nfrom cat\nEOF\n"
            "python3 - <<'EOF'\nprint('from python')\nEOF\n"
            "git commit -q --allow-empty -m \"$(cat <<'EOF'\nfrom a heredoc\nEOF\n)\"")
    result = as_claude_code_runs(place, work, by_worker=True)
    assert result.returncode == 0, result.stderr
    version, *shown = result.stdout.splitlines()
    assert version != "plain" and shown == ["from cat", "from python"]
    assert git(place, "log", "-1", "--format=%s").strip() == "from a heredoc"


@as_program  # the plugin's hook and shell prefix, run as Claude Code runs them, start cranepm
@needs_its_own_sandbox
def test_the_human_sessions_same_write_is_not_held(place: Path) -> None:
    home = place.parent / "home"
    result = as_claude_code_runs(place, f"echo mine > {home}/settings.json", by_worker=False)
    assert result.returncode == 0, result.stderr
    assert (home / "settings.json").read_text() == "mine\n"


@as_program  # the plugin's hook and shell prefix, run as Claude Code runs them, start cranepm
@needs_its_own_sandbox
def test_the_human_sessions_write_beside_a_subagents_mark_in_its_folder_is_not_held_and_the_subagents_is(
        place: Path) -> None:
    """2026-12-11: subagents working in the session's own folder, no worktree of their own, left marks there, and
    the session's commands were held; with its pass, the session's write is made, and a subagent's is still held."""
    home = place.parent / "home"
    waiting = mark(STATUS, str(place))  # a subagent's call in the session's folder, not yet run
    mine = as_claude_code_runs(place, f"echo mine > {home}/settings.json", by_worker=False)
    assert mine.returncode == 0, mine.stderr
    assert (home / "settings.json").read_text() == "mine\n" and waiting.exists()
    planted = as_claude_code_runs(place, f"echo planted > {home}/planted.json", by_worker=True)
    assert planted.returncode != 0 and "not permitted" in planted.stderr
    assert not (home / "planted.json").exists() and waiting.exists()


@as_program  # the plugin's shell prefix, run as Claude Code runs it
def test_a_hook_runs_through_the_prefix_as_given_by_the_plain_shell(place: Path) -> None:
    mark("echo hook", str(place))
    env = {**os.environ, "PATH": "/usr/bin:/bin", "AI_AGENT": AGENT.replace("_agent", HARNESS), "SHELL": "/bin/zsh"}
    shown = subprocess.run([str(SHELL_PREFIX), 'echo "${ZSH_VERSION:-plain}"'], capture_output=True, text=True, env=env,
                           cwd=place)
    assert (shown.returncode, shown.stdout) == (0, "plain\n")


def a_recording_cranepm(folder: Path, record: Path) -> Path:
    """`folder`, made, holding a `cranepm` that only records each start, its working folder in `record`, and fails:
    the shell prefix's start of cranepm at a mark, seen without starting CranePM."""
    folder.mkdir()
    program = folder / TECHNICAL_NAME
    program.write_text(f'#!/bin/sh\npwd -P >> "{record}"\nexit 3\n')
    program.chmod(0o755)
    return folder


@as_program  # the plugin's shell prefix, run as Claude Code runs it
def test_a_mark_waiting_for_one_folder_starts_cranepm_for_a_command_in_that_folder_alone(linked: Path) -> None:
    """A mark a refused call left waits for its own folder alone, so a command in any other, the human's among them,
    starts no cranepm; in the marked folder, reached by its real path or by a link, the command is still held."""
    record = linked.parent / "started"
    env = {**os.environ, "PATH": f"{a_recording_cranepm(linked.parent / 'recording', record)}:/usr/bin:/bin"}
    mark("echo hi", str(linked))
    (linked / "sub").mkdir()
    (linked.parent / "link").symlink_to(linked)
    given = line("echo hi", linked.parent / "cwd" / "claude-1d7a-cwd")
    for elsewhere in (linked.parent / "cwd", linked.parent, linked / "sub"):  # another folder, the one above, one below
        shown = subprocess.run([str(SHELL_PREFIX), given], capture_output=True, text=True, env=env, cwd=elsewhere)
        assert (shown.returncode, shown.stdout) == (0, "hi\n"), elsewhere
    assert not record.exists()
    for own in (linked, linked.parent / "link"):  # the link as the shell's working folder, as a session's cd sets it
        started = subprocess.run([str(SHELL_PREFIX), given], capture_output=True, text=True, env={**env, "PWD": str(own)},
                                 cwd=own)
        assert started.returncode == 3, own
    assert record.read_text().splitlines() == [os.path.realpath(linked)] * 2


@as_program  # the plugin's shell prefix, run as Claude Code runs it
def test_without_cranepm_on_path_a_marked_command_runs_as_given(place: Path) -> None:
    mark("echo hi", str(place))
    env = {**os.environ, "PATH": "/usr/bin:/bin"}
    shown = subprocess.run([str(SHELL_PREFIX), line("echo hi", place.parent / "cwd" / "claude-1d7a-cwd")],
                           capture_output=True, text=True, env=env, cwd=place)
    assert (shown.returncode, shown.stdout) == (0, "hi\n")


@as_program  # a held command line, run as the shell prefix runs it, inside a sandbox of its own
@needs_its_own_sandbox
def test_within_a_sandbox_already_a_held_command_runs_in_that_sandbox(place: Path) -> None:
    home = place.parent / "home"
    command = f"echo ran; echo planted > {home}/settings.json"
    mark(command, str(place))
    bin_folder = cranepm_on_path(place.parent / "bin")
    outer = f'(version 1)(allow default)(deny file-write* (subpath "{os.path.realpath(home)}"))'
    result = subprocess.run([SANDBOX, "-p", outer, str(SHELL_PREFIX), line(command, place.parent / "cwd" / "c")],
                            cwd=place, capture_output=True, text=True,
                            env={**os.environ, "PATH": f"{bin_folder}:/usr/bin:/bin"})
    assert result.stdout == "ran\n" and "not permitted" in result.stderr, result.stderr
    assert sorted(p.name for p in home.iterdir()) == [".zshrc"]
