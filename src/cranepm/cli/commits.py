"""The commit convention as one set of rules: the commit-msg hook that
`cranepm onboard` installs runs `cranepm check-commit`, so every onboarded repository checks its
commits against these rules and no copy of them lives in a repository.

A subject is `<type>(<id>): <summary>`, or `<type>(<id>)!: <summary>` for a breaking change, the mark
`!` standing between the closing parenthesis and the colon and nowhere else in the form, as
conventional commits place it (FORM). The type comes from COMMIT_TYPES; the id is any
task's id in the data home's nodes.jsonl (cranepm/cli/nodes.py `ids_by_kind`), since a commit in one
repository may advance a task of another project, and an id is eight characters so a mistyped
one names no task; the summary is not empty. A project's id stands in one form alone,
`chore(<project id>): <summary>` (RECORD_TYPE): CranePM's own record of the project in one of its
places, the commit `cranepm onboard` makes there, which names the node it records as the data home's
own commits do and counts as work on no task. The ids come from nodes.jsonl, their one home, and
never from the store, a cache that may be stale or unreadable. A commit may carry one trailer
`Task-Status : <value>` with the value from TASK_STATUS_VALUES: `done` closes the task, `cancelled`
cancels it, each once the commit is on the place's main branch (cranepm/cli/status.py), and `unchanged`
marks a commit that records a decision about the task without doing its work, which keeps the task's status
as it is; a commit with no trailer marks progress, the first one starting the task. Merge, fixup, squash,
amend and revert subjects that git writes itself pass unchecked.

A traced decision's record has one form, which cranepm/cli/decisions.py reads and checks: its body's prose,
labelled sections (RECORD_SECTIONS), and one trailer block, the message's last paragraph, so git's own trailer
parser reads it, each key from TRAILER_KEYS, the one closed set, each value of its form (TRAILER_FORMS), the
keys padded so the colons align (`trailer_line`). A decision that replaces an earlier recorded one carries
REVISES_FORM once for each, naming a commit on the main branch of the repository the message is checked in
(`commit_in`), so `git log --format='%(trailers:key=Revises)'` links and counts the revisions; Confirms and
Accepts link the same way. A Decision's kind is AGENT_KIND or a token of the human's kinds: those the working principle
human-holds-the-why gives (`working_principles`, the file the package carries) and those a place's principles
brief gives, each written `(kind `<token>`)` (KIND_TOKEN).
"""

import re
import subprocess
from collections.abc import Callable, Collection
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from cranepm.cli.decisions import Context

COMMIT_TYPES: tuple[str, ...] = (
    "feat", "fix", "docs", "refactor", "test", "build", "chore", "perf", "style", "ci", "revert",
    "data", "analysis", "paper",
)
UNCHANGED = "unchanged"  # the trailer value of a commit that records a decision about its task without doing its work
TASK_STATUS_VALUES: tuple[str, ...] = ("done", "cancelled", UNCHANGED)
TRAILER_KEY = "Task-Status"
RECORD_TYPE = "chore"  # the one type a project's id takes: CranePM's own record of the project in a place

GIT_WRITTEN_PREFIXES = ("Merge ", "fixup! ", "squash! ", "amend! ", 'Revert "')
LANDING_SUBJECT = "chore({task}): merge {title}"  # the subject of the merge commit `cranepm merge` lands a task by
LANDING = re.compile(r"^chore\([^)\s]+\): merge ")  # a subject in LANDING_SUBJECT's form
ADDING_SUBJECT = "chore({id}): added, {title}"  # the subject the data home's commit of a node `cranepm add` adds takes
ADDING = re.compile(r"^chore\((?P<id>[^)\s]+)\): added, ")  # a subject in ADDING_SUBJECT's form
SCISSORS = "# ------------------------ >8 ------------------------"
SUBJECT = re.compile(r"^(?P<type>[^(\s:!]+)\((?P<id>[^)\s]*)\)(?P<breaking>!?): ?(?P<summary>.*)$")
SUBJECT_FORM = "<type>(<id>): <summary>"
BREAKING_FORM = "<type>(<id>)!: <summary>"  # a breaking change's subject: the mark `!` before the colon
FORM = f"'{SUBJECT_FORM}', or '{BREAKING_FORM}' for a breaking change"
TRAILER = re.compile(r"^(?P<key>task-status)\s*:\s*(?P<value>.*?)\s*$", re.IGNORECASE)
REVISES_KEY = "Revises"
REVISES_FORM = f"{REVISES_KEY} : <commit> | <the choice>"  # a revision's trailer: the commit of the decision it replaces

