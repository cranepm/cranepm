"""Shared test setup: the session's machine, the Hypothesis profiles, the scratch settings every test reads, and the
one way a test calls cranepm. The tests directory is on the import path by pyproject.toml's pythonpath, so every
test file imports the shared homes.

The session's machine, before any test module is imported: a scratch home folder, the time zone SESSION_ZONE, a git
identity and this tree's source first on PYTHONPATH (tests/session_machine.py), so no test finds the user's settings
or data home, a test that leans on the machine's zone fails on every machine, and every process a test starts runs
the code under test.

A test calls cranepm with `cli`, in the test's own process: the call runs `cranepm.cli.main.main` with the
environment and the folder the call names, takes what it prints and its exit as a program's, and hands the
process back as it found it (src keeps nothing between calls: tests/test_process_state.py). A test whose
subject is cranepm started as a program, the installed command, the plugin's guard, a process racing or killed,
a fresh interpreter's imports, starts it itself with `cli_process` or `cranepm_program`, or puts it on PATH with
`cranepm_on_path`, and is marked `as_program`; each fails a test not so marked. The hooks git starts in a test's
repositories run as git starts them in any test, the code under test on PYTHONPATH (session_machine.py), and
need no mark. tests/test_shared_helpers.py holds every test file, and every module beside them, to these homes.

`ci` (the default) is derandomized, so every run draws the same examples.
`deep` runs many more examples, each property in parts (property/parts.py); select it with `HYPOTHESIS_PROFILE=deep`
(`make deep`).
"""

import io
import os
import subprocess
import sys
import time
from collections.abc import Mapping
from pathlib import Path

from session_machine import SOURCE, isolate

SCRATCH_HOME = isolate()

from hypothesis import HealthCheck, settings  # noqa: E402

settings.register_profile(
    "ci", max_examples=40, derandomize=True, deadline=None, print_blob=True,
    suppress_health_check=[HealthCheck.too_slow],
)
settings.register_profile(
    "deep", max_examples=1000, deadline=None, print_blob=True,
    suppress_health_check=[HealthCheck.too_slow],
)
settings.load_profile(os.environ.get("HYPOTHESIS_PROFILE", "ci"))


from collections.abc import Generator, Iterator  # noqa: E402
from contextlib import redirect_stderr, redirect_stdout  # noqa: E402

import pytest  # noqa: E402
import cranepm.cli.main  # noqa: E402
from cranepm import TECHNICAL_NAME  # noqa: E402
from cranepm.cli.datahome import DATA_KEY, WORKSPACE_KEY, ZONE_KEY, settings_path  # noqa: E402
from cranepm.cli.guard import DISPATCH_ENV, HOOK_ENV  # noqa: E402
from cranepm.cli.hold import PREFIX_ENV  # noqa: E402
from repository_files import PLUGIN  # noqa: E402

AS_PROGRAM = "as_program"  # the mark of a test whose subject is cranepm started as a program
RUNNING: dict[str, pytest.Item] = {}  # the test running now, under "item", which cranepm_program reads


def pytest_configure(config: pytest.Config) -> None:
    config.addinivalue_line("markers", f"{ZONE_KEY}(zone): the settings name `zone` as the time zone times are shown in")
    config.addinivalue_line("markers", f"{AS_PROGRAM}: the test starts cranepm as a program itself, its subject "
                                       "(cli_process, cranepm_program, cranepm_on_path)")


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_protocol(item: pytest.Item, nextitem: pytest.Item | None) -> Generator[None]:
    """Keep the running test in RUNNING through its setup, call and teardown, its fixtures' included."""
    RUNNING["item"] = item
    try:
        yield
    finally:
        RUNNING.pop("item", None)


def zone_named(zone: str) -> pytest.MarkDecorator:
    """The mark of a test, or with `pytestmark = zone_named(zone)` of a module, whose cranepm shows times in
    `zone`, through the setting a user's settings name it in (ZONE_KEY). An unmarked test's shows them in the
    machine's zone, so a test whose expected output holds a zone is marked with it."""
    return getattr(pytest.mark, ZONE_KEY)(zone)


as_program = getattr(pytest.mark, AS_PROGRAM)  # marks a test, or with `pytestmark = as_program` a module


