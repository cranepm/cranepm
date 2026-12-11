"""`cranepm merge <branch>...`: land workers' branches on their place's main branch, one branch, or a batch, at a time.

    cranepm merge <branch> [<branch>...] [--task <id>] [--wait <seconds>] [--data-home <folder>]

Run in a place of a project, in its main checkout, whose marker names the check, so the branch never names the
check it must pass. The branch is checked out in a linked
worktree of the repository, the one a worker committed in, with no uncommitted change. Under the repository's
merge lock (LOCK_NAME, in its git folder), which a second merge of the repository waits for, naming the holder
each time it changes, and lands once it is free; past `--wait` seconds (WAIT) it gives up, naming the holder, with
nothing merged (`taken`, in the form of tests/machine_lock.py's `take`, which queues `make full`). One branch lands
alone (`merge`, `alone`):

1. the branch is rebased onto the main branch (cranepm/cli/report.py `main_branch`) in its worktree; on a
   conflict the rebase is aborted, nothing is merged, and the conflicting paths are named; and on a conflict a merge
   driver settled by joining the two sides, as union does in a changelog whose two entries end on the same line
   (`joined`), the rebase is undone, nothing is merged, and the paths are named;
2. the place's check, the command its marker names (cranepm/cli/places.py CHECK_KEY), runs in the worktree's
   place, its output passed through; on a failure nothing is merged, and the failing make target, or else the
   check's last line, is named (`failing`). When the rebase left the branch's tip as it was and a pass of that
   check is recorded on the tip, on a tree with no uncommitted change (cranepm/cli/report.py `recorded_pass`),
   the check checked the very commit that lands, so it is not rerun, and the merge says so (`reused`);
3. once main is where the rebase left it and the branch is the commit the check passed on, the branch is
   merged into the main checkout, which is on the main branch, with a merge commit (`message`) naming the task
   and carrying `Task-Status: done`, so the post-merge hook onboarding installs closes the task whatever the
   branch's own commits carry (cranepm/cli/status.py);
4. the worktree is removed, and the branch deleted once main holds it.

The task is the one the subjects of the branch's commits past main name, by the commit convention
(cranepm/cli/commits.py), or the one `--task` gives when they name none or several; the merge commit takes its
title from the data home. The place's check is CranePM's pointer to the project's own tool: CranePM runs the
command and holds none of its logic.

Batches. Several branches land in one hold of the lock (`merge_batch`), in rounds over main as it stands
(`batch_round`). `git merge-tree`, which touches no file, finds the branches that conflict with main, each landed
alone, which refuses it naming the conflict, and the pairs that conflict (`conflicts`), a conflict a merge driver
joined counting as one; the batch is the largest
in the order given that holds no conflicting pair, and each branch that conflicts with one before it waits for the
next round. The batch's branches are rebased onto main, each in its worktree, and put on a scratch branch over
main in turn (`chained`): a merge commit for each, its message in the form a single landing's takes
(`batch_message`), built by `git merge-tree` and `git commit-tree`, named by no ref; a branch that conflicts there
waits too. The place's check runs once, in the batch's first worktree, which has the scratch branch checked out
for it, set up as its worker left it; on a pass, with main and every branch where the check found them, main is
fast-forwarded to the scratch branch, so the tree that lands is the tree checked and the post-merge hook closes
each task from its merge commit. A batch whose check fails is split in halves, each landed in turn over main as
it then stands, so the branch that broke it is found and the rest land (`land_batch`); a batch of one, a split's
included, lands alone. Once the rounds end, the place's exhaustive tier (cranepm/cli/places.py EXHAUSTIVE_KEY),
where its marker names one, runs once on main as the run left it, in a worktree the run landed
(`exhaustive_tier`); a failure lands nothing back and is named. Each branch's record, the batches it was in with
their sizes, the conflicts it waited on and the failures, is written under cranepm/cli/report.py LANDINGS_REF on
the merge commit that landed it, or else on its tip, where `cranepm report` reads it; then the worktrees and
branches that landed are cleared.
"""

import fcntl
import os
import re
import subprocess
import sys
import tempfile
import time
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, TextIO

from cranepm.cli.commits import LANDING_SUBJECT, SUBJECT, TRAILER_KEY, trailer_line
from cranepm.cli.inputs import InputError, short
from cranepm.cli.places import CHECK_KEY, MARKER, Marker, nearest_marker
from cranepm.cli.report import main_branch, record_landing, recorded_pass