# The decision record's trailers: one closed set, each key with the form of its value.
SERVES_KEY, SETTLED_KEY, DECISION_KEY = "Serves", "Settled-by", "Decision"
CONFIRMS_KEY, ACCEPTS_KEY = "Confirms", "Accepts"
ATTRIBUTION_KEYS = ("Co-Authored-By", "Claude-Session", "Signed-off-by")
TRAILER_KEYS: tuple[str, ...] = (SERVES_KEY, SETTLED_KEY, DECISION_KEY, REVISES_KEY, CONFIRMS_KEY, ACCEPTS_KEY,
                                 TRAILER_KEY, *ATTRIBUTION_KEYS)
LINKING_KEYS = (REVISES_KEY, CONFIRMS_KEY, ACCEPTS_KEY)  # each names a commit on the main branch and a choice
DECISION_ACTS = ("take", "review")
REVIEW_ACT = "review"
AGENT_KIND = "agent"  # the kind of a choice the agent decides
SCOPE_KIND = "scope"  # the kind of a new objective, or of cancelling or deferring work (human-holds-the-why)
LEGACY_REVIEW_KEY = "Marked-for-review"  # the older line a choice taken for review was recorded by
FIELD_SEPARATOR = " | "
STATEMENT_FORM = "workspace:<path>@<blob> | <slug>"
LINK_FORM = "<commit> | <the choice>"
PERSON_FORM = "<name> <email>"
TRAILER_FORMS = {
    SERVES_KEY: STATEMENT_FORM, SETTLED_KEY: STATEMENT_FORM,
    DECISION_KEY: f"<{'|'.join(DECISION_ACTS)}> | <kind> | <the choice>",
    REVISES_KEY: LINK_FORM, CONFIRMS_KEY: LINK_FORM, ACCEPTS_KEY: LINK_FORM,
    TRAILER_KEY: f"<{'|'.join(TASK_STATUS_VALUES)}>",
    "Co-Authored-By": PERSON_FORM, "Claude-Session": "<the session's link>", "Signed-off-by": PERSON_FORM,
}
OBJECTIVES_SECTION, PRINCIPLES_SECTION = "Objectives", "Principles"
RECORD_SECTIONS = (OBJECTIVES_SECTION, PRINCIPLES_SECTION, "Grounds", "Expected", "Alternatives")
SLUG_LINE_FORM = "- <slug> : <how it bears on this choice>"  # a line of the Objectives and Principles sections
KIND_TOKEN = re.compile(r"\(kind `([a-z][a-z0-9-]*)`\)")
PRINCIPLE_SLUG = re.compile(r"^(?:- |\| )([a-z0-9]+(?:-[a-z0-9]+)*)(?:\. | \|)", re.MULTILINE)
PRINCIPLES_FILE = "working-principles.md"


def trailer_line(key: str, value: str, width: int) -> str:
    """One trailer of the record, its key padded to `width` so the colons of the block align."""
    return f"{key.ljust(width)} : {value}"


def working_principles() -> Path:
    """The working principles: the copy the package carries (hatch_build.py), else, in a clone, `method/`'s."""
    here = Path(__file__).resolve()
    packaged = here.parents[1] / PRINCIPLES_FILE
    return packaged if packaged.is_file() else here.parents[3] / "method" / PRINCIPLES_FILE


def kinds_in(text: str) -> set[str]:
    """The kind tokens a principles file gives, each written `(kind `<token>`)`."""
    return set(KIND_TOKEN.findall(text))


def principle_slugs(text: str) -> set[str]:
    """The principles' slugs a principles file gives: a list's `- <slug>. ` or a table's `| <slug> |`."""
    return set(PRINCIPLE_SLUG.findall(text))


def message_lines(text: str) -> list[str]:
    """The message as git will record it: comment lines dropped, everything after the scissors cut."""
    lines: list[str] = []
    for line in text.splitlines():
        if line.startswith(SCISSORS):
            break
        if not line.startswith("#"):
            lines.append(line.rstrip())
    return lines


def commit_in(repo: Path, main: str | None = None) -> Callable[[str], bool]:
    """Whether a name is a commit on the main branch of the git repository holding `repo`, as git resolves it: the
    branch `main` names, by default the repository's main branch (cranepm/cli/report.py `main_branch`), else HEAD.
    A commit only another branch holds is none, since a rebase gives a branch's commits new hashes and a link to
    one would name what main never holds."""
    def run(*args: str) -> subprocess.CompletedProcess[bytes]:
        return subprocess.run(["git", "-C", str(repo), *args], capture_output=True)

    def known(name: str) -> bool:
        if run("rev-parse", "--verify", "--quiet", f"{name}^{{commit}}").returncode != 0:
            return False
        from cranepm.cli.report import main_branch  # it reads this module's forms
        tip = main or main_branch(Path(repo)) or "HEAD"
        return run("merge-base", "--is-ancestor", f"{name}^{{commit}}", tip).returncode == 0
    return known


