"""`cranepm status`: set a task's status, its actual dates and its remaining work, and record a
commit's effect on its task.

    cranepm status <id> <status> [remaining=<h>] [--at <instant>] [--note <text>]
    cranepm status <id> remaining=<h> [--note <text>]
    cranepm status <id> <not_started|in_progress> serves=<objective>,... [--note <text>]
    cranepm status <id> unchanged --note <record>
    cranepm status --commit <rev> [--repo <folder>]          (run by the post-commit hook cranepm onboard installs)
    cranepm status --commit <from>..<to> [--repo <folder>]   (run by the post-merge hook, as ORIG_HEAD..HEAD)
    cranepm status --history [--repo <folder>]

A status is one of the node schema's: not_started, in_progress, done, cancelled. A done or cancelled task keeps
what it served; reopened, it serves objectives its project's GOVERNANCE.md holds now, so reopening one that serves an
objective the file no longer holds, or none, is refused, naming the file's objectives, until `serves=` gives those it
serves (cranepm/cli/serving.py `reopen_problem`). `serves=` goes with a status that opens the task. The actual dates
follow it, at `--at` (default: the clock), as the domain model holds them: a task in progress has an
actual start, kept when it has one, and its remaining hours, the ones given or else those it had or
else its hours; a done task has an actual start, kept when it has one, and an actual finish, kept
when it was done already; a task not started has neither, so marking one not started corrects a start
made by mistake. A done task set in progress again keeps its start and loses its finish. A task set
to the status it has, with no new remaining hours, is unchanged, so nothing is written and the
command says it already has that status. An `--at` the task's status does not use, since the task
keeps the start or the finish that status sets, is named in a warning on stderr with the ways to
change that date (`unused_at`); the command still exits 0, as a commit naming a done task does. A group or a project is refused: its status is derived
from the tasks beneath it.

`unchanged`, the word the convention's `Task-Status : unchanged` gives a commit that records a decision about its
task without doing its work, commits the note alone, as `chore(<id>): unchanged, <title>` (`recorded`), changing no
node (`commit_note`, cranepm/cli/datahome.py): an Accepts or a Revises answering a choice taken for review in the
data home, which `cranepm reviews` reads there. It is given alone, with no --at, and its note is a decision's
record, its trailer block holding a Decision, Revises, Confirms or Accepts, checked as every writer's note is.

The change is checked as every writer of nodes.jsonl checks it, then committed in the data home as
`chore(<id>): <status>, <title or source>` (`subject`), the note, or the source commit's subject, in
its body, then written. The commit holds that task's change alone, as every writer's does
(`commit_node`, cranepm/cli/datahome.py): a change another session left uncommitted stays
uncommitted, and an uncommitted change to the same task refuses the status, naming it. The
variables git sets for the repository a hook runs in (GIT_DIR, GIT_INDEX_FILE, GIT_AUTHOR_DATE, ...)
are dropped for every git call in the data home (`data_home_env`), so a hook's commit lands in the
data home, made by the data home's own identity at its own time.

A commit's effect on its task (`--commit`), by the convention (cranepm/cli/commits.py), at the commit's
author date, the moment its work was done, which a rebase or an amend keeps while giving the commit
a new committer date, so a replayed commit never moves a start or a finish: the commit's
`Task-Status: done` or `cancelled` sets that status once the commit is on the place's main branch
(`on_main`), so a worker's branch records progress and the close comes with the merge that brings
its work onto main; on another branch the trailer counts as progress, and the command says the
task closes once the commit reaches main (`held_close`). A repository with no main branch
(cranepm/cli/report.py `main_branch`) has every commit on it; `Task-Status: unchanged`, a commit that records a
decision about the task without doing its work, changes nothing, whatever the task's status; with no
trailer, the first commit naming a task
not started sets it in progress, and a later one changes nothing, so a task started with
`cranepm status <id> in_progress` before its work's first edit, as the convention asks, keeps that start. A commit naming a done or
cancelled task changes nothing and warns, naming the two ways on. The data home's commit names the
commit it came from. A commit outside the convention changes nothing, and so does each of CranePM's own
records: a commit in the data home itself, which names the task it records, and a commit naming a project,
`chore(<project id>): <summary>`, the record onboarding makes in the project's place; each counts as work
on no task.

A merge brings commits onto a branch without git running the post-commit hook: a fast-forward makes no
commit, and `git merge` runs post-merge, never post-commit, for the merge commit it makes; post-commit runs
for a merge only when it is concluded with `git commit`, after a conflict or `--no-commit`. So the
post-merge hook records the range the merge brought, ORIG_HEAD..HEAD, and a merge commit given alone stands
for the commits it brings, `<merge>^1..<merge>` (`brought`). Each commit was recorded as it was made, its
progress and its warnings with it; what reaching the main branch adds is its close, so of the commits a merge
brings only those closing their task on main are read (`read_commits`), each once.

A repository's whole history (`--history`) is read the same way: every commit of its local branches that
names a task, read once and in the order its work was done (`history`), makes the effect it would have made
as it was made, so commits made where no hook ran, or that a hook could not record, reach the data home, and
a run again on the same history changes nothing. A commit read belatedly, brought by a merge or read from the
history, says nothing a task's status already answers, and changes a task only where the data home holds no
later word on it (`later_word`): a close the data home records from that commit or after it holds back its
close, so a merge of main into a branch, a pull or a history run never closes again a task the user set
back, and any status recorded after it holds back its start. A task already closed changes nothing and says
nothing, and so does a commit naming no task, which its making warned of.
"""

