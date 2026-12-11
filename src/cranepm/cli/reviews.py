"""`cranepm reviews [<project>]`: every choice taken for the maintainer's review in a project's work that no later
decision has answered, one row for each node whose records await review, its records beneath it, so a review sitting
reads each task's choices at once and answers a row by one Accepts or Revises commit naming each record beneath it in
its repository. A choice is gone from the list once an Accepts keeps it, a Revises replaces it, or a Confirms records an
independent re-trace that reached the same outcome (ANSWERING); its mark stays in its record. A Revises also records
a choice overtaken, its task done or cancelled and its content since replaced, and a re-trace finding a choice was the
agent's all along, a correcting decision taken as the agent's.

It reads the main branch (report.py's MAIN_BRANCHES, else HEAD) of each repository the project's work is committed
in: the repository of each of its places on this machine, each read once however many places it holds, and the
data home, whose writers' notes carry the decisions about the plan's tasks, such as a scope review. Of each, it reads the
commits in the decision record's form, at and after the repository's cutover (decisions.py `forms`), through the
one reader (decisions.py `read_record`). A commit's Decision of act `review` waits when its subject names a node of
the project, the project itself or a group or task whose nearest project it is, and no trailer of ANSWERING in the
same repository names its commit, a hash of at least 7 hex digits matched as a prefix of the commit's own. A row
lists every record of its node still waiting, each with its repository, commit, kind and choice, and is gone from the
list once none is. A review on a commit whose subject names no node of the plan is listed apart, since no project
can claim it.

Records in the older form, before a repository's cutover, are counted and not listed: the older form has no Accepts,
so nothing in git says which of them the maintainer answered; their review ran at the review sittings.
"""

import subprocess
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path

from cranepm import TECHNICAL_NAME
from cranepm.cli.brief import rows
from cranepm.cli.commits import (
    ACCEPTS_KEY, CONFIRMS_KEY, DECISION_KEY, FIELD_SEPARATOR, REVIEW_ACT, REVISES_KEY, SUBJECT,
)
from cranepm.cli.datahome import read_data_home
from cranepm.cli.decisions import cutover_of, forms, read_record
from cranepm.cli.inputs import InputError, short
from cranepm.cli.places import nearest_marker
from cranepm.cli.report import main_branch
from cranepm.domain.model import State

UNCLAIMED = "NAMING NO NODE OF THE PLAN"  # the heading of the reviews no project can claim
RECORD_INDENT = "    "  # a record's line beneath its row
REVIEWS_COMMAND = TECHNICAL_NAME + " reviews {id}"  # the list of a project's choices awaiting review
ANSWERING = (ACCEPTS_KEY, REVISES_KEY, CONFIRMS_KEY)  # the trailers that take a choice off the list, naming its commit


@dataclass(frozen=True)
class Review:
    """A choice taken for review: the folder name of its repository, its commit, in full, the node its commit's
    subject names, its kind and choice."""

    repository: str
    commit: str
    node: str
    kind: str
    choice: str


@dataclass(frozen=True)
class Read:
    """What one repository gave: where and what was read, the reviews in the new form, the commits its trailers of
    ANSWERING name, and the count of the project's reviews in the older form."""

    line: str
    reviews: tuple[Review, ...]
    answered: tuple[str, ...]
    older: int


def _git(repo: Path, *args: str) -> str:
    done = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True)
    if done.returncode != 0:
        raise InputError(f"{short(repo)}: git {' '.join(args)} failed: {done.stderr.strip()}")
    return done.stdout


def _top(folder: Path) -> Path | None:
    done = subprocess.run(["git", "-C", str(folder), "rev-parse", "--show-toplevel"], capture_output=True, text=True)
    return Path(done.stdout.strip()).resolve() if done.returncode == 0 else None


def _commits(repo: Path, revisions: list[str]) -> list[tuple[str, str | None, list[str]]]:
    """Each commit the revisions list: its full hash, the id its subject names (None when it names none) and its
    body."""
    text = _git(repo, "log", "--format=%H%x1f%s%x1f%b%x1e", *revisions)
    found = []
    for entry in text.split("\x1e"):
        parts = entry.strip("\n").split("\x1f")
        if len(parts) == 3:
            match = SUBJECT.match(parts[1].strip())
            found.append((parts[0].strip(), None if match is None else match["id"], parts[2].splitlines()))
    return found


def _reviews(repository: str, commit: str, node: str | None, body: list[str], legacy: bool) -> list[Review]:
    found = []
    for value in read_record(body, legacy).values(DECISION_KEY):
        act, _, rest = value.partition(FIELD_SEPARATOR)
        kind, _, choice = rest.partition(FIELD_SEPARATOR)
        if act == REVIEW_ACT:
            found.append(Review(repository, commit, node or "", kind, choice))
    return found


