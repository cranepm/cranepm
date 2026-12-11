"""The data home's nodes: `nodes.jsonl`, one node per line.

Each line is one JSON object: a project, a group or a task, declaring its kind. Each kind's
fields are the node schema's, `contract/nodes.schema.json`, its one home; the reader checks
every line through the models generated from it (`node_models.py`, `make models`), and a line
that breaks it fails naming its line, its node and its title. The canonical form, which every
writer writes and `cranepm fmt` restores:

- one node per line, sorted by id, and a final newline;
- each node's fields in the schema's order for its kind;
- an optional field that holds its default is left out: false, an empty list or table, a
  dependency's lag of zero;
- JSON with `, ` and `: ` between items, characters as they are, and whole numbers without
  a decimal point (8, not 8.0).

    {"id": "k7qdm3vx", "kind": "project", "title": "A demonstration project", "governance": "workspace:code/demo/GOVERNANCE.md", "category": "research", "places": ["code/demo"]}
    {"id": "rym2k4c0", "kind": "task", "title": "Write the draft", "parent": "k7qdm3vx", "purpose": "...", ...}
"""

import json
from collections.abc import Iterable, Mapping
from datetime import datetime, timezone
from functools import cache
from pathlib import Path
from typing import TYPE_CHECKING, Any

from cranepm import TECHNICAL_NAME
from cranepm.cli.inputs import InputError, short
from cranepm.domain.model import (
    Deadline,
    DeadlineKind,
    Dependency,
    DomainError,
    Group,
    NodeKind,
    Project,
    Status,
    Task,
    Usage,
    check_tree,
)

if TYPE_CHECKING:
    from pydantic import BaseModel

NODES_FILE = "nodes.jsonl"
KINDS = ("project", "group", "task")
DEFAULTS = (False, [], {}, None)
MOVED_POINTER = ("a pointer by a path of the home folder or the disk is lost when the workspace moves; on a machine where it "
                 "is found, `cranepm fmt` records it relative to the workspace")
MOVED_PLACE = ("onboard the folder it lies in now, `" + TECHNICAL_NAME + " onboard <workspace>/{place} --project {id}`, "
               "which records that place and points to its GOVERNANCE.md")
INSTANT_FORM = "%Y-%m-%dT%H:%M:%SZ"


@cache
def models() -> dict[str, type["BaseModel"]]:
    """The node schema's model for each kind. They load Pydantic's schemas, so they are imported on
    first use: a command that never checks a node starts without them."""
    from cranepm.cli import node_models
    return {"project": node_models.Project, "group": node_models.Group, "task": node_models.Task}


def named(raw: Mapping[str, Any]) -> str:
    """How a message names a node: its kind, its id and its title beside it."""
    kind = raw.get("kind") if raw.get("kind") in KINDS else "node"
    title = raw.get("title")
    return f"{kind} {raw.get('id')}" + (f" ({title})" if isinstance(title, str) and title else "")


def line_problems(raw: Any) -> list[str]:
    """Why one parsed line breaks the node schema, one reason each; empty when it holds."""
    if not isinstance(raw, dict):
        return ["a line is one JSON object, a node"]
    kind = raw.get("kind")
    if kind not in KINDS:
        return [f"kind must be project, group or task, got {kind!r}"]
    nulls = [f"{key} is null; leave the field out instead" for key, value in raw.items() if value is None]
    from pydantic import ValidationError
    try:
        models()[kind].model_validate_json(json.dumps(raw), strict=True)
    except ValidationError as error:
        return nulls + [_reason(e, kind) for e in error.errors() if e["input"] is not None or e["type"] == "missing"]
    return nulls


def _reason(error: Mapping[str, Any], kind: str) -> str:
    where = ".".join(str(part) for part in error["loc"])
    if error["type"] == "extra_forbidden":
        if where == "parents" and kind == "project":
            return ("parents is not a field of a project; a project names its one parent in parent, and "
                    "`cranepm fmt` moves a parents holding one id to it")
        return f"{where} is not a field of a {kind}"
    if error["type"] == "missing":
        if where == "governance" and kind == "project":
            return ("it names no governance; write its GOVERNANCE.md in one of its places and point to it "
                    "with `cranepm edit <id> governance=<path>/GOVERNANCE.md`")
        return f"{where} is required for a {kind}"
    return f"{where}: {error['msg']} (got {error.get('input')!r})"


