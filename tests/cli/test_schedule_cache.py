"""The day's schedule (cranepm/cli/scheduling.py, `day_schedule`): `cranepm brief`, `cranepm brief --here`,
`cranepm find` and `cranepm health` solve once a day and reuse the solve until the state, the day or CranePM's
code changes; a brief that finds no solve shows the provisional schedule and starts the solve out of its path
(`solve_later`). The tests run `main` in this process, and the solve a brief starts here too, so they count
the solver's runs and set the day; the planted control gives every call its own key, and the data date test
then fails.
"""

import hashlib
import json
import pickle
import re
import sqlite3
from contextlib import closing
from datetime import date, datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest

from cranepm.cli.brief import ROW_SEPARATOR
from cranepm.cli.places import MARKER
from cranepm.cli import main as cli_main
from cranepm.cli import scheduling
from cranepm.cli.scheduling import PROVISIONAL
from cranepm.engine import pyjobshop_scheduler
from cranepm.store.sqlite import SqliteRepository
from datahome_builder import update_node, write_data_home
from scratch_governance import PAPER


def status_shown(text: str, status: str) -> bool:
    """Whether a task brief's Status row holds `status`, its label padded to any width."""
    return re.search(rf"^Status *{re.escape(ROW_SEPARATOR)}{status}$", text, re.M) is not None


TASK = "kvksfbxw"  # Review analysis, not started, in the fixture paper
NOW = datetime(2026, 11, 16, 14, 0, tzinfo=timezone.utc)
ZONE = ZoneInfo("America/New_York")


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


def cache_row(store: Path) -> tuple[str, str, str, str, str]:
    """The cache's one row: its three key columns, its form and its body."""
    with closing(sqlite3.connect(scheduling.cache_of(store))) as db:
        (row,) = db.execute("SELECT source_digest, day, state_digest, form, body FROM schedule_cache").fetchall()
    return row


def plant_row(store: Path, body: str | bytes, form: str = scheduling.SCHEDULE_FORM) -> None:
    """Put `body` in the cache's row under the key the solve wrote, as anyone who can compute the key could."""
    with closing(sqlite3.connect(scheduling.cache_of(store))) as db, db:
        db.execute("UPDATE schedule_cache SET form = ?, body = ?", (form, body))


def test_the_cache_reads_back_the_schedule_the_solve_returned(
        store: Path, solves: list[datetime], monkeypatch: pytest.MonkeyPatch) -> None:
    """Read back by `Schedule`'s own field types: the same objects, each field of the same type, each instant
    in the same zone, which `==` alone would not show (a StrEnum equals its text, an instant its UTC twin)."""
    day(monkeypatch, date(2026, 11, 16))
    state = SqliteRepository(store).load_state()
    solved = scheduling.day_schedule(state, None, store, ZONE)
    read = scheduling._read(scheduling.cache_of(store), scheduling._key(state, None, ZONE))
    assert repr(read) == repr(solved) and read == solved
    assert solved.weeks[0].tzinfo == ZoneInfo("America/New_York")  # a named zone is among what reads back


@pytest.mark.parametrize("body", ["not json", "{}", '{"data_date": "2026-11-16T14:00:00+00:00"}', b"\x80\x04."],
                         ids=["not-json", "no-fields", "missing-fields", "bytes"])
def test_a_cache_row_that_does_not_fit_its_form_is_solved_again(
        store: Path, solves: list[datetime], monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str],
        body: str | bytes) -> None:
    day(monkeypatch, date(2026, 11, 16))
    run(capsys, "brief", TASK, "--db", str(store))
    solved = run(capsys, "brief", TASK, "--db", str(store))
    plant_row(store, body)
    assert run(capsys, "brief", TASK, "--db", str(store)).startswith(PROVISIONAL)
    assert run(capsys, "brief", TASK, "--db", str(store)) == solved
    assert len(solves) == 2 and cache_row(store)[4] != body


def test_a_cache_row_whose_body_drifted_from_the_schedule_form_is_solved_again(
        store: Path, solves: list[datetime], monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    """A well-formed JSON body with one task's status out of `Status`, and one with a field the schedule lacks."""
    day(monkeypatch, date(2026, 11, 16))
    run(capsys, "brief", TASK, "--db", str(store))
    solved = run(capsys, "brief", TASK, "--db", str(store))
    for drift in ({"status": "bogus"}, {"surplus": 1}):
        body = json.loads(cache_row(store)[4])
        body["tasks"][TASK].update(drift)
        plant_row(store, json.dumps(body))
        assert run(capsys, "brief", TASK, "--db", str(store)).startswith(PROVISIONAL)
        assert run(capsys, "brief", TASK, "--db", str(store)) == solved
    assert len(solves) == 3


def test_a_cache_file_that_is_not_the_cache_form_is_solved_again(
        store: Path, solves: list[datetime], monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    day(monkeypatch, date(2026, 11, 16))
    run(capsys, "brief", TASK, "--db", str(store))
    first = run(capsys, "brief", TASK, "--db", str(store))
    scheduling.cache_of(store).write_bytes(b"not a database")
    assert run(capsys, "brief", TASK, "--db", str(store)).startswith(PROVISIONAL)
    assert run(capsys, "brief", TASK, "--db", str(store)) == first
    assert len(solves) == 2


class Hostile:
    """A pickle that runs code when loaded: it makes the file `marker`."""

    def __init__(self, marker: Path) -> None:
        self.marker = marker

    def __reduce__(self) -> tuple[object, tuple[str, str]]:
        return open, (str(self.marker), "w")


@pytest.mark.parametrize("where", ["the-whole-file", "a-row-under-the-key"])
def test_a_cache_that_would_run_code_under_pickle_is_data_and_solved_again(
        store: Path, solves: list[datetime], monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str],
        tmp_path: Path, where: str) -> None:
    """The hostile cache, in the form the previous cache took (its key line, then a pickle) or as the body of a
    row under the key the solve wrote, which anyone can compute: no code runs, and the plan is solved again."""
    day(monkeypatch, date(2026, 11, 16))
    control = tmp_path / "control"
    pickle.loads(pickle.dumps(Hostile(control)))
    assert control.exists()  # positive control: under pickle, this payload runs code
    marker = tmp_path / "marker"
    payload = pickle.dumps(Hostile(marker))
    run(capsys, "brief", TASK, "--db", str(store))
    solved = run(capsys, "brief", TASK, "--db", str(store))
    if where == "the-whole-file":
        state = SqliteRepository(store).load_state()  # the previous cache's key line, as it computed it
        key = hashlib.sha256(f"{scheduling._source_digest()}\nday 2026-11-16\n{state!r}".encode()).hexdigest()
        scheduling.cache_of(store).write_bytes(key.encode() + b"\n" + payload)
    else:
        plant_row(store, payload)
    assert run(capsys, "brief", TASK, "--db", str(store)).startswith(PROVISIONAL)
    assert run(capsys, "brief", TASK, "--db", str(store)) == solved
    assert not marker.exists() and len(solves) == 2
    form, body = cache_row(store)[3:]
    assert form == scheduling.SCHEDULE_FORM and json.loads(body)["tasks"]  # the solve replaced it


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