COMMAND = "merge"  # the subcommand that lands a branch, the main session's alone (cranepm/cli/guard.py)
LOCK_NAME = "cranepm-merge.lock"  # the repository's merge lock, in its git common folder
WAIT = 3 * 3600  # seconds a merge waits for the lock unless --wait says otherwise: CranePM's own default, for any place
# and its check
POLL = 0.5  # seconds between a waiting merge's tries
FAILED_TARGET = re.compile(r"\*\*\* \[(?:[^\]]*:\d+: )?(?P<target>[^\]]+)\] Error \d+")  # make 3.81's and later's


@dataclass(frozen=True)
class Landing:
    """What a merge lands: the branch, the worktree it is checked out in, the place's folder relative to the
    repository's top, the main checkout and its main branch, and the check and the exhaustive tier the place's
    marker names, the latter None when it names none."""

    branch: str
    worktree: Path
    place: Path
    checkout: Path
    main: str
    check: str
    exhaustive: str | None = None


def _git(repo: Path, *args: str, check: bool = True) -> subprocess.CompletedProcess[str]:
    done = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True)
    if check and done.returncode != 0:
        raise InputError(f"{short(repo)}: git {' '.join(args)} failed: {done.stderr.strip()}")
    return done


def worktree_of(checkout: Path, branch: str) -> Path | None:
    """The worktree `branch` is checked out in, from `git worktree list --porcelain`; None when none."""
    found = None
    for line in _git(checkout, "worktree", "list", "--porcelain").stdout.splitlines():
        key, _, value = line.partition(" ")
        if key == "worktree":
            found = Path(value)
        elif key == "branch" and value == f"refs/heads/{branch}":
            return found
    return None


def place_of(cwd: Path) -> tuple[Path, Path, Marker, str]:
    """The main checkout, the place's folder relative to it, the place's marker and the main branch, from the place
    `cwd` is in, each refusal naming what to do."""
    found = nearest_marker(cwd)
    if found is None or found[1].project is None:
        raise InputError(f"{short(cwd)} is in no place of a project: no {MARKER} here or above names one")
    folder = found[0]
    top = Path(_git(folder, "rev-parse", "--show-toplevel").stdout.strip())
    common = Path(_git(folder, "rev-parse", "--path-format=absolute", "--git-common-dir").stdout.strip())
    checkout, place = common.parent, folder.relative_to(top)
    if top != checkout:
        raise InputError(f"{short(cwd)} is in a worktree; run the merge in the main checkout, {short(checkout / place)}")
    marker = found[1]  # the main checkout's, so main, never the branch, names the check the branch must pass
    if marker.check is None:
        raise InputError(f"the marker {short(folder / MARKER)} names no check; add {CHECK_KEY} = \"<command>\", the "
                         "command that must pass before a branch lands, such as \"make full\"")
    main = main_branch(checkout)
    if main is None:
        raise InputError(f"{short(checkout)} has no main branch to land on")
    on = _git(checkout, "symbolic-ref", "--quiet", "--short", "HEAD", check=False).stdout.strip()
    if on != main:
        raise InputError(f"the main checkout {short(checkout)} is on {on or 'no branch'}, not {main}; check out "
                         f"{main} there to land on it")
    return checkout, place, marker, main


def landing(cwd: Path, branch: str) -> Landing:
    """The landing of `branch` from the place `cwd` is in, each refusal naming what to do."""
    checkout, place, marker, main = place_of(cwd)
    assert marker.check is not None  # place_of refuses a marker naming none
    if branch == main:
        raise InputError(f"{branch} is the main branch; give the branch to land on it")
    if _git(checkout, "rev-parse", "--verify", "--quiet", f"refs/heads/{branch}", check=False).returncode != 0:
        raise InputError(f"{short(checkout)} has no branch {branch}")
    worktree = worktree_of(checkout, branch)
    if worktree is None or worktree == checkout:
        raise InputError(f"{branch} is checked out in no worktree of {short(checkout)}; a branch lands from the "
                         "worktree it was worked in, where the check runs")
    if _git(worktree, "status", "--porcelain").stdout.strip():
        raise InputError(f"merged nothing: the worktree {short(worktree)} of {branch} holds uncommitted changes; "
                         "commit or remove them first")
    return Landing(branch, worktree, place, checkout, main, marker.check, marker.exhaustive)


