"""The governance interview: a project's purpose, intent and objectives, drafted top down with the
person who holds the project, and written as its GOVERNANCE.md in the form cranepm/cli/governance.py
reads.

The person drafts the statements with their agent, in chat, and the agent hands them over as answers
(JSON), `draft_from_answers`, in the form ANSWERS_FORM states, which `--help` prints for the agent.
`--answers` takes the JSON
itself or a file holding it (`answers_source`); the governance skill writes the file in CranePM's
drafts folder (cranepm/cli/drafts.py) and names it, so the one command that checks or writes it is a
plain `cranepm` command, which a rule allowing `cranepm` commands lets run without asking. The commands
that take answers print the draft and its gaps and write nothing until they are told the draft is settled (`--settled`), so an
agent shows the person the draft first and writes it on their yes. Every GOVERNANCE.md is drafted with
an agent: the governance skill in Claude Code, or another agent tool's agent, which hands its settled
draft over in this form, a project's to `cranepm governance` and the root's to `cranepm init`.

GOVERNANCE.md holds the statements alone. What each statement serves is checked while drafting, and
printed as the trace, each intent with the purposes it pursues and each objective with the intents it
shows working, for the commit that records the governance to carry: `cranepm init` puts it in the data
home's first commit, and `cranepm governance` prints it for the commit that adds the file.

The rule: a title; at least one statement at each level, since a project states all three; each
slug lowercase letters and digits joined by hyphens, unique across the three levels, so a task's
citation names one statement; each objective with its check, since without one nobody can say
whether it holds; each `pursues` naming a purpose, each `shows` an intent. A gap is reported, never
refused: a purpose no intent pursues, an intent no objective shows working, an
objective that shows more than one intent, since its check could not say which broke, or a
statement that names nothing above it while the level above holds more than one. A statement that
names nothing above it, under a level of one statement, serves that one.

A revision is drafted the same way, whole, as the file is to read after it, and checked by the same
rule, with one more: a slug retired by an earlier revision is never reused for another statement, since tasks
may cite it, and comes back only as the statement it was (`revision_problems`). Its trace, for the commit that records it, names each statement new or changed
since the file's last version, by its text, its check or its level, with what it serves, and each slug
the revision retires (`revision_trace`); cranepm/cli/revise.py reads the file's history and commits it.

The interview reads no repository: gathering a project's evidence and putting it to the person is
the work of the agent that runs the interview, the governance skill.
"""

import json
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from cranepm.cli.governance import OPEN_QUESTIONS, statements_in
from cranepm.cli.inputs import InputError, short
from cranepm.domain.model import ID_PATTERN

GOVERNANCE_FILE = "GOVERNANCE.md"
DRAFT_KEYS = {"title", "purpose", "intent", "objectives", "scope"}
SCOPE_KEYS = {"in", "open"}  # the answers' scope: what is in, and the open questions
Answers = Path | str  # `--answers`: a JSON file, or the JSON text itself
ANSWERS_FORM = (
    'The answers, as JSON: {"title": "...", "purpose": [{"slug": "...", "text": "..."}], "intent": [{"slug": "...", '
    '"text": "...", "pursues": ["<purpose slug>"]}], "objectives": [{"slug": "...", "text": "...", "check": "...", '
    '"shows": ["<intent slug>"]}], "scope": {"in": ["..."], "open": ["..."]}}. Each objective\'s check says how anyone '
    'could tell it holds. Optional: pursues, the purposes an intent pursues; shows, the intents an objective shows '
    'working; and scope, the Scope: what is in, and the open questions recorded but not pursued. Where the level '
    'above holds one statement, a statement serves it without naming it; where it holds several, a statement '
    'that names none is reported as a gap. The links go in the trace, never in GOVERNANCE.md.')


@dataclass(frozen=True)
class Level:
    key: str  # the answers' key
    heading: str  # its section in GOVERNANCE.md
    noun: str  # one statement of it
    above: str = ""  # the key of the level each statement serves
    link: str = ""  # the answers' key naming what it serves, and the trace's verb