def read_repository(top: Path, claims: set[str]) -> Read:
    """The reviews of the repository at `top` whose subjects name a node of `claims`, or none of the plan's, and
    every commit its trailers of ANSWERING name."""
    branch = main_branch(top) or "HEAD"
    cutover = cutover_of(top)
    split = forms(top, branch, cutover)
    older = 0
    if split.older is not None:
        older = sum(len(_reviews(top.name, c, n, b, True)) for c, n, b in _commits(top, split.older) if n in claims)
    reviews: list[Review] = []
    answered: list[str] = []
    for commit, node, body in _commits(top, split.new) if split.new is not None else []:
        reviews += _reviews(top.name, commit, node, body, False)
        record = read_record(body, False)
        answered += [v.split(FIELD_SEPARATOR)[0].lower() for key in ANSWERING for v in record.values(key)]
    if cutover is None:
        line = f"{short(top)}, {branch}: records no cutover, so every commit is in the older form"
    else:
        line = f"{short(top)}, {branch}, from the cutover {cutover[:7]}"
    return Read(line, tuple(reviews), tuple(answered), older)


def marked(tops: list[Path], ident: str) -> int:
    """How many choices the commits naming the node `ident` took for review, on the main branch of each repository
    of `tops`, in either form, whether or not a later decision answered them; the repositories are read at once."""

    def one(top: Path) -> int:
        split = forms(top, main_branch(top) or "HEAD", cutover_of(top))
        return sum(len(_reviews(top.name, commit, node, body, legacy))
                   for legacy, revisions in ((True, split.older), (False, split.new)) if revisions is not None
                   for commit, node, body in _commits(top, ["--fixed-strings", f"--grep=({ident})", *revisions])
                   if node == ident)

    with ThreadPoolExecutor() as pool:
        return sum(pool.map(one, tops))


def repositories(state: State, project: str, workspace: Path | None, home: Path) -> tuple[list[Path], list[str]]:
    """The repository of each place of `project` on this machine, then the data home's, each once; and a note for
    each place not on this machine."""
    found: list[Path] = []
    notes: list[str] = []
    places = next(p for p in state.projects if p.id == project).places
    for place in places:
        top = None if workspace is None else _top(workspace.expanduser() / place)
        if top is None:
            notes.append(f"{place}: not on this machine, so unread")
        elif top not in found:
            found.append(top)
    data = _top(home)
    if data is not None and data not in found:
        found.append(data)
    return found, notes


def project_here(folder: Path) -> str:
    """The project of the place holding `folder`."""
    marked = nearest_marker(folder.resolve())
    if marked is None or marked[1].project is None:
        raise InputError(f"{short(folder)} is in no place of a project; give the project's id")
    return marked[1].project


def _record(review: Review) -> str:
    """One record beneath a row: its repository, short commit, kind and choice."""
    return f"{RECORD_INDENT}{review.repository}  {review.commit[:7]}  {review.kind}{FIELD_SEPARATOR}{review.choice}"


def reviews(home: Path, project: str, workspace: Path | None) -> str:
    """The list of choices awaiting review in `project`'s work, as text: a row for each node, its records beneath."""
    state = read_data_home(home)
    titles = {p.id: p.title for p in state.projects}
    if project not in titles:
        raise InputError(f"{project} is not a project in the data home")
    plan = set(titles) | set(state.project_of)
    named = titles | {g.id: g.title for g in state.groups} | {t.id: t.title for t in state.tasks}
    claims = {project} | {node for node, nearest in state.project_of.items() if nearest == project}
    tops, notes = repositories(state, project, workspace, home)
    reads = [read_repository(top, claims) for top in tops]
    waiting: dict[str, list[Review]] = defaultdict(list)  # each node's row, in the order its first record is read
    unclaimed: list[Review] = []
    for read in reads:
        for review in read.reviews:
            if any(review.commit.startswith(name) for name in read.answered):
                continue
            if review.node in claims:
                waiting[review.node].append(review)
            elif review.node not in plan:
                unclaimed.append(review)
    count = sum(len(v) for v in waiting.values())
    older = sum(r.older for r in reads)
    read_lines = [r.line for r in reads] + notes or ["no repository on this machine"]
    lines = [f"{project}  choices awaiting review",
             *rows([("Project", titles[project]), ("Read", read_lines[0]),
                    ("Older", f"{older} marked for review before a cutover, in the older form, which no Accepts "
                              "answers; not listed"),
                    ("Waiting", f"{count} in {len(waiting)} {'node' if len(waiting) == 1 else 'nodes'}, a row each, "
                                "its records beneath")])]
    lines[3:3] = [f"{' ' * len('Waiting')}   {line}" for line in read_lines[1:]]  # under Read, its value's column
    if waiting:
        lines.append("")
    for node, records in waiting.items():
        lines += [f"- {node}  {named[node]}", *map(_record, records)]
    if unclaimed:
        lines += ["", f"{UNCLAIMED} ({len(unclaimed)})",
                  *(f"- {r.commit[:7]}  {r.node or 'none'}  {r.kind}{FIELD_SEPARATOR}{r.choice}" for r in unclaimed)]
    return "\n".join(lines) + "\n"
