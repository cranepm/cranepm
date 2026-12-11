"""The SQLite repository: inputs round-trip, and only inputs are stored.

The guard on stored fields compares every table's columns with an explicit list of input fields kept
here, apart from the store's own schema, so a derived column added to the store fails
the test.
"""

import copy
import sqlite3
import subprocess
import threading
from datetime import date, datetime
from pathlib import Path
from typing import Any

from cranepm.cli.datahome import read_data_home
from cranepm.cli.inputs import InputError, state_from_mapping
import pytest

from cranepm.domain.model import Baseline, BaselineDates, Category, DomainError, State, TaskType
from cranepm.store.repository import Repository
from cranepm.store.sqlite import SCHEMA, TABLES, SqliteRepository
from cranepm.cli.inputs import WEEKDAYS
from cranepm.cli.scheduling import scheduled
from conftest import cranepm_program, as_program
from datahome_builder import FIXTURE_HOME, group_record, project_record, task_record, write_data_home
from scratch_governance import scratch_governance


# The input fields each table may hold, plus the keys that link rows.
INPUT_FIELDS: dict[str, set[str]] = {
    "resources": {"id", "name", "kind", "unit", "capacity", "attended_share"},
    "availabilities": {"resource_id", "timezone", "holidays"},
    "weekly_ranges": {"resource_id", "weekday", "range_start", "range_end"},
    "exceptions": {"resource_id", "day"},
    "exception_ranges": {"resource_id", "day", "range_start", "range_end"},
    "fixed_blocks": {"resource_id", "title", "block_start", "block_end", "rrule"},
    "projects": {"id", "title", "goal", "category", "archived", "purpose", "intent", "objectives", "scope_in",
                 "scope_open", "governance_path", "parent", "places", "on_this_machine"},
    "tasks": {
        "id", "parent", "title", "purpose", "acceptance_criteria", "type", "status", "owner",
        "hours", "remaining_hours", "deadline_at", "deadline_kind", "start_no_earlier_than", "attended",
        "actual_start", "actual_finish", "serves", "archived",
    },
    "node_groups": {"id", "parent", "title", "purpose", "archived"},
    "dependencies": {"successor", "predecessor", "lag_hours"},
    "usage": {"task_id", "resource", "amount"},
    "categories": {"name", "one_at_a_time", "weekly_target_hours"},
    "task_types": {"name"},
    "health": {"at_risk_float_hours"},
    # Saved baselines: dates frozen when saved, which CranePM cannot compute again.
    "baselines": {"id", "name", "saved_at", "data_date", "data_home_commit", "inputs_changed_since_commit"},
    "baseline_dates": {"baseline", "task_id", "start", "finish"},
    # The files the rebuild read, as they stood then (cranepm/cli/reads.py): observed once, never derived
    # from the inputs, and held nowhere else.
    "inputs_read": {"path", "mtime_ns", "size"},
}


def columns_beyond_inputs(db_path: Path) -> list[str]:
    """Every table or column in the database that is not an input field."""
    found = []
    with sqlite3.connect(db_path) as db:
        tables = [row[0] for row in db.execute("SELECT name FROM sqlite_master WHERE type = 'table'")]
        for table in tables:
            allowed = INPUT_FIELDS.get(table)
            if allowed is None:
                found.append(f"table {table} is not an input table")
                continue
            for column in (row[1] for row in db.execute(f"PRAGMA table_info({table})")):
                if column not in allowed:
                    found.append(f"{table}.{column} is not an input field")
    return found


def _utc(text: str) -> datetime:
    return datetime.fromisoformat(text)


BASELINE = Baseline(id="b7plan00", name="plan", saved_at=_utc("2026-11-16T14:00:00+00:00"), data_date=_utc("2026-11-16T14:00:00+00:00"),
                    data_home_commit="3f2a", inputs_changed_since_commit=True,
                    tasks={"d370knsv": BaselineDates(_utc("2026-11-12T14:00:00+00:00"), _utc("2026-11-12T22:00:00+00:00")),
                           "jn5w539n": BaselineDates(None, None)})


