"""`cranepm what-if`: changes in the words of `cranepm add` and `cranepm edit`, several
joined by `then`, made to a copy of a scratch data home's nodes and scheduled, with what moved printed
and nothing stored. What moves is tested in tests/engine/test_whatif.py; this checks the words, the
report's form and that the data home is left as it was.
"""

import subprocess
import sys
from pathlib import Path

import pytest

from datahome_builder import commit_all, git, write_data_home
from scratch_governance import FIXTURE_ZONE
from conftest import zone_named
from cranepm import TECHNICAL_NAME

ROOT = Path(__file__).resolve().parents[2]
DATA_DATE = "2026-11-16T14:00:00Z"
pytestmark = zone_named(FIXTURE_ZONE)


def cli(*args: str | Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run([sys.executable, "-m", "cranepm.cli.main", *map(str, args)], capture_output=True, text=True,
                          cwd=ROOT)


@pytest.fixture()
def home(tmp_path: Path) -> Path:
    built = write_data_home(tmp_path / "data")
    commit_all(built, "fixture as a data home")
    return built


def what_if(home: Path, *words: str) -> subprocess.CompletedProcess[str]:
    return cli("what-if", "--data-home", home, "--data-date", DATA_DATE, *words)


def test_an_edit_prints_what_moved_and_changes_nothing_stored(home: Path) -> None:
    before = (home / "nodes.jsonl").read_bytes()
    result = what_if(home, "edit", "s45tvwmk", "hours=40")
    assert result.returncode == 0, result.stderr
    lines = result.stdout.splitlines()
    assert lines[0] == "WHAT IF at Mon 2026-11-16 09:00 EST: edit s45tvwmk hours=40"
    assert [line for line in lines if line.isupper()] == ["FINISH DATES", "NEWLY WILL MISS", "WEEKLY HOURS"]
    assert "- s45tvwmk  Write draft  Wed 2026-11-18 15:00 EST -> " in result.stdout
    assert "- yqkddq13  Talk at group meeting  " in result.stdout
    assert git(home, "status", "--porcelain") == "" and (home / "nodes.jsonl").read_bytes() == before


def test_changes_joined_by_then_are_made_in_turn_an_added_task_named_by_its_title(home: Path) -> None:
    result = what_if(home, "edit", "s45tvwmk", "hours=4", "then", "add", "task", "parent=0ga8bnxh",
                     "title=Referee report", "purpose=Why.", "acceptance_criteria=Sent.", "type=papers",
                     "owner=human", "hours=6", "serves=contract-carries")
    assert result.returncode == 0, result.stderr
    assert "  Referee report  added, finish " in result.stdout
    assert "- s45tvwmk  Write draft  Wed 2026-11-18 15:00 EST -> Wed 2026-11-18 11:00 EST (-4 h)" in result.stdout
    assert git(home, "status", "--porcelain") == ""


def test_nothing_moved_says_none_in_each_section(home: Path) -> None:
    result = what_if(home, "edit", "s45tvwmk", "title=Write the draft")
    assert result.returncode == 0, result.stderr
    assert result.stdout.split("\n", 1)[1] == "\nFINISH DATES\n- none\n\nNEWLY WILL MISS\n- none\n\nWEEKLY HOURS\n- none\n"


def test_a_change_is_read_by_the_words_of_cranepm_edit_and_refused_alike(home: Path) -> None:
    tried = what_if(home, "edit", "s45tvwmk", "hours=many")
    made = cli("edit", "s45tvwmk", "hours=many", "--data-home", home)
    assert tried.returncode == made.returncode == 1
    assert tried.stderr.splitlines()[-1] == made.stderr.splitlines()[-1] == f"{TECHNICAL_NAME}: error: hours takes a number of hours, got 'many'"


@pytest.mark.parametrize("words, reason", [
    (("edit", "s45tvwmk", "hours=4", "then"), "got 'nothing'"),
    (("move", "s45tvwmk"), "got 'move s45tvwmk'"),
])
def test_a_change_that_is_not_add_or_edit_is_refused(home: Path, words: tuple[str, ...], reason: str) -> None:
    result = cli("what-if", "--data-home", home, "--data-date", DATA_DATE, *words)
    assert result.returncode == 1 and reason in result.stderr, result.stderr