LEVELS = (
    Level("purpose", "Purpose", "purpose"),
    Level("intent", "Intent", "intent", above="purpose", link="pursues"),
    Level("objectives", "Objectives", "objective", above="intent", link="shows"),
)
TRACE = "Trace, for the commit that records this governance (GOVERNANCE.md holds the statements alone):"
NO_CHECK = "the objective has no check: every objective carries its check, how anyone could tell it holds"
REVISION_TRACE = "Trace, for the commit that records this revision (GOVERNANCE.md holds the statements alone):"
UNCHANGED = "- No statement is new, changed or retired.\n"
RETIRED = ("the slug was retired by an earlier revision, and a retired slug is never reused for another statement, "
           "since tasks may cite it; it comes back only as the statement it was, its section, text and check as an "
           "earlier version held them")
EXISTS = "exists; a revision of it goes through --revise, which keeps every slug a task may cite"


@dataclass(frozen=True)
class Drafted:
    """One drafted statement: its slug, its text, an objective's check, and the slugs of the level above
    it serves."""

    slug: str
    text: str
    check: str = ""
    serves: tuple[str, ...] = ()


@dataclass(frozen=True)
class Draft:
    title: str
    purpose: tuple[Drafted, ...]
    intent: tuple[Drafted, ...]
    objectives: tuple[Drafted, ...]
    scope_in: tuple[str, ...] = ()
    scope_open: tuple[str, ...] = ()

    def level(self, key: str) -> tuple[Drafted, ...]:
        statements: tuple[Drafted, ...] = getattr(self, key)
        return statements


def problems(draft: Draft) -> list[str]:
    """Why the draft cannot be written, one reason a line; empty when it can."""
    found = [] if draft.title.strip() else ["the project needs a title"]
    seen: dict[str, str] = {}
    for level in LEVELS:
        statements = draft.level(level.key)
        if not statements:
            found.append(f"the {level.heading} level needs at least one statement: a project states its purpose, intent and "
                         "objectives")
        above = {s.slug for s in draft.level(level.above)} if level.above else set()
        for statement in statements:
            found += _statement_problems(statement, level, seen, above)
            seen.setdefault(statement.slug, level.heading)
    if not all(item.strip() for item in draft.scope_in + draft.scope_open):
        found.append("Scope: an item has no text")
    return found


def _statement_problems(statement: Drafted, level: Level, seen: Mapping[str, str], above: set[str]) -> list[str]:
    where = f"{level.heading} {statement.slug!r}"
    found = []
    if not ID_PATTERN.match(statement.slug):
        found.append(f"{where}: a slug is lowercase letters and digits joined by hyphens, such as tasks-name-goals")
    if statement.slug in seen:
        found.append(f"{where}: the slug is taken by a statement in {seen[statement.slug]}; each slug names one "
                     "statement")
    if not statement.text.strip():
        found.append(f"{where}: the statement has no text")
    if statement.check and level.key != "objectives":
        found.append(f"{where}: only an objective carries a check")
    if not statement.check and level.key == "objectives":
        found.append(f"{where}: {NO_CHECK}")
    unknown = [s for s in statement.serves if s not in above]
    if unknown and level.above:
        found.append(f"{where}: {level.link} names {', '.join(unknown)}, which is no {level.above} statement")
    elif statement.serves and not level.above:
        found.append(f"{where}: a purpose serves nothing above it")
    return found


def gaps(draft: Draft) -> list[str]:
    """Where the levels do not yet trace to one another: reported for the person to settle, never refused."""
    found = []
    for level in LEVELS[1:]:
        upper = draft.level(level.above)
        statements = draft.level(level.key)
        if len(upper) > 1:
            found += [f"{level.heading} {s.slug}: names no {level.above} it {level.link[:-1]}s" for s in statements
                      if not s.serves]
        served = {slug for s in statements for slug in s.serves} | (
            {u.slug for u in upper} if len(upper) == 1 and statements else set())
        noun = "intent pursues it" if level.key == "intent" else "objective shows it working"
        found += [f"{level.above.title()} {u.slug}: no {noun}" for u in upper if u.slug not in served]
    found += [f"Objectives {s.slug}: shows {_joined(s.serves)}; an objective shows one intent working, so its check "
              "says which broke" for s in draft.objectives if len(s.serves) > 1]
    return found


