"""Shared test setup: the tests directory on the import path, and the Hypothesis profiles.

`ci` (the default) is derandomized, so every run draws the same examples.
`deep` runs many more examples; select it with `HYPOTHESIS_PROFILE=deep` (`make deep`).
"""

import os
import sys
from pathlib import Path

from hypothesis import HealthCheck, settings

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


import pytest  # noqa: E402
from cranepm import TECHNICAL_NAME
from cranepm.cli.datahome import WORKSPACE_KEY


@pytest.fixture(autouse=True)
def isolated_settings(tmp_path_factory: pytest.TempPathFactory, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Every test, and every `cranepm` it runs, reads settings from a scratch directory, never the
    user's (`~/.config/cranepm/config.toml` points at the user's own data home). The settings name
    only a scratch workspace, so the places check never searches the user's folders; a test that
    writes its own settings keeps that line (`scratch_workspace_line`). Claude Code's settings, which
    `cranepm init` offers to write, are a scratch folder's too (CLAUDE_CONFIG_DIR, cranepm/cli/claude_settings.py)."""
    config = tmp_path_factory.mktemp("config")
    monkeypatch.setenv("XDG_CONFIG_HOME", str(config))
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(tmp_path_factory.mktemp("claude")))
    workspace = tmp_path_factory.mktemp("workspace")
    (config / TECHNICAL_NAME).mkdir()
    (config / TECHNICAL_NAME / "config.toml").write_text(f'{WORKSPACE_KEY} = "{workspace}"\n')
    return workspace


@pytest.fixture()
def scratch_cache(tmp_path_factory: pytest.TempPathFactory, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A scratch cache folder (XDG_CACHE_HOME), so the drafts folder a test writes in and a `cranepm` it runs reads
    (cranepm/cli/drafts.py) is never the user's; the other tests keep the user's cache, where tools the
    checks run keep what they fetch."""
    cache = tmp_path_factory.mktemp("cache")
    monkeypatch.setenv("XDG_CACHE_HOME", str(cache))
    return cache


def scratch_workspace_line() -> str:
    """The settings line naming the scratch workspace `isolated_settings` wrote, for a test that rewrites the settings."""
    config = Path(os.environ["XDG_CONFIG_HOME"]) / TECHNICAL_NAME / "config.toml"
    return next(line for line in config.read_text().splitlines() if line.startswith(f"{WORKSPACE_KEY} = ")) + "\n"
