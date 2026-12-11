"""The guard on worker sessions: a worker's action that reaches beyond this machine or that git cannot restore, its
landing of a branch on main, and its file edit outside its own worktree, are refused before they run, so what must
never happen without the human, and what is the main session's alone, is enforced by the tool, not asked.

A worker is a session doing a task's work for the session the human works in: a subagent, which Claude Code
names in each hook's input (`agent_id`, WORKER_KEY), or a session started with the environment variable
WORKER_ENV set. The session the human works in is refused one call alone, and only where the place turns dispatch on
(`dispatch_on`): a launch of the plugin's worker that its place's run does not allow, below, since whoever runs the
workers, a lead or that session itself, starts them only in a run a stop or a halt reaches. Elsewhere it is refused
nothing here; its own instructions say what it asks first.

`refusal` says why a tool call is refused, or None. A shell command is read as the shell reads it, word by
word, each simple command apart (`commands`), the commands given to `sh -c` and `eval` included, past the
wrappers that run another command (`env`, `nohup`, `conda run` and the like). A comment runs from a `#` that starts
a word to its line's end, and the lines after it are read; a `#` inside a word, a quote or a parameter's braces is
no comment. A substitution, `$(` or a backtick, is read as commands of its own, in double quotes too (`_scan`). A
heredoc's body is data to the program it is given to, so it is not read as commands (`_without_bodies`), unless a
command of the call may run what it reads (`_reads_commands`): a word of it names a shell, `eval` or `source`
(COMMAND_READERS), or it is `.` or named by a variable; or unless the body's delimiter is unquoted and it holds a
substitution, which the shell runs. A `<<` in quotes, an arithmetic or a comment is no heredoc, and where the
guard cannot place one for sure, the whole call is read as written: a backtick, an arithmetic in `$[`, a
parameter's braces holding quotes, a `case`, a group closed before its heredoc's line ends, a delimiter more than
a word, an unquoted body's line ending in a backslash, or a terminator line missing. One simple command is refused
when it

- pushes or sends from git (`git push`, `git send-email`), or loses what git cannot restore: `reset --hard`,
  `clean -f`, `branch -D`, `stash drop` and `clear`, `reflog expire` and `delete`, `gc --prune`,
  `worktree remove --force`, `filter-branch`;
- changes something on GitHub: any `gh` command but those that only read (GH_READS);
- publishes a package (PUBLISHERS) or sends a request that writes (`curl` with data, a form, an upload or a
  method other than GET and HEAD; `wget` posting);
- reaches another machine: `ssh`, `scp`, `sftp`, and `rsync` to or from a remote;
- removes a conda environment;
- runs a script, by its path or through an interpreter, whose name begins with push or publish
  (NAMED_OUTWARD) or whose first argument is push, publish or release (OUTWARD), as a project's own push and
  release tools are named; a module an interpreter runs (`python -m`) is read as the command it is;
- lands a branch on a place's main branch, `cranepm merge` (cranepm/cli/merge.py COMMAND), `python -m cranepm`
  and its modules included: only the main session writes main, so landing is its alone (LANDING);
- moves the main branch from git, which a worktree can since it shares its repository's branches (`_moves_main`):
  `branch` forcing, renaming, copying onto or deleting a branch of MAIN_BRANCHES (cranepm/cli/report.py), the
  names a place's main branch takes; `update-ref` of its ref, or with `--stdin`, whose refs the guard cannot
  read; `fetch`, `pull` or `push .` whose refspec writes it; `checkout -B`, `switch -C` and `worktree add -B`
  onto it. Each reason ends with MAIN_ENDING. The same commands on any other branch, the worker's own among
  them, pass;
- writes the main branch from the place's main checkout (`_in_main_checkout`): a git command of
  MAIN_CHECKOUT_WRITES, which write the branch a checkout is on, or `update-ref` of HEAD, which does too, run in the checkout whose git folder is the one
  the worker's worktree shares while its HEAD names a branch of MAIN_BRANCHES. The folder a git command runs in is
  read as the shell would reach it, from the call's working folder (the hook input's `cwd`) through each `cd` before
  it and its `-C` and `--git-dir`, with file reads alone. Its reason ends with MAIN_ENDING too. The
  hold (cranepm/cli/hold.py) keeps the main checkout's files, its index, HEAD and main's loose ref from a worker's shell
  whatever its text names, the folder a variable holds among them, but it is on only where Seatbelt is and a place
  sets the prefix, so the guard refuses what the text shows. The same commands in the worker's own worktree, and the
  main checkout's reads, pass;
- runs `cranepm` other than alone (cranepm/cli/hold.py `alone`), where the hold is on for the session (`hold_on`):
  with a second command, a redirection, a substitution or a variable
  set before it, with a command outside WORKER_COMMANDS, or pointed at another store or data home, since
  `cranepm` alone is the one command of a worker's whose writes are not held (cranepm/cli/hold.py).

A tool of an MCP server changes the remote service it serves unless its name begins with a verb that only
reads (MCP_READS), so any other is refused.

A file tool (FILE_TOOLS) that edits or writes a file outside the worker's worktree is refused, so a worker
changes the user's settings, dotfiles and other repositories only through the session the human works in. The
worktree is the nearest folder at or above the call's working folder (the hook input's `cwd`) that holds `.git`,
and a path is read with its links followed, so `..` and a link that leads out are outside. One folder outside is
open to a worker: Claude Code's own temporary folder, `claude-<uid>` under CLAUDE_CODE_TMPDIR or the system's
(`scratch`), which holds the sessions' scratchpads and nothing the user keeps; in a scratchpad, which a session
shares with the subagents it starts, only the worker's own folder, named for its worktree, is open to it
(cranepm/cli/hold.py `scratch_open`), so no other session's file takes the place of its own. No cache folder is
opened: a worker's checks write their caches through the commands they run, which this rule does not read.

A run (cranepm/cli/runs.py), claimed by a lead or by the session the human works in, holds the subagents working in
a place of its project, a lead and the workers and their helpers, to what its state allows (`winding_down`). While it runs, every call above applies. Once it
is stopped, a subagent's call is refused but for its wind-down: a `cranepm` command, and until the run's grace ends,
`git` adding, committing and reading, with a `cat` printing its commit message's heredoc, so a worker commits what
it has and returns its report; past the grace, or once the run is halted, only a `cranepm` command passes, so a
worker returns its report and does nothing more; its report itself, its HANDBACK call, always passes; `cranepm run end` and `run start` pass only once a stopped run's
grace has ended, so no subagent lifts a halt, which the maintainer ends from his own session. A run file the guard cannot read refuses the call, since it cannot tell
what the run allows. Every
subagent's Agent call is refused once the run is stopped or halted (`launching`). A launch of a worker,
WORKER_AGENT, a subagent's, or the session's own where dispatch is on, is refused while no live run claims the place's
project, since a worker starts only in a run, so a stop or a halt reaches it, while the run is stopped or halted, and
while the run's last refused launches in a row hold REFUSALS_THAT_STOP decisions the maintainer has not ruled on; a
launch that passes is recorded in the run (`record_launch`), its task the prompt's first word (`launched_task`). The
session's own launch is refused, too, while the run's workers still running number the agents' capacity, the
`capacity` of the agents resource in user.toml, or more, and when the guard cannot read that capacity; the count and
the record are made under one hold of the run's lock (cranepm/cli/runs.py `launch`), and a worker comes off the count
when it hands in its final report (`record_report`), or when its launch is refused, by `cranepm run record-refusal`; a
worker stopped before its report stays on the count until `cranepm run end` ends the run.

Every other tool call passes, and where the hold is on, a worker's shell command that passes, a stopped run's
wind-down among them, but `cranepm` alone, is marked (`_mark_held`), so Claude Code's shell prefix runs it with its writes held to its worktree (cranepm/cli/hold.py,
which holds what is open to it and why). The mark changes nothing in the call. The session's own shell commands are
never marked; the plugin's hook makes each a pass instead, without starting cranepm (hooks/guard.sh), so the prefix
runs it as given in a folder a subagent's mark waits for. Where Claude Code's auto mode then refuses the call,
`cranepm run record-refusal`, run by the plugin's PermissionDenied hook, takes its pass or its mark away
(`unmark_refused`).

`cranepm check-action` reads a PreToolUse hook's input on standard input and prints, for a refused call,
the hook's decision that denies it with the reason (`decision`); for any other call it prints nothing. The
plugin's PreToolUse hook (method/hooks/hooks.json) runs it in a place of a CranePM project. Only there, with HOOK_ENV
set (`by_hook`), does a launch that passes go into the run, a worker's report take it off the run's count and a shell
command get its mark, since only there does Claude Code run the call next; a check fed by hand, to see whether a call
would be refused, answers as the hook would, a launch beyond the capacity included, and changes nothing, so no halt
holds a task that never started, no worker still running comes off the count and no mark waits for a command that never
runs.
"""