def task_of(landed: Landing, given: str | None) -> str:
    """The task the branch's commits past main name, or `given`; refused when they name none or several."""
    subjects = _git(landed.checkout, "log", "--format=%s", f"{landed.main}..{landed.branch}").stdout.splitlines()
    if not subjects:
        raise InputError(f"merged nothing: {landed.branch} holds no commit {landed.main} lacks")
    if given is not None:
        return given
    named = sorted({m["id"] for m in (SUBJECT.match(s) for s in subjects) if m is not None})
    if len(named) != 1:
        raise InputError(f"merged nothing: the commits of {landed.branch} name "
                         f"{'tasks ' + ', '.join(named) if named else 'no task'}; give the task the merge closes "
                         "with --task <id>")
    return named[0]


def title_of(records: list[dict[str, Any]], task: str) -> str:
    raw = next((r for r in records if r["id"] == task), None)
    if raw is None or raw["kind"] != "task":
        raise InputError(f"merged nothing: {task} is no task in the data home")
    return str(raw["title"])


def taken(fd: int, branch: str, wait: float, out: TextIO) -> None:
    """Take the merge lock on `fd`, waiting up to `wait` seconds and naming each holder it waits on; past `wait`,
    refused, naming the holder, before anything has changed."""
    deadline = time.monotonic() + wait
    shown = None
    while True:
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            return
        except BlockingIOError:
            pass
        named = os.pread(fd, 4096, 0).decode(errors="replace").strip()  # empty between a holder's taking and naming
        if named != shown and (named or shown is None):
            shown = named
            print(f"merge of {branch} waits, up to {wait:g} s: one landing, a branch or a batch, at a time, and "
                  f"{shown or 'another merge'} is landing", file=out, flush=True)
        left = deadline - time.monotonic()
        if left <= 0:
            raise InputError(f"merged nothing: the merge of {branch} gave up after {wait:g} s: "
                             f"{shown or 'another merge'} is still landing; run the merge again once it has landed, "
                             "or with a longer --wait")
        time.sleep(min(POLL, left))


@contextmanager
def held(checkout: Path, branch: str, wait: float, out: TextIO) -> Iterator[None]:
    """Hold the repository's merge lock, an exclusive `flock`, while one run lands its branch or branches, `branch`
    naming them, taken as `taken` says; the lock's file names the holder from its taking to its release, and a merge
    that gave up writes nothing to it."""
    common = Path(_git(checkout, "rev-parse", "--path-format=absolute", "--git-common-dir").stdout.strip())
    fd = os.open(common / LOCK_NAME, os.O_RDWR | os.O_CREAT, 0o644)  # never truncated on open: a waiter keeps the name
    try:
        taken(fd, branch, wait, out)
        os.ftruncate(fd, 0)
        when = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
        os.pwrite(fd, f"the merge of {branch} (process {os.getpid()}, since {when})\n".encode(), 0)
        try:
            yield
        finally:
            os.ftruncate(fd, 0)
    finally:
        os.close(fd)


def rebased(landed: Landing) -> str:
    """Rebase the branch onto main in its worktree and return its new tip; on a conflict, abort, naming the paths,
    and on a conflict a merge driver joined (`joined`), undo the rebase, naming them."""
    main = _git(landed.worktree, "rev-parse", landed.main).stdout.strip()
    before = _git(landed.worktree, "rev-parse", "HEAD").stdout.strip()
    done = _git(landed.worktree, "rebase", landed.main, check=False)
    if done.returncode != 0:
        paths = _git(landed.worktree, "diff", "--name-only", "--diff-filter=U", check=False).stdout.split()
        _git(landed.worktree, "rebase", "--abort", check=False)
        what = f"conflicts in {', '.join(paths)}" if paths else (done.stderr.strip() or done.stdout.strip())
        raise InputError(f"merged nothing: {landed.branch} does not rebase onto {landed.main}: {what}; the rebase is "
                         f"aborted, so {landed.branch} stands as it was")
    tip = _git(landed.worktree, "rev-parse", "HEAD").stdout.strip()
    try:
        paths = joined(landed.worktree, main, before, tip)
    except InputError:
        _git(landed.worktree, "reset", "--quiet", "--hard", before)
        raise
    if paths:
        _git(landed.worktree, "reset", "--quiet", "--hard", before)
        raise InputError(f"merged nothing: {landed.branch} rebases onto {landed.main} only by joining lines both "
                         f"change at one place, in {', '.join(paths)}, so a line one side wrote is lost or out of its "
                         f"order ({JOINED}); the rebase is undone, so {landed.branch} stands as it was; rebase it, put "
                         "each side's lines back as it wrote them, and commit")
    return tip


