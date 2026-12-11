"""`cranepm brief` for tasks, groups and projects: a task brief carries its fields and the cancelled
predecessors it passes through, its header and WHEN fields as rows whose colons align, an unknown id fails naming it, `--help` lists the command, a
project brief carries its header, state and task table, and every brief, the place brief `--here` prints for
each project included, equals its golden.

Expected values come from contract/fixtures/minimal.json, never from the brief's own
output. Each check has a planted error that makes it fail: a brief text with the
section the check guards removed, or an error message of the wrong form.
"""

import hashlib
import json
import re
import shutil
import subprocess
import tempfile
from datetime import datetime
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

import pytest

from datahome_builder import FIXTURE_DATA, FIXTURE_HOME, extend_governance, project_record, update_node, write_data_home
from scratch_git import commit_all
from scratch_governance import FIXTURE_ZONE, PAPER, fixture_golden, write_governance
from conftest import zone_named
from cranepm import TECHNICAL_NAME
from cranepm.cli.brief import ROW_SEPARATOR, conditions
from cranepm.cli.work_steps import PLACE_FILES, START_COMMAND
from cranepm.cli.places import MARKER
from conftest import cli
from repository_files import BRIEF_GOLDENS

DATA_DATE = "2026-11-16T14:00:00Z"
TASKS = {t["id"]: t for t in FIXTURE_DATA["tasks"]}
PROJECTS = {p["id"]: p for p in FIXTURE_DATA["projects"]}
# The projects whose own tasks the field checks count: the paper and the talk. The root holds none of its
# own; its brief, the two projects as headings over their tasks, is checked against its golden.
TASK_PROJECTS = sorted({t["project"] for t in FIXTURE_DATA["tasks"]})
UNKNOWN = TECHNICAL_NAME + ": error: no task, group or project nope in the store at {db}"
pytestmark = zone_named(FIXTURE_ZONE)


@pytest.fixture(scope="module")
def store(tmp_path_factory: pytest.TempPathFactory) -> Path:
    db = tmp_path_factory.mktemp("brief") / "store.db"
    loaded = cli("load", "--data-home", FIXTURE_HOME, "--db", db)
    assert loaded.returncode == 0, loaded.stderr
    return db


@pytest.fixture(scope="module")
def briefs(store: Path) -> dict[str, str]:
    out: dict[str, str] = {}
    for slug in TASKS:
        result = cli("brief", slug, "--db", store, "--data-date", DATA_DATE)
        assert result.returncode == 0, result.stderr
        out[slug] = result.stdout
    return out


def row(label: str, value: str) -> re.Pattern[str]:
    """A label-value row whose value starts with `value`, its label padded to any width."""
    return re.compile(rf"^{re.escape(label)} *{re.escape(ROW_SEPARATOR)}{re.escape(value)}", re.M)


def successors(slug: str) -> list[str]:
    return [t["id"] for t in FIXTURE_DATA["tasks"] if any(d["predecessor"] == slug for d in t["dependencies"])]


def missing_fields(slug: str, text: str) -> list[str]:
    """The fields a task brief carries that the fixture gives this task and its brief lacks."""
    task: dict[str, Any] = TASKS[slug]
    wanted: dict[str, str | re.Pattern[str]] = {
        "title": task["title"],
        "purpose": f"\nWHY\n{task['purpose']}\n\n",
        "goal": f"\nGOAL\n{PROJECTS[task['project']]['goal']}\n\n",
        "status": row("Status", task["status"] + "\n"),
    }
    if task["kind"] == "task":  # a group carries no criteria and no owner
        wanted["acceptance criteria"] = f"\nDONE WHEN\n- {task['acceptanceCriteria']}\n\n"
        wanted["owner"] = row("Owner", task["owner"] + "\n")
    if task["deadline"] is not None:
        wanted["deadline"] = row("Deadline", f"{task['deadline']['kind']} ")
    if task["bindingDeadline"] is not None:
        wanted["binding deadline"] = row("Binding deadline", f"{task['bindingDeadline']}  ")
    waits = text.split("WAITS ON\n", 1)[1].split("\n\n", 1)[0] if "WAITS ON\n" in text else ""
    waited = text.split("WAITED ON BY\n", 1)[1].split("\n\n", 1)[0] if "WAITED ON BY\n" in text else ""
    missing = [name for name, needle in wanted.items()
               if (needle not in text if isinstance(needle, str) else needle.search(text) is None)]
    missing += [f"predecessor {d['predecessor']}" for d in task["dependencies"]
                if f"- {d['predecessor']}  " not in waits]
    missing += [f"successor {s}" for s in successors(slug) if f"- {s}  " not in waited]
    return missing


