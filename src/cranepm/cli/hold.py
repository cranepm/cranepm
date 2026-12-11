"""The hold on a worker's shell writes: on macOS, each shell command of a worker runs under Seatbelt, with its writes,
and those of every process it starts, held to the folders `writable` names, so a program that writes from inside a
command line, which the guard (cranepm/cli/guard.py) reads only as text, fails before it changes anything outside
them, as a file the system will not open.

The hold reaches the command without changing it. Claude Code runs each shell command it spawns through its shell
prefix, the program the setting CLAUDE_CODE_SHELL_PREFIX names, which the plugin ships as hooks/shell-prefix.sh:
Bash tool calls, hooks, the status line and MCP servers' starts. The prefix gets the whole command line Claude Code
built, and nothing in it or in its environment says which session the call is from; the guard's PreToolUse hook
does know, from its input's `agent_id`. So the guard sets a mark for each worker's shell command it lets pass
(`mark`): a file in HOLDS, under CranePM's state folder, in the folder that mirrors the command's working folder
there (`waiting_in`) and named by its working folder and text, and the prefix, finding a mark in the folder that
mirrors its own working folder, runs `cranepm shell-prefix`, which holds the command whose working folder and text
match one (`shell_prefix`) and takes the mark away. A call Claude Code's auto mode refuses after the guard marked it
has its mark taken away by the plugin's PermissionDenied hook (`unmark`, one mark for one refusal, so an identical
call that passed keeps its own); a mark a call refused otherwise left behind, by a permission rule or another hook,
which no hook reports, waits in its own folder alone, so the prefix, testing only its own folder, starts no cranepm
for a command in any other. A command in a folder no mark waits for runs as given, by the user's shell; a hook, the
status line and an MCP server's start, which Claude Code marks as its own (AI_AGENT ending in HARNESS), run as given
by /bin/sh, as Claude Code runs them without a prefix.

Marks are kept by folder, not by session, and a subagent working in no worktree of its own marks the folder of the
session the human works in, so the session's own commands are told apart by a sign of their own: for each shell
command of the session's, the plugin's PreToolUse hook (hooks/guard.sh, where the hold is on and Seatbelt is here)
makes a pass, the hook's input as given, in PASSES under the state folder, whatever marks wait at that moment, since
a subagent's mark may come in the instant between the session's hook and its command. Where a mark waits for its
folder, the prefix runs the session's command its pass names as given and takes every pass of that command away
(`held`); where a mark names the command too, the prefix cannot tell whose call it is, so the command is held and
the mark and the passes taken, and an identical call beside it, finding neither, is held as well. A pass is kept
from every held command, as a mark is, so no worker's command makes one; the hook removes each pass older than an
hour, as a command whose folder no mark waited for, or one refused otherwise than by auto mode, keeps its pass until then.

The folders are

- the worktree, the worker's own place, the nearest folder at or above the working folder that holds `.git`;
- the git folder the worktree shares (`git_folder`), where its commits, refs, index and notes are written, less
  its `hooks` and `config` (GIT_KEPT), which run code and set behavior for every session of the repository, and,
  for a linked worktree, less the main checkout's own state there and the main branch's loose ref and reflog
  (`main_checkout_state`), so no process of a worker's moves main or the branch the main checkout is on, whatever
  its command's text, while its own index, HEAD and reflog, in its worktree's own git folder below, and its branch's
  ref still write;
- Claude Code's own temporary folder (`scratch`), open to its file tools too, less the sessions' scratchpads
  (SCRATCHPADS) but for the worker's own folder in each (`own_scratch`), and the file in which Claude Code's own
  command line saves the working folder it ends in (CWD_FILE);
- the system's temporary folder for this user (`temporary`), where the checks' tests make their scratch
  repositories and data homes, and which holds nothing the user keeps;
- CranePM's state folder (`state`), which holds the lock that runs `make full` one at a time, less HOLDS and
  PASSES, so a held command cannot take away the mark of another or leave a pass of its own;
- the devices (DEVICES): the terminal, /dev/null and open files' descriptors.

A session's subagents share its scratchpad, so a worker's scratch files are kept apart from every other session's
by name: in a scratchpad a worker writes only its own folder, named for its worktree (`own_scratch`), which no
other worker can write, and a file it would write at the scratchpad's top level, or in another's folder, is refused
to its file tools by the guard and fails in its shell commands here, so no commit takes another session's message.

A held command's shell makes its own temporary files, a heredoc's and zsh's `=(...)`, where its environment says
(SHELL_TEMPORARY): zsh under TMPPREFIX, by default /tmp/zsh, outside these folders, and other shells and programs
under TMPDIR. The held shell gets both pointed into the worker's own folder in `temporary` (`own_temporary`), in
the folder the profile opens, read from the same TMPDIR, so the shell and the profile agree by construction, a
commit whose message a heredoc gives is made, and what a worker's programs write to TMPDIR is its own.

The text Claude Code runs is not always the text the guard read: it puts a backslash before some globs' characters
(GLOB_ESCAPE), so a mark is named by the text as both leave it. Where the line Claude Code built cannot be read for
the worker's command in it (WRAPPED), or its command matches none of the marks waiting for its working folder, it is
held all the same, but for the session's command a pass names and `cranepm` alone (`alone`), which the guard lets
pass unmarked: only a worker's mark
makes the prefix look, so a worker's command the guard read otherwise never runs unheld. The hold is on only for a session
whose Claude Code settings name the plugin's prefix (`hold_on`), as each place turns it on in its own settings;
elsewhere the guard sets no mark and refuses nothing it would not refuse without the hold. A process within
another sandbox already, in which Seatbelt cannot apply this one, runs the command within the sandbox it is in, and
where the system has no Seatbelt the guard sets no mark. A mark whose working folder no longer exists is cleared,
as is each folder of HOLDS a taken or cleared mark has emptied.
"""

