"""`cranepm governance <folder> --revise` (cranepm/cli/revise.py) and the drafts folder (cranepm/cli/drafts.py).

A revision is checked by the interview's rule and refuses a slug the file's git history retired; not settled, it
prints the draft and its trace and changes nothing; settled, it commits the file alone in the folder's repository,
under the project's record, with the note and the trace of each statement new, changed or retired. A draft the
command took from the drafts folder is removed once written. Every repository, folder and settings file is a
scratch one; expected text is written by hand.
"""

import json
import time
import os
from pathlib import Path

import pytest

from cranepm import TECHNICAL_NAME
from cranepm.cli import datahome
from cranepm.cli.drafts import drafts_folder
from cranepm.cli.governance import statements_in
from cranepm.cli.interview import EXISTS, GOVERNANCE_FILE, RETIRED, REVISION_TRACE
from cranepm.cli.serving import SERVES_KEY
from conftest import as_program, cli, settings_naming
from datahome_builder import project_record, records, task_record, write_data_home, write_records
from scratch_git import commit_all, git
from scratch_governance import FIXTURE_ROOT

PROJECT = "abcd1234"
FIRST = """# Governance of Tide gauges

## Purpose
- know-the-tide. The coast's tides are known.

## Intent
- gauge-network. Run a network of gauges.
- radar-sites. Run radar sites.

## Objectives
- gauges-report. Every gauge reports each hour. Check: the hourly log has no gap.
"""
LAST = FIRST.replace("- radar-sites. Run radar sites.\n", "")  # the second commit retires radar-sites
REVISED = {
    "title": "Tide gauges",
    "purpose": [{"slug": "know-the-tide", "text": "The coast's tides are known."},
                {"slug": "warn-early", "text": "Floods are warned of early."}],
    "intent": [{"slug": "gauge-network", "text": "Run a network of gauges.", "pursues": ["know-the-tide", "warn-early"]}],
    "objectives": [{"slug": "gauges-report", "text": "Every gauge reports each minute.", "check": "the log has no gap",
                    "shows": ["gauge-network"]}],
}
WRITTEN = """# Governance of Tide gauges

## Purpose
- know-the-tide. The coast's tides are known.
- warn-early. Floods are warned of early.

## Intent
- gauge-network. Run a network of gauges.

## Objectives
- gauges-report. Every gauge reports each minute. Check: the log has no gap.
"""
TRACED = f"""{REVISION_TRACE}
- New: Purpose warn-early.
- Changed: Objective gauges-report shows gauge-network.
"""


@pytest.fixture()
def env(scratch_cache: Path) -> dict[str, str]:
    """The test's environment, its drafts folder a scratch one of its own."""
    return dict(os.environ)


@pytest.fixture()
def place(tmp_path: Path, env: dict[str, str]) -> Path:
    """A place of PROJECT whose GOVERNANCE.md history retired radar-sites: FIRST, then LAST."""
    folder = tmp_path / "gauges"
    folder.mkdir()
    git(folder, "init", "-q", env=env)
    (folder / ".cranepm").write_text(f'project = "{PROJECT}"\n')
    (folder / GOVERNANCE_FILE).write_text(FIRST)
    git(folder, "add", "-A", env=env)
    git(folder, "commit", "-qm", "first", env=env)
    (folder / GOVERNANCE_FILE).write_text(LAST)
    git(folder, "commit", "-qam", "second", env=env)
    return folder


def draft(name: str, text: str) -> Path:
    """A draft written where an agent writes it, the drafts folder."""
    path = drafts_folder() / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    return path


def test_a_revision_not_settled_prints_the_draft_and_its_trace_and_changes_nothing(place: Path, env: dict[str, str]) -> None:
    answers = draft("answers.json", json.dumps({**REVISED, "intent": [*REVISED["intent"],
                                                                      {"slug": "tide-tables", "text": "Publish tables."}]}))
    shown = cli("governance", place, "--revise", "--answers", answers, env=env)
    assert shown.returncode == 0, shown.stderr
    assert shown.stdout.startswith(WRITTEN.replace("gauges.\n\n## Obj", "gauges.\n- tide-tables. Publish tables.\n\n## Obj"))
    assert (f"{REVISION_TRACE}\n- New: Purpose warn-early.\n- New: Intent tide-tables.\n"
            "- Changed: Objective gauges-report shows gauge-network.\n") in shown.stdout
    assert "Intent tide-tables: names no purpose it pursues" in shown.stdout  # the interview's gaps, as a first draft's
    assert (place / GOVERNANCE_FILE).read_text() == LAST and git(place, "rev-list", "--count", "HEAD", env=env) == "2\n"
    assert answers.exists()  # a draft stays until it is written


