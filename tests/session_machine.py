"""The machine the tests run on: this repository's root (REPO_ROOT), a scratch home folder, the time zone SESSION_ZONE
and a git identity.

`isolate`, which tests/conftest.py calls before any test module is imported, puts this tree's source (SOURCE)
first on PYTHONPATH, so every cranepm a test or a hook starts runs the code under test, and points HOME and the
XDG folders at a scratch home, one per session and shared by its xdist workers, and sets the zone, so every test and
every process it starts finds neither the user's settings nor their data home, and a test that leans on the
machine's zone fails on every machine. The scratch home's git configuration names GIT_IDENTITY and the
branch `main` a repository starts on, as a person's machine names theirs, and git reads no system
configuration, so every git a test or CranePM runs commits as the tests' identity with nothing set in the
repository or the call. The scratch cache links to the folders of the user's cache in TOOL_CACHES, which the
checks' tools fetch once.

On a Mac whose first git on PATH is Apple's wrapper (APPLE_WRAPPER), which asks xcrun for the developer tools' git
on each call, `isolate` puts the folder of the git `xcrun --find git` names just ahead of the wrapper's folder on
PATH, so every git a test or the processes it starts runs is that git itself, at less than half the wrapper's cost a
call. Every folder that came before the wrapper's still comes before it, and the names both folders hold are, in the
wrapper's folder, xcrun's wrappers of the same tools. On any other machine, or where the lookup fails, PATH stays as
it was (`ahead_of_wrapper`).

The scans for the user's data (tests/test_no_user_data.py, and test_no_user_values.py for the user's name)
read the user's own settings on purpose, to know what to look for in the public files: they read them in
`users_own`, which gives back the home and settings folder the user had before `isolate`. Outside a session,
`users_own` changes nothing.
"""

import atexit
import os
import shutil
import subprocess
import sys
import tempfile
import time
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]  # this repository's root folder, the tree under test
SOURCE = str(REPO_ROOT / "src")  # this tree's CranePM, which every process a test starts runs

SESSION_ZONE = "Asia/Kathmandu"  # east of UTC by 5 h 45 min, with no daylight saving: no whole-hour zone shows its times
SCRATCH_HOME_KEY = "CRANEPM_TESTS_HOME"  # the session's scratch home, which its xdist workers share
USER_HOME_KEY = "CRANEPM_TESTS_USER_HOME"  # the user's home folder, before `isolate`
USER_CONFIG_KEY = "CRANEPM_TESTS_USER_CONFIG"  # the user's XDG_CONFIG_HOME before `isolate`, empty when unset
GIT_IDENTITY = ("test", "test@example.invalid")  # the name and email every scratch commit is made by
TOOL_CACHES = ("copybara",)  # the folders of the user's cache the checks' tools fetch into
XDG_FOLDERS = (("XDG_CONFIG_HOME", ".config"), ("XDG_DATA_HOME", ".local/share"), ("XDG_CACHE_HOME", ".cache"),
               ("XDG_STATE_HOME", ".local/state"))
APPLE_WRAPPER = "/usr/bin/git"  # on a Mac, the wrapper that asks xcrun for the developer tools' git on each call
WRAPPER_SYSTEM = "darwin"  # the sys.platform of the machines that wrapper is Apple's
LOOKUP_LIMIT = 10  # seconds `xcrun --find git` may take before the session goes on with PATH as it was


def ahead_of_wrapper(path: str, system: str, first_git: str | None, tools_git: Callable[[], str | None]) -> str:
    """PATH with the folder of the git `tools_git` names just ahead of the folder of the first git, `first_git`, where
    the machine is a Mac and that first git is Apple's wrapper; PATH as given otherwise. `tools_git` runs only then,
    and a None or relative answer, or one in the wrapper's own folder, keeps PATH as given."""
    if system != WRAPPER_SYSTEM or first_git is None or os.path.normpath(first_git) != APPLE_WRAPPER:
        return path
    wrapper_folder = os.path.dirname(APPLE_WRAPPER)
    entries = path.split(os.pathsep)
    at = next((i for i, entry in enumerate(entries) if os.path.normpath(entry or ".") == wrapper_folder), None)
    found = tools_git() if at is not None else None
    if not found or not os.path.isabs(found) or os.path.dirname(os.path.normpath(found)) == wrapper_folder:
        return path
    return os.pathsep.join([*entries[:at], os.path.dirname(os.path.normpath(found)), *entries[at:]])