import json
import os
import re
import shlex
import tomllib
from collections.abc import Iterator
from pathlib import Path, PurePosixPath
from typing import Any

from datetime import datetime, timezone

from cranepm import TECHNICAL_NAME
from cranepm.cli import runs
from cranepm.cli.datahome import data_home, default_db
from cranepm.cli.inputs import InputError, agents_capacity
from cranepm.cli.hold import (SCRATCHPADS, WORKER_COMMANDS, alone, can_hold, git_folder, hold_on, mark, own_scratch,
                              scratch, scratch_open, unmark, worktree)
from cranepm.cli.merge import COMMAND as MERGE
from cranepm.cli.nodes import read_records
from cranepm.cli.places import nearest_marker
from cranepm.cli.report import MAIN_BRANCHES
from cranepm.export.terms import AGENTS_ROLE

WORKER_KEY = "agent_id"  # the hook input's field that names the subagent a tool call is made in
WORKER_ENV = "CRANEPM_WORKER"  # set in a session started to do a task's work, so its calls are a worker's
DISPATCH_ENV, DISPATCH_ON = "CRANEPM_DISPATCH", "on"  # the setting, and its value, that turns dispatch on for a place
HOOK_ENV = "CLAUDE_PLUGIN_ROOT"  # set by Claude Code for a plugin's hook, not a session's shell
SEPARATORS = frozenset({";", "&&", "||", "|", "&", "(", ")", "|&", ";;", "\n", "{", "}", "`", "$("})
WRAPPERS = frozenset({"env", "command", "builtin", "exec", "nohup", "time", "nice", "sudo", "xargs", "caffeinate"})
SHELLS = frozenset({"sh", "bash", "zsh", "dash", "ksh"})
COMMAND_READERS = SHELLS | {"csh", "tcsh", "fish", "eval", "source"}  # the commands that run the text they read, a
# heredoc's among it
WORD_ENDS = frozenset(" \t\n;&|()<>")  # outside quotes, what ends a shell word
ARITHMETIC = ("))", "a)")  # the contexts of the guard's heredoc scan inside an arithmetic, `$((` or `((`, and its
# parentheses
INTERPRETERS = frozenset({"python", "python3", "node", "ruby", "perl", *SHELLS})
SCRIPT_SUFFIXES = frozenset({".py", ".sh", ".js", ".mjs", ".rb", ".pl"})
OUTWARD = ("push", "publish", "release")  # a script's first argument that sends its work out
NAMED_OUTWARD = ("push", "publish")  # the start of a script's name that says it sends its work out
GIT_OPTIONS_WITH_VALUE = frozenset({"-C", "-c", "--git-dir", "--work-tree", "--namespace", "--config-env",
                                    "--exec-path", "--super-prefix"})
GH_READS = frozenset({"view", "list", "status", "diff", "checks", "watch", "search", "browse", "help", "--help",
                      "-h", "--version", "version"})
PUBLISHERS = {"twine": "upload", "npm": "publish", "pnpm": "publish", "yarn": "publish", "uv": "publish",
              "hatch": "publish", "flit": "publish", "poetry": "publish", "cargo": "publish", "gem": "push",
              "anaconda": "upload", "docker": "push", "podman": "push", "helm": "push"}
CURL_WRITES = frozenset({"-d", "--data", "--data-raw", "--data-binary", "--data-urlencode", "-F", "--form",
                         "--form-string", "-T", "--upload-file", "--json"})
MCP_READS = ("get", "list", "read", "search", "find", "query", "describe", "fetch", "view", "dump", "test",
             "guide", "whoami", "usage", "profiles", "export")
REMOTE = re.compile(r"^(?:[\w.-]+@)?[\w.-]+:|^rsync://|::")
FILE_TOOLS = {"Edit": "file_path", "Write": "file_path", "NotebookEdit": "notebook_path"}  # tool: its path's field
LANDING = f"{TECHNICAL_NAME} {MERGE} lands a branch on main"  # the reason a worker's landing is refused
MAIN_ENDING = ", the place's main branch"  # the ending of the reason a worker's move of main is refused
# The git commands that write the branch the checkout they run in is on, refused to a worker in the main checkout
MAIN_CHECKOUT_WRITES = frozenset({"commit", "merge", "pull", "reset", "rebase", "cherry-pick", "revert", "am"})
CHANGES_FOLDER = frozenset({"cd", "pushd"})  # the shell's commands that change the folder the next command runs in
OWN_FOLDER_ENDING = ", where no other session writes"  # the ending of the reason a worker's write outside its own
# folder in a scratchpad is refused
WORKER_AGENT = f"{TECHNICAL_NAME}:worker"  # the plugin's worker subagent, as the Agent tool's subagent_type names it
HANDBACK = "SubagentHandback"  # the tool a subagent hands its final report back with
RUN_REASON = "the run "  # the start of the reason a call is refused for its run's state
WIND_DOWN_GIT = frozenset({"add", "commit", "status", "diff", "log", "show", "rev-parse"})  # the git a stopping run's
# subagent runs in its grace, to commit what it has
CLAIM_ACTIONS = frozenset({"end", "start"})  # the `cranepm run` actions that end or take a run's claim
CLOSED = frozenset({"done", "cancelled"})  # the statuses of a decision the maintainer has ruled on


