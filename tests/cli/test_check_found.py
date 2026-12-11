"""`cranepm check-found <task> --by <finder> --since <revision>` (cranepm/cli/found.py): the lead starts a task a
worker found without the maintainer only when the plan shows it in scope, checked from the data. In a scratch data
home, the fixture's, whose agents resource sets the found-task cap, a run starts at one revision and a worker of the
paper's task "Collect conference dates" files a found task. At the run's start, a sibling of the finder under the
paper and an earlier task in the paper's Analysis group serve an objective the finder does not, and a third
objective of the paper no task serves.

A found task that passes all four checks against the finder is started (exit 0, START); one planted to fail each
check in turn is held (exit 1, HELD), and that check alone fails, the objectives check failing on an objective only
the finder's sibling serves, since the objectives are the finder's, not its parent's tasks'. A fix to the earlier
task in the Analysis group, which says so by waiting on it, is started, checked against that task's parent and
objectives; one that strays from them is held, as is one that waits on a task of another parent, one that waits on
a task found in the same run, and one of another project, even waiting on a task there. The anchors are read at the
run's start, so an objective given to the finder during the run vouches for nothing; a cap left unset holds every
found task; and the cap is a setting of the agents role alone, refused anywhere else."""

from pathlib import Path
from typing import Any

import pytest

from cranepm.cli.datahome import read_data_home
from cranepm.cli.found import CHECKS, FAIL, HELD, HOURS, OBJECTIVES, OWNER, PASS, PLACE, START
from cranepm.cli.inputs import FOUND_TASK_MAX_HOURS, InputError
from cranepm.export.terms import AGENTS_ROLE, HUMAN_ROLE
from conftest import cli
from datahome_builder import extend_governance, records, task_record, update_node, write_data_home, write_records
from scratch_git import commit_all
from scratch_governance import PAPER, TALK

FINDER = "f84kdjss"  # Collect conference dates: the agents', directly under the fixture paper
SIBLING = "qm4gpp99"  # Order poster tube: the agents', a sibling of the finder under the paper
GROUP = "hnc9x8q1"  # Analysis, a group under the paper: the same project, another parent
EARLIER = "j8x8j1cf"  # Run analysis: an earlier task of the paper, under Analysis
TALK_TASK = "vzqq7f7r"  # Make slides: a task of the fixture talk
SERVED = "contract-carries"  # the objective the paper's tasks, the finder's among them, serve
OTHERS = "drafts-read"  # an objective of the paper the sibling and the earlier task serve at the run's start, the finder not
UNSERVED = "notes-kept"  # an objective of the paper no task serves at the run's start
TALK_OBJECTIVE = "talk-given"
CAP = 2
FOUND = "m7q2x9kd"
OTHER_FOUND = "p3r8w4tn"
AGENTS_CAPACITY = 'id = "agents"\nname = "Agents"\nkind = "renewable"\nunit = "hours"\ncapacity = 5\n'


def found_task(ident: str = FOUND, **fields: Any) -> dict[str, Any]:
    """A task a worker found, passing all four checks unless `fields` say otherwise."""
    return {**task_record(ident, PAPER, SERVED, title="Name the dates' source in the notes",
                          purpose="Keep the dates traceable.", acceptance_criteria="The notes name the source.",
                          type="documentation", owner=AGENTS_ROLE, hours=CAP), **fields}


def fixes(predecessor: str) -> list[dict[str, str]]:
    return [{"predecessor": predecessor}]


def with_cap(home: Path, line: str | None) -> None:
    text = (home / "user.toml").read_text()
    assert AGENTS_CAPACITY in text
    (home / "user.toml").write_text(text.replace(AGENTS_CAPACITY, AGENTS_CAPACITY + (f"{line}\n" if line else "")))


@pytest.fixture()
def run(tmp_path: Path) -> tuple[Path, str]:
    """The data home at a run's start, committed, and that commit."""
    home = write_data_home(tmp_path / "data")
    with_cap(home, f"{FOUND_TASK_MAX_HOURS} = {CAP}")
    extend_governance(home, PAPER, tmp_path / "paper",
                      objectives=[(OTHERS, "Drafts are read.", ""), (UNSERVED, "Notes are kept.", "")])
    for ident in (SIBLING, EARLIER):
        update_node(home, ident, serves=[SERVED, OTHERS])
    return home, commit_all(home, "the run starts")


def filed(home: Path, *tasks: dict[str, Any]) -> None:
    write_records(home, [*records(home), *tasks])
    commit_all(home, "chore: added")


def checked(home: Path, since: str, ident: str = FOUND) -> tuple[int, dict[str, str], str]:
    """The exit status, each check's verdict by its name, and the printed verdict line."""
    done = cli("check-found", ident, "--by", FINDER, "--since", since, "--data-home", str(home))
    code, out = done.returncode, done.stdout
    verdicts = {}
    for line in out.splitlines():
        for name in CHECKS:
            if line.startswith(f"{name} "):
                verdicts[name] = line[len(name):].split()[0]
    return code, verdicts, out.rstrip("\n").splitlines()[-1]


def failing_alone(failing: str) -> dict[str, str]:
    return {name: FAIL if name == failing else PASS for name in CHECKS}


def test_a_found_task_passing_all_four_checks_is_started(run: tuple[Path, str]) -> None:
    home, since = run
    filed(home, found_task())
    code, verdicts, verdict = checked(home, since)
    assert (code, verdicts) == (0, dict.fromkeys(CHECKS, PASS)), verdicts
    assert verdict.startswith(f"{START}:"), verdict


