"""Read the user's inputs into a domain `State`: the resources, availability and registries of
`user.toml` (TOML), and the nodes of `nodes.jsonl` (cranepm/cli/nodes.py gives their form).

Instants are TOML offset date-times in UTC (`2026-11-16T14:00:00Z`); local times are `"HH:MM"`
strings, and a range may end at `"24:00"`, the day's end (`TimeRange.from_text`). Every error names the node,
resource or field.

    [[resources]]
    id = "human"                      # also: name, kind ("renewable" | "budget"), unit, capacity
    attended_share = 0.5              # the human role only: 0.25, 0.5, 0.75 or 1
    found_task_max_hours = 2          # the agents role only: the most hours a found task the lead starts may have
    session_gap_hours = 2             # any resource: a longer gap between a task's records ends a work session
    [resources.availability]
    timezone = "America/New_York"
    holidays = "us-federal"         # or "none"
    weekly = { mon = [["09:00", "17:00"]], tue = [...], ... }   # missing days have no hours
    exceptions = [{ day = 2026-12-24, ranges = [] }]
    fixed_blocks = [{ title = "Dojo", start = 2026-11-18T23:00:00Z, end = 2026-11-19T01:00:00Z,
                      rrule = "FREQ=WEEKLY;BYDAY=WE" }]

    [[categories]]                  # the category registry
    name = "research"               # also: one_at_a_time (default false), weekly_target_hours

    [[task_types]]                  # the task-type registry
    name = "code"

    [health]                        # cranepm health's settings
    at_risk_float_hours = 8         # an open task with less total float, in working hours, is at risk

    [estimator]                     # cranepm estimate's settings
    half_life_days = 28             # a done task's weight in the estimator's ratios halves every this many days

Every node's id is eight characters of Crockford's base32 alphabet (`id_problem`); the node
schema holds the form for the nodes, and `id_problem` for an id given on the command line.
"""

import re
from collections.abc import Callable, Mapping
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any

from cranepm.domain.model import (
    AT_RISK_FLOAT_HOURS,
    Availability,
    AvailabilityException,
    Category,
    DomainError,
    FixedBlock,
    Resource,
    ResourceKind,
    State,
    TaskType,
    TimeRange,
)
from cranepm.engine.estimator import HALF_LIFE_DAYS as DEFAULT_HALF_LIFE_DAYS
from cranepm.export.terms import AGENTS_ROLE, HUMAN_ROLE

WEEKDAYS = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")
FOUND_TASK_MAX_HOURS = "found_task_max_hours"  # the agents role's cap on a found task the lead starts on its own
SESSION_GAP_HOURS = "session_gap_hours"  # a resource's gap threshold, which splits its tasks' records into sessions
DEFAULT_SESSION_GAP_HOURS = 2.0  # the gap threshold of a resource that sets none
RESOURCE_KEYS = {"id", "name", "kind", "unit", "capacity", "availability", "attended_share", FOUND_TASK_MAX_HOURS,
                 SESSION_GAP_HOURS}
AVAILABILITY_KEYS = {"timezone", "holidays", "weekly", "exceptions", "fixed_blocks"}
CATEGORY_KEYS = {"name", "one_at_a_time", "weekly_target_hours"}
HEALTH_KEYS = {"at_risk_float_hours"}
HALF_LIFE_DAYS = "half_life_days"  # the estimator's half-life, in days
ESTIMATOR_KEYS = {HALF_LIFE_DAYS}


class InputError(ValueError):
    """The input file breaks its format or a domain rule; the message names where."""


def short(path: Path | str) -> str:
    """`path` as a message shows it to a person: under the home folder, from ~. The one form every message
    that names a path uses; a path written to a file or passed to git keeps its full form."""
    path, home = Path(path).expanduser().resolve(), Path.home().resolve()
    return f"~/{path.relative_to(home).as_posix()}" if path.is_relative_to(home) and path != home else str(path)


CODE_ALPHABET = "0123456789abcdefghjkmnpqrstvwxyz"  # Crockford's base32, lowercase: no i, l, o, u
ID_LENGTH = 8
NODE_ID = re.compile(f"^[{CODE_ALPHABET}]{{{ID_LENGTH}}}$")


