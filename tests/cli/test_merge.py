"""`cranepm merge <branch>` lands a worker's branch, end to end in scratch repositories: a work repository
onboarded to the fixture's paper project, its marker naming a check (a scratch Makefile's `full`, which runs
`test`), the fixture as a data home in git, and the branch in a linked worktree, as a worker hands it back. A branch
whose commits carry no trailer is merged and its task closed by the merge; a failing check and a conflict merge
nothing and are named; a second merge waits while one holds the repository's merge lock, two started at once land
in turn, and a merge gives up past its wait, naming the holder, with nothing merged; a pass recorded on the
branch's tip stands for the check when the rebase keeps the tip as it was, and in every other case the check runs.
Several branches land in batches: a passing batch lands each with one check and runs the exhaustive tier once; a
failing branch is found by splitting the batch, and the rest land; a conflicting branch waits for the next batch and
is tried alone; each run's record reaches `cranepm report`. Two branches that each add an entry under a changelog's
Unreleased section, in a repository holding this one's .gitattributes, land in one batch with both entries. Each
test's plant is named where the test is.
"""

import fcntl
import os
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

from cranepm.cli.merge import LOCK_NAME, failing
from cranepm.cli.places import CHECK_KEY, EXHAUSTIVE_KEY, MARKER, marker_text
from changelog import UNRELEASED, notes
from conftest import cli, cranepm_program, as_program, settings_naming
from datahome_builder import committed_data_home, node
from scratch_copy import repository_copy
from scratch_git import commit_file, git, git_result, new_repo
from scratch_governance import PAPER
from session_machine import REPO_ROOT


TASK = "kvksfbxw"  # Review analysis, not started
TITLE = "Review analysis"
BRANCH = "worktree-w"
FAIL = "fail.txt"  # the scratch check fails while this file is in the tree
SCRATCH_MAKEFILE = f"full:\n\t@$(MAKE) --no-print-directory test\n\ntest:\n\t@test ! -e {FAIL}\n"


@pytest.fixture()
def home(tmp_path: Path) -> Path:
    """The fixture, in git, as the data home the settings name, with `tmp_path` as the workspace."""
    return settings_naming(committed_data_home(tmp_path / "data"), tmp_path)


@pytest.fixture()
def repo(home: Path, tmp_path: Path) -> Path:
    """A work repository onboarded to the paper project, its hooks installed, its marker naming `make full`."""
    path = new_repo(tmp_path / "work")
    commit_file(path, "README.md", "work\n", "chore: start")
    onboarded = cli("onboard", path, "--project", PAPER)
    assert onboarded.returncode == 0, onboarded.stderr
    (path / MARKER).write_text(marker_text(PAPER) + f'{CHECK_KEY} = "make full"\n')
    (path / "Makefile").write_text(SCRATCH_MAKEFILE)
    git(path, "add", MARKER, "Makefile").strip()
    git(path, "commit", "-q", "--no-verify", "-m", f"chore({PAPER}): the place's check").strip()
    return path


@pytest.fixture()
def worktree(repo: Path, tmp_path: Path) -> Path:
    """The branch BRANCH in a linked worktree, as the hook makes a worker's."""
    path = tmp_path / "worktrees" / "work-w"
    git(repo, "worktree", "add", "-q", "-b", BRANCH, str(path), "main").strip()
    return path