def dispatch_on() -> bool:
    """Whether dispatch is on for this session: DISPATCH_ENV is DISPATCH_ON in the environment Claude Code gives each
    hook, set in the `env` of the place's own local settings, so a place turns it on alone, as it does the hold
    (cranepm/cli/hold.py `hold_on`). Where it is on, the session's own launch of a worker is held to its run."""
    return os.environ.get(DISPATCH_ENV, "").strip() == DISPATCH_ON


def by_hook() -> bool:
    """Whether Claude Code runs this check as the plugin's hook, before the call it checks: HOOK_ENV is set, as
    Claude Code sets it for a plugin's hook. A check fed by hand, from a session's shell or a terminal, answers
    as the hook would but records no launch and marks no command, since no call follows it."""
    return bool(os.environ.get(HOOK_ENV))


def is_worker(hook_input: dict[str, Any]) -> bool:
    """Whether the tool call comes from a worker session: a subagent's, or a session started as a worker."""
    return bool(hook_input.get(WORKER_KEY)) or bool(os.environ.get(WORKER_ENV))


def commands(text: str) -> Iterator[list[str]]:
    """Each simple command of a shell command line, as its words, the commands of `sh -c` and `eval` included, and
    a heredoc's body only where it may be run (`_without_bodies`)."""
    read = _without_bodies(text)
    if read != text and any(_reads_commands(words) for words in _simple(read)):
        read = text
    for words in _simple(read):
        yield from _unwrapped(words)


def _simple(text: str) -> Iterator[list[str]]:
    """The words of each simple command of `text`, as written, before any wrapper is read past, those of each
    substitution in double quotes after them."""
    text, quoted, _ = _scan(text)
    lexer = shlex.shlex(text.replace("$(", " $( ").replace("\n", " ; "), posix=True, punctuation_chars=";&|(){}`")
    lexer.whitespace_split = True
    lexer.commenters = ""  # the scan took the comments out, each to its line's end
    try:
        words = list(lexer)
    except ValueError:  # an unclosed quote: read the words as whitespace parts them
        words = text.split()
    current: list[str] = []
    for word in [*words, ";"]:
        if word in SEPARATORS or set(word) <= set(";&|(){}`"):
            if current:
                yield current
            current = []
        else:
            current.append(word)
    for substitution in quoted:
        yield from _simple(substitution)


def _scan(text: str, at: int = 0, closes: bool = False) -> tuple[str, list[str], int]:
    """`text` read from `at` as the shell reads it, to its end or, where `closes`, to the `)` that closes the
    substitution it starts in: what it reads with each comment taken out, from a `#` that starts a word to its line's
    end; the text of each substitution in double quotes, `$(` or a backtick, which the lexer reads as part of one
    word; and where the scan ends. A `#` in a parameter's braces starts no comment, and a `case` reads each `)` of
    its patterns as no close."""
    kept: list[str] = []
    quoted: list[str] = []
    start, depth, cases, braces, in_quotes = at, 0, 0, 0, False
    while at < len(text):
        char = text[at]
        if char == "\\":
            at += 2
        elif in_quotes:
            if text.startswith("$(", at):
                end = _scan(text, at + 2, closes=True)[2]
                quoted.append(text[at + 2:end])
                at = end + 1
            elif char == "`":
                end = at + 1
                while end < len(text) and text[end] != "`":
                    end += 2 if text[end] == "\\" else 1
                quoted.append(re.sub(r"\\([\\`$\"])", r"\1", text[at + 1:end]))
                at = end + 1
            else:
                in_quotes = char != '"'
                at += 1
        elif char == '"':
            in_quotes = True
            at += 1
        elif char == "'" or text.startswith("$'", at):
            at += 1 if char == "'" else 2
            while at < len(text) and text[at] != "'":
                at += 2 if char == "$" and text[at] == "\\" else 1  # only an ANSI-C string escapes its quote
            at += 1
        elif text.startswith("${", at):
            braces, at = braces + 1, at + 2
        elif char == "}" and braces:
            braces, at = braces - 1, at + 1
        elif char == "#" and not braces and _starts_word(text, at):
            kept.append(text[start:at])
            end = text.find("\n", at)
            at = start = len(text) if end < 0 else end
        elif _starts_word(text, at) and re.match(r"case\s+\S+\s+in(?![^\s;&|()<>])", text[at:]):
            cases, at = cases + 1, at + 4
        elif _starts_word(text, at) and re.match(r"esac(?![^\s;&|()<>])", text[at:]):
            cases, at = max(cases - 1, 0), at + 4
        elif char == "(":
            depth, at = depth + 1, at + 1
        elif char == ")" and depth:
            depth, at = depth - 1, at + 1
        elif char == ")" and closes and not cases:
            break
        else:
            at += 1
    kept.append(text[start:at])
    return "".join(kept), quoted, min(at, len(text))


def _starts_word(text: str, at: int) -> bool:
    """Whether the character at `at` starts a word, outside quotes: the first of `text`, or one after a WORD_ENDS."""
    return at == 0 or text[at - 1] in WORD_ENDS


class _Unsure(Exception):
    """A heredoc the guard cannot place for sure, so the whole call is read as written."""


def _without_bodies(text: str) -> str:
    """`text` with each heredoc's body that its program reads as data taken out, its terminator line with it; a body
    whose delimiter is unquoted and that holds a substitution, `$(` or a backtick, which the shell runs, is kept.
    Where the guard cannot place a heredoc for sure (`_Unsure`), `text` as written."""
    try:
        return _bodies_taken_out(text)
    except _Unsure:
        return text