def id_problem(ident: str) -> str | None:
    """Why `ident` is not a node id, or None when it is one."""
    if NODE_ID.match(ident):
        return None
    return (f"{ident!r} is not a node id: an id is {ID_LENGTH} characters of {CODE_ALPHABET} "
            "(e.g. k7qdm3vx); draw one with `cranepm new-id`")


def _attended_share(raw: Mapping[str, Any], rid: str) -> float:
    """The human role's attended share, 0.5 when absent; only the human role carries one."""
    if "attended_share" not in raw:
        return 0.5
    if rid != HUMAN_ROLE:
        raise InputError(f"resource {rid}: attended_share is a setting of the human role ({HUMAN_ROLE!r}) only")
    value = raw["attended_share"]
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise InputError(f"resource {rid}: attended_share must be a number, got {value!r}")
    return float(value)


def _found_task_max_hours(raw: Mapping[str, Any], rid: str) -> float | None:
    """The agents role's found-task cap in hours, None when absent; only the agents role carries one. The
    scheduler reads none of it: `cranepm check-found` does (cranepm/cli/found.py)."""
    if FOUND_TASK_MAX_HOURS not in raw:
        return None
    if rid != AGENTS_ROLE:
        raise InputError(f"resource {rid}: {FOUND_TASK_MAX_HOURS} is a setting of the agents role ({AGENTS_ROLE!r}) only")
    value = raw[FOUND_TASK_MAX_HOURS]
    if isinstance(value, bool) or not isinstance(value, (int, float)) or value < 0:
        raise InputError(f"resource {rid}: {FOUND_TASK_MAX_HOURS} must be a number of hours, 0 or more, got {value!r}")
    return float(value)


def _session_gap_hours(raw: Mapping[str, Any], rid: str) -> float:
    """A resource's gap threshold in hours, DEFAULT_SESSION_GAP_HOURS when absent. The scheduler reads none of it:
    a task's time on task does (cranepm/engine/time_on_task.py)."""
    if SESSION_GAP_HOURS not in raw:
        return DEFAULT_SESSION_GAP_HOURS
    value = raw[SESSION_GAP_HOURS]
    if isinstance(value, bool) or not isinstance(value, (int, float)) or value <= 0:
        raise InputError(f"resource {rid}: {SESSION_GAP_HOURS} must be a number of hours above 0, got {value!r}")
    return float(value)


def session_gap_hours(data: Mapping[str, Any], resource: str) -> float:
    """The gap threshold of `resource` in the parsed `user.toml` `data`, in hours: a longer gap between two records
    of a task it owns ends a work session. DEFAULT_SESSION_GAP_HOURS for a resource that sets none."""
    for raw in _list(data, "resources"):
        if isinstance(raw, Mapping) and raw.get("id") == resource:
            return _session_gap_hours(raw, resource)
    return DEFAULT_SESSION_GAP_HOURS


def half_life_days(data: Mapping[str, Any]) -> float:
    """The estimator's half-life in the parsed `user.toml` `data`, in days, the engine's default when unset: a done
    task's weight in its ratios halves every this many days (cranepm/engine/estimator.py). The scheduler reads none
    of it."""
    raw = data.get("estimator", {})
    _only(raw, ESTIMATOR_KEYS, "estimator")
    value = raw.get(HALF_LIFE_DAYS, DEFAULT_HALF_LIFE_DAYS)
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not value > 0:
        raise InputError(f"estimator: {HALF_LIFE_DAYS} must be a number of days above 0, got {value!r}")
    return float(value)


def found_task_max_hours(data: Mapping[str, Any]) -> float | None:
    """The most hours a task a worker found may have for the lead to start it without the maintainer: the
    agents role's `found_task_max_hours` in the parsed `user.toml` `data`; None when unset, so no found task
    is within it."""
    for raw in _list(data, "resources"):
        if isinstance(raw, Mapping) and raw.get("id") == AGENTS_ROLE:
            return _found_task_max_hours(raw, AGENTS_ROLE)
    return None


