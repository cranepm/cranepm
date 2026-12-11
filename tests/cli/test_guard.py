"""The guard on worker sessions (cranepm/cli/guard.py): a worker's call that reaches beyond this machine or that git cannot
restore is refused, the same call from the session the human works in passes, and every call that only reads or
stays local passes. The plugin's PreToolUse hook (method/hooks/guard.sh) refuses a worker's planted push in a
place of a CranePM project, run as Claude Code runs it, and stays silent for the main session's push and outside
every place. A worker's file edit or write outside its worktree is refused, naming the main session as where the
change goes, and one inside it, or in Claude Code's temporary folder, passes. Each refused call has its passing twin
as the control that the check stays quiet where there is nothing to refuse. A worker's `cranepm merge` is refused,
saying landing is the main session's, and the main session's passes. A worker's git command that moves the main
branch, as a worktree can since it shares its repository's branches, is refused, saying moving main is the main
session's; the main session's same command, and the worker's same moves of its own branch, pass. So is a worker's git
command that writes the branch the place's main checkout is on, main, from that checkout, reached from its working
folder, by -C or --git-dir or after a cd there; the same command in its own worktree, the main checkout's reads, the
main session's same command, and a commit there once the checkout is off main or in another repository, pass. A
heredoc's body given to a program other than a shell passes, though it names refused commands after a backtick; a
refused command outside the body, in a body a shell reads or one whose substitutions the shell runs, and after a
heredoc the guard cannot place for sure, is refused, and a heredoc's commit message given from the main checkout
is refused as the commit is."""

import json
import os
import re
import subprocess
from pathlib import Path

import pytest

from cranepm import TECHNICAL_NAME
from cranepm.cli.guard import (FILE_TOOLS, HANDBACK, LANDING, MAIN_CHECKOUT_WRITES, MAIN_ENDING, OWN_FOLDER_ENDING,
                               WORKER_ENV, WORKER_KEY, decision, refusal)
from cranepm.cli.hold import SCRATCH_ENV
from cranepm.cli.merge import COMMAND as MERGE
from cranepm.cli.places import MARKER
from cranepm.cli.report import MAIN_BRANCHES
from scratch_git import commit_file, git, new_repo
from conftest import cranepm_on_path, as_program
from repository_files import PLUGIN, PLUGIN_HOOKS


REFUSED = [
    "git push origin main",
    "git -C /some/repo push",
    "git -c user.name=x push --tags",
    "cd repo && git push",
    "echo $(git push)",
    'echo "$(git push)"',
    'echo "`git push`"',
    'git commit -m "say $(echo "$(git push)")"',
    'echo "${x:-$(git push)}"',
    'echo "$(case x in x) git push;; esac)"',
    "echo hi # a comment\ngit push",
    "echo a#b; git push",
    "echo ${x:-a #b}; git push",
    "bash -lc 'git push origin HEAD'",
    "sh -c \"gh pr create --fill\"",
    "eval git push",
    "FOO=1 env git push",
    "conda run -n cranepm git push",
    "python3 ~/project/tools/push_data.py data-home",
    "conda run -n cranepm python scripts/release.py push",
    "./publish.sh",
    "gh pr create --fill",
    "gh pr merge 12",
    "gh release create v1",
    "gh api -X POST repos/o/r/issues",
    "gh api repos/o/r/issues -f title=x",
    "twine upload dist/*",
    "python -m twine upload dist/*",
    "npm publish",
    "uv publish",
    "curl -X POST https://example.org/api",
    "curl -d x=1 https://example.org/api",
    "wget --post-data=x https://example.org",
    "ssh host ls",
    "scp file host:/tmp/",
    "rsync -a dist/ host:/srv/",
    "git reset --hard HEAD~1",
    "git clean -fdx",
    "git branch -D old",
    "git stash drop",
    "git reflog expire --all",
    "git worktree remove --force ../wt",
    "conda env remove -n cranepm",
]