import hashlib
import json
import os
import re
import secrets
import shlex
import subprocess
import sys
import tempfile
from pathlib import Path, PurePosixPath
from typing import NoReturn

from cranepm import TECHNICAL_NAME
from cranepm.cli.report import MAIN_BRANCHES

PREFIX_ENV = "CLAUDE_CODE_SHELL_PREFIX"  # Claude Code's setting naming the program it runs every command line through
PREFIX = ("hooks", "shell-prefix.sh")  # the plugin's shell prefix: its folder and its name
SCRATCH_ENV = "CLAUDE_CODE_TMPDIR"  # Claude Code's setting for the folder its own temporary folder is made in
# The sessions' scratchpads in Claude Code's temporary folder, as Claude Code 2.1.337 lays them out: `s/<n>/scratchpad`,
# one for a session and the subagents it starts; a regular expression both Python and Seatbelt read.
SCRATCHPADS = r"s/[^/]+/scratchpad"
OWN_TEMPORARY = "cranepm-"  # the start of the name of a worker's own folder in the system's temporary folder
# What a regular expression reads other than as itself, each read as itself in a bracket, which needs no backslash, so
# a pattern reads the same to Python and to Seatbelt's quoted string; a backslash, a caret and an opening bracket,
# which a bracket would read otherwise too, are escaped.
REGEX_SPECIAL = frozenset(".$*+?(){}|")
REGEX_ESCAPED = frozenset("\\^[")
SANDBOX = "/usr/bin/sandbox-exec"  # macOS's Seatbelt, which holds a process's writes, and its children's
GIT_KEPT = ("hooks", "config")  # in the git folder a worktree shares, what runs code or sets behavior for every session
# In the git folder a linked worktree shares, the main checkout's own state, which a worktree keeps in its own git
# folder below it: what the main checkout's commit, reset, merge or rebase writes, and the main branch's loose ref and
# reflog, each with the lock file git writes it through, so a write fails before it changes anything.
MAIN_CHECKOUT_STATE = ("HEAD", "index", "ORIG_HEAD", "MERGE_HEAD", "rebase-merge", "rebase-apply", "logs/HEAD")
LOCK = ".lock"  # the end of the name of the file git writes a ref or an index through, then renames into place
DEVICES = "/dev"  # the terminal, /dev/null and open files' descriptors, which hold nothing the user keeps
HOLDS = "holds"  # the folder of the guard's marks, in CranePM's state folder
PASSES = "passes"  # the folder of the session's passes, in CranePM's state folder, which hooks/guard.sh writes
HARNESS = "_harness"  # the end of AI_AGENT in a command Claude Code runs as its own: a hook, the status line, an MCP server
PLAIN_SHELL = "/bin/sh"  # the shell Claude Code runs a hook with, when no prefix is set
ENV = "/usr/bin/env"  # runs a program with variables set in its environment
# Where a shell makes its own temporary files: zsh's prefix for them (zsh's default /tmp/zsh, outside the hold's
# folders) and the folder other shells and programs use, each given its path under `temporary`: the prefix's files
# start `zsh` there, and TMPDIR is that folder.
ZSH_TEMPORARY = "TMPPREFIX"
SHELL_TEMPORARY = {ZSH_TEMPORARY: "zsh", "TMPDIR": ""}
# Claude Code's command line for a Bash tool call ends by running the call's command, quoted, with `eval`, then
# saving the working folder it ends in to a file of its own (CWD_FILE), as Claude Code 2.1.339 builds it.
WRAPPED = re.compile(r"\beval ((?:'[^']*'|\"(?:[^\"\\]|\\.)*\"|\\.|[^\s'\"\\])+)(?: < /dev/null)? && pwd -P >\| (\S+)$")
CWD_FILE = re.compile(r"pwd -P >\| (\S+)$")
# Claude Code 2.1.339 rewrites some calls' commands before it quotes them into the line: it puts a backslash before a
# glob's `*`, `?` or `[` in an unquoted word, `--include=*.py` run as `--include=\*.py`, by a rule of its own that
# runs others as given, so a command is keyed with each backslash before one of them taken out, as both readings
# give it (`_key`).
GLOB_ESCAPE = re.compile(r"\\(?=[*?\[])")
SHELL_SYNTAX = frozenset(";&|<>(){}\n")  # outside quotes: a separator, a redirection, a group or a second command
# The commands a worker or a lead runs unheld, each one its instructions (method/agents) name, which write only the
# data home and the store its settings name (`run` the lead's claim beside the store, `load` the store `brief`
# rebuilds too), or read them, `reviews` with the main branches of the project's repositories, the list a task's
# done-when can name, or, `record-check`, a check's note on HEAD in the git folder of the repository it
# runs in, which the hold opens to a worker's own commands: never a command that writes a folder, a repository's
# files or another data home (init, onboard, example, governance, fmt, register, baseline, export, dashboard).
WORKER_COMMANDS = frozenset({"add", "edit", "status", "brief", "find", "diff", "health", "what-if", "report",
                             "reviews", "check-found", "run", "new-id", "record-check", "load", "-h", "--help",
                             "--version"})
