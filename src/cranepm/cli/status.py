"""`cranepm status`: set a task's status, its actual dates and its remaining work, and record a
commit's effect on its task.

    cranepm status <id> <status> [remaining=<h>] [--at <instant>] [--note <text>]
    cranepm status <id> remaining=<h> [--note <text>]
    cranepm status --commit <rev> [--repo <folder>]          (run by the post-commit hook cranepm onboard installs)

A status is one of the node schema's: not_started, in_progress, done, cancelled. The actual dates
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
`Task-Status: done` or `cancelled` sets that status; `Task-Status: unchanged`, a commit that records a
decision about the task without doing its work, changes nothing, whatever the task's status; with no
trailer, the first commit naming a task
not started sets it in progress, and a later one changes nothing, so a task started with
`cranepm status <id> in_progress` before its work's first edit, as the convention asks, keeps that start. A commit naming a done or
cancelled task changes nothing and warns, naming the two ways on. The data home's commit names the
commit it came from. A commit outside the convention changes nothing, and so does each of CranePM's own
records: a commit in the data home itself, which names the task it records, and a commit naming a project,
`chore(<project id>): <summary>`, the record onboarding makes in the project's place; each counts as work
on no task.
"""

import subprocess
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from cranepm import TECHNICAL_NAME
from cranepm.cli.commits import GIT_WRITTEN_PREFIXES, SUBJECT, TRAILER, message_lines
from cranepm.cli.inputs import InputError, short
from cranepm.cli.nodes import NODES_FILE, instant_text, named

STATUSES = ("not_started", "in_progress", "done", "cancelled")
SAID = {"not_started": "not started", "in_progress": "in progress", "done": "done", "cancelled": "cancelled"}


@dataclass(frozen=True)
class Change:
    """What `cranepm status` sets on one task: a status, remaining hours, or both, at an instant."""

    status: str | None
    remaining: float | None
    at: datetime


def change_of(words: list[str], at: datetime) -> Change:
    """The status and remaining hours in `words`, e.g. `in_progress remaining=6`."""
    status, remaining = None, None
    for word in words:
        if word.startswith("remaining="):
            try:
                remaining = float(word.removeprefix("remaining="))
            except ValueError as error:
                raise InputError(f"remaining takes a number of hours, got {word.removeprefix('remaining=')!r}") from error
        elif word in STATUSES and status is None:
            status = word
        else:
            raise InputError(f"{word!r} is neither a status ({', '.join(STATUSES)}) nor remaining=<hours>")
    if status is None and remaining is None:
        raise InputError(f"give a status ({', '.join(STATUSES)}), remaining=<hours>, or both")
    return Change(status, remaining, at)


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
    when its work was done, and how to name the commit."""

    task: str
    trailer: str | None
    at: datetime
    repo: str
    sha: str
    subject: str

    @property
    def source(self) -> str:
        """The commit as a message names it: `<repo> commit <sha>: <subject>`."""
        return f"{self.repo} commit {self.sha[:12]}: {self.subject}"


def read_commit(repo: Path, rev: str) -> CommitRead | None:
    """The task a commit in `repo` names and what it says of it; None for a commit outside the convention."""
    shown = subprocess.run(["git", "-C", str(repo), "log", "-1", "--format=%H%n%aI%n%B", rev],
                           capture_output=True, text=True)
    if shown.returncode != 0:
        raise InputError(f"{short(repo)}: git log {rev} failed: {shown.stderr.strip()}")
    sha, authored, *body = shown.stdout.split("\n")
    lines = message_lines("\n".join(body))
    text = [line for line in lines if line.strip()]
    if not text or text[0].startswith(GIT_WRITTEN_PREFIXES):
        return None
    match = SUBJECT.match(text[0])
    if match is None:
        return None
    trailers = [m["value"] for m in (TRAILER.match(line) for line in lines[1:]) if m is not None]
    top = subprocess.run(["git", "-C", str(repo), "rev-parse", "--show-toplevel"], capture_output=True, text=True)
    name = Path(top.stdout.strip()).name if top.returncode == 0 else str(repo)
    return CommitRead(match["id"], trailers[0] if trailers else None,
                      datetime.fromisoformat(authored).astimezone(timezone.utc), name, sha, text[0])


def change_from(read: CommitRead, raw: dict[str, Any]) -> tuple[Change | None, str | None]:
    """The change a commit makes to its task, and a warning; (None, None) when it changes nothing."""
    if read.trailer == "unchanged":
        return None, None
    if raw["status"] in ("done", "cancelled"):
        return None, (f"{named(raw)} is {raw['status']}; {read.source} changes nothing. Work found needed after it "
                      f"is a new task, a remediation, after it (`cranepm add task ... dependencies={raw['id']}`); if it "
                      f"was not truly done, set it with `cranepm status {raw['id']} in_progress`")
    if read.trailer in ("done", "cancelled"):
        return Change(read.trailer, None, read.at), None
    if raw["status"] == "not_started":
        return Change("in_progress", None, read.at), None
    return None, None