PLANTED = {  # each planted fault, by the one check it fails
    PLACE: {"parent": GROUP},
    OBJECTIVES: {"serves": [SERVED, OTHERS]},  # the finder's sibling serves it; the finder does not
    OWNER: {"owner": HUMAN_ROLE},
    HOURS: {"hours": CAP + 0.25},
}


@pytest.mark.parametrize("failing", CHECKS)
def test_a_found_task_failing_each_check_is_held(run: tuple[Path, str],
                                                 failing: str) -> None:
    home, since = run
    filed(home, found_task(**PLANTED[failing]))
    code, verdicts, verdict = checked(home, since)
    assert code == 1
    assert verdicts == failing_alone(failing), verdicts
    assert verdict.startswith(f"{HELD}: {failing} fails"), verdict


def test_a_fix_to_an_earlier_task_in_another_group_is_checked_against_that_task(
        run: tuple[Path, str]) -> None:
    home, since = run
    filed(home, found_task(parent=GROUP, serves=[OTHERS], dependencies=fixes(EARLIER)))
    code, verdicts, verdict = checked(home, since)
    assert (code, verdicts) == (0, dict.fromkeys(CHECKS, PASS)), verdicts
    assert verdict.startswith(f"{START}:"), verdict


@pytest.mark.parametrize(("fields", "failing"), [
    ({"parent": GROUP, "serves": [UNSERVED], "dependencies": fixes(EARLIER)}, OBJECTIVES),  # strays from its objectives
    ({"parent": GROUP, "serves": [SERVED], "dependencies": fixes(SIBLING)}, PLACE),  # waits on a task of another parent
], ids=["objectives the earlier task does not serve", "under another parent than the task it waits on"])
def test_a_linked_fix_that_strays_from_the_earlier_task_is_held(run: tuple[Path, str],
                                                                fields: dict[str, Any], failing: str) -> None:
    home, since = run
    filed(home, found_task(**fields))
    code, verdicts, _ = checked(home, since)
    assert (code, verdicts) == (1, failing_alone(failing)), verdicts


def test_a_task_found_in_the_same_run_vouches_for_no_fix(run: tuple[Path, str]) -> None:
    home, since = run
    filed(home, found_task(OTHER_FOUND, parent=GROUP, serves=[SERVED]),
          found_task(parent=GROUP, serves=[SERVED], dependencies=fixes(OTHER_FOUND)))
    for ident in (OTHER_FOUND, FOUND):
        code, verdicts, _ = checked(home, since, ident)
        assert (code, verdicts) == (1, failing_alone(PLACE)), (ident, verdicts)


def test_a_found_task_of_another_project_is_held(run: tuple[Path, str]) -> None:
    home, since = run
    filed(home, found_task(parent=TALK, serves=[TALK_OBJECTIVE]))
    code, verdicts, _ = checked(home, since)
    assert code == 1 and verdicts[PLACE] == FAIL, verdicts


def test_a_found_task_of_another_project_is_held_even_as_a_fix_there(run: tuple[Path, str]) -> None:
    home, since = run
    filed(home, found_task(parent=TALK, serves=[TALK_OBJECTIVE], dependencies=fixes(TALK_TASK)))
    code, verdicts, _ = checked(home, since)
    assert code == 1 and verdicts[PLACE] == FAIL, verdicts


def test_an_objective_given_to_the_finder_during_the_run_vouches_for_nothing(
        run: tuple[Path, str]) -> None:
    home, since = run
    update_node(home, FINDER, serves=[SERVED, UNSERVED])
    filed(home, found_task(serves=[UNSERVED]))
    code, verdicts, _ = checked(home, since)
    assert (code, verdicts) == (1, failing_alone(OBJECTIVES)), verdicts


def test_with_no_cap_set_every_found_task_is_held(run: tuple[Path, str]) -> None:
    home, since = run
    text = (home / "user.toml").read_text()
    (home / "user.toml").write_text(text.replace(f"{FOUND_TASK_MAX_HOURS} = {CAP}\n", ""))
    filed(home, found_task(hours=0.25))
    code, verdicts, _ = checked(home, since)
    assert (code, verdicts) == (1, failing_alone(HOURS)), verdicts


def test_a_task_that_is_not_in_the_data_home_is_held(run: tuple[Path, str]) -> None:
    home, since = run
    done = cli("check-found", FOUND, "--by", FINDER, "--since", since, "--data-home", str(home))
    assert done.returncode == 1
    assert f"{FOUND} is not a task" in done.stderr


@pytest.mark.parametrize("line", [f"{FOUND_TASK_MAX_HOURS} = -1", f'{FOUND_TASK_MAX_HOURS} = "2"'])
def test_a_cap_that_is_not_hours_is_refused(tmp_path: Path, line: str) -> None:
    home = write_data_home(tmp_path / "data")
    with_cap(home, line)
    with pytest.raises(InputError, match=FOUND_TASK_MAX_HOURS):
        read_data_home(home)


def test_the_cap_is_a_setting_of_the_agents_role_alone(tmp_path: Path) -> None:
    home = write_data_home(tmp_path / "data")
    with_cap(home, None)
    read_data_home(home)  # the control: the same file without it loads
    text = (home / "user.toml").read_text()
    (home / "user.toml").write_text(text.replace('id = "human"\n', f'id = "human"\n{FOUND_TASK_MAX_HOURS} = {CAP}\n', 1))
    with pytest.raises(InputError, match=f"resource {HUMAN_ROLE}: {FOUND_TASK_MAX_HOURS}"):
        read_data_home(home)
