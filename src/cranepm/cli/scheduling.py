"""One engine run for the CLI: the data date given or read from the clock, zones built from
their names, scheduled by PyJobShop on CP-SAT; the day's schedule, solved once and reused; and the
network's checks without a solve, for the writers of nodes.jsonl.

The day's schedule (`day_schedule`) is a cache file beside the store, `<store>.schedule`, never
edited by hand and apart from the saved baselines. It holds one solve under a key: the digest of
CranePM's own source, the day in the display zone (or the data date, when one is given), and the
scheduler's input, the state, in its printed form. A command that finds the key unchanged reads
the solve; any other key solves again and replaces the file. The key stands on its own first line,
so a file written by other code is never unpickled. It is a cache of derived values, so it lives
here, not in the store, which holds inputs only. A solve that ends with no schedule within its work
limit is kept under its key too, since the same key solves the same way, and is raised again.

A brief answers at once (`brief_schedule`): on a miss with no data date given, it shows the provisional
schedule of the current state, the solver's starting placement dated with no solve
(`PyJobShopScheduler.provisional`), under the line PROVISIONAL, and starts the day's solve out of the
command's path (`solve_later`): a detached process that writes the cache and holds no stream of the
command, so a session-start hook reading the brief ends with the brief. One solve runs at a time per
store, under a lock beside the cache (`solving`): a command that waits for the day's schedule waits on a
solve already running and then reads it, and so does the solve a brief starts. A brief given a data
date asks for that instant's solve and waits for it, as `find` and `health` do.
"""

import fcntl
import hashlib
import os
import pickle
import subprocess
import sys
import tempfile
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import date, datetime, timedelta, timezone, tzinfo
from pathlib import Path
from zoneinfo import ZoneInfo

import cranepm
from cranepm.domain.model import State
from cranepm.engine.critical_path import check_network
from cranepm.engine.errors import SolverError
from cranepm.engine.schedule import Schedule
from cranepm.store.sqlite import SqliteRepository


PROVISIONAL = ("Schedule figures below are provisional: the plan as it stands has no solve yet today, so they show "
               "the solver's starting placement, not yet optimized. A solve is running now; a brief after it ends "
               "shows the solved figures.")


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


def _key(state: State, data_date: datetime | None, zone: tzinfo) -> bytes:
    """The cache's key: CranePM's source, the day in `zone` or the data date given, and the state."""
    when = data_date.isoformat() if data_date else f"day {today(zone).isoformat()}"
    return hashlib.sha256(f"{_source_digest()}\n{when}\n{state!r}".encode()).hexdigest().encode()


def _outcome(cached: Schedule | SolverError) -> Schedule:
    """The cached schedule, or the cached solve's failure raised again."""
    if isinstance(cached, SolverError):
        raise cached
    return cached


def _source_digest() -> str:
    """A digest of CranePM's own Python source: a change to the code that schedules solves again."""
    package = Path(cranepm.__file__).parent
    digest = hashlib.sha256()
    for path in sorted(package.rglob("*.py")):
        digest.update(path.relative_to(package).as_posix().encode() + b"\0" + path.read_bytes())
    return digest.hexdigest()


def _read(cache: Path, key: bytes) -> Schedule | SolverError | None:
    """The cached schedule or failed solve under `key`, or None: a missing, unreadable or other-keyed file
    is a miss."""
    try:
        with cache.open("rb") as file:
            if file.readline().rstrip(b"\n") != key:
                return None
            loaded = pickle.load(file)
    except Exception:  # any failure to read a cache is a miss, and the solve replaces the file
        return None
    return loaded if isinstance(loaded, (Schedule, SolverError)) else None


def _write(cache: Path, key: bytes, schedule: Schedule | SolverError) -> None:
    """Replace the cache in one step, so two sessions solving at once never leave a torn file."""
    cache.parent.mkdir(parents=True, exist_ok=True)
    handle, temporary = tempfile.mkstemp(dir=cache.parent, prefix=cache.name + ".")
    try:
        with os.fdopen(handle, "wb") as file:
            file.write(key + b"\n")
            pickle.dump(schedule, file)
        os.replace(temporary, cache)
    except BaseException:
        Path(temporary).unlink(missing_ok=True)
        raise


def checked(state: State) -> None:
    """The network's checks over `state`, with no task placed (`engine.critical_path.check_network`)."""
    check_network(state, _zones(state))


if __name__ == "__main__":  # the detached solve `solve_later` starts: the store's path and the display zone
    solve_day(Path(sys.argv[1]), ZoneInfo(sys.argv[2]))