import re
import subprocess
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from cranepm import TECHNICAL_NAME
from cranepm.cli.commits import (
    DECISION_KEY, GIT_WRITTEN_PREFIXES, LANDING, LINKING_KEYS, SUBJECT, TRAILER, UNCHANGED, message_lines,
)
from cranepm.cli.datahome import data_home_env
from cranepm.cli.decisions import parsed as parsed_record
from cranepm.cli.inputs import InputError, short
from cranepm.cli.nodes import NODES_FILE, instant_text, named
from cranepm.cli.report import main_branch
from cranepm.cli.serving import SERVES_KEY

STATUSES = ("not_started", "in_progress", "done", "cancelled")
CLOSING = ("done", "cancelled")  # the trailer values that close a task, once their commit is on the main branch
SAID = {"not_started": "not started", "in_progress": "in progress", "done": "done", "cancelled": "cancelled"}


@dataclass(frozen=True)
class Change:
    """What `cranepm status` sets on one task: a status, remaining hours, or both, at an instant, and the objectives
    a task it opens serves, None to keep those it names."""

    status: str | None
    remaining: float | None
    at: datetime
    serves: tuple[str, ...] | None = None


def change_of(words: list[str], at: datetime) -> Change:
    """The status, remaining hours and objectives served in `words`, e.g. `in_progress remaining=6` or
    `in_progress serves=a,b`."""
    status, remaining, serves = None, None, None
    for word in words:
        if word.startswith("remaining="):
            try:
                remaining = float(word.removeprefix("remaining="))
            except ValueError as error:
                raise InputError(f"remaining takes a number of hours, got {word.removeprefix('remaining=')!r}") from error
        elif word.startswith(f"{SERVES_KEY}="):
            serves = tuple(s.strip() for s in word.removeprefix(f"{SERVES_KEY}=").split(",") if s.strip())
        elif word in STATUSES and status is None:
            status = word
        else:
            raise InputError(f"{word!r} is neither a status ({', '.join(STATUSES)}), remaining=<hours> nor "
                             f"{SERVES_KEY}=<objectives>")
    if status is None and remaining is None:
        raise InputError(f"give a status ({', '.join(STATUSES)}), remaining=<hours>, or both")
    if serves is not None and (status not in ("not_started", "in_progress") or not serves):
        raise InputError(f"{SERVES_KEY}= gives a task it opens, not_started or in_progress, the objectives it serves, "
                         "one or more; a done or cancelled task keeps what it served")
    return Change(status, remaining, at, serves)


def task_record(records: list[dict[str, Any]], ident: str) -> dict[str, Any]:
    """The task `ident` among `records`; a group or a project, whose status is derived, is refused."""
    raw = next((r for r in records if r["id"] == ident), None)
    if raw is None:
        raise InputError(f"no node {ident} in {NODES_FILE}")
    if raw["kind"] != "task":
        raise InputError(f"{named(raw)}: a {raw['kind']}'s status is derived from the tasks beneath it; "
                         "set a task's")
    return raw


