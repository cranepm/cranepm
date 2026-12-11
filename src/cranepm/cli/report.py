"""`cranepm report <id>`: a worker's report on a task, assembled from what git holds, so the worker adds only
where the work stopped and why, if it stopped.

Run in the repository the work is committed in, a place of the task's project or a worktree of one, it
reads the branch HEAD is on and the commits on it past the base: the base given (`--base`), else the
repository's main branch (MAIN_BRANCHES, the first that exists), or, when HEAD is on that branch, its
upstream. Of those commits it lists the ones whose subject names the task by the commit convention
(cranepm/cli/commits.py), then each commit's choices taken for the human's review, its Decision trailers
of act `review`, read through the decision record's one reader (cranepm/cli/decisions.py `read_record`), so
a commit before its repository's cutover gives its older Marked-for-review lines in the same form, with the
findings of an older key on a commit after it, and then the other commits, which name another task or none. It says whether the working tree holds
uncommitted changes, and gives the checks' recorded result.

A check records its result with `cranepm record-check <name>` once it has passed (`record`): a git note on
HEAD under CHECKS_REF, naming the check, the time and whether the working tree it checked held uncommitted
changes, so the result stays with the commit it was run on and is never a claim copied by hand. A pass recorded
on a tree with no uncommitted change checked the commit itself (`recorded_pass`), whichever worktree ran it,
and `cranepm merge` reuses it rather than rerun (cranepm/cli/merge.py); a pass on uncommitted changes checked
one worktree's tree, and names that worktree (`ran_in`). Every worktree of a repository shares its notes, so a
record replaces only the same check's earlier record from the same tree, and two worktrees recording on one
commit each keep theirs. The report gives the passes on HEAD that are this worktree's, a pass on the commit
itself or one on this worktree's changes, or, when HEAD has none, says so and gives the nearest commit back that
has one; it gives no pass of another worktree, nor one on changes recorded before passes named their worktree,
since such a pass checked a tree this branch never held. A check that failed records nothing, so its absence is what the
report shows.

A run of `cranepm merge` given several branches records what it did with each, its batches' sizes, the conflicts
that made it wait and the failures, as a git note under LANDINGS_REF (`record_landing`): on the merge commit that
landed it, or else on the branch's tip. The report gives those notes, on HEAD and on each commit naming the task,
under LANDINGS.
"""

import subprocess
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

from cranepm import TECHNICAL_NAME
from cranepm.cli.brief import rows
from cranepm.cli.commits import SUBJECT
from cranepm.cli.decisions import before_cutover, cutover_of, read_record
from cranepm.cli.inputs import InputError, short

CHECKS_REF = "checks"  # the notes ref, refs/notes/checks, a check's recorded result lives under
LANDINGS_REF = "landings"  # the notes ref, refs/notes/landings, a batch merge's record of each branch lives under
MAIN_BRANCHES = ("main", "master")
RECORD_COMMAND = TECHNICAL_NAME + " record-check <name>"
DIRTY = ", on a working tree with uncommitted changes"  # a recorded pass's mark that the tree checked was not HEAD's
IN_WORKTREE = ", in the worktree "  # after DIRTY, the worktree whose tree was checked, the rest of the line


def _git(repo: Path, *args: str, check: bool = True) -> str:
    done = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True)
    if check and done.returncode != 0:
        raise InputError(f"{short(repo)}: git {' '.join(args)} failed: {done.stderr.strip()}")
    return done.stdout if done.returncode == 0 else ""


def _top(repo: Path) -> Path:
    top = subprocess.run(["git", "-C", str(repo), "rev-parse", "--show-toplevel"], capture_output=True, text=True)
    if top.returncode != 0:
        raise InputError(f"{short(repo)} is not in a git repository; run the report where the work is committed")
    return Path(top.stdout.strip())