JOINED = "git's union merge driver keeps a line both sides add once, and an edit both sides make both ways"
MARKS = 40  # the length of merge-file's conflict markers, longer than any run of <, |, = or > a text file starts with


def joined(repo: Path, ours: str, theirs: str, result: str) -> list[str]:
    """The paths that both `ours` and `theirs` change from their merge base, at one place, and that `result`, a
    commit or tree merging them, holds in another form than each side's lines whole, in its order, ours first: a
    conflict a merge driver such as union settled with no conflict raised. Each conflict is found by `git merge-file`,
    which reads no attribute, with merge-ort's diff algorithm; a conflict a side's change takes base lines from is
    joined, since union keeps both sides' forms of them."""
    base = _git(repo, "merge-base", ours, theirs, check=False).stdout.strip()
    if not base:
        return []
    changed = [set(_git(repo, "diff", "--no-renames", "--name-only", base, side).stdout.splitlines())
               for side in (ours, theirs)]
    found = []
    for path in sorted(changed[0] & changed[1]):
        texts = [_bytes(repo, "cat-file", "blob", f"{rev}:{path}") for rev in (ours, base, theirs, result)]
        if any(t.returncode != 0 for t in texts):
            continue   # added or removed on a side: no merge driver joins it
        if any(b"\0" in t.stdout for t in texts):
            continue   # a binary file, which git merges whole or not at all
        with tempfile.TemporaryDirectory() as scratch:
            files = []
            for name, text in zip(("ours", "base", "theirs"), texts):
                (Path(scratch) / name).write_bytes(text.stdout)
                files.append(str(Path(scratch) / name))
            merged = _bytes(repo, "merge-file", "-p", "--diff3", f"--marker-size={MARKS}",
                            "--diff-algorithm=histogram", *files)
        if merged.returncode > 127:
            raise InputError(f"merged nothing: git merge-file could not compare the two sides of {path}: "
                             f"{merged.stderr.decode(errors='replace').strip()}")
        if merged.returncode == 0:
            continue   # no conflict, so no merge driver settled one
        if kept_whole(merged.stdout) != texts[3].stdout:
            found.append(path)
    return found


def _bytes(repo: Path, *args: str) -> subprocess.CompletedProcess[bytes]:
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True)


def kept_whole(merged: bytes) -> bytes | None:
    """`git merge-file --diff3` output with each conflict replaced by its two sides' lines, ours first, as union
    keeps them when neither side's lines join the other's; None when a conflict's sides change base lines."""
    kept, part = [], b"outside"
    for line in merged.splitlines(keepends=True):
        mark = line[:MARKS]
        if mark == b"<" * MARKS:
            part = b"ours"
        elif mark == b"|" * MARKS:
            part = b"base"
        elif mark == b"=" * MARKS:
            part = b"theirs"
        elif mark == b">" * MARKS:
            part = b"outside"
        elif part == b"base":
            return None
        else:
            kept.append(line)
    return b"".join(kept)


def failing(output: str) -> str:
    """What failed in a check's output: the first failing make target, the innermost, or else its last line."""
    match = FAILED_TARGET.search(output)
    if match is not None:
        return f"make target `{match['target']}`"
    lines = [line for line in output.splitlines() if line.strip()]
    return f"its last line: {lines[-1].strip()}" if lines else "no output"


def ran(command: str, where: Path, label: str, out: TextIO) -> tuple[int, str] | None:
    """Run `command` in `where`, its output passed to `out`; None when it passes, else its exit status and what
    failed (`failing`)."""
    print(f"merge of {label}: running `{command}` in {short(where)}", file=out, flush=True)
    process = subprocess.Popen(command, shell=True, cwd=where, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                               text=True, errors="replace")
    assert process.stdout is not None
    kept = []
    for line in process.stdout:
        out.write(line)
        kept.append(line)
    if process.wait() != 0:
        return process.returncode, failing("".join(kept))
    return None


