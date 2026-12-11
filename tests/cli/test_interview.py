"""The governance interview (cranepm/cli/interview.py) and `cranepm governance <folder>`.

A draft, from answers given as JSON or as a file holding it, is checked by one rule and written as the
GOVERNANCE.md cranepm/cli/governance.py reads back statement for statement and Scope item for item, the
statements alone, with what each serves printed as the trace for the commit; its gaps are reported and
never refused; nothing is written until --settled. Every folder and settings file is a
scratch one. Expected text is written by hand.
"""

import json
import os
import re
from pathlib import Path

import pytest
from test_citation import INCLUDE, include_target

from cranepm import TECHNICAL_NAME
from cranepm.cli import claude_settings
from cranepm.cli.drafts import drafts_folder
from cranepm.cli.governance import read_governance_file
from cranepm.cli.init import NO_ANSWERS
from cranepm.cli.interview import (ANSWERS_FORM, DRAFT_KEYS, LEVELS, SCOPE_KEYS, GOVERNANCE_FILE, NO_CHECK, TRACE, Draft,
                                   Drafted, gaps, problems, render, trace)
from conftest import cli
from session_machine import REPO_ROOT
from repository_files import PLUGIN


ANSWERS = {
    "title": "Tide gauges",
    "purpose": [{"slug": "know-the-tide", "text": "The coast's tides are known"},
                {"slug": "warn-early", "text": "Floods are warned of early."}],
    "intent": [{"slug": "gauge-network", "text": "Run a network of gauges.", "pursues": ["know-the-tide", "warn-early"]}],
    "objectives": [{"slug": "gauges-report", "text": "Every gauge reports each hour.", "check": "the hourly log has no gap",
                    "shows": ["gauge-network"]}],
}
WRITTEN = """# Governance of Tide gauges

## Purpose
- know-the-tide. The coast's tides are known.
- warn-early. Floods are warned of early.

## Intent
- gauge-network. Run a network of gauges.

## Objectives
- gauges-report. Every gauge reports each hour. Check: the hourly log has no gap.
"""
TRACED = f"""{TRACE}
- Intent gauge-network pursues know-the-tide and warn-early.
- Objective gauges-report shows gauge-network.
"""
LABEL = re.compile(r"\b(Pursues|Shows):")  # the links GOVERNANCE.md once wrote, now the commit's trace
# CranePM's own governance: the root's file, then each subproject's.
OWN = [REPO_ROOT / GOVERNANCE_FILE, *sorted((REPO_ROOT / "governance").glob(f"*/{GOVERNANCE_FILE}"))]


def answers_file(folder: Path, answers: dict[str, object]) -> Path:
    path = folder / "answers.json"
    path.write_text(json.dumps(answers))
    return path


def draft(**levels: tuple[Drafted, ...]) -> Draft:
    one = {"purpose": (Drafted("p", "P."),), "intent": (Drafted("i", "I."),), "objectives": (Drafted("o", "O.", "c"),)}
    return Draft("T", **{**one, **levels})  # type: ignore[arg-type]


def test_answers_not_settled_print_the_draft_and_its_gaps_and_write_nothing(tmp_path: Path) -> None:
    folder = tmp_path / "gauges"
    result = cli("governance", folder, "--answers", answers_file(tmp_path, ANSWERS))
    assert result.returncode == 0, result.stderr
    assert result.stdout.startswith(WRITTEN + "\n" + TRACED)
    assert "No gaps: every statement traces to the level above it." in result.stdout
    assert "--settled" in result.stdout
    assert not folder.exists()


def test_settled_answers_write_the_governance_the_reader_reads_back(tmp_path: Path) -> None:
    folder = tmp_path / "gauges"
    result = cli("governance", folder, "--answers", answers_file(tmp_path, ANSWERS), "--settled")
    assert result.returncode == 0, result.stderr
    assert (folder / GOVERNANCE_FILE).read_text() == WRITTEN
    assert TRACED in result.stdout
    read = read_governance_file(folder / GOVERNANCE_FILE, "test")
    assert [(s.id, s.text) for s in read["purpose"]] == [("know-the-tide", "The coast's tides are known."),
                                                          ("warn-early", "Floods are warned of early.")]
    assert [(s.id, s.check) for s in read["objectives"]] == [("gauges-report", "the hourly log has no gap.")]
    assert f"{TECHNICAL_NAME} onboard {folder.resolve()} --project <id>" in result.stdout


