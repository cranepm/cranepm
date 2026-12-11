"""Commands that do not schedule start without the solver: `cranepm --help`, `cranepm find` and
`cranepm brief` on a cached schedule, `cranepm status` and `cranepm example --small`, run without importing
OR-Tools or pandas, nor the export's contract models. Those that read and never check a node load no Pydantic
either, which holds each start under 0.2 s; `cranepm status` checks the node it writes, and `cranepm example`
writes its nodes in canonical form, so they load the node models. `cranepm example` without `--small` schedules:
it solves the showcase's saved baseline where it writes it.
Each command runs in a fresh process that reports the heavy modules it loaded; the planted control is
`cranepm export`, which loads them.

The commands a commit's hooks run start with only what they use (cranepm/cli/main.py): `cranepm check-commit`, and
`cranepm status --commit` on a commit that changes its task in nothing, load none of the modules other commands use
(HOOKED), nor Pydantic, since a commit's effect is decided from its task's line read as JSON; the control is
`cranepm status --commit` on the commit that starts its task, which checks the nodes it writes.
"""

import json
import os
import subprocess
from pathlib import Path

import pytest

from conftest import cranepm_program, as_program, settings_naming
from datahome_builder import committed_data_home
from scratch_git import commit_file, new_repo
from scratch_governance import PAPER

pytestmark = as_program  # the subject is what a fresh process imports
HEAVY = ("ortools", "pandas", "cranepm.export.contract_models", "pydantic")
# What only other commands use: the store and its SQLite, the guard of a worker's calls, a run's claims, the example,
# the installed version's metadata and a thread pool.
HOOKED = (*HEAVY, "cranepm.store.sqlite", "sqlite3", "cranepm.cli.guard", "cranepm.cli.runs", "cranepm.cli.example",
          "importlib.metadata", "concurrent.futures")
DATA_DATE = "2026-11-16T14:00:00Z"
TASK = "kvksfbxw"  # Review analysis, not started, in the fixture paper
RUN = """
import json, sys
from cranepm.cli.main import main
try:
    code = main(sys.argv[1:])
except SystemExit as stop:
    code = stop.code
loaded = sorted(m for m in {modules!r} if m in sys.modules)
print("HEAVY " + json.dumps(loaded), file=sys.stderr)
sys.exit(code or 0)
"""


@pytest.fixture()
def env(tmp_path: Path) -> dict[str, str]:
    """Settings naming the fixture, in git, as the data home, and a store loaded from it."""
    settings_naming(committed_data_home(tmp_path / "data"))
    return {**os.environ, "XDG_DATA_HOME": str(tmp_path / "share")}


def heavy(env: dict[str, str], *args: str, modules: tuple[str, ...] = HEAVY, cwd: Path | None = None) -> list[str]:
    """The heavy `modules` a fresh process loads running `cranepm <args>` in `cwd`; the command must succeed."""
    result = subprocess.run([*cranepm_program(RUN.format(modules=modules)), *args], capture_output=True, text=True,
                            env=env, cwd=cwd)
    assert result.returncode == 0, result.stderr
    line = next(line for line in result.stderr.splitlines() if line.startswith("HEAVY "))
    return json.loads(line.removeprefix("HEAVY "))


def test_help_loads_no_solver_and_no_export(env: dict[str, str]) -> None:
    assert heavy(env, "--help") == []


def test_brief_and_find_on_a_cached_schedule_load_no_solver(env: dict[str, str]) -> None:
    assert "ortools" in heavy(env, "brief", TASK, "--data-date", DATA_DATE)  # the first brief loads and solves
    assert heavy(env, "brief", TASK, "--data-date", DATA_DATE) == []
    assert heavy(env, "brief", PAPER, "--as-project", "--data-date", DATA_DATE) == []
    assert heavy(env, "find", "review", "--data-date", DATA_DATE) == []


def test_status_loads_no_solver(env: dict[str, str]) -> None:
    assert heavy(env, "status", TASK, "in_progress", "--at", DATA_DATE) == ["pydantic"]


def test_the_small_example_loads_no_solver(env: dict[str, str], tmp_path: Path) -> None:
    assert heavy(env, "example", "--small", str(tmp_path / "small")) == ["pydantic"]  # its nodes written in canonical form


def test_the_showcase_loads_the_solver_for_its_baseline(env: dict[str, str], tmp_path: Path) -> None:
    assert "ortools" in heavy(env, "example", str(tmp_path / "showcase"))


def test_planted_export_loads_the_solver_and_the_contract_models(env: dict[str, str], tmp_path: Path) -> None:
    loaded = heavy(env, "export", "--out", str(tmp_path / "out.json"), "--data-date", DATA_DATE)
    assert "ortools" in loaded and "cranepm.export.contract_models" in loaded


def test_a_commits_hooks_load_only_what_they_use(env: dict[str, str], tmp_path: Path) -> None:
    repo = new_repo(tmp_path / "work", hooks=False)
    commit_file(repo, "README.md", "work\n", f"feat({TASK}): first pass", hooks=False)
    message = tmp_path / "message"
    message.write_text(f"feat({TASK}): second pass\n")
    assert heavy(env, "check-commit", str(message), modules=HOOKED, cwd=repo) == []
    # The control: the first commit naming the task starts it, checking the nodes it writes.
    assert "pydantic" in heavy(env, "status", "--commit", "HEAD", "--repo", str(repo), modules=HOOKED)
    commit_file(repo, "a.txt", "a\n", f"feat({TASK}): second pass", hooks=False)
    assert heavy(env, "status", "--commit", "HEAD", "--repo", str(repo), modules=HOOKED) == []