def checked(landed: Landing, out: TextIO) -> None:
    """Run the place's check in the worktree's place, its output passed to `out`; refuse when it fails."""
    failed = ran(landed.check, landed.worktree / landed.place, landed.branch, out)
    if failed is not None:
        raise InputError(f"merged nothing: `{landed.check}` failed on {landed.branch} (exit {failed[0]}), at "
                         f"{failed[1]}; fix it in {short(landed.worktree)} and run the merge again")


def reused(landed: Landing, before: str, tip: str) -> str | None:
    """The pass recorded on `tip` that stands for the check, when the rebase left the branch at `before` and that
    pass checked the commit itself; None when the check must run."""
    return recorded_pass(landed.worktree, landed.check, tip) if tip == before else None


def message(task: str, title: str, landed: Landing, count: int, base: str, tip: str,
            reuse: str | None = None) -> list[str]:
    """The merge commit's paragraphs: its subject naming the task, what it lands, and the closing trailer."""
    plural = "s" if count != 1 else ""
    passed = f"`{landed.check}` passed on {tip[:12]}"
    if reuse is not None:
        passed += f", as recorded there ({reuse}), not rerun since the rebase left it as it was"
    return [LANDING_SUBJECT.format(task=task, title=title),
            f"Lands {landed.branch}, {count} commit{plural} rebased onto {landed.main} at {base[:12]}; {passed}.",
            trailer_line(TRAILER_KEY, "done", len(TRAILER_KEY))]


def merge(cwd: Path, branch: str, given: str | None, records: list[dict[str, Any]], wait: float = WAIT,
          out: TextIO | None = None) -> str:
    """Land `branch` alone (module docstring) and say what was done, one line each; the wait and the check's output
    go to `out`, by default the standard error the call finds."""
    out = sys.stderr if out is None else out
    landed = landing(cwd, branch)
    task = task_of(landed, given)
    title = title_of(records, task)
    with held(landed.checkout, branch, wait, out):
        landed, merged, _ = alone(cwd, branch, task, title, out)
        lines = [f"merged {branch} into {landed.main} as {merged}, its merge commit carrying {TRAILER_KEY}: done "
                 f"for {task}", *cleared(landed)]
    return "\n".join(lines) + "\n"


def alone(cwd: Path, branch: str, task: str, title: str, out: TextIO) -> tuple[Landing, str, str | None]:
    """Land `branch` alone, under the lock the caller holds (module docstring, steps 1 to 3): its landing as it
    stands now, the merge commit that landed it, and the recorded pass that stood for the check, if one did."""
    landed = landing(cwd, branch)  # as it stands now the lock is held: an earlier merge may have moved main
    base = _git(landed.checkout, "rev-parse", landed.main).stdout.strip()
    before = _git(landed.worktree, "rev-parse", "HEAD").stdout.strip()
    tip = rebased(landed)
    reuse = reused(landed, before, tip)
    if reuse is None:
        checked(landed, out)
    else:
        print(f"merge of {landed.branch}: `{landed.check}` not rerun: the rebase left {tip[:12]} as it was, "
              f"and its pass is recorded there ({reuse})", file=out, flush=True)
    unmoved(landed, base, [(branch, landed.worktree, tip)])
    count = len(_git(landed.checkout, "rev-list", f"{base}..{tip}").stdout.split())
    paragraphs = [arg for p in message(task, title, landed, count, base, tip, reuse) for arg in ("-m", p)]
    done = _git(landed.checkout, "merge", "--no-ff", *paragraphs, branch, check=False)
    if done.returncode != 0:
        if _git(landed.checkout, "rev-parse", "--verify", "--quiet", "MERGE_HEAD", check=False).returncode == 0:
            _git(landed.checkout, "merge", "--abort", check=False)
        raise InputError(f"merged nothing: git merge of {branch} in {short(landed.checkout)} failed: "
                         f"{(done.stderr or done.stdout).strip()}")
    for line in done.stderr.splitlines():  # what the hooks said: the close, or why it did not happen
        print(line, file=out)
    merged = _git(landed.checkout, "rev-parse", "--short=12", "HEAD").stdout.strip()  # before the next merge's
    return landed, merged, reuse


