"""`cranepm governance <folder> --revise` (cranepm/cli/revise.py) and the drafts folder (cranepm/cli/drafts.py).

A revision is checked by the interview's rule and refuses a slug the file's git history retired; not settled, it
prints the draft and its trace and changes nothing; settled, it commits the file alone in the folder's repository,
under the project's record, with the note and the trace of each statement new, changed or retired. A draft the
command took from the drafts folder is removed once written. Every repository, folder and settings file is a
scratch one; expected text is written by hand.
"""

import json
import os
import signal
import subprocess
import sys
from pathlib import Path

import pytest

from cranepm import TECHNICAL_NAME
from cranepm.cli import datahome
from cranepm.cli.drafts import drafts_folder
from cranepm.cli.governance import statements_in
from cranepm.cli.main import main
from cranepm.cli.interview import EXISTS, GOVERNANCE_FILE, RETIRED, REVISION_TRACE

ROOT = Path(__file__).resolve().parents[2]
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
def env(tmp_path: Path, scratch_cache: Path) -> dict[str, str]:
    """git with a scratch identity and no system configuration, running this tree's source, its drafts folder a
    scratch one."""
    config = tmp_path / "gitconfig"
    config.write_text("[user]\n\tname = test\n\temail = test@example.invalid\n[init]\n\tdefaultBranch = main\n")
    return {**os.environ, "PYTHONPATH": str(ROOT / "src"), "GIT_CONFIG_GLOBAL": str(config), "GIT_CONFIG_NOSYSTEM": "1"}


def git(folder: Path, env: dict[str, str], *args: str) -> str:
    return subprocess.run(["git", "-C", str(folder), *args], capture_output=True, text=True, env=env, check=True).stdout


