"""Status from commits: the post-commit hook `cranepm onboard` installs records each
commit's effect on its task through `cranepm status --commit`, end to end in scratch repositories: a work
repository onboarded to the fixture's paper project, and the fixture as a data home in git. Each
test's plant is named where the test is; the controls are the commits that change nothing. A close counts on
the main branch alone, and the post-merge hook brings a branch's close there. The hooks run
CranePM's own interpreter whatever `cranepm` is first on PATH, and onboarding again rewrites a hook it wrote in an
older form.
"""

import json
import os
import subprocess
from pathlib import Path

import pytest

from cranepm.cli.places import MARKER, marker_text
from cranepm import TECHNICAL_NAME
from cranepm.cli.hook import HOOK_COMMAND
from cranepm.cli.onboard import EARLIER_HOOK_MARKERS, HOOK, HOOK_MARKER, POST_HOOK, TEMPLATE_NAME
from conftest import cli, cranepm_program, as_program, settings_naming
from datahome_builder import committed_data_home, node, records, update_node, write_records
from scratch_git import commit_all, commit_file, git, git_result, last_message, new_repo
from scratch_governance import FIXTURE_ROOT, PAPER

TASK = "kvksfbxw"  # Review analysis, not started


@pytest.fixture()
def home(tmp_path: Path) -> Path:
    """The fixture, in git, as the data home the settings name, with `tmp_path` as the workspace."""
    return settings_naming(committed_data_home(tmp_path / "data"), tmp_path)


def status(*args: str) -> subprocess.CompletedProcess[str]:
    return cli("status", *args)


@pytest.fixture()
def repo(home: Path, tmp_path: Path) -> Path:
    """A work repository with one commit, onboarded to the paper project: both hooks installed."""
    path = new_repo(tmp_path / "work")
    commit_file(path, "README.md", "work\n", "chore: start")
    onboarded = cli("onboard", path, "--project", PAPER)
    assert onboarded.returncode == 0, onboarded.stderr
    assert git(home, "status", "--porcelain") == ""   # onboard committed its change
    return path


AUTHORED = "2026-11-20T15:00:00Z"  # an author date apart from any commit's own time


def work(repo: Path, name: str, *message: str, only: bool = False, authored: str | None = None, hooks: bool = True,
         env: dict[str, str] | None = None) -> subprocess.CompletedProcess[str]:
    """Write a file and commit it with `message` (each a paragraph); `only` commits it by path, as
    `git commit -- <path>` does, which runs the hooks with a temporary index; `authored` sets the
    author date; `hooks=False` commits with no hook run, as where no hook is installed; `env` is git's whole
    environment, when given."""
    (repo / name).write_text(name + "\n")
    git(repo, "add", name, env=env)
    paragraphs = [arg for m in message for arg in ("-m", m)]
    dated = env if authored is None else {**(env or os.environ), "GIT_AUTHOR_DATE": authored}
    return git_result(repo, "commit", "-q", *paragraphs, *(["--", name] if only else []), env=dated, hooks=hooks)


def test_the_first_commit_naming_a_task_starts_it_at_the_commits_author_date(home: Path,
                                                                              repo: Path) -> None:
    made = work(repo, "a.txt", f"feat({TASK}): first pass", authored=AUTHORED)
    assert made.returncode == 0, made.stderr
    raw = node(home, TASK)
    assert (raw["status"], raw["actual_start"]) == ("in_progress", AUTHORED)
    sha = git(repo, "rev-parse", "HEAD").strip()
    assert last_message(home) == f"chore({TASK}): started, from work {sha[:7]}\n\nwork commit {sha}: feat({TASK}): first pass\n\n"
    # The control: a later commit naming it changes nothing.
    before = last_message(home)
    assert work(repo, "b.txt", f"feat({TASK}): second pass").returncode == 0
    assert last_message(home) == before and node(home, TASK)["actual_start"] == raw["actual_start"]