def unmoved(landed: Landing, base: str, branches: list[tuple[str, Path, str]]) -> None:
    """Refuse when main has moved from `base` while the check ran, or a branch from the tip it was checked at, or
    its worktree holds a change; `branches` gives each branch, its worktree and that tip."""
    if _git(landed.checkout, "rev-parse", landed.main).stdout.strip() != base:
        raise InputError(f"merged nothing: {landed.main} moved while `{landed.check}` ran; run the merge again")
    for branch, worktree, tip in branches:
        if _git(landed.checkout, "rev-parse", branch).stdout.strip() != tip or \
                _git(worktree, "status", "--porcelain").stdout.strip():
            raise InputError(f"merged nothing: {branch} changed while `{landed.check}` ran; run the merge again")


def conflicts(checkout: Path, ours: str, theirs: str) -> list[str] | None:
    """The paths a merge of `theirs` into `ours` conflicts in, by `git merge-tree`, which touches no file, or that
    its merge driver joined (`joined`); None when they merge cleanly."""
    done = _git(checkout, "merge-tree", "--write-tree", "--name-only", "--no-messages", ours, theirs, check=False)
    if done.returncode == 0:
        return joined(checkout, ours, theirs, done.stdout.split()[0]) or None
    if done.returncode != 1:
        raise InputError(f"{short(checkout)}: git merge-tree {ours} {theirs} failed: {done.stderr.strip()}")
    return list(dict.fromkeys(p for p in done.stdout.splitlines()[1:] if p.strip()))


@dataclass
class Branch:
    """One branch of a batch run: the landing, task and title it resolved to, its tip rebased onto main, the lines
    of its landing record, and the merge commit that landed it or why it did not land."""

    name: str
    landed: Landing | None = None
    task: str = ""
    title: str = ""
    tip: str = ""
    record: list[str] = field(default_factory=list)
    merged: str | None = None
    failed: str | None = None

    def fail(self, why: str) -> None:
        self.failed = why
        self.record.append(f"did not land: {why}")

    @property
    def resolved(self) -> Landing:
        assert self.landed is not None, f"{self.name} is not yet resolved"
        return self.landed


@dataclass
class Run:
    """A run given several branches: the place it runs from, the data home's records, where the waits and the
    checks' output go, and each branch, in the order given."""

    cwd: Path
    records: list[dict[str, Any]]
    out: TextIO
    branches: dict[str, Branch]


def named(branches: list[Branch]) -> str:
    return ", ".join(b.name for b in branches)


def merge_batch(cwd: Path, branches: list[str], records: list[dict[str, Any]], wait: float = WAIT,
                out: TextIO | None = None) -> tuple[str, bool]:
    """Land `branches` in batches (module docstring, Batches) and say what was done, one line each; and whether
    every branch landed and the exhaustive tier, where it ran, passed."""
    out = sys.stderr if out is None else out
    twice = next((b for i, b in enumerate(branches) if b in branches[:i]), None)
    if twice is not None:
        raise InputError(f"merged nothing: {twice} is given twice")
    checkout, _, marker, main = place_of(cwd)
    run = Run(cwd, records, out, {b: Branch(b) for b in branches})
    when = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    with held(checkout, ", ".join(branches), wait, out):
        pending = list(branches)
        while pending:
            pending = batch_round(run, pending)
        landed = [b for b in run.branches.values() if b.merged is not None]
        tier = exhaustive_tier(run, landed[-1].resolved, marker.exhaustive) if landed and marker.exhaustive else None
        if tier is not None:
            for b in landed:
                b.record.append(tier[1])
        for b in run.branches.values():
            on = b.merged or _git(checkout, "rev-parse", "--verify", "--quiet", b.name, check=False).stdout.strip()
            if b.record and on:
                record_landing(checkout, on, [f"merge of {when}: {line}" for line in b.record])
        lines = [f"merged {b.name} into {main} as {b.merged}, its merge commit carrying {TRAILER_KEY}: done for "
                 f"{b.task}" if b.merged is not None else f"did not land {b.name}: {b.failed}"
                 for b in run.branches.values()]
        lines += [] if tier is None else [tier[1]]
        for b in landed:
            lines += cleared(b.resolved)
    return "\n".join(lines) + "\n", (tier is None or tier[0]) and len(landed) == len(branches)