def test_a_statement_left_out_is_retired_in_the_trace() -> None:
    from cranepm.cli.interview import draft_from_answers, revision_trace
    dropped = draft_from_answers({**REVISED, "purpose": REVISED["purpose"][:1],
                                  "intent": [{"slug": "gauge-network", "text": "Run a network of gauges."}]}, "test")
    assert revision_trace(dropped, statements_in(FIRST)) == (
        f"{REVISION_TRACE}\n- Changed: Objective gauges-report shows gauge-network.\n- Retired: Intent radar-sites.\n")


def test_a_slug_the_history_retired_is_refused_and_nothing_changes(place: Path, env: dict[str, str]) -> None:
    reused = {**REVISED, "intent": [*REVISED["intent"], {"slug": "radar-sites", "text": "Run radar.", "pursues": ["warn-early"]}]}
    refused = cli("governance", place, "--revise", "--answers", json.dumps(reused), "--settled", env=env)
    assert refused.returncode == 1
    assert f"Intent 'radar-sites': {RETIRED}" in refused.stderr
    assert (place / GOVERNANCE_FILE).read_text() == LAST and git(place, "rev-list", "--count", "HEAD", env=env) == "2\n"
    assert cli("governance", place, "--revise", "--answers", json.dumps(REVISED), env=env).returncode == 0  # the control


def test_a_retired_slug_restored_as_the_statement_it_was_is_taken(place: Path, env: dict[str, str]) -> None:
    """A revision reverted and made again restores its statements as they were: each means what the tasks citing it
    meant, so its slug comes back; the same slug with another text, above, is still refused."""
    restored = {**REVISED, "intent": [*REVISED["intent"], {"slug": "radar-sites", "text": "Run radar sites.",
                                                           "pursues": ["warn-early"]}]}
    done = cli("governance", place, "--revise", "--answers", json.dumps(restored), "--settled", env=env)
    assert done.returncode == 0, done.stderr
    assert "- radar-sites. Run radar sites.\n" in (place / GOVERNANCE_FILE).read_text()


def test_a_retired_slug_restored_in_another_section_is_refused(place: Path, env: dict[str, str]) -> None:
    moved = {**REVISED, "objectives": [*REVISED["objectives"], {"slug": "radar-sites", "text": "Run radar sites.",
                                                                "check": "the sites report", "shows": ["gauge-network"]}]}
    refused = cli("governance", place, "--revise", "--answers", json.dumps(moved), env=env)
    assert refused.returncode == 1 and f"Objectives 'radar-sites': {RETIRED}" in refused.stderr


def test_a_revision_breaking_the_interviews_rule_is_refused(place: Path, env: dict[str, str]) -> None:
    unchecked = {**REVISED, "objectives": [{"slug": "gauges-report", "text": "Every gauge reports."}]}
    refused = cli("governance", place, "--revise", "--answers", json.dumps(unchecked), env=env)
    assert refused.returncode == 1 and "Objectives 'gauges-report': the objective has no check" in refused.stderr


