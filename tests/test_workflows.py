"""Every workflow under .github/workflows runs only in cranepm/cranepm, and the checks workflow runs the full
tier on Ubuntu and macOS by every supported Python.

A fork with Actions enabled would run a job that has no condition, so each job's `if:` is exactly GUARD,
the repository's name, and nothing else. The supported Pythons run from the floor of requires-python (pyproject.toml) to the Python of the
development environment (environment.yml), so the matrix follows either when it moves. Each check is seen
failing on a plant in a copy of a workflow.
"""

import re
import tomllib
from pathlib import Path
from typing import Any

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
WORKFLOWS = ROOT / ".github" / "workflows"
CHECKS = WORKFLOWS / "checks.yml"
GUARD = "github.repository == 'cranepm/cranepm'"
SYSTEMS = ["ubuntu-latest", "macos-latest"]  # no Windows job (CONTRIBUTING.md's platform notes)
SETUP = "conda-incubator/setup-miniconda@v3"


def workflows() -> list[Path]:
    return sorted([*WORKFLOWS.glob("*.yml"), *WORKFLOWS.glob("*.yaml")])


def condition(job: dict[str, Any]) -> str:
    """The job's `if:`, without the optional ${{ }} around it."""
    text = str(job.get("if", "")).strip()
    return re.sub(r"^\$\{\{\s*(.*?)\s*\}\}$", r"\1", text)


def unguarded(text: str) -> list[str]:
    jobs = yaml.safe_load(text).get("jobs") or {}
    return [name for name, job in jobs.items() if condition(job) != GUARD]


def supported() -> list[str]:
    """Each minor version from requires-python's floor to the development environment's Python."""
    floor = tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]["requires-python"]
    low = re.fullmatch(r">=\s*3\.(\d+)", floor)
    pins = [d for d in yaml.safe_load((ROOT / "environment.yml").read_text())["dependencies"]
            if isinstance(d, str) and re.fullmatch(r"python=3\.\d+", d)]
    assert low and len(pins) == 1, f"no floor in {floor!r} or no one python pin in environment.yml"
    high = int(pins[0].split(".")[1])
    return [f"3.{minor}" for minor in range(int(low[1]), high + 1)]


def matrix_problems(text: str) -> list[str]:
    found = []
    full = (yaml.safe_load(text).get("jobs") or {}).get("full", {})
    strategy = full.get("strategy", {})
    if strategy.get("matrix") != {"os": SYSTEMS, "python": supported()}:
        found.append(f"the matrix is {strategy.get('matrix')}, not {SYSTEMS} by {supported()}")
    if strategy.get("fail-fast") is not False:
        found.append("one failing cell cancels the others")
    if full.get("runs-on") != "${{ matrix.os }}":
        found.append("full does not run on the matrix's system")
    steps = full.get("steps", [])
    setup = [s.get("with", {}) for s in steps if s.get("uses") == SETUP]
    if len(setup) != 1 or setup[0].get("python-version") != "${{ matrix.python }}" \
            or setup[0].get("environment-file") != "environment.yml":
        found.append("the environment is not made from environment.yml with the matrix's Python")
    runs = [s.get("run", "") for s in steps]
    if not any("sys.version_info" in r and "${{ matrix.python }}" in r for r in runs):
        found.append("no step checks that the environment runs the matrix's Python")
    if "make full" not in runs:
        found.append("full does not run make full")
    return found


def test_every_job_runs_only_in_the_public_repository() -> None:
    found = workflows()
    assert {p.name for p in found} >= {"checks.yml", "release.yml"}  # the positive control: the files are read
    for path in found:
        assert yaml.safe_load(path.read_text()).get("jobs"), f"{path.name} has no jobs"
        assert unguarded(path.read_text()) == [], f"{path.name}: jobs without the condition {GUARD}"


def test_the_checks_run_every_supported_python() -> None:
    assert supported()[0] == "3.12"  # the positive control: the floor is read
    assert matrix_problems(CHECKS.read_text()) == []


UNGUARDED = {
    "an added job without the condition": ("\njobs:\n", "\njobs:\n  extra:\n    runs-on: ubuntu-latest\n"
                                                         "    steps:\n      - run: true\n"),
    "a condition that is always true": (f"    if: {GUARD}\n", f"    if: {GUARD} || true\n"),
    "another repository": (f"    if: {GUARD}\n", "    if: github.repository == 'someone/cranepm'\n"),
}


@pytest.mark.parametrize("workflow", ["checks.yml", "release.yml"])
@pytest.mark.parametrize("plant", UNGUARDED)
def test_a_planted_unguarded_job_is_found(workflow: str, plant: str) -> None:
    old, new = UNGUARDED[plant]
    text = (WORKFLOWS / workflow).read_text()
    assert old in text
    assert unguarded(text.replace(old, new, 1)) != []


MATRIX = {
    "a Python dropped": ('        python: ["3.12", "3.13", "3.14"]\n', '        python: ["3.12", "3.14"]\n'),
    "macOS dropped": ("        os: [ubuntu-latest, macos-latest]\n", "        os: [ubuntu-latest]\n"),
    "fail-fast": ("      fail-fast: false\n", ""),
    "the environment's own Python": ("          python-version: ${{ matrix.python }}\n", ""),
    "no version check": ("sys.version_info", "sys.platform"),
}


@pytest.mark.parametrize("plant", MATRIX)
def test_a_planted_matrix_fault_is_found(plant: str) -> None:
    old, new = MATRIX[plant]
    text = CHECKS.read_text()
    assert old in text
    assert matrix_problems(text.replace(old, new, 1)) != []
