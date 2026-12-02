"""`cranepm example <folder>` (cranepm/cli/example.py): a newcomer writes the example data home, the showcase,
and runs CranePM on it with no other step. Pointed at it by the settings `cranepm example` writes, `cranepm load`
reports no places finding, its nested places included, and `cranepm export` writes the data file; a
user's own settings are never changed; a folder holding files, or one inside CranePM's source tree, is
refused. `cranepm example --small` writes the small example as it ships. That the small example
reproduces contract/fixtures/minimal.json is `make fixture`, and every test's fixture is it; the
showcase's dates are tests/cli/test_showcase.py's.
"""

import json
import os
import subprocess
import sys
from pathlib import Path

from cranepm.cli.places import MARKER
from cranepm.cli.datahome import DATA_KEY, WORKSPACE_KEY, machine_zone, settings_path
from cranepm.cli.example import SMALL
from cranepm.cli.onboard import AGENT_INSTRUCTIONS, AGENTS_FILE

ROOT = Path(__file__).resolve().parents[2]


def cranepm(*args: str | Path) -> subprocess.CompletedProcess[str]:
    env = {**os.environ, "PYTHONPATH": str(ROOT / "src")}
    return subprocess.run([sys.executable, "-m", "cranepm.cli.main", *map(str, args)],
                          capture_output=True, text=True, env=env, cwd=ROOT)


def test_a_newcomer_with_no_settings_writes_the_example_and_runs_cranepm_on_it(tmp_path: Path) -> None:
    settings_path().unlink()  # the scratch settings conftest wrote: a newcomer has none
    folder = tmp_path / "example"
    written = cranepm("example", folder)
    assert written.returncode == 0, written.stderr
    assert settings_path().read_text() == (f'{DATA_KEY} = "{folder.resolve() / "data"}"\n{WORKSPACE_KEY} = "{folder.resolve()}"\n'
                                           f'display_zone = "{machine_zone()}"\n')
    loaded = cranepm("load", "--db", tmp_path / "store.db")
    assert loaded.returncode == 0, loaded.stderr
    assert loaded.stdout.startswith("loaded 7 projects, 7 groups and 36 tasks, with 1 baseline")
    assert "places" not in loaded.stderr
    assert sorted(p.parent.relative_to(folder).as_posix() for p in folder.rglob(MARKER)) == [
        "data", "errand", "seminar", "wave-tank", "wave-tank/field-trial", "wave-tank/paper", "wave-tank/toolkit"]
    assert sorted(p.parent.relative_to(folder).as_posix() for p in folder.rglob(AGENTS_FILE)
                  if p.read_text() == AGENT_INSTRUCTIONS) == [
        "data", "errand", "seminar", "wave-tank", "wave-tank/field-trial", "wave-tank/paper", "wave-tank/toolkit"]
    exported = cranepm("export", "--db", tmp_path / "store.db", "--out", tmp_path / "dashboard-data.json")
    assert exported.returncode == 0, exported.stderr
    assert {p["name"] for p in json.loads((tmp_path / "dashboard-data.json").read_text())["projects"]} == {
        "Wave research", "Renew the cluster account", "Department seminar", "Wave-tank program",
        "Breaking-wave paper", "Tank toolkit 2.0", "Field trial"}


def test_small_writes_the_small_example_as_it_ships(tmp_path: Path) -> None:
    folder = tmp_path / "example"
    written = cranepm("example", "--small", folder)
    assert written.returncode == 0, written.stderr
    shipped = SMALL / "fx" / "GOVERNANCE.md"
    assert (folder / "fx" / "GOVERNANCE.md").read_text() == shipped.read_text()
    loaded = cranepm("load", "--data-home", folder / "data", "--db", tmp_path / "store.db")
    assert loaded.returncode == 0, loaded.stderr
    assert loaded.stdout.startswith("loaded 3 projects, 1 group and 13 tasks")


def test_a_users_own_settings_are_left_as_they_are_and_the_lines_printed(tmp_path: Path) -> None:
    before = settings_path().read_text()
    folder = tmp_path / "example"
    written = cranepm("example", folder)
    assert written.returncode == 0, written.stderr
    assert settings_path().read_text() == before
    assert f'{DATA_KEY} = "{folder.resolve() / "data"}"\n{WORKSPACE_KEY} = "{folder.resolve()}"\ndisplay_zone = "' in written.stdout
    assert (folder / "data" / "nodes.jsonl").is_file() and (folder / "wave-tank" / "GOVERNANCE.md").is_file()
    assert "@GOVERNANCE@" not in (folder / "data" / "nodes.jsonl").read_text()


def test_a_folder_holding_files_is_refused_and_left_as_it_was(tmp_path: Path) -> None:
    (tmp_path / "mine.txt").write_text("keep me\n")
    refused = cranepm("example", tmp_path)
    assert refused.returncode == 1
    assert "already holds files" in refused.stderr
    assert sorted(p.name for p in tmp_path.iterdir()) == ["mine.txt"]


def test_a_folder_inside_the_source_tree_is_refused() -> None:
    refused = cranepm("example", ROOT / "not-here")
    assert refused.returncode == 1
    assert "inside CranePM's source tree" in refused.stderr
    assert not (ROOT / "not-here").exists()
