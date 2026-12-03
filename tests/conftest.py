"""Shared test setup: the session's machine, the tests directory on the import path, and the Hypothesis profiles.

The session's machine, before any test module is imported: a scratch home folder and the time zone
SESSION_ZONE (tests/session_machine.py), so no test finds the user's settings or data home and a test that leans
on the machine's zone fails on every machine.

`ci` (the default) is derandomized, so every run draws the same examples.
`deep` runs many more examples; select it with `HYPOTHESIS_PROFILE=deep` (`make deep`).
"""

import os
import sys
from pathlib import Path

from session_machine import isolate

SCRATCH_HOME = isolate()

from hypothesis import HealthCheck, settings  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))

settings.register_profile(
    "ci", max_examples=40, derandomize=True, deadline=None, print_blob=True,
    suppress_health_check=[HealthCheck.too_slow],
)
settings.register_profile(
    "deep", max_examples=1000, deadline=None, print_blob=True,
    suppress_health_check=[HealthCheck.too_slow],
)
settings.load_profile(os.environ.get("HYPOTHESIS_PROFILE", "ci"))


from collections.abc import Iterator  # noqa: E402

import pytest  # noqa: E402
from cranepm import TECHNICAL_NAME
from cranepm.cli.datahome import WORKSPACE_KEY, ZONE_KEY


def pytest_configure(config: pytest.Config) -> None:
    config.addinivalue_line("markers", f"{ZONE_KEY}(zone): the settings name `zone` as the time zone times are shown in")


def zone_named(zone: str) -> pytest.MarkDecorator:
    """The mark of a test, or with `pytestmark = zone_named(zone)` of a module, whose cranepm shows times in
    `zone`, through the setting a user's settings name it in (ZONE_KEY). An unmarked test's shows them in the
    machine's zone, so a test whose expected output holds a zone is marked with it."""
    return getattr(pytest.mark, ZONE_KEY)(zone)


def scratch_settings(request: pytest.FixtureRequest, tmp_path_factory: pytest.TempPathFactory,
                     monkeypatch: pytest.MonkeyPatch) -> Path:
    """Settings in a scratch directory, naming a scratch workspace and the zone the test is marked with; returns the workspace."""
    config = tmp_path_factory.mktemp("config")
    monkeypatch.setenv("XDG_CONFIG_HOME", str(config))
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(tmp_path_factory.mktemp("claude")))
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
    test marked with one (`zone_named`); a test that writes its own settings keeps the workspace's line
    (`scratch_workspace_line`). Claude Code's settings, which `cranepm init` offers to write, are a scratch
    folder's too (CLAUDE_CONFIG_DIR, cranepm/cli/claude_settings.py)."""
    return scratch_settings(request, tmp_path_factory, monkeypatch)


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
