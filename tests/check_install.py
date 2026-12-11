"""Install CranePM into a fresh virtual environment with Python alone, and run it there (`make clean-install`;
the release workflow, .github/workflows/release.yml, runs it on the built wheel and on the release from TestPyPI).

    python tests/check_install.py dist/cranepm-<version>-py3-none-any.whl
    python tests/check_install.py --index https://test.pypi.org/simple/ cranepm==<version>

With a wheel, pip installs it, its dependencies from PyPI. With --index, the release alone is fetched from
that index, with no dependencies, retrying while the index catches up, and then installed from the file,
so every dependency still comes from PyPI. Standard library only: the Python running this makes the
environment, and nothing else of its own reaches it.

In a scratch folder, with scratch settings, store and git configuration, so nothing of the user's is read
or written, it runs `cranepm --version`, which must print the version the wheel's name carries, checks that
the commit convention reads the working principles' kinds from the installed package, and runs what a
newcomer runs: `cranepm init` (from their agent's answers file), `cranepm
load`, `cranepm export`, and `cranepm dashboard`, whose index page, every file it names and the data file it must serve
from the installed package; the page and its style sheets must name no other host. The installed
package's description, the text its index page shows, must be the README beside this folder, as
Markdown, and every link and image in it absolute, since PyPI has no file to resolve a relative one
against. PATH holds the
environment and git's folder alone. Exit 0 when all of it holds; otherwise it stops at the first failure,
naming it.
"""

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import venv
from pathlib import Path
from urllib.request import urlopen
from repository_files import README_FILE

ANSWERS = {
    "title": "First plan",
    "human": "Newcomer",
    "timezone": "UTC",
    "purpose": [{"slug": "work-is-planned", "text": "The work is planned."}],
    "intent": [{"slug": "plan-in-cranepm", "text": "Plan the work in CranePM."}],
    "objectives": [{"slug": "plan-loads", "text": "The plan loads.", "check": "cranepm load reports no error"}],
}
LOCAL = re.compile(r"^/(?!/)")  # a path on the same host, never `//host/...`
NAMED = re.compile(r"""(?:src|href)="([^"]+)\"""")
CSS_URL = re.compile(r"""url\(\s*['"]?([^'")]+)""")
LINKED = re.compile(r"""\]\(\s*<?([^)\s>]+)|(?:src|srcset|href)="([^"]+)\"""")  # Markdown links, HTML attributes
ABSOLUTE = re.compile(r"^(?:https://|mailto:|#)")
WAIT = 600  # seconds an index may take to list a release just uploaded
DESCRIBED = ("import importlib.metadata as m, json; d = m.metadata('cranepm'); "
             "print(json.dumps([d['Description-Content-Type'], d.get_payload()]))")
# Where the commit convention reads the working principles from, and the kinds it finds there.
PRINCIPLED = ("from cranepm.cli.commits import kinds_in, working_principles as w; "
              "print(w(), len(kinds_in(w().read_text())) if w().is_file() else 0)")


def fail(why: str) -> None:
    raise SystemExit(f"clean install: {why}")


def run(command: list[str], env: dict[str, str], cwd: Path) -> str:
    done = subprocess.run(command, env=env, cwd=cwd, capture_output=True, text=True)
    if done.returncode != 0:
        fail(f"`{' '.join(command)}` exited {done.returncode}:\n{done.stdout}{done.stderr}")
    return done.stdout


def fetched_release(pip: Path, index: str, requirement: str, into: Path) -> Path:
    """The release's wheel, fetched alone from `index`, retried until the index lists it."""
    deadline = time.monotonic() + WAIT
    while True:
        done = subprocess.run([str(pip), "download", "--no-deps", "--only-binary", ":all:", "--index-url", index,
                               "--dest", str(into), requirement], capture_output=True, text=True)
        wheels = sorted(into.glob("*.whl"))
        if done.returncode == 0 and wheels:
            return wheels[0]
        if time.monotonic() > deadline:
            fail(f"{requirement} is not on {index} after {WAIT} s:\n{done.stderr}")
        time.sleep(20)


def described(python: Path, cwd: Path) -> None:
    """The installed package's description is the README, as Markdown, so its index page is not blank."""
    kind, body = json.loads(run([str(python), "-c", DESCRIBED], dict(os.environ), cwd))
    if kind != "text/markdown" or body.strip() != README_FILE.read_text().strip():
        fail(f"the package's description is not {README_FILE.name} as Markdown: {kind!r}, {len(body or '')} characters")
    relative = [target for pair in LINKED.findall(body) for target in pair if target and not ABSOLUTE.match(target)]
    if relative:
        fail(f"the package's description links relatively, which its index page cannot follow: {relative}")
    print(f"clean install: the package's description is {README_FILE.name}, {len(body)} characters of {kind}")


def principled(python: Path, cwd: Path, environment: Path) -> None:
    """The installed package carries the working principles, and the commit convention reads its kinds there."""
    path, kinds = run([str(python), "-c", PRINCIPLED], dict(os.environ), cwd).strip().rsplit(" ", 1)
    if not Path(path).resolve().is_relative_to(environment.resolve()) or int(kinds) == 0:
        fail(f"the commit convention reads the working principles from {path}, {kinds} kinds, not from the package")
    print(f"clean install: the package carries the working principles, with {kinds} kinds")


