"""A brief answers at once after the plan changes (cranepm/cli/scheduling.py, `brief_schedule`): with no solve of
the plan as it stands, it shows the provisional schedule under the line PROVISIONAL and starts the day's solve
out of its path (`solve_later`), which fills the cache for the briefs after it; a brief given a data date waits
for that instant's solve. The in-process tests count the solver's runs and record the solves a brief starts;
the last test runs the commands as processes, with a solver slowed by a scratch `sitecustomize`, and shows
the brief ends while the solve it started still runs.
"""

import os
import re
import subprocess
import sys
import time
from datetime import date, datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest

from cranepm.cli import main as cli_main
from cranepm.cli.places import MARKER
from cranepm.cli import scheduling
from cranepm.cli.scheduling import PROVISIONAL
from cranepm.engine import pyjobshop_scheduler
from cranepm.engine.errors import SolverError
from cranepm.store.sqlite import SqliteRepository
from datahome_builder import update_node, write_data_home
from scratch_governance import PAPER

ROOT = Path(__file__).resolve().parents[2]
TASK = "kvksfbxw"  # Review analysis, not started, in the fixture paper
NOW = datetime(2026, 11, 16, 14, 0, tzinfo=timezone.utc)
DONE = {"status": "done", "actual_start": "2026-11-16T14:00:00Z", "actual_finish": "2026-11-16T14:00:00Z"}
ZONE = ZoneInfo("America/New_York")
SLOW = 5.0  # seconds the slowed solver sleeps before it solves, in the process test


def status_is(text: str, status: str) -> bool:
    """Whether a task brief's Status field holds `status`, in whatever layout the brief gives it."""
    return re.search(rf"^Status\s*:\s*{status}\b", text, re.M) is not None


@pytest.fixture()
def home(tmp_path: Path) -> Path:
    return write_data_home(tmp_path / "data")


@pytest.fixture()
def store(home: Path, tmp_path: Path) -> Path:
    db = tmp_path / "store.db"
    assert cli_main.main(["load", "--data-home", str(home), "--db", str(db)]) == 0
    return db


@pytest.fixture()
def solves(monkeypatch: pytest.MonkeyPatch) -> list[datetime]:
    """Each data date the solver runs at; the clock is NOW, on the day 2026-11-16."""
    runs: list[datetime] = []
    solve = pyjobshop_scheduler.PyJobShopScheduler.schedule

    def counted(self, state, data_date, zones):  # type: ignore[no-untyped-def]
        runs.append(data_date)
        return solve(self, state, data_date, zones)

    monkeypatch.setattr(pyjobshop_scheduler.PyJobShopScheduler, "schedule", counted)
    monkeypatch.setattr(scheduling, "now_on_the_grid", lambda: NOW)
    monkeypatch.setattr(scheduling, "today", lambda zone: date(2026, 11, 16))
    return runs


@pytest.fixture()
def started(monkeypatch: pytest.MonkeyPatch) -> list[Path]:
    """The stores whose solve a brief starts, recorded and not run, so a test runs it when it chooses."""
    stores: list[Path] = []
    monkeypatch.setattr(scheduling, "solve_later", lambda store, zone: stores.append(store))
    return stores


def run(capsys: pytest.CaptureFixture[str], *args: str) -> str:
    capsys.readouterr()
    assert cli_main.main(list(args)) == 0
    return capsys.readouterr().out


def reload(home: Path, store: Path) -> None:
    assert cli_main.main(["load", "--data-home", str(home), "--db", str(store)]) == 0


def test_a_brief_after_a_change_shows_the_change_at_once_marked_provisional_and_starts_the_solve(
        store: Path, home: Path, solves: list[datetime], started: list[Path],
        capsys: pytest.CaptureFixture[str]) -> None:
    update_node(home, TASK, **DONE)
    reload(home, store)
    shown = run(capsys, "brief", TASK, "--db", str(store))
    assert shown.startswith(PROVISIONAL + "\n\n")
    assert status_is(shown, "done")  # the inputs' status, as they hold it now
    assert solves == []  # no solve in the command's path
    assert started == [store]


def test_the_solve_a_brief_starts_fills_the_cache_and_the_next_brief_shows_it_unmarked(
        store: Path, solves: list[datetime], started: list[Path], capsys: pytest.CaptureFixture[str]) -> None:
    run(capsys, "brief", TASK, "--db", str(store))
    scheduling.solve_day(started[0], ZONE)
    again = run(capsys, "brief", TASK, "--db", str(store))
    assert PROVISIONAL not in again
    assert len(solves) == 1 and started == [store]  # the second brief read the solve and started none