def merge(repo: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return cli("merge", BRANCH, *args, cwd=repo)


def test_a_branch_with_no_trailer_is_merged_and_its_task_closed_by_the_merge(
        home: Path, repo: Path, worktree: Path) -> None:
    commit_file(worktree, "a.txt", "the work\n", f"feat({TASK}): the work")   # no Task-Status trailer
    commit_file(repo, "b.txt", "main's own\n", "chore(vzqq7f7r): elsewhere")   # main moved: the branch is rebased
    assert node(home, TASK)["status"] == "in_progress"
    landed = merge(repo)
    assert landed.returncode == 0, landed.stderr
    # The plant: the merge commit without its Task-Status trailer, so the task stays in progress.
    assert node(home, TASK)["status"] == "done"
    assert git(repo, "log", "-1", "--format=%s%n%P", "main").strip().splitlines()[0] == f"chore({TASK}): merge {TITLE}"
    assert len(git(repo, "log", "-1", "--format=%P", "main").strip().split()) == 2   # a merge commit, not a fast-forward
    assert git(repo, "log", "-1", "--format=%s", "main^2").strip() == f"feat({TASK}): the work"
    assert git(repo, "rev-parse", "main^2^").strip() == git(repo, "rev-parse", "main^1").strip()   # rebased on main
    assert (repo / "a.txt").read_text() == "the work\n"
    assert not worktree.exists()
    assert git_result(repo, "rev-parse", "--verify", "--quiet", f"refs/heads/{BRANCH}").returncode != 0
    assert f"merged {BRANCH} into main" in landed.stdout


def test_a_failing_check_merges_nothing_and_names_the_failing_target(
        home: Path, repo: Path, worktree: Path) -> None:
    commit_file(worktree, FAIL, "x\n", f"feat({TASK}): the work")
    before, tip = git(repo, "rev-parse", "main").strip(), git(repo, "rev-parse", BRANCH).strip()
    refused = merge(repo)
    # The plant: the check's exit status ignored, which merges the branch.
    assert refused.returncode == 1
    assert "merged nothing: `make full` failed" in refused.stderr
    assert "make target `test`" in refused.stderr   # the innermost target, not `full`
    assert git(repo, "rev-parse", "main").strip() == before
    assert git(repo, "rev-parse", BRANCH).strip() == tip
    assert worktree.is_dir()
    assert node(home, TASK)["status"] == "in_progress"


def test_a_conflict_merges_nothing_names_its_paths_and_keeps_the_branch_as_it_was(
        home: Path, repo: Path, worktree: Path) -> None:
    commit_file(worktree, "a.txt", "the branch's\n", f"feat({TASK}): the work")
    commit_file(repo, "a.txt", "main's own\n", "chore(vzqq7f7r): elsewhere")
    before, tip = git(repo, "rev-parse", "main").strip(), git(repo, "rev-parse", BRANCH).strip()
    refused = merge(repo)
    # The plant: the rebase not aborted, so the worktree stays mid-rebase and the paths unnamed.
    assert refused.returncode == 1
    assert "does not rebase onto main: conflicts in a.txt" in refused.stderr
    assert git(repo, "rev-parse", "main").strip() == before
    assert git(repo, "rev-parse", BRANCH).strip() == tip
    assert git(worktree, "status", "--porcelain").strip() == ""   # no rebase left stopped on the conflict


def record_check(tree: Path, name: str = "make full") -> None:
    recorded = cli("record-check", name, cwd=tree)
    assert recorded.returncode == 0, recorded.stderr


def test_a_pass_recorded_on_the_tip_the_rebase_left_as_it_was_is_not_rerun(
        home: Path, repo: Path, worktree: Path) -> None:
    # The check fails on this tip, so a rerun refuses the merge: only the recorded pass lets it land.
    commit_file(worktree, FAIL, "x\n", f"feat({TASK}): the work")
    tip = git(repo, "rev-parse", BRANCH).strip()
    record_check(worktree)
    landed = merge(repo)
    # The plant: the check run whatever is recorded, which fails on FAIL and merges nothing.
    assert landed.returncode == 0, landed.stderr
    assert f"`make full` not rerun: the rebase left {tip[:12]} as it was" in landed.stderr
    assert "running `make full`" not in landed.stderr
    assert git(repo, "rev-parse", "main^2").strip() == tip
    assert "as recorded there (make full passed " in git(repo, "log", "-1", "--format=%b", "main").strip()
    assert node(home, TASK)["status"] == "done"


def moved_main(repo: Path, worktree: Path) -> None:
    # A repository whose rebase copies the checks' notes, so the rebased tip carries the old tip's pass.
    git(repo, "config", "notes.rewriteRef", "refs/notes/checks").strip()
    record_check(worktree)
    commit_file(repo, "b.txt", "main's own\n", "chore(vzqq7f7r): elsewhere")   # the rebase moves the tip


def dirty_tree(repo: Path, worktree: Path) -> None:
    (worktree / "scratch.txt").write_text("not committed\n")
    record_check(worktree)
    (worktree / "scratch.txt").unlink()


def other_check(repo: Path, worktree: Path) -> None:
    record_check(worktree, "make fast")


@pytest.mark.parametrize("recorded", [moved_main, dirty_tree, other_check])
def test_the_check_runs_unless_its_own_pass_is_recorded_on_the_unchanged_tip(
        repo: Path, worktree: Path, recorded: Any) -> None:
    commit_file(worktree, FAIL, "x\n", f"feat({TASK}): the work")
    before = git(repo, "rev-parse", "main").strip()
    recorded(repo, worktree)
    after = git(repo, "rev-parse", "main").strip()
    refused = merge(repo)
    # The plants, one a case: the tips not compared (moved_main), a pass on uncommitted changes taken as the
    # commit's (dirty_tree), a pass of any check taken as the marker's (other_check); each merges unchecked.
    assert refused.returncode == 1
    assert "running `make full`" in refused.stderr
    assert "merged nothing: `make full` failed" in refused.stderr
    assert git(repo, "rev-parse", "main").strip() == after
    assert (after != before) == (recorded is moved_main)


def test_a_branch_whose_commits_name_two_tasks_is_refused_until_the_task_is_given(
        home: Path, repo: Path, worktree: Path) -> None:
    commit_file(worktree, "a.txt", "a\n", f"feat({TASK}): the work")
    commit_file(worktree, "c.txt", "c\n", "fix(vzqq7f7r): a fix on the way")
    refused = merge(repo)
    assert refused.returncode == 1
    assert f"name tasks {TASK}, vzqq7f7r; give the task the merge closes with --task <id>" in refused.stderr
    landed = merge(repo, "--task", TASK)
    assert landed.returncode == 0, landed.stderr
    assert node(home, TASK)["status"] == "done"


@as_program  # its subject is a second process waiting on the lock this one holds
def test_a_second_merge_waits_while_one_holds_the_repositorys_merge_lock(
        home: Path, repo: Path, worktree: Path) -> None:
    commit_file(worktree, "a.txt", "the work\n", f"feat({TASK}): the work")
    before = git(repo, "rev-parse", "main").strip()
    fd = os.open(repo / ".git" / LOCK_NAME, os.O_RDWR | os.O_CREAT, 0o644)
    fcntl.flock(fd, fcntl.LOCK_EX)
    os.write(fd, b"the merge of another branch\n")
    waiting = subprocess.Popen([*cranepm_program(), "merge", BRANCH], cwd=repo, text=True,
                               stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        assert waiting.stderr is not None
        line = waiting.stderr.readline()
        # The plant: no lock taken, which merges at once and prints no wait.
        assert f"merge of {BRANCH} waits" in line and "the merge of another branch is landing" in line
        assert waiting.poll() is None
        assert git(repo, "rev-parse", "main").strip() == before
    finally:
        os.close(fd)
    out, err = waiting.communicate(timeout=60)
    assert waiting.returncode == 0, err
    assert node(home, TASK)["status"] == "done"


@as_program  # its subject is a wait on a lock another holds, bounded by a timeout so a wait that never ends fails
def test_a_merge_gives_up_past_its_wait_naming_the_holder_and_merging_nothing(
        home: Path, repo: Path, worktree: Path) -> None:
    commit_file(worktree, "a.txt", "the work\n", f"feat({TASK}): the work")
    before, tip = git(repo, "rev-parse", "main").strip(), git(repo, "rev-parse", BRANCH).strip()
    fd = os.open(repo / ".git" / LOCK_NAME, os.O_RDWR | os.O_CREAT, 0o644)
    fcntl.flock(fd, fcntl.LOCK_EX)
    os.write(fd, b"the merge of another branch\n")
    try:
        # The plant: the deadline never read, so the merge waits on past it and the run times out.
        refused = subprocess.run([*cranepm_program(), "merge", BRANCH, "--wait", "1"], cwd=repo, text=True,
                                 capture_output=True, timeout=60)
        # The plant: the lock's file cleared by the merge that gave up, so later waiters cannot name the holder.
        assert (repo / ".git" / LOCK_NAME).read_text() == "the merge of another branch\n"
    finally:
        os.close(fd)
    assert refused.returncode == 1
    assert (f"merged nothing: the merge of {BRANCH} gave up after 1 s: the merge of another branch is still landing"
            in refused.stderr)
    assert git(repo, "rev-parse", "main").strip() == before
    assert git(repo, "rev-parse", BRANCH).strip() == tip
    assert worktree.is_dir()
    assert node(home, TASK)["status"] == "in_progress"


LOCK_PROBE = """import fcntl, os, sys
fd = os.open(sys.argv[1], os.O_RDWR)
try:
    fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    print("free")
except BlockingIOError:
    print("held")
"""


def test_the_worktree_and_the_branch_are_cleared_while_the_lock_is_held(
        repo: Path, worktree: Path, tmp_path: Path) -> None:
    # git runs the reference-transaction hook as it deletes the branch, the merge's last step; the probe tries
    # the lock then, and writes whether it was held.
    probe, seen = tmp_path / "probe.py", tmp_path / "seen.txt"
    probe.write_text(LOCK_PROBE)
    hook = repo / ".git" / "hooks" / "reference-transaction"
    hook.write_text(f'#!/bin/sh\n[ "$1" = committed ] || exit 0\n'
                    f'grep -q " 0\\{{40\\}} refs/heads/{BRANCH}$" || exit 0\n'
                    f'"{sys.executable}" "{probe}" "{repo / ".git" / LOCK_NAME}" >> "{seen}"\n')
    hook.chmod(0o755)
    commit_file(worktree, "a.txt", "the work\n", f"feat({TASK}): the work")
    landed = merge(repo)
    assert landed.returncode == 0, landed.stderr
    assert f"deleted the branch {BRANCH}" in landed.stdout
    # The plant: the worktree removed and the branch deleted after the lock is let go, so the next merge, woken,
    # runs beside them.
    assert seen.read_text() == "held\n"


OTHER = "worktree-v"
OTHER_TASK = "vzqq7f7r"  # Make slides, not started


def until(stream: Any, text: str) -> str:
    """The first line of `stream` holding `text`, read line by line; fails at the stream's end."""
    for line in stream:
        if text in line:
            return str(line)
    raise AssertionError(f"the stream ended before a line holding {text!r}")


@as_program  # its subject is two merges, each its own process, racing for one lock
def test_two_merges_started_at_once_both_land_in_turn(
        home: Path, repo: Path, worktree: Path, tmp_path: Path) -> None:
    gate = tmp_path / "gate"   # the check holds while this file exists, so the first merge holds the lock
    gate.write_text("")
    (repo / "Makefile").write_text(SCRATCH_MAKEFILE.replace("\t@test !", f"\t@while [ -e {gate} ]; do sleep 0.05; done; test !"))
    git(repo, "commit", "-qam", f"chore({PAPER}): a check that waits on the gate", "--no-verify")
    other = tmp_path / "worktrees" / "work-v"
    git(repo, "worktree", "add", "-q", "-b", OTHER, str(other), "main")
    commit_file(worktree, "a.txt", "a\n", f"feat({TASK}): the work")
    commit_file(other, "c.txt", "c\n", f"feat({OTHER_TASK}): other work")
    first = subprocess.Popen([*cranepm_program(), "merge", BRANCH], cwd=repo, text=True,
                             stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    second = None
    try:
        assert first.stderr is not None
        until(first.stderr, "running `make full`")   # the first holds the lock, its check held at the gate
        second = subprocess.Popen([*cranepm_program(), "merge", OTHER], cwd=repo, text=True,
                                  stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        assert second.stderr is not None
        waits = until(second.stderr, f"merge of {OTHER} waits")
        assert f"the merge of {BRANCH} (process {first.pid}," in waits
    finally:
        gate.unlink()
    _, first_err = first.communicate(timeout=120)
    _, second_err = second.communicate(timeout=120)
    # The plant: a merge that finds the lock held exits, so the second lands nothing.
    assert first.returncode == 0, first_err
    assert second.returncode == 0, second_err
    assert git(repo, "log", "-1", "--format=%s", "main").strip() == f"chore({OTHER_TASK}): merge Make slides"
    assert git(repo, "log", "-1", "--format=%s", "main^1").strip() == f"chore({TASK}): merge {TITLE}"
    assert node(home, TASK)["status"] == "done"
    assert node(home, OTHER_TASK)["status"] == "done"
    assert not worktree.exists() and not other.exists()


def test_a_merge_run_in_the_branchs_worktree_is_refused_so_main_names_the_check(
        repo: Path, worktree: Path) -> None:
    commit_file(worktree, FAIL, "x\n", f"feat({TASK}): the work")   # main's check fails on it
    commit_file(worktree, MARKER, marker_text(PAPER) + f'{CHECK_KEY} = "true"\n', f"feat({TASK}): a check of its own")
    refused = cli("merge", BRANCH, cwd=worktree)
    assert refused.returncode == 1
    assert "is in a worktree; run the merge in the main checkout" in refused.stderr
    assert worktree.is_dir()


def test_a_marker_naming_no_check_is_refused_with_the_key_to_add(repo: Path,
                                                                 worktree: Path) -> None:
    (repo / MARKER).write_text(marker_text(PAPER))
    refused = merge(repo)
    assert refused.returncode == 1
    assert f'names no check; add {CHECK_KEY} = "<command>"' in refused.stderr


@pytest.mark.parametrize("output, named", [
    ("x\nmake[1]: *** [test] Error 1\nmake: *** [full] Error 2\n", "make target `test`"),            # make 3.81
    ("x\nmake[1]: *** [Makefile:4: test] Error 1\nmake: *** [Makefile:2: full] Error 2\n", "make target `test`"),
    ("make full waits\nmake full gave up after 3 s\n", "its last line: make full gave up after 3 s"),
    ("", "no output"),
])
def test_the_failing_check_is_named_by_its_innermost_make_target_or_its_last_line(output: str, named: str) -> None:
    assert failing(output) == named


# Batches: several branches given land in batches, each checked once. The scratch Makefile counts each run of the
# place's check and of its exhaustive tier in a file of its own, outside the repository.
THIRD = "worktree-x"
THIRD_TASK = "s45tvwmk"  # Write draft, not started


@pytest.fixture()
def counted(repo: Path, tmp_path: Path) -> tuple[Path, Path]:
    """The place's check and its exhaustive tier, `make deep`, each adding a line to a file of its own as it runs;
    the two files."""
    checks, deep = tmp_path / "checks.txt", tmp_path / "deep.txt"
    (repo / "Makefile").write_text(SCRATCH_MAKEFILE.replace("full:\n", f"full:\n\t@echo run >> {checks}\n")
                                   + f"\ndeep:\n\t@echo run >> {deep}\n")
    (repo / MARKER).write_text(marker_text(PAPER) + f'{CHECK_KEY} = "make full"\n{EXHAUSTIVE_KEY} = "make deep"\n')
    git(repo, "commit", "-qam", f"chore({PAPER}): the check and the exhaustive tier count their runs", "--no-verify")
    return checks, deep


def runs(counter: Path) -> int:
    return len(counter.read_text().splitlines()) if counter.exists() else 0


def three(repo: Path, worktree: Path, tmp_path: Path, files: tuple[str, str, str] = ("a.txt", "c.txt", "d.txt"),
          texts: tuple[str, str, str] = ("a\n", "c\n", "d\n")) -> list[Path]:
    """The worktrees of BRANCH, OTHER and THIRD, each holding one commit of its task, writing `texts` to `files`."""
    trees = [worktree]
    for branch, name in ((OTHER, "work-v"), (THIRD, "work-x")):
        trees.append(tmp_path / "worktrees" / name)
        git(repo, "worktree", "add", "-q", "-b", branch, str(trees[-1]), "main").strip()
    for tree, task, name, text in zip(trees, (TASK, OTHER_TASK, THIRD_TASK), files, texts, strict=True):
        commit_file(tree, name, text, f"feat({task}): the work of {task}")
    return trees


def own_commits(repo: Path, merge_commit: str) -> list[str]:
    """The subjects of the commits a merge commit brings past its first parent: its branch's own alone."""
    return git(repo, "log", "--format=%s", f"{merge_commit}^1..{merge_commit}^2").strip().splitlines()


def test_a_batch_that_passes_lands_every_branch_with_one_check_each_closing_its_task(
        home: Path, repo: Path, worktree: Path, tmp_path: Path, counted: tuple[Path, Path]) -> None:
    trees = three(repo, worktree, tmp_path)
    commit_file(repo, "b.txt", "main's own\n", "chore(vzqq7f7r): elsewhere")   # main moved: each branch is rebased
    before = git(repo, "rev-parse", "main").strip()
    landed = cli("merge", BRANCH, OTHER, THIRD, cwd=repo)
    assert landed.returncode == 0, landed.stderr
    # The plants: each branch of the batch landed alone, which runs the check three times; the exhaustive tier never
    # run.
    assert runs(counted[0]) == 1
    assert runs(counted[1]) == 1   # the exhaustive tier, once after the run's landings
    merges = git(repo, "rev-list", "--first-parent", "--reverse", f"{before}..main").split()
    assert [git(repo, "log", "-1", "--format=%s", m).strip() for m in merges] == [
        f"chore({TASK}): merge {TITLE}", f"chore({OTHER_TASK}): merge Make slides",
        f"chore({THIRD_TASK}): merge Write draft"]
    # Each merge commit brings its own branch's commit alone, the branch rebased onto main, never onto another.
    assert [own_commits(repo, m) for m in merges] == [[f"feat({t}): the work of {t}"]
                                                      for t in (TASK, OTHER_TASK, THIRD_TASK)]
    assert all(node(home, t)["status"] == "done" for t in (TASK, OTHER_TASK, THIRD_TASK))
    # git commit-tree runs no commit-msg hook, which a single landing's git merge runs: each batch merge commit's
    # message passes the check that hook makes.
    for m in merges:
        message = tmp_path / f"{m}.txt"
        message.write_text(git(repo, "log", "-1", "--format=%B", m))
        checked = cli("check-commit", message, cwd=repo)
        assert checked.returncode == 0, checked.stderr
    assert not any(tree.exists() for tree in trees)
    assert git(repo, "branch", "--list", BRANCH, OTHER, THIRD).strip() == ""
    report = cli("report", TASK, "--base", before, cwd=repo)
    assert report.returncode == 0, report.stderr
    # The plant: the record written nowhere the report reads, so LANDINGS is missing.
    assert f"landed as {merges[0][:12]} in the batch of 3, {BRANCH}, {OTHER}, {THIRD}" in report.stdout
    assert "the exhaustive tier, `make deep`, passed once on " in report.stdout


def test_a_failing_branch_is_found_by_splitting_the_batch_and_the_rest_land(
        home: Path, repo: Path, worktree: Path, tmp_path: Path, counted: tuple[Path, Path]) -> None:
    trees = three(repo, worktree, tmp_path, files=("a.txt", FAIL, "d.txt"))   # OTHER breaks the check
    before = git(repo, "rev-parse", "main").strip()
    refused = cli("merge", BRANCH, OTHER, THIRD, cwd=repo)
    assert refused.returncode == 1
    # The batch of 3 fails; its halves: BRANCH alone passes; OTHER and THIRD fail; OTHER alone fails; THIRD passes.
    # The plant: no split, which lands nothing past the failing batch.
    assert runs(counted[0]) == 5
    merges = git(repo, "rev-list", "--first-parent", "--reverse", f"{before}..main").split()
    assert [own_commits(repo, m) for m in merges] == [[f"feat({TASK}): the work of {TASK}"],
                                                      [f"feat({THIRD_TASK}): the work of {THIRD_TASK}"]]
    assert node(home, TASK)["status"] == "done" and node(home, THIRD_TASK)["status"] == "done"
    assert node(home, OTHER_TASK)["status"] == "in_progress"
    assert trees[1].is_dir() and not trees[0].exists() and not trees[2].exists()
    assert git(trees[1], "status", "--porcelain").strip() == ""
    assert git(trees[1], "symbolic-ref", "--short", "HEAD").strip() == OTHER   # its branch checked out again
    assert f"did not land {OTHER}: merged nothing: `make full` failed on {OTHER}" in refused.stdout
    assert "did not land every branch" in refused.stderr
    report = cli("report", OTHER_TASK, cwd=trees[1])
    assert report.returncode == 0, report.stderr
    assert (f"in the batch of 3, {BRANCH}, {OTHER}, {THIRD}, `make full` failed at make target `test`; the batch "
            "was split") in report.stdout
    assert f"did not land: merged nothing: `make full` failed on {OTHER}" in report.stdout


def test_a_conflicting_branch_waits_for_the_next_batch_and_is_tried_alone(
        home: Path, repo: Path, worktree: Path, tmp_path: Path, counted: tuple[Path, Path]) -> None:
    trees = three(repo, worktree, tmp_path, files=("a.txt", "a.txt", "d.txt"), texts=("a\n", "v\n", "d\n"))
    before = git(repo, "rev-parse", "main").strip()
    other_tip = git(repo, "rev-parse", OTHER).strip()
    refused = cli("merge", BRANCH, OTHER, THIRD, cwd=repo)
    assert refused.returncode == 1
    # The plant: every pair read as merging cleanly, so OTHER joins the batch and waits on the scratch branch, never
    # on its pair, and its record names no conflict with BRANCH.
    assert runs(counted[0]) == 1   # BRANCH and THIRD, one batch; OTHER alone stops at its rebase, before a check
    merges = git(repo, "rev-list", "--first-parent", "--reverse", f"{before}..main").split()
    assert [own_commits(repo, m) for m in merges] == [[f"feat({TASK}): the work of {TASK}"],
                                                      [f"feat({THIRD_TASK}): the work of {THIRD_TASK}"]]
    assert f"did not land {OTHER}: merged nothing: {OTHER} does not rebase onto main: conflicts in a.txt" in \
        refused.stdout
    assert git(repo, "rev-parse", OTHER).strip() == other_tip and trees[1].is_dir()
    report = cli("report", OTHER_TASK, cwd=trees[1])
    assert f"waited for the next batch: it conflicts with {BRANCH} in a.txt" in report.stdout
    assert "tried alone: it conflicts with main" in report.stdout


def test_one_branch_lands_as_ever_and_runs_no_exhaustive_tier(
        home: Path, repo: Path, worktree: Path, counted: tuple[Path, Path]) -> None:
    commit_file(worktree, "a.txt", "the work\n", f"feat({TASK}): the work")
    landed = merge(repo)
    assert landed.returncode == 0, landed.stderr
    # The plant: one branch run as a batch, which other tests of a single branch find by its output.
    assert (runs(counted[0]), runs(counted[1])) == (1, 0)
    assert git_result(repo, "notes", "--ref=landings", "show", "main").returncode != 0   # no landing record


@pytest.mark.parametrize("args, said", [
    ((BRANCH, OTHER, "--task", TASK), "--task names the task of one branch"),
    ((BRANCH, BRANCH), f"{BRANCH} is given twice"),
])
def test_a_run_of_several_branches_refuses_a_task_given_or_a_branch_given_twice(
        repo: Path, worktree: Path, args: tuple[str, ...], said: str) -> None:
    commit_file(worktree, "a.txt", "the work\n", f"feat({TASK}): the work")
    before = git(repo, "rev-parse", "main").strip()
    refused = cli("merge", *args, cwd=repo)
    assert refused.returncode == 1
    assert said in refused.stderr
    assert git(repo, "rev-parse", "main").strip() == before


# The changelog: this repository's .gitattributes merges CHANGELOG.md by union, so two branches' entries, each added
# at the same place under Unreleased, land together; where union would join them, keeping a line both add once or a
# line both edit both ways, the landing is refused.
CHANGELOG = "CHANGELOG.md"
ATTRIBUTES = ".gitattributes"
ADDED = "### Added\n\n"
OLDER = "- An older entry.\n"
RELEASED = "## [2026.11.2.1] - 2026-11-02\n"
Edits = dict[str, tuple[str, str]]   # each branch's edit of the changelog: the text it replaces, and with what


def adding(first: str, second: str) -> Edits:
    """BRANCH adding `first` and OTHER `second`, each at the top of Unreleased's ### Added."""
    return {BRANCH: (ADDED, ADDED + first), OTHER: (ADDED, ADDED + second)}


ENTRIES = adding("- **The first thing.** It is added by the first branch, on a line that wraps\n  onto a second.\n",
                 "- **The second thing.** It is added by the second branch, also wrapped\n  across two lines.\n")
SHARED_TAIL = adding("- **The first thing.** It is added by the first branch, and its last line\n  is the same.\n",
                     "- **The second thing.** It is added by the second branch, and its last line\n  is the same.\n")
REWRITTEN = {BRANCH: (OLDER, "- An older entry, rewritten by the first branch.\n"),
             OTHER: (OLDER, "- An older entry, rewritten by the second branch.\n")}
SHARED_HEADING = {BRANCH: (RELEASED, "### Fixed\n\n- The first fix.\n\n" + RELEASED),
                  OTHER: (RELEASED, "### Fixed\n\n- The second fix.\n\n" + RELEASED)}


def changelogs(repo: Path, worktree: Path, tmp_path: Path, edits: Edits) -> None:
    """Main holding this repository's .gitattributes and a changelog in its form; BRANCH and OTHER each committing
    its edit of it."""
    repository_copy(repo, [ATTRIBUTES])
    (repo / CHANGELOG).write_text(f"# Changelog\n\n{UNRELEASED}\n\n{ADDED}{OLDER}\n{RELEASED}\n- Released.\n")
    git(repo, "add", ATTRIBUTES, CHANGELOG).strip()
    git(repo, "commit", "-q", "--no-verify", "-m", f"chore({PAPER}): a changelog").strip()
    git(worktree, "merge", "-q", "--ff-only", "main").strip()   # BRANCH starts from the changelog, as OTHER does
    other = tmp_path / "worktrees" / "work-v"
    git(repo, "worktree", "add", "-q", "-b", OTHER, str(other), "main").strip()
    for tree, task, branch in ((worktree, TASK, BRANCH), (other, OTHER_TASK, OTHER)):
        text = (tree / CHANGELOG).read_text().replace(*edits[branch], 1)
        commit_file(tree, CHANGELOG, text, f"docs({task}): the changelog names {task}'s work")


def test_two_branches_each_adding_a_changelog_entry_land_in_one_batch_with_both(
        home: Path, repo: Path, worktree: Path, tmp_path: Path) -> None:
    changelogs(repo, worktree, tmp_path, ENTRIES)
    before = git(repo, "rev-parse", "main").strip()
    landed = cli("merge", BRANCH, OTHER, cwd=repo)
    # The plant: ATTRIBUTES without its union line, so OTHER conflicts with BRANCH, waits, and does not rebase.
    assert landed.returncode == 0, landed.stderr
    assert len(git(repo, "rev-list", "--first-parent", f"{before}..main").split()) == 2
    landed_notes = notes(git(repo, "show", f"main:{CHANGELOG}"), "0.1.0")
    assert all(edit[1].removeprefix(ADDED) in landed_notes for edit in ENTRIES.values())
    report = cli("report", TASK, "--base", before, cwd=repo)
    assert f"in the batch of 2, {BRANCH}, {OTHER}" in report.stdout


# A line both branches add is kept once, a shared heading's as a shared tail's, and a line both edit is kept both ways.
@pytest.mark.parametrize("edits", [SHARED_TAIL, REWRITTEN, SHARED_HEADING],
                         ids=["shared-tail", "rewritten", "shared-heading"])
def test_a_branch_union_would_join_with_main_is_refused_and_stands_as_it_was(
        home: Path, repo: Path, worktree: Path, tmp_path: Path, edits: Edits) -> None:
    changelogs(repo, worktree, tmp_path, edits)
    assert merge(repo).returncode == 0   # BRANCH lands alone
    before, tip = git(repo, "rev-parse", "main").strip(), git(repo, "rev-parse", OTHER).strip()
    refused = cli("merge", OTHER, cwd=repo)
    # The plant: `joined` finding nothing, so OTHER lands with BRANCH's entry losing its last line, or both rewrites.
    assert refused.returncode == 1, refused.stdout
    assert f"merged nothing: {OTHER} rebases onto main only by joining lines both change at one place, in " \
           f"{CHANGELOG}" in refused.stderr
    assert git(repo, "rev-parse", "main").strip() == before
    assert git(repo, "rev-parse", OTHER).strip() == tip   # the rebase undone
    assert git(tmp_path / "worktrees" / "work-v", "status", "--porcelain").strip() == ""
    assert edits[BRANCH][1] in git(repo, "show", f"main:{CHANGELOG}")


def test_a_branch_union_would_join_with_another_waits_and_is_refused_and_the_rest_land(
        home: Path, repo: Path, worktree: Path, tmp_path: Path) -> None:
    changelogs(repo, worktree, tmp_path, SHARED_TAIL)
    before, tip = git(repo, "rev-parse", "main").strip(), git(repo, "rev-parse", OTHER).strip()
    run = cli("merge", BRANCH, OTHER, cwd=repo)
    # The plant: `conflicts` counting no joined path, so the two land in one batch, BRANCH's entry losing its last
    # line.
    assert run.returncode == 1
    assert f"merged {BRANCH} into main" in run.stdout
    assert f"did not land {OTHER}: merged nothing: {OTHER} rebases onto main only by joining" in run.stdout
    assert git(repo, "show", f"main:{CHANGELOG}").count(SHARED_TAIL[BRANCH][1]) == 1
    assert git(repo, "rev-parse", OTHER).strip() == tip
    report = cli("report", OTHER_TASK, "--base", before, cwd=tmp_path / "worktrees" / "work-v")
    assert f"waited for the next batch: it conflicts with {BRANCH} in {CHANGELOG}" in report.stdout