def parse(text: str, where: str) -> list[dict[str, Any]]:
    """The nodes in `text`, the contents of a nodes.jsonl, each checked against the node schema; a
    node's id given twice fails. Every problem in the file is named in one error, a line each,
    so each can be fixed in one pass. Blank lines are skipped."""
    records: list[dict[str, Any]] = []
    found: list[str] = []
    first_line: dict[str, int] = {}
    for number, line in enumerate(text.splitlines(), start=1):
        if not line.strip():
            continue
        try:
            raw = json.loads(line)
        except json.JSONDecodeError as error:
            found.append(f"{where} line {number}: not valid JSON ({error.msg})")
            continue
        problems = line_problems(raw)
        label = f"{where} line {number}: {named(raw) if isinstance(raw, dict) else 'node'}"
        found += [f"{label}: {problem}" for problem in problems]
        if isinstance(raw, dict):
            ident = raw.get("id")
            if isinstance(ident, str) and ident in first_line:
                found.append(f"{label}: its id is also on line {first_line[ident]}; an id names one node")
            elif isinstance(ident, str):
                first_line[ident] = number
            if not problems:
                records.append(raw)
    if found:
        raise InputError("\n".join(found))
    return records


def upgraded(text: str) -> tuple[str, int]:
    """`text`, the contents of a nodes.jsonl, with each project's parents, the list that named a project's
    parent before parent did, moved to parent (`cranepm fmt`): one id becomes parent, and an empty list is
    dropped, as the root carries no parent; and how many projects it moved. Every other line is kept as it is, a
    parents holding two ids among them, for `parse` to name."""
    lines: list[str] = []
    moved = 0
    for line in text.splitlines(keepends=True):
        try:
            raw = json.loads(line)
        except json.JSONDecodeError:
            raw = None
        if (isinstance(raw, dict) and raw.get("kind") == "project" and "parent" not in raw
                and isinstance(raw.get("parents"), list) and len(raw["parents"]) <= 1):
            ids = raw.pop("parents")
            raw.update({"parent": ids[0]} if ids else {})
            line = json.dumps(raw, ensure_ascii=False) + "\n"
            moved += 1
        lines.append(line)
    return "".join(lines), moved


def pointers_moved(text: str, home: Path, workspace: Path | None) -> tuple[str, int]:
    """`text`, the contents of a nodes.jsonl, with each project's governance pointer that names a GOVERNANCE.md
    in the data home `home` or the `workspace` by a path of the home folder or the disk moved to the form relative
    to it (`recorded_pointer`, cranepm/cli/governance.py) (`cranepm fmt`), and how many it moved. Every other line
    is kept as it is."""
    from cranepm.cli.governance import recorded_pointer  # its module imports cranepm.cli.inputs

    lines: list[str] = []
    moved = 0
    for line in text.splitlines(keepends=True):
        try:
            raw = json.loads(line)
        except json.JSONDecodeError:
            raw = None
        if isinstance(raw, dict) and raw.get("kind") == "project" and isinstance(raw.get("governance"), str):
            pointer = recorded_pointer(raw["governance"], home, workspace)
            if pointer != raw["governance"]:
                raw["governance"] = pointer
                line = json.dumps(raw, ensure_ascii=False) + "\n"
                moved += 1
        lines.append(line)
    return "".join(lines), moved


def check_tree_of(records: Iterable[Mapping[str, Any]], where: str) -> None:
    """The tree's rules over the nodes alone, with no file read."""
    records = list(records)
    kinds = {r["id"]: NodeKind(r["kind"]) for r in records}
    links = {r["id"]: r.get("parent") for r in records}
    try:
        check_tree(kinds, links)
    except DomainError as error:
        raise InputError(f"{where}: {error}") from error


def canonical(raw: Mapping[str, Any]) -> dict[str, Any]:
    """One node in its canonical form: the schema's field order, defaults left out, whole numbers whole."""
    order = list(models()[raw["kind"]].model_fields)
    result: dict[str, Any] = {}
    for key in sorted(raw, key=lambda k: order.index(k) if k in order else len(order)):
        value = raw[key]
        if key == "dependencies":
            value = [{k: v for k, v in (("predecessor", d["predecessor"]), ("lag_hours", d.get("lag_hours", 0)))
                      if not (k == "lag_hours" and v == 0)} for d in value]
        elif key == "deadline":
            value = {"at": value["at"], "kind": value["kind"]}
        elif key == "usage":
            value = {k: value[k] for k in sorted(value)}
        if key not in ("id", "kind") and any(value == d and type(value) is type(d) for d in DEFAULTS):
            continue
        result[key] = _whole(value)
    return result


