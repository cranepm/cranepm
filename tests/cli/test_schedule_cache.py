"""The day's schedule (cranepm/cli/scheduling.py, `day_schedule`): `cranepm brief`, `cranepm brief --here`,
`cranepm find` and `cranepm health` solve once a day and reuse the solve until the state, the day or CranePM's
code changes; a brief that finds no solve shows the provisional schedule and starts the solve out of its path
(`solve_later`). The tests run `main` in this process, and the solve a brief starts here too, so they count
the solver's runs and set the day; the planted control gives every call its own key, and the data date test
then fails.
"""

from datetime import date, datetime, timezone
import re
from pathlib import Path

import pytest

from cranepm.cli.brief import ROW_SEPARATOR
from cranepm.cli.places import MARKER
from cranepm.cli import main as cli_main
from cranepm.cli import scheduling
from cranepm.cli.scheduling import PROVISIONAL
from cranepm.engine import pyjobshop_scheduler
from datahome_builder import update_node, write_data_home
from scratch_governance import PAPER


def status_shown(text: str, status: str) -> bool:
    """Whether a task brief's Status row holds `status`, its label padded to any width."""
    return re.search(rf"^Status *{re.escape(ROW_SEPARATOR)}{status}$", text, re.M) is not None


TASK = "kvksfbxw"  # Review analysis, not started, in the fixture paper
NOW = datetime(2026, 11, 16, 14, 0, tzinfo=timezone.utc)


@pytest.fixture()
def solves(monkeypatch: pytest.MonkeyPatch) -> list[datetime]:
    """Each data date the solver runs at, in order; the clock is NOW, and the day is set by `day`."""
    runs: list[datetime] = []
    solve = pyjobshop_scheduler.PyJobShopScheduler.schedule

    def counted(self, state, data_date, zones):  # type: ignore[no-untyped-def]
        runs.append(data_date)
        return solve(self, state, data_date, zones)

    monkeypatch.setattr(pyjobshop_scheduler.PyJobShopScheduler, "schedule", counted)
    monkeypatch.setattr(scheduling, "now_on_the_grid", lambda: NOW)
    monkeypatch.setattr(scheduling, "solve_later", scheduling.solve_day)  # the detached solve, run here and counted
    return runs


def day(monkeypatch: pytest.MonkeyPatch, when: date) -> None:
    monkeypatch.setattr(scheduling, "today", lambda zone: when)


@pytest.fixture()
def home(tmp_path: Path) -> Path:
    return write_data_home(tmp_path / "data")


@pytest.fixture()
def store(home: Path, tmp_path: Path) -> Path:
    db = tmp_path / "store.db"
    assert cli_main.main(["load", "--data-home", str(home), "--db", str(db)]) == 0
    return db


def run(capsys: pytest.CaptureFixture[str], *args: str) -> str:
    capsys.readouterr()
    assert cli_main.main(list(args)) == 0
    return capsys.readouterr().out


def test_a_second_brief_on_unchanged_inputs_the_same_day_skips_the_solve(
        store: Path, solves: list[datetime], monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str]) -> None:
    day(monkeypatch, date(2026, 11, 16))
    first = run(capsys, "brief", TASK, "--db", str(store))
    second = run(capsys, "brief", TASK, "--db", str(store))
    assert len(solves) == 1
    assert first.startswith(PROVISIONAL) and PROVISIONAL not in second  # the first shows the placement, then solves
    assert run(capsys, "brief", TASK, "--db", str(store)) == second
    assert scheduling.cache_of(store).is_file()


def test_brief_find_and_health_read_one_solve(store: Path, solves: list[datetime], monkeypatch: pytest.MonkeyPatch,
                                              capsys: pytest.CaptureFixture[str]) -> None:
    day(monkeypatch, date(2026, 11, 16))
    run(capsys, "brief", PAPER, "--project", "--db", str(store))
    run(capsys, "find", "review", "--db", str(store))
    run(capsys, "health", "--db", str(store))
    assert len(solves) == 1


def test_brief_here_reads_the_same_solve(store: Path, solves: list[datetime], monkeypatch: pytest.MonkeyPatch,
                                         capsys: pytest.CaptureFixture[str], tmp_path: Path) -> None:
    day(monkeypatch, date(2026, 11, 16))
    place = tmp_path / "place"
    place.mkdir()
    (place / MARKER).write_text(f'project = "{PAPER}"\n')
    monkeypatch.chdir(place)
    run(capsys, "brief", "--here", "--db", str(store))
    second = run(capsys, "brief", "--here", "--db", str(store))
    run(capsys, "brief", PAPER, "--project", "--db", str(store))
    assert len(solves) == 1
    assert second == run(capsys, "brief", "--here", "--db", str(store))


