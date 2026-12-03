"""`cranepm health` on the fixture's data home with planted faults: a task whose
hard deadline has passed, a baseline it has slipped against, an at-risk threshold set in user.toml
and a budget overrun. The sections come in a fixed order, each task named by its id with its title
beside it, and a section with nothing in it says so. What each finding holds is
tested in tests/engine/test_health.py; this checks what the command prints and reads.
"""

import json
import subprocess
import sys
from pathlib import Path

import pytest

from datahome_builder import update_node, write_data_home
from scratch_governance import FIXTURE_ZONE
from conftest import zone_named

ROOT = Path(__file__).resolve().parents[2]
DATA_DATE = "2026-11-16T14:00:00Z"
pytestmark = zone_named(FIXTURE_ZONE)
SECTIONS = ["LATE", "WILL MISS: HARD DEADLINES", "WILL MISS: SOFT DEADLINES", "AT RISK: CRITICAL (NO FLOAT)",
            "AT RISK: UNDER 8 WORKING HOURS OF FLOAT",
            "SLIPPED", "BUDGETS",
            "WEEKS: ALEX'S HOURS BY CATEGORY AGAINST ITS WEEKLY TARGET, AND THE HOURS FREE"]


def cli(*args: str | Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run([sys.executable, "-m", "cranepm.cli.main", *map(str, args)], capture_output=True, text=True,
                          cwd=ROOT)


def health(home: Path, *extra: str) -> str:
    db = home.parent / "store.db"
    loaded = cli("load", "--data-home", home, "--db", db)
    assert loaded.returncode == 0, loaded.stderr
    result = cli("health", "--db", db, "--data-date", DATA_DATE, *extra)
    assert result.returncode == 0, result.stderr
    return result.stdout


def section(text: str, title: str) -> list[str]:
    """The lines under `title`, up to the blank line that ends it."""
    lines = text.splitlines()
    start = lines.index(title) + 1
    end = lines.index("", start) if "" in lines[start:] else len(lines)
    return lines[start:end]


@pytest.fixture()
def home(tmp_path: Path) -> Path:
    return write_data_home(tmp_path / "data")


def test_the_sections_come_in_the_specs_order_and_an_empty_one_says_so(home: Path) -> None:
    text = health(home)
    assert text.splitlines()[0] == "HEALTH at Mon 2026-11-16 09:00 EST, no baseline saved"
    assert [line for line in text.splitlines() if line in SECTIONS] == SECTIONS
    assert section(text, "LATE") == ["- none"]
    assert section(text, "BUDGETS") == ["- none set"]
    assert section(text, "SLIPPED") == ["- no baseline saved; save one with `cranepm baseline save <name>`, then `cranepm load`"]


def test_a_passed_hard_deadline_is_late_and_will_miss_with_its_title_beside_its_id(home: Path) -> None:
    update_node(home, "qm4gpp99", deadline={"at": "2026-11-13T22:00:00Z", "kind": "hard"})
    text = health(home)
    assert section(text, "LATE") == ["- qm4gpp99  Order poster tube  hard deadline Fri 2026-11-13 17:00 EST"]
    [missed] = section(text, "WILL MISS: HARD DEADLINES")
    assert missed.startswith("- qm4gpp99  Order poster tube  ") and missed.endswith(
        " h past its deadline Fri 2026-11-13 17:00 EST")
    assert section(text, "WILL MISS: SOFT DEADLINES")[0].startswith("- f84kdjss  Collect conference dates  ")


def test_at_risk_parts_critical_tasks_from_those_under_the_threshold_set_in_user_toml(home: Path) -> None:
    text = health(home)
    critical = section(text, "AT RISK: CRITICAL (NO FLOAT)")
    assert critical[0].startswith("- f84kdjss  Collect conference dates  float -1 h, ")
    assert all(float(line.split("float ")[1].split(" h")[0]) <= 0 for line in critical)
    assert [line.split("  ")[0] for line in section(text, "AT RISK: UNDER 8 WORKING HOURS OF FLOAT")] == ["- e3vnz0s7"]
    (home / "user.toml").write_text((home / "user.toml").read_text() + "\n[health]\nat_risk_float_hours = 0.5\n")
    text = health(home)
    assert section(text, "AT RISK: UNDER 0.5 WORKING HOURS OF FLOAT") == ["- none"]
    assert section(text, "AT RISK: CRITICAL (NO FLOAT)") == critical


def test_slipped_names_the_baseline_compared_and_each_task_later_than_in_it(home: Path) -> None:
    (home / "baselines").mkdir()
    (home / "baselines" / "b7p1an00.json").write_text(json.dumps({
        "name": "plan", "savedAt": "2026-11-13T14:00:00Z", "dataDate": "2026-11-13T14:00:00Z",
        "dataHomeCommit": None, "inputsChangedSinceCommit": False,
        "tasks": {"s45tvwmk": {"start": "2026-11-13T14:00:00Z", "finish": "2026-11-13T22:00:00Z"}}}))
    text = health(home)
    assert text.splitlines()[0] == ("HEALTH at Mon 2026-11-16 09:00 EST, against baseline 'plan' (b7p1an00), "
                                    "saved Fri 2026-11-13 09:00 EST")
    [slipped] = section(text, "SLIPPED")
    assert slipped.startswith("- s45tvwmk  Write draft  finish Fri 2026-11-13 17:00 EST -> ")
    assert "no baseline" in cli("health", "--db", home.parent / "store.db", "--data-date", DATA_DATE,
                                "--baseline", "other").stderr


def test_a_budget_used_past_its_capacity_is_reported_over(home: Path) -> None:
    (home / "user.toml").write_text((home / "user.toml").read_text() + '\n[[resources]]\nid = "claude"\n'
                                    'name = "Claude usage"\nkind = "budget"\nunit = "dollars"\ncapacity = 2\n')
    update_node(home, "qm4gpp99", usage={"claude": 3})
    assert section(health(home), "BUDGETS") == ["- Claude usage (claude): 3 of 2 dollars, over by 1"]