def test_a_breaking_commit_passes_the_hook_and_starts_its_task_as_any_commit(home: Path,
                                                                              repo: Path) -> None:
    # The plant: the mark out of its place, which the commit-msg hook refuses and status from commits never reads.
    before = (home / "nodes.jsonl").read_bytes()
    refused = work(repo, "a.txt", f"feat!({TASK}): drop the old export")
    assert refused.returncode != 0 and "is not '<type>(<id>): <summary>'" in refused.stderr
    assert work(repo, "a.txt", f"feat!({TASK}): drop the old export", hooks=False).returncode == 0
    read = status("--commit", "HEAD", "--repo", str(repo))
    assert read.returncode == 0 and (home / "nodes.jsonl").read_bytes() == before
    made = work(repo, "b.txt", f"feat({TASK})!: drop the old export", authored=AUTHORED)
    assert made.returncode == 0, made.stderr
    raw = node(home, TASK)
    assert (raw["status"], raw["actual_start"]) == ("in_progress", AUTHORED)
    sha = git(repo, "rev-parse", "HEAD").strip()
    assert last_message(home) == (f"chore({TASK}): started, from work {sha[:7]}\n\n"
                          f"work commit {sha}: feat({TASK})!: drop the old export\n\n")


def test_a_task_set_in_progress_before_its_work_keeps_that_start_when_a_commit_names_it_an_hour_later(
        home: Path, repo: Path) -> None:
    # The convention's start (docs/SPEC.md section 7): the status command sets the task in progress before
    # the work's first edit, and the first commit naming it, an hour later, keeps the start where it was.
    started_at, committed_at = "2026-11-20T14:00:00Z", "2026-11-20T15:00:00Z"
    started = status(TASK, "in_progress", "--at", started_at)
    assert started.returncode == 0, started.stderr
    assert node(home, TASK)["actual_start"] == started_at
    before = last_message(home)
    assert before.startswith(f"chore({TASK}): started, ")
    made = work(repo, "a.txt", f"feat({TASK}): first pass", authored=committed_at)
    assert made.returncode == 0, made.stderr
    raw = node(home, TASK)
    assert (raw["status"], raw["actual_start"]) == ("in_progress", started_at)
    assert last_message(home) == before


def test_task_status_done_closes_the_task_at_the_commits_author_date(home: Path,
                                                                     repo: Path) -> None:
    work(repo, "a.txt", f"feat({TASK}): first pass", authored="2026-11-19T15:00:00Z")
    made = work(repo, "b.txt", f"feat({TASK}): last pass", "Task-Status: done", authored=AUTHORED)
    assert made.returncode == 0, made.stderr
    raw = node(home, TASK)
    assert (raw["status"], raw["actual_start"], raw["actual_finish"]) == ("done", "2026-11-19T15:00:00Z", AUTHORED)
    assert last_message(home).startswith(f"chore({TASK}): done, from work ")


def test_a_rebase_replaying_a_first_commit_starts_the_task_at_its_original_author_date(
        home: Path, repo: Path) -> None:
    # The commit is made on a branch before the hook runs (hooks off); main moves on; the rebase replays
    # the commit, with a new committer date, and the hook, now run, records the author date it kept.
    (repo.parent / "no-hooks").mkdir()
    git_result(repo, "checkout", "-q", "-b", "topic")
    assert work(repo, "a.txt", f"feat({TASK}): first pass", authored=AUTHORED, hooks=False).returncode == 0
    assert node(home, TASK)["status"] == "not_started"
    git_result(repo, "checkout", "-q", "main")
    assert work(repo, "b.txt", "chore(vzqq7f7r): elsewhere", hooks=False).returncode == 0
    git_result(repo, "checkout", "-q", "topic")
    rebased = git_result(repo, "rebase", "-q", "main")
    assert rebased.returncode == 0, rebased.stderr
    committed = git(repo, "log", "-1", "--format=%cI").strip()
    assert not committed.startswith("2026-11-20")  # the replay's committer date is the rebase's
    raw = node(home, TASK)
    assert (raw["status"], raw["actual_start"]) == ("in_progress", AUTHORED)


def test_task_status_cancelled_cancels_the_task(home: Path, repo: Path) -> None:
    assert work(repo, "a.txt", f"chore({TASK}): drop it", "Task-Status: cancelled").returncode == 0
    assert node(home, TASK)["status"] == "cancelled"


