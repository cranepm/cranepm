"""make full runs the frontend's tests and the browser tests only where the work can reach them (tests/frontend_reach.py).

- On a scratch repository, work on a branch that changes a path under REACHES, Python that shapes the data file among
  them, committed or not, runs them, naming the path; work off it, a change to cli/main.py's other commands among it,
  skips them, saying why and how to run them; CI set, HEAD on main or detached, and no main run them.
- The Makefile's full tier, dry run on a scratch copy, runs make frontend and make e2e for work on the boundary, not
  for work off it, and does when the decider crashes.
- REACHES holds every source file that making the fixture runs, in a fresh interpreter, and every module the export's
  writer imports, but cli/main.py, of which making the fixture runs only ENTRY; the trace finds the writer and
  cli/exporting.py, so it could find a file left out, and finds main.py's entry, so it could find more of main.py.
"""

import json
import subprocess
from pathlib import Path

import pytest

import frontend_reach
from conftest import cranepm_program
from frontend_reach import CI, MAIN, SELF, SKIP, decide, reaches
from scratch_copy import repository_copy
from scratch_git import commit_file, git, git_env, new_repo
from session_machine import REPO_ROOT

ON = "src/cranepm/export/writer.py"   # Python that shapes the data file
OFF = "src/cranepm/cli/merge.py"      # Python that does not
DISPATCH = "src/cranepm/cli/main.py"  # every other command, which hands load, export and example to EXPORTING
EXPORTING = "src/cranepm/cli/exporting.py"
# What making the fixture runs in DISPATCH: the arguments parsed
ENTRY = ("main", "build_parser", "VersionAction.__init__", "RenamedSwitch.__init__")


def env_for(repo: Path, **extra: str) -> dict[str, str]:
    """The decider's environment in `repo`: the test's, less CI, which a CI runner sets, and with `extra`."""
    return {k: v for k, v in git_env(repo).items() if k != CI} | extra


@pytest.fixture
def work(tmp_path: Path) -> Path:
    """A repository holding ON and OFF on main, checked out on a branch of work with no change yet."""
    repo = new_repo(tmp_path / "repo", hooks=False)
    for path in (ON, OFF, DISPATCH, "frontend/src/app.ts"):
        commit_file(repo, path, "first\n", f"add {path}", hooks=False)
    git(repo, "checkout", "-q", "-b", "work", hooks=False)
    return repo


def test_python_on_the_boundary_runs_them_and_names_it(work: Path) -> None:
    commit_file(work, ON, "changed\n", "change the writer", hooks=False)
    assert decide(work, env_for(work)) == (True, f"the work since {MAIN} changes {ON}")


@pytest.mark.parametrize("off", (OFF, DISPATCH))
def test_python_off_the_boundary_skips_them_saying_why_and_how_to_run_them(work: Path, off: str) -> None:
    commit_file(work, off, "changed\n", f"change {off}", hooks=False)
    run, why = decide(work, env_for(work))
    assert not run
    assert why == (f"nothing the work changed since {MAIN} (1 path) reaches them, by {SELF}'s REACHES; "
                   "`make frontend e2e` runs them")


def test_the_frontend_and_each_kind_of_change_reach_them(work: Path) -> None:
    (work / "frontend/src/app.ts").write_text("unstaged\n")
    assert decide(work, env_for(work))[0]
    git(work, "add", "frontend/src/app.ts", hooks=False)
    assert decide(work, env_for(work))[0]                                    # staged
    git(work, "reset", "-q", "--hard", hooks=False)
    assert not decide(work, env_for(work))[0]
    (work / "contract").mkdir()
    (work / "contract" / "new.json").write_text("{}\n")                      # untracked
    assert decide(work, env_for(work)) == (True, f"the work since {MAIN} changes contract/new.json")


def test_ci_main_a_detached_head_and_no_main_run_them(work: Path) -> None:
    assert decide(work, env_for(work, **{CI: "true"})) == (True, f"{CI} is set")
    git(work, "checkout", "-q", MAIN, hooks=False)
    assert decide(work, env_for(work)) == (True, f"HEAD is on {MAIN}")
    git(work, "checkout", "-q", "--detach", hooks=False)
    assert decide(work, env_for(work)) == (True, "HEAD is detached")
    git(work, "checkout", "-q", "work", hooks=False)
    git(work, "branch", "-q", "-m", MAIN, "trunk", hooks=False)
    assert decide(work, env_for(work)) == (True, f"there is no {MAIN} to compare the work with")


def test_outside_a_repository_runs_them(tmp_path: Path) -> None:
    run, why = decide(tmp_path, env_for(tmp_path))
    assert run and why.startswith("git cannot name the work: ")