def render(draft: Draft) -> str:
    """The draft as GOVERNANCE.md: the statements alone, each objective with its check."""
    lines = [f"# Governance of {_one_line(draft.title)}"]
    for level in LEVELS:
        lines += ["", f"## {level.heading}"]
        for s in draft.level(level.key):
            text = _sentence(s.text)
            if s.check:
                text += f" Check: {_sentence(s.check)}"
            lines.append(f"- {s.slug}. {text}")
    if draft.scope_in or draft.scope_open:
        lines += ["", "## Scope", *(f"- {_one_line(item)}" for item in draft.scope_in)]
        if draft.scope_open:
            lines += ["", f"### {OPEN_QUESTIONS.capitalize()}", *(f"- {_one_line(item)}" for item in draft.scope_open)]
    return "\n".join(lines) + "\n"


def trace(draft: Draft) -> str:
    """What each statement serves, a line each, for the commit that records the governance: a statement that
    names nothing above it, under a level of one statement, serves that one; one that names nothing under a
    level of more is a gap, and has no line."""
    lines = []
    for level in LEVELS[1:]:
        for s in draft.level(level.key):
            served = _served(draft, level, s)
            if served:
                lines.append(f"- {level.noun.title()} {s.slug} {level.link} {_joined(served)}.\n")
    return TRACE + "\n" + "".join(lines)


def _served(draft: Draft, level: Level, statement: Drafted) -> tuple[str, ...]:
    """The slugs `statement` serves: those it names, else the one statement of the level above when it holds one."""
    upper = draft.level(level.above) if level.above else ()
    return statement.serves or ((upper[0].slug,) if len(upper) == 1 else ())


def revision_problems(draft: Draft, retired: Mapping[str, set[tuple[str, str, str]]]) -> list[str]:
    """Why a revision cannot be written beyond `problems`: each statement that takes a slug `retired`, one held by
    an earlier version of the file and not by its last, as a statement none of those versions held under it, by its
    section, text and check as `statements_in` reads them. A statement restored as an earlier version held it, as a
    revision reverted and then made again restores it, means what the tasks citing it meant."""
    after = statements_in(render(draft))
    return [f"{level.heading} {s.slug!r}: {RETIRED}" for level in LEVELS for s in draft.level(level.key)
            if s.slug in retired and after[s.slug] not in retired[s.slug]]


def revision_trace(draft: Draft, before: Mapping[str, tuple[str, str, str]]) -> str:
    """The revision's trace, a line each: every statement new or changed since `before`, the file's last version as
    `statements_in` reads it, by its text, its check or its level, with what it serves; then every slug `before`
    holds that the draft does not, which the revision retires."""
    after = statements_in(render(draft))
    nouns = {level.key: level.noun for level in LEVELS}
    lines = []
    for level in LEVELS:
        for s in draft.level(level.key):
            if before.get(s.slug) == after[s.slug]:
                continue
            served = _served(draft, level, s)
            link = f" {level.link} {_joined(served)}" if served else ""
            lines.append(f"- {'Changed' if s.slug in before else 'New'}: {level.noun.title()} {s.slug}{link}.\n")
    lines += [f"- Retired: {nouns[section].title()} {slug}.\n" for slug, (section, _, _) in before.items()
              if slug not in after]
    return REVISION_TRACE + "\n" + ("".join(lines) or UNCHANGED)


def shown(draft: Draft, traced: str | None = None) -> str:
    """The draft, its trace and its gaps, as the person reads it before settling it; `traced` is a revision's trace,
    shown in place of the draft's own."""
    found = gaps(draft)
    return (render(draft) + "\n" + (trace(draft) if traced is None else traced) + "\n"
            + ("Gaps, where the levels do not yet trace to one another:\n" + "".join(f"- {gap}\n" for gap in found)
               if found else "No gaps: every statement traces to the level above it.\n"))


def write(folder: Path, draft: Draft) -> Path:
    """Write the draft as `folder`/GOVERNANCE.md, refused when the draft breaks the rule or the file exists."""
    found = problems(draft)
    if found:
        raise InputError("the draft cannot be written:\n" + "\n".join(found))
    path = folder / GOVERNANCE_FILE
    if path.exists():
        raise InputError(f"{short(path)} {EXISTS}")
    folder.mkdir(parents=True, exist_ok=True)
    path.write_text(render(draft))
    return path


