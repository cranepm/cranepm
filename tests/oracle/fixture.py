"""The contract fixture for the oracle tests: its inputs as a State, its zones and its data file."""

import json
from datetime import datetime
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

from cranepm.cli.datahome import read_data_home
from cranepm.domain.model import State

from oracle.recompute import Network
from scratch_governance import fixture_home

ROOT = Path(__file__).resolve().parents[2]
FIXTURE = ROOT / "contract" / "fixtures" / "minimal.json"
HOME = fixture_home()


def fixture() -> tuple[State, dict[str, ZoneInfo], dict[str, Any]]:
    state = read_data_home(HOME)
    zones = {a.timezone: ZoneInfo(a.timezone) for a in state.availabilities}
    return state, zones, json.loads(FIXTURE.read_text())


def work_of(state: State, zones: dict[str, ZoneInfo], data: dict[str, Any]):  # type: ignore[no-untyped-def]
    dd = datetime.fromisoformat(data["dataDate"].replace("Z", "+00:00"))
    return Network(state, dd, zones).work
