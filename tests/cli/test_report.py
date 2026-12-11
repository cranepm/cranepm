"""`cranepm report <id>` and `cranepm record-check <name>` (cranepm/cli/report.py): the report a worker gives
is assembled from git, in a scratch repository with a main branch and a worker's branch: the branch and how
many commits it holds past main, the commits naming the task, every choice taken for review, read through the
decision record's one reader so an older Marked-for-review line before the cutover reads in the new form and one
after it is a finding, the commits that name another task, whether the working tree is clean, and the checks' result recorded on HEAD as a git note.
Each part has its control: a commit naming another task is not listed as the task's, a branch whose HEAD
carries no note says none is recorded there and names the nearest one back, and a working tree with a change
says so. Two worktrees recording on one commit each keep their record, and each one's report gives its own, never
the other's."""

from pathlib import Path

import pytest

from cranepm.cli.commits import DECISION_KEY, FIELD_SEPARATOR, LEGACY_REVIEW_KEY, REVIEW_ACT
from cranepm.cli.places import CUTOVER_KEY, MARKER
from cranepm.cli.report import CHECKS_REF, DIRTY, IN_WORKTREE, RECORD_COMMAND
from conftest import cli
from scratch_git import commit_file, git, new_repo
from session_machine import GIT_IDENTITY

REVIEW_KEY = f"{LEGACY_REVIEW_KEY}:"
REVIEWED = f"{DECISION_KEY} : {REVIEW_ACT}{FIELD_SEPARATOR}"  # a review's trailer as the reader gives it

TASK, OTHER = "rym2k4c0", "k7qdm3vx"


def bare(repo: Path) -> dict[str, str]:
    """A machine with no CranePM on PATH, no settings and no git configuration: a home folder beside `repo`, and the
    identity a commit takes from the environment."""
    return {"PATH": "/usr/bin:/bin", "HOME": str(repo.parent),
            **{f"GIT_{who}_{part}": value for who in ("AUTHOR", "COMMITTER")
               for part, value in zip(("NAME", "EMAIL"), GIT_IDENTITY)}}


def commit(repo: Path, name: str, message: str) -> None:
    commit_file(repo, name, message + "\n", message)


@pytest.fixture()
def repo(tmp_path: Path) -> Path:
    """A repository whose main holds one commit and whose worker branch holds three past it."""
    repo = new_repo(tmp_path / "place")
    commit(repo, "a", "chore(p3x8wq2m): onboard")
    git(repo, "switch", "-q", "-c", "work")
    commit(repo, "b", f"feat({TASK}): the brief points to the principles\n\nWhy.\n\n{REVIEW_KEY} names | the section READ FIRST")
    commit(repo, "c", f"fix({OTHER}): a neighbour's fix\n\n{REVIEW_KEY} scope | taken along")
    commit(repo, "d", f"test({TASK}): the guard refuses a planted push")
    return repo


def test_the_report_gives_the_branch_its_commits_reviews_and_recorded_checks(repo: Path) -> None:
    recorded = cli("record-check", "make full", cwd=repo, env=bare(repo))
    assert recorded.returncode == 0, recorded.stderr
    assert "make full passed" in git(repo, "notes", f"--ref={CHECKS_REF}", "show", "HEAD")
    result = cli("report", TASK, cwd=repo, env=bare(repo))
    assert result.returncode == 0, result.stderr
    text = result.stdout
    assert "Branch : work, 3 commits past main" in text
    assert "Tree   : clean" in text
    assert "Checks : make full passed " in text and "(HEAD, " in text
    naming = text.split(f"COMMITS NAMING {TASK}\n")[1].split("\n\n")[0]
    assert f"feat({TASK}): the brief points" in naming and f"test({TASK}): the guard" in naming
    assert OTHER not in naming  # the control: a commit naming another task is not the task's
    reviews = text.split("MARKED FOR REVIEW\n")[1].split("\n\n")[0]
    assert f"{REVIEWED}names | the section READ FIRST" in reviews and f"{REVIEWED}scope | taken along" in reviews
    assert f"fix({OTHER}): a neighbour's fix" in text.split("OTHER COMMITS\n")[1]


def test_after_the_cutover_a_review_is_read_from_the_trailer_block_and_an_older_key_is_a_finding(repo: Path) -> None:
    cutover = git(repo, "rev-parse", "HEAD").strip()
    (repo / MARKER).write_text(f'project = "p3x8wq2m"\n{CUTOVER_KEY} = "{cutover[:12]}"\n')
    commit(repo, "e", f"docs({TASK}): the new form\n\nWhy.\n\n{DECISION_KEY} : {REVIEW_ACT} | name | the header")
    commit(repo, "f", f"docs({TASK}): the older form\n\nWhy.\n\n{REVIEW_KEY} scope | a stray line")
    text = cli("report", TASK, cwd=repo, env=bare(repo)).stdout
    reviews = text.split("MARKED FOR REVIEW\n")[1].split("\n\n")[0]
    assert f"{REVIEWED}name | the header" in reviews and f"{REVIEWED}names | the section READ FIRST" in reviews
    assert "a stray line" not in reviews  # after the cutover the older key is never read as legacy
    findings = text.split("FINDINGS\n")[1].split("\n\n")[0]
    assert f"the older key '{LEGACY_REVIEW_KEY}'" in findings and "a stray line" in findings
    assert "the section READ FIRST" not in findings  # the control: a commit before the cutover is no finding


