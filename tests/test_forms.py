"""Each exact text form has one constant, and every prose copy of it quotes the constant whole: one table, a
row for each surface (the developer guide, AGENTS.md, the plugin's skills and subagents, the manual) with the
forms it gives, each quoted as the surface stands it (in code, on a line of its own, or as a block). The forms
are the commit convention's (cranepm/cli/commits.py: the subject forms, the decision record's trailers and slug
line), the work steps (cranepm/cli/work_steps.py: each step's command, the agent line, the report's line for a
task the work added) and onboard's import of the governance (cranepm/cli/onboard.py). A surface that drops a
form, or rewords it, fails its row; a surface that still holds a stale variant of a form (an earlier agent line,
the older review line, a found task marked for review) fails the stale check, which reads every surface and the
rest of the manual and the plugin. Each row and each stale variant is seen failing on a plant in a scratch copy; the repository as it
stands is the quiet control."""

from collections.abc import Callable
from pathlib import Path
from typing import NamedTuple

import pytest

from scratch_copy import repository_copy
from cranepm.cli.commits import (
    ACCEPTS_KEY, BREAKING_FORM, CONFIRMS_KEY, DECISION_ACTS, DECISION_KEY, FIELD_SEPARATOR, LEGACY_REVIEW_KEY,
    REVIEW_ACT, REVISES_KEY, SERVES_KEY, SETTLED_KEY, SLUG_LINE_FORM, SUBJECT_FORM, TASK_STATUS_VALUES, TRAILER_FORMS,
    TRAILER_KEY,
)
from cranepm.cli.onboard import AGENT_INSTRUCTIONS, AGENTS_FILE, EARLIER_AGENT_LINES, GOVERNANCE_IMPORT
from cranepm.cli.work_steps import (
    ADDED_LINE, AGENT_LINE, BRIEF_COMMAND, CORRECT_COMMAND, FOUND_WORK_COMMAND, REPORT_COMMAND, START_COMMAND, step,
)
from session_machine import REPO_ROOT

GUIDE = Path("CONTRIBUTING.md")
AGENTS_MD = Path(AGENTS_FILE)
TRACE_SKILL = Path("method/skills/trace-decision/SKILL.md")
WORKER = Path("method/agents/worker.md")
LEAD = Path("method/agents/lead.md")
ONBOARDING = Path("manual/onboard.md")
PLAN = Path("manual/plan.md")
EXAMPLE = Path("manual/example.md")
STALE_READ = ("manual/*.md", "method/**/*.md")  # read for stale variants beside the rows' surfaces


class Quote(NamedTuple):
    """A form as a surface quotes it: `holds` says whether a text gives the form whole."""
    form: str
    how: str
    holds: Callable[[str, str], bool]


def in_code(form: str) -> Quote:
    return Quote(form, "in code", lambda text, f: f"`{f}`" in text)


def on_a_line(form: str) -> Quote:
    return Quote(form, "on a line of its own", lambda text, f: f in text.splitlines())


def as_a_block(form: str) -> Quote:
    return Quote(form, "as a block of lines", lambda text, f: f"\n{f}" in text)


RECORD_KEYS = (SERVES_KEY, SETTLED_KEY, DECISION_KEY, REVISES_KEY, CONFIRMS_KEY, ACCEPTS_KEY)
CLOSING = "done"  # the Task-Status value that closes a task
assert CLOSING in TASK_STATUS_VALUES
RECORD = [in_code(f"{key} : {TRAILER_FORMS[key]}") for key in RECORD_KEYS] + [in_code(f"{TRAILER_KEY} : {CLOSING}")]
TAKE_ACT = DECISION_ACTS[0]
assert TAKE_ACT != REVIEW_ACT
FOUND_CHOICE = FIELD_SEPARATOR.join(("scope", "<the task added>"))  # a found task's Decision after its act


def found_decision(act: str) -> str:
    """The Decision a found task's note carries, with the act given."""
    return f"`{DECISION_KEY} : {act}{FIELD_SEPARATOR}{FOUND_CHOICE}`"