def _bodies_taken_out(text: str) -> str:
    """The scan `_without_bodies` makes, as the shell reads `text`: quotes, comments, substitutions, arithmetic and
    groups, a heredoc's operator read only outside quotes and arithmetic, its body from the line after it.

    `stack` holds the contexts open: '"' a double-quoted string, ")" a substitution or a group, and "))" an
    arithmetic, whose own parentheses push "a)" (ARITHMETIC). `pending` holds the heredocs whose bodies start at the
    next line, opened at `depth`, the stack's length then."""
    kept: list[str] = []
    start = at = depth = 0
    stack: list[str] = []
    pending: list[tuple[str, bool, bool]] = []  # each heredoc's delimiter, whether its tabs go, whether it is quoted
    while at < len(text):
        char, top = text[at], stack[-1] if stack else ""
        if char == "\n" and pending and (len(stack) != depth or top == '"' or top in ARITHMETIC):
            raise _Unsure  # the line ends inside a string, an arithmetic or a group opened after the operator
        if char == "\\":
            at += 2
        elif top == '"':
            if char == "`":
                raise _Unsure
            at = _expansion(text, at, stack) if char == "$" else at + 1
            if char == '"':
                stack.pop()
        elif char == "'":
            close = text.find("'", at + 1)
            if close < 0 or (pending and "\n" in text[at:close]):
                raise _Unsure
            at = close + 1
        elif char == '"':
            stack.append('"')
            at += 1
        elif char == "`":
            raise _Unsure
        elif char == "$":
            at = _expansion(text, at, stack)
        elif top in ARITHMETIC:
            closes = top == "))" and text.startswith("))", at)
            if char == ")" and top == "))" and not closes:
                raise _Unsure  # one parenthesis closing an arithmetic: the shell may read it as groups
            if char == ")":
                stack.pop()
            elif char == "(":
                stack.append("a)")
            at += 2 if closes else 1
        elif text.startswith("((", at):
            stack.append("))")
            at += 2
        elif char == "(":
            stack.append(")")
            at += 1
        elif char == ")":
            if top != ")" or (pending and len(stack) <= depth):
                raise _Unsure  # a group closed before the line its heredoc's body starts on
            stack.pop()
            at += 1
        elif char == "#" and _starts_word(text, at):
            end = text.find("\n", at)
            at = len(text) if end < 0 else end
        elif text.startswith("case", at) and _starts_word(text, at) and text[at + 4:at + 5] in WORD_ENDS:
            raise _Unsure  # a case pattern's `)` closes no group
        elif text.startswith("<<<", at):
            at += 3
        elif text.startswith("<<", at):
            if pending and len(stack) != depth:
                raise _Unsure
            at, heredoc = _delimiter(text, at + 2)
            pending.append(heredoc)
            depth = len(stack)
        elif char == "\n" and pending:
            kept.append(text[start:at + 1])
            at = start = _past_bodies(text, at + 1, pending, kept)
            pending = []
        else:
            at += 1
    if pending or stack:
        raise _Unsure
    return "".join(kept) + text[start:]


def _expansion(text: str, at: int, stack: list[str]) -> int:
    """Where the scan goes on past the `$` at `at`: into an arithmetic or a substitution, pushed on `stack`, past
    an ANSI-C quoted string or a parameter's braces, or past the `$` alone."""
    if text.startswith("$((", at):
        stack.append("))")
        return at + 3
    if text.startswith("$(", at):
        stack.append(")")
        return at + 2
    if text.startswith("$'", at) and stack[-1:] != ['"']:
        at += 2
        while at < len(text) and text[at] != "'":
            at += 2 if text[at] == "\\" else 1
        if at >= len(text):
            raise _Unsure
        return at + 1
    if text.startswith("${", at):
        close = text.find("}", at)
        if close < 0 or any(c in text[at + 2:close] for c in "'\"`\\\n{("):
            raise _Unsure  # braces holding a quote, a substitution or more braces, whose end the scan cannot be sure of
        return close + 1
    if text.startswith("$[", at):
        raise _Unsure  # the old form of an arithmetic, whose `<<` is a shift
    return at + 1


def _delimiter(text: str, at: int) -> tuple[int, tuple[str, bool, bool]]:
    """Where the scan goes on past the heredoc operator whose `<<` ends at `at`, and the heredoc: its delimiter, with
    its quotes taken away, whether its tabs go (`<<-`) and whether its delimiter is quoted, so its body is not
    expanded. A delimiter that is not one word of plain characters and quotes is one the scan cannot be sure of."""
    tabs = text.startswith("-", at)
    at += tabs
    while text[at:at + 1] in (" ", "\t"):
        at += 1
    word, quoted = "", False
    while at < len(text) and text[at] not in WORD_ENDS:
        char = text[at]
        if char in "'\"":
            close = text.find(char, at + 1)
            if close < 0 or any(c in text[at + 1:close] for c in "\\$`\n"):
                raise _Unsure
            word, quoted, at = word + text[at + 1:close], True, close + 1
        elif char == "\\" and text[at + 1:at + 2] not in ("", "\n"):
            word, quoted, at = word + text[at + 1], True, at + 2
        elif char in "\\$`":
            raise _Unsure
        else:
            word, at = word + char, at + 1
    if not word:
        raise _Unsure
    return at, (word, tabs, quoted)


def _past_bodies(text: str, at: int, pending: list[tuple[str, bool, bool]], kept: list[str]) -> int:
    """Where the scan goes on past the bodies of the `pending` heredocs, which start at `at`, each ending at its
    terminator line; a body that may be run, its delimiter unquoted and a substitution in it, is added to `kept`."""
    for delimiter, tabs, quoted in pending:
        begins = at
        while True:
            if at >= len(text):
                raise _Unsure  # no terminator line
            end = text.find("\n", at)
            end = len(text) if end < 0 else end
            line, at = text[at:end], min(end + 1, len(text))
            if not quoted and line.endswith("\\"):
                raise _Unsure  # an unquoted body joins the next line to this one before it looks for its terminator
            if (line.lstrip("\t") if tabs else line) == delimiter:
                break
        if not quoted and ("$(" in text[begins:at] or "`" in text[begins:at]):
            kept.append(text[begins:at])
    return at


def _reads_commands(words: list[str]) -> bool:
    """Whether the simple command `words` may run the text it reads as commands: a word of it names a shell, `eval` or
    `source` (COMMAND_READERS), wherever a wrapper's options put it; its first word is `.`; or the command it runs
    is named by a variable, which may hold a shell."""
    named = _past_wrappers(words)
    return (any(PurePosixPath(w).name in COMMAND_READERS for w in words) or words[0] == "."
            or "$" in words[0] or bool(named) and "$" in named[0])


