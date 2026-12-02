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
`Task-Status: <value>` with the value from TASK_STATUS_VALUES: `done` closes the task, `cancelled`
cancels it, and `unchanged` marks a commit that records a decision about the task without doing its
work, which keeps the task's status as it is; a commit with no trailer marks progress, the first one
starting the task. Merge,
fixup, squash, amend and revert subjects that git writes itself pass unchecked.
"""

import re
from collections.abc import Collection

COMMIT_TYPES: tuple[str, ...] = (
    "feat", "fix", "docs", "refactor", "test", "build", "chore", "perf", "style", "ci", "revert",
    "data", "analysis", "paper",
)
TASK_STATUS_VALUES: tuple[str, ...] = ("done", "cancelled", "unchanged")
TRAILER_KEY = "Task-Status"
RECORD_TYPE = "chore"  # the one type a project's id takes: CranePM's own record of the project in a place

GIT_WRITTEN_PREFIXES = ("Merge ", "fixup! ", "squash! ", "amend! ", 'Revert "')
SCISSORS = "# ------------------------ >8 ------------------------"
SUBJECT = re.compile(r"^(?P<type>[^(\s:!]+)\((?P<id>[^)\s]*)\)(?P<breaking>!?): ?(?P<summary>.*)$")
FORM = "'<type>(<id>): <summary>', or '<type>(<id>)!: <summary>' for a breaking change"
TRAILER = re.compile(r"^(?P<key>task-status)\s*:\s*(?P<value>.*?)\s*$", re.IGNORECASE)


def message_lines(text: str) -> list[str]:
    """The message as git will record it: comment lines dropped, everything after the scissors cut."""
    lines: list[str] = []
    for line in text.splitlines():
        if line.startswith(SCISSORS):
            break
        if not line.startswith("#"):
            lines.append(line.rstrip())
    return lines


def check_message(text: str, task_ids: Collection[str], project_ids: Collection[str] = ()) -> list[str]:
    """Every reason the message breaks the convention; an empty list when it holds."""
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
        reasons.append("the summary after '<type>(<id>): ' is empty")
    trailers = [m for m in (TRAILER.match(line) for line in lines[1:]) if m is not None]
    if len(trailers) > 1:
        reasons.append(f"more than one {TRAILER_KEY} trailer")
    for trailer in trailers:
        if trailer["key"] != TRAILER_KEY:
            reasons.append(f"write the trailer key as {TRAILER_KEY!r}, not {trailer['key']!r}")
        if trailer["value"] not in TASK_STATUS_VALUES:
            reasons.append(f"{TRAILER_KEY} {trailer['value']!r} is not one of: {', '.join(TASK_STATUS_VALUES)}")
    return reasons


def commit_template() -> str:
    """The commit template `cranepm onboard` installs: the format and both closed lists, as git comments."""
    return (
        "\n"
        "# <type>(<id>): <summary>        e.g. feat(k7qdm3vx): add the composition map\n"
        "# <type>(<id>)!: <summary>       a breaking change, e.g. feat(k7qdm3vx)!: drop the old export format\n"
        "#\n"
        "# type: " + ", ".join(COMMIT_TYPES) + "\n"
        "# id: a task's id; find it with `cranepm find <words>`, read it with `cranepm brief <id>`\n"
        "# optional trailer, one line at the end:\n"
        "#   " + TRAILER_KEY + ": " + " | ".join(TASK_STATUS_VALUES) + "\n"
        "#   done closes the task, cancelled cancels it, and unchanged keeps its status as it is, for a commit\n"
        "#   that records a decision about the task without doing its work; with no trailer, the first\n"
        "#   commit naming a task not started starts it\n"
        "# Lines starting with '#' are dropped. The commit-msg hook runs `cranepm check-commit`.\n"
    )