def test_a_head_without_a_recorded_check_says_so_and_names_the_nearest_one_back(repo: Path) -> None:
    assert cli("record-check", "make full", cwd=repo, env=bare(repo)).returncode == 0
    commit(repo, "e", f"docs({TASK}): one more")
    (repo / "e").write_text("changed\n")
    text = cli("report", TASK, cwd=repo, env=bare(repo)).stdout
    assert f"Checks : none recorded on HEAD" in text and RECORD_COMMAND in text
    assert "make full passed " in text and "1 commits before HEAD" in text
    assert "Tree   : 1 paths with uncommitted changes" in text


def test_a_check_recorded_on_a_changed_tree_says_so_and_a_second_check_keeps_the_first(repo: Path) -> None:
    (repo / "b").write_text("changed\n")
    assert cli("record-check", "make full", cwd=repo, env=bare(repo)).returncode == 0
    assert cli("record-check", "make fast", cwd=repo, env=bare(repo)).returncode == 0
    note = git(repo, "notes", f"--ref={CHECKS_REF}", "show", "HEAD")
    assert "make full passed " in note and "uncommitted changes" in note and "make fast passed " in note


def shown(tree: Path, repo: Path) -> str:
    """`tree` as the report shows it, from ~, under the home folder bare(repo) gives the command."""
    return f"~/{tree.relative_to(repo.parent).as_posix()}"


def test_two_worktrees_recording_on_uncommitted_changes_over_one_commit_each_keep_their_record(repo: Path) -> None:
    other = repo.parent / "other"
    git(repo, "worktree", "add", "-q", "--detach", str(other), "HEAD")
    (repo / "b").write_text("this worktree's change\n")
    (other / "c").write_text("the other worktree's change\n")
    assert cli("record-check", "make full", cwd=repo, env=bare(repo)).returncode == 0
    assert cli("record-check", "make full", cwd=other, env=bare(repo)).returncode == 0
    note = git(repo, "notes", f"--ref={CHECKS_REF}", "show", "HEAD")
    assert f"{DIRTY}{IN_WORKTREE}{repo.resolve()}\n" in note + "\n"
    assert f"{DIRTY}{IN_WORKTREE}{other.resolve()}\n" in note + "\n"  # the plant: the other's record replaced this one
    assert cli("record-check", "make full", cwd=repo, env=bare(repo)).returncode == 0
    again = git(repo, "notes", f"--ref={CHECKS_REF}", "show", "HEAD")
    assert again.count(str(repo.resolve())) == 1 and str(other.resolve()) in again  # a worktree replaces its own alone
    for here, there in ((repo, other), (other, repo)):
        text = cli("report", TASK, cwd=here, env=bare(repo)).stdout
        checks = text.split("Checks : ")[1].split("\n\nCOMMITS")[0]
        assert f"{DIRTY}{IN_WORKTREE}{shown(here, repo)} (HEAD, " in checks
        assert shown(there, repo) not in checks  # the plant: another worktree's run shown as this branch's


def test_a_worktree_shows_a_pass_on_the_commit_itself_and_never_another_worktrees_or_an_unnamed_one(repo: Path) -> None:
    other = repo.parent / "other"
    git(repo, "worktree", "add", "-q", "--detach", str(other), "HEAD")
    (other / "c").write_text("the other worktree's change\n")
    assert cli("record-check", "make full", cwd=other, env=bare(repo)).returncode == 0
    unnamed = f"make fast passed 2026-12-07 02:41 UTC{DIRTY}"  # recorded before a pass named its worktree
    kept = git(repo, "notes", f"--ref={CHECKS_REF}", "show", "HEAD").strip()
    git(repo, "notes", f"--ref={CHECKS_REF}", "add", "-f", "-m", f"{unnamed}\n{kept}", "HEAD")
    text = cli("report", TASK, cwd=repo, env=bare(repo)).stdout
    assert "Checks : none recorded on HEAD" in text and "make" not in text.split("Checks : ")[1].split("\n\n")[0]
    assert cli("record-check", "make full", cwd=repo, env=bare(repo)).returncode == 0  # on the commit itself
    text = cli("report", TASK, cwd=other, env=bare(repo)).stdout
    checks = text.split("Checks : ")[1].split("\n\nCOMMITS")[0]
    assert checks.count("make full passed ") == 2 and shown(other, repo) in checks  # its own, and the commit's own
    assert unnamed not in checks
    note = git(repo, "notes", f"--ref={CHECKS_REF}", "show", "HEAD")
    assert unnamed in note and str(other.resolve()) in note  # the pass on the commit itself replaced neither


def test_on_main_the_commits_are_counted_from_its_upstream_and_without_one_the_report_asks_for_a_base(repo: Path) -> None:
    git(repo, "switch", "-q", "main")
    git(repo, "merge", "-q", "--ff-only", "work")
    result = cli("report", TASK, cwd=repo, env=bare(repo))
    assert result.returncode == 1 and "give --base" in result.stderr
    given = cli("report", TASK, "--base", "HEAD~3", cwd=repo, env=bare(repo))
    assert given.returncode == 0 and "Branch : main, 3 commits past HEAD~3" in given.stdout
    upstream = repo.parent / "upstream.git"
    git(repo, "init", "-q", "--bare", str(upstream))  # a bare repository on this machine, as main's upstream
    git(repo, "remote", "add", "origin", str(upstream))
    git(repo, "push", "-q", "-u", "origin", "HEAD~1:refs/heads/main")
    git(repo, "branch", "-q", "--set-upstream-to=origin/main")
    counted = cli("report", TASK, cwd=repo, env=bare(repo))
    assert counted.returncode == 0 and "Branch : main, 1 commits past origin/main" in counted.stdout


def test_outside_a_repository_the_report_says_where_to_run_it(tmp_path: Path) -> None:
    result = cli("report", TASK, cwd=tmp_path, env=bare(tmp_path))
    assert result.returncode == 1 and "not in a git repository" in result.stderr