def test_a_settled_revision_is_committed_alone_with_the_note_and_the_trace(place: Path, env: dict[str, str],
                                                                         tmp_path: Path) -> None:
    (place / "notes.txt").write_text("mine, uncommitted\n")
    git(place, "add", "notes.txt", env=env)
    answers, note = draft("answers.json", json.dumps(REVISED)), draft("note.txt", "Objective: the gauges’ record.\n")
    done = cli("governance", place, "--revise", "--answers", answers, "--note-file", note, "--settled", env=env)
    assert done.returncode == 0, done.stderr
    subject = f"chore({PROJECT}): governance revised, Tide gauges"
    assert done.stdout.endswith(f": {subject}\n{TRACED}")
    assert (place / GOVERNANCE_FILE).read_text() == WRITTEN
    assert git(place, "log", "-1", "--format=%B", env=env) == (
        f"{subject}\n\nObjective: the gauges’ record.\n\n{TRACED}\nRevised by {TECHNICAL_NAME} governance --revise: "
        f"{GOVERNANCE_FILE}.\n\n")
    assert git(place, "show", "--name-only", "--format=", "HEAD", env=env) == f"{GOVERNANCE_FILE}\n"
    assert git(place, "status", "--porcelain", env=env) == "A  notes.txt\n"  # what was staged stays staged, alone
    assert not answers.exists() and not note.exists()  # the drafts, once written, are gone
    again = cli("governance", place, "--revise", "--answers", json.dumps(REVISED), "--settled", env=env)
    assert again.returncode == 1 and "nothing is revised" in again.stderr


def test_answers_outside_the_drafts_folder_are_the_users_and_stay(place: Path, env: dict[str, str], tmp_path: Path) -> None:
    mine = tmp_path / "answers.json"
    mine.write_text(json.dumps(REVISED))
    assert cli("governance", place, "--revise", "--answers", mine, "--settled", env=env).returncode == 0
    assert mine.exists()


def test_a_first_draft_and_a_revision_each_refuse_the_others_folder(place: Path, env: dict[str, str], tmp_path: Path) -> None:
    new = cli("governance", place, "--answers", json.dumps(REVISED), env=env)
    assert new.returncode == 1 and f"{GOVERNANCE_FILE} {EXISTS}" in new.stderr
    empty = tmp_path / "empty"
    empty.mkdir()
    revised = cli("governance", empty, "--revise", "--answers", json.dumps(REVISED), env=env)
    assert revised.returncode == 1 and "does not exist; --revise revises a GOVERNANCE.md" in revised.stderr
    (tmp_path / "note.txt").write_text("A record.\n")
    noted = cli("governance", empty, "--answers", json.dumps(REVISED), "--note-file", tmp_path / "note.txt", env=env)
    assert noted.returncode == 1 and "--note-file goes with --revise" in noted.stderr


def test_a_folder_that_is_no_place_is_refused(place: Path, env: dict[str, str]) -> None:
    (place / ".cranepm").unlink()
    refused = cli("governance", place, "--revise", "--answers", json.dumps(REVISED), env=env)
    assert refused.returncode == 1 and "is no place of a project" in refused.stderr


ROOT_ID = "r00t0001"


@pytest.fixture()
def data_home(tmp_path: Path, env: dict[str, str]) -> Path:
    """A data home with no marker, as one outside the projects folder is: its root's GOVERNANCE.md, LAST, beside
    nodes.jsonl holding the root alone."""
    home = tmp_path / "plan"
    home.mkdir()
    git(home, "init", "-q", env=env)
    (home / "nodes.jsonl").write_text(json.dumps(project_record(ROOT_ID, "Tide gauges", governance=GOVERNANCE_FILE,
                                                                category="general")) + "\n")
    (home / GOVERNANCE_FILE).write_text(LAST)
    git(home, "add", "-A", env=env)
    git(home, "commit", "-qm", "first", env=env)
    return home


def test_the_roots_revision_is_committed_in_the_data_home_as_the_roots_record(data_home: Path, env: dict[str, str]) -> None:
    done = cli("governance", data_home, "--revise", "--answers", json.dumps(REVISED), "--settled", env=env)
    assert done.returncode == 0, done.stderr
    assert git(data_home, "log", "-1", "--format=%s", env=env) == f"chore({ROOT_ID}): governance revised, Tide gauges\n"
    assert (data_home / GOVERNANCE_FILE).read_text() == WRITTEN