def _past_wrappers(words: list[str]) -> list[str]:
    """The words of the command `words` runs, past variable assignments and the wrappers that run another command."""
    while words:
        name = PurePosixPath(words[0]).name
        if "=" in words[0] and not words[0].startswith("-"):
            words = words[1:]
        elif name in WRAPPERS:
            words = [w for w in words[1:] if not w.startswith("-")] if name in ("env", "nice", "sudo", "xargs") else words[1:]
            words = [w for w in words if "=" not in w] if name == "env" else words
        elif name == "timeout":
            words = [w for w in words[1:] if not w.startswith("-")][1:]
        elif name == "conda" and words[1:2] == ["run"]:
            rest = words[2:]
            while rest and rest[0].startswith("-"):
                rest = rest[2:] if rest[0] in ("-n", "--name", "-p", "--prefix") else rest[1:]
            words = rest
        else:
            break
    return words


def _unwrapped(words: list[str]) -> Iterator[list[str]]:
    """The command `words` runs, past variable assignments and wrappers; a shell's `-c` text and `eval`'s
    words are read as commands of their own."""
    words = _past_wrappers(words)
    name = PurePosixPath(words[0]).name if words else ""
    if name in SHELLS and any(_runs_text(w) for w in words[1:]):
        at = next(i for i, w in enumerate(words) if i and _runs_text(w))
        for text in words[at + 1:at + 2]:
            yield from commands(text)
    elif name == "eval":
        yield from commands(" ".join(words[1:]))
    elif words:
        yield words


def _runs_text(word: str) -> bool:
    """Whether a shell's option `word` runs the next word as a command line: `-c`, or short options joined with it."""
    return word.startswith("-") and not word.startswith("--") and "c" in word[1:]


def _git(args: list[str]) -> str | None:
    rest = list(args)
    while rest and rest[0].startswith("-"):
        option = rest.pop(0)
        if option in GIT_OPTIONS_WITH_VALUE and rest:
            rest.pop(0)
    if not rest:
        return None
    sub, flags = rest[0], rest[1:]
    short = "".join(f[1:] for f in flags if f.startswith("-") and not f.startswith("--"))
    moved = _moves_main(sub, flags, short)
    if moved is not None:
        return f"git {sub} moves {moved}{MAIN_ENDING}"
    if sub == "push":
        return "git push sends commits to another machine"
    if sub == "send-email":
        return "git send-email sends mail"
    if sub == "reset" and "--hard" in flags:
        return "git reset --hard loses uncommitted work, which git cannot restore"
    if sub == "clean" and ("f" in short or "--force" in flags):
        return "git clean -f deletes untracked files, which git cannot restore"
    if sub == "branch" and ("D" in short or ("--delete" in flags and "--force" in flags)):
        return "git branch -D deletes a branch whose commits may be nowhere else"
    if sub == "stash" and flags[:1] in (["drop"], ["clear"]):
        return f"git stash {flags[0]} discards stashed work"
    if sub == "reflog" and flags[:1] in (["expire"], ["delete"]):
        return f"git reflog {flags[0]} removes the record that restores lost commits"
    if sub == "gc" and any(f.startswith("--prune") for f in flags):
        return "git gc --prune removes unreachable commits for good"
    if sub == "worktree" and flags[:1] == ["remove"] and ("f" in short or "--force" in flags):
        return "git worktree remove --force deletes a worktree's uncommitted work"
    if sub in ("filter-branch", "filter-repo"):
        return f"git {sub} rewrites history"
    return None


def _main_of(refs: list[str]) -> str | None:
    """The first main branch the refs `refs` name, as `main`, `refs/heads/main` or a refspec's `+main`, or None."""
    names = (ref.removeprefix("+").removeprefix("refs/heads/") for ref in refs)
    return next((name for name in names if name in MAIN_BRANCHES), None)


def _updated_ref(flags: list[str]) -> list[str]:
    """The ref `git update-ref` with `flags` writes, past its options and `-m`'s message, as a list of it or none."""
    rest = list(flags)
    while rest and rest[0].startswith("-"):
        rest = rest[2:] if rest[0] == "-m" else rest[1:]  # -m takes the reflog's message
    return rest[:1]


def _moves_main(sub: str, flags: list[str], short: str) -> str | None:
    """The main branch the git subcommand `sub` with `flags` moves, renames, copies onto or deletes, or may, or None."""
    positional = [f for f in flags if not f.startswith("-")]
    if sub == "branch":
        if "m" in short.lower() or "--move" in flags or "d" in short.lower() or "--delete" in flags:
            targets = positional  # a rename or delete moves main whether it is the old name or the new
        elif "c" in short.lower() or "--copy" in flags:
            targets = positional[-1:]  # a copy writes only its last name
        elif "f" in short or "--force" in flags:
            targets = positional[:1]  # a forced branch resets only its first name, onto the start point after it
        else:
            targets = []
        return _main_of(targets)
    if sub == "update-ref":
        if "--stdin" in flags:  # the refs it writes come on its input, which the guard cannot read
            return "the refs it reads on its input, which may name main"
        return _main_of([ref for ref in _updated_ref(flags) if ref.startswith("refs/heads/")])
    if sub in ("fetch", "pull") or (sub == "push" and positional[:1] == ["."]):
        # past the repository, each refspec `<src>:<dst>` writes its destination
        return _main_of([spec.rsplit(":", 1)[1] for spec in positional[1:] if ":" in spec])
    if sub == "worktree" and flags[:1] == ["add"]:
        sub, flags = "checkout", flags[1:]  # `worktree add -B` resets the branch named after it, as checkout's does
    if sub in ("checkout", "switch"):
        create = "B" if sub == "checkout" else "C"  # the option that resets the branch named after it
        at = next((i for i, f in enumerate(flags) if (f.startswith("-") and not f.startswith("--") and create in f)
                   or f == "--force-create"), None)
        return None if at is None else _main_of(flags[at + 1:at + 2])
    return None


def _path(folder: str, given: str) -> str:
    """The folder `given` names, read from `folder` as the shell and git read it, with `~` and the variables of this
    process's environment expanded."""
    return os.path.normpath(os.path.join(folder, os.path.expandvars(os.path.expanduser(given))))


def _moved_to(words: list[str], folder: str) -> str:
    """The folder the next command runs in after the simple command `words`, run in `folder`: the folder a `cd` or
    `pushd` names, the home folder for one with no folder, and `folder` after any other command."""
    if PurePosixPath(words[0]).name not in CHANGES_FOLDER:
        return folder
    named = [w for w in words[1:] if not w.startswith("-") or w == "-"][:1]
    if named == ["-"]:
        return folder  # the folder before the last cd, which the guard does not follow
    return _path(folder, named[0] if named else "~")


