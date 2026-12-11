"""`make test-affected` runs the tests a change reaches, as pytest-testmon selects them from the lines each test ran
the last time: an edit to one module runs the tests that import it and not an unrelated file's, and an edit to a
helper the tests share runs every test that uses it.

Each check runs the target's own pytest options, as `make -n` shows them (test_make_workers.pytest_given), in a
scratch project that is a git repository, as a worktree is: two modules, square and circle, a test of each that
both use one helper, and a test that uses neither. The first run records every test; each edit after it is
followed by a run whose tests are read from its JUnit report. The run's environment holds none of the coverage
settings an outer run under testmon would pass down, so the scratch run keeps its own record.
"""

import os
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

from scratch_git import git, new_repo
from session_machine import REPO_ROOT
from repository_files import MAKEFILE
from test_make_workers import MAP, TESTMON_ON, pytest_given

SCRATCH = {
    "pyproject.toml": '[tool.pytest.ini_options]\npythonpath = ["src", "tests"]\n',
    "src/shapes/__init__.py": "",
    "src/shapes/square.py": "def area(side):\n    return side * side\n",
    "src/shapes/circle.py": "def area(radius):\n    return 3 * radius * radius\n",
    "tests/helpers.py": "def doubled(value):\n    return value * 2\n",
    "tests/test_square.py": "from helpers import doubled\nfrom shapes.square import area\n\n\n"
                            "def test_square():\n    assert doubled(area(2)) == 8\n",
    "tests/test_circle.py": "from helpers import doubled\nfrom shapes.circle import area\n\n\n"
                            "def test_circle():\n    assert doubled(area(1)) == 6\n",
    "tests/test_plain.py": "def test_plain():\n    assert 1 + 1 == 2\n",
}
EVERY = {"test_square", "test_circle", "test_plain"}
# What an outer run passes down that would reach the scratch run: testmon's coverage of subprocesses, its record's
# path, pytest's options and the outer tree's source.
OUTER = ("COVERAGE_PROCESS_START", "COVERAGE_CORE", "TESTMON_DATAFILE", "PYTEST_ADDOPTS", "PYTHONPATH")


def scratch_project(path: Path) -> Path:
    new_repo(path)
    for name, text in SCRATCH.items():
        (path / name).parent.mkdir(parents=True, exist_ok=True)
        (path / name).write_text(text)
    git(path, "add", ".")
    git(path, "commit", "-q", "-m", "the scratch project")
    return path


def ran(project: Path, options: list[str]) -> set[str]:
    """The tests a run of pytest with `options`, on two workers, runs in `project`, by name."""
    report = project.parent / "report.xml"
    env = {k: v for k, v in os.environ.items() if k not in OUTER and not k.startswith("PYTEST_XDIST")}
    done = subprocess.run([sys.executable, "-m", "pytest", "-n", "2", *options, "-p", "no:cacheprovider",
                           f"--junitxml={report}"], cwd=project, env=env, capture_output=True, text=True)
    assert done.returncode in (0, 5), done.stdout + done.stderr  # 5: every test deselected, none run
    return {case.get("name", "") for case in ET.parse(report).getroot().iter("testcase")}


def edit(project: Path, name: str, before: str, after: str) -> None:
    text = (project / name).read_text()
    assert before in text
    (project / name).write_text(text.replace(before, after))


def target_options(root: Path) -> list[str]:
    return pytest_given(root, "test-affected").split()


def test_an_edit_to_one_module_runs_the_tests_that_import_it_alone(tmp_path: Path) -> None:
    project, options = scratch_project(tmp_path / "project"), target_options(REPO_ROOT)
    assert ran(project, options) == EVERY
    assert ran(project, options) == set()
    edit(project, "src/shapes/square.py", "side * side", "side ** 2")
    assert ran(project, options) == {"test_square"}


def test_an_edit_to_a_shared_helper_runs_every_test_that_uses_it(tmp_path: Path) -> None:
    project, options = scratch_project(tmp_path / "project"), target_options(REPO_ROOT)
    assert ran(project, options) == EVERY
    edit(project, "tests/helpers.py", "value * 2", "value + value")
    assert ran(project, options) == {"test_square", "test_circle"}


@pytest.mark.parametrize("planted", ["", "--testmon-noselect"])
def test_a_planted_target_that_selects_nothing_is_found(tmp_path: Path, planted: str) -> None:
    """The target without --testmon, or with testmon set to order the tests rather than select them, runs every test
    after an edit to one module."""
    text = MAKEFILE.read_text()
    assert f"pytest -n $(TEST_WORKERS) {TESTMON_ON}\n" in text
    (tmp_path / "Makefile").write_text(text.replace(f"pytest -n $(TEST_WORKERS) {TESTMON_ON}\n",
                                                    f"pytest -n $(TEST_WORKERS) {planted}\n"))
    project, options = scratch_project(tmp_path / "project"), target_options(tmp_path)
    ran(project, options)
    edit(project, "src/shapes/square.py", "side * side", "side ** 2")
    assert ran(project, options) == EVERY


def test_make_full_records_every_test_over_an_earlier_record_and_its_record_then_selects(tmp_path: Path) -> None:
    """make full given a map runs every test after an edit, though a record of the code before it is in place, and
    what it records selects as make test-affected's own record does: nothing, with nothing changed since."""
    project, options = scratch_project(tmp_path / "project"), target_options(REPO_ROOT)
    assert ran(project, options) == EVERY
    edit(project, "src/shapes/square.py", "side * side", "side ** 2")
    assert ran(project, pytest_given(REPO_ROOT, "full-unlocked", f"TESTMON_MAP={MAP}").split()) == EVERY
    assert ran(project, options) == set()
