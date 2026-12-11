"""A traced decision's record: its one form, read from a commit's message or a data home writer's note, and
checked wherever it is written.

The form, its keys and their values' forms held in the commit convention (cranepm/cli/commits.py):

    <the prose>

    Objectives:
    - <slug> : <how it bears on this choice>
    Principles:
    - <slug> : <how it bears on this choice>
    Grounds: ...
    Expected: <the answer written before the evidence>
    Alternatives: ...

    Serves         : workspace:<path>@<blob> | <slug>
    Decision       : <take|review> | <kind> | <the choice>
    Task-Status    : done
    Co-Authored-By : <name> <<email>>

A section runs from its label to the next label or blank line. The trailer block is the body's last paragraph,
every line of it a `<Key> : <value>` line, so git's own trailer parser reads it; one traced decision per
commit, so every key there concerns that decision, and no value's free text holds FIELD_SEPARATOR.

The one reader is `read_record`: a commit before its repository's cutover, the first commit in this form,
which the place's marker records (cranepm/cli/places.py CUTOVER_KEY), is read through `translated`, which
reads the older keys (LEGACY_REVIEW_KEY, and Revises and Task-Status wherever the body holds them, unpadded)
and returns the new form, so every other reader sees one form. A repository that records no cutover has not
moved to the form, and each of its commits is read so. On a commit at or after the cutover an older key, or a
key of the set outside the last paragraph, where git reads none, is a finding, never read as legacy.

`check_record` checks a record against its context (`Context`, from a place by `place_context`): the refusals
are its reasons, and a file named that is not on this machine is a note. A choice taken for the human's review
carries its whole trace, every section of RECORD_SECTIONS with a line and a Serves, since the human reviews it
from the record. A body is checked as a record when it makes a claim the check reads (`claims_a_trace`): a
Decision, a statement it Serves or is Settled-by, or, after the cutover, an Objectives or Principles section,
so a statement and a governance version named are checked whether or not a Decision stands beside them. A
body making none of them is checked only for its links and findings, so an untraced small choice costs nothing.
"""

import re
import subprocess
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import NamedTuple

from cranepm.cli.commits import (
    ACCEPTS_KEY, AGENT_KIND, CONFIRMS_KEY, SCOPE_KIND, DECISION_ACTS, DECISION_KEY, FIELD_SEPARATOR, LEGACY_REVIEW_KEY, LINKING_KEYS,
    OBJECTIVES_SECTION, PRINCIPLES_SECTION, RECORD_SECTIONS, REVIEW_ACT, SERVES_KEY, SETTLED_KEY,
    SLUG_LINE_FORM, TRAILER_FORMS, TRAILER_KEY, TRAILER_KEYS, kinds_in, principle_slugs,
    working_principles,
)
from cranepm.cli.datahome import data_home_env
from cranepm.cli.governance import WORKSPACE_PREFIX, statements_in
from cranepm.cli.places import nearest_marker

TRAILER_LINE = re.compile(r"^(?P<key>[A-Za-z][A-Za-z0-9-]*)(?P<pad> *):(?: +(?P<value>.*?))?\s*$")
SECTION_LABEL = re.compile(rf"^(?P<label>{'|'.join(RECORD_SECTIONS)}):\s*(?P<rest>.*)$")
SLUG_LINE = re.compile(r"^- (?P<slug>[a-z0-9]+(?:-[a-z0-9]+)*) +: +(?P<how>\S.*)$")
SLUG = r"[a-z0-9]+(?:-[a-z0-9]+)*"
STATEMENT_VALUE = re.compile(rf"^{WORKSPACE_PREFIX}(?P<path>[^\s@]+)@(?P<blob>[0-9a-f]{{7,40}}) \| (?P<slug>{SLUG})$")
COMMIT = re.compile(r"^[0-9a-fA-F]{7,40}$")
PERSON = re.compile(r"^[^<>]*\S <[^<>\s]+@[^<>\s]+>$")
QUOTE = "> "  # a line of the prose quoting the maintainer's answer, which an Accepts needs
CANONICAL = {key.lower(): key for key in TRAILER_KEYS}
LINKED = {LINKING_KEYS[0]: "replaces", LINKING_KEYS[1]: "confirms", LINKING_KEYS[2]: "accepts"}


