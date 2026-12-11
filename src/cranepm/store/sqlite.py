"""SQLite storage of inputs.

Every table holds input fields only: no date the engine computes, no float, no critical flag, no
readiness, no rollup. Saved baselines are stored beside the other inputs: a baseline's dates were
computed once, when it was saved, and CranePM cannot compute them again, so they enter as inputs, read
from the data home's `baselines/` by `cranepm load`. Beside the inputs, `inputs_read` records the files
the rebuild read them from (cranepm/cli/reads.py), so a command can tell whether the store is older than
they are. Rows come back in insertion order, so a loaded
`State` equals the one that was stored. Instants are stored as `YYYY-MM-DDTHH:MM:SSZ` text and local
times as `HH:MM` text, the day's end as `24:00` (`TimeRange.text`).
"""

import json
import sqlite3
from collections.abc import Iterator, Sequence
from contextlib import contextmanager
from datetime import date, datetime, timezone
from pathlib import Path
from urllib.parse import quote

from cranepm.domain.model import (
    AT_RISK_FLOAT_HOURS,
    Availability,
    Baseline,
    BaselineDates,
    AvailabilityException,
    Category,
    DomainError,
    Deadline,
    DeadlineKind,
    Dependency,
    FixedBlock,
    Group,
    Project,
    Resource,
    ResourceKind,
    State,
    Statement,
    Status,
    Task,
    TaskType,
    TimeRange,
    Usage,
)

SCHEMA = """
CREATE TABLE IF NOT EXISTS resources (
    id TEXT PRIMARY KEY, name TEXT NOT NULL, kind TEXT NOT NULL, unit TEXT NOT NULL, capacity INTEGER NOT NULL,
    attended_share REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS availabilities (
    resource_id TEXT PRIMARY KEY, timezone TEXT NOT NULL, holidays TEXT
);
CREATE TABLE IF NOT EXISTS weekly_ranges (
    resource_id TEXT NOT NULL, weekday INTEGER NOT NULL, range_start TEXT NOT NULL, range_end TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS exceptions (
    resource_id TEXT NOT NULL, day TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS exception_ranges (
    resource_id TEXT NOT NULL, day TEXT NOT NULL, range_start TEXT NOT NULL, range_end TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS fixed_blocks (
    resource_id TEXT NOT NULL, title TEXT NOT NULL, block_start TEXT NOT NULL, block_end TEXT NOT NULL, rrule TEXT
);
CREATE TABLE IF NOT EXISTS projects (
    id TEXT PRIMARY KEY, title TEXT NOT NULL, goal TEXT NOT NULL, category TEXT NOT NULL, archived INTEGER NOT NULL,
    purpose TEXT NOT NULL, intent TEXT NOT NULL, objectives TEXT NOT NULL, scope_in TEXT NOT NULL,
    scope_open TEXT NOT NULL, governance_path TEXT NOT NULL, parent TEXT,
    places TEXT NOT NULL, on_this_machine INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS node_groups (
    id TEXT PRIMARY KEY, parent TEXT NOT NULL, title TEXT NOT NULL, purpose TEXT, archived INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS tasks (
    id TEXT PRIMARY KEY, parent TEXT NOT NULL, title TEXT NOT NULL, purpose TEXT NOT NULL,
    acceptance_criteria TEXT NOT NULL, type TEXT NOT NULL, status TEXT NOT NULL, owner TEXT NOT NULL,
    hours REAL NOT NULL, remaining_hours REAL, deadline_at TEXT, deadline_kind TEXT, start_no_earlier_than TEXT,
    attended INTEGER NOT NULL, actual_start TEXT, actual_finish TEXT, serves TEXT NOT NULL, archived INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS dependencies (
    successor TEXT NOT NULL, predecessor TEXT NOT NULL, lag_hours REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS usage (
    task_id TEXT NOT NULL, resource TEXT NOT NULL, amount REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS categories (
    name TEXT PRIMARY KEY, one_at_a_time INTEGER NOT NULL, weekly_target_hours REAL
);
CREATE TABLE IF NOT EXISTS task_types (
    name TEXT PRIMARY KEY
);
CREATE TABLE IF NOT EXISTS health (
    at_risk_float_hours REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS baselines (
    id TEXT PRIMARY KEY, name TEXT NOT NULL, saved_at TEXT NOT NULL, data_date TEXT NOT NULL, data_home_commit TEXT,
    inputs_changed_since_commit INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS baseline_dates (
    baseline TEXT NOT NULL, task_id TEXT NOT NULL, start TEXT, finish TEXT
);
CREATE TABLE IF NOT EXISTS inputs_read (
    path TEXT PRIMARY KEY, mtime_ns INTEGER, size INTEGER
);
"""