OTHER_HOME = frozenset({"--db", "--data-home"})  # the options that point a command at another store or data home


def temporary() -> Path:
    """The system's temporary folder for this user: TMPDIR, else the system's default, with its links followed."""
    return Path(os.path.realpath(os.environ.get("TMPDIR") or tempfile.gettempdir()))


def state() -> Path:
    """CranePM's state folder on this machine, `$XDG_STATE_HOME/cranepm`, else `~/.local/state/cranepm`, which
    holds the lock that runs `make full` one at a time (tests/machine_lock.py) and the guard's marks (HOLDS)."""
    return Path(os.path.realpath(os.environ.get("XDG_STATE_HOME") or Path.home() / ".local" / "state")) / TECHNICAL_NAME


def holds() -> Path:
    """The folder of the guard's marks."""
    return state() / HOLDS


def passes() -> Path:
    """The folder of the passes the plugin's PreToolUse hook makes for the session's own shell commands."""
    return state() / PASSES


def worktree(cwd: str) -> Path:
    """The worktree a call is made in: the nearest folder at or above `cwd` that holds `.git`, else `cwd`."""
    start = Path(os.path.realpath(cwd))
    return next((folder for folder in (start, *start.parents) if (folder / ".git").exists()), start)


def scratch() -> Path:
    """Claude Code's own temporary folder, which holds a session's scratchpad: `claude-<uid>` under
    CLAUDE_CODE_TMPDIR, else under /tmp on macOS and the system's temporary folder elsewhere."""
    base = os.environ.get(SCRATCH_ENV) or ("/tmp" if sys.platform == "darwin" else tempfile.gettempdir())
    return Path(os.path.realpath(base)) / (f"claude-{os.getuid()}" if hasattr(os, "getuid") else "claude")


def own_scratch(cwd: str) -> str:
    """The name of a worker's own folder in a scratchpad: the name of the worktree it works in, `cwd`'s, which
    no other worker's is."""
    return worktree(cwd).name


