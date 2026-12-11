"""Every workflow under .github/workflows runs only in cranepm/cranepm, and the checks workflow runs the full
tier on Ubuntu and macOS by every supported Python, on each pull request and each push to main, with macOS's
cells alone gating; the package's classifiers name the Pythons the checks run.

A fork with Actions enabled would run a job that has no condition, so each job's `if:` is exactly GUARD,
the repository's name, or GUARD and the one event the job runs on (EVENT_ONLY), and nothing else. The
supported Pythons run from the floor of requires-python (pyproject.toml) to the Python of the
development environment (environment.yml), so the matrix follows either when it moves. Each cell's environment
is environment.yml as setup-miniconda's python-version patches it (SETUP, whose patch replaces each python spec
that PYTHON_SPEC matches with the matrix's), so environment.yml holds one python spec, and each cell's patched
environment names its own Python alone (environment_problems). macOS is the system CranePM supports, so its cells
alone can fail the run and the README's badge, and every other system's cell runs for information, its failure
shown in its own job and never failing the run (GATED, the full job's continue-on-error). Public main changes
only by release commits, so its pushes run the full tier and show each release's status (TRIGGERS); the commit
form is a contributor's, checked on pull requests alone (COMMITS_ONLY); and each push to main is its own
concurrency group, so a later release never cancels an earlier one's run. The package names each Python of
the matrix in a classifier (PYTHON_CLASSIFIER), and no other, which PyPI shows and the README's badge reads. The full
tier runs on each runner's own count of workers (FULL_RUN), a runner being the checks' alone. Each check is seen failing on a
plant in a copy of a workflow.
"""

import re
import tomllib
from pathlib import Path
from typing import Any

import pytest
import yaml
from repository_files import PYPROJECT, PYPROJECT_FILE
from session_machine import REPO_ROOT

WORKFLOWS = REPO_ROOT / ".github" / "workflows"
CHECKS = WORKFLOWS / "checks.yml"
GUARD = "github.repository == 'cranepm/cranepm'"
# A job that runs on only one of its workflow's events: the guard, and that event, nothing more.
EVENT_ONLY = re.compile(re.escape(GUARD) + r" && github\.event_name == '[a-z_]+'")
# Ubuntu named, as the newest its Playwright has a chromium for; no Windows job (CONTRIBUTING.md's platform notes)
SYSTEMS = ["ubuntu-24.04", "macos-latest"]
# The supported system, whose cells alone gate: every other system's cell continues on error, for information.
GATING = "macos-latest"
GATED = "${{ matrix.os != '" + GATING + "' }}"
# v4 is the first whose python-version patch replaces the environment file's python spec (its commit c1f73e58d);
# v3 appended a second one, which no environment solves.
SETUP = "conda-incubator/setup-miniconda@v4"
PYTHON_SPEC = re.compile(r"^(.*::)?python($|[\s=<>!|])", re.I)  # setup-miniconda v4's, src/constants.ts
TRIGGERS = {"pull_request": None, "push": {"branches": ["main"]}}
COMMITS_ONLY = f"{GUARD} && github.event_name == 'pull_request'"
PYTHON_CLASSIFIER = re.compile(r"Programming Language :: Python :: (3\.\d+)")
# A runner is the checks' alone, so it runs the tests on each runner's own count of workers (the Makefile's TEST_WORKERS).
FULL_RUN = "make full TEST_WORKERS=auto"


def workflows() -> list[Path]:
    return sorted([*WORKFLOWS.glob("*.yml"), *WORKFLOWS.glob("*.yaml")])


def condition(job: dict[str, Any]) -> str:
    """The job's `if:`, without the optional ${{ }} around it."""
    text = str(job.get("if", "")).strip()
    return re.sub(r"^\$\{\{\s*(.*?)\s*\}\}$", r"\1", text)


def unguarded(text: str) -> list[str]:
    jobs = yaml.safe_load(text).get("jobs") or {}
    return [name for name, job in jobs.items()
            if condition(job) != GUARD and not EVENT_ONLY.fullmatch(condition(job))]