def test_a_changed_input_solves_again_and_shows_the_change(
        store: Path, home: Path, solves: list[datetime], monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str]) -> None:
    day(monkeypatch, date(2026, 11, 16))
    assert status_shown(run(capsys, "brief", TASK, "--db", str(store)), "not_started")
    update_node(home, TASK, status="done", actual_start="2026-11-16T14:00:00Z", actual_finish="2026-11-16T14:00:00Z")
    assert cli_main.main(["load", "--data-home", str(home), "--db", str(store)]) == 0
    assert status_shown(run(capsys, "brief", TASK, "--db", str(store)), "done")
    assert len(solves) == 2


def test_a_new_day_solves_again(store: Path, solves: list[datetime], monkeypatch: pytest.MonkeyPatch,
                                capsys: pytest.CaptureFixture[str]) -> None:
    day(monkeypatch, date(2026, 11, 16))
    run(capsys, "brief", TASK, "--db", str(store))
    day(monkeypatch, date(2026, 11, 17))
    run(capsys, "brief", TASK, "--db", str(store))
    assert len(solves) == 2


def test_a_data_date_given_is_its_own_key(store: Path, solves: list[datetime], monkeypatch: pytest.MonkeyPatch,
                                          capsys: pytest.CaptureFixture[str]) -> None:
    day(monkeypatch, date(2026, 11, 16))
    run(capsys, "brief", TASK, "--db", str(store), "--data-date", "2026-11-16T14:00:00Z")
    run(capsys, "brief", TASK, "--db", str(store), "--data-date", "2026-11-16T14:00:00Z")
    run(capsys, "brief", TASK, "--db", str(store), "--data-date", "2026-11-16T15:00:00Z")
    assert [d.isoformat() for d in solves] == ["2026-11-16T14:00:00+00:00", "2026-11-16T15:00:00+00:00"]


def test_a_cache_that_cannot_be_read_is_solved_again(store: Path, solves: list[datetime],
                                                     monkeypatch: pytest.MonkeyPatch,
                                                     capsys: pytest.CaptureFixture[str]) -> None:
    day(monkeypatch, date(2026, 11, 16))
    first = run(capsys, "brief", TASK, "--db", str(store))
    cache = scheduling.cache_of(store)
    key = cache.read_bytes().split(b"\n", 1)[0]
    cache.write_bytes(key + b"\nnot a pickle")
    assert run(capsys, "brief", TASK, "--db", str(store)) == first
    assert len(solves) == 2


def test_planted_a_key_that_differs_on_every_call_never_skips(
        store: Path, solves: list[datetime], monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str]) -> None:
    day(monkeypatch, date(2026, 11, 16))
    calls = iter(range(100))
    monkeypatch.setattr(scheduling, "_source_digest", lambda: f"planted {next(calls)}")
    run(capsys, "brief", TASK, "--db", str(store), "--data-date", "2026-11-16T14:00:00Z")
    run(capsys, "brief", TASK, "--db", str(store), "--data-date", "2026-11-16T14:00:00Z")
    assert len(solves) == 2  # the data date test's assertion, one solve for two briefs at one instant, fails under this plant


INTERRUPTED = """
import os, signal, sys, time
from cranepm.cli.datahome import read_data_home
from cranepm.cli.scheduling import scheduled
from datahome_builder import FIXTURE_HOME
scheduled(read_data_home(FIXTURE_HOME), None)
try:
    os.kill(os.getpid(), signal.SIGINT)
    time.sleep(5)
except KeyboardInterrupt:
    print("interrupted")
"""


def test_after_a_solve_ctrl_c_still_reaches_the_program() -> None:
    """CP-SAT, catching SIGINT, set it back to the system default after a solve, so Ctrl-C killed a command
    that went on after scheduling, such as `cranepm dashboard`, before it could say it stopped."""
    import os
    import subprocess
    import sys
    root = Path(__file__).resolve().parents[2]
    env = {**os.environ, "PYTHONPATH": os.pathsep.join([str(root / "src"), str(root / "tests")])}
    ran = subprocess.run([sys.executable, "-c", INTERRUPTED], capture_output=True, text=True, env=env, timeout=120)
    assert (ran.returncode, ran.stdout) == (0, "interrupted\n"), ran.stderr