def _regex(text: str) -> str:
    """`text` as a regular expression that matches it alone."""
    return "".join(f"[{char}]" if char in REGEX_SPECIAL else "\\" + char if char in REGEX_ESCAPED else char
                   for char in text)


def _scratchpad_patterns(cwd: str) -> tuple[str, str]:
    """The regular expressions of a path in a session's scratchpad, and of one in the worker's own folder there,
    for a worker working in `cwd`: whole paths, Claude Code's temporary folder's own written first."""
    start = f"^{_regex(str(scratch()))}/{SCRATCHPADS}/"
    return start, f"{start}{_regex(own_scratch(cwd))}(/|$)"


def scratch_open(path: Path, cwd: str) -> bool:
    """Whether a worker working in `cwd` may write the path `path`, with its links followed, as Claude Code's
    temporary folder holds it: anywhere in it but a session's scratchpad, and in a scratchpad its own folder."""
    if not path.is_relative_to(scratch()):
        return False
    shared, own = _scratchpad_patterns(cwd)
    return re.match(shared, str(path)) is None or re.match(own, str(path)) is not None


def own_temporary(cwd: str) -> Path:
    """A worker's own folder in the system's temporary folder, named for its worktree, which its held shell's
    temporary files go in."""
    return temporary() / f"{OWN_TEMPORARY}{own_scratch(cwd)}"


def git_folder(tree: Path) -> Path | None:
    """The git folder the worktree `tree` shares: its `.git` folder, or, for a linked worktree, whose `.git` is a
    file naming its own git folder, the folder that one's `commondir` names."""
    dot = tree / ".git"
    if dot.is_dir():
        return Path(os.path.realpath(dot))
    try:
        own = Path(dot.read_text().removeprefix("gitdir:").strip())
    except OSError:
        return None
    own = own if own.is_absolute() else tree / own
    try:
        common = Path((own / "commondir").read_text().strip())
    except OSError:
        return Path(os.path.realpath(own))
    return Path(os.path.realpath(common if common.is_absolute() else own / common))


def main_checkout_state(tree: Path, shared: Path | None) -> list[Path]:
    """The main checkout's own state and the main branch's loose ref and reflog (MAIN_CHECKOUT_STATE, MAIN_BRANCHES) in
    `shared`, the git folder the worktree `tree` shares, each with its lock file; none where `tree` is the main
    checkout itself, whose `.git` is that folder, so its own commits still write."""
    if shared is None or (tree / ".git").is_dir():
        return []
    names = [*MAIN_CHECKOUT_STATE,
             *(f"{folder}refs/heads/{branch}" for folder in ("", "logs/") for branch in MAIN_BRANCHES)]
    return [shared / f"{name}{end}" for name in names for end in ("", LOCK)]


def writable(cwd: str) -> tuple[list[Path], list[Path]]:
    """The folders a worker's shell command working in `cwd` may write, and the paths inside them it may not."""
    tree = worktree(cwd)
    shared = git_folder(tree)
    folders = [tree, *([shared] if shared else []), scratch(), temporary(), state(), Path(DEVICES)]
    return folders, [*([shared / name for name in GIT_KEPT] if shared else []), *main_checkout_state(tree, shared),
                     holds(), passes()]


def _quoted(path: Path | str) -> str:
    """`path` as a string of Seatbelt's profile language."""
    return '"' + str(path).replace("\\", "\\\\").replace('"', '\\"') + '"'


def profile(cwd: str, cwd_file: str | None = None) -> str:
    """The Seatbelt profile that holds a process's writes to `writable`'s folders, and the file `cwd_file`, less
    the sessions' scratchpads but for the worker's own folder in each (`scratch_open`), and allows all else as
    before."""
    folders, kept = writable(cwd)
    files = [Path(os.path.realpath(cwd_file))] if cwd_file else []
    opened = " ".join([*(f"(subpath {_quoted(f)})" for f in folders), *(f"(literal {_quoted(f)})" for f in files)])
    shared, own = _scratchpad_patterns(cwd)
    return ("(version 1)(allow default)"
            f"(deny file-write* (require-not (require-any {opened})))"
            f"(deny file-write* {' '.join(f'(subpath {_quoted(k)})' for k in kept)})"
            f"(deny file-write* (require-all (regex {_quoted(shared)}) (require-not (regex {_quoted(own)}))))")