def _in_main_checkout(words: list[str], folder: str, shared: Path | None) -> str | None:
    """Why the simple command `words`, run in `folder`, writes the main branch from the place's main checkout: a git
    command of MAIN_CHECKOUT_WRITES whose git folder, as its `-C` and `--git-dir` reach it, is `shared`, the one the
    worker's worktree shares, whose HEAD names a branch of MAIN_BRANCHES; or None."""
    if shared is None or PurePosixPath(words[0]).name != "git":
        return None
    rest, named = list(words[1:]), None
    while rest and rest[0].startswith("-"):
        option = rest.pop(0)
        key, _, value = option.partition("=")
        if key in GIT_OPTIONS_WITH_VALUE and not value and rest:
            value = rest.pop(0)
        if key == "-C":
            folder = _path(folder, value)
        elif key == "--git-dir":
            named = _path(folder, value)
    if not rest or not (rest[0] in MAIN_CHECKOUT_WRITES or (rest[0] == "update-ref" and "--no-deref" not in rest
                                                            and _updated_ref(rest[1:]) == ["HEAD"])):
        return None  # `update-ref HEAD` writes the branch HEAD names, as the commands of MAIN_CHECKOUT_WRITES do
    if named is None:  # a linked worktree's `.git` is a file naming its own git folder: only the main checkout's is
        named = str(worktree(folder) / ".git")  # the one its worktrees share
    if Path(os.path.realpath(named)) != shared:
        return None
    try:
        head = (shared / "HEAD").read_text().strip()
    except OSError:
        return None
    branch = head.removeprefix("ref: refs/heads/")
    if branch == head or branch not in MAIN_BRANCHES:
        return None
    return f"git {rest[0]} in the place's main checkout, {shared.parent}, writes {branch}{MAIN_ENDING}"


def _gh(args: list[str]) -> str | None:
    positional = [a for a in args if not a.startswith("-")]
    if not positional or positional[0] in GH_READS:
        return None
    if positional[0] == "auth" and positional[1:2] == ["status"]:
        return None
    if positional[0] == "api":
        method = next((args[i + 1] for i, a in enumerate(args[:-1]) if a in ("-X", "--method")), "GET")
        fields = any(a in ("-f", "-F", "--field", "--raw-field", "--input") or a.startswith(("-f", "-F")) for a in args)
        return None if method.upper() == "GET" and not fields else "gh api with a method or fields writes to GitHub"
    if len(positional) > 1 and positional[1] in GH_READS:
        return None
    return f"gh {' '.join(positional[:2])} changes something on GitHub"


def _command(words: list[str]) -> str | None:
    """Why the simple command `words` is refused to a worker, or None."""
    name, args = PurePosixPath(words[0]).name, words[1:]
    if name.split(".")[0] == TECHNICAL_NAME and next((a for a in args if not a.startswith("-")), None) == MERGE:
        return LANDING
    if name == "git":
        return _git(args)
    if name == "gh":
        return _gh(args)
    if name in PUBLISHERS and PUBLISHERS[name] in args:
        return f"{name} {PUBLISHERS[name]} publishes outside this machine"
    if name == "curl":
        method = next((args[i + 1] for i, a in enumerate(args[:-1]) if a in ("-X", "--request")), "GET")
        if method.upper() not in ("GET", "HEAD") or any(a in CURL_WRITES or a.startswith(("--data", "-d")) for a in args):
            return "curl sends a request that writes to another machine"
    if name == "wget" and any(a.startswith(("--post-data", "--post-file", "--method", "--body")) for a in args):
        return "wget sends a request that writes to another machine"
    if name in ("ssh", "scp", "sftp"):
        return f"{name} reaches another machine"
    if name == "rsync" and any(REMOTE.search(a) for a in args if not a.startswith("-")):
        return "rsync copies to or from another machine"
    if name in ("conda", "mamba") and ((args[:2] == ["env", "remove"]) or (args[:1] == ["remove"] and "--all" in args)):
        return "removing a conda environment cannot be undone from git"
    module = _module(words)
    if module is not None:
        return _command(module)
    script, script_args = _script(words)
    if script is not None:
        stem = PurePosixPath(script).stem.lower()
        first = next((a for a in script_args if not a.startswith("-")), "")
        if stem.startswith(NAMED_OUTWARD):
            return f"{PurePosixPath(script).name} is named as a push or a publish"
        if first in OUTWARD:
            return f"{PurePosixPath(script).name} {first} is a {first}"
    return None


def _module(words: list[str]) -> list[str] | None:
    """The command an interpreter runs as a module, `python -m twine upload` read as `twine upload`, or None."""
    if not _interpreter(words[0]) or "-m" not in words[1:-1]:
        return None
    at = words.index("-m")
    return words[at + 1:]


def _interpreter(word: str) -> bool:
    name = PurePosixPath(word).name
    return name in INTERPRETERS or re.fullmatch(r"(python|node|ruby|perl)[\d.]*", name) is not None


def _script(words: list[str]) -> tuple[str | None, list[str]]:
    """The script a command runs, by its path or through an interpreter, and the script's arguments."""
    if _interpreter(words[0]):
        rest = words[1:]
        while rest and rest[0].startswith("-"):
            if rest[0] in ("-m", "-c", "-e"):
                return None, []
            rest = rest[1:]
        return (rest[0], rest[1:]) if rest else (None, [])
    if "/" in words[0] or PurePosixPath(words[0]).suffix in SCRIPT_SUFFIXES:
        return words[0], words[1:]
    return None, []


def _outside(path: str, cwd: str) -> str | None:
    """Why editing the file `path` is refused to a worker working in `cwd`, or None when it is in its worktree or
    in Claude Code's temporary folder, and in a scratchpad there in its own folder."""
    real = Path(os.path.realpath(os.path.join(cwd, path)))
    if real.is_relative_to(worktree(cwd)) or scratch_open(real, cwd):
        return None
    if real.is_relative_to(scratch()):
        return (f"{path} is outside your own folder in the scratchpad ({scratch()}/{SCRATCHPADS}), which other "
                f"sessions share: write it as <scratchpad>/{own_scratch(cwd)}/<file>, in your folder, named for your "
                f"worktree{OWN_FOLDER_ENDING}")
    return f"{path} is outside your worktree, {worktree(cwd)}"


