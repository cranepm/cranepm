"""`cranepm dashboard` (cranepm/cli/dashboard.py) serves the built views and the data file on 127.0.0.1.

The views are a scratch folder standing in for the build, so the tests need no frontend build; that the
package carries the real build is `make clean-install`'s check (tests/check_install.py). The command runs in a
fresh process pointed at the scratch views, as the installed command runs, and is stopped once read.
"""

import json
import os
import signal
import subprocess
import sys
import threading
from collections.abc import Iterator
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import urlopen

import pytest

from cranepm import TECHNICAL_NAME
from cranepm.cli import dashboard
from cranepm.cli.datahome import DATA_KEY, settings_path
from cranepm.cli.inputs import InputError
from conftest import scratch_workspace_line
from datahome_builder import commit_all, records, write_data_home

ROOT = Path(__file__).resolve().parents[2]
INDEX = "<!doctype html><title>views</title>"
SCRIPT = "export const shown = true;"
RUN = """
import sys
from pathlib import Path
from cranepm import TECHNICAL_NAME
from cranepm.cli import dashboard
from cranepm.cli.main import main
dashboard.DASHBOARD = Path(sys.argv[1])
sys.exit(main(sys.argv[2:]))
"""


@pytest.fixture()
def views(tmp_path: Path) -> Path:
    folder = tmp_path / "views"
    (folder / "assets").mkdir(parents=True)
    (folder / "index.html").write_text(INDEX)
    (folder / "assets" / "index.js").write_text(SCRIPT)
    return folder


@pytest.fixture()
def running(views: Path, tmp_path: Path) -> Iterator[str]:
    data = tmp_path / "dashboard-data.json"
    data.write_text('{"plan": "this one"}')
    with dashboard.server(data, 0, views) as served:
        thread = threading.Thread(target=served.serve_forever, daemon=True)
        thread.start()
        yield dashboard.url(served)
        served.shutdown()


def fetched(url: str) -> tuple[str, str]:
    with urlopen(url, timeout=10) as response:
        return response.headers["Content-Type"], response.read().decode()


def test_the_views_are_served_at_the_root_and_the_data_file_at_its_path(running: str) -> None:
    assert running.startswith("http://127.0.0.1:")
    assert fetched(running) == ("text/html", INDEX)
    kind, script = fetched(running + "assets/index.js")
    assert kind == "text/javascript" and script == SCRIPT  # a module script loads only with a script's type
    assert fetched(running + "dashboard-data.json?t=1") == ("application/json", '{"plan": "this one"}')


def test_nothing_outside_the_views_is_served(running: str, tmp_path: Path) -> None:
    (tmp_path / "secret.txt").write_text("outside")
    with pytest.raises(HTTPError) as refused:
        fetched(running + "../secret.txt")
    assert refused.value.code == 404


def test_views_not_built_are_refused_naming_the_build(tmp_path: Path) -> None:
    with pytest.raises(InputError, match=r"not built in .*`cd frontend && conda run -n cranepm npm run build`"):
        dashboard.server(tmp_path / "data.json", 0, tmp_path / "empty")


@pytest.fixture()
def planned(tmp_path: Path) -> tuple[Path, dict[str, str]]:
    """A scratch data home the settings name, committed, and the env a command runs in; returns both."""
    home = write_data_home(tmp_path / "data")
    commit_all(home, "fixture as a data home")
    settings_path().write_text(f'{DATA_KEY} = "{home}"\n' + scratch_workspace_line())
    return home, {**os.environ, "XDG_DATA_HOME": str(tmp_path / "share"), "PYTHONPATH": str(ROOT / "src")}


def started(views: Path, env: dict[str, str], *args: str, browser: bool = False) -> subprocess.Popen[str]:
    command = [sys.executable, "-c", RUN, str(views), "dashboard", *([] if browser else ["--no-browser"]), *args]
    return subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=env, cwd=ROOT)


def lines(process: subprocess.Popen[str], count: int, within: float = 60) -> list[str]:
    """The next `count` lines the command prints, or as many as it printed within `within` seconds, so a
    command that stops printing fails the test rather than hanging it."""
    read: list[str] = []
    assert process.stdout is not None
    stdout = process.stdout
    reader = threading.Thread(target=lambda: read.extend(stdout.readline() for _ in range(count)), daemon=True)
    reader.start()
    reader.join(within)
    return list(read)


def test_the_command_says_each_step_writes_the_data_file_serves_it_and_says_it_stopped(
        views: Path, planned: tuple[Path, dict[str, str]], tmp_path: Path) -> None:
    """Each step that can take time is said before it runs, so the command never looks hung (t4sk0009)."""
    home, env = planned
    tasks = sum(record["kind"] == "task" for record in records(home))
    written = tmp_path / "share" / "cranepm" / "dashboard-data.json"  # beside the store, by default
    process = started(views, env, "--data-date", "2026-11-16T14:00:00Z")
    try:
        said = lines(process, 7)
        assert said[:4] == [f"reading your plan from the data home {home}...\n",
                            f"scheduling {tasks} tasks...\n",
                            f"writing the dashboard's data to {written}, at data date 2026-11-16 14:00 UTC...\n",
                            "\n"], process.stderr
        assert said[4] == "the dashboard is running; open it at\n"
        address = said[5].rstrip("\n")
        assert address.startswith("http://127.0.0.1:") and address.endswith("/")
        assert said[6] == "Ctrl-C stops it\n"
        assert fetched(address)[1] == INDEX
        served = json.loads(fetched(address + "dashboard-data.json")[1])
        assert served == json.loads(written.read_text())
        assert served["projects"], "the fixture's projects reach the served file"
        process.send_signal(signal.SIGINT)
        rest, _ = process.communicate(timeout=10)
        assert rest.endswith("stopped the dashboard\n") and process.returncode == 0, (rest, _, process.returncode)
    finally:
        process.kill()
        process.wait(timeout=10)


def test_a_failed_step_is_named_with_its_reason(views: Path, planned: tuple[Path, dict[str, str]]) -> None:
    home, env = planned
    (home / "user.toml").write_text("not = [toml\n")  # newer than the store, so the plan is read again
    process = started(views, env)
    out, err = process.communicate(timeout=60)
    assert process.returncode == 1
    assert out == f"reading your plan from the data home {home}...\n"
    assert err.startswith(f"{TECHNICAL_NAME}: reading your plan failed:\n{TECHNICAL_NAME}: error: "), err
    assert "user.toml" in err


def test_the_browser_is_opened_after_saying_so_and_before_the_address(
        views: Path, planned: tuple[Path, dict[str, str]], tmp_path: Path) -> None:
    """The browser is a scratch script that records the address it is given, named by its absolute path in
    BROWSER, so no real browser opens."""
    _, env = planned
    opened, browser = tmp_path / "opened.txt", tmp_path / "browser.sh"
    browser.write_text(f'#!/bin/sh\nprintf "%s" "$1" > "{opened}"\n')
    browser.chmod(0o755)
    process = started(views, {**env, "BROWSER": f"{browser} %s"}, "--data-date", "2026-11-16T14:00:00Z",
                      browser=True)
    try:
        said = lines(process, 8)
        assert said[2].startswith("writing the dashboard's data to "), said
        assert said[3:5] == ["opening the dashboard in your browser...\n", "\n"], said
        assert said[5] == "the dashboard is running; open it at\n"
        for _ in range(100):
            if opened.exists() and opened.read_text():
                break
            threading.Event().wait(0.1)
        assert opened.read_text() == said[6].rstrip("\n")
    finally:
        process.kill()
        process.wait(timeout=10)