def _exit_status(stop: SystemExit) -> int:
    """The exit status a program ends with on `stop`: 0 for none, the number given, else 1 once its text is printed."""
    if stop.code is None or isinstance(stop.code, int):
        return stop.code or 0
    print(stop.code, file=sys.stderr)
    return 1


def _checked(done: subprocess.CompletedProcess[str], check: bool) -> subprocess.CompletedProcess[str]:
    assert not check or done.returncode == 0, f"{' '.join(map(str, done.args))} exited {done.returncode}:\n{done.stderr}"
    return done


def cli(*args: str | Path, env: Mapping[str, str] | None = None, cwd: Path | None = None, stdin: str = "",
        check: bool = False) -> subprocess.CompletedProcess[str]:
    """`cranepm *args` in this process, as the program would run: in `cwd` and with `env` as its whole environment
    when given, else the test's own, as subprocess.run takes them, reading `stdin`. Returns the finished call, what
    it printed and its exit status, a SystemExit's included; with `check`, an exit other than 0 fails the test with
    what the call printed to its error. The environment, the folder, the time zone and the standard streams are
    handed back as found, whatever the call did."""
    argv = [str(arg) for arg in args]
    environment, folder, stdin_was = dict(os.environ), os.getcwd(), sys.stdin
    out, err = io.StringIO(), io.StringIO()
    try:
        if env is not None:
            os.environ.clear()
            os.environ.update(env)
        time.tzset()
        os.chdir(folder if cwd is None else cwd)
        sys.stdin = io.StringIO(stdin)
        with redirect_stdout(out), redirect_stderr(err):
            try:
                status = cranepm.cli.main.main(argv)
            except SystemExit as stop:
                status = _exit_status(stop)
    finally:
        sys.stdin = stdin_was
        os.chdir(folder)
        os.environ.clear()
        os.environ.update(environment)
        time.tzset()
    return _checked(subprocess.CompletedProcess([TECHNICAL_NAME, *argv], status, out.getvalue(), err.getvalue()), check)


def cranepm_program(code: str | None = None) -> list[str]:
    """The command that starts this tree's cranepm as a program or, given `code`, a fresh interpreter running `code`,
    which starts it its own way (a module's imports, the files it opens, a server that runs on), for a test marked
    `as_program`; any other test fails here."""
    item = RUNNING.get("item")
    if item is None or item.get_closest_marker(AS_PROGRAM) is None:
        pytest.fail(f"{item.nodeid if item else 'a call outside any test'} starts cranepm as a program, which only a "
                    f"test marked {AS_PROGRAM} does; call it in process with cli")
    return [sys.executable, "-m", TECHNICAL_NAME] if code is None else [sys.executable, "-c", code]


def cli_process(*args: str | Path, env: Mapping[str, str] | None = None, cwd: Path | None = None, stdin: str = "",
                check: bool = False) -> subprocess.CompletedProcess[str]:
    """`cranepm *args` started as a program, for a test marked `as_program`, with cli's arguments and result."""
    return _checked(subprocess.run([*cranepm_program(), *map(str, args)], input=stdin, capture_output=True, text=True,
                                   env=None if env is None else dict(env), cwd=cwd), check)


def cranepm_on_path(folder: Path) -> Path:
    """`folder`, made, holding a `cranepm` that starts this tree's, for a PATH that finds it, in a test marked
    `as_program`. The program names this tree's source itself, so it runs it whatever environment it is given."""
    folder.mkdir(parents=True, exist_ok=True)
    program = cranepm_program()
    shim = folder / TECHNICAL_NAME
    shim.write_text(f'#!/bin/sh\nPYTHONPATH="{SOURCE}" exec "{program[0]}" {" ".join(program[1:])} "$@"\n')
    shim.chmod(0o755)
    return folder