@dataclass(frozen=True)
class Record:
    """A decision's record in the one form: its trailers, key and value, in order; each section's lines; and
    the findings its reading made, an older key on a commit read in the new form."""

    trailers: tuple[tuple[str, str], ...] = ()
    sections: Mapping[str, tuple[str, ...]] = field(default_factory=dict)
    findings: tuple[str, ...] = ()

    def values(self, key: str) -> list[str]:
        return [value for k, value in self.trailers if k == key]

    @property
    def reviews(self) -> list[str]:
        """Each Decision taken for the human's review, as its trailer line."""
        return [f"{DECISION_KEY} : {v}" for v in self.values(DECISION_KEY) if v.split(FIELD_SEPARATOR)[0] == REVIEW_ACT]


def body_of(message_lines: list[str]) -> list[str]:
    """A message's body: its lines after the subject's paragraph."""
    lines = list(message_lines)
    while lines and not lines[0].strip():
        lines.pop(0)
    return lines[1:]


def paragraphs(lines: list[str]) -> list[list[str]]:
    found: list[list[str]] = [[]]
    for line in lines:
        if line.strip():
            found[-1].append(line.rstrip())
        elif found[-1]:
            found.append([])
    return [p for p in found if p]


def trailer_block(body: list[str]) -> list[re.Match[str]] | None:
    """The body's trailer block, each line's match: its last paragraph when every line of it is a trailer
    line; None when it is not."""
    found = paragraphs(body)
    if not found:
        return None
    matches = [TRAILER_LINE.match(line) for line in found[-1]]
    return None if any(m is None for m in matches) else [m for m in matches if m is not None]


def sections_of(lines: list[str]) -> dict[str, tuple[str, ...]]:
    """Each labelled section of the prose, its lines: from its label to the next label or blank line."""
    found: dict[str, list[str]] = {}
    current: str | None = None
    for line in lines:
        label = SECTION_LABEL.match(line)
        if label is not None:
            current = label["label"]
            found.setdefault(current, [])
            if label["rest"].strip():
                found[current].append(label["rest"].strip())
        elif not line.strip():
            current = None
        elif current is not None:
            found[current].append(line.rstrip())
    return {k: tuple(v) for k, v in found.items()}


def _key_at(line: str) -> str | None:
    match = TRAILER_LINE.match(line)
    return None if match is None else match["key"]


def parsed(body: list[str]) -> Record:
    """The record a body holds in the new form, with a finding for each older key it holds."""
    block = trailer_block(body)
    lines = [line for line in body if line.strip()]
    outside = len(lines) - (len(block) if block is not None else 0)  # the lines before the trailer block
    findings = []
    for at, line in enumerate(lines):
        key = (_key_at(line) or "").lower()
        if key == LEGACY_REVIEW_KEY.lower():
            findings.append(f"the older key {LEGACY_REVIEW_KEY!r} ({line.strip()!r}); a choice taken for review is "
                            f"'{DECISION_KEY} : {TRAILER_FORMS[DECISION_KEY]}', in the trailer block")
        elif key in CANONICAL and at < outside:
            findings.append(f"the trailer {line.strip()!r} stands outside the message's last paragraph, where git "
                            "reads no trailer; the trailers are one block, the last paragraph")
    trailers = tuple((m["key"], (m["value"] or "").strip()) for m in block or [])
    return Record(trailers, sections_of(body), tuple(findings))