def test_the_roots_revision_waits_for_the_data_homes_writers_lock(data_home: Path, env: dict[str, str],
                                                                  monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(datahome, "LOCK_WAIT", 0.3)
    with datahome.locked(data_home):  # held by this process on a handle of its own, as another writer holds it
        refused = cli("governance", data_home, "--revise", "--answers", json.dumps(REVISED), "--settled")
    assert refused.returncode != 0
    assert (data_home / GOVERNANCE_FILE).read_text() == LAST and git(data_home, "rev-list", "--count", "HEAD", env=env) == "1\n"


def test_every_slug_of_an_earlier_form_is_read() -> None:
    earlier = "# G\n\n## Purpose\n- p-one. P.\n  Pursues: nothing.\n\n## Intent\n<!--\n- hidden. H.\n-->\n- i-one. I.\n" \
              "Not a statement\n\n## Objectives\n- o-one. O. Check: c.\n\n## Scope\n- in-scope. A scope item.\n"
    assert statements_in(earlier) == {"p-one": ("purpose", "P. Pursues: nothing.", ""), "i-one": ("intent", "I. Not a statement", ""),
                                      "o-one": ("objectives", "O", "c.")}


# A revision that retires an objective open tasks serve names each and asks which of the file's objectives it serves
# now; the answers' serves gives them, and the revision and the tasks are written so the data home loads throughout.
# Done and cancelled tasks keep what they served.

RETIRING = {**REVISED, "objectives": [{"slug": "gauges-log", "text": "The log holds every reading.",
                                       "check": "the log has no gap", "shows": ["gauge-network"]}]}
OPEN_TASK, STARTED_TASK, DONE_TASK = "tsk00001", "tsk00002", "tsk00003"
AT = "2026-11-16T14:00:00Z"


@pytest.fixture()
def plan(tmp_path: Path, place: Path, env: dict[str, str]) -> Path:
    """The settings' data home, the fixture's, with PROJECT under its root, pointing to `place`'s GOVERNANCE.md, and
    three tasks serving gauges-report: one not started, one in progress, one done."""
    home = write_data_home(tmp_path / "plan")
    write_records(home, [*records(home), project_record(PROJECT, "Tide gauges", FIXTURE_ROOT,
                                                         governance=str(place / GOVERNANCE_FILE)),
                         task_record(OPEN_TASK, PROJECT, "gauges-report"),
                         task_record(STARTED_TASK, PROJECT, "gauges-report", status="in_progress", actual_start=AT,
                                     remaining_hours=1),
                         task_record(DONE_TASK, PROJECT, "gauges-report", status="done", actual_start=AT,
                                     actual_finish=AT)])
    commit_all(home, "a project of tide gauges")
    settings_naming(home)
    return home


def serves(home: Path) -> dict[str, list[str]]:
    return {r["id"]: r.get("serves", []) for r in records(home) if r["id"] in (OPEN_TASK, STARTED_TASK, DONE_TASK)}


def test_a_revision_retiring_an_objective_open_tasks_serve_names_each_and_asks(place: Path, plan: Path,
                                                                               env: dict[str, str]) -> None:
    shown = cli("governance", place, "--revise", "--answers", json.dumps(RETIRING), env=env)
    assert shown.returncode == 0, shown.stderr
    assert (f"Open tasks of project {PROJECT} to serve objectives the file holds, since they serve an objective the "
            f"revision retires or none: the answers' {SERVES_KEY} gives each the objectives it serves, "
            '{"<task id>": ["<objective>", ...]}, from gauges-log. Done and cancelled tasks keep what they served.\n'
            f"- {OPEN_TASK}  Work {OPEN_TASK}: serves gauges-report; not yet answered\n"
            f"- {STARTED_TASK}  Work {STARTED_TASK}: serves gauges-report; not yet answered\n") in shown.stdout
    assert DONE_TASK not in shown.stdout
    assert (place / GOVERNANCE_FILE).read_text() == LAST


def test_a_settled_revision_with_an_open_task_unanswered_is_refused_and_writes_nothing(place: Path, plan: Path,
                                                                                      env: dict[str, str]) -> None:
    heads = git(place, "rev-parse", "HEAD", env=env), git(plan, "rev-parse", "HEAD", env=env)
    answers = {**RETIRING, SERVES_KEY: {OPEN_TASK: ["gauges-log"]}}
    refused = cli("governance", place, "--revise", "--answers", json.dumps(answers), "--settled", env=env)
    assert refused.returncode == 1
    assert f"- {STARTED_TASK}  Work {STARTED_TASK}: serves gauges-report; not yet answered" in refused.stderr
    assert (git(place, "rev-parse", "HEAD", env=env), git(plan, "rev-parse", "HEAD", env=env)) == heads
    assert (place / GOVERNANCE_FILE).read_text() == LAST


@pytest.mark.parametrize(("given", "said"), [
    ({DONE_TASK: ["gauges-log"]}, f"{SERVES_KEY} {DONE_TASK}: task {DONE_TASK} (Work {DONE_TASK}) is done, and a done or "
                                  "cancelled task keeps what it served"),
    ({OPEN_TASK: ["gauges-report"]}, f"{SERVES_KEY} {OPEN_TASK}: gauges-report is no objective of the file, whose "
                                     "objectives are gauges-log"),
    ({"zzzz9999": ["gauges-log"]}, f"{SERVES_KEY} zzzz9999: no task zzzz9999 in"),
], ids=["done-task", "retired-objective", "no-task"])
def test_an_answer_that_re_points_no_open_task_of_the_project_to_its_objectives_is_refused(
        place: Path, plan: Path, env: dict[str, str], given: dict[str, list[str]], said: str) -> None:
    answers = {**RETIRING, SERVES_KEY: {OPEN_TASK: ["gauges-log"], STARTED_TASK: ["gauges-log"], **given}}
    refused = cli("governance", place, "--revise", "--answers", json.dumps(answers), "--settled", env=env)
    assert refused.returncode == 1 and said in refused.stderr, refused.stderr
    assert (place / GOVERNANCE_FILE).read_text() == LAST


def test_a_settled_revision_commits_the_file_then_re_points_its_open_tasks_and_the_data_home_loads(
        place: Path, plan: Path, env: dict[str, str], tmp_path: Path) -> None:
    answers = {**RETIRING, SERVES_KEY: {OPEN_TASK: ["gauges-log"], STARTED_TASK: ["gauges-log"]}}
    done = cli("governance", place, "--revise", "--answers", json.dumps(answers), "--settled", env=env)
    assert done.returncode == 0, done.stderr
    revision = git(place, "rev-parse", "--short", "HEAD", env=env).strip()
    assert serves(plan) == {OPEN_TASK: ["gauges-log"], STARTED_TASK: ["gauges-log"], DONE_TASK: ["gauges-report"]}
    assert git(plan, "log", "-1", "--format=%B", env=env) == (
        f"chore({PROJECT}): serves re-pointed, Tide gauges\n\nOpen tasks re-pointed to the objectives of the revision "
        f"{place} {revision}; done and cancelled tasks keep what they served:\n"
        f"- {OPEN_TASK}  Work {OPEN_TASK}: serves gauges-log; served gauges-report.\n"
        f"- {STARTED_TASK}  Work {STARTED_TASK}: serves gauges-log; served gauges-report.\n\n")
    assert git(plan, "status", "--porcelain", env=env) == ""
    assert "re-pointed 2 open tasks, committed in the data home as" in done.stdout
    assert cli("load", "--db", tmp_path / "s.db", env=env).returncode == 0


def test_with_no_change_it_asks_of_open_tasks_the_file_no_longer_serves_and_re_points_them(
        place: Path, plan: Path, env: dict[str, str], tmp_path: Path) -> None:
    """A revision made outside CranePM, here a commit by hand, makes open tasks serve an objective the file no longer
    holds: run with no answers, the command names them; with the answers' serves alone, it re-points them, the file
    unchanged, and the data home loads."""
    (place / GOVERNANCE_FILE).write_text(LAST.replace("gauges-report. Every gauge reports each hour.",
                                                      "gauges-log. The log holds every reading."))
    git(place, "commit", "-qam", "by hand", env=env)
    assert cli("load", "--db", tmp_path / "s.db", env=env).returncode == 1
    asked = cli("governance", place, "--revise", env=env)
    assert asked.returncode == 0, asked.stderr
    assert "since they serve an objective its GOVERNANCE.md no longer holds or none" in asked.stdout
    assert f"- {OPEN_TASK}  Work {OPEN_TASK}: serves gauges-report; not yet answered" in asked.stdout
    answers = {SERVES_KEY: {OPEN_TASK: ["gauges-log"], STARTED_TASK: ["gauges-log"]}}
    head = git(place, "rev-parse", "HEAD", env=env)
    done = cli("governance", place, "--revise", "--answers", json.dumps(answers), "--settled", env=env)
    assert done.returncode == 0, done.stderr
    assert git(place, "rev-parse", "HEAD", env=env) == head  # the file is not committed again
    assert serves(plan)[OPEN_TASK] == ["gauges-log"] and serves(plan)[DONE_TASK] == ["gauges-report"]
    assert cli("load", "--db", tmp_path / "s.db", env=env).returncode == 0
    again = cli("governance", place, "--revise", env=env)
    assert again.stdout.startswith(f"Every open task of project {PROJECT} serves objectives")


def test_control_a_revision_keeping_every_objective_its_open_tasks_serve_asks_nothing(place: Path, plan: Path,
                                                                                      env: dict[str, str]) -> None:
    shown = cli("governance", place, "--revise", "--answers", json.dumps(REVISED), env=env)
    assert shown.returncode == 0 and "Open tasks of project" not in shown.stdout
    assert cli("governance", place, "--revise", "--answers", json.dumps(REVISED), "--settled", env=env).returncode == 0
    assert git(plan, "log", "-1", "--format=%s", env=env) == "a project of tide gauges\n"


@as_program
def test_a_settled_revision_in_an_onboarded_place_waits_on_no_hook(tmp_path: Path, env: dict[str, str]) -> None:
    """The revision holds the data home's lock across its commits, and the place's post-commit hook, which onboarding
    installs, records the revision's commit, CranePM's own record of the project, which changes no task and so takes
    no lock: the revision does not wait out the hook's bound on the lock, LOCK_WAIT."""
    home = settings_naming(write_data_home(tmp_path / "plan"), tmp_path)
    place = tmp_path / "gauges"
    place.mkdir()
    git(place, "init", "-q", env=env)
    (place / GOVERNANCE_FILE).write_text(LAST)
    git(place, "add", "-A", env=env)
    git(place, "commit", "-qm", "first", env=env)
    write_records(home, [*records(home), project_record(PROJECT, "Tide gauges", FIXTURE_ROOT,
                                                         governance=str(place / GOVERNANCE_FILE)),
                         task_record(OPEN_TASK, PROJECT, "gauges-report")])
    commit_all(home, "a project of tide gauges")
    onboarded = cli("onboard", place, "--project", PROJECT, env=env)
    assert onboarded.returncode == 0, onboarded.stderr
    answers = {**RETIRING, SERVES_KEY: {OPEN_TASK: ["gauges-log"]}}
    started = time.monotonic()
    done = cli("governance", place, "--revise", "--answers", json.dumps(answers), "--settled", env=env)
    took = time.monotonic() - started
    assert done.returncode == 0, done.stderr
    assert took < datahome.LOCK_WAIT / 3 and "warning" not in done.stderr, (took, done.stderr)
    assert serves(home) == {OPEN_TASK: ["gauges-log"]}


def test_the_roots_revision_and_its_tasks_are_one_commit_in_the_data_home(tmp_path: Path, env: dict[str, str]) -> None:
    home = write_data_home(tmp_path / "rooted")
    (home / GOVERNANCE_FILE).write_text(LAST)
    write_records(home, [*({**r, "governance": GOVERNANCE_FILE} if r["id"] == FIXTURE_ROOT else r for r in records(home)),
                         task_record(OPEN_TASK, FIXTURE_ROOT, "gauges-report")])
    commit_all(home, "the root's governance in the data home")
    answers = {**RETIRING, SERVES_KEY: {OPEN_TASK: ["gauges-log"]}}
    done = cli("governance", home, "--revise", "--answers", json.dumps(answers), "--settled", env=env)
    assert done.returncode == 0, done.stderr
    assert git(home, "show", "--name-only", "--format=", "HEAD", env=env) == f"{GOVERNANCE_FILE}\nnodes.jsonl\n"
    assert serves(home) == {OPEN_TASK: ["gauges-log"]} and git(home, "status", "--porcelain", env=env) == ""
    assert cli("load", "--data-home", home, "--db", tmp_path / "s.db", env=env).returncode == 0