def test_it_prints_skip_only_when_it_skips(work: Path, monkeypatch: pytest.MonkeyPatch,
                                           capsys: pytest.CaptureFixture[str]) -> None:
    monkeypatch.chdir(work)
    monkeypatch.delenv(CI, raising=False)
    commit_file(work, OFF, "changed\n", "change the merge", hooks=False)
    assert frontend_reach.main() == 0
    assert capsys.readouterr().out == f"{SKIP}\n"
    commit_file(work, ON, "changed\n", "change the writer", hooks=False)
    assert frontend_reach.main() == 0
    out, err = capsys.readouterr()
    assert out == "" and err == f"make full runs the frontend and browser tests: the work since {MAIN} changes {ON}\n"


# ----- the Makefile's full tier, dry run -----

def frontend_runs(repo: Path) -> bool:
    """Whether `make -n full-unlocked` in `repo` would run make frontend and make e2e: the dry run runs the decider,
    since its line runs make."""
    shown = subprocess.run(["make", "-n", "-s", "full-unlocked"], cwd=repo, capture_output=True, text=True,
                           env={k: v for k, v in env_for(repo).items() if k not in ("MAKEFLAGS", "MFLAGS", "MAKELEVEL")},
                           check=True).stdout
    return ("npm test" in shown) and ("playwright test" in shown)


@pytest.fixture
def copy(tmp_path: Path) -> Path:
    """A repository holding this one's Makefile and decider, and ON, OFF and DISPATCH, on a branch of work with no
    change."""
    repo = new_repo(tmp_path / "copy", hooks=False)
    repository_copy(repo, ("Makefile", SELF))
    for path in (ON, OFF, DISPATCH):
        (repo / path).parent.mkdir(parents=True, exist_ok=True)
        (repo / path).write_text("first\n")
    git(repo, "add", "-A", hooks=False)
    git(repo, "commit", "-q", "-m", "the copy", hooks=False)
    git(repo, "checkout", "-q", "-b", "work", hooks=False)
    return repo


def test_the_full_tier_runs_them_for_work_on_the_boundary_alone(copy: Path) -> None:
    commit_file(copy, OFF, "changed\n", "change the merge", hooks=False)
    commit_file(copy, DISPATCH, "changed\n", "change another command", hooks=False)
    assert not frontend_runs(copy)
    commit_file(copy, ON, "changed\n", "change the writer", hooks=False)
    assert frontend_runs(copy)


def test_the_full_tier_runs_them_when_the_decider_crashes(copy: Path) -> None:
    commit_file(copy, OFF, "changed\n", "change the merge", hooks=False)
    git(copy, "checkout", "-q", MAIN, hooks=False)
    (copy / SELF).write_text("raise SystemExit('a planted crash')\n")
    git(copy, "commit", "-q", "-am", "a crashing decider", hooks=False)
    git(copy, "checkout", "-q", "work", hooks=False)
    git(copy, "rebase", "-q", MAIN, hooks=False)
    assert frontend_runs(copy)



# ----- REACHES holds what shapes the data file -----

# A fresh interpreter, so no module is already loaded, making the fixture in the folder it is given: the source files of the modules the writer imports, then of
# every function that making the fixture runs, as make fixture makes it, with the commands' modules imported first,
# so a module counts where its code runs. It prints each as its file, relative to the repository's top, and the
# function's qualified name, a module's body as <module>.
TRACE = """
import json, os, sys
from pathlib import Path
import cranepm.export.writer
ran = {(m.__file__, "<module>") for name, m in list(sys.modules.items()) if name.startswith("cranepm")}
import cranepm.cli.main
sys.setprofile(lambda frame, event, arg: ran.add((frame.f_code.co_filename, frame.f_code.co_qualname)))
home = Path(sys.argv[1])
os.environ["XDG_CONFIG_HOME"] = str(home / "config")
for argv in (["example", "--small", str(home / "example")],
             ["load", "--data-home", str(home / "example" / "data"), "--db", str(home / "store.db")],
             ["export", "--db", str(home / "store.db"), "--data-date", "2026-11-16T14:00:00Z",
              "--out", str(home / "out.json")]):
    assert cranepm.cli.main.main(argv) == 0, argv
sys.setprofile(None)
top = Path(cranepm.__file__).resolve().parents[2]
print(json.dumps(sorted([str(Path(f).resolve().relative_to(top)), name] for f, name in ran
                        if Path(f).resolve().is_relative_to(top / "src"))))
"""


@pytest.mark.as_program
def test_reaches_holds_every_source_file_making_the_fixture_runs_and_the_writer_imports(tmp_path: Path) -> None:
    done = subprocess.run([*cranepm_program(TRACE), str(tmp_path)], capture_output=True, text=True, check=True)
    traced = json.loads(done.stdout.splitlines()[-1])
    files = {path for path, _ in traced}
    assert {ON, EXPORTING, "src/cranepm/export/contract_models.py", "src/cranepm/cli/scheduling.py"} <= files
    assert sorted({path for path in files if not reaches(path)}) == [DISPATCH]
    assert sorted({name for path, name in traced if path == DISPATCH}) == sorted(ENTRY)
    assert not reaches(OFF) and not reaches(DISPATCH) and reaches(ON) and reaches(EXPORTING) and reaches(SELF)