def translated(body: list[str]) -> Record:
    """A record in an older form, before its repository's cutover, returned in the new form: each line anywhere
    in the body whose key is of the set, and each LEGACY_REVIEW_KEY line as a Decision taken for review."""
    trailers = []
    for line in body:
        match = TRAILER_LINE.match(line)
        if match is None:
            continue
        key, value = match["key"].lower(), (match["value"] or "").strip()
        if key == LEGACY_REVIEW_KEY.lower():
            kind, _, choice = value.partition("|")
            trailers.append((DECISION_KEY, FIELD_SEPARATOR.join(p for p in (REVIEW_ACT, kind.strip(), choice.strip()) if p)))
        elif key in CANONICAL:
            trailers.append((CANONICAL[key], value))
    return Record(tuple(trailers), sections_of(body))


def read_record(body: list[str], legacy: bool) -> Record:
    """The one reader: a body's record in the new form, through `translated` for a commit before its
    repository's cutover."""
    return translated(body) if legacy else parsed(body)


class Governance(NamedTuple):
    """A GOVERNANCE.md as a record finds it at the blob it names: the statements' slugs, whether that blob is the
    file as committed, and whether the file holds uncommitted changes."""

    slugs: frozenset[str]
    committed: bool
    dirty: bool


@dataclass(frozen=True)
class Context:
    """What a record is checked against: the kinds and the principles' slugs (None: the slugs go
    unchecked), whether the commit is before its repository's cutover, whether a name is a commit of the
    repository, and the state of a GOVERNANCE.md given its path in the workspace and the blob a record names
    (None when it is not on this machine)."""

    kinds: frozenset[str] = frozenset()
    principles: frozenset[str] | None = None
    legacy: bool = False
    known_commit: Callable[[str], bool] | None = None
    governance: Callable[[str, str], Governance | None] | None = None
    adds_task: bool = False  # the record is the note of a task added, `cranepm add task` or its data home commit


def _fields(value: str, count: int) -> list[str] | None:
    parts = value.split(FIELD_SEPARATOR)
    return parts if len(parts) == count and all(p.strip() == p and p for p in parts) else None


def _links(body: list[str], context: Context) -> list[str]:
    """Every reason a Revises, Confirms or Accepts trailer breaks its form or names no commit on the repository's
    main branch: each one in the trailer block, and, before the cutover, each one the body holds."""
    if context.legacy:
        matches = [m for m in map(TRAILER_LINE.match, body) if m is not None]
    else:
        matches = trailer_block(body) or []
    reasons = []
    for match in matches:
        raw, value = match["key"], (match["value"] or "").strip()
        key = CANONICAL.get(raw.lower(), "")
        if key not in LINKING_KEYS:
            continue
        if raw != key:
            reasons.append(f"write the trailer key as {key!r}, not {raw!r}")
        parts = _fields(value, 2)
        if parts is None or not COMMIT.match(parts[0]):
            reasons.append(f"the trailer '{raw}: {value}' is not '{key} : {TRAILER_FORMS[key]}', "
                           "the commit a hash of at least 7 hex digits")
        elif context.known_commit is not None and not context.known_commit(parts[0]):
            reasons.append(f"{key} names {parts[0]!r}, which is no commit on this repository's main branch; "
                           f"name the commit main holds the decision this one {LINKED[key]} in")
    return reasons


def _value_problem(key: str, value: str, context: Context) -> str | None:
    form = f"'{key} : {TRAILER_FORMS[key]}'"
    if key in (SERVES_KEY, SETTLED_KEY):
        return None if STATEMENT_VALUE.match(value) else f"the trailer '{key} : {value}' is not {form}"
    if key == DECISION_KEY:
        parts = _fields(value, 3)
        if parts is None or parts[0] not in DECISION_ACTS:
            return f"the trailer '{key} : {value}' is not {form}, whose choice holds no '{FIELD_SEPARATOR.strip()}'"
        if parts[1] != AGENT_KIND and parts[1] not in context.kinds:
            return (f"the kind {parts[1]!r} is none of {AGENT_KIND!r} and the human's kinds: "
                    f"{', '.join(sorted(context.kinds))}")
        return None
    if key in LINKING_KEYS or key == TRAILER_KEY:
        return None  # checked by _links, and by the convention's own check (cranepm/cli/commits.py)
    if key == "Claude-Session":
        return None if value and " " not in value else f"the trailer '{key} : {value}' is not {form}"
    return None if PERSON.match(value) else f"the trailer '{key} : {value}' is not {form}"