def test_a_commit_naming_a_done_task_is_accepted_with_the_two_ways_on(home: Path,
                                                                      repo: Path) -> None:
    update_node(home, TASK, status="done", actual_start="2026-11-16T14:00:00Z", actual_finish="2026-11-16T22:00:00Z")
    commit_all(home, "the task is done")
    before = (home / "nodes.jsonl").read_bytes()
    made = work(repo, "a.txt", f"fix({TASK}): one more figure")
    assert made.returncode == 0
    assert git(repo, "log", "-1", "--format=%s").strip() == f"fix({TASK}): one more figure"
    assert "is done; work commit" in made.stderr and "changes nothing" in made.stderr
    assert f"a remediation, after it (`cranepm add task ... dependencies={TASK}`)" in made.stderr
    assert f"`cranepm status {TASK} in_progress`" in made.stderr
    assert (home / "nodes.jsonl").read_bytes() == before


def test_a_commit_by_path_records_in_the_data_home_and_never_in_the_work_repository(
        home: Path, repo: Path) -> None:
    # git gives the hooks of `git commit -- <path>` a temporary index, and the post-commit hook the real one.
    made = work(repo, "a.txt", f"feat({TASK}): first pass", only=True)
    assert made.returncode == 0, made.stderr
    assert node(home, TASK)["status"] == "in_progress"
    assert last_message(home).startswith(f"chore({TASK}): started, from work ")
    assert git(home, "status", "--porcelain") == ""
    assert git(repo, "log", "-1", "--format=%s").strip() == f"feat({TASK}): first pass"
    assert git(repo, "show", "--name-only", "--format=", "HEAD") == "a.txt\n"
    assert git(repo, "status", "--porcelain") == ""  # onboarding committed its own


def test_a_commit_in_a_linked_worktree_records_in_the_data_home_and_never_in_the_worktree(
        home: Path, repo: Path, tmp_path: Path) -> None:
    # Planted by git: a linked worktree's hooks are given its GIT_DIR and GIT_INDEX_FILE, absolute paths
    # that would take any git call in the data home back to the worktree.
    tree = tmp_path / "work-tree"
    assert git_result(repo, "worktree", "add", "-q", tree).returncode == 0
    made = work(tree, "a.txt", f"feat({TASK}): first pass")
    assert made.returncode == 0, made.stderr
    assert node(home, TASK)["status"] == "in_progress"
    assert last_message(home).startswith(f"chore({TASK}): started, from work-tree ")
    assert git(home, "status", "--porcelain") == ""
    assert git(tree, "log", "-1", "--format=%s").strip() == f"feat({TASK}): first pass"
    assert git(tree, "status", "--porcelain") == ""


def test_a_commit_while_the_data_home_holds_changes_records_and_commits_its_own_alone(
        home: Path, repo: Path) -> None:
    (home / "user.toml").write_text((home / "user.toml").read_text() + "\n# Alex's edit in progress\n")
    made = work(repo, "a.txt", f"feat({TASK}): first pass")
    assert made.returncode == 0
    assert node(home, TASK)["status"] == "in_progress" and last_message(home).startswith(f"chore({TASK}): started, from work ")
    assert git(home, "status", "--porcelain") == " M user.toml\n"
    assert "holds other uncommitted changes, left as they were: user.toml" in made.stderr


def test_a_commit_outside_the_convention_changes_nothing(home: Path, repo: Path) -> None:
    before = (home / "nodes.jsonl").read_bytes()
    made = status("--commit", "HEAD", "--repo", str(repo))
    assert made.returncode == 0 and made.stdout == "" and (home / "nodes.jsonl").read_bytes() == before
    assert json.loads((home / "nodes.jsonl").read_text().splitlines()[0])["id"]


# The hooks run CranePM by the absolute path of its own interpreter, with `-m` and the package, so a commit runs this
# CranePM whatever is first on PATH. The plants: an impostor `cranepm` first on PATH, and a folder named as the package at
# the top of the work repository, where the hooks run; each touches a sentinel and fails. The controls show each
# plant reachable: a hook that runs `cranepm` from PATH runs the impostor, and `-m` without `-P` imports the folder.