def test_brief_here_is_marked_provisional_too(store: Path, solves: list[datetime], started: list[Path],
                                             capsys: pytest.CaptureFixture[str], tmp_path: Path,
                                             monkeypatch: pytest.MonkeyPatch) -> None:
    place = tmp_path / "place"
    place.mkdir()
    (place / MARKER).write_text(f'project = "{PAPER}"\n')
    monkeypatch.chdir(place)
    assert run(capsys, "brief", "--here", "--db", str(store)).startswith(PROVISIONAL + "\n\n")
    assert solves == [] and started == [store]


def test_a_brief_given_a_data_date_waits_for_that_solve(store: Path, solves: list[datetime], started: list[Path],
                                                       capsys: pytest.CaptureFixture[str]) -> None:
    shown = run(capsys, "brief", TASK, "--db", str(store), "--data-date", "2026-11-16T14:00:00Z")
    assert PROVISIONAL not in shown
    assert len(solves) == 1 and started == []


def test_a_store_changed_during_the_solve_is_solved_again(
        store: Path, home: Path, solves: list[datetime], started: list[Path], monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str]) -> None:
    counted = pyjobshop_scheduler.PyJobShopScheduler.schedule

    def changing(self, state, data_date, zones):  # type: ignore[no-untyped-def]
        if not solves:  # the plan changes while the first solve runs
            update_node(home, TASK, **DONE)
            reload(home, store)
        return counted(self, state, data_date, zones)

    monkeypatch.setattr(pyjobshop_scheduler.PyJobShopScheduler, "schedule", changing)
    run(capsys, "brief", TASK, "--db", str(store))
    scheduling.solve_day(store, ZONE)
    after = run(capsys, "brief", TASK, "--db", str(store))
    assert PROVISIONAL not in after and status_is(after, "done")
    assert len(solves) == 2


def test_a_solve_that_fails_is_kept_and_raised_again_without_solving_again(
        store: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    failures: list[int] = []

    def failing(self, state, data_date, zones):  # type: ignore[no-untyped-def]
        failures.append(1)
        raise SolverError("no schedule within the work limit (planted)")

    monkeypatch.setattr(pyjobshop_scheduler.PyJobShopScheduler, "schedule", failing)
    state = SqliteRepository(store).load_state()
    for _ in range(2):
        with pytest.raises(SolverError, match="planted"):
            scheduling.day_schedule(state, None, store, ZONE)
    assert len(failures) == 1


SLOWED = f"""
import time
from cranepm.engine import pyjobshop_scheduler

_solve = pyjobshop_scheduler.PyJobShopScheduler.schedule


def _slowed(self, state, data_date, zones):
    time.sleep({SLOW})
    return _solve(self, state, data_date, zones)


pyjobshop_scheduler.PyJobShopScheduler.schedule = _slowed
"""


def test_the_brief_ends_while_the_solve_it_started_still_runs(store: Path, tmp_path: Path) -> None:
    slowed = tmp_path / "slowed"
    slowed.mkdir()
    (slowed / "sitecustomize.py").write_text(SLOWED)
    env = {**os.environ, "PYTHONPATH": f"{slowed}:{ROOT / 'src'}"}

    def brief() -> subprocess.CompletedProcess[str]:
        result = subprocess.run([sys.executable, "-m", "cranepm.cli.main", "brief", TASK, "--db", str(store)],
                                capture_output=True, text=True, env=env)
        assert result.returncode == 0, result.stderr
        return result

    cache = scheduling.cache_of(store)
    assert brief().stdout.startswith(PROVISIONAL)
    assert not cache.exists()  # the brief's streams closed while its solve sleeps: it holds none of them
    deadline = time.monotonic() + 120
    while not cache.exists() and time.monotonic() < deadline:
        time.sleep(0.2)
    assert PROVISIONAL not in brief().stdout


def test_a_brief_during_a_solve_of_an_older_state_still_gets_its_own_solve(
        store: Path, home: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """A command waiting for the day's schedule (health, find) may be solving an older state when a brief
    misses; the brief's solve waits for it, then solves the plan as it stands, as its first line says."""
    update_node(home, TASK, **DONE)
    with scheduling.solving(store):  # the older state's solve, still running
        reload(home, store)
        assert run(capsys, "brief", TASK, "--db", str(store)).startswith(PROVISIONAL)
    cache = scheduling.cache_of(store)
    deadline = time.monotonic() + 120
    while not cache.exists() and time.monotonic() < deadline:
        time.sleep(0.2)
    after = run(capsys, "brief", TASK, "--db", str(store))
    assert PROVISIONAL not in after and status_is(after, "done")
