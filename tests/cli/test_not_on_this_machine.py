"""A project not on this machine: its pointer, relative to the workspace, names a folder this machine lacks, a
repository it never cloned, and no marker in the workspace names it. The plan loads it in full from the data home,
its tasks, dependencies and schedule in every view, health and what-if as on a machine that holds it, with its
governance unread; load names it and the briefs mark it. Three cases stay load errors: a GOVERNANCE.md missing from
a folder that is here; a pointer still in the `~` or absolute form, which names `cranepm fmt`; and a repository
moved within the workspace, whose marker is found where it lies now.

Each check has a planted error that makes it fail, recorded in the commit that adds it.
"""

import json
import os
import re
import shutil
from pathlib import Path

import pytest

from conftest import cli, settings_naming, zone_named
from cranepm import TECHNICAL_NAME
from cranepm.cli.governance import NOT_ON_THIS_MACHINE, WORKSPACE_PREFIX
from cranepm.cli.inputs import InputError, short, state_from_mapping
from cranepm.domain.model import DomainError, Project, Statement
from cranepm.cli.nodes import MOVED_POINTER
from cranepm.cli.places import MARKER, marker_text
from datahome_builder import project_record, records, task_record, update_node, write_data_home
from scratch_git import commit_all
from scratch_governance import FIXTURE_ZONE, PAPER

DATA_DATE = "2026-11-16T14:00:00Z"
TASK = "kvksfbxw"  # Review analysis, not started, in the fixture paper
DRAFT = "s45tvwmk"  # Write draft, in the fixture paper
OBJECTIVE = "contract-carries"  # an objective of the fixture paper that TASK serves
pytestmark = zone_named(FIXTURE_ZONE)


def machine(tmp_path: Path, name: str, absent: bool, old_form: bool = False) -> tuple[dict[str, str], Path, Path]:
    """A machine of its own under `tmp_path`/`name`: the fixture as its data home, a workspace, the paper
    pointed to a GOVERNANCE.md of its own in the workspace's folder `paper`, which is absent when `absent`,
    by a pointer relative to the workspace, or by its absolute path when `old_form`; settings naming the data
    home and the workspace, and a store of its own. Returns the environment, the data home and the paper's
    GOVERNANCE.md."""
    home = write_data_home(tmp_path / name / "data")
    workspace = tmp_path / name / "work"
    workspace.mkdir()
    governance = workspace / "paper" / "GOVERNANCE.md"
    if not absent:
        governance.parent.mkdir()
        shutil.copyfile(shared_governance(home), governance)
    update_node(home, PAPER, governance=str(governance) if old_form else f"{WORKSPACE_PREFIX}paper/GOVERNANCE.md")
    commit_all(home, "the fixture, its paper's governance in a repository of its own")
    settings_naming(home, workspace)
    env = {**os.environ, "XDG_DATA_HOME": str(tmp_path / name / "share")}
    return env, home, governance


def shared_governance(home: Path) -> Path:
    """The fixture paper's GOVERNANCE.md, as `home`'s nodes point to it before `machine` points them elsewhere."""
    return Path(next(r for r in records(home) if r["id"] == PAPER)["governance"])


def failed_load(env: dict[str, str]) -> str:
    result = cli("load", env=env)
    assert result.returncode == 1, result.stdout
    return result.stderr


def exported(env: dict[str, str], out: Path) -> dict[str, object]:
    cli("export", "--data-date", DATA_DATE, "--out", out, env=env, check=True)
    return json.loads(out.read_text())


def test_a_project_whose_repository_is_absent_loads_in_full_from_the_data_home(tmp_path: Path) -> None:
    """The plants: the reader left as it was, which stops the load on the missing file; the export writing
    the empty goal, which the contract refuses; the folder's absence not recorded, so the clone's arrival
    rebuilds nothing."""
    here_env, here_home, _ = machine(tmp_path, "here", absent=False)
    assert NOT_ON_THIS_MACHINE not in cli("load", env=here_env, check=True).stderr
    here = {"health": cli("health", "--data-date", DATA_DATE, env=here_env, check=True).stdout,
            "file": exported(here_env, tmp_path / "here.json"),
            "what-if": cli("what-if", "edit", DRAFT, "hours=40", "--data-date", DATA_DATE, env=here_env, check=True).stdout}

    env, home, governance = machine(tmp_path, "away", absent=True)
    loaded = cli("load", env=env, check=True)
    assert loaded.stdout.startswith("loaded 3 projects, 1 group and 13 tasks")
    assert (f"{TECHNICAL_NAME}: project {PAPER} (Fixture paper) is {NOT_ON_THIS_MACHINE}: the folder of its "
            f"GOVERNANCE.md, {short(governance.parent)}, is absent, so its governance is unread; the rest of it loaded from "
            "the data home") in loaded.stderr

    assert cli("health", "--data-date", DATA_DATE, env=env, check=True).stdout == here["health"]
    assert cli("what-if", "edit", DRAFT, "hours=40", "--data-date", DATA_DATE, env=env, check=True).stdout == here["what-if"]
    away = exported(env, tmp_path / "away.json")
    paper = next(p for p in away["projects"] if p["id"] == PAPER)  # type: ignore[union-attr]
    assert paper["goal"] is None
    assert {**paper, "goal": None} == {**next(p for p in here["file"]["projects"] if p["id"] == PAPER),  # type: ignore[index]
                                       "goal": None}
    assert away["tasks"] == here["file"]["tasks"]  # type: ignore[index]

    brief = cli("brief", TASK, "--data-date", DATA_DATE, env=env, check=True).stdout
    assert f"\nGOAL\nunread: the project is {NOT_ON_THIS_MACHINE}, so its GOVERNANCE.md, " in brief
    assert re.search(rf"^Serves +: {OBJECTIVE}$", brief, re.M)
    project = cli("brief", PAPER, "--as-project", "--data-date", DATA_DATE, env=env, check=True).stdout
    assert f"/GOVERNANCE.md · {NOT_ON_THIS_MACHINE}, unread\n" in project

    governance.parent.mkdir()  # the repository is cloned here
    shutil.copyfile(shared_governance(write_data_home(tmp_path / "fixture")), governance)
    cloned = cli("brief", TASK, "--data-date", DATA_DATE, env=env, check=True)
    assert f"{TECHNICAL_NAME}: rebuilt the store" in cloned.stderr
    assert NOT_ON_THIS_MACHINE not in cloned.stdout
    assert re.search(rf"^Serves +: {OBJECTIVE}$", cloned.stdout, re.M) and "\nGOAL\nunread" not in cloned.stdout


