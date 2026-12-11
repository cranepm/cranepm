"""The contract fixture for the oracle tests: its inputs as a State, its zones and its data file."""

from datetime import datetime
from typing import Any
from zoneinfo import ZoneInfo

from cranepm.cli.datahome import read_data_home
from cranepm.domain.model import State

from oracle.recompute import Network
from datahome_builder import FIXTURE_DATA, FIXTURE_HOME


def fixture() -> tuple[State, dict[str, ZoneInfo], dict[str, Any]]:
    state = read_data_home(FIXTURE_HOME)
    zones = {a.timezone: ZoneInfo(a.timezone) for a in state.availabilities}
    return state, zones, FIXTURE_DATA


def work_of(state: State, zones: dict[str, ZoneInfo], data: dict[str, Any]):  # type: ignore[no-untyped-def]
    dd = datetime.fromisoformat(data["dataDate"].replace("Z", "+00:00"))
    return Network(state, dd, zones).work