def _key(cwd: str, command: str) -> str:
    """The name a mark of the command `command`, working in `cwd`, begins with: the same for the text the guard
    reads and the text Claude Code runs, its globs' backslashes taken out (GLOB_ESCAPE)."""
    text = GLOB_ESCAPE.sub("", command)
    return hashlib.sha256(f"{os.path.realpath(cwd)}\n{text}".encode()).hexdigest()[:32]


def can_hold() -> bool:
    """Whether this system holds a process's writes: macOS's Seatbelt is here."""
    return os.access(SANDBOX, os.X_OK)


def hold_on() -> bool:
    """Whether the hold is on for this session: Claude Code's shell prefix, as its settings' `env` gives it to each
    hook, is the plugin's `hooks/shell-prefix.sh`, set in the place's own settings, so a place turns it on alone."""
    path = PurePosixPath(os.environ.get(PREFIX_ENV, "").strip())
    return path.is_absolute() and path.parts[-2:] == PREFIX


def waiting_in(cwd: str) -> Path:
    """The folder of the marks waiting for a command working in `cwd`: its real path, mirrored under HOLDS, where
    the shell prefix finds them from its own working folder alone."""
    return holds() / os.path.realpath(cwd).lstrip(os.sep)


def marks() -> list[Path]:
    """Every mark waiting, for any folder: the files under HOLDS, whose folders mirror the folders they wait for."""
    return sorted(path for path in holds().rglob("*") if path.is_file())


def mark(command: str, cwd: str) -> Path:
    """Leave the mark that has the shell prefix hold the worker's shell command `command`, working in `cwd`."""
    path = waiting_in(cwd) / f"{_key(cwd, command)}.{secrets.token_hex(4)}"
    text = json.dumps({"cwd": os.path.realpath(cwd), "command": command}) + "\n"
    for _ in range(2):  # a taken mark's emptied folder may be cleared between making it and writing here
        path.parent.mkdir(parents=True, exist_ok=True)
        try:
            path.write_text(text)
            return path
        except FileNotFoundError:
            continue
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    return path


def _take(path: Path) -> None:
    """Take the mark `path` away, with each folder of HOLDS above it that it has emptied."""
    path.unlink(missing_ok=True)
    top = holds()
    for folder in path.parents:
        if folder == top or not folder.is_relative_to(top):
            break
        try:
            folder.rmdir()
        except OSError:  # not empty: another mark waits in it or below it
            break


def _marks(cwd: str) -> list[Path]:
    """The marks waiting for a command working in `cwd`; a mark whose working folder no longer
    exists is cleared."""
    real, own, found = os.path.realpath(cwd), waiting_in(cwd), []
    for path in marks():
        try:
            folder = json.loads(path.read_text())["cwd"]
        except (OSError, ValueError, KeyError, TypeError):
            continue
        if not os.path.isdir(folder):
            _take(path)
        elif folder == real and path.parent == own:
            found.append(path)
    return found


def _of_command(waiting: list[Path], cwd: str, command: str) -> list[Path]:
    """The marks among `waiting` of the shell command `command`, working in `cwd`."""
    return [path for path in waiting if path.name.startswith(_key(cwd, command) + ".")]


def _passes(cwd: str, command: str) -> list[Path]:
    """The passes of the session's shell command `command`, working in `cwd`: each file in PASSES holding a hook's
    input whose working folder and command name it, read as a mark's are (`_key`)."""
    key, found = _key(cwd, command), []
    try:
        paths = sorted(passes().iterdir())
    except OSError:
        return []
    for path in paths:
        try:
            given = json.loads(path.read_text())
            text, folder = given["tool_input"]["command"], given["cwd"]
        except (OSError, ValueError, KeyError, TypeError):
            continue
        if isinstance(text, str) and isinstance(folder, str) and _key(folder, text) == key:
            found.append(path)
    return found


def unmark(command: str, cwd: str) -> None:
    """Take away one pass, else one mark, waiting for the shell command `command`, working in `cwd`, which Claude
    Code refused after the guard's hook passed or marked it: one, since an identical call made beside it, which
    passed, waits on its own. A pass first, since the refusal does not say whose call it was: a mark left waiting is
    taken by the next identical command, held, where a pass left behind would let a worker's identical call beside
    it run as given."""
    passed = _passes(cwd, command)
    if passed:
        passed[0].unlink(missing_ok=True)
        return
    own = _of_command(_marks(cwd), cwd, command) if holds().is_dir() else []
    if own:
        _take(own[0])