TABLES = (
    "resources", "availabilities", "weekly_ranges", "exceptions", "exception_ranges", "fixed_blocks",
    "projects", "node_groups", "tasks", "dependencies", "usage", "categories", "task_types", "health",
    "baselines", "baseline_dates", "inputs_read",
)


def _instant_text(value: datetime | None) -> str | None:
    return None if value is None else value.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _instant(text: str | None) -> datetime | None:
    return None if text is None else datetime.strptime(text, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)


def _required_instant(text: str) -> datetime:
    return datetime.strptime(text, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)


def _statements_text(statements: tuple[Statement, ...]) -> str:
    return json.dumps([[s.id, s.text, s.check] for s in statements])


def _statements(text: str) -> tuple[Statement, ...]:
    return tuple(Statement(ident, body, check) for ident, body, check in json.loads(text))


class StoreError(ValueError):
    """The store cannot be read as this version of CranePM writes it."""


InputRead = tuple[str, int | None, int | None]  # a file the rebuild read: path, st_mtime_ns, st_size (cranepm/cli/reads.py)


def inputs_read(path: Path) -> tuple[InputRead, ...]:
    """The files the store at `path` was rebuilt from, as the rebuild recorded them, by one query on a
    read-only connection, so asking writes nothing; a store that cannot answer, such as one written
    before the record was kept, raises StoreError."""
    try:
        # quote, not Path.as_uri, which imports urllib.request, a fifth of a brief's time
        connection = sqlite3.connect(f"file:{quote(str(path.resolve()))}?mode=ro", uri=True)
        try:
            return tuple(connection.execute("SELECT path, mtime_ns, size FROM inputs_read ORDER BY rowid"))
        finally:
            connection.close()
    except sqlite3.DatabaseError as error:
        raise StoreError(f"the store at {path} cannot be read ({error}); rebuild it with `cranepm load`") from error