def test_the_file_holds_the_statements_alone_and_the_trace_holds_what_each_serves() -> None:
    linked = draft(purpose=(Drafted("p1", "P."), Drafted("p2", "Q.")),
                   intent=(Drafted("i", "I.", serves=("p1", "p2")),), objectives=(Drafted("o", "O.", "c", ("i",)),))
    assert not LABEL.search(render(linked))
    assert LABEL.search(render(linked).replace("- i. I.", "- i. I. Pursues: p1 and p2."))  # the plant: a label is found
    assert trace(linked) == f"{TRACE}\n- Intent i pursues p1 and p2.\n- Objective o shows i.\n"
    assert trace(draft()) == f"{TRACE}\n- Intent i pursues p.\n- Objective o shows i.\n"  # a level of one is served
    assert trace(draft(purpose=(Drafted("p1", "P."), Drafted("p2", "Q.")))) == f"{TRACE}\n- Objective o shows i.\n"


def test_cranepms_own_governance_files_hold_the_form_the_interview_writes() -> None:
    assert len(OWN) > 1  # the root's and each subproject's, so a label in any of them is found
    assert [path.relative_to(REPO_ROOT) for path in OWN if LABEL.search(path.read_text())] == []


# The manual's Write your governance includes each of CranePM's own governance files, so the built page shows each
# as it stands, with no copy to drift.
GOVERNANCE_PAGE = "manual/governance.md"


def included(page: str) -> list[str]:
    """The files, each by its path from the root, that the manual page `page`'s `{include}`s include."""
    return [include_target(GOVERNANCE_PAGE, match) for match in INCLUDE.finditer(page)]


def missing_includes(page: str) -> list[str]:
    """Each of CranePM's own governance files, by its path from the root, that `page` does not include."""
    found = included(page)
    return [str(path.relative_to(REPO_ROOT)) for path in OWN if str(path.relative_to(REPO_ROOT)) not in found]


def test_the_manual_includes_each_of_cranepms_own_governance_files() -> None:
    page = (REPO_ROOT / GOVERNANCE_PAGE).read_text()
    assert len(OWN) > 1 and missing_includes(page) == []
    schedule = re.compile(r"```\{include\} \.\./governance/schedule/GOVERNANCE\.md\n(?::[^\n]*\n)*```")  # any options
    planted = schedule.sub("", page, count=1)
    assert planted != page and missing_includes(planted) == ["governance/schedule/GOVERNANCE.md"]  # the plant: one include gone


# The kinds of check live in the part of Write your governance written for readers alone, after its note to them;
# the page of principles an agent drafts from, method/governance.md, names none, since a list there is copied
# into drafts as labels.
READERS_PART = "## CranePM's governance"
KIND = re.compile(r"^  - \*\*([^*]+)\*\*, ", re.M)


def check_kinds(page: str) -> list[str]:
    """The kinds of check the manual's part for readers alone defines, each as its list item names it."""
    return KIND.findall(page.split(READERS_PART, 1)[1])


def kinds_named(text: str, kinds: list[str]) -> list[str]:
    """Each of `kinds` that `text` names, in any case."""
    return [kind for kind in kinds if re.search(rf"\b{re.escape(kind)}\b", text, re.I)]


def test_the_check_kinds_live_with_readers_and_the_page_agents_draft_from_names_none() -> None:
    kinds = check_kinds((REPO_ROOT / "manual" / "governance.md").read_text())
    assert len(kinds) > 1  # the readers' part defines them, so a kind on the agents' page is found
    principles = (PLUGIN / "governance.md").read_text()
    assert kinds_named(principles, kinds) == []
    planted = principles.replace("the check names whose;", "the check is Judged and names whose;", 1)
    assert planted != principles and kinds_named(planted, kinds) == ["Judged"]  # the plant: a kind's label is found


def test_an_existing_governance_is_never_written_over(tmp_path: Path) -> None:
    folder = tmp_path / "gauges"
    folder.mkdir()
    (folder / GOVERNANCE_FILE).write_text("mine\n")
    result = cli("governance", folder, "--answers", answers_file(tmp_path, ANSWERS), "--settled")
    assert result.returncode == 1
    assert "exists" in result.stderr
    assert (folder / GOVERNANCE_FILE).read_text() == "mine\n"