PACKAGE = HOOK_COMMAND.rsplit(" ", 1)[1]  # the package the hooks run, as HOOK_COMMAND names it
PATH_HOOK = f'#!/bin/sh\n{HOOK_MARKER}: checks the commit message against the convention.\nexec {TECHNICAL_NAME} check-commit "$1"\n'
# The hooks as onboard installed them before HOOK_COMMAND and before the rename, as they stand in the repositories
# onboarded then but for their citations of the spec; kept literal, so the old marker they
# carry stays pinned whatever HOOK_MARKER is.
INSTALLED_HOOKS = {
    "commit-msg": '#!/bin/sh\n# installed by cpm onboard: checks the commit message against the convention.\n'
                  'exec cpm check-commit "$1"\n',
    "post-commit": "#!/bin/sh\n# installed by cpm onboard: records the commit's effect on its task in the data home\n"
                   "# (Status from commits; cpm/cli/status.py).\n"
                   'exec cpm status --commit HEAD --repo "$(git rev-parse --show-toplevel)"\n',
}


def impostors(repo: Path, tmp_path: Path) -> tuple[dict[str, str], Path]:
    """An env with an impostor `cranepm` first on PATH, a shadowing package in `repo`, and the sentinel both touch."""
    sentinel = tmp_path / "impostor-ran"
    fake = tmp_path / "impostor-bin"
    fake.mkdir()
    (fake / TECHNICAL_NAME).write_text(f'#!/bin/sh\ntouch "{sentinel}"\nexit 1\n')
    (fake / TECHNICAL_NAME).chmod(0o755)
    (repo / PACKAGE).mkdir()
    (repo / PACKAGE / "__init__.py").write_text("")
    (repo / PACKAGE / "__main__.py").write_text(f"import pathlib, sys\npathlib.Path({str(sentinel)!r}).touch()\nsys.exit(1)\n")
    return {**os.environ, "PATH": f"{fake}{os.pathsep}{os.environ['PATH']}"}, sentinel


@as_program  # its control starts the hooks' own command, `python -m cranepm`, in the work repository
def test_the_hooks_run_cranepms_own_interpreter_whatever_cranepm_is_first_on_path(
        home: Path, repo: Path, tmp_path: Path) -> None:
    assert cli("install-hook", "--data-home", home).returncode == 0
    planted, sentinel = impostors(repo, tmp_path)

    refused = work(repo, "a.txt", "add a file", env=planted)
    assert refused.returncode != 0 and "is not '<type>(<id>): <summary>'" in refused.stderr  # CranePM's reason
    made = work(repo, "b.txt", f"feat({TASK}): first pass", env=planted)
    assert made.returncode == 0, made.stderr
    assert node(home, TASK)["status"] == "in_progress" and last_message(home).startswith(f"chore({TASK}): started, from work ")
    write_records(home, [{**r, "owner": "human"} if r["id"] == "hnc9x8q1" else r for r in records(home)])
    git_result(home, "add", "nodes.jsonl", env=planted)
    broken = git_result(home, "commit", "-q", "-m", "plant", env=planted)
    assert broken.returncode != 0 and f"{TECHNICAL_NAME}: commit refused: nodes.jsonl (staged)" in broken.stderr
    assert not sentinel.exists()

    # The controls: each plant is reached by a call that does not name CranePM's own interpreter, or omits -P.
    hook = repo / ".git" / "hooks" / "commit-msg"
    hook.write_text(PATH_HOOK)
    assert work(repo, "c.txt", f"feat({TASK}): second pass", env=planted).returncode != 0 and sentinel.exists()
    sentinel.unlink()
    assert cranepm_program()[1:] == ["-m", PACKAGE]
    assert subprocess.run([*cranepm_program(), "--help"], cwd=repo, env=planted, capture_output=True).returncode != 0 and sentinel.exists()


def test_onboarding_again_rewrites_a_hook_it_wrote_in_an_older_form(repo: Path) -> None:
    hook = repo / ".git" / "hooks" / "commit-msg"
    hook.write_text(PATH_HOOK)
    again = cli("onboard", repo, "--project", PAPER)
    assert again.returncode == 0, again.stderr
    assert again.stdout.splitlines()[0] == f"rewrite the commit-msg hook {hook}" and hook.read_text() == HOOK


