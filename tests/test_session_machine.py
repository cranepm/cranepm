"""The session's machine (tests/session_machine.py, set up by tests/conftest.py) holds: the home folder, and CranePM's settings and store paths
as they resolve from it, lie in the scratch home, and the local time zone is SESSION_ZONE."""

from datetime import datetime, timedelta
from pathlib import Path

import pytest
from conftest import SCRATCH_HOME
from session_machine import SESSION_ZONE
from cranepm.cli.datahome import machine_zone, settings_path
from cranepm.cli.main import default_db


def test_the_home_settings_and_store_lie_in_the_scratch_home_and_the_zone_is_the_sessions(
        monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("XDG_CONFIG_HOME")  # the test's own settings (isolated_settings) set aside, as the session left them
    scratch = Path(SCRATCH_HOME)
    assert Path.home().resolve() == scratch
    assert settings_path().resolve().is_relative_to(scratch)
    assert default_db().resolve().is_relative_to(scratch)
    assert machine_zone() == SESSION_ZONE
    assert datetime.now().astimezone().utcoffset() == timedelta(hours=5, minutes=45)
