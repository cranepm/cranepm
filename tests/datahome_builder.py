"""Build a data home (user.toml and nodes.jsonl) for tests, from the contract fixture's: the one scratch data home
builder.

`write_data_home` copies the fixture's data home, whose projects point to the fixture's
GOVERNANCE.md files in this run's scratch folder (scratch_governance.py), and `committed_data_home` makes the copy
a git repository holding it, as a user's data home is. The other helpers read and change its nodes as records,
the mappings nodes.jsonl holds a line each, and write them back in the canonical form (cranepm/cli/nodes.py).
`task_record`, `project_record` and `group_record` build a node's record, the one way a test writes one, for a
data home or for the inputs a test reads directly (cranepm/cli/inputs.py's `state_from_mapping`): each holds its
kind's fields in nodes.jsonl's order, with plain values the test's keywords change or add to, and a field given
as None left out.
conftest's `settings_naming` names a data home in the test's settings.

FIXTURE_FILE is the contract fixture, contract/fixtures/minimal.json, the file the fixture's data home exports at its
data date (`make fixture`), and FIXTURE_DATA its parsed text, which tests read and never change: a test that
changes it changes a deep copy.
"""

import json
import shutil
from collections.abc import Iterable
from pathlib import Path
from typing import Any

from cranepm.cli.nodes import NODES_FILE, canonical_text
from scratch_git import commit_all
from scratch_governance import fixture_home, scratch_governance
from session_machine import REPO_ROOT

FIXTURE_HOME = fixture_home()
FIXTURE_FILE = REPO_ROOT / "contract" / "fixtures" / "minimal.json"
FIXTURE_DATA = json.loads(FIXTURE_FILE.read_text())


def write_data_home(home: Path, source: Path = FIXTURE_HOME) -> Path:
    """Copy the data home at `source` (the fixture's by default) into `home` and return `home`."""
    home.mkdir(parents=True, exist_ok=True)
    for name in ("user.toml", NODES_FILE):
        shutil.copyfile(source / name, home / name)
    return home


def committed_data_home(home: Path, source: Path = FIXTURE_HOME) -> Path:
    """`write_data_home`, then the data home made a git repository holding it, as a user's is; returns `home`."""
    write_data_home(home, source)
    commit_all(home, "fixture as a data home")
    return home


def records(home: Path) -> list[dict[str, Any]]:
    """The data home's nodes, a record each, in file order."""
    return [json.loads(line) for line in (home / NODES_FILE).read_text().splitlines() if line.strip()]


def node(home: Path, ident: str) -> dict[str, Any]:
    """The data home's node `ident`, as a record."""
    return next(record for record in records(home) if record["id"] == ident)


def _given(record: dict[str, Any]) -> dict[str, Any]:
    return {key: value for key, value in record.items() if value is not None}


def task_record(ident: str, parent: str, serves: str | None = None, **fields: Any) -> dict[str, Any]:
    """A task's record, under `parent`, serving `serves` when given, with `fields` set."""
    return _given({"id": ident, "kind": "task", "title": f"Work {ident}", "parent": parent, "purpose": "P",
                   "acceptance_criteria": "C", "type": "code", "owner": "human", "hours": 2, "status": "not_started",
                   **fields, **({} if serves is None else {"serves": [serves]})})


def project_record(ident: str, title: str, parent: str | None = None, **fields: Any) -> dict[str, Any]:
    """A project's record, titled `title`, in the category research, under `parent` when given, with `fields` set;
    its governance, unless `fields` give it, a GOVERNANCE.md of its own in this run's scratch folder whose purpose
    is "Why `title`."."""
    governance = fields.pop("governance") if "governance" in fields else scratch_governance(
        ident[:2], [("why", f"Why {title}.")])
    return _given({"id": ident, "kind": "project", "title": title, "governance": governance, "category": "research",
                   "parent": parent, **fields})


def group_record(ident: str, title: str, parent: str, **fields: Any) -> dict[str, Any]:
    """A group's record, titled `title`, under `parent`, with `fields` set."""
    return _given({"id": ident, "kind": "group", "title": title, "parent": parent, **fields})


def write_records(home: Path, nodes: Iterable[dict[str, Any]]) -> None:
    """Write `nodes` as the data home's nodes.jsonl, in its canonical form."""
    (home / NODES_FILE).write_text(canonical_text(list(nodes)))


def update_node(home: Path, ident: str, **fields: Any) -> None:
    """Set `fields` on the node `ident`; a field given as None is removed."""
    changed = []
    for record in records(home):
        if record["id"] == ident:
            record = {**record, **fields}
            record = {k: v for k, v in record.items() if v is not None}
        changed.append(record)
    write_records(home, changed)


def nearest_projects(nodes: Iterable[dict[str, Any]]) -> dict[str, str]:
    """Each group's and task's nearest project: the first project up its parent links."""
    by_id = {r["id"]: r for r in nodes}
    nearest = {}
    for ident, record in by_id.items():
        if record["kind"] == "project":
            continue
        current = record["parent"]
        while by_id[current]["kind"] != "project":
            current = by_id[current]["parent"]
        nearest[ident] = current
    return nearest


def point_governance(home: Path, pid: str, governance: Path) -> None:
    """Point project `pid`'s governance to `governance`."""
    update_node(home, pid, governance=str(governance))


def extend_governance(home: Path, pid: str, folder: Path, intent: Iterable[tuple[str, str]] = (),
                      objectives: Iterable[tuple[str, str, str]] = ()) -> Path:
    """Write `folder`/GOVERNANCE.md: the project's current governance with these intent and
    objective statements added at the end of their sections, and point the project to it.
    Returns the new file's path."""
    current = next(r for r in records(home) if r["id"] == pid)["governance"]
    lines = Path(current).read_text().rstrip("\n").split("\n")
    for heading, added in (("## Intent", [f"- {s}. {t}" for s, t in intent]),
                           ("## Objectives", [f"- {s}. {t}" + (f" Check: {c}" if c else "") for s, t, c in objectives])):
        if not added:
            continue
        if heading not in lines:
            lines += ["", heading]
        end = lines.index(heading) + 1
        while end < len(lines) and not lines[end].startswith("## "):
            end += 1
        while lines[end - 1] == "":
            end -= 1
        lines[end:end] = added
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / "GOVERNANCE.md"
    path.write_text("\n".join(lines) + "\n")
    point_governance(home, pid, path)
    return path


def serve(home: Path, pid: str, objectives: Iterable[str]) -> None:
    """Make every open task whose nearest project is `pid` serve `objectives`, in place of what it
    served; a task is open when not started or in progress."""
    nodes = records(home)
    nearest = nearest_projects(nodes)
    wanted = list(objectives)
    write_records(home, [{**r, "serves": wanted} if r["kind"] == "task" and nearest[r["id"]] == pid
                         and r["status"] in ("not_started", "in_progress") else r
                         for r in nodes])