class SqliteRepository:
    """A `Repository` over one SQLite file."""

    def __init__(self, path: Path) -> None:
        self.path = path

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        connection = sqlite3.connect(self.path)
        try:
            connection.executescript(SCHEMA)
            with connection:
                yield connection
        finally:
            connection.close()

    def replace_state(self, state: State, baselines: Sequence[Baseline] = (), reads: Sequence[InputRead] = ()) -> None:
        """Rebuild the store from `state` and the saved `baselines`, with `reads`, the files they were
        read from: tables are dropped and recreated, so a store written by an older schema is replaced rather
        than mixed. The drops, the schema and the inserts are one transaction, begun IMMEDIATE, so a rebuild
        another command starts meanwhile waits for this one rather than dropping or filling tables inside it,
        a reader sees the store whole, before or after, and a rebuild that fails keeps the store as it was."""
        self.path.parent.mkdir(parents=True, exist_ok=True)
        db = sqlite3.connect(self.path, autocommit=True)  # executescript runs inside the transaction, never commits it
        try:
            db.execute("BEGIN IMMEDIATE")
            try:
                db.executescript("".join(f"DROP TABLE IF EXISTS {table};" for table in TABLES) + SCHEMA)
                self._insert(db, state, baselines, reads)
            except BaseException:
                db.execute("ROLLBACK")
                raise
            db.execute("COMMIT")
        finally:
            db.close()

    @staticmethod
    def _insert(db: sqlite3.Connection, state: State, baselines: Sequence[Baseline], reads: Sequence[InputRead]) -> None:
        """The rows of `state`, the `baselines` and the `reads`, into the empty tables of a rebuild."""
        db.executemany("INSERT INTO inputs_read VALUES (?, ?, ?)", reads)
        db.execute("INSERT INTO health VALUES (?)", (state.at_risk_float_hours,))
        for c in state.categories:
            db.execute("INSERT INTO categories VALUES (?, ?, ?)", (c.name, int(c.one_at_a_time), c.weekly_target_hours))
        for k in state.task_types:
            db.execute("INSERT INTO task_types VALUES (?)", (k.name,))
        for r in state.resources:
            db.execute("INSERT INTO resources VALUES (?, ?, ?, ?, ?, ?)",
                       (r.id, r.name, r.kind.value, r.unit, r.capacity, r.attended_share))
        for a in state.availabilities:
            db.execute("INSERT INTO availabilities VALUES (?, ?, ?)", (a.resource_id, a.timezone, a.holidays))
            for weekday, ranges in enumerate(a.weekly):
                for rng in ranges:
                    db.execute("INSERT INTO weekly_ranges VALUES (?, ?, ?, ?)",
                               (a.resource_id, weekday, *rng.text()))
            for e in a.exceptions:
                db.execute("INSERT INTO exceptions VALUES (?, ?)", (a.resource_id, e.day.isoformat()))
                for rng in e.ranges:
                    db.execute("INSERT INTO exception_ranges VALUES (?, ?, ?, ?)",
                               (a.resource_id, e.day.isoformat(), *rng.text()))
            for b in a.fixed_blocks:
                db.execute("INSERT INTO fixed_blocks VALUES (?, ?, ?, ?, ?)",
                           (a.resource_id, b.title, _instant_text(b.start), _instant_text(b.end), b.rrule))
        for p in state.projects:
            db.execute("INSERT INTO projects VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                       (p.id, p.title, p.goal, p.category, int(p.archived), _statements_text(p.purpose),
                        _statements_text(p.intent), _statements_text(p.objectives),
                        json.dumps(list(p.scope_in)),
                        json.dumps(list(p.scope_open)), p.governance_path, p.parent,
                        json.dumps(list(p.places)), int(p.on_this_machine)))
        for g in state.groups:
            db.execute("INSERT INTO node_groups VALUES (?, ?, ?, ?, ?)",
                       (g.id, g.parent, g.title, g.purpose, int(g.archived)))
        for t in state.tasks:
            db.execute(
                "INSERT INTO tasks VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (t.id, t.parent, t.title, t.purpose, t.acceptance_criteria, t.type,
                 t.status.value, t.owner, t.hours, t.remaining_hours,
                 None if t.deadline is None else _instant_text(t.deadline.at),
                 None if t.deadline is None else t.deadline.kind.value,
                 _instant_text(t.start_no_earlier_than), int(t.attended),
                 _instant_text(t.actual_start), _instant_text(t.actual_finish), json.dumps(list(t.serves)),
                 int(t.archived)),
            )
            for d in t.dependencies:
                db.execute("INSERT INTO dependencies VALUES (?, ?, ?)", (t.id, d.predecessor, d.lag_hours))
            for u in t.usage:
                db.execute("INSERT INTO usage VALUES (?, ?, ?)", (t.id, u.resource, u.amount))
        for b in baselines:
            db.execute("INSERT INTO baselines VALUES (?, ?, ?, ?, ?, ?)",
                       (b.id, b.name, _instant_text(b.saved_at), _instant_text(b.data_date), b.data_home_commit,
                        int(b.inputs_changed_since_commit)))
            for ident, dates in sorted(b.tasks.items()):
                db.execute("INSERT INTO baseline_dates VALUES (?, ?, ?, ?)",
                           (b.id, ident, _instant_text(dates.start), _instant_text(dates.finish)))

    def load_state(self) -> State:
        try:
            return self._load_state()
        except sqlite3.OperationalError as error:
            raise StoreError(f"the store at {self.path} cannot be read ({error}); "
                             "rebuild it with `cranepm load`") from error

    def _load_state(self) -> State:
        with self._connect() as db:
            resources = tuple(
                Resource(row[0], row[1], ResourceKind(row[2]), row[3], row[4], float(row[5]))
                for row in db.execute("SELECT id, name, kind, unit, capacity, attended_share FROM resources ORDER BY rowid")
            )
            availabilities = tuple(self._availability(db, *row) for row in
                                   db.execute("SELECT resource_id, timezone, holidays FROM availabilities ORDER BY rowid").fetchall())
            categories = tuple(
                Category(row[0], bool(row[1]), None if row[2] is None else float(row[2]))
                for row in db.execute("SELECT name, one_at_a_time, weekly_target_hours FROM categories ORDER BY rowid")
            )
            task_types = tuple(TaskType(row[0]) for row in db.execute("SELECT name FROM task_types ORDER BY rowid"))
            health = db.execute("SELECT at_risk_float_hours FROM health").fetchone()
            projects = tuple(
                Project(row[0], row[1], row[2], row[3], bool(row[4]), purpose=_statements(row[5]),
                        intent=_statements(row[6]), objectives=_statements(row[7]),
                        scope_in=tuple(json.loads(row[8])), scope_open=tuple(json.loads(row[9])),
                        governance_path=row[10], parent=row[11],
                        places=tuple(json.loads(row[12])), on_this_machine=bool(row[13]))
                for row in db.execute("SELECT id, title, goal, category, archived, purpose, intent, objectives, "
                                      "scope_in, scope_open, governance_path, parent, places, on_this_machine "
                                      "FROM projects ORDER BY rowid")
            )
            groups = tuple(Group(row[0], row[1], row[2], row[3], bool(row[4])) for row in db.execute(
                "SELECT id, parent, title, purpose, archived FROM node_groups ORDER BY rowid"))
            tasks = tuple(self._task(db, row) for row in db.execute(
                "SELECT id, parent, title, purpose, acceptance_criteria, type, status, owner, hours, "
                "remaining_hours, deadline_at, deadline_kind, start_no_earlier_than, attended, actual_start, "
                "actual_finish, serves, archived FROM tasks ORDER BY rowid").fetchall())
        return State(projects=projects, tasks=tasks, groups=groups, resources=resources,
                     availabilities=availabilities, categories=categories, task_types=task_types,
                     at_risk_float_hours=AT_RISK_FLOAT_HOURS if health is None else float(health[0]))

    def load_baselines(self) -> tuple[Baseline, ...]:
        """The saved baselines, oldest first."""
        try:
            with self._connect() as db:
                rows = db.execute("SELECT id, name, saved_at, data_date, data_home_commit, inputs_changed_since_commit "
                                  "FROM baselines ORDER BY saved_at, rowid").fetchall()
                return tuple(
                    Baseline(id=ident, name=name, saved_at=_required_instant(saved_at), data_date=_required_instant(data_date),
                             data_home_commit=commit, inputs_changed_since_commit=bool(changed),
                             tasks={task: BaselineDates(_instant(start), _instant(finish)) for task, start, finish in
                                    db.execute("SELECT task_id, start, finish FROM baseline_dates WHERE baseline = ? "
                                               "ORDER BY rowid", (ident,))})
                    for ident, name, saved_at, data_date, commit, changed in rows)
        except sqlite3.OperationalError as error:
            raise StoreError(f"the store at {self.path} cannot be read ({error}); "
                             "rebuild it with `cranepm load`") from error

    def register_category(self, category: Category) -> bool:
        with self._connect() as db:
            row = db.execute("SELECT one_at_a_time, weekly_target_hours FROM categories WHERE name = ?",
                             (category.name,)).fetchone()
            if row is not None:
                stored = (bool(row[0]), None if row[1] is None else float(row[1]))
                if stored != (category.one_at_a_time, category.weekly_target_hours):
                    raise DomainError(f"category {category.name} is already registered with other settings")
                return False
            db.execute("INSERT INTO categories VALUES (?, ?, ?)",
                       (category.name, int(category.one_at_a_time), category.weekly_target_hours))
            return True

    def register_task_type(self, task_type: TaskType) -> bool:
        with self._connect() as db:
            if db.execute("SELECT 1 FROM task_types WHERE name = ?", (task_type.name,)).fetchone() is not None:
                return False
            db.execute("INSERT INTO task_types VALUES (?)", (task_type.name,))
            return True

    @staticmethod
    def _availability(db: sqlite3.Connection, resource_id: str, zone: str, holidays: str | None) -> Availability:
        weekly: list[list[TimeRange]] = [[] for _ in range(7)]
        for weekday, start, end in db.execute(
                "SELECT weekday, range_start, range_end FROM weekly_ranges WHERE resource_id = ? ORDER BY rowid", (resource_id,)):
            weekly[weekday].append(TimeRange.from_text(start, end))
        exceptions = []
        for (day,) in db.execute("SELECT day FROM exceptions WHERE resource_id = ? ORDER BY rowid", (resource_id,)).fetchall():
            ranges = tuple(TimeRange.from_text(s, e) for s, e in db.execute(
                "SELECT range_start, range_end FROM exception_ranges WHERE resource_id = ? AND day = ? ORDER BY rowid",
                (resource_id, day)))
            exceptions.append(AvailabilityException(date.fromisoformat(day), ranges))
        blocks = tuple(
            FixedBlock(title, _required_instant(start), _required_instant(end), rrule)
            for title, start, end, rrule in db.execute(
                "SELECT title, block_start, block_end, rrule FROM fixed_blocks WHERE resource_id = ? ORDER BY rowid",
                (resource_id,))
        )
        return Availability(resource_id=resource_id, timezone=zone, weekly=tuple(tuple(w) for w in weekly),
                            holidays=holidays, exceptions=tuple(exceptions), fixed_blocks=blocks)

    @staticmethod
    def _task(db: sqlite3.Connection, row: tuple[object, ...]) -> Task:
        (ident, parent, title, purpose, criteria, type_, status, owner, hours, remaining,
         deadline_at, deadline_kind, snet, attended, actual_start, actual_finish, serves, archived) = row
        assert isinstance(ident, str)
        dependencies = tuple(Dependency(p, lag) for p, lag in db.execute(
            "SELECT predecessor, lag_hours FROM dependencies WHERE successor = ? ORDER BY rowid", (ident,)))
        usage = tuple(Usage(r, a) for r, a in db.execute(
            "SELECT resource, amount FROM usage WHERE task_id = ? ORDER BY rowid", (ident,)))
        deadline = None
        if isinstance(deadline_at, str) and isinstance(deadline_kind, str):
            deadline = Deadline(_required_instant(deadline_at), DeadlineKind(deadline_kind))
        return Task(
            id=ident, parent=str(parent),
            title=str(title), purpose=str(purpose), acceptance_criteria=str(criteria), type=str(type_),
            status=Status(str(status)), owner=str(owner), hours=float(str(hours)),
            usage=usage, remaining_hours=None if remaining is None else float(str(remaining)), deadline=deadline,
            start_no_earlier_than=_instant(snet if isinstance(snet, str) else None), dependencies=dependencies,
            attended=bool(attended), actual_start=_instant(actual_start if isinstance(actual_start, str) else None),
            actual_finish=_instant(actual_finish if isinstance(actual_finish, str) else None),
            serves=tuple(json.loads(str(serves))), archived=bool(archived),
        )
