"""`cranepm example <folder>` (cranepm/cli/example.py): a newcomer writes the example data home, the showcase,
and runs CranePM on it with no other step. Pointed at it by the settings `cranepm example` writes, `cranepm load`
reports no places finding, its nested places included, and `cranepm export` writes the data file; a
user's own settings are never changed; the showcase says it is solving its baseline while it does, and
--small, which solves nothing, says nothing of it; a folder holding files, or one inside CranePM's source tree, is
refused. `cranepm example --small` writes the small example as it ships. That the small example
reproduces contract/fixtures/minimal.json is `make fixture`, and every test's fixture is it; the
showcase's dates are tests/cli/test_example_plan_dates.py's.
"""

import json
import subprocess
from pathlib import Path

from cranepm.cli.places import MARKER
from cranepm.cli.datahome import DATA_KEY, WORKSPACE_KEY, machine_zone, settings_path
from cranepm.cli import baselines
from cranepm.cli.example import BASELINE, SMALL, SOLVING
from cranepm.cli.onboard import AGENT_INSTRUCTIONS, AGENTS_FILE
from conftest import cli, cranepm_program, as_program
from session_machine import REPO_ROOT



def test_a_newcomer_with_no_settings_writes_the_example_and_runs_cranepm_on_it(tmp_path: Path) -> None:
    settings_path().unlink()  # the scratch settings conftest wrote: a newcomer has none
    folder = tmp_path / "example"
    written = cli("example", folder)
    assert written.returncode == 0, written.stderr
    assert settings_path().read_text() == (f'{DATA_KEY} = "{folder.resolve() / "data"}"\n{WORKSPACE_KEY} = "{folder.resolve()}"\n'
                                           f'display_zone = "{machine_zone()}"\n')
    loaded = cli("load", "--db", tmp_path / "store.db")
    assert loaded.returncode == 0, loaded.stderr
    assert loaded.stdout.startswith("loaded 7 projects, 7 groups and 36 tasks, with 1 baseline")
    assert "places" not in loaded.stderr
    assert sorted(p.parent.relative_to(folder).as_posix() for p in folder.rglob(MARKER)) == [
        "data", "errand", "seminar", "wave-tank", "wave-tank/field-trial", "wave-tank/paper", "wave-tank/toolkit"]
    assert sorted(p.parent.relative_to(folder).as_posix() for p in folder.rglob(AGENTS_FILE)
                  if p.read_text() == AGENT_INSTRUCTIONS) == [
        "data", "errand", "seminar", "wave-tank", "wave-tank/field-trial", "wave-tank/paper", "wave-tank/toolkit"]
    exported = cli("export", "--db", tmp_path / "store.db", "--out", tmp_path / "dashboard-data.json")
    assert exported.returncode == 0, exported.stderr
    assert {p["name"] for p in json.loads((tmp_path / "dashboard-data.json").read_text())["projects"]} == {
        "Wave research", "Renew the cluster account", "Department seminar", "Wave-tank program",
        "Breaking-wave paper", "Tank toolkit 2.0", "Field trial"}


def test_small_writes_the_small_example_as_it_ships(tmp_path: Path) -> None:
    folder = tmp_path / "example"
    written = cli("example", "--small", folder)
    assert written.returncode == 0, written.stderr
    assert SOLVING not in written.stdout
    shipped = SMALL / "fx" / "GOVERNANCE.md"
    assert (folder / "fx" / "GOVERNANCE.md").read_text() == shipped.read_text()
    loaded = cli("load", "--data-home", folder / "data", "--db", tmp_path / "store.db")
    assert loaded.returncode == 0, loaded.stderr
    assert loaded.stdout.startswith("loaded 3 projects, 1 group and 13 tasks")


@as_program  # the subject is the line the program prints before its solve, read while the solve runs
def test_it_says_it_is_solving_before_the_solve_and_prints_a_users_settings_lines_leaving_them_as_they_are(
        tmp_path: Path) -> None:
    before = settings_path().read_text()
    folder = tmp_path / "example"
    with subprocess.Popen([*cranepm_program(), "example", str(folder)], stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE, text=True) as running:
        assert running.stdout is not None
        first = running.stdout.readline()
        solved = (folder / "data" / baselines.FOLDER / f"{BASELINE}.json").exists()  # looked at while the solve runs
        rest, errors = running.communicate()
    written = subprocess.CompletedProcess(running.args, running.returncode, first + rest, errors)
    assert written.returncode == 0, written.stderr
    assert (first, solved) == (SOLVING + "\n", False)
    assert settings_path().read_text() == before
    assert f'{DATA_KEY} = "{folder.resolve() / "data"}"\n{WORKSPACE_KEY} = "{folder.resolve()}"\ndisplay_zone = "' in written.stdout
    assert (folder / "data" / "nodes.jsonl").is_file() and (folder / "wave-tank" / "GOVERNANCE.md").is_file()
    assert "@GOVERNANCE@" not in (folder / "data" / "nodes.jsonl").read_text()


def test_a_folder_holding_files_is_refused_and_left_as_it_was(tmp_path: Path) -> None:
    (tmp_path / "mine.txt").write_text("keep me\n")
    refused = cli("example", tmp_path)
    assert refused.returncode == 1
    assert "already holds files" in refused.stderr
    assert sorted(p.name for p in tmp_path.iterdir()) == ["mine.txt"]


def test_a_folder_inside_the_source_tree_is_refused() -> None:
    refused = cli("example", REPO_ROOT / "not-here")
    assert refused.returncode == 1
    assert "inside CranePM's source tree" in refused.stderr
    assert not (REPO_ROOT / "not-here").exists()
