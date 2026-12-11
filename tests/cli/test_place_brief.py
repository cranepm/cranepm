"""The place brief fits what a session-start hook passes on (cranepm/cli/brief.py, `place_brief`, HOOK_OUTPUT_CAP).

`cranepm brief --here` in a place of the largest project tree the tests build prints at most HOOK_OUTPUT_CAP
bytes, the provisional line a hook meets after every change of the plan included. The tree is larger than the
user's own (614 tasks on 2026-12-05): the fixture's with TASKS tasks added, each with a long title, many in
progress, ready and the human's. The planted brief is the same tree's project brief, the form `--here` printed
before, which the check refuses. Each list follows the schedule's start, and a header too long for the budget
alone keeps its lines while they fit, then the pointer.
"""

import random
import re
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest

import cranepm.cli.brief
from cranepm.cli import scheduling
from cranepm.cli.brief import HOOK_OUTPUT_CAP, LIST_ROWS, PLACE_POINTER, place_brief
from cranepm.cli.inputs import CODE_ALPHABET, ID_LENGTH
from cranepm.cli.places import MARKER
from cranepm.cli.scheduling import PROVISIONAL
from cranepm.domain.model import State
from cranepm.engine.pyjobshop_scheduler import PyJobShopScheduler
from cranepm.engine.schedule import Schedule
from cranepm.export.terms import HUMAN_ROLE
from cranepm.store.sqlite import SqliteRepository
from datahome_builder import records, task_record, write_data_home, write_records
from scratch_governance import FIXTURE_ROOT, PAPER, TALK
from conftest import cli

TASKS = 1000
NOW = datetime(2026, 11, 16, 14, 0, tzinfo=timezone.utc)
SERVES = {PAPER: "contract-carries", TALK: "talk-given"}
LISTS = ("IN PROGRESS", "READY", "WAITS ON ALEX")


def within_cap(text: str) -> bool:
    """Whether a hook's output reaches the session whole: at most HOOK_OUTPUT_CAP bytes, never fewer than its
    characters."""
    return len(text.encode()) <= HOOK_OUTPUT_CAP


def large_tree(home: Path) -> Path:
    """The fixture's data home with TASKS tasks added under its paper and its talk: a third in progress, a third
    the human's, none waiting on another, each titled at 110 to 600 characters."""
    rng = random.Random(7)
    taken = {r["id"] for r in records(home)}
    added = []
    for n in range(TASKS):
        ident = "".join(rng.choice(CODE_ALPHABET) for _ in range(ID_LENGTH))
        while ident in taken:
            ident = "".join(rng.choice(CODE_ALPHABET) for _ in range(ID_LENGTH))
        taken.add(ident)
        project = (PAPER, TALK)[n % 2]
        started = n % 3 == 0
        added.append(task_record(ident, project, SERVES[project],
                                 title=f"Task {n} " + "of a long title, " * (6 + n % 30) + "ending here",
                                 purpose="Fill the tree.", acceptance_criteria="Done.",
                                 owner=HUMAN_ROLE if n % 3 == 1 else "agents", hours=1 + n % 4,
                                 status="in_progress" if started else "not_started",
                                 **({"remaining_hours": 1, "actual_start": "2026-11-13T14:00:00Z"} if started else {})))
    write_records(home, [*records(home), *added])
    return home


@pytest.fixture(scope="module")
def store(tmp_path_factory: pytest.TempPathFactory) -> Path:
    folder = tmp_path_factory.mktemp("largest")
    db = folder / "store.db"
    cli("load", "--data-home", large_tree(write_data_home(folder / "data")), "--db", db, check=True)
    return db


@pytest.fixture(scope="module")
def planned(store: Path) -> tuple[State, Schedule]:
    """The largest tree and its provisional schedule at NOW, the solver's starting placement, which a brief shows
    before the day's solve; placed once for the module, since it takes seconds on this tree."""
    state = SqliteRepository(store).load_state()
    return state, PyJobShopScheduler().provisional(state, NOW, {a.timezone: ZoneInfo(a.timezone) for a in state.availabilities})


def printed(store: Path, planned: tuple[State, Schedule], folder: Path, monkeypatch: pytest.MonkeyPatch, *args: str) -> str:
    """What `cranepm brief` prints with `args`, in `folder`, a place of the root, on the provisional schedule."""
    (folder / MARKER).write_text(f'project = "{FIXTURE_ROOT}"\n')
    monkeypatch.chdir(folder)
    monkeypatch.setattr(scheduling, "brief_schedule", lambda state, data_date, store, zone: (planned[1], True))
    return cli("brief", *args, "--db", store, check=True).stdout


def test_the_place_brief_of_the_largest_tree_fits_the_hook_output_cap(
        store: Path, planned: tuple[State, Schedule], tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    brief = printed(store, planned, tmp_path, monkeypatch, "--here")
    assert brief.startswith(PROVISIONAL + "\n\n")
    assert within_cap(brief), len(brief.encode())
    for heading in LISTS:  # each list shows its first rows, fewer than LIST_ROWS: the cap, not the row limit, ends it
        shown, count = map(int, re.search(rf"\n{heading} · (\d+) of (\d+)\n", brief).groups())
        assert 1 <= shown < LIST_ROWS and count > LIST_ROWS, heading
    open_count = TASKS + 11  # the fixture's root has 11 open tasks
    assert brief.endswith(PLACE_POINTER.format(id=FIXTURE_ROOT, open=open_count) + "\n")


def test_planted_the_largest_trees_project_brief_is_over_the_cap(
        store: Path, planned: tuple[State, Schedule], tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    assert not within_cap(printed(store, planned, tmp_path, monkeypatch, FIXTURE_ROOT, "--as-project"))


def test_each_list_follows_the_schedules_start(planned: tuple[State, Schedule]) -> None:
    state, schedule = planned
    brief = place_brief(state, schedule, FIXTURE_ROOT, timezone.utc)
    starts = {t.id: schedule.tasks[t.id].start for t in state.tasks}
    for block in brief.split("\n\n"):
        if block.split(" · ")[0] in LISTS:
            shown = [line.split()[1] for line in block.splitlines()[1:]]
            assert shown and [starts[i] for i in shown] == sorted(starts[i] for i in shown), block


def test_a_header_over_the_budget_keeps_its_lines_while_they_fit_then_the_pointer(planned: tuple[State, Schedule]) -> None:
    state, schedule = planned
    whole = place_brief(state, schedule, FIXTURE_ROOT, timezone.utc)
    budget = len(whole.split("\nIN PROGRESS")[0].encode()) - 1  # less than the header alone
    cut = place_brief(state, schedule, FIXTURE_ROOT, timezone.utc, budget)
    assert len(cut.encode()) <= budget
    pointer = PLACE_POINTER.format(id=FIXTURE_ROOT, open=TASKS + 11)
    assert cut.endswith("\n\n" + pointer + "\n") and whole.startswith(cut.removesuffix("\n" + pointer + "\n"))


def test_the_provisional_line_counts_against_the_cap(
        store: Path, planned: tuple[State, Schedule], tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    cap = len((PROVISIONAL + "\n\n").encode()) + 600  # a cap the header alone overruns, so the brief fills it to the byte
    monkeypatch.setattr(cranepm.cli.brief, "HOOK_OUTPUT_CAP", cap)
    brief = printed(store, planned, tmp_path, monkeypatch, "--here")
    assert brief.startswith(PROVISIONAL + "\n\n") and len(brief.encode()) <= cap