def _slug_lines(record: Record, section: str) -> tuple[list[str], list[str]]:
    slugs, reasons = [], []
    for line in record.sections.get(section, ()):
        if line.startswith((" ", "\t")):
            continue  # a wrapped line continues the one before
        match = SLUG_LINE.match(line)
        if match is None:
            reasons.append(f"the {section} line {line!r} is not '{SLUG_LINE_FORM}'")
        else:
            slugs.append(match["slug"])
    return slugs, reasons


def claims_a_trace(record: Record, legacy: bool) -> bool:
    """Whether a record makes a claim the check reads: a Decision, a Confirms, which records a re-trace, or a
    statement it Serves or is Settled-by, in its trailer block, or, read in the new form, an Objectives or Principles
    section. A body making none is an untraced small choice. Before the cutover only the trailer block claims, since
    an older record's sections are prose in another form."""
    return (any(record.values(key) for key in (DECISION_KEY, CONFIRMS_KEY, SERVES_KEY, SETTLED_KEY))
            or not legacy and any(section in record.sections for section in (OBJECTIVES_SECTION, PRINCIPLES_SECTION)))


def check_record(body: list[str], context: Context) -> tuple[list[str], list[str]]:
    """Every reason the body's decision record breaks its form, and every note on it, such as a file named
    that is not on this machine."""
    record = read_record(body, context.legacy)
    reasons = [] if context.legacy else list(record.findings)
    reasons += _links(body, context)
    new = parsed(body)
    if not claims_a_trace(new, context.legacy):
        return reasons, []
    notes: list[str] = []
    for key, value in new.trailers:
        if key not in TRAILER_KEYS:
            proper = CANONICAL.get(key.lower())
            reasons.append(f"write the trailer key as {proper!r}, not {key!r}" if proper else
                           f"the trailer key {key!r} is none of: {', '.join(TRAILER_KEYS)}")
            continue
        problem = _value_problem(key, value, context)
        if problem:
            reasons.append(problem)
    decisions = new.values(DECISION_KEY)
    if len(decisions) > 1:
        reasons.append(f"{len(decisions)} {DECISION_KEY} trailers; one traced decision per commit")
    objectives, wrong = _slug_lines(new, OBJECTIVES_SECTION)
    principles, more = _slug_lines(new, PRINCIPLES_SECTION)
    reasons += wrong + more
    if context.principles is not None:
        reasons += [f"the principle {slug!r} is in neither the working principles nor the place's principles brief"
                    for slug in principles if slug not in context.principles]
    statements = {key: [m for m in map(STATEMENT_VALUE.match, new.values(key)) if m is not None]
                  for key in (SERVES_KEY, SETTLED_KEY)}
    if new.values(SETTLED_KEY) and not new.values(SERVES_KEY):
        reasons.append(f"a {SETTLED_KEY} with no {SERVES_KEY}: the trace climbs from the statement it serves in the "
                       "task's own project")
    for match in statements[SERVES_KEY]:
        if match["slug"] not in objectives:
            reasons.append(f"{SERVES_KEY} names {match['slug']!r}, which is not among the {OBJECTIVES_SECTION}")
    act, kind = (decisions[0].split(FIELD_SEPARATOR) + ["", ""])[:2] if decisions else ("", "")
    lacking = [section for section in RECORD_SECTIONS if not new.sections.get(section)]
    lacking += [] if new.values(SERVES_KEY) else [f"the statement it {SERVES_KEY}"]
    if act == REVIEW_ACT and lacking:
        reasons.append(f"a choice taken for review carries its whole trace, each of {', '.join(RECORD_SECTIONS)} "
                       f"and the statement it {SERVES_KEY}; it lacks {', '.join(lacking)}")
    if new.values(CONFIRMS_KEY) and lacking:
        reasons.append(f"a {CONFIRMS_KEY} records the independent re-trace that reached the same outcome, so it carries "
                       f"that trace, each of {', '.join(RECORD_SECTIONS)} and the statement it {SERVES_KEY}; it lacks "
                       f"{', '.join(lacking)}")
    if act == REVIEW_ACT and kind == AGENT_KIND:
        reasons.append(f"a choice of kind {AGENT_KIND!r} is the agent's, taken, never marked for review")
    if act == REVIEW_ACT and kind == SCOPE_KIND and context.adds_task:
        reasons.append(f"a task added serves an existing objective of its project, so adding it is the agent's, taken, "
                       f"never marked for review: the kind {SCOPE_KIND!r} is a new objective, or cancelling or deferring "
                       f"work. Record it '{DECISION_KEY} : take | {SCOPE_KIND} | <the task added>'; a task the found-work "
                       "check holds waits for the maintainer through the run's record (method/found-work.md)")
    if new.values(ACCEPTS_KEY) and not any(line.startswith(QUOTE) for line in body):
        reasons.append(f"an {ACCEPTS_KEY} is written in a commit whose prose quotes the maintainer's answer, "
                       f"a line starting {QUOTE!r}")
    known: set[str] = set()
    every_read = True
    for key, matches in statements.items():
        for match in matches:
            state = context.governance(match["path"], match["blob"]) if context.governance is not None else None
            if state is None:
                every_read = False
                notes.append(f"{key} names {WORKSPACE_PREFIX}{match['path']}, which is not on this machine; "
                             "its statement and blob are unchecked")
                continue
            known |= state.slugs
            if match["slug"] not in state.slugs:
                reasons.append(f"{key} names {match['slug']!r}, which is no statement of {match['path']}")
            if state.dirty:
                reasons.append(f"{key} names {match['path']}, which holds uncommitted changes; commit it first")
            elif not state.committed:
                reasons.append(f"{key} names {match['path']} at {match['blob']}, which is not the file as committed")
    if every_read and any(statements.values()):
        reasons += [f"the objective {slug!r} is no statement of the governance {SERVES_KEY} or {SETTLED_KEY} names"
                    for slug in objectives if slug not in known]
    return reasons, notes


