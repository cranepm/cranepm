"""A task brief's time on task (cranepm/cli/main.py `time_on_task_row`, cranepm/engine/time_on_task.py), on a
hand-built commit history: in a scratch data home whose fixture paper has one place, a repository whose commits name
two tasks at author dates set by hand, the sessions found at each owner's gap threshold and each task's effort,
elapsed and working time match the values worked out by hand below.

The fixture's human and agents both work 09:00 to 17:00 New York on weekdays, the US federal holidays off, 14:00 to
22:00 UTC in November and December. The human sets no gap threshold, so takes the default, 2 h; the agents set 0.5 h.

Gather sources, the human's: started Wed 25 November 14:00, its commits at 15:00, 17:00, 19:15, 20:00, 02:00 on the
27th (Thanksgiving evening) and 14:30 and 15:30 on Mon 30 November, done at 15:30. Sessions 14:00-17:00 (the gap of
exactly 2 h to 17:00 joins), 19:15-20:00, 02:00 alone, 14:30-15:30: effort 3 + 0.75 + 0 + 1 = 4.75 h in 4 sessions.
Elapsed 5 days and 1.5 h, 121.5 h. Working: Wednesday's 8 h, Thanksgiving none, Friday 8 h, the weekend none,
Monday's 1.5 h: 17.5 h.

Run analysis, the agents': started Fri 4 December 14:00, its commits at 14:15, 14:45, 15:16, 15:31 and 21:30 on main
and at 14:30 and 14:45 on Mon 7 December on a worker's branch, landed on main by a merge commit in the form `cranepm
merge` writes at 15:00 on Mon 7 December, which closes it then. Its work's sessions, the landing and the close left
out: 14:00-14:45 (the gap of exactly 0.5 h to 14:45 joins), 15:16-15:31 (31 minutes split it), 21:30 alone,
14:30-14:45: effort 0.75 + 0.25 + 0 + 0.25 = 1.25 h in 4 sessions. Elapsed 72.75 h. Working: Friday's 8 h and
Monday's 0.75 h, 8.75 h. Its landing, from its last work commit at 14:45 to the merge, 0.25 h, the machine's.

Each has its control: a commit of another task whose message names this one in passing, and the data home's own
commit naming the task, add nothing; a task no landing records, the human's, counts its close and shows no landing;
a task no commit names shows no row."""

from pathlib import Path

import pytest

from cranepm.cli.commits import LANDING_SUBJECT, TRAILER_KEY
from cranepm.cli.inputs import SESSION_GAP_HOURS
from cranepm.cli.main import TIME_ON_TASK_LABEL
from cranepm.cli.places import MARKER, marker_text
from conftest import cli, settings_naming
from datahome_builder import committed_data_home, update_node
from scratch_git import commit_file, git, git_env, new_repo
from scratch_governance import PAPER
from test_reviews import header_row

HUMAN_TASK = "d370knsv"  # Gather sources: the human's, directly under the fixture paper
AGENT_TASK = "j8x8j1cf"  # Run analysis: the agents', under the paper's group Analysis
OTHER_TASK = "f84kdjss"  # Collect conference dates: the agents', named by the control commit
UNNAMED_TASK = "e3vnz0s7"  # Draft submitted to co-authors: no commit names it


def commit_at(repo: Path, at: str, message: str) -> None:
    """A commit in `repo` of a file of its own, authored and committed at `at`, UTC."""
    name = f"at-{at.replace(':', '')}"
    (repo / name).write_text(message + "\n")
    git(repo, "add", "--", name, hooks=False)
    env = {**git_env(repo), "GIT_AUTHOR_DATE": f"{at}:00Z", "GIT_COMMITTER_DATE": f"{at}:00Z"}
    git(repo, "commit", "-q", "-m", message, env=env, hooks=False)


