"""The SQLite repository: inputs round-trip, and only inputs are stored.

The guard on stored fields compares every table's columns with an explicit list of input fields kept
here, apart from the store's own schema, so a derived column added to the store fails
the test.
"""

import copy
import sqlite3
from datetime import date, datetime
from pathlib import Path

from cranepm.cli.datahome import read_data_home
from cranepm.cli.inputs import InputError, state_from_mapping
import pytest

from cranepm.domain.model import Baseline, BaselineDates, Category, DomainError, State, TaskType
from cranepm.store.repository import Repository
from cranepm.store.sqlite import SCHEMA, SqliteRepository
from scratch_governance import fixture_home, scratch_governance

FIXTURE_HOME = fixture_home()

# The input fields each table may hold, plus the keys that link rows.
INPUT_FIELDS: dict[str, set[str]] = {
    "resources": {"id", "name", "kind", "unit", "capacity", "attended_share"},
    "availabilities": {"resource_id", "timezone", "holidays"},
    "weekly_ranges": {"resource_id", "weekday", "range_start", "range_end"},
    "exceptions": {"resource_id", "day"},
    "exception_ranges": {"resource_id", "day", "range_start", "range_end"},
    "fixed_blocks": {"resource_id", "title", "block_start", "block_end", "rrule"},
    "projects": {"id", "title", "goal", "category", "archived", "purpose", "intent", "objectives", "scope_in",
                 "scope_open", "governance_path", "parent", "places"},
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
                            {"day": date(2026, 12, 28), "ranges": [["10:00", "12:00"]]}],
             "fixed_blocks": [{"title": "Dojo", "start": _utc("2026-11-18T23:00:00+00:00"),
                               "end": _utc("2026-11-19T01:00:00+00:00"),
                               "rrule": "FREQ=WEEKLY;BYDAY=WE"}],
         }},
        {"id": "agents", "name": "Agents", "kind": "renewable", "unit": "hours", "capacity": 5,
         "availability": {"timezone": "America/New_York", "holidays": "none", "weekly": {"mon": [["09:00", "17:00"]]}}},
        {"id": "claude", "name": "Claude usage", "kind": "budget", "unit": "dollars", "capacity": 200},
    ],
    "nodes": [
        {"id": "aa000000", "kind": "project", "title": "A", "category": "research",
         "governance": scratch_governance("aa", [("why", "Why A.")], [("small-steps", "Small steps.")],
                                          [("it-loads", "It loads.", "cranepm load passes.")])},
        {"id": "zz000000", "kind": "project", "title": "Z", "governance": scratch_governance("zz", [("why", "Why Z.")]),
         "category": "admin", "archived": True, "parent": "aa000000"},
        {"id": "aa000001", "kind": "task", "parent": "aa000000", "serves": ["it-loads"], "title": "One", "purpose": "P",
         "acceptance_criteria": "C", "type": "code", "status": "not_started", "owner": "agents", "hours": 2.25,
         "usage": {"claude": 3.5}, "attended": True, "deadline": {"at": "2026-11-20T22:00:00Z", "kind": "soft"}},
        {"id": "zz000001", "kind": "task", "parent": "zz000000", "title": "Old", "purpose": "P", "acceptance_criteria": "C",
         "type": "admin", "status": "done", "owner": "human", "hours": 1, "archived": True,
         "actual_start": "2026-11-02T14:00:00Z", "actual_finish": "2026-11-02T15:00:00Z"},
        {"id": "aa000003", "kind": "group", "parent": "aa000000", "title": "Group", "purpose": "P"},
        {"id": "aa000004", "kind": "group", "parent": "aa000003", "title": "Archived group", "archived": True},
        {"id": "aa000002", "kind": "task", "parent": "aa000003", "serves": ["it-loads"], "title": "Two", "purpose": "P",
         "acceptance_criteria": "C", "type": "code", "status": "not_started", "owner": "human", "hours": 1,
         "dependencies": [{"predecessor": "aa000001", "lag_hours": 0.5}, {"predecessor": "zz000001"}]},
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