RICH_INPUTS = {
    "categories": [
        {"name": "research", "one_at_a_time": True, "weekly_target_hours": 12.5},
        {"name": "admin"},
    ],
    "task_types": [{"name": "code"}, {"name": "admin"}],
    "health": {"at_risk_float_hours": 4.5},
    "resources": [
        {"id": "human", "name": "Alex", "kind": "renewable", "unit": "hours", "capacity": 1, "attended_share": 0.75,
         "availability": {
             "timezone": "America/New_York", "holidays": "us-federal",
             "weekly": {"mon": [["09:00", "12:00"], ["13:00", "17:00"]], "wed": [["09:00", "17:00"]]},
             "exceptions": [{"day": date(2026, 12, 24), "ranges": []},
                            {"day": date(2026, 12, 28), "ranges": [["10:00", "12:00"], ["20:00", "24:00"]]}],
             "fixed_blocks": [{"title": "Dojo", "start": _utc("2026-11-18T23:00:00+00:00"),
                               "end": _utc("2026-11-19T01:00:00+00:00"),
                               "rrule": "FREQ=WEEKLY;BYDAY=WE"}],
         }},
        {"id": "agents", "name": "Agents", "kind": "renewable", "unit": "hours", "capacity": 5,
         "availability": {"timezone": "America/New_York", "holidays": "none", "weekly": {"mon": [["00:00", "24:00"]]}}},
        {"id": "claude", "name": "Claude usage", "kind": "budget", "unit": "dollars", "capacity": 200},
    ],
    "nodes": [
        project_record("aa000000", "A", governance=scratch_governance(
            "aa", [("why", "Why A.")], [("small-steps", "Small steps.")], [("it-loads", "It loads.", "cranepm load passes.")])),
        project_record("zz000000", "Z", "aa000000", category="admin", archived=True),
        task_record("aa000001", "aa000000", "it-loads", title="One", owner="agents", hours=2.25, usage={"claude": 3.5},
                    attended=True, deadline={"at": "2026-11-20T22:00:00Z", "kind": "soft"}),
        task_record("zz000001", "zz000000", title="Old", type="admin", status="done", hours=1, archived=True,
                    actual_start="2026-11-02T14:00:00Z", actual_finish="2026-11-02T15:00:00Z"),
        group_record("aa000003", "Group", "aa000000", purpose="P"),
        group_record("aa000004", "Archived group", "aa000003", archived=True),
        task_record("aa000002", "aa000003", "it-loads", title="Two", hours=1,
                    dependencies=[{"predecessor": "aa000001", "lag_hours": 0.5}, {"predecessor": "zz000001"}]),
    ],
}


def test_the_sqlite_repository_satisfies_the_protocol(tmp_path: Path) -> None:
    repository: Repository = SqliteRepository(tmp_path / "store.db")
    assert hasattr(repository, "load_state") and hasattr(repository, "replace_state")


def test_fixture_inputs_round_trip_through_sqlite(tmp_path: Path) -> None:
    state = read_data_home(FIXTURE_HOME)
    repository = SqliteRepository(tmp_path / "store.db")
    repository.replace_state(state)
    assert repository.load_state() == state


def test_every_input_kind_round_trips(tmp_path: Path) -> None:
    state = state_from_mapping(RICH_INPUTS)
    assert state.at_risk_float_hours == 4.5
    assert [g.archived for g in state.groups] == [False, True] and state.tasks[1].archived
    repository = SqliteRepository(tmp_path / "store.db")
    repository.replace_state(state)
    assert repository.load_state() == state


def test_replace_state_replaces_rather_than_adds(tmp_path: Path) -> None:
    repository = SqliteRepository(tmp_path / "store.db")
    repository.replace_state(state_from_mapping(RICH_INPUTS))
    fixture = read_data_home(FIXTURE_HOME)
    repository.replace_state(fixture)
    assert repository.load_state() == fixture


def test_an_empty_store_loads_an_empty_state(tmp_path: Path) -> None:
    assert SqliteRepository(tmp_path / "store.db").load_state() == State(projects=(), tasks=(), resources=())