ROWS: dict[Path, list[Quote]] = {
    GUIDE: [in_code(SUBJECT_FORM), in_code(BREAKING_FORM), *RECORD, in_code(SLUG_LINE_FORM)],
    AGENTS_MD: [on_a_line(GOVERNANCE_IMPORT), on_a_line(AGENT_LINE)],
    TRACE_SKILL: [in_code(SUBJECT_FORM), *RECORD, on_a_line(SLUG_LINE_FORM)],
    WORKER: [in_code(step(BRIEF_COMMAND)), in_code(FOUND_WORK_COMMAND), in_code(step(REPORT_COMMAND)),
             in_code(ADDED_LINE)],
    LEAD: [in_code(ADDED_LINE), in_code(step(CORRECT_COMMAND))],
    ONBOARDING: [as_a_block(AGENT_INSTRUCTIONS), in_code(step(START_COMMAND)),
                 *(in_code(f"{TRAILER_KEY} : {value}") for value in TASK_STATUS_VALUES)],
    PLAN: [in_code(step(BRIEF_COMMAND))],
    EXAMPLE: [in_code(step(BRIEF_COMMAND)), in_code(step(REPORT_COMMAND))],
}
QUOTES = [(surface, quote) for surface, quotes in ROWS.items() for quote in quotes]

# Each stale variant of a form, with the surface whose form it once was: a variant in any surface is a finding.
STALE: list[tuple[str, Path, str]] = [
    *((earlier, AGENTS_MD, AGENT_LINE) for earlier in EARLIER_AGENT_LINES),
    (f"`{LEGACY_REVIEW_KEY}: <", GUIDE, f"`{DECISION_KEY} : {TRAILER_FORMS[DECISION_KEY]}`"),  # the older review line
    # a found task the plan check confirms is the agent's to add (1b23885); the lead holds the rest
    *((found_decision(REVIEW_ACT), surface, found_decision(TAKE_ACT)) for surface in (WORKER, ONBOARDING)),
]


def surfaces(root: Path) -> list[Path]:
    """Every file read for stale variants: the rows' surfaces, the manual and the plugin's prose."""
    found = {root / surface for surface in ROWS}
    for pattern in STALE_READ:
        found.update(root.glob(pattern))
    return sorted(found)


def missing(root: Path) -> dict[str, list[str]]:
    """Each surface with the forms it does not give whole, as its row quotes them."""
    texts = {surface: (root / surface).read_text() for surface in ROWS}
    return {surface.as_posix(): found for surface, quotes in ROWS.items()
            if (found := [q.form for q in quotes if not q.holds(texts[surface], q.form)])}


def stale(root: Path) -> dict[str, list[str]]:
    """Each surface with the stale variants it holds."""
    found = {}
    for path in surfaces(root):
        text = path.read_text()
        if held := [variant for variant in dict.fromkeys(v for v, _, _ in STALE) if variant in text]:
            found[path.relative_to(root).as_posix()] = held
    return found


def scratch(tmp_path: Path) -> Path:
    return repository_copy(tmp_path, [path.relative_to(REPO_ROOT) for path in surfaces(REPO_ROOT)])


def test_every_surface_quotes_each_of_its_forms_whole() -> None:
    assert all((REPO_ROOT / surface).is_file() for surface in ROWS)
    assert missing(REPO_ROOT) == {}


def test_no_surface_holds_a_stale_variant() -> None:
    assert len(surfaces(REPO_ROOT)) > len(ROWS)  # the manual and the plugin are read beside the rows
    assert stale(REPO_ROOT) == {}


def reworded(form: str) -> str:
    """The form with its first word changed, as a hand copy that drifted would have it."""
    first, space, rest = form.partition(" ")
    return first + "s" + space + rest


@pytest.mark.parametrize("plant", ["dropped", "reworded"])
@pytest.mark.parametrize(("surface", "quote"), QUOTES, ids=[f"{s.as_posix()}:{q.form[:30]}" for s, q in QUOTES])
def test_a_planted_dropped_or_reworded_form_is_found(tmp_path: Path, surface: Path, quote: Quote, plant: str) -> None:
    root = scratch(tmp_path)
    path = root / surface
    text = path.read_text()
    assert quote.form in text
    path.write_text(text.replace(quote.form, "" if plant == "dropped" else reworded(quote.form)))
    assert quote.form in missing(root).get(surface.as_posix(), [])


@pytest.mark.parametrize(("variant", "surface", "current"), STALE,
                         ids=[f"{s.name}:{v[:40]}" for v, s, _ in STALE])
def test_a_planted_stale_variant_is_found(tmp_path: Path, variant: str, surface: Path, current: str) -> None:
    root = scratch(tmp_path)
    path = root / surface
    text = path.read_text()
    assert current in text
    path.write_text(text.replace(current, variant, 1))
    assert stale(root) == {surface.as_posix(): [variant]}