def refusal(hook_input: dict[str, Any]) -> str | None:
    """Why this tool call is refused, or None: a worker's call as the module says, and, from the session the human
    works in, only a launch of the plugin's worker that its place's run does not allow. A subagent's final report,
    its HANDBACK call, is never refused, in a stopped or halted run too, since that is what the run asks of it."""
    tool = str(hook_input.get("tool_name", ""))
    given = hook_input.get("tool_input") or {}
    worker = is_worker(hook_input)
    if tool == HANDBACK or not worker and not (starts_worker(hook_input) and dispatch_on()):
        return None
    try:
        placed = place_run(hook_input)
    except (InputError, OSError) as error:
        return f"the guard cannot read the run of this place's project, so it cannot tell what the run allows: {error}"
    run = None if placed is None else placed[1]
    if tool == "Agent":
        return launching(given, placed is not None, run, worker)
    if run is not None and run.state != runs.RUNNING:
        reason = winding_down(tool, given, run, datetime.now(timezone.utc))
        if reason is not None:
            return reason
    if tool == "Bash":
        command = str(given.get("command", ""))
        folder = os.path.realpath(str(hook_input.get("cwd") or os.getcwd()))
        shared = git_folder(worktree(folder))
        for words in commands(command):
            reason = _in_main_checkout(words, folder, shared) or _command(words)
            if reason is not None:
                return reason
            folder = _moved_to(words, folder)
            if PurePosixPath(words[0]).name == TECHNICAL_NAME and hold_on() and not alone(command):
                return (f"{TECHNICAL_NAME} runs for a worker only alone, in a call of its own: the bare name and one of "
                        f"{', '.join(sorted(c for c in WORKER_COMMANDS if not c.startswith('-')))}, with no other "
                        "command, redirection, substitution, variable set before it or --db or --data-home, and text "
                        "holding a backtick or $( in single quotes, since it writes the data home and the store, "
                        "outside your worktree, where your other shell commands cannot write")
        return None
    if tool.startswith("mcp__"):
        action = tool.split("__")[-1]
        verb = re.split(r"[_\-]|(?<=[a-z])(?=[A-Z])", action)[0].lower()
        return None if verb in MCP_READS else f"{tool} may change the service it serves"
    if tool in FILE_TOOLS:
        return _outside(str(given.get(FILE_TOOLS[tool], "")), str(hook_input.get("cwd") or os.getcwd()))
    return None


def place_run(hook_input: dict[str, Any]) -> tuple[str, runs.Run | None] | None:
    """The project of the place the call is made in, with its live run or None; None outside every place."""
    found = nearest_marker(Path(os.path.realpath(str(hook_input.get("cwd") or os.getcwd()))))
    if found is None or found[1].project is None:
        return None
    project = found[1].project
    return project, runs.of_project(default_db().parent / runs.RUNS, project)


def launching(given: dict[str, Any], placed: bool, run: runs.Run | None, by_worker: bool = True) -> str | None:
    """Why an Agent call, given `given`, is refused for the run of the place it is made in, or None: a subagent's
    (`by_worker`) or the session's own launch of the plugin's worker."""
    if run is not None and run.state != runs.RUNNING:
        return (f"{RUN_REASON}is {run.state}: start no agent, and return your report" if by_worker else
                f"{RUN_REASON}is {run.state}: start no worker until `{TECHNICAL_NAME} run end` ends it and a new run "
                "is claimed")
    if given.get("subagent_type") != WORKER_AGENT or not placed:
        return None
    if run is None:
        return (f"{RUN_REASON}of this place's project is not claimed: a worker starts only in a run, which "
                f"`{TECHNICAL_NAME} run start` claims, so a stop or a halt reaches it")
    open_ = undecided(run.refusals_in_a_row())
    if len(open_) >= runs.REFUSALS_THAT_STOP:
        return (f"{RUN_REASON}has had {len(open_)} launches in a row refused by Claude Code's permission classifier, "
                f"held on the maintainer's decisions {', '.join(open_)}: start no worker until he rules on them")
    return None


def undecided(decisions: list[str]) -> list[str]:
    """The decision tasks of `decisions` the maintainer has not ruled on by closing or cancelling them; all of them
    when the data home cannot be read."""
    if not decisions:
        return []
    try:
        status = {r["id"]: r.get("status") for r in read_records(data_home(None))}
    except (InputError, OSError):
        return decisions
    return [d for d in decisions if status.get(d) not in CLOSED]


def winding_down(tool: str, given: dict[str, Any], run: runs.Run, now: datetime) -> str | None:
    """Why a subagent's call is refused in `run`, stopped or halted, at `now`, or None for a call of its wind-down."""
    in_grace = run.state == runs.STOPPING and now < run.grace_ends()
    claim_held = run.state == runs.HALTED or in_grace  # its claim is the maintainer's to end, or the grace's
    if tool == "Bash" and all(_winds_down(words, in_grace, claim_held)
                              for words in commands(str(given.get("command", "")))):
        return None
    if run.state == runs.HALTED:
        return (f"{RUN_REASON}is halted, as its work went wrong: stop now, leaving your edits uncommitted in your "
                f"worktree, and return your report, saying the run was halted where you stopped")
    if in_grace:
        return (f"{RUN_REASON}is stopping: commit what you have on your branch (git add, then git commit -m), and "
                f"return your report, `{TECHNICAL_NAME} report <id>`, saying where you stopped and why, before "
                f"{run.grace_ends().strftime(runs.STAMP)}")
    return (f"{RUN_REASON}was stopped and its grace has ended: return your report now, `{TECHNICAL_NAME} report <id>`, "
            f"saying where you stopped and why; what you have not committed stays in your worktree")


def _winds_down(words: list[str], in_grace: bool, claim_held: bool) -> bool:
    """Whether the simple command `words` is a wind-down's: a `cranepm` command or `cd`, and in the grace `git`
    adding, committing or reading, and `cat` printing its heredoc alone, as a commit message's `$(cat <<'EOF'`
    runs it. While `claim_held`, a halted run's or a stopping one's in its grace, a `cranepm run end` or
    `run start` is none, so no subagent lifts the run's hold before the maintainer or the grace ends it."""
    name = PurePosixPath(words[0]).name
    sub = next((w for w in words[1:] if not w.startswith("-")), None)
    if name.split(".")[0] == TECHNICAL_NAME:
        action = next((w for w in words[2:] if not w.startswith("-")), None)
        return not (claim_held and sub == "run" and action in CLAIM_ACTIONS)
    if name == "cd":
        return True
    message = name == "cat" and re.fullmatch(r"<<-?\s*[^\s<>]+", " ".join(words[1:])) is not None
    return in_grace and (message or name == "git" and sub in WIND_DOWN_GIT)