def _git(folder: Path, *args: str, env: Mapping[str, str] | None = None) -> str | None:
    done = subprocess.run(["git", "-C", str(folder), *args], capture_output=True, text=True, env=env)
    return done.stdout.strip() if done.returncode == 0 else None


def governance_state(workspace: Path | None, held: bool = False) -> Callable[[str, str], Governance | None]:
    """The state of a GOVERNANCE.md named by its path in `workspace` and a blob, as its own repository holds it:
    the blob is the file as committed when it is the file at HEAD. With `held`, for a commit checked again after
    it was made, the blob is the file as committed when the path has held it in the repository's history, its
    slugs are that version's and the file's changes since are not the record's. Its git runs without the variables
    git sets for the repository a hook runs in (`data_home_env`): a linked worktree's GIT_DIR would put another
    repository's index in place of the governance's own."""
    def state(path: str, blob: str) -> Governance | None:
        if workspace is None:
            return None
        env = data_home_env()
        file = (workspace.expanduser() / path).resolve()
        if not file.is_file():
            return None
        top = _git(file.parent, "rev-parse", "--show-toplevel", env=env)
        if top is None:
            return Governance(frozenset(statements_in(file.read_text())), False, False)
        repo = Path(top)
        within = file.relative_to(repo.resolve()).as_posix()
        if held:
            full = _git(repo, "rev-parse", "--verify", "--quiet", f"{blob}^{{blob}}", env=env)
            held_by = full and _git(repo, "log", "--all", "--format=%h", f"--find-object={full}", "--", within, env=env)
            text = _git(repo, "cat-file", "blob", full, env=env) if held_by and full else None
            return Governance(frozenset(statements_in(text or file.read_text())), bool(held_by), False)
        at_head = _git(repo, "rev-parse", "--verify", "--quiet", f"HEAD:{within}", env=env) or ""
        dirty = bool(_git(repo, "status", "--porcelain", "--", within, env=env))
        return Governance(frozenset(statements_in(file.read_text())), at_head.startswith(blob), dirty)
    return state