def agents_capacity(data: Mapping[str, Any]) -> int | None:
    """The most workers a run keeps running at once: the agents role's `capacity` in the parsed `user.toml` `data`;
    None when no agents resource is there. The guard reads it (cranepm/cli/guard.py `record_launch`)."""
    for raw in _list(data, "resources"):
        if isinstance(raw, Mapping) and raw.get("id") == AGENTS_ROLE:
            return _integer(raw, "capacity", f"resource {AGENTS_ROLE}")
    return None


def state_from_mapping(data: Mapping[str, Any], where: str = "nodes", home: Path | None = None,
                       read_governance: bool = True, governance: Mapping[Path, str] | None = None) -> State:
    """Build a `State` from parsed inputs: the registries and resources as `user.toml` holds them,
    and `nodes`, the nodes as `nodes.jsonl` holds them, one mapping each (cranepm/cli/nodes.py); a
    relative governance pointer names a file in the data home `home`, no governance is read when
    `read_governance` is false, and `governance` gives the text of the GOVERNANCE.md files it names by
    their path (`domain_nodes`)."""
    from cranepm.cli.nodes import check_tree_of, domain_nodes, line_problems, named  # its module imports this one

    _only(data, {"categories", "task_types", "resources", "health", "estimator", "nodes"}, "input file")
    health = data.get("health", {})
    _only(health, HEALTH_KEYS, "health")
    at_risk = _number(health, "at_risk_float_hours", "health", AT_RISK_FLOAT_HOURS)
    half_life_days(data)
    categories = [_category(raw) for raw in _list(data, "categories")]
    task_types = []
    for raw in _list(data, "task_types"):
        name = _text(raw, "name", "task type")
        _only(raw, {"name"}, f"task type {name}")
        task_types.append(_build(f"task type {name}", lambda: TaskType(name)))
    resources, availabilities = [], []
    for raw in _list(data, "resources"):
        rid = _text(raw, "id", "resource")
        where_resource = f"resource {rid}"
        _only(raw, RESOURCE_KEYS, where_resource)
        _found_task_max_hours(raw, rid)
        _session_gap_hours(raw, rid)
        resources.append(_build(where_resource, lambda: Resource(
            rid, _text(raw, "name", where_resource), ResourceKind(_text(raw, "kind", where_resource)),
            _text(raw, "unit", where_resource), _integer(raw, "capacity", where_resource),
            _attended_share(raw, rid))))
        if "availability" in raw:
            availabilities.append(_availability(rid, raw["availability"]))
    records = _list(data, "nodes")
    broken = [f"{where}: {named(r) if isinstance(r, Mapping) else 'node'}: {problem}"
              for r in records for problem in line_problems(r)]
    if broken:
        raise InputError("\n".join(broken))
    check_tree_of(records, where)
    projects, groups, tasks = domain_nodes(records, where, home, read_governance, governance)
    return _build(where, lambda: State(projects=tuple(projects), tasks=tuple(tasks), groups=tuple(groups),
                                       resources=tuple(resources), availabilities=tuple(availabilities),
                                       categories=tuple(categories), task_types=tuple(task_types),
                                       at_risk_float_hours=at_risk))


def _category(raw: Any) -> Category:
    name = _text(raw, "name", "category")
    where = f"category {name}"
    _only(raw, CATEGORY_KEYS, where)
    return _build(where, lambda: Category(name, _flag(raw, "one_at_a_time", where),
                                          _optional_number(raw, "weekly_target_hours", where)))


