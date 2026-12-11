"""git in the tests' repositories, a scratch one or this one: the one way a test runs it, its variants named, and
the repositories the tests start from.

Every git a test runs commits as the session machine's identity, from the scratch home's configuration
(session_machine.py), so no repository and no call names one. It runs in `git_env(repo)`, the test's environment
less GIT_PLACES for any repository but this one, since the fast tier names its snapshot of this one that way; `env`,
where given, is the whole environment git runs in instead, as subprocess.run takes it.

- `git`: git, checked; returns its output. A failure fails the test with git's error.
- `git_result`: git, unchecked; returns the finished process, for a test whose subject is git's exit or its error.
- `hooks=False`, to either: git with no hooks (core.hooksPath at a path that holds none), for a repository whose
  commits are the test's setup rather than its subject, so no hook a repository or a machine installs runs.
"""

import os
import subprocess
from collections.abc import Mapping
from pathlib import Path
from session_machine import REPO_ROOT

GIT_PLACES = ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE")  # set by the fast tier for its own snapshot
NO_HOOKS = os.devnull  # core.hooksPath for `hooks=False`: a path no hook can lie under


def git_env(repo: Path) -> dict[str, str]:
    """git's environment for the repository at `repo`: the caller's for this repository, whose fast tier names its
    snapshot's index with GIT_PLACES, and the caller's less GIT_PLACES for any other."""
    if repo.resolve() == REPO_ROOT:
        return dict(os.environ)
    return {key: value for key, value in os.environ.items() if key not in GIT_PLACES}


def git_result(repo: Path, *args: str | Path, env: Mapping[str, str] | None = None, stdin: str | None = None,
               hooks: bool = True) -> subprocess.CompletedProcess[str]:
    """git in `repo`, unchecked: the finished process, its output and error captured as text."""
    unhooked = () if hooks else ("-c", f"core.hooksPath={NO_HOOKS}")
    return subprocess.run(["git", "-C", str(repo), *unhooked, *map(str, args)], input=stdin, capture_output=True,
                          text=True, env=git_env(repo) if env is None else dict(env))


def git(repo: Path, *args: str | Path, env: Mapping[str, str] | None = None, stdin: str | None = None,
        hooks: bool = True) -> str:
    """git in `repo`, checked: its output; a failure fails the test with git's error."""
    done = git_result(repo, *args, env=env, stdin=stdin, hooks=hooks)
    assert done.returncode == 0, f"{' '.join(done.args)} exited {done.returncode}:\n{done.stderr}"
    return done.stdout


def new_repo(path: Path, hooks: bool = True) -> Path:
    """An empty repository at `path`, on the branch main, made with its folder; returns `path`."""
    path.mkdir(parents=True, exist_ok=True)
    git(path, "init", "-q", "-b", "main", hooks=hooks)
    return path


def commit_file(repo: Path, name: str, text: str, message: str, hooks: bool = True) -> str:
    """Write `text` to `name` in `repo`, commit it alone with `message`, and return the commit's hash."""
    (repo / name).parent.mkdir(parents=True, exist_ok=True)
    (repo / name).write_text(text)
    git(repo, "add", "--", name, hooks=hooks)
    git(repo, "commit", "-q", "-m", message, hooks=hooks)
    return head(repo)


def commit_all(repo: Path, message: str) -> str:
    """Commit everything in `repo`, made a repository first when it is not one, and return the commit's hash."""
    if not (repo / ".git").exists():
        new_repo(repo)
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", message)
    return head(repo)


def head(repo: Path) -> str:
    """The hash of the commit HEAD names."""
    return git(repo, "rev-parse", "HEAD").strip()


def last_message(repo: Path) -> str:
    """The whole message of the commit HEAD names, as git log prints it."""
    return git(repo, "log", "-1", "--format=%B")


def tracked(repo: Path) -> list[str]:
    """The files of the index that the working tree holds, by their path from `repo`."""
    return [name for name in git(repo, "ls-files", "-z").split("\0") if name and (repo / name).is_file()]


def staged(repo: Path) -> list[str]:
    """The files a commit in `repo` would add or change, as its index holds them against HEAD, by their path from
    `repo`."""
    return [name for name in git(repo, "diff", "--cached", "--name-only", "--diff-filter=AMCR", "-z").split("\0")
            if name]