@pytest.mark.parametrize("slug", sorted(TASKS))
def test_b2_every_fixture_brief_carries_its_fields(briefs: dict[str, str], slug: str) -> None:
    assert missing_fields(slug, briefs[slug]) == []


def start_lines(text: str) -> list[str]:
    """The values of the brief's To start rows."""
    return re.findall(rf"^To start *{re.escape(ROW_SEPARATOR)}(.*)$", text, re.M)


@pytest.mark.parametrize("slug", sorted(s for s, t in TASKS.items() if t["kind"] == "task"))
def test_b2_a_task_not_started_names_the_command_that_starts_it(briefs: dict[str, str], slug: str) -> None:
    # Only a task not started prints it: the convention starts work with it (docs/SPEC.md section 7).
    started = TASKS[slug]["status"] != "not_started"
    assert start_lines(briefs[slug]) == ([] if started else [START_COMMAND.format(id=slug)])


def test_b2_the_start_command_is_the_status_command_setting_the_task_in_progress(briefs: dict[str, str]) -> None:
    # Kept literal, so a START_COMMAND naming another command or status fails here.
    assert start_lines(briefs["kvksfbxw"]) == [f"{TECHNICAL_NAME} status kvksfbxw in_progress"]


def misaligned(text: str) -> list[str]:
    """The header, READ FIRST and WHEN blocks of a task or group brief whose rows are not one field to a row with
    their colons in one column: the header is the lines between the title and the first blank line; a group's
    brief has no READ FIRST."""
    lines = text.split("\n")
    header = lines[1:lines.index("")]

    def section_rows(heading: str) -> list[str]:
        start = next((i for i, line in enumerate(lines) if line.startswith(heading)), None)
        return [] if start is None else lines[start + 1:lines.index("", start)]

    found = []
    blocks = (("header", header), ("READ FIRST", section_rows("READ FIRST")), ("WHEN", section_rows("WHEN (data date ")))
    for name, block in blocks:
        if not block:
            continue
        columns = {line.find(ROW_SEPARATOR) for line in block}
        packed = [line for line in block if line.count(ROW_SEPARATOR) != 1 or re.search(r"  [A-Z][a-z]+: ", line)]
        if len(columns) != 1 or -1 in columns or packed:
            found.append(name)
    return found


@pytest.mark.parametrize("slug", sorted(TASKS))
def test_b2_header_read_first_and_when_fields_are_rows_whose_colons_align(briefs: dict[str, str], slug: str) -> None:
    assert misaligned(briefs[slug]) == []


def test_b2_plant_a_row_out_of_line_or_two_fields_on_one_row_is_caught(briefs: dict[str, str]) -> None:
    text = briefs["vzqq7f7r"]
    assert misaligned(re.sub(r"^Owner +: ", "Owner: ", text, flags=re.M)) == ["header"]
    assert misaligned(re.sub(r"^(Float +: 0 h)\nCritical +: ", r"\1  Critical: ", text, flags=re.M)) == ["WHEN"]
    assert misaligned(re.sub(r"^Correct +: ", "Correct: ", text, flags=re.M)) == ["READ FIRST"]