def test_c9_the_store_holds_input_fields_only(tmp_path: Path) -> None:
    db = tmp_path / "store.db"
    SqliteRepository(db).replace_state(read_data_home(FIXTURE_HOME))
    assert columns_beyond_inputs(db) == []


def test_c9_the_store_with_a_baseline_holds_input_fields_only(tmp_path: Path) -> None:
    db = tmp_path / "store.db"
    SqliteRepository(db).replace_state(read_data_home(FIXTURE_HOME), [BASELINE])
    assert columns_beyond_inputs(db) == []


def test_c9_plant_a_slipped_column_on_the_baselines_is_flagged(tmp_path: Path) -> None:
    # Slipped is computed against a baseline every time, never stored with it.
    db = tmp_path / "planted.db"
    with sqlite3.connect(db) as connection:
        connection.executescript(SCHEMA)
        connection.execute("ALTER TABLE baseline_dates ADD COLUMN slipped INTEGER")
    assert columns_beyond_inputs(db) == ["baseline_dates.slipped is not an input field"]


def test_baselines_round_trip_oldest_first_and_load_replaces_them(tmp_path: Path) -> None:
    repository = SqliteRepository(tmp_path / "store.db")
    # Names may repeat: the later one is a second "plan", told apart by its id.
    later = Baseline(id="b7plan01", name="plan", saved_at=_utc("2026-11-17T09:00:00+00:00"),
                     data_date=_utc("2026-11-17T09:00:00+00:00"), data_home_commit=None, inputs_changed_since_commit=False,
                     tasks={"d370knsv": BaselineDates(None, None)})
    repository.replace_state(read_data_home(FIXTURE_HOME), [later, BASELINE])
    assert repository.load_baselines() == (BASELINE, later)
    repository.replace_state(read_data_home(FIXTURE_HOME))
    assert repository.load_baselines() == ()


def test_c9_plant_a_derived_column_is_flagged(tmp_path: Path) -> None:
    db = tmp_path / "planted.db"
    with sqlite3.connect(db) as connection:
        connection.executescript(SCHEMA)
        connection.execute("ALTER TABLE tasks ADD COLUMN finish TEXT")
        connection.execute("CREATE TABLE task_float (slug TEXT, total_float REAL)")
    assert columns_beyond_inputs(db) == ["tasks.finish is not an input field", "table task_float is not an input table"]


def test_register_adds_a_category_and_a_task_type(tmp_path: Path) -> None:
    repository = SqliteRepository(tmp_path / "store.db")
    assert repository.register_category(Category("research", True, 10.0)) is True
    assert repository.register_task_type(TaskType("code")) is True
    state = repository.load_state()
    assert state.categories == (Category("research", True, 10.0),)
    assert state.task_types == (TaskType("code"),)


def test_registering_twice_is_a_no_op(tmp_path: Path) -> None:
    repository = SqliteRepository(tmp_path / "store.db")
    repository.register_category(Category("research"))
    repository.register_task_type(TaskType("code"))
    assert repository.register_category(Category("research")) is False
    assert repository.register_task_type(TaskType("code")) is False
    state = repository.load_state()
    assert state.categories == (Category("research"),) and state.task_types == (TaskType("code"),)


def test_registering_a_category_again_with_other_settings_is_refused(tmp_path: Path) -> None:
    repository = SqliteRepository(tmp_path / "store.db")
    repository.register_category(Category("research"))
    with pytest.raises(DomainError, match="already registered with other settings"):
        repository.register_category(Category("research", one_at_a_time=True))


# ----- the human role's attended share -----

def _with_share(resource: str, share: object) -> dict[str, object]:
    inputs = copy.deepcopy(RICH_INPUTS)
    for raw in inputs["resources"]:  # type: ignore[union-attr]
        raw.pop("attended_share", None)  # type: ignore[union-attr]
        if raw["id"] == resource:  # type: ignore[index]
            raw["attended_share"] = share  # type: ignore[index]
    return inputs


