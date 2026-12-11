"""`make test`, `make frontend` and `make e2e` leave the machine's other work its cores: pytest-xdist, vitest and
Playwright run on half of CORES, at least 2, and TEST_WORKERS sets another count, or auto for each runner's own, as CI
runs them; the exhaustive tier's `make deep` and `make example-days` run pytest on the same count, deep with its deep
Hypothesis profile, so a batch merge's exhaustive run takes minutes, and deep with work stealing, so an idle worker
takes the parts of a slow property (tests/property/parts.py) still queued on another; make test steals work as deep
does, so the workers that drew the slow files are not left running alone at the end of make full. TESTS names
the tests `make test` runs, so a worker runs the tests of what it changed, while make full runs every Python test
whatever TESTS says, so a pass recorded as make full's covers the whole Python suite (the frontend's and the browser
tests run where the work can reach them: tests/test_frontend_reach.py); make test holds pytest-testmon off, so no
worktree's record narrows that run, and `make test-affected` alone selects by it (tests/test_affected_tests.py runs
its selection); given TESTMON_MAP, make full records every test afresh, selecting none, and saves the record there
once every step passes. Each check reads what `make -n` would run, on
this repository's Makefile and on a scratch copy with a planted fault."""

import os
import re
import subprocess
from pathlib import Path

import pytest
from session_machine import REPO_ROOT
from repository_files import MAKEFILE

PYTEST_WORKERS = re.compile(r"pytest -n (\S+)")
E2E_WORKERS = re.compile(r"playwright test .*?(?:--workers=(\S+)|$)", re.M)
VITEST_LINE = re.compile(r"^.*npm test.*$", re.M)  # make frontend's vitest run, by the frontend's npm test
VITEST_WORKERS = re.compile(r"VITEST_MAX_WORKERS=(\S+)")
# What an outer make or the shell passes down, as CI's `make full TEST_WORKERS=auto` reaches make test and make e2e, and
# make full's TESTMON_RECORD reaches its tests.
PASSED_DOWN = ("MAKEFLAGS", "MFLAGS", "MAKELEVEL", "CORES", "TEST_WORKERS", "TESTS", "TESTMON_MAP", "TESTMON_RECORD")
# An exhaustive target's pytest line: what precedes pytest, and its workers where it names them.
EXHAUSTIVE_RUN = re.compile(r"^(.*?)pytest(?: -n (\S+))? ", re.M)
PYTEST_ARGS = re.compile(r"pytest -n \S+(.*)$", re.M)  # what follows the workers on a target's pytest line
TESTMON_OFF = "-p no:pytest-testmon"  # pytest's option that holds the plugin off, by the name it registers
TESTMON_ON = "--testmon"  # pytest-testmon's option that selects the tests a change reaches
TESTMON_RECORDING = "--testmon-noselect"  # pytest-testmon's option that records every test and selects none
MAP = "/scratch/testmondata"  # a TESTMON_MAP given on the command line, as local.mk gives this repository's
WORKSTEAL = "--dist worksteal"  # pytest-xdist's option by which an idle worker takes tests still queued on another


def workers(root: Path, *assignments: str, passed: str = "") -> tuple[str, str, str]:
    """The workers make test, make e2e and make frontend would run in root, given the make variables on the command
    line and passed, an outer make's MAKEFLAGS; e2e's and vitest's are "" where the runner is left its own count."""
    env = {k: v for k, v in os.environ.items() if k not in PASSED_DOWN} | ({"MAKEFLAGS": passed} if passed else {})
    shown = subprocess.run(["make", "-n", "-s", "test", "e2e", "frontend", *assignments], cwd=root, env=env,
                           capture_output=True, text=True, check=True).stdout
    [pytest_count] = PYTEST_WORKERS.findall(shown)
    [e2e_count] = E2E_WORKERS.findall(shown)
    [vitest_line] = VITEST_LINE.findall(shown)
    vitest_count = VITEST_WORKERS.findall(vitest_line)
    return pytest_count, e2e_count, vitest_count[0] if vitest_count else ""


@pytest.mark.parametrize(("cores", "expected"), [(1, "2"), (3, "2"), (4, "2"), (8, "4"), (10, "5")])
def test_each_runs_on_half_the_cores_and_at_least_two(cores: int, expected: str) -> None:
    assert workers(REPO_ROOT, f"CORES={cores}") == (expected,) * 3


def test_this_machines_cores_give_a_count() -> None:
    count, _, _ = workers(REPO_ROOT)
    assert count.isdigit() and int(count) >= 2


def test_test_workers_sets_the_count_on_the_command_line_and_from_an_outer_make() -> None:
    assert workers(REPO_ROOT, "CORES=8", "TEST_WORKERS=1") == ("1", "1", "1")
    assert workers(REPO_ROOT, "CORES=8", "TEST_WORKERS=auto") == ("auto", "", "")
    assert workers(REPO_ROOT, "CORES=8", passed="TEST_WORKERS=auto") == ("auto", "", "")