def test_b2_plant_a_brief_without_successors_is_caught(briefs: dict[str, str]) -> None:
    planted = briefs["kvksfbxw"].split("\nWAITED ON BY\n", 1)[0] + "\n"
    assert "successor 24z3375t" in missing_fields("kvksfbxw", planted)


def pass_through_shown(text: str) -> bool:
    """Whether s45tvwmk's brief shows jn5w539n as cancelled and kvksfbxw as what it passes through to."""
    return "- jn5w539n  Alternative analysis  [cancelled]" in text and "  Passes through to: kvksfbxw\n" in text


def test_b3_cancelled_predecessor_passes_through(briefs: dict[str, str]) -> None:
    assert pass_through_shown(briefs["s45tvwmk"])
    assert "- s45tvwmk  Write draft  [not_started]" in briefs["vzqq7f7r"].split("WAITS ON\n", 1)[1]


def test_b3_plant_declared_predecessors_only_is_caught(briefs: dict[str, str]) -> None:
    planted = briefs["s45tvwmk"].replace("  Passes through to: kvksfbxw\n", "")
    assert not pass_through_shown(planted)


def named_error(result: subprocess.CompletedProcess[str], message: str) -> bool:
    return result.returncode == 1 and result.stderr.strip() == message


def test_b4_unknown_id_fails_naming_it_and_keeps_the_store(store: Path) -> None:
    before = hashlib.sha256(store.read_bytes()).hexdigest()
    result = cli("brief", "nope", "--db", store, "--data-date", DATA_DATE)
    assert named_error(result, UNKNOWN.format(db=store)), result.stderr
    assert hashlib.sha256(store.read_bytes()).hexdigest() == before


def test_b4_plant_a_key_error_is_caught() -> None:
    raised = subprocess.CompletedProcess(args=[], returncode=1, stdout="",
                                         stderr="Traceback (most recent call last):\nKeyError: 'nope'\n")
    assert not named_error(raised, UNKNOWN.format(db="/tmp/store.db"))


def test_b5_help_lists_brief() -> None:
    result = cli("--help")
    assert result.returncode == 0
    assert "brief" in result.stdout


@pytest.fixture(scope="module")
def project_briefs(store: Path) -> dict[str, str]:
    out: dict[str, str] = {}
    for pid in PROJECTS:
        result = cli("brief", pid, "--db", store, "--data-date", DATA_DATE)
        assert result.returncode == 0, result.stderr
        out[pid] = result.stdout
    return out


def section(text: str, heading: str) -> str:
    return text.split(f"\n{heading}\n", 1)[1].split("\n\n", 1)[0] if f"\n{heading}\n" in text else ""


def tree_order(pid: str) -> list[str]:
    """The fixture's tasks of `pid` in tree order: roots by id, each followed by its children."""
    own = [t for t in FIXTURE_DATA["tasks"] if t["project"] == pid]

    def walk(parent: str | None) -> list[str]:
        out: list[str] = []
        for task in sorted((t for t in own if t["parent"] == parent), key=lambda t: t["id"]):
            out += [task["id"], *walk(task["id"])]
        return out
    return walk(None)


OPEN_STATUSES = {"not_started", "in_progress"}


def table_rows(text: str, heading: str) -> list[list[str]]:
    """The rows of the task table under `heading`: cells split on runs of two or more spaces,
    the slug's indent kept apart (the header and the rule are skipped)."""
    rows = []
    for line in section(text, heading).splitlines()[2:]:
        indent = len(line) - len(line.lstrip(" "))
        rows.append([" " * indent + line.split()[0], *re.split(r"\s{2,}", line.strip())[1:]])
    return rows


def local_date(instant: str | None) -> str:
    """A UTC instant of the fixture as its date in the fixture's zone."""
    if instant is None:
        return "none"
    return datetime.fromisoformat(instant.replace("Z", "+00:00")).astimezone(ZoneInfo(FIXTURE_ZONE)).strftime("%Y-%m-%d")