def test_the_attended_share_is_read_and_defaults_to_a_half() -> None:
    shares = {r.id: r.attended_share for r in state_from_mapping(_with_share("human", 0.25)).resources}
    assert shares["human"] == 0.25
    assert {r.id: r.attended_share for r in state_from_mapping(_with_share("none", 0)).resources}["human"] == 0.5


@pytest.mark.parametrize("resource, share, message", [
    ("human", 0.3, "resource human: attended share must be 0.25, 0.5, 0.75 or 1, got 0.3"),
    ("human", 0, "resource human: attended share must be 0.25, 0.5, 0.75 or 1, got 0.0"),
    ("human", 1.25, "resource human: attended share must be 0.25, 0.5, 0.75 or 1, got 1.25"),
    ("human", "half", "resource human: attended_share must be a number, got 'half'"),
    ("agents", 0.5, "resource agents: attended_share is a setting of the human role ('human') only"),
])
def test_an_attended_share_off_its_steps_or_off_the_human_role_fails_the_load(resource: str, share: object,
                                                                             message: str) -> None:
    with pytest.raises(InputError) as caught:
        state_from_mapping(_with_share(resource, share))
    assert message in str(caught.value)


# The at-risk threshold: `[health] at_risk_float_hours` in user.toml, 8
# working hours when absent; anything but a non-negative number fails the load, naming the key.
def test_the_at_risk_threshold_is_read_and_defaults_to_eight() -> None:
    assert state_from_mapping(RICH_INPUTS).at_risk_float_hours == 4.5
    absent = {k: v for k, v in RICH_INPUTS.items() if k != "health"}
    assert state_from_mapping(absent).at_risk_float_hours == 8


@pytest.mark.parametrize("health, message", [
    ({"at_risk_float_hours": -1}, "the at-risk threshold must be a non-negative number of working hours, got -1.0"),
    ({"at_risk_float_hours": "8"}, "health: at_risk_float_hours must be a number"),
    ({"at_risk_float_hours": True}, "health: at_risk_float_hours must be a number"),
    ({"at_risk_hours": 8}, "health: unknown field(s) at_risk_hours"),
])
def test_an_at_risk_threshold_that_is_not_a_non_negative_number_fails_the_load(health: object, message: str) -> None:
    with pytest.raises(InputError) as caught:
        state_from_mapping({**RICH_INPUTS, "health": health})
    assert message in str(caught.value)


# ----- a range to the day's end, 24:00 -----

def _agents_around_the_clock(end: str) -> dict[str, object]:
    """RICH_INPUTS with the agents working 00:00 to `end` each day and one two-hour task of theirs."""
    inputs = copy.deepcopy(RICH_INPUTS)
    agents = next(r for r in inputs["resources"] if r["id"] == "agents")  # type: ignore[union-attr,index]
    agents["availability"]["weekly"] = {day: [["00:00", end]] for day in WEEKDAYS}  # type: ignore[index]
    task = {k: v for k, v in inputs["nodes"][2].items() if k != "deadline"}  # type: ignore[index,union-attr]
    inputs["nodes"] = [inputs["nodes"][0], {**task, "hours": 2, "attended": False}]  # type: ignore[index]
    return inputs


def test_agents_working_00_00_to_24_00_work_across_midnight_with_no_gap() -> None:
    # Sunday 22 November 23:00 in New York is 04:00Z on Monday: two hours run to Monday 01:00, one segment.
    schedule = scheduled(state_from_mapping(_agents_around_the_clock("24:00")), _utc("2026-11-23T04:00:00+00:00"))
    assert schedule.tasks["aa000001"].segments == ((_utc("2026-11-23T04:00:00+00:00"), _utc("2026-11-23T06:00:00+00:00")),)


def test_control_agents_working_00_00_to_23_45_lose_the_quarter_before_midnight() -> None:
    schedule = scheduled(state_from_mapping(_agents_around_the_clock("23:45")), _utc("2026-11-23T04:00:00+00:00"))
    assert schedule.tasks["aa000001"].finish == _utc("2026-11-23T06:15:00+00:00")