def applied(raw: dict[str, Any], change: Change) -> dict[str, Any]:
    """The task `raw` with `change` made (module docstring)."""
    result = dict(raw)
    status = change.status or result["status"]
    at = instant_text(change.at)
    if change.remaining is not None and status != "in_progress":
        raise InputError(f"{named(raw)}: remaining hours belong to a task in progress; give in_progress with them")
    result["status"] = status
    if change.serves is not None:
        result[SERVES_KEY] = list(change.serves)
    if status == "not_started":
        for key in ("actual_start", "actual_finish", "remaining_hours"):
            result.pop(key, None)
    elif status == "in_progress":
        result.setdefault("actual_start", at)
        result.pop("actual_finish", None)
        result["remaining_hours"] = (change.remaining if change.remaining is not None
                                     else result.get("remaining_hours", result["hours"]))
    elif status == "done":
        result.setdefault("actual_start", at)
        if raw["status"] != "done":
            result["actual_finish"] = at
        result.pop("remaining_hours", None)
    else:
        result.pop("remaining_hours", None)
    return result


RECORDING = (DECISION_KEY, *LINKING_KEYS)  # the trailers that make a note a decision's record


def recorded(raw: dict[str, Any], words: list[str], at: datetime | None, note: str | None) -> str:
    """The data home's commit subject for a decision's record about the task `raw` (`words` holding UNCHANGED),
    `chore(<id>): unchanged, <title>`, once the words and the note are those of such a record: UNCHANGED alone,
    with no --at, and a note whose trailer block holds a Decision, a Revises, a Confirms or an Accepts."""
    if words != [UNCHANGED] or at is not None:
        raise InputError(f"{UNCHANGED} records a decision about {raw['id']} and changes nothing on it: give it alone, "
                         "with no other status, remaining=<hours> or --at")
    if not note or not any(key in RECORDING for key, _ in parsed_record(note.splitlines()).trailers):
        raise InputError(f"{UNCHANGED} commits its note alone, so the note is a decision's record, its trailer block "
                         f"holding one of: {', '.join(RECORDING)}")
    return f"chore({raw['id']}): {UNCHANGED}, {raw['title']}"


KEPT = {"in_progress": "start", "done": "finish"}


def unused_at(changed: dict[str, Any], at: datetime) -> str | None:
    """The warning for an `--at` the status asked for does not use, since the task keeps the date that
    status sets (KEPT: its start in progress, its finish when done), naming how to change it: the edit
    of that date, and for a finish also setting the task in progress then done at the instant, which
    keeps its start and loses nothing (for a start, not_started would drop its remaining hours); None
    when the date is the one given."""
    if changed["status"] not in KEPT:
        return None
    kept, given, ident = KEPT[changed["status"]], instant_text(at), changed["id"]
    if changed[f"actual_{kept}"] == given:
        return None
    again = (f", or `{TECHNICAL_NAME} status {ident} in_progress` then `{TECHNICAL_NAME} status {ident} done --at {given}`"
             if kept == "finish" else "")
    return (f"{named(changed)} keeps its {kept}, {changed[f'actual_{kept}']}, so --at {given} is not used; to change "
            f"its {kept}, run `{TECHNICAL_NAME} edit {ident} actual_{kept}={given}`{again}")


def subject(before: dict[str, Any], after: dict[str, Any], source: "CommitRead | None" = None) -> str:
    """The data home's commit subject for a task's change, in the convention every repository uses:
    `chore(<id>): <status>, <title or source>`, the source for a change a commit made, e.g.
    `chore(k7qdm3vx): started, from demo 3f2a1b9`; a change to remaining work alone is
    `chore(<id>): <h> h remaining`."""
    ident = after["id"]
    if before["status"] == after["status"]:
        return f"chore({ident}): {after['remaining_hours']:g} h remaining"
    said = ("started" if after["status"] == "in_progress" and before["status"] == "not_started"
            else SAID[after["status"]])
    return f"chore({ident}): {said}, " + (after["title"] if source is None else f"from {source.repo} {source.sha[:7]}")


@dataclass(frozen=True)
class CommitRead:
    """What one commit says of its task: the task's id, the trailer's value or None, its author date,
    when its work was done, its committer date, when it was made in this repository, and how to name the
    commit; whether it is on the place's main branch, `main`, None for a repository with none; and whether
    it is read belatedly, brought by a merge or read from the history (`history`), rather than as it was made."""

    task: str
    trailer: str | None
    at: datetime
    repo: str
    sha: str
    subject: str
    main: str | None = None
    on_main: bool = True
    belated: bool = False
    committed: datetime | None = None

    @property
    def source(self) -> str:
        """The commit as a message names it: `<repo> commit <sha>: <subject>`."""
        return f"{self.repo} commit {self.sha[:12]}: {self.subject}"

    @property
    def lands(self) -> bool:
        """Whether it is a landing, the merge commit `cranepm merge` lands its task by (LANDING_SUBJECT), whose time
        is the machine's, not the task's work (cranepm/engine/time_on_task.py)."""
        return LANDING.match(self.subject) is not None