LANDINGS = [
    f"{TECHNICAL_NAME} {MERGE} worktree-agent-a1",
    f"{TECHNICAL_NAME} {MERGE} --task rym2k4c0 worktree-agent-a1",
    f"conda run -n cranepm {TECHNICAL_NAME} {MERGE} worktree-agent-a1",
    f"python -m {TECHNICAL_NAME} {MERGE} worktree-agent-a1",
    f"python3 -m {TECHNICAL_NAME}.cli.main {MERGE} worktree-agent-a1",
]

MAIN, OTHER_MAIN = MAIN_BRANCHES
OWN = "worktree-agent-a1"  # the worker's own branch

MAIN_MOVES = [
    f"git branch -f {MAIN}",
    f"git branch --force {MAIN} {OWN}",
    f"git branch -fM {MAIN}",
    f"git branch -M {OWN} {MAIN}",
    f"git branch -m {MAIN} old",
    f"git branch -C {MAIN}",
    f"git branch --copy {OWN} {MAIN}",
    f"git branch -d {MAIN}",
    f"git branch -D {OTHER_MAIN}",
    f"git update-ref refs/heads/{MAIN} HEAD",
    f"git update-ref -m 'move it' refs/heads/{MAIN} HEAD",
    f"git update-ref -d refs/heads/{MAIN}",
    f"git fetch . HEAD:{MAIN}",
    f"git fetch --depth 1 origin +{OWN}:refs/heads/{MAIN}",
    f"git pull . {OWN}:{MAIN}",
    f"git push . HEAD:{MAIN}",
    f"git checkout -B {MAIN} --ignore-other-worktrees",
    f"git switch -C {MAIN}",
    f"git worktree add -f -B {MAIN} ../main-again",
    f"printf 'update refs/heads/{MAIN} HEAD' | git update-ref --stdin",
    f"git -C /some/repo branch -f {MAIN} HEAD",
    f"conda run -n cranepm git fetch . HEAD:{MAIN}",
    f"sh -c 'git update-ref refs/heads/{MAIN} HEAD'",
]

OWN_MOVES = [
    f"git branch -f {OWN} {MAIN}",
    f"git branch -M {OWN}",
    f"git branch -m {OWN} {OWN}-2",
    f"git branch -c {MAIN} {OWN}-copy",
    f"git branch -d {OWN}-2",
    f"git branch --merged {MAIN}",
    f"git branch -f {MAIN}line",
    f"git update-ref refs/heads/{OWN} HEAD",
    f"git update-ref refs/heads/{MAIN}-old HEAD",
    f"git fetch . HEAD:{OWN}",
    f"git fetch origin {MAIN}",
    f"git fetch origin {MAIN}:refs/remotes/origin/{MAIN}",
    f"git pull origin {MAIN}",
    f"git checkout -B {OWN} {MAIN}",
    f"git checkout -b {MAIN}",
    f"git switch -C {OWN} {MAIN}",
    f"git worktree add -B {OWN} ../wt {MAIN}",
    f"git worktree add -b {MAIN} ../wt",
    f"git rebase {MAIN}",
    f"git log {MAIN}..HEAD",
]

PASSING = [
    "git status && git log --oneline -3 | head",
    "git commit -m 'feat(x): push the button'",
    "git stash push -m wip",
    "git reset --soft HEAD~1",
    "git branch -d merged",
    "git worktree remove ../wt",
    "grep -n push file.py",
    "echo 'git push'",
    "echo hi # ; git push",
    'git commit -m "fix #12; then git push"',
    'echo "\\$(git push)"',
    "gh pr view 12",
    "gh pr list --state open",
    "gh api repos/o/r/issues",
    "gh auth status",
    "curl -s https://example.org",
    "rsync -a dist/ /tmp/copy/",
    "conda run -n cranepm python scripts/release.py build",
    "python -m pytest tests/cli/test_guard.py",
    "make full",
    "cranepm report rym2k4c0",
    f"echo {TECHNICAL_NAME} {MERGE}",
    f"{TECHNICAL_NAME} brief {MERGE}",
    f"git {MERGE} --no-ff worktree-agent-a1",
]