@pytest.mark.parametrize("pair, message", [
    (["24:00", "24:00"], "agents availability weekly mon: a time range cannot start at 24:00, the day's end"),
    (["24:00", "01:00"], "agents availability weekly mon: a time range cannot start at 24:00, the day's end"),
    (["09:00", "00:00"], "agents availability weekly mon: a time range ends at 00:00, the day's start; the day's end is 24:00"),
    (["00:00", "00:00"], "agents availability weekly mon: a time range ends at 00:00, the day's start"),
    (["22:00", "24:15"], "agents availability weekly mon: 24:15 lies past the day's end, 24:00"),
])
def test_24_00_only_ends_a_range_and_00_00_ends_none(pair: list[str], message: str) -> None:
    inputs = copy.deepcopy(RICH_INPUTS)
    agents = next(r for r in inputs["resources"] if r["id"] == "agents")  # type: ignore[union-attr,index]
    agents["availability"]["weekly"] = {"mon": [pair]}  # type: ignore[index]
    with pytest.raises(InputError) as caught:
        state_from_mapping(inputs)
    assert message in str(caught.value)


def test_a_rebuild_that_another_rebuild_runs_inside_still_lands_and_so_does_the_other(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Two rebuilds of one store at once, as two commands that each find it older than its inputs run them: the
    second starts while the first is between dropping TABLES[0] and TABLES[1]. Rebuilt in steps that each commit
    alone, the first then dropped the tables the second had just filled but TABLES[0], which it had already
    dropped, so its insert into it collided with the second's rows: UNIQUE constraint failed: resources.id, as
    cranepm brief once failed. Rebuilt in one transaction, the second waits for the first, and both land."""
    path = tmp_path / "store.db"
    first, second = read_data_home(FIXTURE_HOME), state_from_mapping(RICH_INPUTS)
    SqliteRepository(path).replace_state(first)
    between = f"DROP TABLE IF EXISTS {TABLES[1]}"
    errors: list[BaseException] = []
    other: list[threading.Thread] = []
    connect = sqlite3.connect

    def the_second_rebuild() -> None:
        try:
            SqliteRepository(path).replace_state(second)
        except BaseException as error:  # the test reads it from the main thread
            errors.append(error)

    def traced(statement: str) -> None:
        if between in statement and threading.current_thread() is threading.main_thread() and not other:
            other.append(threading.Thread(target=the_second_rebuild))
            other[0].start()
            other[0].join(timeout=1)  # done at once where nothing holds it back; held back, it waits for the first

    def connect_traced(*args: Any, **kwargs: Any) -> sqlite3.Connection:
        connection = connect(*args, **kwargs)
        connection.set_trace_callback(traced)
        return connection

    monkeypatch.setattr(sqlite3, "connect", connect_traced)
    SqliteRepository(path).replace_state(first)
    assert other, f"no rebuild ran {between!r}"
    other[0].join(timeout=30)
    assert not other[0].is_alive() and errors == []
    assert SqliteRepository(path).load_state() == second


@as_program  # the subject is two commands rebuilding one store at once
def test_two_loads_into_one_store_started_at_once_both_answer(tmp_path: Path) -> None:
    home, path = write_data_home(tmp_path / "data"), tmp_path / "store.db"
    started = [subprocess.Popen([*cranepm_program(), "load", "--data-home", str(home), "--db", str(path)],
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True) for _ in range(4)]
    for process in started:
        _, err = process.communicate(timeout=60)
        assert process.returncode == 0, err
    assert SqliteRepository(path).load_state() == read_data_home(home)


def test_a_rebuild_that_fails_keeps_the_store_as_it_was(tmp_path: Path) -> None:
    repository = SqliteRepository(tmp_path / "store.db")
    fixture = read_data_home(FIXTURE_HOME)
    repository.replace_state(fixture)
    twice: tuple[tuple[str, int | None, int | None], ...] = (("nodes.jsonl", 1, 1), ("nodes.jsonl", 1, 1))
    with pytest.raises(sqlite3.IntegrityError, match="inputs_read.path"):
        repository.replace_state(state_from_mapping(RICH_INPUTS), reads=twice)
    assert repository.load_state() == fixture