def _git(repo: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True)


def _listed(repo: Path, *args: str) -> list[str]:
    done = _git(repo, *args)
    if done.returncode != 0:
        raise InputError(f"{short(repo)}: git {' '.join(args)} failed: {done.stderr.strip()}")
    return done.stdout.split()


def brought(repo: Path, rev: str) -> tuple[list[str], bool]:
    """The commits `rev` stands for, oldest first, and whether a merge brought them: a range `<from>..<to>`
    the commits it holds, a merge commit those it brings, `<merge>^1..<merge>`, and any other commit itself."""
    if ".." in rev:
        return _listed(repo, "rev-list", "--reverse", "--topo-order", rev), True
    sha, *parents = _listed(repo, "rev-list", "--parents", "-n", "1", rev)
    if len(parents) > 1:
        return _listed(repo, "rev-list", "--reverse", "--topo-order", f"{sha}^1..{sha}"), True
    return [sha], False


def _place(repo: Path) -> tuple[str, str | None]:
    """How the commits of `repo` are named, by its top folder's name, and its main branch (report.py `main_branch`)."""
    top = _git(repo, "rev-parse", "--show-toplevel")
    if top.returncode != 0:
        return str(repo), None
    top_path = Path(top.stdout.strip())
    return top_path.name, main_branch(top_path)


def read_commits(repo: Path, rev: str) -> list[CommitRead]:
    """What the commits `rev` stands for (`brought`) say of their tasks, oldest first, those outside the
    convention left out; of the commits a merge brings, only those closing their task on the main branch."""
    shas, merged = brought(repo, rev)
    name, main = _place(repo)
    reads = [read_commit(repo, sha, name, main, merged) for sha in shas]
    return [r for r in reads if r is not None and (not merged or (r.trailer in CLOSING and r.on_main))]


def read_commit(repo: Path, rev: str, name: str, main: str | None, belated: bool) -> CommitRead | None:
    """The task a commit in `repo`, named `name`, whose main branch is `main`, names and what it says of it;
    None for a commit outside the convention."""
    shown = _git(repo, "log", "-1", "--format=%H%n%aI%n%cI%n%B", rev)
    if shown.returncode != 0:
        raise InputError(f"{short(repo)}: git log {rev} failed: {shown.stderr.strip()}")
    sha, authored, committed, *body = shown.stdout.split("\n")
    on_main = main is None or _git(repo, "merge-base", "--is-ancestor", sha, f"refs/heads/{main}").returncode == 0
    return parsed(sha, authored, committed, "\n".join(body), name, main, on_main, belated)


def parsed(sha: str, authored: str, committed: str, body: str, name: str, main: str | None, on_main: bool,
           belated: bool) -> CommitRead | None:
    """What the commit `sha`, its dates and message given, says of the task it names (`CommitRead`); None for
    a commit outside the convention, a subject git wrote itself among them."""
    lines = message_lines(body)
    text = [line for line in lines if line.strip()]
    if not text or text[0].startswith(GIT_WRITTEN_PREFIXES):
        return None
    match = SUBJECT.match(text[0])
    if match is None:
        return None
    trailers = [m["value"] for m in (TRAILER.match(line) for line in lines[1:]) if m is not None]
    return CommitRead(match["id"], trailers[0] if trailers else None,
                      datetime.fromisoformat(authored).astimezone(timezone.utc), name, sha, text[0], main, on_main,
                      belated, datetime.fromisoformat(committed).astimezone(timezone.utc))


FIELD, RECORD = "\x1f", "\x1e"  # the separators of `history`'s one git log: between a commit's fields, after each commit


