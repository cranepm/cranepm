"""`cranepm brief` and `cranepm health` leave archived work out, as the views do: every node in
`State.archived`, a node that carries the archived flag and every node beneath one, unless asked with
`--archived`, each saying in one line how many archived items it left out. A brief of an archived node
itself still answers, whole. The plant is an archived project holding a live sub-project, with its
group and tasks, and an archived group under the paper, each task with a deadline already passed, and
a live task waiting on one of them.
"""

import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

from cranepm.cli.brief import ARCHIVED_FLAG, ARCHIVED_HINT
from datahome_builder import commit_all, records, write_data_home, write_records
from scratch_governance import PAPER, ROOT as FIXTURE_ROOT, scratch_governance

ROOT = Path(__file__).resolve().parents[2]
DATA_DATE = "2026-11-16T14:00:00Z"
OLD_LINE, LIVE_UNDER, ITS_GROUP, OLD_GROUP = "9a000000", "9b000000", "9c000000", "9g000000"
IN_GROUP, UNDER_LINE, UNDER_OLD_GROUP, WAITING = "9c000001", "9b000001", "9g000001", "9e000001"
ARCHIVED_TASKS = (IN_GROUP, UNDER_LINE, UNDER_OLD_GROUP)
LATE = {"at": "2026-11-16T10:00:00Z", "kind": "hard"}


def hint(count: int) -> str:
    return ARCHIVED_HINT.format(count=f"{count} archived item" + ("" if count == 1 else "s"))


def project(ident: str, title: str, parent: str, archived: bool = False) -> dict[str, Any]:
    return {"id": ident, "kind": "project", "title": title, "category": "research", "parent": parent,
            "governance": scratch_governance(ident[:2], [("why", f"Why {title}.")]),
            **({"archived": True} if archived else {})}


def task(ident: str, parent: str, serves: str, **fields: Any) -> dict[str, Any]:
    return {"id": ident, "kind": "task", "title": f"Work {ident}", "parent": parent, "purpose": "P",
            "acceptance_criteria": "C", "type": "code", "owner": "human", "hours": 2, "status": "not_started",
            "serves": [serves], **fields}


def cli(*args: str | Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run([sys.executable, "-m", "cranepm.cli.main", *map(str, args)], capture_output=True,
                          text=True, cwd=ROOT)


def planted(tmp_path: Path, archived: bool = True) -> Path:
    """The fixture's data home with the plant loaded into a store; `archived` False is the plant's control,
    the same nodes with no archived flag."""
    home = write_data_home(tmp_path / "data")
    write_records(home, [*records(home),
                         project(OLD_LINE, "Old line", FIXTURE_ROOT, archived),
                         project(LIVE_UNDER, "Live under the old line", OLD_LINE),
                         {"id": ITS_GROUP, "kind": "group", "title": "Its group", "parent": LIVE_UNDER},
                         task(IN_GROUP, ITS_GROUP, "it-holds"),
                         task(UNDER_LINE, LIVE_UNDER, "it-holds", deadline=LATE),
                         {"id": OLD_GROUP, "kind": "group", "title": "Old group", "parent": PAPER,
                          **({"archived": True} if archived else {})},
                         task(UNDER_OLD_GROUP, OLD_GROUP, "contract-carries", deadline=LATE),
                         task(WAITING, PAPER, "contract-carries", dependencies=[{"predecessor": UNDER_LINE}])])
    commit_all(home, "the plant")
    db = tmp_path / "store.db"
    loaded = cli("load", "--data-home", home, "--db", db)
    assert loaded.returncode == 0, loaded.stderr
    return db


def report(db: Path, *args: str) -> str:
    result = cli(*args, "--db", db, "--data-date", DATA_DATE)
    assert result.returncode == 0, result.stderr
    return result.stdout


@pytest.fixture(scope="module")
def store(tmp_path_factory: pytest.TempPathFactory) -> Path:
    return planted(tmp_path_factory.mktemp("archived"))


@pytest.mark.parametrize("args, hidden, count", [
    (("brief", FIXTURE_ROOT), ARCHIVED_TASKS, 3),
    (("brief", PAPER), (OLD_GROUP, UNDER_OLD_GROUP), 1),
    (("brief", WAITING), (UNDER_LINE,), 1),
    (("health",), ARCHIVED_TASKS, 3),  # two of them under LATE, WILL MISS and AT RISK, each counted once
])
def test_archived_work_is_left_out_and_counted_and_the_flag_shows_it(store: Path, args: tuple[str, ...],
                                                                     hidden: tuple[str, ...], count: int) -> None:
    text = report(store, *args)
    assert [i for i in hidden if i in text] == []
    assert text.endswith(f"\n\n{hint(count)}\n")
    shown = report(store, *args, ARCHIVED_FLAG)
    assert [i for i in hidden if i not in shown] == []
    assert hint(count) not in shown


@pytest.mark.parametrize("ident, shows", [(UNDER_LINE, WAITING), (OLD_LINE, IN_GROUP), (OLD_GROUP, UNDER_OLD_GROUP)])
def test_a_brief_of_an_archived_node_answers_whole(store: Path, ident: str, shows: str) -> None:
    text = report(store, "brief", ident)
    assert shows in text and "archived item" not in text


def test_plant_nothing_archived_shows_everything_and_says_nothing_of_archived_work(tmp_path: Path) -> None:
    db = planted(tmp_path, archived=False)
    for args, wanted in [(("brief", FIXTURE_ROOT), ARCHIVED_TASKS), (("health",), ARCHIVED_TASKS)]:
        text = report(db, *args)
        assert [i for i in wanted if i not in text] == [] and "archived item" not in text