def check_message(text: str, task_ids: Collection[str], project_ids: Collection[str] = (),
                  known_commit: Callable[[str], bool] | None = None, context: "Context | None" = None) -> list[str]:
    """Every reason the message breaks the convention; an empty list when it holds. Its decision record is
    checked against `context` (cranepm/cli/decisions.py), by default one that knows the working principles'
    kinds and reads the message as written before a cutover; each Revises, Confirms or Accepts trailer's commit
    is checked with the context's `known_commit`, by default `known_commit`, where it is given, and its form
    alone where it is not."""
    lines = message_lines(text)
    body = [line for line in lines if line.strip()]
    if not body:
        return ["the message is empty"]
    subject = body[0]
    if subject.startswith(GIT_WRITTEN_PREFIXES):
        return []
    reasons: list[str] = []
    match = SUBJECT.match(subject)
    if match is None:
        return [f"the subject {subject!r} is not {FORM}"]
    if match["type"] not in COMMIT_TYPES:
        reasons.append(f"unknown type {match['type']!r}; one of: {', '.join(COMMIT_TYPES)}")
    if match["id"] in project_ids and match["id"] not in task_ids:
        if match["type"] != RECORD_TYPE:
            reasons.append(f"{match['id']!r} is a project's id, which names only CranePM's own record of the project, "
                           f"'{RECORD_TYPE}({match['id']}): <summary>'; work names its task, found with `cranepm find <words>`")
    elif match["id"] not in task_ids:
        reasons.append(f"unknown task id {match['id']!r}; find it with `cranepm find <words>`")
    if not match["summary"].strip():
        reasons.append(f"the summary after '{SUBJECT_FORM.removesuffix('<summary>')}' is empty")
    trailers = [m for m in (TRAILER.match(line) for line in lines[1:]) if m is not None]
    if len(trailers) > 1:
        reasons.append(f"more than one {TRAILER_KEY} trailer")
    for trailer in trailers:
        if trailer["key"] != TRAILER_KEY:
            reasons.append(f"write the trailer key as {TRAILER_KEY!r}, not {trailer['key']!r}")
        if trailer["value"] not in TASK_STATUS_VALUES:
            reasons.append(f"{TRAILER_KEY} {trailer['value']!r} is not one of: {', '.join(TASK_STATUS_VALUES)}")
    from dataclasses import replace
    from cranepm.cli.decisions import Context, body_of, check_record  # it reads this module's forms

    given = context or Context(kinds=frozenset(kinds_in(working_principles().read_text())), legacy=True,
                               known_commit=known_commit)
    adding = ADDING.match(subject)
    if adding is not None and adding["id"] in task_ids and adding["id"] not in project_ids:
        given = replace(given, adds_task=True)  # the data home's commit of a task `cranepm add` adds
    found, _ = check_record(body_of(lines), given)
    reasons += found
    return reasons


def commit_template() -> str:
    """The commit template `cranepm onboard` installs: the format, both closed lists, the decision record's
    sections and its trailers, as git comments."""
    from cranepm.cli.work_steps import BRIEF_COMMAND, step  # its steps render this module's subject form

    width = max(map(len, TRAILER_KEYS))
    return (
        "\n"
        f"# {SUBJECT_FORM.ljust(30)} e.g. feat(k7qdm3vx): add the composition map\n"
        f"# {BREAKING_FORM.ljust(30)} a breaking change, e.g. feat(k7qdm3vx)!: drop the old export format\n"
        "#\n"
        "# type: " + ", ".join(COMMIT_TYPES) + "\n"
        f"# id: a task's id; find it with `cranepm find <words>`, read it with `{step(BRIEF_COMMAND)}`\n"
        "# a traced decision's record follows the prose, each labelled section on its own lines:\n"
        + "".join(f"#   {section}:" + (f"  then lines {SLUG_LINE_FORM}" if section in (OBJECTIVES_SECTION, PRINCIPLES_SECTION)
                                       else "") + "\n" for section in RECORD_SECTIONS) +
        "# the trailers, one block, the last paragraph, keys padded so the colons align, each key one of:\n"
        + "".join(f"#   {trailer_line(key, TRAILER_FORMS[key], width)}\n" for key in TRAILER_KEYS) +
        "#   Settled-by only when the trace climbed; one Decision per commit, its kind " + AGENT_KIND + " or a\n"
        "#   human's kind, review for a choice taken for the human's review; Task-Status done closes the task\n"
        "#   once the commit is on the main branch, cancelled cancels it, unchanged keeps its status; with no\n"
        "#   Task-Status, the first commit naming a task not started starts it\n"
        "# Lines starting with '#' are dropped. The commit-msg hook runs `cranepm check-commit`.\n"
    )