@pytest.mark.parametrize(("change", "reason"), [
    ({"title": ""}, "the project needs a title"),
    ({"intent": []}, "the Intent level needs at least one statement"),
    ({"purpose": [{"slug": "Know_Tide", "text": "x"}]}, "Purpose 'Know_Tide': a slug is lowercase letters and digits"),
    ({"objectives": [{"slug": "know-the-tide", "text": "x"}]}, "Objectives 'know-the-tide': the slug is taken by a statement in Purpose"),
    ({"intent": [{"slug": "gauge-network", "text": "x", "pursues": ["nowhere"]}]}, "pursues names nowhere, which is no purpose"),
    ({"intent": [{"slug": "gauge-network", "text": "x", "check": "c"}]}, "unknown field(s) check"),
    ({"objectives": [{"slug": "gauges-report", "text": "x", "shows": ["gauge-network"]}]},
     f"Objectives 'gauges-report': {NO_CHECK}"),
    ({"scope": []}, "scope: the scope is an object with in and open"),
    ({"scope": {"in": [], "questions": []}}, "scope: unknown field(s) questions"),
    ({"scope": {"open": "Whether to add radar."}}, "scope: in and open are lists of text"),
    ({"scope": {"in": [" "]}}, "Scope: an item has no text"),
    ({"open_questions": []}, "unknown answer(s) open_questions"),
])
def test_a_draft_that_breaks_the_rule_is_refused_naming_why(tmp_path: Path, change: dict[str, object], reason: str) -> None:
    folder = tmp_path / "gauges"
    result = cli("governance", folder, "--answers", answers_file(tmp_path, {**ANSWERS, **change}), "--settled")
    assert result.returncode == 1
    assert reason in result.stderr
    assert not folder.exists()


SCOPED = {**ANSWERS, "scope": {"in": ["The gauges on the north coast.", "Their hourly\n  records."],
                                "open": ["Whether to add the radar stations."]}}
SCOPE_WRITTEN = """
## Scope
- The gauges on the north coast.
- Their hourly records.

### Open questions
- Whether to add the radar stations.
"""


def test_a_scope_is_written_as_the_reader_reads_it_back_and_one_given_alone_is_what_is_in(tmp_path: Path) -> None:
    folder = tmp_path / "gauges"
    result = cli("governance", folder, "--answers", answers_file(tmp_path, SCOPED), "--settled")
    assert result.returncode == 0, result.stderr
    assert (folder / GOVERNANCE_FILE).read_text() == WRITTEN + SCOPE_WRITTEN
    read = read_governance_file(folder / GOVERNANCE_FILE, "test")
    assert (read["scope_in"], read["scope_open"]) == (["The gauges on the north coast.", "Their hourly records."],
                                                      ["Whether to add the radar stations."])
    alone = draft(scope_in=("All of it.",))
    assert render(alone).endswith("\n## Scope\n- All of it.\n") and render(draft()).endswith("Check: c.\n")


def test_the_answers_given_as_json_are_the_answers_a_file_holds(tmp_path: Path) -> None:
    folder = tmp_path / "gauges"
    from_file = cli("governance", folder, "--answers", answers_file(tmp_path, SCOPED))
    given = cli("governance", folder, "--answers", json.dumps(SCOPED, indent=1))
    assert given.returncode == 0, given.stderr
    assert given.stdout == from_file.stdout and SCOPE_WRITTEN in given.stdout
    broken = cli("governance", folder, "--answers", "{" + json.dumps(SCOPED))
    assert broken.returncode == 1 and broken.stderr.startswith(f"{TECHNICAL_NAME}: error: --answers: not valid JSON")
    assert cli("governance", folder, "--answers", json.dumps(SCOPED), "--settled").returncode == 0
    assert (folder / GOVERNANCE_FILE).read_text() == WRITTEN + SCOPE_WRITTEN


def form_misses(form: str) -> list[str]:
    """The answers' keys and fields the form an agent reads in --help does not name."""
    names = DRAFT_KEYS | SCOPE_KEYS | {"slug", "text", "check"} | {level.link for level in LEVELS if level.link}
    return sorted(name for name in names if f'"{name}"' not in form)


def test_help_gives_the_agent_every_key_the_answers_take() -> None:
    assert ANSWERS_FORM in " ".join(cli("governance", "--help").stdout.split())
    assert ANSWERS_FORM in " ".join(cli("init", "--help").stdout.split())
    assert form_misses(ANSWERS_FORM) == []
    assert form_misses(ANSWERS_FORM.replace('"scope"', '"bounds"')) == ["scope"]  # the plant: a key the form lacks


