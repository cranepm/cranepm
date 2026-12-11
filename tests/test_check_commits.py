"""The pull request's commit check (tests/check_commits.py, `make commits`): run on a scratch repository's
commits, it passes a commit in the convention's form signed off by its author, a breaking one among them,
and refuses each planted fault, naming it: an unknown type, an id out of form, an empty summary, a
breaking-change mark out of its place, a missing sign-off and a sign-off by someone else. A merge commit is left out."""

import subprocess
import sys
from pathlib import Path

import pytest

from check_commits import SIGN_OFF, problems
from cranepm.cli.commits import COMMIT_TYPES, DECISION_KEY, LEGACY_REVIEW_KEY
from cranepm.cli.places import CUTOVER_KEY, MARKER
from scratch_git import git, new_repo

SCRIPT = Path(__file__).resolve().parent / "check_commits.py"
AUTHOR, EMAIL = "Ada Contributor", "ada@example.org"
TYPE = COMMIT_TYPES[0]
ID = "k7qdm3vx"
SIGNED = f"Signed-off-by: {AUTHOR} <{EMAIL}>"


def good(summary: str = "add the composition map") -> str:
    return f"{TYPE}({ID}): {summary}\n\nWhy it changes.\n\n{SIGNED}\n"


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    path = new_repo(tmp_path / "repo", hooks=False)
    git(path, "config", "user.name", AUTHOR, hooks=False)
    git(path, "config", "user.email", EMAIL, hooks=False)
    git(path, "commit", "-q", "--allow-empty", "-m", "the base the range starts after", hooks=False)
    git(path, "branch", "base", hooks=False)
    return path


def commit(repo: Path, message: str) -> None:
    git(repo, "commit", "-q", "--allow-empty", "-m", message, hooks=False)


def run(repo: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run([sys.executable, str(SCRIPT), "base..HEAD"], cwd=repo, capture_output=True, text=True)


def test_a_signed_commit_in_form_passes(repo: Path) -> None:
    commit(repo, good())
    result = run(repo)
    assert (result.returncode, result.stderr) == (0, "")
    assert "1 commit(s) in base..HEAD checked, 0 refused" in result.stdout


def test_a_signed_breaking_commit_passes(repo: Path) -> None:
    commit(repo, f"{TYPE}({ID})!: drop the old export format\n\nWhy it breaks.\n\n{SIGNED}\n")
    result = run(repo)
    assert (result.returncode, result.stderr) == (0, "")
    assert "1 commit(s) in base..HEAD checked, 0 refused" in result.stdout


@pytest.mark.parametrize(("message", "named"), [
    (f"nonsense({ID}): add it\n\n{SIGNED}\n", "unknown type 'nonsense'"),
    (f"{TYPE}(K7QDM3VX): add it\n\n{SIGNED}\n", "the id 'K7QDM3VX' is not of a task id's form"),
    (f"{TYPE}(k7qd): add it\n\n{SIGNED}\n", "the id 'k7qd' is not of a task id's form"),
    (f"{TYPE}({ID}): \n\n{SIGNED}\n", "the summary after '<type>(<id>): ' is empty"),
    ("add it with no form\n\n" + SIGNED + "\n", "is not '<type>(<id>): <summary>'"),
    (f"{TYPE}!({ID}): add it\n\n{SIGNED}\n", "is not '<type>(<id>): <summary>'"),
    (f"{TYPE}({ID})!add it\n\n{SIGNED}\n", "is not '<type>(<id>): <summary>'"),
    (f"{TYPE}({ID}): add it\n", f"no `{SIGNED}` line"),
    (f"{TYPE}({ID}): add it\n\nSigned-off-by: Someone Else <else@example.org>\n", f"no `{SIGNED}` line"),
])
def test_each_planted_fault_is_refused_and_named(repo: Path, message: str, named: str) -> None:
    commit(repo, good())
    commit(repo, message)
    result = run(repo)
    assert result.returncode == 1
    assert named in result.stderr
    assert "2 commit(s) in base..HEAD checked, 1 refused" in result.stdout


def test_a_merge_commit_is_left_out(repo: Path) -> None:
    git(repo, "checkout", "-q", "-b", "side", hooks=False)
    commit(repo, good("on the side"))
    git(repo, "checkout", "-q", "main", hooks=False)
    commit(repo, good("on main"))
    git(repo, "merge", "-q", "--no-ff", "side", "-m", "a merge carrying no sign-off", hooks=False)
    result = run(repo)
    assert result.returncode == 0, result.stderr
    assert "2 commit(s) in base..HEAD checked, 0 refused" in result.stdout


def test_the_sign_off_is_the_line_git_commit_s_writes(repo: Path) -> None:
    git(repo, "commit", "-q", "-s", "--allow-empty", "-m", f"{TYPE}({ID}): signed by git itself", hooks=False)
    written = git(repo, "log", "-1", "--format=%B", hooks=False).splitlines()
    assert [line for line in written if SIGN_OFF.match(line)] == [SIGNED]
    assert problems("\n".join(written), AUTHOR, EMAIL) == []


def test_the_cutover_the_marker_records_splits_the_older_form_from_the_new(repo: Path) -> None:
    older = f"{TYPE}({ID}): the older form\n\nWhy.\n\n{LEGACY_REVIEW_KEY}: name | the wording\n\n{SIGNED}\n"
    commit(repo, older)
    commit(repo, f"{TYPE}({ID}): the new form\n\nWhy.\n\n{DECISION_KEY}      : take | agent | x\n"
                 f"Signed-off-by : {AUTHOR} <{EMAIL}>\n")
    cutover = git(repo, "rev-parse", "HEAD", hooks=False).strip()
    (repo / MARKER).write_text(f'project = "{ID}"\n{CUTOVER_KEY} = "{cutover}"\n')
    result = run(repo)
    assert result.returncode == 0, result.stderr  # before the cutover the older key is read as legacy
    commit(repo, older.replace("the older form", "after the cutover"))
    result = run(repo)
    assert result.returncode == 1 and f"the older key '{LEGACY_REVIEW_KEY}'" in result.stderr
    assert "3 commit(s) in base..HEAD checked, 1 refused" in result.stdout


# A link names a commit the range's base holds, main as the pull request starts after it: a planted link to a
# commit only a side branch holds is refused, and one to the base passes.
def test_a_link_to_a_commit_the_base_does_not_hold_is_refused(repo: Path) -> None:
    base = git(repo, "rev-parse", "base", hooks=False).strip()
    git(repo, "checkout", "-q", "-b", "side", hooks=False)
    commit(repo, good("on the side"))
    side = git(repo, "rev-parse", "HEAD", hooks=False).strip()
    git(repo, "checkout", "-q", "main", hooks=False)
    commit(repo, f"{TYPE}({ID}): revise the base's choice\n\nWhy.\n\nRevises : {base[:7]} | the wording\n{SIGNED}\n")
    assert run(repo).returncode == 0, run(repo).stderr
    commit(repo, f"{TYPE}({ID}): revise the side's choice\n\nWhy.\n\nRevises : {side[:7]} | the wording\n{SIGNED}\n")
    result = run(repo)
    assert result.returncode == 1
    assert f"Revises names {side[:7]!r}, which is no commit on this repository's main branch" in result.stderr