def record(repo: Path, check: str, now: datetime | None = None) -> str:
    """Record on HEAD that `check` passed now, as a note under CHECKS_REF, kept beside any other check's note
    there; what was recorded, as one line."""
    top = _top(repo)
    when = (now or datetime.now(timezone.utc)).astimezone(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    dirty = bool(_git(top, "status", "--porcelain").strip())
    line = f"{check} passed {when}" + (f"{DIRTY}{IN_WORKTREE}{top.resolve()}" if dirty else "")
    kept = [n for n in _git(top, "notes", f"--ref={CHECKS_REF}", "show", "HEAD", check=False).splitlines()
            if n.strip() and not (n.startswith(f"{check} passed ") and ran_in(n) == ran_in(line))]
    _git(top, "notes", f"--ref={CHECKS_REF}", "add", "-f", "-m", "\n".join([*kept, line]), "HEAD")
    sha = _git(top, "rev-parse", "--short", "HEAD").strip()
    return f"recorded on {sha}: {line}"


def ran_in(line: str) -> str | None:
    """The worktree a recorded pass on uncommitted changes names; None for a pass on the commit itself, and "" for
    a pass on changes recorded before passes named their worktree."""
    if DIRTY not in line:
        return None
    return line.split(IN_WORKTREE, 1)[1] if IN_WORKTREE in line else ""


def _here(note: str, top: Path) -> list[str]:
    """The lines of `note` that are passes of the worktree at `top`: on the commit itself, or on its own changes,
    each as the report shows it, with the worktree from ~."""
    shown = []
    for line in filter(str.strip, note.splitlines()):
        where = ran_in(line)
        if where is None:
            shown.append(line)
        elif where and Path(where).resolve() == top.resolve():
            shown.append(line.removesuffix(where) + short(where))
    return shown


def recorded_pass(repo: Path, check: str, commit: str) -> str | None:
    """The note line recording that `check` passed on `commit` itself, a working tree with no uncommitted change,
    so the tree it checked is the commit's; None when no such pass is recorded there."""
    notes = _git(repo, "notes", f"--ref={CHECKS_REF}", "show", commit, check=False).splitlines()
    return next((n for n in notes if n.startswith(f"{check} passed ") and DIRTY not in n), None)


def record_landing(repo: Path, commit: str, lines: list[str]) -> None:
    """Add `lines` to the note under LANDINGS_REF on `commit`, after any lines it holds."""
    kept = _git(repo, "notes", f"--ref={LANDINGS_REF}", "show", commit, check=False).splitlines()
    _git(repo, "notes", f"--ref={LANDINGS_REF}", "add", "-f", "-m", "\n".join([*kept, *lines]), commit)


def landings(repo: Path, commits: list[str]) -> list[str]:
    """The lines of each of `commits`' notes under LANDINGS_REF, each after its commit's sha."""
    return [f"- {sha}  {line}" for sha in commits
            for line in _git(repo, "notes", f"--ref={LANDINGS_REF}", "show", sha, check=False).splitlines()
            if line.strip()]


@dataclass(frozen=True)
class Commit:
    sha: str
    subject: str
    body: str
    note: str

    @property
    def task(self) -> str | None:
        match = SUBJECT.match(self.subject)
        return None if match is None else match["id"]



def main_branch(top: Path) -> str | None:
    """The repository's main branch: the first of MAIN_BRANCHES it holds, or None when it holds neither."""
    return next((b for b in MAIN_BRANCHES if _git(top, "rev-parse", "--verify", "--quiet", f"refs/heads/{b}",
                                                  check=False).strip()), None)


def _base(top: Path, branch: str, given: str | None) -> str:
    if given is not None:
        return given
    main = main_branch(top)
    if main is not None and main != branch:
        return main
    upstream = _git(top, "rev-parse", "--abbrev-ref", "--symbolic-full-name", "@{upstream}", check=False).strip()
    if upstream:
        return upstream
    raise InputError(f"HEAD is on {branch}, with no main branch or upstream to count its commits from; give --base")


def _commits(top: Path, *revisions: str) -> list[Commit]:
    text = _git(top, "log", f"--notes={CHECKS_REF}", "--format=%h%x1f%s%x1f%b%x1f%N%x1e", *revisions)
    found = []
    for record_text in text.split("\x1e"):
        parts = record_text.strip("\n").split("\x1f")
        if len(parts) == 4:
            found.append(Commit(*(p.strip() for p in parts)))
    return found


def report(repo: Path, task: str, base: str | None = None) -> str:
    """The report on `task` from the repository at `repo`, as text."""
    top = _top(repo)
    branch = _git(top, "rev-parse", "--abbrev-ref", "HEAD").strip()
    since = _base(top, branch, base)
    ahead = _commits(top, f"{since}..HEAD")
    naming = [c for c in ahead if c.task == task]
    others = [c for c in ahead if c.task != task]
    changed = [line for line in _git(top, "status", "--porcelain").splitlines() if line.strip()]
    head = _commits(top, "-1")[0]
    if _here(head.note, top):
        checks = [f"{line} (HEAD, {head.sha})" for line in _here(head.note, top)]
    else:
        back = next(((i, c) for i, c in enumerate(_commits(top, "-50", "HEAD")) if _here(c.note, top)), None)
        checks = [f"none recorded on HEAD ({head.sha}); {RECORD_COMMAND} records one"]
        if back is not None:
            checks += [f"{line} ({back[1].sha}, {back[0]} commits before HEAD)" for line in _here(back[1].note, top)]
    lines = [f"{task}  report from git",
             *rows([("Place", short(top)), ("Branch", f"{branch}, {len(ahead)} commits past {since}"),
                    ("Tree", f"{len(changed)} paths with uncommitted changes" if changed else "clean"),
                    ("Checks", checks[0])]),
             *(f"{' ' * len('Checks')}   {line}" for line in checks[1:])]
    lines += ["", f"COMMITS NAMING {task}", *([f"- {c.sha}  {c.subject}" for c in naming] or ["none"])]
    cutover = cutover_of(top)
    records = [(c, read_record(c.body.splitlines(), before_cutover(top, c.sha, cutover))) for c in ahead]
    reviews = [f"- {c.sha}  {line}" for c, r in records for line in r.reviews]
    lines += ["", "MARKED FOR REVIEW", *(reviews or ["none"])]
    findings = [f"- {c.sha}  {finding}" for c, r in records for finding in r.findings]
    if findings:
        lines += ["", "FINDINGS", *findings]
    landed = landings(top, list(dict.fromkeys([head.sha, *(c.sha for c in naming)])))
    if landed:
        lines += ["", "LANDINGS", *landed]
    if others:
        lines += ["", "OTHER COMMITS", *(f"- {c.sha}  {c.subject}" for c in others)]
    return "\n".join(lines) + "\n"
