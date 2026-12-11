"""The estimator's command, `cranepm estimate` (cranepm/cli/estimate.py, cranepm/engine/estimator.py), on a hand-built
history of done tasks: in a scratch data home whose fixture paper has one place, a repository whose commits name each
task at author dates set by hand, each task type's and resource's ratio of effort to estimated hours, and a new
task's suggested estimate, match the values worked out by hand below.

Each code task of the agents' is started at 14:00 UTC on its day; the gap threshold is the default, 2 h, so each
one's records make one session from its start to its last work commit. Three were landed, by a merge commit in the
form `cranepm merge` writes, which closes the task: their effort omits the landing and the close, and the
landing's time runs from the last work commit to it. The others are done at their last commit:

    task       hours  work commits (UTC)              landed  effort  landing
    c0de0001   4      Tue 1 Dec 14:30, 15:00          15:15   1       0.25
    c0de0002   2      Wed 2 Dec 15:00                         1
    c0de0003   2      Thu 3 Dec 14:30                         0.5
    c0de0004   4      Fri 4 Dec 15:00, 16:00          16:30   2       0.5
    c0de0005   8      Mon 7 Dec 15:00, 16:00, 17:30   17:45   3.5     0.25

Their weights as of the data date, DATA_DATE, Thu 10 Dec 00:00 UTC, each halving every 28 days, the default
half-life, since the task finished: c0de0001 0.813, c0de0002 0.833, c0de0003 0.854, c0de0004 0.877, c0de0005 0.946.
20 h estimated, 8 h of effort; effective count 4.32, observed 0.403 (the weighted effort over the weighted
estimates); their own ratios 0.25, 0.5, 0.25, 0.5, 0.4375, median 0.44. 3 landed, their landings' median 0.25 h. Two
more code tasks of the agents' are done and not counted: c0de0006, started and done at its one commit, a lone record
of no length, and c0de0007, which no commit names. The documentation task d0c50001, 2 h, started Tue 8 Dec 14:00, its
commit at 16:00, its subject saying it merges two tables, which is not a landing's form, and done at 16:30 with no
landing, so its close counts: 2.5 h of effort, observed 1.25, weight 0.968. The fixture's own done task, the human's
Gather sources, no commit names. The agents across their types, and the whole plan: 6 counted, 22 h estimated, 10.5 h
of effort, effective 5.29, observed 0.487; median of 0.25, 0.25, 0.4375, 0.5, 0.5 and 1.25, 0.47; 3 landed, median
0.25 h.

Credibility, k = 5, each ratio z x observed + (1 - z) x its parent's, z = n / (n + 5): the plan 0.736, toward 1; the
agents 0.608, toward the plan's; the human, no counted task, the plan's 0.736; code on the agents 0.513 and
documentation 0.712, toward the agents'; papers on the human the human's, 0.736.

A new code task of the agents' of 6 h: 6 x 0.513 = 3.08 h, at the nearest slot 3 h, its landing apart, 0.25 h. A new
documentation task of 6 h: 6 x 0.712 = 4.27 h, at the nearest slot 4.25 h; it has no landed task, so the agents'
landing is named. With a credibility of 0.001 tasks its own ratio all but alone, 6 x 1.25 = 7.5 h. A new papers task
of the human's: 6 x 0.736 = 4.42 h, at the nearest slot 4.5 h, the plan's landing named. With a half-life of 7 days,
the weights 0.437, 0.482, 0.531, 0.591 and 0.800 for the code tasks and 0.878 for d0c50001 give code an effective
count of 2.84, observed 0.412, the agents 3.72 and 0.515, the plan's ratio 0.793, the agents' 0.675 and code's 0.580:
a new code task of 6 h, 3.48 h, at the nearest slot 3.5 h.

Each count has its control: a commit of another task naming c0de0001 in passing, at 16:00, and the data home's own
commit naming c0de0001, at 16:30, each within the gap of its last record, add nothing to its effort; d0c50001's
commit, whose subject merges, counts as its work; the data home's nodes and git are as they were after the
command."""

from pathlib import Path

import pytest

from cranepm.cli.commits import LANDING_SUBJECT
from cranepm.cli.inputs import HALF_LIFE_DAYS
from cranepm.cli.places import MARKER, marker_text
from changelog import CHANGELOG
from conftest import cli, settings_naming
from datahome_builder import committed_data_home, records, task_record, update_node, write_records
from scratch_git import commit_file, git, new_repo
from scratch_governance import PAPER
from session_machine import REPO_ROOT
from test_brief_time_on_task import OTHER_TASK, commit_at

