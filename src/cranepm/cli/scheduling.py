"""One engine run for the CLI: the data date given or read from the clock, zones built from
their names, scheduled by PyJobShop on CP-SAT; the day's schedule, solved once and reused; and the
network's checks without a solve, for the writers of nodes.jsonl.

The day's schedule (`day_schedule`) is a cache file beside the store, `<store>.schedule`, never
edited by hand and apart from the saved baselines. It holds one solve under a key: the digest of
CranePM's own source, the day in the display zone (or the data date, when one is given), and the digest
of the scheduler's input, the state, in its printed form. A command that finds the key unchanged reads
the solve; any other key solves again and replaces the file. It is a cache of derived values, so it lives
here, not in the store, which holds inputs only. A solve that ends with no schedule within its work
limit is kept under its key too, since the same key solves the same way, and is raised again.

The file is SQLite, one row in `schedule_cache` (`CACHE_SCHEMA`), and holds data only, so reading it can
never run code. The row's key is its three key columns, its form says whether it holds a schedule or a
failed solve, and its body is that schedule or failure's message as JSON text. The JSON is
`Schedule`'s own fields, read back by `Schedule`'s own field types (`_decoded`), so the data names no
type and the cache reads back the objects the solve returned. An instant is ISO 8601 text with its
offset, and with its zone's name in brackets after it when it carries a named zone (RFC 9557). A file
that is not this form, a row under another key, or a body that does not fit `Schedule` is a miss, solved
again and replaced. A solve is written to a new file in one transaction and moved over the cache in one
step, so a reader sees the old solve or the new one, never part of one.

A brief answers at once (`brief_schedule`): on a miss with no data date given, it shows the provisional
schedule of the current state, the solver's starting placement dated with no solve
(`PyJobShopScheduler.provisional`), under the line PROVISIONAL, and starts the day's solve out of the
command's path (`solve_later`): a detached process that writes the cache and holds no stream of the
command, so a session-start hook reading the brief ends with the brief. One solve runs at a time per
store, under a lock beside the cache (`solving`): a command that waits for the day's schedule waits on a
solve already running and then reads it, and so does the solve a brief starts. A brief given a data
date asks for that instant's solve and waits for it, as `find` and `health` do.
"""

import argparse
import dataclasses
import fcntl
import functools
import json
import os
import subprocess
import sys
import tempfile
import types
import typing
from collections.abc import Iterator, Mapping
from contextlib import contextmanager
from datetime import date, datetime, timedelta, timezone, tzinfo
from enum import Enum
from pathlib import Path
from zoneinfo import ZoneInfo

import cranepm
from cranepm.domain.model import State
from cranepm.engine.errors import SolverError
from cranepm.engine.schedule import Schedule

CACHE_SCHEMA = """
CREATE TABLE schedule_cache (
    source_digest TEXT NOT NULL, day TEXT NOT NULL, state_digest TEXT NOT NULL, form TEXT NOT NULL, body TEXT NOT NULL,
    PRIMARY KEY (source_digest, day, state_digest)
)
"""
SCHEDULE_FORM, SOLVER_ERROR_FORM = "schedule", "solver error"  # what a cache row's body holds

Key = tuple[str, str, str]  # the cache's key: CranePM's source digest, the day or data date, the state's digest

PROVISIONAL = ("Schedule figures below are provisional: the plan as it stands has no solve yet today, so they show "
               "the solver's starting placement, not yet optimized. A solve is running now; a brief after it ends "
               "shows the solved figures.")


def parse_instant(text: str) -> datetime:
    """A data date given on the command line, a UTC instant such as `2026-11-16T14:00:00Z`."""
    try:
        value = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError as error:
        raise argparse.ArgumentTypeError(f"not an ISO 8601 instant: {text!r}") from error
    if value.tzinfo is None or value.utcoffset() != timedelta(0):
        raise argparse.ArgumentTypeError(f"the data date must be in UTC, written with Z: {text!r}")
    return value.astimezone(timezone.utc)


def now_on_the_grid() -> datetime:
    """The clock's time, rounded down to the 15-minute grid."""
    now = datetime.now(timezone.utc).replace(second=0, microsecond=0)
    return now - timedelta(minutes=now.minute % 15)


def _zones(state: State) -> dict[str, ZoneInfo]:
    return {a.timezone: ZoneInfo(a.timezone) for a in state.availabilities}


def today(zone: tzinfo) -> date:
    """The clock's date in `zone`: the day a day's schedule is solved for."""
    return datetime.now(zone).date()


def scheduled(state: State, data_date: datetime | None) -> Schedule:
    """One engine run over `state`: zones built from their names, the data date given or from the clock.
    The solver is imported here, so a command that reads a cached schedule never loads it."""
    from cranepm.engine.pyjobshop_scheduler import PyJobShopScheduler
    return PyJobShopScheduler().schedule(state, data_date or now_on_the_grid(), _zones(state))


def cache_of(store: Path) -> Path:
    """The day's schedule cache of the store at `store`: beside it, so each store has its own."""
    return store.with_name(store.name + ".schedule")