def test_help_gives_the_agent_the_drafts_folder_whole_where_inits_rule_lets_it_write(
        scratch_cache: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """The agent takes the drafts folder's path from the help it reads for the answers' form, never from the
    environment, so a cache folder other than the default is named whole, on a line of its own."""
    cache = scratch_cache / "a-cache-folder-named-long" / "with-hyphens-in-every-part"
    monkeypatch.setenv("XDG_CACHE_HOME", str(cache))
    monkeypatch.setenv("COLUMNS", "40")  # a narrow terminal, where filled text breaks a path at its hyphens
    printed = cli("governance", "--help").stdout
    folder = (cache / TECHNICAL_NAME / "drafts").resolve()
    assert f"\n  {folder}\n" in printed
    assert ("allow", f"Edit({claude_settings.rule_path(folder)}/**)") in claude_settings.rules()  # init's rule
    assert str(Path.home() / ".cache") not in printed


def test_the_unchanged_answers_are_the_control_of_the_refusals(tmp_path: Path) -> None:
    folder = tmp_path / "gauges"
    assert cli("governance", folder, "--answers", answers_file(tmp_path, ANSWERS), "--settled").returncode == 0


def test_gaps_name_each_statement_that_does_not_trace_and_a_level_of_one_needs_no_naming() -> None:
    two = (Drafted("p1", "P."), Drafted("p2", "Q."))
    assert gaps(draft(purpose=two)) == ["Intent i: names no purpose it pursues", "Purpose p1: no intent pursues it",
                                        "Purpose p2: no intent pursues it"]
    assert gaps(draft(purpose=two, intent=(Drafted("i", "I.", serves=("p1",)),))) == ["Purpose p2: no intent pursues it"]
    assert gaps(draft(intent=(Drafted("i", "I."), Drafted("j", "J.")))) == [
        "Objectives o: names no intent it shows", "Intent i: no objective shows it working",
        "Intent j: no objective shows it working"]
    assert gaps(draft(intent=(Drafted("i", "I."), Drafted("j", "J.")), objectives=(Drafted("o", "O.", serves=("i", "j")),))) == [
        "Objectives o: shows i and j; an objective shows one intent working, so its check says which broke"]
    assert gaps(draft()) == []  # one statement a level: each serves the one above it
    assert problems(draft()) == []


def test_under_the_home_folder_the_governance_command_names_its_paths_from_a_tilde(tmp_path: Path) -> None:
    folder, answers = tmp_path / "gauges", answers_file(tmp_path, ANSWERS)
    written = cli("governance", folder, "--answers", answers, "--settled", env={**os.environ, "HOME": str(tmp_path)})
    assert written.returncode == 0, written.stderr
    assert written.stdout.startswith("wrote ~/gauges/GOVERNANCE.md\n")
    assert "governance=~/gauges/GOVERNANCE.md" in written.stdout and "onboard ~/gauges --project" in written.stdout
    again = cli("governance", folder, "--answers", answers, "--settled", env={**os.environ, "HOME": str(tmp_path)})
    assert again.stderr.startswith(f"{TECHNICAL_NAME}: error: ~/gauges/GOVERNANCE.md exists;"), again.stderr

def test_without_answers_the_command_writes_nothing_and_names_both_routes(tmp_path: Path) -> None:
    """The questions are asked in chat by the governance skill, never at a terminal: the command alone names the
    skill and the route for another agent tool, and asks nothing."""
    folder = tmp_path / "gauges"
    for args in ((), ("--settled",)):
        result = cli("governance", folder, *args, stdin="Tide gauges\n")
        assert result.returncode == 1
        assert result.stderr == "".join(f"{TECHNICAL_NAME}: error: {line}\n" for line in NO_ANSWERS.splitlines())
        assert result.stdout == "" and not folder.exists()


def test_answers_from_the_drafts_folder_stay_until_written_and_are_then_removed(tmp_path: Path, scratch_cache: Path) -> None:
    """The governance skill writes its answers in CranePM's drafts folder and names them by path (cranepm/cli/drafts.py)."""
    answers = drafts_folder() / "answers.json"
    answers.parent.mkdir(parents=True)
    answers.write_text(json.dumps(ANSWERS))
    folder = tmp_path / "gauges"
    assert cli("governance", folder, "--answers", answers).returncode == 0
    assert answers.exists()  # shown, not written: the draft stays for the next round
    written = cli("governance", folder, "--answers", answers, "--settled")
    assert written.returncode == 0, written.stderr
    assert (folder / GOVERNANCE_FILE).read_text() == WRITTEN and not answers.exists()
