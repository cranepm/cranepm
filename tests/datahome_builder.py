"""Build a data home (user.toml and nodes.jsonl) for tests, from the contract fixture's.

`write_data_home` copies the fixture's data home, whose projects point to the fixture's
GOVERNANCE.md files in this run's scratch folder (scratch_governance.py). The other helpers
read and change its nodes as records, the mappings nodes.jsonl holds a line each, and write
them back in the canonical form (cranepm/cli/nodes.py).
"""

import json
import shutil
import subprocess
from collections.abc import Iterable
from pathlib import Path
from typing import Any

from cranepm.cli.nodes import NODES_FILE, canonical_text
from scratch_governance import fixture_home

FIXTURE_HOME = fixture_home()


def write_data_home(home: Path, source: Path = FIXTURE_HOME) -> Path:
    """Copy the data home at `source` (the fixture's by default) into `home` and return `home`."""
    home.mkdir(parents=True, exist_ok=True)
    for name in ("user.toml", NODES_FILE):
        shutil.copyfile(source / name, home / name)
    return home


def records(home: Path) -> list[dict[str, Any]]:
    """The data home's nodes, a record each, in file order."""
    return [json.loads(line) for line in (home / NODES_FILE).read_text().splitlines() if line.strip()]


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


def git(home: Path, *args: str) -> str:
    result = subprocess.run(["git", "-C", str(home), *args], capture_output=True, text=True, check=True)
    return result.stdout


def commit_all(home: Path, message: str) -> str:
    """Commit everything in the data home and return the commit hash."""
    if not (home / ".git").exists():
        git(home, "init", "-q", "-b", "main")
        git(home, "config", "user.email", "test@example.invalid")
        git(home, "config", "user.name", "test")
    git(home, "add", "-A")
    git(home, "commit", "-q", "-m", message)
    return git(home, "rev-parse", "HEAD").strip()
