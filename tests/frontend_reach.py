"""Whether `make full` runs the frontend's tests and the browser tests (make frontend, make e2e): only where the work
can reach them.

    python tests/frontend_reach.py

The frontend's tests read the frontend and, outside it, the contract's schema and fixture and the brand's assets; the
fixture is what the Python that shapes the data file writes (`make fixture`). So the work reaches them where a path it
changed lies under REACHES: the frontend, the contract and the brand; the Python that writes the data file, the
engine's schedule and the store it reads, the export's writer and models, and the commands that make the fixture,
which live in cranepm/cli/exporting.py, and the modules they import, onboard.py among them, whose agent instructions
the example writes in its places; the small example's plan, which the fixture is made from; the Makefile, which
runs them, environment.yml, which pins Node; and this file. cranepm/cli/main.py, which holds every other command,
lies off it: making the fixture runs there only its entry, ENTRY in tests/test_frontend_reach.py, which parses the
arguments and hands the command over, and make fixture, in every make full, diffs the data file the commands make
against the contract's fixture. tests/test_frontend_reach.py holds REACHES to what making the fixture runs.

The work is what changed since it left MAIN: its commits, staged and unstaged changes and untracked files. Every
other case runs them: CI set, as GitHub Actions sets it, for every pull request's and release's checks; HEAD on MAIN
or detached; no MAIN to compare with; and git failing.

It prints SKIP on its output when the work reaches neither, and nothing there otherwise; on its error, the decision
and why. The Makefile runs them unless it reads SKIP, so a crash here runs them.
"""

import os
import subprocess
import sys
from collections.abc import Mapping
from pathlib import Path

MAIN = "main"  # the branch the work is compared with, as make commits' RANGE names it
SKIP = "skip"
CI = "CI"  # the variable a CI runner sets, as GitHub Actions does
SELF = "tests/frontend_reach.py"
REACHES = (
    "frontend/", "contract/", "brand/",
    "src/cranepm/__init__.py", "src/cranepm/domain/", "src/cranepm/engine/", "src/cranepm/store/",
    "src/cranepm/export/", "src/cranepm/example/small/",
    *(f"src/cranepm/cli/{name}.py" for name in (
        "baselines", "datahome", "drafts", "edit", "example", "exporting", "governance", "hook", "inputs",
        "node_models", "nodes", "onboard", "places", "reads", "scheduling")),
    "Makefile", "environment.yml", SELF,
)
SHOWN = 3  # the paths a message names before it counts the rest


def reaches(path: str) -> bool:
    """Whether a change to `path`, relative to the repository's top, can reach the frontend's or the browser tests."""
    return any(path == reach or reach.endswith("/") and path.startswith(reach) for reach in REACHES)


def _git(top: Path, env: Mapping[str, str], *args: str, check: bool = True) -> str:
    return subprocess.run(["git", "-C", str(top), *args], capture_output=True, text=True, check=check,
                          env=dict(env)).stdout


def _named(paths: list[str]) -> str:
    more = len(paths) - SHOWN
    return ", ".join(paths[:SHOWN]) + (f" and {more} more" if more > 0 else "")


def decide(top: Path, env: Mapping[str, str]) -> tuple[bool, str]:
    """Whether the frontend's and the browser tests run for the work in the repository at `top`, and why."""
    if env.get(CI):
        return True, f"{CI} is set"
    try:
        branch = _git(top, env, "rev-parse", "--abbrev-ref", "HEAD").strip()
        if branch == MAIN:
            return True, f"HEAD is on {MAIN}"
        if branch == "HEAD":
            return True, "HEAD is detached"
        if not _git(top, env, "rev-parse", "--verify", "--quiet", f"refs/heads/{MAIN}", check=False).strip():
            return True, f"there is no {MAIN} to compare the work with"
        base = _git(top, env, "merge-base", MAIN, "HEAD").strip()
        changed = sorted(set(_git(top, env, "diff", "--name-only", "--no-renames", base).splitlines())
                         | set(_git(top, env, "ls-files", "--others", "--exclude-standard").splitlines()))
    except (OSError, subprocess.CalledProcessError) as failed:
        stderr = getattr(failed, "stderr", "") or ""
        return True, f"git cannot name the work: {stderr.strip() or failed}"
    reaching = [path for path in changed if reaches(path)]
    if reaching:
        return True, f"the work since {MAIN} changes {_named(reaching)}"
    return False, (f"nothing the work changed since {MAIN} ({len(changed)} path{"" if len(changed) == 1 else "s"}) reaches them, by {SELF}'s REACHES; "
                   "`make frontend e2e` runs them")


def main() -> int:
    run, why = decide(Path.cwd(), os.environ)
    print(f"make full {'runs' if run else 'skips'} the frontend and browser tests: {why}", file=sys.stderr, flush=True)
    if not run:
        print(SKIP)
    return 0


if __name__ == "__main__":
    sys.exit(main())