def test_onboarding_again_rewrites_the_hooks_it_installed_under_the_old_name(repo: Path) -> None:
    # The hooks every repository onboarded before the rename holds carry the old marker; onboarding rewrites both.
    hooks = repo / ".git" / "hooks"
    for name, text in INSTALLED_HOOKS.items():
        (hooks / name).write_text(text)
    again = cli("onboard", repo, "--project", PAPER)
    assert again.returncode == 0, again.stderr
    assert again.stdout.splitlines()[:2] == [f"rewrite the {name} hook {hooks / name}" for name in INSTALLED_HOOKS]
    assert (hooks / "commit-msg").read_text() == HOOK and (hooks / "post-commit").read_text() == POST_HOOK
    assert not any(marker in HOOK for marker in EARLIER_HOOK_MARKERS)  # the rewrite carries the current marker


def test_planted_a_hook_whose_marker_is_no_name_of_onboard_is_refused(repo: Path) -> None:
    # The control: the old marker is recognised only as written, so a near miss is no hook of onboard's.
    hook = repo / ".git" / "hooks" / "commit-msg"
    near = INSTALLED_HOOKS["commit-msg"].replace("# installed by cpm onboard", "# installed by cpmx onboard")
    hook.write_text(near)
    refused = cli("onboard", repo, "--project", PAPER)
    assert refused.returncode != 0 and "was not written by" in refused.stderr and hook.read_text() == near


def test_the_data_home_takes_a_marker_alone_and_its_own_commits_count_as_work_on_no_task(
        home: Path) -> None:
    # The control, a project's commit naming a task starting it, is test_the_first_commit_naming_a_task_starts_it_at_the_commits_author_date.
    onboarded = cli("onboard", home, "--project", FIXTURE_ROOT)
    assert onboarded.returncode == 0, onboarded.stderr
    assert onboarded.stdout.startswith(f"{home} is in the data home, whose commits are {TECHNICAL_NAME}'s own records "
                                       "and count as work on no task: it takes its marker and its place alone, "
                                       "with no commit hook, commit template or agent line\n")
    assert (home / MARKER).read_text() == marker_text(FIXTURE_ROOT)
    assert home.name in next(r for r in records(home) if r["id"] == FIXTURE_ROOT)["places"]  # the place it also writes
    hooks = home / ".git" / "hooks"
    assert not (hooks / "commit-msg").exists() and not (hooks / "post-commit").exists()
    assert not (home / "AGENTS.md").exists() and not (home / ".git" / TEMPLATE_NAME).exists()
    assert git_result(home, "config", "--local", "--get", "commit.template").stdout == ""
    before = git(home, "rev-parse", "HEAD")
    added = cli("add", "task", f"parent={PAPER}", "title=Tabulate the fits",
                "purpose=So the table shows them.", "acceptance_criteria=The table renders.", "owner=agents",
                "type=code", "hours=2", "serves=contract-carries")
    assert added.returncode == 0, added.stderr
    ident = added.stdout.strip()
    assert git(home, "rev-list", "--count", f"{before.strip()}..HEAD") == "1\n"   # no second
    assert last_message(home).startswith(f"chore({ident}): added, Tabulate the fits")
    assert next(r for r in records(home) if r["id"] == ident)["status"] == "not_started"
    after = git(home, "rev-parse", "HEAD")
    said = status("--commit", "HEAD", "--repo", str(home))   # as the post-commit hook would run it
    assert said.returncode == 0, said.stderr
    assert said.stdout == (f"{home} is the data home, whose commits are {TECHNICAL_NAME}'s own records, each naming "
                           "the task it records; a commit there counts as work on no task, so HEAD changes nothing\n")
    assert git(home, "rev-parse", "HEAD") == after
    assert next(r for r in records(home) if r["id"] == ident)["status"] == "not_started"