def scratch_settings(request: pytest.FixtureRequest, tmp_path_factory: pytest.TempPathFactory,
                     monkeypatch: pytest.MonkeyPatch) -> Path:
    """Settings in a scratch directory, naming a scratch workspace and the zone the test is marked with; returns the workspace."""
    config = tmp_path_factory.mktemp("config")
    monkeypatch.setenv("XDG_CONFIG_HOME", str(config))
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(tmp_path_factory.mktemp("claude")))
    monkeypatch.delenv(PREFIX_ENV, raising=False)
    monkeypatch.delenv(DISPATCH_ENV, raising=False)
    monkeypatch.delenv(HOOK_ENV, raising=False)
    workspace = tmp_path_factory.mktemp("workspace")
    marked = request.node.get_closest_marker(ZONE_KEY)
    (config / TECHNICAL_NAME).mkdir()
    (config / TECHNICAL_NAME / "config.toml").write_text(f'{WORKSPACE_KEY} = "{workspace}"\n'
                                                         + ("" if marked is None else f'{ZONE_KEY} = "{marked.args[0]}"\n'))
    return workspace


@pytest.fixture(autouse=True)
def isolated_settings(request: pytest.FixtureRequest, tmp_path_factory: pytest.TempPathFactory,
                      monkeypatch: pytest.MonkeyPatch) -> Path:
    """Every test, and every `cranepm` it runs, reads settings from a scratch directory, never the
    user's (`~/.config/cranepm/config.toml` points at the user's own data home). The settings name
    only a scratch workspace, so the places check never searches the user's folders, and the zone of a
    test marked with one (`zone_named`); a test that names a data home in them keeps the workspace's line
    (`settings_naming`). Claude Code's settings, which `cranepm init` offers to write, are a scratch
    folder's too (CLAUDE_CONFIG_DIR, cranepm/cli/claude_settings.py), and the shell prefix a place's Claude Code
    settings give each command of its sessions (PREFIX_ENV, cranepm/cli/hold.py) is unset, so the hold is off unless
    a test turns it on, wherever `make full` runs, and so are the place's dispatch setting (DISPATCH_ENV,
    cranepm/cli/guard.py) and the variable Claude Code sets for a plugin's hook (HOOK_ENV), so the guard records and
    marks nothing unless a test runs it as the hook (`as_the_plugins_hook`)."""
    return scratch_settings(request, tmp_path_factory, monkeypatch)


@pytest.fixture()
def as_the_plugins_hook(monkeypatch: pytest.MonkeyPatch) -> Path:
    """The guard, called in process, run as the plugin's PreToolUse hook: HOOK_ENV set, as Claude Code sets it for a
    plugin's hook (cranepm/cli/guard.py `by_hook`), naming this tree's plugin, so a launch that passes is recorded and
    a worker's shell command marked; returns the plugin's folder."""
    monkeypatch.setenv(HOOK_ENV, str(PLUGIN))
    return PLUGIN


@pytest.fixture(scope="module", autouse=True)
def isolated_module_settings(request: pytest.FixtureRequest, tmp_path_factory: pytest.TempPathFactory) -> Iterator[None]:
    """The same settings for a module's own fixtures, which pytest sets up before a test's `isolated_settings`."""
    with pytest.MonkeyPatch.context() as monkeypatch:
        scratch_settings(request, tmp_path_factory, monkeypatch)
        yield


@pytest.fixture()
def scratch_cache(tmp_path_factory: pytest.TempPathFactory, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A scratch cache folder (XDG_CACHE_HOME) of the test's own, so the drafts folder a test writes in and a `cranepm`
    it runs reads (cranepm/cli/drafts.py) is no other test's; the other tests share the session's scratch cache."""
    cache = tmp_path_factory.mktemp("cache")
    monkeypatch.setenv("XDG_CACHE_HOME", str(cache))
    return cache


def scratch_workspace_line() -> str:
    """The settings line naming the scratch workspace `isolated_settings` wrote, for a test that rewrites the settings."""
    config = Path(os.environ["XDG_CONFIG_HOME"]) / TECHNICAL_NAME / "config.toml"
    return next(line for line in config.read_text().splitlines() if line.startswith(f"{WORKSPACE_KEY} = ")) + "\n"


def settings_naming(home: Path, workspace: Path | None = None) -> Path:
    """Rewrite the test's scratch settings to name `home` as the data home, and `workspace` as the workspace when
    given, else the scratch one; returns `home`."""
    settings_path().write_text(f'{DATA_KEY} = "{home}"\n'
                               + (f'{WORKSPACE_KEY} = "{workspace}"\n' if workspace else scratch_workspace_line()))
    return home