def batch_round(run: Run, names: list[str]) -> list[str]:
    """One round over the branches `names`, as main stands now: each branch that conflicts with main landed alone,
    which refuses it naming the conflict; of the rest, the largest batch in the order given that holds no
    conflicting pair, by `conflicts`, landed with one check; the branches that wait for the next round."""
    ready = []
    for name in names:
        b = run.branches[name]
        try:
            b.landed = landing(run.cwd, name)
            b.task = task_of(b.landed, None)
            b.title = title_of(run.records, b.task)
        except InputError as error:
            b.fail(str(error))
            continue
        ready.append(b)
    batch: list[Branch] = []
    waiting: list[Branch] = []
    for b in ready:
        try:
            with_main = conflicts(b.resolved.checkout, b.resolved.main, b.name)
            clash = next(((o, p) for o in batch if (p := conflicts(b.resolved.checkout, o.name, b.name)) is not None),
                         None)
        except InputError as error:
            b.fail(str(error))
            continue
        if with_main is not None:
            b.record.append(f"tried alone: it conflicts with {b.resolved.main}")
            land_alone(run, b)
            continue
        if clash is not None:
            b.record.append(f"waited for the next batch: it conflicts with {clash[0].name} in {', '.join(clash[1])}")
            waiting.append(b)
            continue
        batch.append(b)
    waiting += land_batch(run, batch)
    return [b.name for b in waiting]


def land_alone(run: Run, b: Branch) -> None:
    """Land `b` alone, as a run given one branch lands it, and record what happened."""
    try:
        b.landed, b.merged, reuse = alone(run.cwd, b.name, b.task, b.title, run.out)
    except InputError as error:
        b.fail(str(error))
        return
    b.record.append(f"landed alone as {b.merged}, `{b.resolved.check}` "
                    + ("not rerun, its pass recorded on the tip" if reuse else "passing"))


def land_batch(run: Run, batch: list[Branch]) -> list[Branch]:
    """Land `batch` with one run of the place's check (module docstring, Batches): a batch of one alone, and a batch
    whose check fails split in halves, each landed in turn; the branches that wait for the next round."""
    if len(batch) <= 1:
        for b in batch:
            land_alone(run, b)
        return []
    first = batch[0].resolved
    base = _git(first.checkout, "rev-parse", first.main).stdout.strip()
    ready = []
    for b in batch:
        try:
            b.tip = rebased(b.resolved)
        except InputError as error:
            b.fail(str(error))
            continue
        ready.append(b)
    tip, members, waiting = chained(first, base, ready)
    if len(members) <= 1:
        for b in members:
            land_alone(run, b)
        return waiting
    head = members[0].resolved
    label = f"the batch of {len(members)}, {named(members)}"
    _git(head.worktree, "checkout", "--quiet", "--detach", tip)
    failed = ran(head.check, head.worktree / head.place, label, run.out)
    if failed is not None:
        restored(members[0])
        for b in members:
            b.record.append(f"in {label}, `{head.check}` failed at {failed[1]}; the batch was split")
        half = len(members) // 2
        return waiting + land_batch(run, members[:half]) + land_batch(run, members[half:])
    try:
        unmoved(head, base, [(b.name, b.resolved.worktree, b.tip) for b in members])
        if _git(head.worktree, "rev-parse", "HEAD").stdout.strip() != tip:
            raise InputError(f"merged nothing: {short(head.worktree)} moved off the batch while `{head.check}` ran")
        done = _git(head.checkout, "merge", "--ff-only", tip, check=False)
        if done.returncode != 0:
            raise InputError(f"merged nothing: git merge --ff-only of the batch in {short(head.checkout)} failed: "
                             f"{(done.stderr or done.stdout).strip()}")
    except InputError as error:
        restored(members[0])
        for b in members:
            b.fail(str(error))
        return waiting
    for line in done.stderr.splitlines():  # what the hooks said: the closes, or why they did not happen
        print(line, file=run.out)
    merges = _git(head.checkout, "rev-list", "--first-parent", "--reverse", f"{base}..{tip}").stdout.split()
    for b, merge_commit in zip(members, merges, strict=True):
        b.merged = merge_commit[:12]
        b.record.append(f"landed as {b.merged} in {label}, one run of `{head.check}` passing on {tip[:12]}")
    return waiting