PARENTS = {t["parent"] for t in FIXTURE_DATA["tasks"] if t["parent"] is not None}


def b6_problems(pid: str, text: str, all_tasks: bool = False) -> list[str]:
    """What the project brief lacks against the fixture.
    The counts are of the tasks, the rows of kind task; a group's row is a heading holding only
    its id and title."""
    problems: list[str] = []
    project = PROJECTS[pid]
    own = [t for t in FIXTURE_DATA["tasks"] if t["project"] == pid]
    statuses = [t["status"] for t in own if t["id"] not in PARENTS]
    if not text.startswith(f"PROJECT {pid} · {project['name']} · {project['category']}\n"):
        problems.append("header")
    state = (f"state: {project['percentComplete']}% · {statuses.count('done')} done · "
             f"{sum(s in OPEN_STATUSES for s in statuses)} open · {statuses.count('cancelled')} cancelled · ")
    if state not in text:
        problems.append("state")
    listed = [t for t in tree_order(pid) if all_tasks or TASKS[t]["status"] in OPEN_STATUSES]
    rows = table_rows(text, "TASKS" if all_tasks else "OPEN TASKS")
    if [r[0].strip() for r in rows] != listed:
        problems.append(f"rows {[r[0].strip() for r in rows]}")
    for row in rows:
        task = TASKS.get(row[0].strip())
        if task is not None and task["id"] in PARENTS and row[1:] != [task["title"]]:
            problems.append(f"heading {row}")
        elif (task is not None and task["id"] not in PARENTS
              and row[1:5] != [task["title"], task["owner"], task["status"], local_date(task["finish"])]):
            problems.append(f"row {row}")
        if task is not None and (row[0].startswith("  ") != (task["parent"] is not None)):
            problems.append(f"indent of {row[0].strip()}")
    return problems


@pytest.mark.parametrize("pid", TASK_PROJECTS)
def test_b6_every_fixture_project_brief_carries_its_fields(project_briefs: dict[str, str], pid: str) -> None:
    assert b6_problems(pid, project_briefs[pid]) == []


@pytest.mark.parametrize("pid", TASK_PROJECTS)
def test_b6_all_lists_every_task(store: Path, pid: str) -> None:
    result = cli("brief", pid, "--as-project", "--all", "--db", store, "--data-date", DATA_DATE)
    assert result.returncode == 0, result.stderr
    assert b6_problems(pid, result.stdout, all_tasks=True) == []
    assert len(table_rows(result.stdout, "TASKS")) == sum(t["project"] == pid for t in FIXTURE_DATA["tasks"])


def test_b6_plant_a_done_task_in_the_open_table_is_caught(project_briefs: dict[str, str]) -> None:
    text = project_briefs[PAPER]
    row = next(line for line in text.splitlines() if line.startswith("e3vnz0s7 "))
    planted = text.replace(row, row + "\n" + row.replace("e3vnz0s7", "d370knsv"))
    assert any(p.startswith("rows ") for p in b6_problems(PAPER, planted))


def test_b6_plant_a_wrong_finish_or_count_is_caught(project_briefs: dict[str, str]) -> None:
    text = project_briefs[PAPER]
    assert any(p.startswith("row ") for p in b6_problems(PAPER, text.replace("2026-11-16  contract-carries", "2026-11-17  contract-carries", 1)))
    assert "state" in b6_problems(PAPER, text.replace("· 7 open ·", "· 6 open ·"))


def test_b6_plant_parents_in_the_counts_is_caught(project_briefs: dict[str, str]) -> None:
    """Counting hnc9x8q1, the in-progress group, as an open task gives 8 open, not 7 tasks."""
    planted = project_briefs[PAPER].replace("· 7 open ·", "· 8 open ·")
    assert planted != project_briefs[PAPER]
    assert "state" in b6_problems(PAPER, planted)


