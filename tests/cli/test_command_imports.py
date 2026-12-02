"""Commands that do not schedule start without the solver: `cranepm --help`, `cranepm find` and
`cranepm brief` on a cached schedule, `cranepm status` and `cranepm example`, run without importing OR-Tools or
pandas, nor the export's contract models. Those that read and never check a node load no Pydantic either, which
holds each start under 0.2 s; `cranepm status` checks the node it writes, and `cranepm example` writes its
nodes in canonical form, so they load the node models.
Each command runs in a fresh process that reports the heavy modules it loaded; the planted control is
`cranepm export`, which loads them.
"""

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from cranepm.cli.datahome import DATA_KEY, settings_path
from conftest import scratch_workspace_line
from datahome_builder import commit_all, write_data_home
from scratch_governance import PAPER

ROOT = Path(__file__).resolve().parents[2]
HEAVY = ("ortools", "pandas", "cranepm.export.contract_models", "pydantic")
GIT_ENV = {"GIT_AUTHOR_NAME": "test", "GIT_AUTHOR_EMAIL": "test@example.invalid",
           "GIT_COMMITTER_NAME": "test", "GIT_COMMITTER_EMAIL": "test@example.invalid"}
DATA_DATE = "2026-11-16T14:00:00Z"
TASK = "kvksfbxw"  # Review analysis, not started, in the fixture paper
RUN = """
import json, sys
from cranepm.cli.main import main
try:
    code = main(sys.argv[1:])
except SystemExit as stop:
    code = stop.code
loaded = sorted(m for m in {heavy!r} if m in sys.modules)
print("HEAVY " + json.dumps(loaded), file=sys.stderr)
sys.exit(code or 0)
"""


@pytest.fixture()
def env(tmp_path: Path) -> dict[str, str]:
    """Settings naming the fixture, in git, as the data home, and a store loaded from it."""
    home = write_data_home(tmp_path / "data")
    commit_all(home, "fixture as a data home")
    settings_path().write_text(f'{DATA_KEY} = "{home}"\n' + scratch_workspace_line())
    return {**os.environ, **GIT_ENV, "XDG_DATA_HOME": str(tmp_path / "share"), "PYTHONPATH": str(ROOT / "src")}


def heavy(env: dict[str, str], *args: str) -> list[str]:
    """The heavy modules a fresh process loads running `cranepm <args>`; the command must succeed."""
    result = subprocess.run([sys.executable, "-c", RUN.format(heavy=HEAVY), *args],
                            capture_output=True, text=True, env=env, cwd=ROOT)
    assert result.returncode == 0, result.stderr
    line = next(line for line in result.stderr.splitlines() if line.startswith("HEAVY "))
    return json.loads(line.removeprefix("HEAVY "))


def test_help_loads_no_solver_and_no_export(env: dict[str, str]) -> None:
    assert heavy(env, "--help") == []


def test_brief_and_find_on_a_cached_schedule_load_no_solver(env: dict[str, str]) -> None:
    assert "ortools" in heavy(env, "brief", TASK, "--data-date", DATA_DATE)  # the first brief loads and solves
    assert heavy(env, "brief", TASK, "--data-date", DATA_DATE) == []
    assert heavy(env, "brief", PAPER, "--project", "--data-date", DATA_DATE) == []
    assert heavy(env, "find", "review", "--data-date", DATA_DATE) == []


def test_status_loads_no_solver(env: dict[str, str]) -> None:
    assert heavy(env, "status", TASK, "in_progress", "--at", DATA_DATE) == ["pydantic"]


def test_example_loads_no_solver(env: dict[str, str], tmp_path: Path) -> None:
    assert heavy(env, "example", str(tmp_path / "showcase")) == ["pydantic"]  # its nodes written in canonical form


def test_planted_export_loads_the_solver_and_the_contract_models(env: dict[str, str], tmp_path: Path) -> None:
    loaded = heavy(env, "export", "--out", str(tmp_path / "out.json"), "--data-date", DATA_DATE)
    assert "ortools" in loaded and "cranepm.export.contract_models" in loaded