def history(repo: Path, task: str | None = None) -> list[CommitRead]:
    """What every commit of `repo`'s local branches says of its task, each read once, belatedly, ordered by
    author date, when its work was done, so the earliest commit naming a task starts it; those outside the
    convention left out, and, given a `task`, those naming another. One git log reads them all and one rev-list
    the main branch, so a history of thousands of commits reads at once."""
    name, main = _place(repo)
    only = () if task is None else ("--fixed-strings", f"--grep=({task})")
    logged = _git(repo, "log", "--branches", "--topo-order", "--reverse", *only,
                  f"--format=%H{FIELD}%aI{FIELD}%cI{FIELD}%B{RECORD}")
    if logged.returncode != 0:
        raise InputError(f"{short(repo)}: git log --branches failed: {logged.stderr.strip()}")
    on_main = None if main is None else set(_listed(repo, "rev-list", f"refs/heads/{main}"))
    reads = []
    for entry in logged.stdout.split(RECORD):
        if FIELD not in entry:
            continue
        sha, authored, committed, body = entry.strip("\n").split(FIELD, 3)
        read = parsed(sha, authored, committed, body, name, main, on_main is None or sha in on_main, True)
        if read is not None and task in (None, read.task):
            reads.append(read)
    return sorted(reads, key=lambda r: r.at)


# The data home's record of a task's status, as `subject` writes it: `chore(<id>): <said>, <title or source>`.
STATUS_RECORD = re.compile(r"^chore\((?P<id>[^)]*)\): (?P<said>" + "|".join(["started", *SAID.values()]) + "), ")
FROM_SOURCE = re.compile(r"^from (?P<repo>\S+) (?P<sha>[0-9a-f]{7,40})$")  # a record's source, as `subject` names it


@dataclass(frozen=True)
class Closing:
    """The data home's latest record closing a task: its commit there, the status it set, and the commit of the
    task's place that set it, by its repository's name and sha, when a commit did."""

    commit: str
    said: str
    repo: str | None = None
    sha: str | None = None


def closing(home: Path, ident: str) -> Closing | None:
    """The data home's latest record closing the task `ident` (`subject`), on the branch it is on; None when it
    holds none."""
    found = subprocess.run(["git", "-C", str(home), "log", "--format=%H%x1f%s", "--fixed-strings",
                            f"--grep=chore({ident}): "], capture_output=True, text=True, env=data_home_env())
    for line in found.stdout.splitlines() if found.returncode == 0 else []:
        sha, _, said = line.partition("\x1f")
        match = STATUS_RECORD.match(said)
        if match is None or match["id"] != ident or match["said"] not in (SAID[s] for s in CLOSING):
            continue
        source = FROM_SOURCE.match(said[match.end():])
        return Closing(sha, match["said"], *((source["repo"], source["sha"]) if source else ()))
    return None


def later_word(home: Path, read: CommitRead, change: Change) -> bool:
    """Whether the data home holds a later word on the task than the commit `read` gives, read belatedly: a
    record of the task's status (`subject`) committed there no earlier than `read` was made in its
    repository. A close is held back by a later close, the one this commit made or another, so a task closed
    and then set back by the user stays as the user set it; a start by any later record, so a start the
    user corrected stays corrected. A start the commit's own branch recorded is no close, so it never holds
    back the close a merge brings."""
    found = subprocess.run(["git", "-C", str(home), "log", "--format=%ct%x1f%s", "--fixed-strings",
                            f"--grep=chore({read.task}): "], capture_output=True, text=True, env=data_home_env())
    if found.returncode != 0 or read.committed is None:
        return False
    since = read.committed.timestamp()
    for line in found.stdout.splitlines():
        when, _, said = line.partition("\x1f")
        match = STATUS_RECORD.match(said)
        if match is None or match["id"] != read.task or int(when) < since:
            continue
        if change.status not in CLOSING or match["said"] in CLOSING:
            return True
    return False


def held_close(read: CommitRead) -> str | None:
    """What the command says of a closing trailer on a commit not yet on the main branch; None otherwise."""
    if read.trailer not in CLOSING or read.on_main:
        return None
    return (f"{read.source} carries Task-Status: {read.trailer}, which closes {read.task} once the commit is on "
            f"{read.main}; until then it counts as progress")


def change_from(read: CommitRead, raw: dict[str, Any]) -> tuple[Change | None, str | None]:
    """The change a commit makes to its task, and a warning; (None, None) when it changes nothing."""
    if read.trailer == UNCHANGED:
        return None, None
    if raw["status"] in ("done", "cancelled"):
        if read.belated:
            return None, None
        return None, (f"{named(raw)} is {raw['status']}; {read.source} changes nothing. Work found needed after it "
                      f"is a new task, a remediation, after it (`cranepm add task ... dependencies={raw['id']}`); if it "
                      f"was not truly done, set it with `cranepm status {raw['id']} in_progress`")
    if read.trailer in CLOSING and read.on_main:
        return Change(read.trailer, None, read.at), None
    if raw["status"] == "not_started":
        return Change("in_progress", None, read.at), None
    return None, None