def test_b6_plant_a_parent_shown_as_a_task_row_is_caught(project_briefs: dict[str, str]) -> None:
    text = project_briefs[PAPER]
    heading = next(line for line in text.splitlines() if line.startswith("hnc9x8q1 "))
    planted = text.replace(heading, heading + "  human   in_progress  2026-11-17  contract-carries")
    assert any(p.startswith("heading ") for p in b6_problems(PAPER, planted))


def test_b6_a_project_sharing_a_tasks_id_fails_the_load_so_an_id_names_one_node(tmp_path: Path) -> None:
    """Every id is unique across all nodes, so a brief's id never names two."""
    home = write_data_home(tmp_path / "data")
    governance = write_governance(tmp_path / "d370knsv", [("why", "Share an id with task d370knsv.")])
    nodes = home / "nodes.jsonl"
    count = len(nodes.read_text().splitlines())
    nodes.write_text(nodes.read_text() + json.dumps(project_record("d370knsv", "Ambiguous",
                                                                    governance=str(governance))) + "\n")
    commit_all(home, "a project sharing a task's id")
    result = cli("load", "--data-home", home, "--db", tmp_path / "store.db")
    assert named_error(result, f"{TECHNICAL_NAME}: error: {nodes} line {count + 1}: project d370knsv (Ambiguous): its id is also "
                               "on line 3; an id names one node"), result.stderr


def test_b6_task_and_project_flags_name_the_kind_asked_for(store: Path) -> None:
    as_task = cli("brief", "d370knsv", "--as-task", "--db", store, "--data-date", DATA_DATE)
    as_project = cli("brief", "d370knsv", "--as-project", "--db", store, "--data-date", DATA_DATE)
    assert as_task.returncode == 0 and as_task.stdout.startswith("d370knsv  Gather sources\n")
    assert named_error(as_project, f"{TECHNICAL_NAME}: error: no project d370knsv in the store at {store}"), as_project.stderr


@pytest.mark.parametrize(("old", "new"), [("--task", "--as-task"), ("--project", "--as-project")])
def test_b6_each_released_switch_reads_the_id_as_its_new_name_does_and_names_it(store: Path, old: str,
                                                                                new: str) -> None:
    by_new = cli("brief", "d370knsv", new, "--db", store, "--data-date", DATA_DATE)
    by_old = cli("brief", "d370knsv", old, "--db", store, "--data-date", DATA_DATE)
    note = f"{TECHNICAL_NAME}: warning: {old} is deprecated; use {new}"
    assert (by_old.returncode, by_old.stdout) == (by_new.returncode, by_new.stdout)
    assert by_old.stderr.splitlines() == [note, *by_new.stderr.splitlines()], by_old.stderr
    assert note not in by_new.stderr
    shown = cli("brief", "--help").stdout
    assert new in shown and not re.search(rf"{old}\b(?!-)", shown.replace(new, ""))


def golden_ids() -> list[str]:
    return sorted(p.stem for p in BRIEF_GOLDENS.glob("*.txt"))


def brief_for(golden_id: str, db: Path) -> str:
    if golden_id.startswith("here-"):
        place = Path(tempfile.mkdtemp(prefix="place-"))
        (place / MARKER).write_text(f'project = "{golden_id.removeprefix("here-")}"\n')
        result = cli("brief", "--here", "--db", db, "--data-date", DATA_DATE, cwd=place)
        shutil.rmtree(place)
    elif golden_id.startswith("project-"):
        result = cli("brief", golden_id.removeprefix("project-"), "--as-project", "--db", db,
                     "--data-date", DATA_DATE)
    else:
        result = cli("brief", golden_id, "--db", db, "--data-date", DATA_DATE)
    assert result.returncode == 0, result.stderr
    return result.stdout


def test_b1_b6_there_is_a_golden_for_every_fixture_task_and_project() -> None:
    expected = sorted([*TASKS, *(f"{kind}-{p}" for p in PROJECTS for kind in ("project", "here"))])
    assert golden_ids() == expected