def cutover_of(folder: Path) -> str | None:
    """The cutover the marker of the place holding `folder` records, if any."""
    found = nearest_marker(folder.resolve())
    return None if found is None else found[1].cutover


def before_cutover(repo: Path, commit: str, cutover: str | None) -> bool:
    """Whether `commit` is read in the older form: its repository records no cutover, or the commit comes
    before the cutover. A cutover that names no commit of the repository puts every commit in the new form."""
    if cutover is None:
        return True
    full = _git(repo, "rev-parse", "--verify", "--quiet", f"{cutover}^{{commit}}")
    if full is None:
        return False
    sha = _git(repo, "rev-parse", "--verify", "--quiet", f"{commit}^{{commit}}")
    return sha != full and subprocess.run(["git", "-C", str(repo), "merge-base", "--is-ancestor", commit, full],
                                          capture_output=True).returncode == 0


class Forms(NamedTuple):
    """The commits reachable from a tip split by the form they are read in, each as the arguments of a `git log`
    that lists them, or None where there are none: `older` before the cutover, `new` at and after it."""

    older: list[str] | None
    new: list[str] | None


def forms(repo: Path, tip: str, cutover: str | None) -> Forms:
    """The commits reachable from `tip` in the older form and in the new, by `before_cutover`'s rule, in two git
    calls whatever the history's length: no cutover puts every commit in the older form, a cutover naming no
    commit of the repository every commit in the new, and otherwise the older form holds the cutover's ancestors
    and the new form every other commit."""
    if cutover is None:
        return Forms([tip], None)
    full = _git(repo, "rev-parse", "--verify", "--quiet", f"{cutover}^{{commit}}")
    if full is None:
        return Forms(None, [tip])
    parents = (_git(repo, "rev-list", "--parents", "-n", "1", full) or "").split()[1:]
    return Forms(parents or None, [tip, "--not", *parents])


def place_context(folder: Path, workspace: Path | None, known_commit: Callable[[str], bool] | None,
                  legacy: bool | None = None, held: bool = False, also: Path | None = None) -> Context:
    """The context a record written in the place holding `folder` is checked against: the working
    principles' kinds and slugs with those of the principles brief its marker names, and of the one the
    marker of the place holding `also` names, and the marker's cutover; `legacy`, when given, says whether
    the commit is before the cutover, and otherwise a record being written is before it only when the
    repository records none; `held` checks a commit again after it was made (`governance_state`)."""
    text = working_principles().read_text()
    kinds, slugs = kinds_in(text), principle_slugs(text)
    found = nearest_marker(folder.resolve())
    cutover = None if found is None else found[1].cutover
    for marked in (found, None if also is None else nearest_marker(also.resolve())):
        if marked is None or not marked[1].principles:
            continue
        brief = marked[0] / marked[1].principles
        if brief.is_file():
            kinds |= kinds_in(brief.read_text())
            slugs |= principle_slugs(brief.read_text())
    return Context(frozenset(kinds), frozenset(slugs), cutover is None if legacy is None else legacy, known_commit,
                   governance_state(workspace, held))


def check_note(note: str, home: Path, workspace: Path | None, known_commit: Callable[[str], bool] | None,
               session: Path | None = None, adds_task: bool = False) -> tuple[list[str], list[str]]:
    """A data home writer's note checked as the body of its commit in the data home `home`, the principles brief
    of the place the writer runs in, `session`, known beside the working principles; `adds_task` for the note of a
    task `cranepm add` adds."""
    context = place_context(home, workspace, known_commit, also=session)
    return check_record(note.splitlines(), replace(context, adds_task=adds_task))