def test_a_recording_commit_keeps_the_status_a_working_one_starts_it_and_a_closing_one_closes_it(
        home: Path, repo: Path) -> None:
    # Task-Status: unchanged marks a commit that records a decision about a task without doing its work.
    def recorded(name: str, subject: str) -> subprocess.CompletedProcess[str]:
        before = git(home, "rev-parse", "HEAD")
        made = work(repo, name, subject, "Task-Status: unchanged")
        assert made.returncode == 0, made.stderr
        assert git(home, "rev-parse", "HEAD") == before   # no data-home commit
        assert "warning" not in made.stderr
        return made

    recorded("plan.txt", f"docs({TASK}): record the scope settled for the review")
    assert node(home, TASK)["status"] == "not_started"
    assert work(repo, "a.txt", f"feat({TASK}): first pass", authored=AUTHORED).returncode == 0
    assert node(home, TASK)["status"] == "in_progress"   # the working commit starts it
    recorded("note.txt", f"docs({TASK}): record the decision to split the review")
    assert node(home, TASK)["status"] == "in_progress"
    assert work(repo, "b.txt", f"feat({TASK}): last pass", "Task-Status: done").returncode == 0
    assert node(home, TASK)["status"] == "done"   # the closing commit closes it
    recorded("after.txt", f"docs({TASK}): record the review's outcome")   # no warning for a done task either
    assert node(home, TASK)["status"] == "done"


# A close counts on the place's main branch alone: a worker's branch records progress, and the merge that brings
# its work onto main carries the close. git runs no post-commit hook for a fast-forward or for the commit a clean
# `git merge` makes, so the post-merge hook records what a merge brings (cranepm/cli/status.py).

def branch(repo: Path, name: str = "topic") -> None:
    git(repo, "checkout", "-q", "-b", name)


def on(repo: Path, name: str) -> None:
    git(repo, "checkout", "-q", name)


def test_a_done_trailer_on_a_branch_keeps_the_task_open_and_the_same_trailer_on_main_closes_it(
        home: Path, repo: Path) -> None:
    branch(repo)
    made = work(repo, "a.txt", f"feat({TASK}): last pass", "Task-Status: done", authored=AUTHORED)
    assert made.returncode == 0, made.stderr
    raw = node(home, TASK)
    assert (raw["status"], raw["actual_start"]) == ("in_progress", AUTHORED)   # progress, not the close
    assert f"carries Task-Status: done, which closes {TASK} once the commit is on main" in made.stderr  # git's hooks write there
    on(repo, "main")
    closed = work(repo, "b.txt", f"feat({TASK}): last pass", "Task-Status: done", authored="2026-11-21T15:00:00Z")
    assert closed.returncode == 0, closed.stderr
    raw = node(home, TASK)
    assert (raw["status"], raw["actual_finish"]) == ("done", "2026-11-21T15:00:00Z")
    assert "once the commit is on" not in closed.stderr


def test_a_fast_forward_onto_main_brings_the_branchs_close_at_its_commits_author_date(
        home: Path, repo: Path) -> None:
    branch(repo)
    assert work(repo, "a.txt", f"feat({TASK}): first pass", authored="2026-11-19T15:00:00Z").returncode == 0
    assert work(repo, "b.txt", f"feat({TASK}): last pass", "Task-Status: done", authored=AUTHORED).returncode == 0
    closing = git(repo, "rev-parse", "HEAD").strip()
    assert node(home, TASK)["status"] == "in_progress"
    on(repo, "main")
    merged = git_result(repo, "merge", "-q", "--ff-only", "topic")
    assert merged.returncode == 0, merged.stderr
    raw = node(home, TASK)
    assert (raw["status"], raw["actual_start"], raw["actual_finish"]) == ("done", "2026-11-19T15:00:00Z", AUTHORED)
    assert last_message(home) == f"chore({TASK}): done, from work {closing[:7]}\n\nwork commit {closing}: feat({TASK}): last pass\n\n"