def day_schedule(state: State, data_date: datetime | None, store: Path, zone: tzinfo) -> Schedule:
    """The schedule of `state`, solved once a day and reused (the module's docstring): from the cache
    beside `store` when its key matches, else solved and written there, after any solve already running
    for the store ends. With no data date given, the day is today in `zone` and the schedule carries the
    data date of the day's first solve."""
    key, cache = _key(state, data_date, zone), cache_of(store)
    with solving(store):
        cached = _read(cache, key)
        if cached is None:
            try:
                cached = scheduled(state, data_date)
            except SolverError as error:
                cached = error
            _write(cache, key, cached)
    return _outcome(cached)


def brief_schedule(state: State, data_date: datetime | None, store: Path, zone: tzinfo) -> tuple[Schedule, bool]:
    """The schedule a brief shows, and whether it is provisional (the module's docstring): the day's
    schedule from the cache when its key matches; on a miss with no data date given, the provisional
    schedule at once, the day's solve started out of the command's path; with a data date, that
    instant's solve, waited for."""
    if data_date is not None:
        return day_schedule(state, data_date, store, zone), False
    cached = _read(cache_of(store), _key(state, None, zone))
    if cached is not None:
        return _outcome(cached), False
    from cranepm.engine.pyjobshop_scheduler import PyJobShopScheduler
    shown = PyJobShopScheduler().provisional(state, now_on_the_grid(), _zones(state))
    solve_later(store, zone)
    return shown, True


def solve_later(store: Path, zone: tzinfo) -> None:
    """Start the day's solve for the store at `store` in a detached process (`solve_day`): its own session,
    with no stream of this command's, so the command and whoever reads its output never wait for it. It
    starts even while another solve runs, which may be of an older state: it waits for that one, then
    finds the cache holding the state it reads or solves it."""
    subprocess.Popen([sys.executable, "-m", __name__, str(store), str(zone)], stdin=subprocess.DEVNULL,
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, close_fds=True, start_new_session=True)


def solve_day(store: Path, zone: tzinfo) -> None:
    """The day's schedule of the state the store at `store` holds, solved into its cache unless the cache
    already holds it, and solved again while the store changed during the solve, so the cache ends holding
    the state the store holds when it ends."""
    from cranepm.store.sqlite import SqliteRepository
    repository = SqliteRepository(store)
    while _read(cache_of(store), _key(state := repository.load_state(), None, zone)) is None:
        day_schedule(state, None, store, zone)