def test_a_planted_loss_of_the_floor_is_found(tmp_path: Path) -> None:
    text = MAKEFILE.read_text()
    assert "n > 2 ? n : 2" in text
    (tmp_path / "Makefile").write_text(text.replace("n > 2 ? n : 2", "n"))
    assert workers(tmp_path, "CORES=3") == ("1", "1", "1")


def test_a_planted_vitest_flag_in_place_of_its_variable_is_found(tmp_path: Path) -> None:
    """vitest's --maxWorkers sets the root config's count alone, which its browser pool does not read, so the story
    tests would keep every core but one; the Makefile sets VITEST_MAX_WORKERS, which reaches each project."""
    text = MAKEFILE.read_text()
    assert "VITEST_MAX_WORKERS=$(TEST_WORKERS) )$(NPM) test --silent" in text
    (tmp_path / "Makefile").write_text(text.replace("VITEST_MAX_WORKERS=$(TEST_WORKERS) )$(NPM) test --silent",
                                                    ")$(NPM) test --silent -- --maxWorkers=$(TEST_WORKERS)"))
    assert workers(tmp_path, "CORES=8") == ("4", "4", "")


def exhaustive(root: Path, target: str, *assignments: str) -> tuple[str, str]:
    """The workers, "" for pytest's one, and what precedes pytest on the line the exhaustive tier's `target` would run
    in root, given the make variables on the command line."""
    env = {k: v for k, v in os.environ.items() if k not in PASSED_DOWN}
    shown = subprocess.run(["make", "-n", "-s", target, *assignments], cwd=root, env=env, capture_output=True,
                           text=True, check=True).stdout
    [(before, count)] = EXHAUSTIVE_RUN.findall(shown)
    return count, before


@pytest.mark.parametrize(("target", "setting"), [("deep", "HYPOTHESIS_PROFILE=deep"),
                                                  ("example-days", "EXAMPLE_PLAN_DAYS=all")])
def test_the_exhaustive_tier_runs_on_test_workers_with_its_setting(target: str, setting: str) -> None:
    assert exhaustive(REPO_ROOT, target, "CORES=8")[0] == "4"
    assert exhaustive(REPO_ROOT, target, "CORES=8", "TEST_WORKERS=1")[0] == "1"
    assert setting in exhaustive(REPO_ROOT, target)[1]


def test_a_planted_make_deep_on_one_worker_is_found(tmp_path: Path) -> None:
    text = MAKEFILE.read_text()
    assert f"pytest -n $(TEST_WORKERS) {WORKSTEAL} tests/property" in text
    (tmp_path / "Makefile").write_text(text.replace(f"pytest -n $(TEST_WORKERS) {WORKSTEAL} ", "pytest "))
    assert exhaustive(tmp_path, "deep", "CORES=8")[0] == ""


def pytest_given(root: Path, target: str, *assignments: str, env_tests: str = "") -> str:
    """What follows the workers on the pytest line `target` would run in root, with the make variables on the command
    line and TESTS, when env_tests is given, in the environment."""
    env = {k: v for k, v in os.environ.items() if k not in PASSED_DOWN} | ({"TESTS": env_tests} if env_tests else {})
    shown = subprocess.run(["make", "-n", "-s", target, *assignments], cwd=root, env=env, capture_output=True,
                           text=True, check=True).stdout
    [given] = PYTEST_ARGS.findall(shown)
    return given


def paths_given(root: Path, target: str, *assignments: str, env_tests: str = "") -> list[str]:
    """The test paths make test's pytest would be given when `target` runs in root, as pytest_given reads its line,
    the options set aside; [] for the whole suite."""
    given = pytest_given(root, target, *assignments, env_tests=env_tests).replace(TESTMON_OFF, "").replace(WORKSTEAL, "")
    return [word for word in given.split() if word != TESTMON_RECORDING]


def test_make_deep_lets_an_idle_worker_take_the_parts_queued_on_another() -> None:
    assert pytest_given(REPO_ROOT, "deep").startswith(f" {WORKSTEAL} ")


def test_a_planted_make_deep_without_work_stealing_is_found(tmp_path: Path) -> None:
    text = MAKEFILE.read_text()
    assert f"$(TEST_WORKERS) {WORKSTEAL} tests/property" in text
    (tmp_path / "Makefile").write_text(text.replace(f"$(TEST_WORKERS) {WORKSTEAL} tests/property", "$(TEST_WORKERS) tests/property"))
    assert WORKSTEAL not in pytest_given(tmp_path, "deep")


@pytest.mark.parametrize("testmon_map", ["", MAP])
def test_make_test_and_make_full_let_an_idle_worker_take_the_tests_queued_on_another(testmon_map: str) -> None:
    assert pytest_given(REPO_ROOT, "test").startswith(f" {WORKSTEAL} ")
    assert pytest_given(REPO_ROOT, "full-unlocked", f"TESTMON_MAP={testmon_map}").startswith(f" {WORKSTEAL} ")