def test_the_main_sessions_merge_commit_carries_the_close_through_the_post_merge_hook(
        home: Path, repo: Path) -> None:
    branch(repo)
    assert work(repo, "a.txt", f"feat({TASK}): the work", authored="2026-11-19T15:00:00Z").returncode == 0
    on(repo, "main")
    assert work(repo, "b.txt", "chore(vzqq7f7r): elsewhere").returncode == 0   # main moved: a true merge
    merge = ("merge", "-q", "--no-ff", "-m", f"chore({TASK}): merge the work", "-m", "Task-Status: done", "topic")
    # The control: with no post-merge hook, git's own merge runs no post-commit hook, so the task stays open.
    hook = repo / ".git" / "hooks" / "post-merge"
    hook.rename(repo.parent / "post-merge")
    assert git_result(repo, *merge).returncode == 0
    assert node(home, TASK)["status"] == "in_progress"
    assert git_result(repo, "reset", "-q", "--hard", "HEAD^1").returncode == 0
    (repo.parent / "post-merge").rename(hook)
    merged = git_result(repo, *merge, env={**os.environ, "GIT_AUTHOR_DATE": AUTHORED})
    assert merged.returncode == 0, merged.stderr
    raw = node(home, TASK)
    assert (raw["status"], raw["actual_finish"]) == ("done", AUTHORED)
    sha = git(repo, "rev-parse", "HEAD").strip()
    assert last_message(home).startswith(f"chore({TASK}): done, from work {sha[:7]}\n\nwork commit {sha}: ")
    assert "warning" not in merged.stderr


def test_a_merge_concluded_by_git_commit_after_a_conflict_brings_the_branchs_close(
        home: Path, repo: Path) -> None:
    # A conflict stops `git merge`, so post-merge never runs; `git commit` concludes it and runs post-commit
    # on the merge commit, which stands for the commits it brings.
    branch(repo)
    assert work(repo, "a.txt", f"feat({TASK}): last pass", "Task-Status: done", authored=AUTHORED).returncode == 0
    on(repo, "main")
    (repo / "a.txt").write_text("main's own\n")
    assert git_result(repo, "add", "a.txt").returncode == 0
    assert git_result(repo, "commit", "-q", "-m", "chore(vzqq7f7r): elsewhere").returncode == 0
    assert git_result(repo, "merge", "-q", "topic").returncode != 0   # the conflict
    assert node(home, TASK)["status"] == "in_progress"
    (repo / "a.txt").write_text("both\n")
    assert git_result(repo, "add", "a.txt").returncode == 0
    concluded = git_result(repo, "commit", "-q", "--no-edit")
    assert concluded.returncode == 0, concluded.stderr
    raw = node(home, TASK)
    assert (raw["status"], raw["actual_finish"]) == ("done", AUTHORED)


def test_a_merge_of_main_into_a_branch_never_closes_again_a_task_set_back(
        home: Path, repo: Path) -> None:
    # The plant: a close main already holds, whose task the user set back in progress, brought again by a merge.
    assert work(repo, "a.txt", f"feat({TASK}): last pass", "Task-Status: done").returncode == 0
    assert node(home, TASK)["status"] == "done"
    assert status(TASK, "in_progress", "--note", "awaits the review").returncode == 0
    git_result(repo, "checkout", "-q", "-b", "later", "HEAD^")
    assert work(repo, "b.txt", "chore(vzqq7f7r): elsewhere").returncode == 0
    before = git(home, "rev-parse", "HEAD")
    merged = git_result(repo, "merge", "-q", "--no-edit", "main")
    assert merged.returncode == 0, merged.stderr
    assert node(home, TASK)["status"] == "in_progress" and "warning" not in merged.stderr
    assert git(home, "rev-parse", "HEAD") == before
    # The control: the same commit, recorded by no change in the data home yet, closes the task once on main.
    assert git_result(home, "reset", "-q", "--hard", "HEAD~3").returncode == 0
    assert node(home, TASK)["status"] == "not_started"
    again = status("--commit", "main~1..main", "--repo", str(repo))
    assert again.returncode == 0, again.stderr
    assert node(home, TASK)["status"] == "done"


# A repository's whole history: `cranepm status --history` reads every commit of its local branches that names a
# task and makes the effect each would have made as it was made (cranepm/cli/status.py `history`).