@contextmanager
def solving(store: Path) -> Iterator[None]:
    """Hold the store's solve lock, an exclusive `flock` on `<store>.schedule.lock`, waiting while another
    process holds it."""
    path = store.with_name(store.name + ".schedule.lock")
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a") as handle:
        fcntl.flock(handle, fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(handle, fcntl.LOCK_UN)


def _key(state: State, data_date: datetime | None, zone: tzinfo) -> Key:
    """The cache's key: CranePM's source, the day in `zone` or the data date given, and the state."""
    import hashlib
    when = data_date.isoformat() if data_date else f"day {today(zone).isoformat()}"
    return _source_digest(), when, hashlib.sha256(repr(state).encode()).hexdigest()


def _outcome(cached: Schedule | SolverError) -> Schedule:
    """The cached schedule, or the cached solve's failure raised again."""
    if isinstance(cached, SolverError):
        raise cached
    return cached


def _source_digest() -> str:
    """A digest of CranePM's own Python source: a change to the code that schedules solves again."""
    import hashlib
    package = Path(cranepm.__file__).parent
    digest = hashlib.sha256()
    for path in sorted(package.rglob("*.py")):
        digest.update(path.relative_to(package).as_posix().encode() + b"\0" + path.read_bytes())
    return digest.hexdigest()


def _read(cache: Path, key: Key) -> Schedule | SolverError | None:
    """The cached schedule or failed solve under `key`, or None: a missing file, one not in the cache's form,
    a row under another key and a body that does not fit its form are each a miss. The file is opened
    read-only, so reading it never writes or makes it."""
    import sqlite3
    from urllib.parse import quote
    try:
        # quote, not Path.as_uri, which imports urllib.request (cranepm/store/sqlite.py, `inputs_read`)
        connection = sqlite3.connect(f"file:{quote(str(cache.resolve()))}?mode=ro", uri=True)
        try:
            row = connection.execute("SELECT form, body FROM schedule_cache "
                                     "WHERE source_digest = ? AND day = ? AND state_digest = ?", key).fetchone()
        finally:
            connection.close()
        if row is None:
            return None
        form, body = row
        if form == SCHEDULE_FORM:
            return _decoded(Schedule, json.loads(body))
        if form == SOLVER_ERROR_FORM:
            return SolverError(_decoded(str, json.loads(body)))
        return None
    except Exception:  # any failure to read a cache is a miss, and the solve replaces the file
        return None


def _write(cache: Path, key: Key, solved: Schedule | SolverError) -> None:
    """Replace the cache with `solved` under `key`: one row written to a new file in one transaction, then
    moved over the cache in one step, so two sessions solving at once never leave a torn file and a reader
    never sees part of a write."""
    import sqlite3
    form, body = (SOLVER_ERROR_FORM, str(solved)) if isinstance(solved, SolverError) else (SCHEDULE_FORM, _encoded(solved))
    cache.parent.mkdir(parents=True, exist_ok=True)
    handle, temporary = tempfile.mkstemp(dir=cache.parent, prefix=cache.name + ".")
    os.close(handle)
    try:
        connection = sqlite3.connect(temporary, isolation_level=None)
        try:
            connection.execute("BEGIN")
            connection.execute(CACHE_SCHEMA)
            connection.execute("INSERT INTO schedule_cache VALUES (?, ?, ?, ?, ?)", (*key, form, json.dumps(body)))
            connection.execute("COMMIT")
        finally:
            connection.close()
        os.replace(temporary, cache)
    except BaseException:
        Path(temporary).unlink(missing_ok=True)
        raise


class CacheFormError(ValueError):
    """A cache body that does not fit the form of the field it is read into."""


def _encoded(value: object) -> object:
    """`value`, one of `Schedule`'s fields or `Schedule` itself, as JSON data: a dataclass as an object of its
    fields, a mapping as an object, a tuple as an array, an enum as its value and an instant as its text
    (`_instant_text`)."""
    if isinstance(value, datetime):
        return _instant_text(value)
    if isinstance(value, Enum):
        return value.value
    if dataclasses.is_dataclass(value) and not isinstance(value, type):
        return {field.name: _encoded(getattr(value, field.name)) for field in dataclasses.fields(value)}
    if isinstance(value, Mapping):
        return {key: _encoded(item) for key, item in value.items()}
    if isinstance(value, tuple):
        return [_encoded(item) for item in value]
    return value


def _decoded(kind: object, data: object) -> typing.Any:
    """`data`, read by `_encoded`'s form into `kind`, a type `Schedule`'s fields name, or CacheFormError where
    it does not fit: each type comes from the field, never from the data."""
    origin, args = typing.get_origin(kind), typing.get_args(kind)
    if origin in (typing.Union, types.UnionType):
        if data is None and type(None) in args:
            return None
        (inner,) = (arg for arg in args if arg is not type(None))
        return _decoded(inner, data)
    if isinstance(kind, type) and dataclasses.is_dataclass(kind):
        hints = _field_types(kind)
        if not isinstance(data, dict) or data.keys() != hints.keys():
            raise CacheFormError(f"{kind.__name__} needs the fields {sorted(hints)}")
        return kind(**{name: _decoded(hints[name], data[name]) for name in hints})
    if origin is Mapping:
        return {_decoded(args[0], key): _decoded(args[1], item) for key, item in _of(dict, data).items()}
    if origin is tuple:
        items = _of(list, data)
        if len(args) == 2 and args[1] is Ellipsis:
            return tuple(_decoded(args[0], item) for item in items)
        if len(items) != len(args):
            raise CacheFormError(f"{kind} needs {len(args)} items")
        return tuple(_decoded(arg, item) for arg, item in zip(args, items))
    if kind is datetime:
        return _instant(_of(str, data))
    if isinstance(kind, type) and issubclass(kind, Enum):
        return kind(data)
    if kind is float and type(data) in (int, float):  # JSON keeps 4 and 4.0 apart, so each reads back as written
        return data
    if kind in (str, int, bool) and type(data) is kind:
        return data
    raise CacheFormError(f"{data!r} is not a {kind}")


@functools.cache
def _field_types(kind: type) -> dict[str, object]:
    """The type each field of the dataclass `kind` names, by field, in field order."""
    hints = typing.get_type_hints(kind)
    return {field.name: hints[field.name] for field in dataclasses.fields(kind)}


def _of[T](kind: type[T], data: object) -> T:
    if not isinstance(data, kind):
        raise CacheFormError(f"{data!r} is not a {kind.__name__}")
    return data


def _instant_text(value: datetime) -> str:
    """An instant as ISO 8601 text with its offset, and its zone's name in brackets after it when it carries a
    named zone (RFC 9557), so it reads back in that zone."""
    return value.isoformat() + (f"[{value.tzinfo.key}]" if isinstance(value.tzinfo, ZoneInfo) else "")


def _instant(text: str) -> datetime:
    stamp, bracket, zone = text.partition("[")
    value = datetime.fromisoformat(stamp)
    if not bracket:
        return value
    if not zone.endswith("]"):
        raise CacheFormError(f"{text!r} is not an instant")
    return value.astimezone(ZoneInfo(zone[:-1]))


def checked(state: State) -> None:
    """The network's checks over `state`, with no task placed (`engine.critical_path.check_network`)."""
    from cranepm.engine.critical_path import check_network
    check_network(state, _zones(state))


if __name__ == "__main__":  # the detached solve `solve_later` starts: the store's path and the display zone
    solve_day(Path(sys.argv[1]), ZoneInfo(sys.argv[2]))