def _whole(value: Any) -> Any:
    if isinstance(value, float) and value.is_integer():
        return int(value)
    if isinstance(value, dict):
        return {k: _whole(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_whole(v) for v in value]
    return value


def line_of(raw: Mapping[str, Any]) -> str:
    """One node as its canonical line, without the newline."""
    return json.dumps(canonical(raw), ensure_ascii=False)


def canonical_text(records: Iterable[Mapping[str, Any]]) -> str:
    """The nodes as the canonical text of nodes.jsonl: a line each, sorted by id."""
    lines = [line_of(r) for r in sorted(records, key=lambda r: str(r["id"]))]
    return "".join(f"{line}\n" for line in lines)


def domain_nodes(records: Iterable[Mapping[str, Any]], where: str, home: Path | None = None,
                 read_governance: bool = True,
                 governance: Mapping[Path, str] | None = None) -> tuple[list[Project], list[Group], list[Task]]:
    """The domain's nodes for checked records. A project's governance is read from the GOVERNANCE.md
    its pointer names (cranepm/cli/governance.py), a relative one in the data home `home`, unless the
    project is not on this machine, which loads without it: its pointer is relative to the workspace, the
    folder it names is absent, and no marker under the workspace names the project, since a marker elsewhere
    is the project's repository moved within the workspace. Every project whose governance cannot be read is
    named in one error, a line each. With `read_governance` false, no project's governance is read, and each
    is built as one not on this machine is, so the rest is checked as the load checks it with no file read
    beyond the records (the data home's commit hook, cranepm/cli/hook.py). `governance` gives the text of each
    GOVERNANCE.md it names by its resolved path, read in place of the file: the text a writer is about to write
    there (cranepm/cli/revise.py)."""
    # their modules import cranepm.cli.inputs, and places this one
    from cranepm.cli.datahome import read_settings
    from cranepm.cli.governance import folder_absent, governance_path, read_governance_file
    from cranepm.cli.places import Marker, find_markers

    found: list[Marker] | None = None

    def markers() -> list[Marker]:
        """Every marker under the workspace, searched once, when a project's folder is first found absent."""
        nonlocal found
        if found is None:
            workspace = read_settings().workspace
            found = find_markers(workspace.expanduser()) if workspace and workspace.expanduser().is_dir() else []
        return found

    projects: list[Project] = []
    groups: list[Group] = []
    tasks: list[Task] = []
    unread: list[str] = []
    broken = False  # whether a node other than a project, whose governance is all it reads, cannot be read
    for raw in records:
        label = named(raw)
        try:
            if raw["kind"] == "project" and not read_governance:
                projects.append(Project(raw["id"], raw["title"], "", raw["category"], raw.get("archived", False),
                                        parent=raw.get("parent"), places=tuple(raw.get("places", [])),
                                        on_this_machine=False))
            elif raw["kind"] == "project":
                path = governance_path(raw["governance"], label, home)
                if not path.is_file() and str(raw["governance"]).startswith(("~", "/")):
                    raise InputError(f"{label}: governance file {short(path)} not found; {MOVED_POINTER}")
                if folder_absent(raw["governance"], path):
                    moved = [m.place for m in markers() if m.project == raw["id"]]
                    if moved:
                        raise InputError(f"{label}: governance file {short(path)} not found, and the marker at "
                                         f"{', '.join(moved)} names it (a new or moved place); "
                                         + MOVED_PLACE.format(place=moved[0], id=raw["id"]))
                    projects.append(Project(raw["id"], raw["title"], "", raw["category"], raw.get("archived", False),
                                            governance_path=str(path), parent=raw.get("parent"),
                                            places=tuple(raw.get("places", [])), on_this_machine=False))
                    continue
                fields = read_governance_file(path, label, (governance or {}).get(path.resolve()))
                try:
                    projects.append(Project(
                        raw["id"], raw["title"], " ".join(s.text for s in fields["purpose"]), raw["category"],
                        raw.get("archived", False), purpose=tuple(fields["purpose"]), intent=tuple(fields["intent"]),
                        objectives=tuple(fields["objectives"]), scope_in=tuple(fields["scope_in"]),
                        scope_open=tuple(fields["scope_open"]), governance_path=str(path),
                        parent=raw.get("parent"), places=tuple(raw.get("places", []))))
                except DomainError as error:  # a statement slug the governance file holds
                    raise InputError(f"{label}: governance file {short(path)}: {error}") from error
            elif raw["kind"] == "group":
                groups.append(Group(raw["id"], raw["parent"], raw["title"], raw.get("purpose"),
                                    raw.get("archived", False)))
            else:
                tasks.append(_task(raw))
        except InputError as error:
            unread.append(str(error))
            broken = broken or raw["kind"] != "project"
        except DomainError as error:
            raise InputError(f"{where}: {label}: {error}") from error
    if unread:
        raise (InputError if broken else GovernanceUnread)("\n".join(unread))
    return projects, groups, tasks


class GovernanceUnread(InputError):
    """The nodes read but for the governance of the projects named, a line each: a GOVERNANCE.md not
    written yet, or a pointer or a place that does not find it. A writer of nodes.jsonl still takes a
    change, so the one that mends it can be written (datahome.checked_nodes)."""


def _task(raw: Mapping[str, Any]) -> Task:
    deadline = raw.get("deadline")
    return Task(
        id=raw["id"], parent=raw["parent"], title=raw["title"], purpose=raw["purpose"],
        acceptance_criteria=raw["acceptance_criteria"], type=raw["type"], status=Status(raw["status"]),
        owner=raw["owner"], hours=float(raw["hours"]),
        usage=tuple(Usage(name, float(amount)) for name, amount in raw.get("usage", {}).items()),
        remaining_hours=None if "remaining_hours" not in raw else float(raw["remaining_hours"]),
        deadline=None if deadline is None else Deadline(_instant(deadline["at"]), DeadlineKind(deadline["kind"])),
        start_no_earlier_than=_optional_instant(raw.get("start_no_earlier_than")),
        dependencies=tuple(Dependency(d["predecessor"], float(d.get("lag_hours", 0)))
                           for d in raw.get("dependencies", [])),
        attended=raw.get("attended", False),
        actual_start=_optional_instant(raw.get("actual_start")),
        actual_finish=_optional_instant(raw.get("actual_finish")),
        serves=tuple(raw.get("serves", [])), archived=raw.get("archived", False),
    )


def _instant(text: str) -> datetime:
    return datetime.strptime(text, INSTANT_FORM).replace(tzinfo=timezone.utc)


def _optional_instant(text: str | None) -> datetime | None:
    return None if text is None else _instant(text)


def instant_text(value: datetime) -> str:
    """An instant as nodes.jsonl holds it: UTC, written with Z."""
    return value.astimezone(timezone.utc).strftime(INSTANT_FORM)


def ids_by_kind(home: Path) -> dict[str, set[str]]:
    """The ids of the data home's nodes.jsonl by their kind, for the commit-msg check (cranepm/cli/commits.py),
    read as JSON only (`unchecked_records`), so the ids stay readable while a stricter load rule fails. A missing
    file fails naming it: that is a real fault, and the check refuses on it."""
    path = home / NODES_FILE
    if not path.exists():
        raise InputError(f"no {short(path)}; the data home's nodes live there")
    ids: dict[str, set[str]] = {kind: set() for kind in KINDS}
    for raw in unchecked_records(home):
        if raw.get("kind") in ids and isinstance(raw.get("id"), str):
            ids[raw["kind"]].add(raw["id"])
    return ids


def unchecked_records(home: Path) -> list[dict[str, Any]]:
    """The nodes of the data home's working tree, each line read as JSON only, never checked against the node
    schema or the tree, for the readers a commit runs (the commit-msg check, and a commit's effect on its task until
    it writes one), so they start without the node schema's models (`models`); none when it has no nodes.jsonl yet.
    A line that is not one JSON object fails naming it."""
    path = home / NODES_FILE
    if not path.exists():
        return []
    records: list[dict[str, Any]] = []
    found: list[str] = []
    for number, line in enumerate(path.read_text().splitlines(), start=1):
        if not line.strip():
            continue
        try:
            raw = json.loads(line)
        except json.JSONDecodeError as error:
            found.append(f"{short(path)} line {number}: not valid JSON ({error.msg})")
            continue
        if isinstance(raw, dict):
            records.append(raw)
        else:
            found.append(f"{short(path)} line {number}: a line is one JSON object, a node")
    if found:
        raise InputError("\n".join(found))
    return records


def read_records(home: Path) -> list[dict[str, Any]]:
    """The checked nodes of the data home's working tree; none when it has no nodes.jsonl yet."""
    path = home / NODES_FILE
    return parse(path.read_text(), short(path)) if path.exists() else []