def test_a_planted_make_test_without_work_stealing_is_found(tmp_path: Path) -> None:
    text = MAKEFILE.read_text()
    assert f"pytest -n $(TEST_WORKERS) {WORKSTEAL} $(if $(TESTMON_RECORD)" in text
    (tmp_path / "Makefile").write_text(text.replace(f"pytest -n $(TEST_WORKERS) {WORKSTEAL} $(if $(TESTMON_RECORD)",
                                                    "pytest -n $(TEST_WORKERS) $(if $(TESTMON_RECORD)"))
    assert WORKSTEAL not in pytest_given(tmp_path, "test")
    assert WORKSTEAL not in pytest_given(tmp_path, "full-unlocked", f"TESTMON_MAP={MAP}")


def test_tests_names_the_tests_make_test_runs() -> None:
    assert paths_given(REPO_ROOT, "test", "TESTS=tests/test_method.py tests/cli") == ["tests/test_method.py", "tests/cli"]
    assert paths_given(REPO_ROOT, "test") == []


@pytest.mark.parametrize("testmon_map", ["", MAP])
def test_make_full_runs_every_test_whatever_tests_says(testmon_map: str) -> None:
    given = f"TESTMON_MAP={testmon_map}"
    assert paths_given(REPO_ROOT, "full-unlocked", given, "TESTS=tests/test_method.py") == []
    assert paths_given(REPO_ROOT, "full-unlocked", given, env_tests="tests/test_method.py") == []


def test_a_planted_make_test_that_drops_tests_is_found(tmp_path: Path) -> None:
    text = MAKEFILE.read_text()
    assert f"{TESTMON_OFF}) $(TESTS)" in text
    (tmp_path / "Makefile").write_text(text.replace(f"{TESTMON_OFF}) $(TESTS)", f"{TESTMON_OFF})"))
    assert paths_given(tmp_path, "test", "TESTS=tests/test_method.py") == []


def test_a_planted_make_full_that_passes_tests_down_is_found(tmp_path: Path) -> None:
    text = MAKEFILE.read_text()
    assert "test TESTS= " in text
    (tmp_path / "Makefile").write_text(text.replace("test TESTS= ", "test "))
    assert paths_given(tmp_path, "full-unlocked", "TESTS=tests/test_method.py") == ["tests/test_method.py"]


def full_shown(root: Path, *assignments: str) -> list[str]:
    """The lines `make -n -s full-unlocked` shows in root, with the make variables on the command line."""
    env = {k: v for k, v in os.environ.items() if k not in PASSED_DOWN}
    return subprocess.run(["make", "-n", "-s", "full-unlocked", *assignments], cwd=root, env=env, capture_output=True,
                          text=True, check=True).stdout.splitlines()


def test_make_full_holds_testmon_off_and_test_affected_selects_by_it() -> None:
    full = pytest_given(REPO_ROOT, "full-unlocked", "TESTMON_MAP=", env_tests="tests/test_method.py").split()
    assert " ".join(full) == f"{WORKSTEAL} {TESTMON_OFF}" and TESTMON_ON not in full
    assert not [line for line in full_shown(REPO_ROOT, "TESTMON_MAP=") if "testmondata" in line]
    assert pytest_given(REPO_ROOT, "test-affected").split() == [TESTMON_ON]


def test_make_full_given_a_map_records_every_test_afresh_selecting_none_and_saves_the_record_last() -> None:
    """The record is removed before the run, so no earlier record is read, and saved whole, by a rename, after every
    other step, before the pass is recorded on HEAD (tests/test_affected_tests.py runs the recording)."""
    lines = full_shown(REPO_ROOT, f"TESTMON_MAP={MAP}")
    [run] = [line for line in lines if PYTEST_ARGS.search(line)]
    assert PYTEST_ARGS.findall(run)[0].split() == [*WORKSTEAL.split(), TESTMON_RECORDING]
    found = re.search(r"TESTMON_DATAFILE=(\S+) ", run)
    assert found is not None
    record = found[1]
    assert run.startswith(f"rm -f {record} {record}-wal {record}-shm && TESTMON_DATAFILE={record} ")
    assert lines[-2] == f"cp {record} {MAP}.new && mv {MAP}.new {MAP}"
    assert lines[-1].endswith('cranepm record-check "make full"')


def test_a_planted_make_test_that_lets_testmon_run_is_found(tmp_path: Path) -> None:
    text = MAKEFILE.read_text()
    assert f"{TESTMON_OFF}) $(TESTS)" in text
    (tmp_path / "Makefile").write_text(text.replace(f"{TESTMON_OFF}) $(TESTS)", ") $(TESTS)"))
    assert TESTMON_OFF not in pytest_given(tmp_path, "full-unlocked", "TESTMON_MAP=")


def test_a_planted_make_full_that_selects_while_it_records_is_found(tmp_path: Path) -> None:
    text = MAKEFILE.read_text()
    assert f"{TESTMON_RECORDING}," in text
    (tmp_path / "Makefile").write_text(text.replace(f"{TESTMON_RECORDING},", f"{TESTMON_ON},"))
    assert pytest_given(tmp_path, "full-unlocked", f"TESTMON_MAP={MAP}").split() == [*WORKSTEAL.split(), TESTMON_ON]