def answers_source(value: str) -> Answers:
    """`--answers`'s value: the JSON itself when it starts with `{`, as a JSON object does, else the path of a file
    holding it."""
    return value if value.lstrip().startswith("{") else Path(value)


def answers_where(source: Answers) -> str:
    """The answers, named in a message: the file's path, or the option that carried the JSON itself."""
    return "--answers" if isinstance(source, str) else short(source)


def read_answers(source: Answers, allowed: Iterable[str] = DRAFT_KEYS) -> dict[str, Any]:
    """The answers, from the JSON itself or a file holding it: a JSON object holding only the keys `allowed`."""
    where = answers_where(source)
    try:
        data = json.loads(source if isinstance(source, str) else source.read_text())
    except OSError as error:
        raise InputError(f"{where}: cannot be read: {error.strerror}") from error
    except json.JSONDecodeError as error:
        raise InputError(f"{where}: not valid JSON: {error}") from error
    if not isinstance(data, dict):
        raise InputError(f"{where}: the answers are one JSON object")
    unknown = sorted(set(data) - set(allowed))
    if unknown:
        raise InputError(f"{where}: unknown answer(s) {', '.join(unknown)}; the answers are {', '.join(sorted(allowed))}")
    return data


def draft_from_answers(data: Mapping[str, Any], where: str) -> Draft:
    """The draft the answers hold, each statement and Scope item as the answers state it."""
    title = data.get("title", "")
    if not isinstance(title, str):
        raise InputError(f"{where}: title must be text")
    levels = {}
    for level in LEVELS:
        raw = data.get(level.key, [])
        if not isinstance(raw, list):
            raise InputError(f"{where}: {level.key} must be a list of statements")
        levels[level.key] = tuple(_drafted(item, level, f"{where}: {level.key} {i + 1}") for i, item in enumerate(raw))
    scope = _scope(data.get("scope", {}), f"{where}: scope")
    return Draft(title, levels["purpose"], levels["intent"], levels["objectives"], scope["in"], scope["open"])


def _scope(raw: Any, where: str) -> dict[str, tuple[str, ...]]:
    """The answers' scope: `in` and `open`, each optional, each a list of items."""
    if not isinstance(raw, dict):
        raise InputError(f"{where}: the scope is an object with {' and '.join(sorted(SCOPE_KEYS))}")
    unknown = sorted(set(raw) - SCOPE_KEYS)
    if unknown:
        raise InputError(f"{where}: unknown field(s) {', '.join(unknown)}; the scope has {' and '.join(sorted(SCOPE_KEYS))}")
    lists = {key: raw.get(key, []) for key in sorted(SCOPE_KEYS)}
    if not all(isinstance(items, list) and all(isinstance(i, str) for i in items) for items in lists.values()):
        raise InputError(f"{where}: in and open are lists of text")
    return {key: tuple(i.strip() for i in items) for key, items in lists.items()}


def _drafted(item: Any, level: Level, where: str) -> Drafted:
    allowed = {"slug", "text"} | ({"check"} if level.key == "objectives" else set()) | ({level.link} if level.link else set())
    if not isinstance(item, dict):
        raise InputError(f"{where}: a statement is an object with {', '.join(sorted(allowed))}")
    unknown = sorted(set(item) - allowed)
    if unknown:
        raise InputError(f"{where}: unknown field(s) {', '.join(unknown)}; a {level.noun} has {', '.join(sorted(allowed))}")
    values = {key: item.get(key, "") for key in ("slug", "text", "check")}
    if not all(isinstance(v, str) for v in values.values()):
        raise InputError(f"{where}: slug, text and check are text")
    serves = item.get(level.link, []) if level.link else []
    if not (isinstance(serves, list) and all(isinstance(s, str) for s in serves)):
        raise InputError(f"{where}: {level.link} is a list of slugs")
    return Drafted(values["slug"].strip(), values["text"].strip(), values["check"].strip(), tuple(serves))


def _sentence(text: str) -> str:
    text = _one_line(text)
    return text if text.endswith((".", "?", "!")) else text + "."


def _one_line(text: str) -> str:
    return " ".join(text.split())


def _joined(slugs: Iterable[str]) -> str:
    items = list(slugs)
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]