def test_a_history_run_records_the_commits_no_hook_read_and_a_second_run_changes_nothing(
        home: Path, repo: Path) -> None:
    second, branched, done = "s45tvwmk", "24z3375t", "d370knsv"   # Write draft, Archive analysis data, Gather sources
    made = [work(repo, "a.txt", f"feat({TASK}): first pass", authored="2026-11-19T15:00:00Z", hooks=False),
            work(repo, "b.txt", f"feat({second}): outline", authored="2026-11-19T16:00:00Z", hooks=False),
            work(repo, "c.txt", f"feat({TASK}): last pass", "Task-Status: done", authored=AUTHORED, hooks=False),
            work(repo, "d.txt", f"fix({done}): a source's year", hooks=False),
            work(repo, "e.txt", "feat(zzzzzzzz): an id no task has", hooks=False),
            work(repo, "f.txt", f"chore({PAPER}): the project's own record", hooks=False)]
    closing = git(repo, "rev-parse", "HEAD~3").strip()
    branch(repo)
    made.append(work(repo, "g.txt", f"feat({branched}): archived", "Task-Status: done",
                     authored="2026-11-21T15:00:00Z", hooks=False))
    on(repo, "main")
    assert all(m.returncode == 0 for m in made), [m.stderr for m in made]
    # The plant: commits no hook read, so the data home holds nothing of them.
    assert [node(home, t)["status"] for t in (TASK, second, branched)] == ["not_started"] * 3
    first = status("--history", "--repo", str(repo))
    assert first.returncode == 0, first.stderr
    task, other, archived = node(home, TASK), node(home, second), node(home, branched)
    assert (task["status"], task["actual_start"], task["actual_finish"]) == ("done", "2026-11-19T15:00:00Z", AUTHORED)
    assert f"chore({TASK}): done, from work {closing[:7]}; committed in the data home" in first.stdout
    assert (other["status"], other["actual_start"]) == ("in_progress", "2026-11-19T16:00:00Z")
    # The branch's close waits for main: on its branch the commit counts as progress.
    assert (archived["status"], archived["actual_start"]) == ("in_progress", "2026-11-21T15:00:00Z")
    assert f"closes {branched} once the commit is on main" in first.stdout
    # A done task, an id that names no task and the project's own record change nothing, and say nothing.
    assert node(home, done)["status"] == "done" and "warning" not in first.stderr
    summary = first.stdout.splitlines()[-1]
    assert summary.startswith("work: 5 commits name 4 tasks; 4 changes recorded; 1 commit names no task in "), summary
    # The control: a second run on the same history changes nothing.
    before = git(home, "rev-parse", "HEAD")
    again = status("--history", "--repo", str(repo))
    assert again.returncode == 0, again.stderr
    assert git(home, "rev-parse", "HEAD") == before
    assert again.stdout.splitlines()[-1].startswith("work: 5 commits name 4 tasks; 0 changes recorded"), again.stdout
    assert "warning" not in again.stderr


def test_a_history_run_never_closes_again_a_task_set_back_nor_starts_again_one_set_not_started(
        home: Path, repo: Path) -> None:
    second = "s45tvwmk"
    assert work(repo, "a.txt", f"feat({TASK}): last pass", "Task-Status: done").returncode == 0
    assert work(repo, "b.txt", f"feat({second}): outline").returncode == 0
    assert (node(home, TASK)["status"], node(home, second)["status"]) == ("done", "in_progress")
    # The plant: the user's later word on each, a close set back and a start corrected.
    assert status(TASK, "in_progress", "--note", "awaits the review").returncode == 0
    assert status(second, "not_started", "--note", "started by mistake").returncode == 0
    before = git(home, "rev-parse", "HEAD")
    read = status("--history", "--repo", str(repo))
    assert read.returncode == 0, read.stderr
    assert (node(home, TASK)["status"], node(home, second)["status"]) == ("in_progress", "not_started")
    assert git(home, "rev-parse", "HEAD") == before
    # The control: with the data home as it was before those commits, the same history closes and starts them.
    assert git_result(home, "reset", "-q", "--hard", "HEAD~4").returncode == 0
    assert (node(home, TASK)["status"], node(home, second)["status"]) == ("not_started", "not_started")
    read = status("--history", "--repo", str(repo))
    assert read.returncode == 0, read.stderr
    assert (node(home, TASK)["status"], node(home, second)["status"]) == ("done", "in_progress")


def test_a_history_run_in_the_data_home_changes_nothing(home: Path) -> None:
    before = (home / "nodes.jsonl").read_bytes()
    read = status("--history", "--repo", str(home))
    assert read.returncode == 0 and "its history changes nothing" in read.stdout
    assert (home / "nodes.jsonl").read_bytes() == before