TASKS = {  # each task: its type, hours, start, finish, its work commits' author dates and its landing's, UTC
    "c0de0001": ("code", 4, "2026-12-01T14:00", "2026-12-01T15:15", ("2026-12-01T14:30", "2026-12-01T15:00"),
                 "2026-12-01T15:15"),
    "c0de0002": ("code", 2, "2026-12-02T14:00", "2026-12-02T15:00", ("2026-12-02T15:00",), None),
    "c0de0003": ("code", 2, "2026-12-03T14:00", "2026-12-03T14:30", ("2026-12-03T14:30",), None),
    "c0de0004": ("code", 4, "2026-12-04T14:00", "2026-12-04T16:30", ("2026-12-04T15:00", "2026-12-04T16:00"),
                 "2026-12-04T16:30"),
    "c0de0005": ("code", 8, "2026-12-07T14:00", "2026-12-07T17:45",
                 ("2026-12-07T15:00", "2026-12-07T16:00", "2026-12-07T17:30"), "2026-12-07T17:45"),
    "c0de0006": ("code", 3, "2026-12-09T14:00", "2026-12-09T14:00", ("2026-12-09T14:00",), None),
    "c0de0007": ("code", 3, "2026-12-09T15:00", "2026-12-09T15:00", (), None),
    "d0c50001": ("documentation", 2, "2026-12-08T14:00", "2026-12-08T16:30", ("2026-12-08T16:00",), None),
}
MERGES_IN_PASSING = "d0c50001"  # its work commit's subject merges, not in a landing's form
DATA_DATE = "2026-12-10T00:00:00Z"
BETA = "Beta: it suggests and never changes"  # the beta line's start, as CONTRIBUTING.md's Beta asks of each place
COMMAND_ROW = "| `cranepm estimate "  # the command's row in the manual's table of commands


@pytest.fixture()
def home(tmp_path: Path, isolated_settings: Path) -> Path:
    """The data home, its paper placed in the workspace, and the tasks and commits the module's docstring gives."""
    home = committed_data_home(tmp_path / "data")
    update_node(home, PAPER, places=["paper"])
    done = [task_record(ident, PAPER, type=kind, owner="agents", hours=hours, status="done",
                        actual_start=f"{start}:00Z", actual_finish=f"{finish}:00Z")
            for ident, (kind, hours, start, finish, _, _) in TASKS.items()]
    write_records(home, [*records(home), *done])
    commit_at(home, "2026-12-01T16:30", "chore(c0de0001): a record of the plan, not of its work")
    settings_naming(home)
    place = new_repo(isolated_settings / "paper", hooks=False)
    commit_file(place, MARKER, marker_text(PAPER), f"chore({PAPER}): onboard", hooks=False)
    for ident, (_, _, _, _, commits, landed) in TASKS.items():
        for at in commits:
            commit_at(place, at, f"feat({ident}): {'merge two tables' if ident == MERGES_IN_PASSING else 'a step'}")
        if landed is not None:
            commit_at(place, landed, LANDING_SUBJECT.format(task=ident, title=f"Work {ident}"))
    commit_at(place, "2026-12-01T16:00", f"feat({OTHER_TASK}): another task's, after (c0de0001)")
    return home


def estimate(*words: str) -> str:
    """What `cranepm estimate` prints as of DATA_DATE, given `words`."""
    return cli("estimate", *words, "--data-date", DATA_DATE, check=True).stdout