def chained(first: Landing, base: str, batch: list[Branch]) -> tuple[str, list[Branch], list[Branch]]:
    """The batch put on a scratch branch over main at `base`, in turn: a merge commit for each branch, as its own
    landing would make it, built by `git merge-tree` and `git commit-tree`, which touch no file, and named by no
    ref; its tip, the branches on it, and each branch that conflicts with those before it, which waits."""
    members, waiting = list(batch), []
    while True:
        tip, clash = base, None
        for b in members:
            tree = _git(first.checkout, "merge-tree", "--write-tree", "--no-messages", tip, b.tip, check=False)
            if tree.returncode != 0 or joins(first.checkout, tip, b.tip, tree.stdout.split()[0]):
                clash = b
                break
            count = len(_git(first.checkout, "rev-list", f"{base}..{b.tip}").stdout.split())
            paragraphs = batch_message(b, members, count, base)
            tip = _git(first.checkout, "commit-tree", tree.stdout.split()[0], "-p", tip, "-p", b.tip,
                       *(arg for p in paragraphs for arg in ("-m", p))).stdout.strip()
        if clash is None:
            return tip, members, waiting
        before = members[:members.index(clash)]
        members.remove(clash)
        clash.record.append(f"waited for the next batch: it conflicts with {named(before)}, merged before it on the "
                            "batch's scratch branch")
        waiting.append(clash)


def joins(checkout: Path, ours: str, theirs: str, result: str) -> bool:
    """Whether the chain's merge of `theirs` joined lines (`joined`), or could not be judged, so the branch waits
    and its next round names why."""
    try:
        return bool(joined(checkout, ours, theirs, result))
    except InputError:
        return True


def restored(b: Branch) -> None:
    """Check `b`'s branch out again in its worktree, which held the batch detached while the check ran; when git
    cannot, as when the check changed a tracked file, the worktree stays detached, and `b`'s record says so."""
    done = _git(b.resolved.worktree, "checkout", "--quiet", b.name, check=False)
    if done.returncode != 0:
        b.record.append(f"left {short(b.resolved.worktree)} detached at the batch: git checkout {b.name} failed: "
                        f"{done.stderr.strip()}")


def exhaustive_tier(run: Run, last: Landing, command: str) -> tuple[bool, str]:
    """Run the place's exhaustive tier once, on main as the run left it, in the worktree of the branch landed last;
    whether it passed, and the line that records it."""
    _git(last.worktree, "checkout", "--quiet", "--detach", last.main)
    on = _git(last.checkout, "rev-parse", "--short=12", last.main).stdout.strip()
    failed = ran(command, last.worktree / last.place, "the exhaustive tier", run.out)
    result = "passed" if failed is None else f"failed at {failed[1]}"
    return failed is None, f"the exhaustive tier, `{command}`, {result} once on {on}, after this run's landings"


def batch_message(b: Branch, members: list[Branch], count: int, base: str) -> list[str]:
    """A batched branch's merge commit's paragraphs, in the form of `message`."""
    plural = "s" if count != 1 else ""
    others = [m.name for m in members if m is not b]
    landed = b.resolved
    return [LANDING_SUBJECT.format(task=b.task, title=b.title),
            f"Lands {b.name}, {count} commit{plural} rebased onto {landed.main} at {base[:12]}, in a batch of "
            f"{len(members)} with {', '.join(others)}; `{landed.check}` passed once for the batch, on the tree of "
            "its last merge commit.",
            trailer_line(TRAILER_KEY, "done", len(TRAILER_KEY))]


def cleared(landed: Landing) -> list[str]:
    """Remove the landed branch's worktree, then the branch, under the lock, so the next merge finds them gone;
    one line for each, saying what was done or kept."""
    removed = _git(landed.checkout, "worktree", "remove", str(landed.worktree), check=False)
    if removed.returncode != 0:
        return [f"kept the worktree {short(landed.worktree)}: {removed.stderr.strip()}"]
    deleted = _git(landed.checkout, "branch", "-d", landed.branch, check=False)
    return [f"removed the worktree {short(landed.worktree)}",
            f"deleted the branch {landed.branch}" if deleted.returncode == 0
            else f"kept the branch {landed.branch}: {deleted.stderr.strip()}"]
