"""The CLI end to end.

The fixture's data home, loaded and exported through the command at the fixture's data
date, give contract/fixtures/minimal.json. Its planted error, kvksfbxw's lag changed from
2 h to 3 h, must give a different file whose differences name kvksfbxw. A dependency cycle fails
the export naming its tasks.
"""

import json
import subprocess
import sys
from importlib.metadata import version
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator

from datahome_builder import update_node, write_data_home
from scratch_governance import fixture_home, scratch_governance
from cranepm import TECHNICAL_NAME

ROOT = Path(__file__).resolve().parents[2]
FIXTURE = ROOT / "contract" / "fixtures" / "minimal.json"
FIXTURE_HOME = fixture_home()
SCHEMA = json.loads((ROOT / "contract" / "dashboard-data.schema.json").read_text())


def cli(*args: str | Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run([sys.executable, "-m", "cranepm.cli.main", *map(str, args)],
                          capture_output=True, text=True, cwd=ROOT)


def load_and_export(tmp_path: Path, home: Path, *extra: str) -> subprocess.CompletedProcess[str]:
    db = tmp_path / "store.db"
    loaded = cli("load", "--data-home", home, "--db", db)
    assert loaded.returncode == 0, loaded.stderr
    return cli("export", "--db", db, "--out", tmp_path / "dashboard-data.json", *extra)


def changed_tasks(expected: dict[str, Any], actual: dict[str, Any]) -> list[str]:
    before = {t["id"]: t for t in expected["tasks"]}
    return sorted(t["id"] for t in actual["tasks"] if before.get(t["id"]) != t)


def test_c1_the_cli_reproduces_the_contract_fixture(tmp_path: Path) -> None:
    result = load_and_export(tmp_path, FIXTURE_HOME, "--data-date", "2026-11-16T14:00:00Z")
    assert result.returncode == 0, result.stderr
    written = (tmp_path / "dashboard-data.json").read_text()
    assert json.loads(written) == json.loads(FIXTURE.read_text())
    assert written == FIXTURE.read_text()


def test_c1_plant_a_changed_lag_gives_a_different_file_naming_fx_4(tmp_path: Path) -> None:
    home = write_data_home(tmp_path / "planted")
    text = (home / "nodes.jsonl").read_text()
    planted = text.replace('{"predecessor": "j8x8j1cf", "lag_hours": 2}', '{"predecessor": "j8x8j1cf", "lag_hours": 3}')
    assert planted != text
    (home / "nodes.jsonl").write_text(planted)
    result = load_and_export(tmp_path, home, "--data-date", "2026-11-16T14:00:00Z")
    assert result.returncode == 0, result.stderr
    written = json.loads((tmp_path / "dashboard-data.json").read_text())
    changed = changed_tasks(json.loads(FIXTURE.read_text()), written)
    assert "kvksfbxw" in changed, changed


CYCLE_USER = """
[[categories]]
name = "research"

[[task_types]]
name = "code"

[[resources]]
id = "human"
name = "Alex"
kind = "renewable"
unit = "hours"
capacity = 1
[resources.availability]
timezone = "America/New_York"
weekly = { mon = [["09:00", "17:00"]], tue = [["09:00", "17:00"]] }
"""
CYCLE_TASK = {"kind": "task", "parent": "cy000000", "serves": ["it-holds"], "purpose": "P", "acceptance_criteria": "C", "type": "code",
              "owner": "human", "hours": 1, "status": "not_started"}
CYCLE_NODES = [
    {"id": "cy000000", "kind": "project", "title": "Cycle",
     "governance": scratch_governance("cy", [("why", "Show the cycle error.")]), "category": "research"},
    {"id": "cy000001", **CYCLE_TASK, "title": "One", "dependencies": [{"predecessor": "cy000002"}]},
    {"id": "cy000002", **CYCLE_TASK, "title": "Two", "dependencies": [{"predecessor": "cy000001"}]},
]


def cycle_home(folder: Path) -> Path:
    """A data home of one project whose two tasks depend on each other."""
    folder.mkdir()
    (folder / "user.toml").write_text(CYCLE_USER)
    (folder / "nodes.jsonl").write_text("".join(json.dumps(n) + "\n" for n in CYCLE_NODES))
    return folder


def test_c12_a_cycle_fails_the_export_naming_its_tasks(tmp_path: Path) -> None:
    result = load_and_export(tmp_path, cycle_home(tmp_path / "cycle"), "--data-date", "2026-11-16T14:00:00Z")
    assert result.returncode == 1
    assert "dependency cycle: cy000001 -> cy000002 -> cy000001" in result.stderr
    assert not (tmp_path / "dashboard-data.json").exists()


def test_without_a_data_date_the_clock_gives_one_on_the_grid(tmp_path: Path) -> None:
    result = load_and_export(tmp_path, FIXTURE_HOME)
    assert result.returncode == 0, result.stderr
    written = json.loads((tmp_path / "dashboard-data.json").read_text())
    assert list(Draft202012Validator(SCHEMA).iter_errors(written)) == []
    minute, second = written["dataDate"][14:16], written["dataDate"][17:19]
    assert int(minute) % 15 == 0 and second == "00"


def test_a_data_date_that_is_not_utc_is_a_usage_error(tmp_path: Path) -> None:
    result = load_and_export(tmp_path, FIXTURE_HOME, "--data-date", "2026-11-16T09:00:00-05:00")
    assert result.returncode == 2
    assert "the data date must be in UTC" in result.stderr


def test_a_broken_data_home_fails_the_load_naming_where(tmp_path: Path) -> None:
    home = cycle_home(tmp_path / "broken")
    update_node(home, "cy000001", owner="carol")
    result = cli("load", "--data-home", home, "--db", tmp_path / "store.db")
    assert result.returncode == 1
    assert "cy000001: unknown owner 'carol'" in result.stderr


def test_help_names_the_default_store() -> None:
    result = cli("export", "--help")
    assert result.returncode == 0
    assert f"{TECHNICAL_NAME}.db" in result.stdout


def test_version_prints_the_installed_packages_version() -> None:
    """`--version` prints the version this environment's install of the package holds in its metadata; that a
    release's install prints the release's own version is make clean-install's check (tests/check_install.py)."""
    result = cli("--version")
    assert result.returncode == 0, result.stderr
    assert result.stdout == f"{TECHNICAL_NAME} {version(TECHNICAL_NAME)}\n"


def test_register_adds_values_and_registering_twice_is_a_no_op(tmp_path: Path) -> None:
    db = tmp_path / "store.db"
    first = cli("register", "category", "research", "--one-at-a-time", "--weekly-target", "10", "--db", db)
    assert first.returncode == 0 and "registered category research" in first.stdout, first.stderr
    again = cli("register", "category", "research", "--one-at-a-time", "--weekly-target", "10", "--db", db)
    assert again.returncode == 0 and "already registered" in again.stdout, again.stderr
    typed = cli("register", "type", "code", "--db", db)
    assert typed.returncode == 0 and "registered task type code" in typed.stdout, typed.stderr
    assert "already registered" in cli("register", "type", "code", "--db", db).stdout


def test_register_refuses_a_category_with_other_settings(tmp_path: Path) -> None:
    db = tmp_path / "store.db"
    assert cli("register", "category", "research", "--db", db).returncode == 0
    clash = cli("register", "category", "research", "--one-at-a-time", "--db", db)
    assert clash.returncode == 1 and "already registered with other settings" in clash.stderr