def _availability(rid: str, raw: Any) -> Availability:
    where = f"resource {rid} availability"
    if not isinstance(raw, Mapping):
        raise InputError(f"{where}: must be a table")
    _only(raw, AVAILABILITY_KEYS, where)
    weekly_raw = raw.get("weekly", {})
    if not isinstance(weekly_raw, Mapping):
        raise InputError(f"{where}: weekly must be a table of weekdays")
    _only(weekly_raw, set(WEEKDAYS), f"{where} weekly")
    weekly = tuple(_ranges(weekly_raw.get(day, []), f"{where} weekly {day}") for day in WEEKDAYS)
    holidays_raw = raw.get("holidays", "us-federal")
    holidays = None if holidays_raw == "none" else str(holidays_raw)
    exceptions = []
    for i, e in enumerate(_list(raw, "exceptions")):
        e_where = f"{where} exception {i + 1}"
        _only(e, {"day", "ranges"}, e_where)
        day = e.get("day")
        if not isinstance(day, date) or isinstance(day, datetime):
            raise InputError(f"{e_where}: day must be a TOML date such as 2026-12-24")
        exceptions.append(AvailabilityException(day, _ranges(e.get("ranges", []), e_where)))
    blocks = []
    for b in _list(raw, "fixed_blocks"):
        title = _text(b, "title", f"{where} fixed block")
        b_where = f"{where} fixed block {title!r}"
        _only(b, {"title", "start", "end", "rrule"}, b_where)
        rrule = b.get("rrule")
        if rrule is not None and not isinstance(rrule, str):
            raise InputError(f"{b_where}: rrule must be text")
        blocks.append(_build(b_where, lambda: FixedBlock(title, _required_instant(b, "start", b_where),
                                                         _required_instant(b, "end", b_where), rrule)))
    return _build(where, lambda: Availability(
        resource_id=rid, timezone=_text(raw, "timezone", where), weekly=weekly, holidays=holidays,
        exceptions=tuple(exceptions), fixed_blocks=tuple(blocks)))


def _build[T](where: str, make: Callable[[], T]) -> T:
    try:
        return make()
    except InputError:
        raise
    except ValueError as error:  # DomainError and enum lookups
        raise InputError(f"{where}: {error}") from error


def _only(raw: Any, allowed: set[str], where: str) -> None:
    if not isinstance(raw, Mapping):
        raise InputError(f"{where}: must be a table")
    unknown = sorted(set(raw) - allowed)
    if unknown:
        raise InputError(f"{where}: unknown field(s) {', '.join(unknown)}")


def _list(raw: Mapping[str, Any], key: str) -> list[Any]:
    value = raw.get(key, [])
    if not isinstance(value, list):
        raise InputError(f"{key} must be a list")
    return value


def _text(raw: Mapping[str, Any], key: str, where: str) -> str:
    value = raw.get(key)
    if not isinstance(value, str) or not value:
        raise InputError(f"{where}: {key} is required and must be text")
    return value


def _integer(raw: Mapping[str, Any], key: str, where: str) -> int:
    value = raw.get(key)
    if not isinstance(value, int) or isinstance(value, bool):
        raise InputError(f"{where}: {key} is required and must be a whole number")
    return value


def _number(raw: Mapping[str, Any], key: str, where: str, default: float | None = None) -> float:
    value = raw.get(key, default)
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        raise InputError(f"{where}: {key} must be a number")
    return float(value)


def _optional_number(raw: Mapping[str, Any], key: str, where: str) -> float | None:
    return None if key not in raw else _number(raw, key, where)


def _flag(raw: Mapping[str, Any], key: str, where: str) -> bool:
    value = raw.get(key, False)
    if not isinstance(value, bool):
        raise InputError(f"{where}: {key} must be true or false")
    return value


def _required_instant(raw: Mapping[str, Any], key: str, where: str) -> datetime:
    value = raw.get(key)
    if not isinstance(value, datetime):
        raise InputError(f"{where}: {key} is required and must be a date-time such as 2026-11-16T14:00:00Z")
    if value.tzinfo is None or value.utcoffset() is None or value.utcoffset().total_seconds() != 0:  # type: ignore[union-attr]
        raise InputError(f"{where}: {key} must be in UTC, written with Z, got {value.isoformat()}")
    return value.astimezone(timezone.utc)


def _optional_instant(raw: Mapping[str, Any], key: str, where: str) -> datetime | None:
    return None if key not in raw else _required_instant(raw, key, where)


def _ranges(raw: Any, where: str) -> tuple[TimeRange, ...]:
    if not isinstance(raw, list):
        raise InputError(f"{where}: must be a list of [start, end] pairs")
    ranges = []
    for pair in raw:
        if not (isinstance(pair, list) and len(pair) == 2 and all(isinstance(p, str) for p in pair)):
            raise InputError(f"{where}: each range is a pair such as [\"09:00\", \"17:00\"]")
        try:
            ranges.append(TimeRange.from_text(pair[0], pair[1]))
        except (ValueError, DomainError) as error:
            raise InputError(f"{where}: {error}") from error
    return tuple(ranges)