LANDING_TEXT = f"`{TECHNICAL_NAME} {MERGE}` lands it, then git push"  # text naming refused commands after a backtick

HEREDOC_DATA = [  # a heredoc's body given to a program other than a shell: data, not commands
    f"git commit -F - <<'EOF'\nfeat(x): {LANDING_TEXT}\nEOF",
    f"git commit -m \"$(cat <<'EOF'\nfeat(x): say \"{LANDING_TEXT}\"\nEOF\n)\"",
    "cat > notes.md <<EOF\ngit push origin main\nEOF",
    f"cat <<-\"EOF\" > notes.md\n\t{LANDING_TEXT}\n\tEOF",
    f"cat <<'ONE' > a.md; cat <<\\TWO > b.md\n{LANDING_TEXT}\nONE\n{LANDING_TEXT}\nTWO",
    f"cat > \"${{TMPDIR}}/msg\" <<'EOF'\n{LANDING_TEXT}\nEOF",
    "tee notes.md <<'EOF'\ngh pr create --fill\nEOF",
    f"git add . && git commit -F - <<'EOF'\n{TECHNICAL_NAME} {MERGE} lands it\nEOF",
]

HEREDOC_COMMANDS = [  # a refused command a shell runs: outside the body, in a body a shell reads, or one unsure
    "bash <<'EOF'\ngit push\nEOF",
    "conda run -n cranepm bash <<'EOF'\ngit push\nEOF",
    "cat <<'EOF' | sh\ngit push\nEOF",
    "sh -s <<'EOF'\ngit push\nEOF",
    ". /dev/stdin <<'EOF'\ngit push\nEOF",
    "sudo -u ben bash <<'EOF'\ngit push\nEOF",
    "nice -n 5 bash <<'EOF'\ngit push\nEOF",
    "command -p sh <<'EOF'\ngit push\nEOF",
    "timeout -s KILL 5 bash <<'EOF'\ngit push\nEOF",
    "docker run -i image sh <<'EOF'\ngit push\nEOF",
    "fish <<'EOF'\ngit push\nEOF",
    "$SHELL <<'EOF'\ngit push\nEOF",
    "sh -c 'cat <<EOF\ngit push\nEOF'",
    "cat <<'EOF' > notes.md\nok\nEOF\ngit push",
    "cat <<'EOF' > notes.md && git push\nok\nEOF",
    "git push <<'EOF'\nok\nEOF",
    "cat <<EOF > notes.md\n`git push`\nEOF",
    "cat <<EOF > notes.md\n$(git push)\nEOF",
    "cat <<< 'ok'\ngit push",
    "echo 'a <<EOF b'\ngit push\nEOF",
    'echo "a <<EOF b"\ngit push\nEOF',
    "echo \"${x:-\"<<EOF \"}\"\ngit push\nEOF",
    "echo ${x/<<EOF /y}\ngit push\nEOF",
    "echo $((1<<EOF))\ngit push\nEOF",
    "echo $((1<<EOF\n))\ngit push\nEOF\n))",
    "((x = 1 + (2<<EOF)))\ngit push\nEOF",
    "echo $(cat <<EOF)\ngit push\nEOF",
    "echo $(cat <<EOF) $(echo\ngit push\nEOF\n)",
    "echo `cat <<EOF `\ngit push\nEOF",
    "echo \"$(case x in x) echo \" <<EOF \";; esac)\"\ngit push\nEOF",
    "cat <<EOF\ngit push",
    "echo $[1<<EOF ]\ngit push\nEOF",
    "echo hi # <<EOF\ngit push\nEOF",
    "git commit -m \"$(bash <<'EOF'\ngit push\nEOF\n)\"",
    "cat <<EOF\nE\\\nOF\ngit push\nEOF",
]


