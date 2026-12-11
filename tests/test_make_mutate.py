"""`make mutate` tests every mutant afresh and fails when mutmut run fails: it clears mutants/, mutmut's copy and its
cached results, before mutmut run, so no result or test file of an earlier tree survives into the run, and it prints
the surviving mutants only once the run has passed, so a run that cannot collect its tests fails the target rather
than ending in the results of mutants never checked.

Each check runs the target in a scratch copy of the Makefile, with RUN, the prefix the target runs mutmut by, set to a
stand-in that records each call and fails `mutmut run` where the check asks, and an `rm` ahead on PATH that records
its call and removes nothing; the planted fault is the recipe that ran the two commands apart, whose exit was the
second's."""

import os
import stat
import subprocess
from pathlib import Path

import pytest
from scratch_copy import plant, repository_copy

RECIPE = "rm -rf mutants && OBJC_DISABLE_INITIALIZE_FORK_SAFETY=YES $(RUN) mutmut run && $(RUN) mutmut results"
APART = "OBJC_DISABLE_INITIALIZE_FORK_SAFETY=YES $(RUN) mutmut run; $(RUN) mutmut results"  # the recipe before
CALLS = "MUTATE_CALLS"  # the file each stand-in appends its call to
FAILS = "MUTATE_RUN_FAILS"  # set, the stand-in's mutmut run exits 1


def stand_in(path: Path, body: str) -> Path:
    path.write_text(f'#!/bin/sh\necho "{path.name} $*" >> "${CALLS}"\n{body}')
    path.chmod(path.stat().st_mode | stat.S_IXUSR)
    return path


def mutate(root: Path, run_fails: bool) -> tuple[int, list[str]]:
    """make mutate's exit in root, and the calls it made, in order, with mutmut run failing where run_fails says."""
    bin_folder = root / "bin"
    bin_folder.mkdir()
    stand_in(bin_folder / "rm", "")
    run = stand_in(root / "run", f'[ "$2" = run ] && [ -n "${FAILS}" ] && exit 1\nexit 0\n')
    calls = root / "calls"
    env = {k: v for k, v in os.environ.items() if not k.startswith("MAKE")} | {
        "PATH": os.pathsep.join([str(bin_folder), os.environ["PATH"]]), CALLS: str(calls),
        **({FAILS: "1"} if run_fails else {})}
    done = subprocess.run(["make", "-s", "mutate", f"RUN={run}"], cwd=root, env=env, capture_output=True, text=True)
    return done.returncode, calls.read_text().splitlines()


@pytest.fixture
def makefile(tmp_path: Path) -> Path:
    return repository_copy(tmp_path, ["Makefile"])


def test_a_run_that_fails_fails_the_target_before_its_results(makefile: Path) -> None:
    code, calls = mutate(makefile, run_fails=True)
    assert code != 0
    assert calls == ["rm -rf mutants", "run mutmut run"]


def test_a_run_that_passes_starts_from_no_mutants_and_prints_the_results(makefile: Path) -> None:
    code, calls = mutate(makefile, run_fails=False)
    assert code == 0
    assert calls == ["rm -rf mutants", "run mutmut run", "run mutmut results"]


def test_a_planted_recipe_that_runs_the_two_apart_is_found(makefile: Path) -> None:
    plant(makefile / "Makefile", RECIPE, APART)
    code, calls = mutate(makefile, run_fails=True)
    assert code == 0  # the failure the recipe hid
    assert "rm -rf mutants" not in calls