def xcrun_git(path: str | None = None) -> str | None:
    """The developer tools' git as `xcrun --find git` names it, run from `path` (PATH by default), when it answers in
    LOOKUP_LIMIT seconds with an executable file; None otherwise, xcrun absent among them."""
    xcrun = shutil.which("xcrun", path=path)
    if xcrun is None:
        return None
    try:
        found = subprocess.run([xcrun, "--find", "git"], capture_output=True, text=True, timeout=LOOKUP_LIMIT,
                               stdin=subprocess.DEVNULL)
    except (OSError, subprocess.SubprocessError):
        return None
    named = found.stdout.strip()
    return named if found.returncode == 0 and os.path.isfile(named) and os.access(named, os.X_OK) else None


def isolate() -> str:
    """Put SOURCE first on PYTHONPATH, point HOME and the XDG folders at the session's scratch home and git at its
    configuration alone, and set the zone; returns the scratch home."""
    if SCRATCH_HOME_KEY not in os.environ:
        user_cache = os.environ.get("XDG_CACHE_HOME") or os.path.join(os.path.expanduser("~"), ".cache")
        os.environ[USER_HOME_KEY] = os.path.expanduser("~")
        os.environ[USER_CONFIG_KEY] = os.environ.get("XDG_CONFIG_HOME", "")
        home = os.environ[SCRATCH_HOME_KEY] = os.path.realpath(tempfile.mkdtemp(prefix="cranepm-home-"))
        atexit.register(shutil.rmtree, home, True)
        os.makedirs(os.path.join(home, ".cache"))
        with open(os.path.join(home, ".gitconfig"), "w") as config:
            config.write(f"[user]\n\tname = {GIT_IDENTITY[0]}\n\temail = {GIT_IDENTITY[1]}\n"
                         "[init]\n\tdefaultBranch = main\n")
        for tool in TOOL_CACHES:
            os.symlink(os.path.join(user_cache, tool), os.path.join(home, ".cache", tool))
    home = os.environ[SCRATCH_HOME_KEY]
    os.environ["HOME"] = home
    for key, folder in XDG_FOLDERS:
        os.environ[key] = os.path.join(home, folder)
    paths = os.environ.get("PYTHONPATH", "").split(os.pathsep)
    os.environ["PYTHONPATH"] = os.pathsep.join([SOURCE, *(p for p in paths if p and p != SOURCE)])
    os.environ["GIT_CONFIG_GLOBAL"] = os.path.join(home, ".gitconfig")
    os.environ["GIT_CONFIG_NOSYSTEM"] = "1"
    path = os.environ.get("PATH", os.defpath)
    os.environ["PATH"] = ahead_of_wrapper(path, sys.platform, shutil.which("git", path=path), lambda: xcrun_git(path))
    os.environ["TZ"] = SESSION_ZONE
    time.tzset()
    return home


@contextmanager
def users_own() -> Iterator[None]:
    """The user's own home folder and settings folder, as they were before `isolate`, for the scan that looks
    for their data."""
    if USER_HOME_KEY not in os.environ:
        yield
        return
    saved = {key: os.environ.get(key) for key in ("HOME", "XDG_CONFIG_HOME")}
    os.environ["HOME"] = os.environ[USER_HOME_KEY]
    if os.environ[USER_CONFIG_KEY]:
        os.environ["XDG_CONFIG_HOME"] = os.environ[USER_CONFIG_KEY]
    else:
        os.environ.pop("XDG_CONFIG_HOME", None)
    try:
        yield
    finally:
        for key, value in saved.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value