def alone(text: str) -> bool:
    """Whether the shell command `text` runs the installed `cranepm` alone, as one of a worker's commands
    (WORKER_COMMANDS) on the data home and store its settings name (no OTHER_HOME option): its first word the
    bare name, with no second command, redirection, group or substitution outside quoted text, and at most `2>&1`
    at its end."""
    text = re.sub(r"\s2>&1\s*$", "", text.strip())
    if not _one_simple_command(text):
        return False
    words = shlex.split(text)
    return (words[:1] == [TECHNICAL_NAME] and words[1:2] != [] and words[1] in WORKER_COMMANDS
            and not any(w.split("=")[0] in OTHER_HOME for w in words))


def _one_simple_command(text: str) -> bool:
    """Whether the shell runs `text` as one simple command: nothing outside quotes but its words."""
    quote, escaped = "", False
    for at, char in enumerate(text):
        if escaped:
            escaped = False
        elif quote == "'":
            quote = "" if char == "'" else quote
        elif char == "\\":
            escaped = True
        elif char == "`" or text.startswith("$(", at):
            return False
        elif char == '"':
            quote = "" if quote else '"'
        elif char == "'" and not quote:
            quote = "'"
        elif not quote and char in SHELL_SYNTAX:
            return False
    return not quote and not escaped


def the_shell() -> str:
    """The user's shell, which Claude Code runs a Bash tool call with, else /bin/sh."""
    shell = os.environ.get("SHELL", "")
    return shell if os.path.isabs(shell) and os.access(shell, os.X_OK) else PLAIN_SHELL


def held(line: str, cwd: str) -> list[str]:
    """The program and arguments that run Claude Code's command line `line`, working in `cwd`: under Seatbelt, held
    by `profile`, with the shell's own temporary files in `temporary` (`shell_temporary`), whenever a mark waits for
    `cwd`, but for the session's command a pass names and `cranepm` alone: the worker's command the guard marked,
    which takes its mark away, a command a mark and a pass both name, which takes them away, and a line that cannot
    be read or whose command matches no mark, which may be a worker's the guard read otherwise; else as given. Every
    pass of a command read is taken away. A harness command runs as given, by /bin/sh."""
    if os.environ.get("AI_AGENT", "").endswith(HARNESS):
        return [PLAIN_SHELL, "-c", line]
    shell = [the_shell(), "-c", line]
    waiting = _marks(cwd) if holds().is_dir() else []
    if not waiting:
        return shell
    wrapped = WRAPPED.search(line)
    if wrapped is not None:
        try:
            command = shlex.split(wrapped.group(1))[0]
        except (ValueError, IndexError):
            command = None
        if command is not None:
            own, passed = _of_command(waiting, cwd, command), _passes(cwd, command)
            for path in passed:  # before the mark, so a call that finds the mark gone finds the passes gone too
                path.unlink(missing_ok=True)
            if own:
                _take(own[0])
            elif passed or alone(command):
                return shell
    found = CWD_FILE.search(line)
    rules = profile(cwd, found.group(1) if found else None)
    if not applies(rules):
        return shell  # within another sandbox already, which holds the command
    return [SANDBOX, "-p", rules, ENV, *shell_temporary(cwd), *shell]


def shell_temporary(cwd: str) -> list[str]:
    """The settings that have a held shell working in `cwd` make its own temporary files in the worker's own folder
    in `temporary`, made here if it is not yet, as `ENV` takes them."""
    folder = own_temporary(cwd)
    folder.mkdir(parents=True, exist_ok=True)
    return [f"{name}={folder / tail}" for name, tail in SHELL_TEMPORARY.items()]


def applies(rules: str) -> bool:
    """Whether Seatbelt can apply the profile `rules` to a command started here: not within another sandbox,
    which may apply no profile but its own."""
    return subprocess.run([SANDBOX, "-p", rules, "/usr/bin/true"], capture_output=True).returncode == 0


def shell_prefix(line: str) -> NoReturn:
    """Run Claude Code's command line `line` as `held` says, in place of this process."""
    program = held(line, os.getcwd())
    sys.stdout.flush()
    os.execv(program[0], program)
