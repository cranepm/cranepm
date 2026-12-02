"""Saved baselines in the data home, and the late and slipped report.

A baseline lives in the data home's `baselines/` folder, one JSON file each, named by its id
(`k7qdm3vx.json`), beside the inputs it was scheduled from, and committed on its own. The id is of the
one form nodes carry (`new_id`), drawn apart from every node's and every saved baseline's, and the
file's name is its one home. The file holds the name the user gives it, which may repeat, when it was
saved, the data date, the data home's commit (and whether the inputs differed from it), and each
task's start and finish:

    {"name": "plan-before-nsf", "savedAt": "2026-11-25T15:00:00Z",
     "dataDate": "2026-11-25T15:00:00Z", "dataHomeCommit": "3f2a…", "inputsChangedSinceCommit": false,
     "tasks": {"k7qdm3vx": {"start": "…", "finish": "…"}, …}}

The data home is the baselines' one home, as it is the nodes': `cranepm baseline save` writes the file
there and commits it alone, `cranepm load` reads the folder into the store with the other inputs (`saved`), and every other
command reads the baselines from the store. Late and slipped compare against one baseline: the one
given by its id, or by its name, meaning the most recent with that name, or else the most recently
saved. An id is looked up before a name, so a name of the id's form still finds by id first.
"""

import json
import subprocess
from collections.abc import Sequence
from datetime import datetime
from pathlib import Path
from typing import Any

from cranepm.cli.inputs import InputError, id_problem, short
from cranepm.cli.reads import listed, read_text
from cranepm.domain.model import Baseline, BaselineDates, DomainError, State
from cranepm.engine.schedule import Schedule
from cranepm.export.terms import instant

FOLDER = "baselines"


def _parse(text: str | None) -> datetime | None:
    return None if text is None else datetime.fromisoformat(text.replace("Z", "+00:00"))


def _required(text: str) -> datetime:
    parsed = _parse(text)
    assert parsed is not None
    return parsed


def commit_of(home: Path) -> tuple[str | None, bool]:
    """The data home's commit and whether its inputs differ from it; (None, False) outside git."""
    if not (home / ".git").exists():
        return None, False
    head = subprocess.run(["git", "-C", str(home), "rev-parse", "HEAD"], capture_output=True, text=True)
    if head.returncode != 0:
        return None, False
    changed = subprocess.run(["git", "-C", str(home), "status", "--porcelain", "--", "user.toml", "nodes.jsonl"],
                             capture_output=True, text=True)
    return head.stdout.strip(), bool(changed.stdout.strip())


def to_json(baseline: Baseline) -> str:
    return json.dumps({
        "name": baseline.name, "savedAt": instant(baseline.saved_at), "dataDate": instant(baseline.data_date),
        "dataHomeCommit": baseline.data_home_commit,
        "inputsChangedSinceCommit": baseline.inputs_changed_since_commit,
        "tasks": {i: {"start": instant(d.start), "finish": instant(d.finish)} for i, d in sorted(baseline.tasks.items())},
    }, indent=2, ensure_ascii=False) + "\n"


def from_json(text: str, ident: str, where: str) -> Baseline:
    """The baseline in `text`, whose id, `ident`, is its file's name."""
    problem = id_problem(ident)
    if problem:
        raise InputError(f"{where}: a baseline's file is named by its id; {problem}")
    try:
        raw: dict[str, Any] = json.loads(text)
        return Baseline(id=ident, name=raw["name"], saved_at=_required(raw["savedAt"]), data_date=_required(raw["dataDate"]),
                        data_home_commit=raw["dataHomeCommit"],
                        inputs_changed_since_commit=bool(raw["inputsChangedSinceCommit"]),
                        tasks={i: BaselineDates(_parse(d["start"]), _parse(d["finish"])) for i, d in raw["tasks"].items()})
    except (ValueError, KeyError, TypeError, DomainError) as error:
        raise InputError(f"{where}: not a baseline ({error})") from error


def ids(home: Path) -> set[str]:
    """The ids of the baselines saved in the data home, read from their files' names: ids a fresh one must differ from."""
    folder = home / FOLDER
    return {p.stem for p in folder.glob("*.json")} if folder.is_dir() else set()


def saved(home: Path) -> list[Baseline]:
    """Every baseline in the data home's folder, oldest first, then by id: what `cranepm load` stores."""
    folder = home / FOLDER
    found = [from_json(read_text(p), p.stem, short(p)) for p in listed(folder, "*.json")]
    return sorted(found, key=lambda b: (b.saved_at, b.id))


def file_of(home: Path, baseline: Baseline) -> tuple[Path, str]:
    """The file `baseline` is saved as in the data home, `<id>.json`, and its text; a name may repeat, a file
    already there is refused. `cranepm baseline save` commits it, alone (`commit_file`, cranepm/cli/datahome.py)."""
    path = home / FOLDER / f"{baseline.id}.json"
    if path.exists():
        raise InputError(f"{short(path)} already exists")
    return path, to_json(baseline)


def chosen(baselines: Sequence[Baseline], key: str | None, store: str) -> Baseline:
    """The baseline whose id is `key`, or else the most recent named `key`, or with no key the most recently
    saved; `baselines` are oldest first, as stored."""
    if not baselines:
        raise InputError(f"no baseline is in {store}; save one with `cranepm baseline save <name>`, then `cranepm load`")
    if key is None:
        return baselines[-1]
    for b in baselines:
        if b.id == key:
            return b
    for b in reversed(baselines):
        if b.name == key:
            return b
    raise InputError(f"no baseline has the id or the name {key!r}; saved: "
                     + ", ".join(f"{b.id} {b.name!r}" for b in baselines))


def listing(baselines: Sequence[Baseline]) -> str:
    """One line per saved baseline, oldest first: its id, when saved, its data date, its commit and its name."""
    lines = []
    for b in baselines:
        commit = (b.data_home_commit or "no commit")[:12] + (" (inputs changed)" if b.inputs_changed_since_commit else "")
        lines.append(f"{b.id}  {instant(b.saved_at)}  data date {instant(b.data_date)}  {commit}  {b.name}")
    return "".join(f"{line}\n" for line in lines)


def report(state: State, schedule: Schedule, baseline: Baseline) -> str:
    """The late and the slipped tasks against `baseline`, each with its title."""
    titles = {t.id: t.title for t in state.tasks}
    deadlines = {t.id: t.deadline for t in state.tasks}
    late = [i for i, t in schedule.tasks.items() if i in titles and t.late]
    slipped = [i for i, t in schedule.tasks.items() if i in titles and t.slipped]
    out = [f"against baseline {baseline.name!r} ({baseline.id}), saved {instant(baseline.saved_at)}"
           f" (data home {(baseline.data_home_commit or 'outside git')[:12]})\n", "\nLATE\n"]
    for i in late:
        d = deadlines[i]
        assert d is not None
        out.append(f"- {i}  {titles[i]}  {d.kind.value} deadline {instant(d.at)}\n")
    out.append("\nSLIPPED\n")
    for i in slipped:
        t = schedule.tasks[i]
        assert t.finish is not None and t.baseline_finish is not None
        hours = (t.finish - t.baseline_finish).total_seconds() / 3600
        out.append(f"- {i}  {titles[i]}  finish {instant(t.baseline_finish)} -> {instant(t.finish)}  (+{hours:g} h)\n")
    return "".join(out)