def supported() -> list[str]:
    """Each minor version from requires-python's floor to the development environment's Python."""
    floor = PYPROJECT["project"]["requires-python"]
    low = re.fullmatch(r">=\s*3\.(\d+)", floor)
    pins = [d for d in yaml.safe_load((REPO_ROOT / "environment.yml").read_text())["dependencies"]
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
    if full.get("continue-on-error") != GATED:
        found.append(f"full's continue-on-error is {full.get('continue-on-error')!r}, not {GATED!r}: "
                     f"{GATING}'s cells alone gate")
    steps = full.get("steps", [])
    setup = [s.get("with", {}) for s in steps if s.get("uses") == SETUP]
    if len(setup) != 1 or setup[0].get("python-version") != "${{ matrix.python }}" \
            or setup[0].get("environment-file") != "environment.yml":
        found.append("the environment is not made from environment.yml with the matrix's Python")
    runs = [s.get("run", "") for s in steps]
    if not any("sys.version_info" in r and "${{ matrix.python }}" in r for r in runs):
        found.append("no step checks that the environment runs the matrix's Python")
    if FULL_RUN not in runs:
        found.append(f"full does not run {FULL_RUN}")
    return found


def patched(dependencies: list[Any], python: str) -> list[Any]:
    """environment.yml's dependencies as SETUP's python-version patches them: each python spec replaced by
    `python=<python>`, which is appended when there is none."""
    found = [d for d in dependencies if isinstance(d, str) and PYTHON_SPEC.match(d)]
    kept = [f"python={python}" if d in found else d for d in dependencies]
    return kept if found else [*kept, f"python={python}"]


def environment_problems(environment: str, checks: str) -> list[str]:
    """Each Python of the checks' matrix against environment.yml as SETUP patches it for that Python."""
    found = []
    flow = yaml.safe_load(checks).get("jobs") or {}
    used = [s["uses"] for job in flow.values() for s in job.get("steps", [])
            if str(s.get("uses", "")).startswith("conda-incubator/setup-miniconda@")]
    if not used or set(used) != {SETUP}:
        found.append(f"the environments are made by {used}, not {SETUP}")
    dependencies = yaml.safe_load(environment)["dependencies"]
    matrix = flow.get("full", {}).get("strategy", {}).get("matrix", {}).get("python", [])
    for python in matrix:
        specs = [d for d in patched(dependencies, python) if isinstance(d, str) and PYTHON_SPEC.match(d)]
        if specs != [f"python={python}"]:
            found.append(f"the {python} cell's environment asks for {specs}")
    return found


def classifier_problems(pyproject: str, checks: str) -> list[str]:
    """The package's Python classifiers against the Pythons of the checks' matrix."""
    classifiers = tomllib.loads(pyproject)["project"].get("classifiers", [])
    named = [m[1] for c in classifiers if (m := PYTHON_CLASSIFIER.fullmatch(c))]
    matrix = (yaml.safe_load(checks).get("jobs") or {}).get("full", {}).get("strategy", {}).get("matrix", {})
    if named != matrix.get("python"):
        return [f"the classifiers name {named}, the checks run {matrix.get('python')}"]
    return []


def trigger_problems(text: str) -> list[str]:
    found = []
    flow: dict[Any, Any] = yaml.safe_load(text)
    trigger = flow.get(True) or flow.get("on")  # YAML 1.1 reads the key `on` as true
    if trigger != TRIGGERS:
        found.append(f"the checks run on {trigger}, not {TRIGGERS}")
    if condition((flow.get("jobs") or {}).get("commits", {})) != COMMITS_ONLY:
        found.append("the commit form is not checked on pull requests alone")
    group = str((flow.get("concurrency") or {}).get("group", ""))
    if "github.event.pull_request.number" not in group or "github.sha" not in group:
        found.append(f"the concurrency group {group!r} is not a pull request's or a push's own")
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


def test_each_cell_gets_the_matrix_python_from_environment_yml() -> None:
    environment = (REPO_ROOT / "environment.yml").read_text()
    assert "python=3.14" in environment  # the positive control: the development environment's pin is read
    assert environment_problems(environment, CHECKS.read_text()) == []


def test_the_classifiers_name_each_python_the_checks_run() -> None:
    pyproject = PYPROJECT_FILE.read_text()
    assert "Programming Language :: Python :: 3.12" in pyproject  # the positive control: the classifiers are read
    assert classifier_problems(pyproject, CHECKS.read_text()) == []


def test_the_checks_run_on_pull_requests_and_pushes_to_main() -> None:
    assert trigger_problems(CHECKS.read_text()) == []


UNGUARDED = {
    "an added job without the condition": ("\njobs:\n", "\njobs:\n  extra:\n    runs-on: ubuntu-latest\n"
                                                         "    steps:\n      - run: true\n"),
    "a condition that is always true": (f"    if: {GUARD}\n", f"    if: {GUARD} || true\n"),
    "another repository": (f"    if: {GUARD}\n", "    if: github.repository == 'someone/cranepm'\n"),
    "an event condition that is always true": (f"    if: {GUARD}\n",
                                               f"    if: {GUARD} && github.event_name == 'push' || true\n"),
    "an event condition without the guard": (f"    if: {GUARD}\n", "    if: github.event_name == 'push'\n"),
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
    "macOS dropped": ("        os: [ubuntu-24.04, macos-latest]\n", "        os: [ubuntu-24.04]\n"),
    "Ubuntu unnamed": ("        os: [ubuntu-24.04, macos-latest]\n", "        os: [ubuntu-latest, macos-latest]\n"),
    "fail-fast": ("      fail-fast: false\n", ""),
    "Ubuntu gating": (f"    continue-on-error: {GATED}\n", ""),
    "macOS not gating": (f"    continue-on-error: {GATED}\n", "    continue-on-error: true\n"),
    "Ubuntu gating, macOS not": (f"    continue-on-error: {GATED}\n",
                                 "    continue-on-error: ${{ matrix.os == 'macos-latest' }}\n"),
    "the environment's own Python": ("          python-version: ${{ matrix.python }}\n", ""),
    "no version check": ("sys.version_info", "sys.platform"),
    "the machine's default workers": (f"      - run: {FULL_RUN}\n", "      - run: make full\n"),
}


@pytest.mark.parametrize("plant", MATRIX)
def test_a_planted_matrix_fault_is_found(plant: str) -> None:
    old, new = MATRIX[plant]
    text = CHECKS.read_text()
    assert old in text
    assert matrix_problems(text.replace(old, new, 1)) != []


TRIGGER = {
    "no push": ("  push:\n    branches: [main]\n", ""),
    "a push to any branch": ("  push:\n    branches: [main]\n", "  push:\n"),
    "the commit form on a push": (f"    if: {COMMITS_ONLY}\n", f"    if: {GUARD}\n"),
    "one group for every push": ("checks-${{ github.event.pull_request.number || github.sha }}",
                                 "checks-${{ github.event.pull_request.number }}"),
}


@pytest.mark.parametrize("plant", TRIGGER)
def test_a_planted_trigger_fault_is_found(plant: str) -> None:
    old, new = TRIGGER[plant]
    text = CHECKS.read_text()
    assert old in text
    assert trigger_problems(text.replace(old, new, 1)) != []


ENVIRONMENT = {
    "the setup whose patch appends": ("checks.yml", f"      - uses: {SETUP}\n",
                                      "      - uses: conda-incubator/setup-miniconda@v3\n"),
    "a second python spec": ("environment.yml", "  - python=3.14\n", "  - python=3.14\n  - python>=3.12\n"),
}


@pytest.mark.parametrize("plant", ENVIRONMENT)
def test_a_planted_environment_fault_is_found(plant: str) -> None:
    where, old, new = ENVIRONMENT[plant]
    texts = {"environment.yml": (REPO_ROOT / "environment.yml").read_text(), "checks.yml": CHECKS.read_text()}
    assert old in texts[where]
    texts[where] = texts[where].replace(old, new, 1)
    assert environment_problems(texts["environment.yml"], texts["checks.yml"]) != []


CLASSIFIERS = {
    "a classifier dropped": ("pyproject.toml", '  "Programming Language :: Python :: 3.13",\n', ""),
    "a classifier the checks do not run": ("pyproject.toml", '  "Programming Language :: Python :: 3.14",\n',
                                           '  "Programming Language :: Python :: 3.14",\n'
                                           '  "Programming Language :: Python :: 3.15",\n'),
    "a Python dropped from the matrix": ("checks.yml", '        python: ["3.12", "3.13", "3.14"]\n',
                                         '        python: ["3.12", "3.13"]\n'),
}


@pytest.mark.parametrize("plant", CLASSIFIERS)
def test_a_planted_classifier_fault_is_found(plant: str) -> None:
    where, old, new = CLASSIFIERS[plant]
    texts = {"pyproject.toml": PYPROJECT_FILE.read_text(), "checks.yml": CHECKS.read_text()}
    assert old in texts[where]
    texts[where] = texts[where].replace(old, new, 1)
    assert classifier_problems(texts["pyproject.toml"], texts["checks.yml"]) != []


def test_a_job_limited_to_one_event_is_guarded() -> None:
    """The negative control: the guard and one event is a guarded job."""
    text = (WORKFLOWS / "checks.yml").read_text()
    assert f"    if: {GUARD}\n" in text
    assert unguarded(text.replace(f"    if: {GUARD}\n", f"    if: {GUARD} && github.event_name == 'pull_request'\n")) == []