def record_launch(hook_input: dict[str, Any], record: bool = True) -> str | None:
    """Record a launch of the plugin's worker, a subagent's, or the session's own where dispatch is on, once it has
    passed the guard, in the run of the place it is made in; why it is refused, nothing recorded, when it is the
    session's own and the run's workers still running fill the agents' capacity (`at_capacity`), else None. Without
    `record`, for a check fed by hand (`by_hook`), it answers the same from the run as read, recording nothing."""
    if not starts_worker(hook_input) or not (is_worker(hook_input) or dispatch_on()):
        return None
    try:
        placed = place_run(hook_input)
    except (InputError, OSError):
        return None  # refusal read the same run and passed the call; a claim unreadable since records nothing
    if placed is None or placed[1] is None:
        return None
    cap = None
    if not is_worker(hook_input):
        try:
            cap = agents_capacity(tomllib.loads((data_home(None) / "user.toml").read_text()))
        except (InputError, OSError, tomllib.TOMLDecodeError) as error:
            return f"{RUN_REASON}starts a worker only within the agents' capacity, which the guard cannot read: {error}"
        if cap is None:
            return (f"{RUN_REASON}starts a worker only within the agents' capacity, and user.toml holds no "
                    f"{AGENTS_ROLE} resource")
    if not record:
        running = placed[1].running()
        return None if cap is None or running < cap else at_capacity(running, cap)
    try:
        runs.launch(default_db().parent / runs.RUNS, placed[0], launched_task(hook_input.get("tool_input") or {}), cap)
    except runs.AtCapacity as full:
        return at_capacity(full.running, cap or 0)
    except (InputError, OSError):
        return None  # the claim ended since refusal read it; nothing to record in
    return None


def at_capacity(running: int, cap: int) -> str:
    """Why a launch is refused while `running` of the run's workers still run, the capacity `cap` or more."""
    return (f"{RUN_REASON}has {running} {'worker' if running == 1 else 'workers'} still running, and the agents' "
            f"capacity, the most at once, is {cap} (capacity of the {AGENTS_ROLE} resource in user.toml): start the "
            "next worker once one of them returns")


def starts_worker(hook_input: dict[str, Any]) -> bool:
    """Whether the tool call launches the plugin's worker, WORKER_AGENT."""
    return hook_input.get("tool_name") == "Agent" and (hook_input.get("tool_input") or {}).get("subagent_type") == WORKER_AGENT


def launched_task(given: dict[str, Any]) -> str:
    """The task a launch of the worker, given `given`, starts: its prompt's first word, the task's id, since the session
    that starts a worker may add context after it."""
    return next(iter(str(given.get("prompt", "")).split()), "")


def record_report(hook_input: dict[str, Any]) -> None:
    """Take the plugin's worker that hands in its final report, a HANDBACK call naming it (WORKER_KEY) and its type,
    off the count of its run's workers still running (cranepm/cli/runs.py `worker_ended`), once however often it
    reports, whatever the run's state; nothing for another subagent's report, outside a run, or where the run cannot
    be read, since the report is never refused. The report is the end that counts: Claude Code's SubagentStop input
    lists the stopping worker itself among the session's background tasks still running, and a worker stopped before
    its report has not finished its task, so it stays on the count until the run ends."""
    if (hook_input.get("tool_name") != HANDBACK or hook_input.get("agent_type") != WORKER_AGENT
            or not hook_input.get(WORKER_KEY)):
        return
    try:
        placed = place_run(hook_input)
        if placed is not None and placed[1] is not None:
            runs.worker_ended(default_db().parent / runs.RUNS, placed[0], str(hook_input[WORKER_KEY]))
    except (InputError, OSError):
        return  # no run to change, or none readable; the report passes all the same


def decision(text: str) -> str:
    """What `cranepm check-action` prints for the hook input `text`: a PreToolUse decision denying a refused call,
    else nothing. It records a launch, a worker's final report (`record_report`) and marks a shell command only as the
    plugin's hook (`by_hook`). Input that is not one JSON object is refused when it may come from a worker, since the
    guard cannot read what the call would do."""
    try:
        hook_input = json.loads(text)
    except json.JSONDecodeError:
        hook_input = None
    hooked = by_hook()
    if isinstance(hook_input, dict) and hooked:
        record_report(hook_input)
    if isinstance(hook_input, dict):
        reason = refusal(hook_input)
        if reason is None:
            reason = record_launch(hook_input, record=hooked)
    else:
        reason = ("the guard cannot read the hook's input, so it cannot tell what the call would do"
                  if WORKER_KEY in text or os.environ.get(WORKER_ENV) else None)
    if reason is None:
        if isinstance(hook_input, dict) and hooked:
            _mark_held(hook_input)
        return ""
    if reason.startswith(RUN_REASON):
        why = f"Refused: {reason}."
    elif reason == LANDING:
        why = (f"Refused to a worker session: {reason}. Landing a branch is the main session's, the only session "
               "that writes main: stop, and report your branch as ready to land.")
    elif reason.endswith(MAIN_ENDING):
        why = (f"Refused to a worker session: {reason}. Moving main is the main session's, the only session that "
               "writes main: stop, and report your branch as ready to land, with what you would have run and why.")
    elif reason.endswith(OWN_FOLDER_ENDING):
        why = f"Refused to a worker session: {reason}. Write it there, and go on with your task."
    elif isinstance(hook_input, dict) and hook_input.get("tool_name") in FILE_TOOLS:
        why = (f"Refused to a worker session: {reason}. A change outside your worktree goes to the main session, "
               "the session the human works in: stop, and report the change you would have made and why.")
    else:
        why = (f"Refused to a worker session: {reason}. What reaches beyond this machine, or what git cannot "
               "restore, is for the session the human works in: stop, and report what you would have run and why.")
    return json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                              "permissionDecisionReason": why}}) + "\n"


def _held_call(hook_input: dict[str, Any]) -> tuple[str, str] | None:
    """The text and working folder by which the hold marks a shell command, each but `cranepm` alone; None for any
    other call. The one reading of a call's mark, so a refused call's mark is taken away by what marked it."""
    if hook_input.get("tool_name") != "Bash":
        return None
    command = str((hook_input.get("tool_input") or {}).get("command", ""))
    return None if alone(command) else (command, str(hook_input.get("cwd") or os.getcwd()))


def _mark_held(hook_input: dict[str, Any]) -> None:
    """Leave the mark that holds a worker's shell command's writes (cranepm/cli/hold.py), where the system holds a
    process's writes and the hold is on for the session (`hold_on`). It changes nothing in the call, so it approves
    and refuses nothing."""
    held = _held_call(hook_input) if is_worker(hook_input) and can_hold() and hold_on() else None
    if held is not None:
        mark(*held)


def unmark_refused(hook_input: dict[str, Any]) -> None:
    """Take away the pass or the mark the plugin's hook left for the shell command Claude Code's auto mode then
    refused, given the PermissionDenied hook's input, so neither waits for a call that never runs
    (cranepm/cli/hold.py `unmark`). It asks no `agent_id`, which Claude Code's hooks reference does not name in that
    input, so it holds whether or not the input names the worker; another session's refused call takes a worker's
    mark only with the same text, in the same folder, while that mark waits and no pass of that text does."""
    held = _held_call(hook_input)
    if held is not None:
        unmark(*held)