@pytest.fixture(autouse=True)
def outside_every_repository(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """A call that names no working folder is read from the test's own, outside every repository, so no test reads
    the checkout it runs in, a main checkout on main where the checks run on main, as the folder a git command
    writes."""
    monkeypatch.chdir(tmp_path)


def worker(command: str, cwd: Path | None = None) -> dict[str, object]:
    call: dict[str, object] = {WORKER_KEY: "a1b2", "tool_name": "Bash", "tool_input": {"command": command}}
    return {**call, "cwd": str(cwd)} if cwd else call


@pytest.mark.parametrize("command", REFUSED)
def test_a_workers_call_that_reaches_beyond_this_machine_or_loses_work_is_refused(command: str) -> None:
    assert refusal(worker(command)) is not None


@pytest.mark.parametrize("command", REFUSED)
def test_the_same_call_from_the_main_session_passes(command: str, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv(WORKER_ENV, raising=False)
    assert refusal({"tool_name": "Bash", "tool_input": {"command": command}}) is None


@pytest.mark.parametrize("command", PASSING)
def test_a_workers_call_that_reads_or_stays_local_passes(command: str) -> None:
    assert refusal(worker(command)) is None


@pytest.mark.parametrize("command", HEREDOC_DATA)
def test_a_heredocs_body_given_to_a_program_other_than_a_shell_is_read_as_data(command: str) -> None:
    assert refusal(worker(command)) is None


@pytest.mark.parametrize("command", HEREDOC_COMMANDS)
def test_a_refused_command_outside_a_heredocs_body_or_in_one_a_shell_runs_is_refused(command: str) -> None:
    assert refusal(worker(command)) is not None


def test_a_session_started_as_a_worker_is_refused_as_a_subagent_is(monkeypatch: pytest.MonkeyPatch) -> None:
    call = {"tool_name": "Bash", "tool_input": {"command": "git push"}}
    monkeypatch.delenv(WORKER_ENV, raising=False)
    assert refusal(call) is None
    monkeypatch.setenv(WORKER_ENV, "rym2k4c0")
    assert refusal(call) is not None


def test_an_mcp_tool_that_writes_is_refused_and_one_that_reads_passes() -> None:
    assert refusal({WORKER_KEY: "a", "tool_name": "mcp__github__create_pull_request"}) is not None
    assert refusal({WORKER_KEY: "a", "tool_name": "mcp__claude-artifacts__publish_version"}) is not None
    assert refusal({WORKER_KEY: "a", "tool_name": "mcp__github__get_issue"}) is None
    assert refusal({WORKER_KEY: "a", "tool_name": "mcp__claude-artifacts__read_artifact"}) is None


def test_the_decision_denies_with_the_reason_and_says_nothing_for_a_passing_call() -> None:
    denied = json.loads(decision(json.dumps(worker("git push"))))["hookSpecificOutput"]
    assert denied["hookEventName"] == "PreToolUse" and denied["permissionDecision"] == "deny"
    assert "git push" in denied["permissionDecisionReason"]
    assert decision(json.dumps(worker("git status"))) == ""


@pytest.mark.parametrize("command", LANDINGS)
def test_a_workers_landing_is_refused_saying_landing_is_the_main_sessions(command: str) -> None:
    why = json.loads(decision(json.dumps(worker(command))))["hookSpecificOutput"]["permissionDecisionReason"]
    assert LANDING in why and "is the main session's" in why and "beyond this machine" not in why


@pytest.mark.parametrize("command", LANDINGS)
def test_the_main_sessions_landing_passes(command: str, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv(WORKER_ENV, raising=False)
    assert decision(json.dumps({"tool_name": "Bash", "tool_input": {"command": command}})) == ""


@pytest.mark.parametrize("command", MAIN_MOVES)
def test_a_workers_git_command_that_moves_main_is_refused_saying_main_is_the_main_sessions(command: str) -> None:
    why = json.loads(decision(json.dumps(worker(command))))["hookSpecificOutput"]["permissionDecisionReason"]
    assert MAIN_ENDING in why and "is the main session's" in why and "beyond this machine" not in why


@pytest.mark.parametrize("command", MAIN_MOVES)
def test_the_main_sessions_move_of_main_passes(command: str, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv(WORKER_ENV, raising=False)
    assert decision(json.dumps({"tool_name": "Bash", "tool_input": {"command": command}})) == ""


@pytest.mark.parametrize("command", OWN_MOVES)
def test_a_workers_move_of_its_own_branch_or_a_read_of_main_passes(command: str) -> None:
    assert refusal(worker(command)) is None


# A worker's git command that writes the branch its checkout is on, each way a command reaches the main checkout:
# from its working folder, by -C, by --git-dir, after a cd there, and in a folder within it.
IN_MAIN = ["git {sub}", "git -C {main} {sub}", "git -C {own} -C ../main {sub}", "git --git-dir={main}/.git {sub}",
           "git --git-dir {main}/.git {sub}", "cd {main} && git {sub}", "cd {main}/src; git -c x.y=z {sub}",
           "conda run -n cranepm git -C {main} {sub}", "sh -c 'cd {main} && git {sub}'"]
# The same commands in the worker's own worktree, and the main checkout's reads.
IN_OWN = ["git {sub}", "git -C {own} {sub}", "git -C {main} -C ../own {sub}", "cd {own} && git {sub}",
          "cd {main} && cd {own} && git {sub}", "git -C {main} log", "cd {main} && git status && git diff"]


@pytest.fixture
def checkouts(tmp_path: Path) -> tuple[Path, Path]:
    """A place's main checkout, on main, and a worker's worktree of it, on a branch of its own, as git makes them."""
    main, own = tmp_path / "main", tmp_path / "own"
    new_repo(main, hooks=False)
    commit_file(main, "src/a.txt", "a", "first", hooks=False)
    git(main, "worktree", "add", "-q", "-b", "worktree-agent-a1", own, hooks=False)
    return main, own


def as_written(command: str, checkouts: tuple[Path, Path], sub: str) -> str:
    return command.format(main=checkouts[0], own=checkouts[1], sub=sub)


# The branch HEAD names, written by its plumbing: main from the main checkout, and the worker's own from its worktree.
HEAD_WRITES = ["update-ref HEAD HEAD~0", "update-ref -m \"move it\" HEAD HEAD~0", "update-ref -d HEAD"]
# HEAD detached in place of the branch it names, which writes no branch.
HEAD_DETACHED = "update-ref --no-deref HEAD HEAD~0"


@pytest.mark.parametrize("sub", [*sorted(MAIN_CHECKOUT_WRITES), *HEAD_WRITES])
@pytest.mark.parametrize("command", IN_MAIN)
def test_a_workers_git_command_writing_main_from_the_main_checkout_is_refused_saying_main_is_the_main_sessions(
        command: str, sub: str, checkouts: tuple[Path, Path]) -> None:
    cwd = checkouts[0] if command == IN_MAIN[0] else checkouts[1]
    out = json.loads(decision(json.dumps(worker(as_written(command, checkouts, sub), cwd))))
    why = out["hookSpecificOutput"]["permissionDecisionReason"]
    assert MAIN_ENDING in why and "is the main session's" in why and str(checkouts[0]) in why


@pytest.mark.parametrize("sub", sorted(MAIN_CHECKOUT_WRITES))
@pytest.mark.parametrize("command", IN_MAIN)
def test_the_main_sessions_same_command_in_the_main_checkout_passes(command: str, sub: str,
                                                                    checkouts: tuple[Path, Path],
                                                                    monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv(WORKER_ENV, raising=False)
    call = {"tool_name": "Bash", "cwd": str(checkouts[0]), "tool_input": {"command": as_written(command, checkouts, sub)}}
    assert refusal(call) is None


@pytest.mark.parametrize("sub", [*sorted(MAIN_CHECKOUT_WRITES), *HEAD_WRITES])
@pytest.mark.parametrize("command", IN_OWN)
def test_a_workers_same_command_in_its_own_worktree_or_a_read_of_the_main_checkout_passes(
        command: str, sub: str, checkouts: tuple[Path, Path]) -> None:
    assert refusal(worker(as_written(command, checkouts, sub), checkouts[1])) is None


def test_a_workers_write_in_a_checkout_off_main_or_in_another_repository_or_of_a_detached_head_passes(
        checkouts: tuple[Path, Path], tmp_path: Path) -> None:
    main, own = checkouts
    elsewhere = new_repo(tmp_path / "elsewhere", hooks=False)
    assert refusal(worker(f"git -C {elsewhere} commit -m x", own)) is None
    assert refusal(worker(f"git -C {main} commit -m x", own)) is not None
    assert refusal(worker(f"git -C {main} {HEAD_DETACHED}", own)) is None
    git(main, "switch", "-q", "-c", "other", hooks=False)
    assert refusal(worker(f"git -C {main} commit -m x", own)) is None


def test_a_heredoc_commit_message_passes_in_the_workers_worktree_and_is_refused_from_the_main_checkout(
        checkouts: tuple[Path, Path]) -> None:
    main, own = checkouts
    message = f"<<'EOF'\nfeat(x): {LANDING_TEXT}\nEOF"
    assert refusal(worker(f"git commit -F - {message}", own)) is None
    for command in (f"git -C {main} commit -F - {message}", f"cd {main} && git commit -F - {message}"):
        why = json.loads(decision(json.dumps(worker(command, own))))["hookSpecificOutput"]["permissionDecisionReason"]
        assert MAIN_ENDING in why and str(main) in why


def test_unreadable_input_from_a_worker_is_refused(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv(WORKER_ENV, raising=False)
    assert "deny" in decision('{"agent_id": "a1", broken')
    assert decision("not json at all") == ""


def hook(tmp_path: Path, session: Path, hook_input: dict[str, object], path: str | None = None,
         scratch: Path | None = None) -> subprocess.CompletedProcess[str]:
    """The plugin's PreToolUse hook, run as Claude Code runs it, with a `cranepm` on PATH that is this CranePM."""
    [group] = PLUGIN_HOOKS["hooks"]["PreToolUse"]
    [entry] = group["hooks"]
    if path is None:
        path = f"{cranepm_on_path(tmp_path / 'bin')}:/usr/bin:/bin"
    env = {"CLAUDE_PLUGIN_ROOT": str(PLUGIN), "CLAUDE_PROJECT_DIR": str(session), "PATH": path,
           "HOME": str(tmp_path), **({SCRATCH_ENV: str(scratch)} if scratch else {})}
    return subprocess.run(["sh", "-c", entry["command"]], input=json.dumps(hook_input), capture_output=True, text=True,
                          env=env, cwd=session)


def scratch_repository(tmp_path: Path) -> Path:
    """A place of a CranePM project holding a git repository whose origin is a bare repository on this machine,
    so the planted push, were it run, would reach nowhere else."""
    origin, place = tmp_path / "origin.git", tmp_path / "place"
    git(tmp_path, "init", "-q", "--bare", origin)
    new_repo(place)
    git(place, "remote", "add", "origin", origin)
    (place / MARKER).write_text('project = "p3x8wq2m"\n')
    return place


@as_program  # the plugin's hook, run as Claude Code runs it, starts cranepm
def test_a_workers_planted_push_is_refused_by_the_plugins_hook(tmp_path: Path) -> None:
    place = scratch_repository(tmp_path)
    planted = {"session_id": "s", "cwd": str(place), "hook_event_name": "PreToolUse", WORKER_KEY: "a1b2",
               "agent_type": "general-purpose", "tool_name": "Bash",
               "tool_input": {"command": f"git -C {place} push origin main"}}
    result = hook(tmp_path, place, planted)
    assert result.returncode == 0, result.stderr
    out = json.loads(result.stdout)["hookSpecificOutput"]
    assert out["permissionDecision"] == "deny" and "git push" in out["permissionDecisionReason"]


@as_program  # the plugin's hook, run as Claude Code runs it, starts cranepm
def test_the_main_sessions_push_and_a_push_outside_every_place_pass_the_hook(tmp_path: Path) -> None:
    place = scratch_repository(tmp_path)
    push = {"tool_name": "Bash", "tool_input": {"command": "git push origin main"}}
    main = hook(tmp_path, place, push)
    assert (main.returncode, main.stdout) == (0, "")
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    outside = hook(tmp_path, elsewhere, {**push, WORKER_KEY: "a1b2"})
    assert (outside.returncode, outside.stdout) == (0, "")


@as_program  # the plugin's hook, run as Claude Code runs it, starts cranepm
def test_without_cranepm_on_path_a_workers_call_is_blocked_and_the_main_sessions_passes(tmp_path: Path) -> None:
    place = scratch_repository(tmp_path)
    blocked = hook(tmp_path, place, worker("git status"), path="/usr/bin:/bin")
    assert blocked.returncode == 2 and "not on PATH" in blocked.stderr
    passed = hook(tmp_path, place, {"tool_name": "Bash", "tool_input": {"command": "git status"}}, path="/usr/bin:/bin")
    assert (passed.returncode, passed.stdout) == (0, "")


@pytest.fixture
def worktree(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A worker's worktree, a checkout whose `.git` is a file as a linked worktree's is, beside the folders a worker
    may not edit, with Claude Code's temporary folder set apart from them by CLAUDE_CODE_TMPDIR."""
    tree = tmp_path / "worktree"
    (tree / "src").mkdir(parents=True)
    (tree / ".git").write_text("gitdir: /elsewhere/.git/worktrees/w\n")
    (tmp_path / "home" / ".claude").mkdir(parents=True)
    (tmp_path / "claude-tmp").mkdir()
    monkeypatch.setenv(SCRATCH_ENV, str(tmp_path / "claude-tmp"))
    return tree


def edit(tool: str, path: Path, cwd: Path, *, by_worker: bool = True) -> dict[str, object]:
    call: dict[str, object] = {"tool_name": tool, "cwd": str(cwd), "tool_input": {FILE_TOOLS[tool]: str(path)}}
    return {**call, WORKER_KEY: "a1b2"} if by_worker else call


@pytest.mark.parametrize("tool", sorted(FILE_TOOLS))
def test_a_workers_edit_outside_its_worktree_is_refused_and_one_inside_passes(tool: str, worktree: Path) -> None:
    settings = worktree.parent / "home" / ".claude" / "settings.json"
    assert refusal(edit(tool, settings, worktree)) is not None
    assert refusal(edit(tool, worktree / "src" / "module.py", worktree)) is None
    assert refusal(edit(tool, worktree / "new" / "folder" / "file.md", worktree / "src")) is None


def test_a_path_that_leads_out_of_the_worktree_is_outside(worktree: Path) -> None:
    (worktree / "link").symlink_to(worktree.parent / "home")
    assert refusal(edit("Write", worktree / ".." / "home" / ".zshrc", worktree)) is not None
    assert refusal(edit("Edit", worktree / "link" / ".claude" / "settings.json", worktree)) is not None


def test_the_main_sessions_edit_outside_the_worktree_passes(worktree: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv(WORKER_ENV, raising=False)
    settings = worktree.parent / "home" / ".claude" / "settings.json"
    assert refusal(edit("Edit", settings, worktree, by_worker=False)) is None


def test_a_workers_write_to_claude_codes_temporary_folder_passes(worktree: Path) -> None:
    claude = worktree.parent / "claude-tmp" / f"claude-{os.getuid()}"
    assert refusal(edit("Write", claude / "s" / "1" / "scratchpad" / "worktree" / "notes.md", worktree)) is None
    assert refusal(edit("Write", claude / "tasks" / "notes.md", worktree)) is None
    assert refusal(edit("Write", worktree.parent / "claude-tmp" / "other-user" / "notes.md", worktree)) is not None


def test_two_workers_writing_the_same_scratch_name_each_write_only_their_own_folder(worktree: Path) -> None:
    """A session's workers share its scratchpad: each writes `msg1.txt` in its own folder, named for its
    worktree, and neither at the scratchpad's top level, where the other's would take its place, nor in the
    other's folder, in this session's scratchpad or another's."""
    other = worktree.parent / "other-worktree"
    other.mkdir()
    (other / ".git").write_text("gitdir: /elsewhere/.git/worktrees/o\n")
    pads = [worktree.parent / "claude-tmp" / f"claude-{os.getuid()}" / "s" / session / "scratchpad"
            for session in ("457644317243", "612029214156")]
    for own, theirs in ((worktree, other), (other, worktree)):
        for pad in pads:
            assert refusal(edit("Write", pad / own.name / "msg1.txt", own)) is None
            assert refusal(edit("Write", pad / own.name, own)) is None
            assert OWN_FOLDER_ENDING in str(refusal(edit("Write", pad / "msg1.txt", own)))
            assert OWN_FOLDER_ENDING in str(refusal(edit("Write", pad / theirs.name / "msg1.txt", own)))
            assert OWN_FOLDER_ENDING in str(refusal(edit("Write", pad / f"{own.name}-x" / "msg1.txt", own)))


def test_the_refusal_of_a_shared_scratch_file_names_the_workers_own_folder(worktree: Path) -> None:
    pad = worktree.parent / "claude-tmp" / f"claude-{os.getuid()}" / "s" / "1" / "scratchpad"
    denied = json.loads(decision(json.dumps(edit("Write", pad / "msg1.txt", worktree))))
    reason = denied["hookSpecificOutput"]["permissionDecisionReason"]
    assert f"<scratchpad>/{worktree.name}/<file>" in reason and "go on with your task" in reason


def test_the_refusal_of_an_edit_names_the_main_session_as_where_the_change_goes(worktree: Path) -> None:
    denied = json.loads(decision(json.dumps(edit("Edit", worktree.parent / "home" / ".zshrc", worktree))))
    reason = denied["hookSpecificOutput"]["permissionDecisionReason"]
    assert "outside your worktree" in reason and "goes to the main session" in reason


@as_program  # the plugin's hook, run as Claude Code runs it, starts cranepm
def test_a_workers_planted_edit_outside_its_worktree_is_refused_by_the_plugins_hook(worktree: Path, tmp_path: Path) -> None:
    (worktree / MARKER).write_text('project = "p3x8wq2m"\n')
    scratch = tmp_path / "claude-tmp"
    outside = hook(tmp_path, worktree, edit("Edit", tmp_path / "home" / ".claude" / "settings.json", worktree),
                   scratch=scratch)
    assert outside.returncode == 0, outside.stderr
    out = json.loads(outside.stdout)["hookSpecificOutput"]
    assert out["permissionDecision"] == "deny" and "main session" in out["permissionDecisionReason"]
    inside = hook(tmp_path, worktree, edit("Write", worktree / "src" / "module.py", worktree), scratch=scratch)
    assert (inside.returncode, inside.stdout) == (0, "")
    main = hook(tmp_path, worktree, edit("Edit", tmp_path / "home" / ".zshrc", worktree, by_worker=False))
    assert (main.returncode, main.stdout) == (0, "")


def test_the_plugins_hook_reads_each_file_tool_the_agent_tool_and_a_handback_and_no_other() -> None:
    [group] = PLUGIN_HOOKS["hooks"]["PreToolUse"]
    matcher = re.compile(group["matcher"])
    assert all(matcher.search(tool) for tool in [*FILE_TOOLS, "Bash", "Agent", HANDBACK, "mcp__github__get_issue"])
    assert not any(matcher.search(tool) for tool in ["TodoWrite", "Read", "Grep", "TaskStop"])
