"""The session's machine (tests/session_machine.py, set up by tests/conftest.py) holds: the home folder, and CranePM's settings and store paths
as they resolve from it, lie in the scratch home, and the local time zone is SESSION_ZONE; and on a Mac whose first git
is Apple's wrapper, the developer tools' git comes just ahead of it, every other machine keeping its PATH."""

import os
import shutil
import sys
from collections.abc import Callable
from datetime import datetime, timedelta
from pathlib import Path

import pytest
from conftest import SCRATCH_HOME
from session_machine import APPLE_WRAPPER, SESSION_ZONE, WRAPPER_SYSTEM, ahead_of_wrapper, xcrun_git
from cranepm.cli.datahome import default_db, machine_zone, settings_path


def test_the_home_settings_and_store_lie_in_the_scratch_home_and_the_zone_is_the_sessions(
        monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("XDG_CONFIG_HOME")  # the test's own settings (isolated_settings) set aside, as the session left them
    scratch = Path(SCRATCH_HOME)
    assert Path.home().resolve() == scratch
    assert settings_path().resolve().is_relative_to(scratch)
    assert default_db().resolve().is_relative_to(scratch)
    assert machine_zone() == SESSION_ZONE
    assert datetime.now().astimezone().utcoffset() == timedelta(hours=5, minutes=45)


TOOLS_GIT = "/tools/usr/bin/git"  # a developer tools' git, as xcrun would name it, in a folder of its own
WRAPPER_FOLDER = os.path.dirname(APPLE_WRAPPER)


def looked_up(answer: str | None) -> tuple[Callable[[], str | None], list[None]]:
    """A lookup that answers `answer`, and the list of its calls."""
    calls: list[None] = []

    def lookup() -> str | None:
        calls.append(None)
        return answer
    return lookup, calls


def test_on_a_mac_whose_first_git_is_the_wrapper_the_tools_git_comes_just_ahead_of_the_wrappers_folder() -> None:
    path = os.pathsep.join(["/env/bin", "/usr/local/bin", WRAPPER_FOLDER, "/bin"])
    lookup, calls = looked_up(TOOLS_GIT)
    switched = ahead_of_wrapper(path, WRAPPER_SYSTEM, APPLE_WRAPPER, lookup)
    assert switched == os.pathsep.join(["/env/bin", "/usr/local/bin", os.path.dirname(TOOLS_GIT), WRAPPER_FOLDER, "/bin"])
    assert len(calls) == 1
    assert ahead_of_wrapper(switched, WRAPPER_SYSTEM, TOOLS_GIT, lookup) == switched  # a second call, as each xdist worker makes
    assert len(calls) == 1


@pytest.mark.parametrize(("system", "first_git", "answer"), [
    ("linux", APPLE_WRAPPER, TOOLS_GIT),  # Linux's git at the same path is git itself
    (WRAPPER_SYSTEM, "/opt/homebrew/bin/git", TOOLS_GIT),  # a Homebrew git first
    (WRAPPER_SYSTEM, "/conda/envs/env/bin/git", TOOLS_GIT),  # a conda git first
    (WRAPPER_SYSTEM, None, TOOLS_GIT),  # no git on PATH
    (WRAPPER_SYSTEM, APPLE_WRAPPER, None),  # no xcrun, or a lookup that fails
    (WRAPPER_SYSTEM, APPLE_WRAPPER, "git"),  # an answer that is no path
    (WRAPPER_SYSTEM, APPLE_WRAPPER, APPLE_WRAPPER),  # an answer that is the wrapper itself
])
def test_every_other_machine_keeps_its_path(system: str, first_git: str | None, answer: str | None) -> None:
    path = os.pathsep.join(["/env/bin", WRAPPER_FOLDER, "/bin"])
    lookup, calls = looked_up(answer)
    assert ahead_of_wrapper(path, system, first_git, lookup) == path
    assert len(calls) == (system == WRAPPER_SYSTEM and first_git == APPLE_WRAPPER)  # looked up only where it can switch


def test_a_machine_without_xcrun_looks_up_no_git(tmp_path: Path) -> None:
    assert xcrun_git(str(tmp_path)) is None


@pytest.mark.skipif(shutil.which("xcrun") is None, reason="xcrun is a Mac's")
def test_a_lookup_that_fails_names_no_git(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setenv("DEVELOPER_DIR", str(tmp_path / "no-developer-tools"))  # xcrun refuses a folder that is not there
    assert xcrun_git() is None


def test_the_sessions_first_git_is_the_one_its_path_settles_on() -> None:
    path = os.environ["PATH"]
    first = shutil.which("git")
    assert ahead_of_wrapper(path, sys.platform, first, xcrun_git) == path  # isolate already moved it, if it had to
    if sys.platform == WRAPPER_SYSTEM and (named := xcrun_git()) is not None:
        assert first is not None and os.path.samefile(first, named)