def cranepm(env: dict[str, str], *args: str | Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run([sys.executable, "-m", "cranepm.cli.main", *map(str, args)], capture_output=True, text=True,
                          env=env, cwd=ROOT)


@pytest.fixture()
def place(tmp_path: Path, env: dict[str, str]) -> Path:
    """A place of PROJECT whose GOVERNANCE.md history retired radar-sites: FIRST, then LAST."""
    folder = tmp_path / "gauges"
    folder.mkdir()
    git(folder, env, "init", "-q")
    (folder / ".cranepm").write_text(f'project = "{PROJECT}"\n')
    (folder / GOVERNANCE_FILE).write_text(FIRST)
    git(folder, env, "add", "-A")
    git(folder, env, "commit", "-qm", "first")
    (folder / GOVERNANCE_FILE).write_text(LAST)
    git(folder, env, "commit", "-qam", "second")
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
    shown = cranepm(env, "governance", place, "--revise", "--answers", answers)
    assert shown.returncode == 0, shown.stderr
    assert shown.stdout.startswith(WRITTEN.replace("gauges.\n\n## Obj", "gauges.\n- tide-tables. Publish tables.\n\n## Obj"))
    assert (f"{REVISION_TRACE}\n- New: Purpose warn-early.\n- New: Intent tide-tables.\n"
            "- Changed: Objective gauges-report shows gauge-network.\n") in shown.stdout
    assert "Intent tide-tables: names no purpose it pursues" in shown.stdout  # the interview's gaps, as a first draft's
    assert (place / GOVERNANCE_FILE).read_text() == LAST and git(place, env, "rev-list", "--count", "HEAD") == "2\n"
    assert answers.exists()  # a draft stays until it is written


def test_a_statement_left_out_is_retired_in_the_trace() -> None:
    from cranepm.cli.interview import draft_from_answers, revision_trace
    dropped = draft_from_answers({**REVISED, "purpose": REVISED["purpose"][:1],
                                  "intent": [{"slug": "gauge-network", "text": "Run a network of gauges."}]}, "test")
    assert revision_trace(dropped, statements_in(FIRST)) == (
        f"{REVISION_TRACE}\n- Changed: Objective gauges-report shows gauge-network.\n- Retired: Intent radar-sites.\n")


def test_a_slug_the_history_retired_is_refused_and_nothing_changes(place: Path, env: dict[str, str]) -> None:
    reused = {**REVISED, "intent": [*REVISED["intent"], {"slug": "radar-sites", "text": "Run radar.", "pursues": ["warn-early"]}]}
    refused = cranepm(env, "governance", place, "--revise", "--answers", json.dumps(reused), "--settled")
    assert refused.returncode == 1
    assert f"Intent 'radar-sites': {RETIRED}" in refused.stderr
    assert (place / GOVERNANCE_FILE).read_text() == LAST and git(place, env, "rev-list", "--count", "HEAD") == "2\n"
    assert cranepm(env, "governance", place, "--revise", "--answers", json.dumps(REVISED)).returncode == 0  # the control


def test_a_revision_breaking_the_interviews_rule_is_refused(place: Path, env: dict[str, str]) -> None:
    unchecked = {**REVISED, "objectives": [{"slug": "gauges-report", "text": "Every gauge reports."}]}
    refused = cranepm(env, "governance", place, "--revise", "--answers", json.dumps(unchecked))
    assert refused.returncode == 1 and "Objectives 'gauges-report': the objective has no check" in refused.stderr


def test_a_settled_revision_is_committed_alone_with_the_note_and_the_trace(place: Path, env: dict[str, str],
                                                                         tmp_path: Path) -> None:
    (place / "notes.txt").write_text("mine, uncommitted\n")
    git(place, env, "add", "notes.txt")
    answers, note = draft("answers.json", json.dumps(REVISED)), draft("note.txt", "Objective: the gauges’ record.\n")
    done = cranepm(env, "governance", place, "--revise", "--answers", answers, "--note-file", note, "--settled")
    assert done.returncode == 0, done.stderr
    subject = f"chore({PROJECT}): governance revised, Tide gauges"
    assert done.stdout.endswith(f": {subject}\n{TRACED}")
    assert (place / GOVERNANCE_FILE).read_text() == WRITTEN
    assert git(place, env, "log", "-1", "--format=%B") == (
        f"{subject}\n\nObjective: the gauges’ record.\n\n{TRACED}\nRevised by {TECHNICAL_NAME} governance --revise: "
        f"{GOVERNANCE_FILE}.\n\n")
    assert git(place, env, "show", "--name-only", "--format=", "HEAD") == f"{GOVERNANCE_FILE}\n"
    assert git(place, env, "status", "--porcelain") == "A  notes.txt\n"  # what was staged stays staged, alone
    assert not answers.exists() and not note.exists()  # the drafts, once written, are gone
    again = cranepm(env, "governance", place, "--revise", "--answers", json.dumps(REVISED), "--settled")
    assert again.returncode == 1 and "nothing is revised" in again.stderr


def test_answers_outside_the_drafts_folder_are_the_users_and_stay(place: Path, env: dict[str, str], tmp_path: Path) -> None:
    mine = tmp_path / "answers.json"
    mine.write_text(json.dumps(REVISED))
    assert cranepm(env, "governance", place, "--revise", "--answers", mine, "--settled").returncode == 0
    assert mine.exists()


def test_a_first_draft_and_a_revision_each_refuse_the_others_folder(place: Path, env: dict[str, str], tmp_path: Path) -> None:
    new = cranepm(env, "governance", place, "--answers", json.dumps(REVISED))
    assert new.returncode == 1 and f"{GOVERNANCE_FILE} {EXISTS}" in new.stderr
    empty = tmp_path / "empty"
    empty.mkdir()
    revised = cranepm(env, "governance", empty, "--revise", "--answers", json.dumps(REVISED))
    assert revised.returncode == 1 and "does not exist; --revise revises a GOVERNANCE.md" in revised.stderr
    (tmp_path / "note.txt").write_text("A record.\n")
    noted = cranepm(env, "governance", empty, "--answers", json.dumps(REVISED), "--note-file", tmp_path / "note.txt")
    assert noted.returncode == 1 and "--note-file goes with --revise" in noted.stderr


def test_a_folder_that_is_no_place_is_refused(place: Path, env: dict[str, str]) -> None:
    (place / ".cranepm").unlink()
    refused = cranepm(env, "governance", place, "--revise", "--answers", json.dumps(REVISED))
    assert refused.returncode == 1 and "is no place of a project" in refused.stderr


ROOT_ID = "r00t0001"


@pytest.fixture()
def data_home(tmp_path: Path, env: dict[str, str]) -> Path:
    """A data home with no marker, as one outside the projects folder is: its root's GOVERNANCE.md, LAST, beside
    nodes.jsonl holding the root alone."""
    home = tmp_path / "plan"
    home.mkdir()
    git(home, env, "init", "-q")
    (home / "nodes.jsonl").write_text(json.dumps({"id": ROOT_ID, "kind": "project", "title": "Tide gauges",
                                                  "governance": GOVERNANCE_FILE, "category": "general"}) + "\n")
    (home / GOVERNANCE_FILE).write_text(LAST)
    git(home, env, "add", "-A")
    git(home, env, "commit", "-qm", "first")
    return home


def test_the_roots_revision_is_committed_in_the_data_home_as_the_roots_record(data_home: Path, env: dict[str, str]) -> None:
    done = cranepm(env, "governance", data_home, "--revise", "--answers", json.dumps(REVISED), "--settled")
    assert done.returncode == 0, done.stderr
    assert git(data_home, env, "log", "-1", "--format=%s") == f"chore({ROOT_ID}): governance revised, Tide gauges\n"
    assert (data_home / GOVERNANCE_FILE).read_text() == WRITTEN


def test_the_roots_revision_waits_for_the_data_homes_writers_lock(data_home: Path, env: dict[str, str],
                                                                  monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(datahome, "LOCK_WAIT", 0.3)
    holder = subprocess.Popen([sys.executable, "-c", (
        "import sys, time; from pathlib import Path; from cranepm.cli.datahome import locked\n"
        "with locked(Path(sys.argv[1])):\n    print('held', flush=True); time.sleep(60)"), str(data_home)],
        stdout=subprocess.PIPE, text=True, env=env)
    try:
        assert holder.stdout is not None and holder.stdout.readline() == "held\n"
        refused = main(["governance", str(data_home), "--revise", "--answers", json.dumps(REVISED), "--settled"])
        assert refused != 0
        assert (data_home / GOVERNANCE_FILE).read_text() == LAST and git(data_home, env, "rev-list", "--count", "HEAD") == "1\n"
    finally:
        holder.send_signal(signal.SIGKILL)
        holder.wait(timeout=10)


def test_every_slug_of_an_earlier_form_is_read() -> None:
    earlier = "# G\n\n## Purpose\n- p-one. P.\n  Pursues: nothing.\n\n## Intent\n<!--\n- hidden. H.\n-->\n- i-one. I.\n" \
              "Not a statement\n\n## Objectives\n- o-one. O. Check: c.\n\n## Scope\n- in-scope. A scope item.\n"
    assert statements_in(earlier) == {"p-one": ("purpose", "P. Pursues: nothing.", ""), "i-one": ("intent", "I. Not a statement", ""),
                                      "o-one": ("objectives", "O", "c.")}