def test_a_governance_file_missing_from_a_folder_here_is_a_load_error(tmp_path: Path) -> None:
    """The negative control: the repository is here and its GOVERNANCE.md is gone, which no other machine
    explains."""
    env, _, governance = machine(tmp_path, "here", absent=False)
    governance.unlink()
    assert f"governance file {short(governance)} not found" in failed_load(env)


def test_a_pointer_in_the_old_form_whose_folder_is_absent_names_the_fmt_that_records_it(tmp_path: Path) -> None:
    """A `~` or absolute pointer restates where the workspace lay where it was written, so its absent folder says
    nothing of this machine: it keeps the error naming `cranepm fmt`. The plant, the absent folder taken as a
    project not on this machine whatever the pointer's form (as 3a6b0a3 stood), loads it unread."""
    env, _, governance = machine(tmp_path, "away", absent=True, old_form=True)
    said = failed_load(env)
    assert f"governance file {short(governance)} not found; {MOVED_POINTER}" in said
    assert NOT_ON_THIS_MACHINE not in said


def test_a_repository_moved_within_the_workspace_is_a_moved_place_not_a_project_not_on_this_machine(
        tmp_path: Path) -> None:
    """The folder the pointer names is absent, but the project's marker lies elsewhere in the workspace: the
    repository is here, moved, and load stops naming the onboard that records where. The plant, the marker
    search dropped, loads it as not on this machine."""
    env, home, governance = machine(tmp_path, "here", absent=True)
    moved = governance.parent.parent / "papers" / "fixture"
    moved.mkdir(parents=True)
    shutil.copyfile(shared_governance(write_data_home(tmp_path / "fixture")), moved / "GOVERNANCE.md")
    (moved / MARKER).write_text(marker_text("ta3jcmwy"))  # another project's marker is no move of this one
    assert NOT_ON_THIS_MACHINE in cli("load", env=env, check=True).stderr
    (moved / MARKER).write_text(marker_text(PAPER))
    said = failed_load(env)
    assert (f"governance file {short(governance)} not found, and the marker at papers/fixture names it (a new or "
            f"moved place); onboard the folder it lies in now, `{TECHNICAL_NAME} onboard <workspace>/papers/fixture "
            f"--project {PAPER}`") in said
    assert NOT_ON_THIS_MACHINE not in said


def test_a_project_not_on_this_machine_holds_no_governance() -> None:
    with pytest.raises(DomainError, match="is not on this machine, so its governance is unread"):
        Project("dem00000", "Demo", "A goal.", "research", purpose=(Statement("why", "A goal."),),
                on_this_machine=False)


def test_the_objectives_a_task_serves_are_checked_only_against_a_project_on_this_machine(
        isolated_settings: Path) -> None:
    """A task under a project not on this machine names objectives its unread governance may hold; the same
    task under a project here that lacks the objective is refused (the planted control)."""
    task = task_record("tsk00000", "dem00000", "unseen-objective", title="T", type="papers", hours=1)
    inputs = {"categories": [{"name": "research"}], "task_types": [{"name": "papers"}],
              "resources": [{"id": "human", "name": "Human", "kind": "renewable", "unit": "hours", "capacity": 1}],
              "nodes": [project_record("dem00000", "Demo", governance=f"{WORKSPACE_PREFIX}absent/GOVERNANCE.md"), task]}
    state = state_from_mapping(inputs)
    assert not state.projects[0].on_this_machine and state.projects[0].objectives == ()
    (isolated_settings / "absent").mkdir()
    (isolated_settings / "absent" / "GOVERNANCE.md").write_text(
        "## Purpose\n- why. A goal.\n\n## Intent\n- how. Small steps.\n\n## Objectives\n- holds. It holds.\n")
    with pytest.raises(InputError, match="serves unseen-objective, which is not an objective of project dem00000"):
        state_from_mapping(inputs)
