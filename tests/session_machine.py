"""The machine the tests run on: a scratch home folder and the time zone SESSION_ZONE.

`isolate`, which tests/conftest.py calls before any test module is imported, points HOME and the XDG folders
at a scratch home, one per session and shared by its xdist workers, and sets the zone, so every test and
every process it starts finds neither the user's settings nor their data home, and a test that leans on the
machine's zone fails on every machine. The scratch cache links to the folders of the user's cache in
TOOL_CACHES, which the checks' tools fetch once.

The scans for the user's data (tests/test_no_user_data.py, and test_no_user_values.py for the user's name)
read the user's own settings on purpose, to know what to look for in the public files: they read them in
`users_own`, which gives back the home and settings folder the user had before `isolate`. Outside a session,
`users_own` changes nothing.
"""

import atexit
import os
import shutil
import tempfile
import time
from collections.abc import Iterator
from contextlib import contextmanager

SESSION_ZONE = "Asia/Kathmandu"  # east of UTC by 5 h 45 min, with no daylight saving: no whole-hour zone shows its times
SCRATCH_HOME_KEY = "CRANEPM_TESTS_HOME"  # the session's scratch home, which its xdist workers share
USER_HOME_KEY = "CRANEPM_TESTS_USER_HOME"  # the user's home folder, before `isolate`
USER_CONFIG_KEY = "CRANEPM_TESTS_USER_CONFIG"  # the user's XDG_CONFIG_HOME before `isolate`, empty when unset
TOOL_CACHES = ("copybara",)  # the folders of the user's cache the checks' tools fetch into
XDG_FOLDERS = (("XDG_CONFIG_HOME", ".config"), ("XDG_DATA_HOME", ".local/share"), ("XDG_CACHE_HOME", ".cache"))


def isolate() -> str:
    """Point HOME and the XDG folders at the session's scratch home and set the zone; returns the scratch home."""
    if SCRATCH_HOME_KEY not in os.environ:
        user_cache = os.environ.get("XDG_CACHE_HOME") or os.path.join(os.path.expanduser("~"), ".cache")
        os.environ[USER_HOME_KEY] = os.path.expanduser("~")
        os.environ[USER_CONFIG_KEY] = os.environ.get("XDG_CONFIG_HOME", "")
        home = os.environ[SCRATCH_HOME_KEY] = os.path.realpath(tempfile.mkdtemp(prefix="cranepm-home-"))
        atexit.register(shutil.rmtree, home, True)
        os.makedirs(os.path.join(home, ".cache"))
        for tool in TOOL_CACHES:
            os.symlink(os.path.join(user_cache, tool), os.path.join(home, ".cache", tool))
    home = os.environ[SCRATCH_HOME_KEY]
    os.environ["HOME"] = home
    for key, folder in XDG_FOLDERS:
        os.environ[key] = os.path.join(home, folder)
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