def test_each_class_s_effective_count_and_ratio_and_a_new_task_s_estimate_match_the_hand_worked_values(home: Path) -> None:
    before = git(home, "rev-parse", "HEAD", hooks=False), git(home, "status", "--porcelain", hooks=False)
    text = estimate("type=code", "owner=agents", "hours=6")
    table = [line.split() for line in text.splitlines()]
    assert ["code", "agents", "5/7", "4.32", "20", "h", "8", "h", "0.4", "0.51", "0.44", "3", "0.25", "h"] in table
    assert ["documentation", "agents", "1/1", "0.97", "2", "h", "2.5", "h", "1.25", "0.71", "1.25", "0", "none"] in table
    assert ["papers", "human", "0/1", "0", "0", "h", "0", "h", "none", "0.74", "none", "0", "none"] in table
    assert ["all", "agents", "6/8", "5.29", "22", "h", "10.5", "h", "0.49", "0.61", "0.47", "3", "0.25", "h"] in table
    assert ["all", "human", "0/1", "0", "0", "h", "0", "h", "none", "0.74", "none", "0", "none"] in table
    assert ["all", "all", "6/9", "5.29", "22", "h", "10.5", "h", "0.49", "0.74", "0.47", "3", "0.25", "h"] in table
    assert ("SUGGESTED: code on agents, 6 h -> 3 h (x 0.51, code on agents, 4.32 effective tasks); its landing apart, "
            "0.25 h, the median of 3 tasks landed, code on agents") in text
    assert (git(home, "rev-parse", "HEAD", hooks=False), git(home, "status", "--porcelain", hooks=False)) == before


def test_a_class_of_little_history_leans_on_its_parent_s_ratio_and_the_plan_s_on_no_correction(home: Path) -> None:
    assert ("SUGGESTED: documentation on agents, 6 h -> 4.25 h (x 0.71, documentation on agents, 0.97 effective "
            "tasks); its landing apart, 0.25 h, the median of 3 tasks landed, all on agents"
            ) in estimate("type=documentation", "owner=agents", "hours=6")
    assert ("SUGGESTED: papers on human, 6 h -> 4.5 h (x 0.74, papers on human, 0 effective tasks); its landing "
            "apart, 0.25 h, the median of 3 tasks landed, all on all") in estimate("type=papers", "owner=human", "hours=6")
    assert ("SUGGESTED: documentation on agents, 6 h -> 7.5 h (x 1.25, documentation on agents, 0.97 effective tasks)"
            ) in estimate("type=documentation", "owner=agents", "hours=6", "--credibility-tasks", "0.001")


def test_the_half_life_is_the_data_home_s_setting(home: Path) -> None:
    user = home / "user.toml"
    user.write_text(f"{user.read_text()}\n[estimator]\n{HALF_LIFE_DAYS} = 7\n")
    text = estimate("type=code", "owner=agents", "hours=6")
    assert "each halving every 7 days since it finished" in text
    assert ["code", "agents", "5/7", "2.84", "20", "h", "8", "h", "0.41", "0.58", "0.44", "3", "0.25", "h"] in [
        line.split() for line in text.splitlines()]
    assert "SUGGESTED: code on agents, 6 h -> 3.5 h (x 0.58, code on agents, 2.84 effective tasks)" in text
    user.write_text(user.read_text().replace(f"{HALF_LIFE_DAYS} = 7", f"{HALF_LIFE_DAYS} = 0"))
    refused = cli("estimate", "--data-date", DATA_DATE)
    assert refused.returncode != 0
    assert f"estimator: {HALF_LIFE_DAYS} must be a number of days above 0, got 0" in refused.stderr


@pytest.mark.parametrize(("words", "said"), [
    (["type=code", "owner=agents"], "missing hours"),
    (["type=code", "owner=agents", "hours=6", "title=x"], "not title"),
    (["type=poems", "owner=agents", "hours=6"], "type poems is not a registered task type"),
    (["type=code", "owner=robots", "hours=6"], "owner robots is not a resource"),
    (["type=code", "owner=agents", "hours=0"], "hours takes a number of hours above 0, got '0'"),
    (["--credibility-tasks", "0"], "--credibility-tasks takes a number of tasks above 0, got 0.0"),
])
def test_a_new_task_s_words_are_refused_naming_what_is_wrong(home: Path, words: list[str], said: str) -> None:
    done = cli("estimate", *words)
    assert done.returncode != 0
    assert said in done.stderr


def test_the_command_is_marked_beta_in_its_help_its_manual_row_and_its_changelog_entry() -> None:
    assert BETA in " ".join(cli("--help", check=True).stdout.split())
    assert [line for line in (REPO_ROOT / "manual" / "plan.md").read_text().splitlines()
            if line.startswith(COMMAND_ROW) and BETA in line]
    # its entry, in the newest section that names it: Unreleased until a release ships it, then that release's
    entry = next(s for s in CHANGELOG.read_text().split("\n## [")[1:] if "`cranepm estimate`" in s)
    assert BETA in " ".join(entry.split())