def versioned(cranepm: Path, cwd: Path, wheel: Path) -> None:
    """`cranepm --version` prints the version the installed wheel's name carries, the one a release stamps."""
    expected = f"cranepm {wheel.name.split('-')[1]}"
    said = run([str(cranepm), "--version"], dict(os.environ), cwd).strip()
    if said != expected:
        fail(f"`cranepm --version` printed {said!r}, not {expected!r}, the version of {wheel.name}")
    print(f"clean install: `cranepm --version` printed {said}")


def served(env: dict[str, str], cwd: Path, cranepm: Path) -> None:
    """`cranepm dashboard` serves the installed views and the data file it wrote, all from this host."""
    data = cwd / "served.json"
    process = subprocess.Popen([str(cranepm), "dashboard", "--no-browser", "--out", str(data)], env=env, cwd=cwd,
                               stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    try:
        assert process.stdout is not None
        said: list[str] = []  # each step's line, then the address on a line of its own
        while len(said) < 10 and not (said and said[-1].startswith("http://")):
            said.append(process.stdout.readline())
            if not said[-1]:
                break
        if not said[-1].startswith("http://"):
            process.kill()
            fail(f"`cranepm dashboard` did not start: {''.join(said)}{process.communicate()[1]}")
        address = said[-1].strip().rstrip("/")
        index = urlopen(address + "/", timeout=30).read().decode()
        names = NAMED.findall(index)
        if not names or not all(LOCAL.match(name) for name in names):
            fail(f"the index page names a file on another host, or none: {names}")
        for name in names:
            body = urlopen(address + name, timeout=30).read()
            if name.endswith(".css"):
                remote = [u for u in CSS_URL.findall(body.decode()) if re.match(r"^(https?:)?//", u.strip())]
                if remote:
                    fail(f"{name} loads from another host: {remote}")
        served_data = json.loads(urlopen(address + "/dashboard-data.json", timeout=30).read())
        if served_data != json.loads(data.read_text()):
            fail("the served dashboard-data.json is not the file `cranepm dashboard` wrote")
        print(f"clean install: `cranepm dashboard` served the index, its {len(names)} files and the data file at {address}")
    finally:
        process.terminate()
        process.wait(timeout=30)


def main(argv: list[str]) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("package", help="a wheel file, or with --index a requirement such as cranepm==2026.12.1.1")
    parser.add_argument("--index", default=None, help="fetch the release alone from this index (e.g. TestPyPI's)")
    args = parser.parse_args(argv)
    git = shutil.which("git")
    if git is None:
        fail("no git on PATH; cranepm init makes the data home a git repository")
    scratch = Path(tempfile.mkdtemp(prefix="cranepm-clean-install-"))
    environment = scratch / "venv"
    venv.create(environment, with_pip=True, clear=True)
    bin_dir = environment / ("Scripts" if os.name == "nt" else "bin")
    pip, cranepm = bin_dir / "pip", bin_dir / "cranepm"
    package = args.package
    if args.index:
        package = str(fetched_release(pip, args.index, args.package, scratch / "fetched"))
    elif not Path(package).is_file():
        fail(f"no wheel at {package}; `make package` builds one into dist/")
    run([str(pip), "install", "--quiet", "--disable-pip-version-check", str(Path(package).resolve())],
        dict(os.environ), scratch)
    print(f"clean install: installed {Path(package).name} into a fresh environment from {sys.executable}")
    described(bin_dir / "python", scratch)
    versioned(cranepm, scratch, Path(package))
    principled(bin_dir / "python", scratch, environment)

    gitconfig = scratch / "gitconfig"
    gitconfig.write_text("[user]\n\tname = clean install\n\temail = clean-install@example.invalid\n"
                         "[init]\n\tdefaultBranch = main\n")
    path = os.pathsep.join([str(bin_dir), str(Path(git).parent)])
    env = {"PATH": path, "HOME": str(scratch / "home"), "XDG_CONFIG_HOME": str(scratch / "config"),
           "XDG_DATA_HOME": str(scratch / "share"), "GIT_CONFIG_GLOBAL": str(gitconfig), "GIT_CONFIG_NOSYSTEM": "1",
           "LANG": "C.UTF-8"}
    (scratch / "home").mkdir()
    (scratch / "work").mkdir()
    print(f"clean install: PATH is {path}; node there: {shutil.which('node', path=path) or 'none'}")
    answers = scratch / "answers.json"
    answers.write_text(json.dumps({**ANSWERS, "workspace": str(scratch / "work")}))
    run([str(cranepm), "init", "--answers", str(answers), "--settled"], env, scratch)
    print("clean install: `cranepm init` made " + str(scratch / "cranepm-data"))
    print("clean install: " + run([str(cranepm), "load"], env, scratch).strip())
    export = scratch / "export.json"
    print("clean install: " + run([str(cranepm), "export", "--out", str(export)], env, scratch).strip())
    json.loads(export.read_text())
    served(env, scratch, cranepm)
    shutil.rmtree(scratch)
    print("clean install: passed")


if __name__ == "__main__":
    main(sys.argv[1:])