@pytest.fixture()
def home(tmp_path: Path, isolated_settings: Path) -> Path:
    """The data home, its paper placed in the workspace, the agents' gap threshold set to 0.5 h, and the two tasks'
    actual dates and commits as the module's docstring gives them."""
    home = committed_data_home(tmp_path / "data")
    update_node(home, PAPER, places=["paper"])
    update_node(home, HUMAN_TASK, actual_start="2026-11-25T14:00:00Z", actual_finish="2026-11-30T15:30:00Z")
    update_node(home, AGENT_TASK, status="done", remaining_hours=None, actual_start="2026-12-04T14:00:00Z",
                actual_finish="2026-12-07T15:00:00Z")
    user = home / "user.toml"
    user.write_text(user.read_text().replace('unit = "hours"\ncapacity = 5\n',
                                             f'unit = "hours"\ncapacity = 5\n{SESSION_GAP_HOURS} = 0.5\n'))
    assert f"{SESSION_GAP_HOURS} = 0.5" in user.read_text()
    commit_at(home, "2026-12-20T15:00", f"chore({HUMAN_TASK}): a record of the plan, not of its work")
    settings_naming(home)
    place = new_repo(isolated_settings / "paper", hooks=False)
    commit_file(place, MARKER, marker_text(PAPER), f"chore({PAPER}): onboard", hooks=False)
    for at in ("2026-11-25T15:00", "2026-11-25T17:00", "2026-11-25T19:15", "2026-11-25T20:00", "2026-11-27T02:00",
               "2026-11-30T14:30"):
        commit_at(place, at, f"feat({HUMAN_TASK}): a step")
    commit_at(place, "2026-11-28T15:00", f"feat({OTHER_TASK}): another task's, after ({HUMAN_TASK})")
    commit_at(place, "2026-11-30T15:30", f"feat({HUMAN_TASK}): the last step\n\n{TRAILER_KEY} : done")
    for at in ("2026-12-04T14:15", "2026-12-04T14:45", "2026-12-04T15:16", "2026-12-04T15:31", "2026-12-04T21:30"):
        commit_at(place, at, f"feat({AGENT_TASK}): a step")
    git(place, "checkout", "-q", "-b", "worker", hooks=False)
    for at in ("2026-12-07T14:30", "2026-12-07T14:45"):
        commit_at(place, at, f"feat({AGENT_TASK}): a worker's step")
    git(place, "checkout", "-q", "main", hooks=False)
    commit_at(place, "2026-12-07T15:00", LANDING_SUBJECT.format(task=AGENT_TASK, title="Run analysis"))
    return home


def test_each_task_s_sessions_effort_elapsed_and_working_time_match_the_hand_worked_values(home: Path) -> None:
    human = header_row(cli("brief", HUMAN_TASK, check=True).stdout, TIME_ON_TASK_LABEL)
    assert human == "effort 4.75 h in 4 sessions, elapsed 121.5 h, working 17.5 h (gap 2 h, human)"
    agents = header_row(cli("brief", AGENT_TASK, check=True).stdout, TIME_ON_TASK_LABEL)
    assert agents == ("effort 1.25 h in 4 sessions, elapsed 72.75 h, working 8.75 h (gap 0.5 h, agents); "
                      "landing 0.25 h, the machine's")


def test_a_task_no_commit_names_shows_no_time_on_task(home: Path) -> None:
    assert header_row(cli("brief", UNNAMED_TASK, check=True).stdout, TIME_ON_TASK_LABEL) is None
    other = header_row(cli("brief", OTHER_TASK, check=True).stdout, TIME_ON_TASK_LABEL)  # the control: one commit
    assert other == "effort 0 h in 1 session, elapsed 0 h, working 0 h (gap 0.5 h, agents)"


def test_a_gap_threshold_that_is_no_number_of_hours_is_refused_naming_its_resource(home: Path) -> None:
    user = home / "user.toml"
    user.write_text(user.read_text().replace(f"{SESSION_GAP_HOURS} = 0.5", f"{SESSION_GAP_HOURS} = 0"))
    done = cli("load")
    assert done.returncode != 0
    assert f"resource agents: {SESSION_GAP_HOURS} must be a number of hours above 0, got 0" in done.stderr