@pytest.mark.parametrize("golden_id", golden_ids())
def test_b1_b6_brief_equals_its_hand_checked_golden(golden_id: str, store: Path) -> None:
    assert brief_for(golden_id, store) == fixture_golden(BRIEF_GOLDENS / f"{golden_id}.txt")


def test_b1_plant_a_changed_purpose_or_title_changes_the_briefs_that_show_it(tmp_path: Path) -> None:
    home = write_data_home(tmp_path / "data")
    update_node(home, "kvksfbxw", purpose="A different purpose.", title="A different title")
    assert (home / "nodes.jsonl").read_text().count("A different") == 2
    db = tmp_path / "store.db"
    assert cli("load", "--data-home", home, "--db", db).returncode == 0
    for golden_id in ("kvksfbxw", f"project-{PAPER}"):
        assert brief_for(golden_id, db) != fixture_golden(BRIEF_GOLDENS / f"{golden_id}.txt")


def test_b4_an_empty_store_says_so_and_names_its_path(tmp_path: Path) -> None:
    db = tmp_path / "empty.db"
    assert cli("load", "--data-home", FIXTURE_HOME, "--db", tmp_path / "other.db").returncode == 0
    result = cli("brief", "s45tvwmk", "--db", db, "--data-date", DATA_DATE)
    expected = f"{TECHNICAL_NAME}: error: the store at {db} is empty; load inputs first with `cranepm load`"
    assert named_error(result, expected), result.stderr


def test_b7_read_first_names_the_instruction_files_a_place_holds(tmp_path: Path, isolated_settings: Path) -> None:
    """A task brief's READ FIRST names each place of its project under the workspace, with the instruction files
    (PLACE_FILES) it holds and no other; the planted control, a place holding none, names the place alone."""
    home = write_data_home(tmp_path / "data")
    update_node(home, PAPER, places=["papers/fx", "papers/empty"])
    place = isolated_settings / "papers" / "fx"
    extend_governance(home, PAPER, place)  # the paper's GOVERNANCE.md, in its place
    (place / "CLAUDE.md").write_text("x\n")
    (place / "CONTRIBUTING.md").write_text("x\n")
    (place / "README.md").write_text("x\n")
    (isolated_settings / "papers" / "empty").mkdir()
    db = tmp_path / "store.db"
    assert cli("load", "--data-home", home, "--db", db).returncode == 0
    text = cli("brief", "kvksfbxw", "--db", db, "--data-date", DATA_DATE).stdout
    assert re.search(rf"^Place *{re.escape(ROW_SEPARATOR)}{re.escape(str(place))}: CLAUDE.md, CONTRIBUTING.md$", text, re.M)
    assert re.search(rf"^Place *{re.escape(ROW_SEPARATOR)}{re.escape(str(isolated_settings / 'papers' / 'empty'))}$",
                     text, re.M)
    assert PLACE_FILES == ("CLAUDE.md", "AGENTS.md", "CONTRIBUTING.md")
    # the paper's GOVERNANCE.md named from its place, the root's, in no place of the paper, from ~ (the control)
    assert re.search(rf"^Governance *{re.escape(ROW_SEPARATOR)}fx/GOVERNANCE.md, then [/~]\S+/GOVERNANCE.md$", text, re.M)
    assert text.index("\nPlace ") < text.index("\nGovernance ")  # the place is given before a path names it


def test_b8_done_when_lists_its_conditions_one_to_a_line() -> None:
    """A done-when splits at each "; " outside parentheses, an apostrophe in a quote included; a planted split blind
    to parentheses cuts the first condition in two."""
    criteria = "The brief prints the header (Status; Owner); Found work as 'don't do it here'; make full passes."
    assert conditions(criteria) == ["The brief prints the header (Status; Owner)", "Found work as 'don't do it here'",
                                    "make full passes."]
    assert conditions("Talk given.") == ["Talk given."]
    assert len(criteria.split("; ")) == 4  # the plant: what a split blind to parentheses gives
