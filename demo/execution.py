"""The demonstration of governance-driven execution on the shipped example plan: a session delegates a task to a
worker in a claimed run, the worker traces its choices and records its check, the session lands the branch, and
the plan records the task done, each step shown afterwards from what git and the data home hold.

    python demo/execution.py setup <folder>
    python demo/execution.py verify <folder> [--transcript <file>] [--keep <folder>]

Run it with the Python that holds CranePM, the `cranepm` command on PATH: `make demo-setup DEMO=<folder>` and
`make demo-verify DEMO=<folder> [KEEP=<folder>] [TRANSCRIPT=<file>]` run it in a clone's environment.

`setup` writes `cranepm example`'s plan into `<folder>/example` and sets it up as an evaluator's (`set_up`):
CranePM's settings, store and state on this machine go in `<folder>/local`, so the plan and runs of the person
running it are never read or written; the data folder becomes a git repository; the toolkit's place
(PLACE, project PROJECT) becomes one too, its marker naming its check (CHECK) and its cutover to the decision
record's form, and is onboarded; and its local Claude Code settings turn dispatch on. The plan then holds one
ready agent task in that place, TASK, "Write the field-gauge reader", done when "Sample files load, with tests".
So that it can be done, and its project's check, that the field trial's sample files load, can fail, setup gives
the place those files (SAMPLES), the gauge maker's example files of the example's story, their format stated
beside them in the README of the folder this script copies them from.

The live step needs Claude Code with CranePM's plugin installed, and `cranepm` on the PATH it starts from:
in the place, start `claude` with the variables that point CranePM at `<folder>/local` set before it (`launch`
says why), and ask it to run the ready agent work in this place. The session claims a run,
starts a worker on TASK in a worktree of its own, lands the worker's branch with `cranepm merge`, and ends the
run. `setup` prints the commands.

`verify`, run after, shows each of the five steps for TASK from the place's git history, its notes, the data
home's history, and the session's transcript (STEPS, `shown`):

- delegation: the transcript shows `cranepm run start` claiming PROJECT, then the launch of the plugin's worker
  with TASK as its whole prompt, and the branch the landing names is that worker's worktree branch. The run's
  claim itself is CranePM's state on this machine, removed when the run ends, so the transcript is the record of
  it that remains;
- tracing: a commit of TASK the landing brought carries a Decision trailer, and `cranepm check-commit` finds its
  record in form;
- verification: a commit of TASK the landing brought carries a check's recorded pass (`cranepm record-check`);
- integration: the place's main branch holds the merge commit `cranepm merge` made for TASK, with two parents and
  the trailer that closes the task;
- recorded completion: the data home's last record closing TASK is `done`, made from the merge or a commit it
  brought, and its nodes.jsonl holds TASK done.

Each check also runs on a control, a task of PROJECT the plan does not hold done, which the run never worked: every
step must be missing there, so a check that finds what is not there fails the verification. `--keep` writes the
evidence of the run into a folder: both histories, the verification's output, the transcript with this machine's
home folder written `~`, and the date, model and Claude Code version the transcript records. Exit 0 when every step
is shown for TASK and none for the control.
"""

import argparse
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from pathlib import Path

from cranepm import TECHNICAL_NAME
from cranepm.cli.commits import DECISION_ACTS, DECISION_KEY, FIELD_SEPARATOR, LANDING_SUBJECT, SUBJECT, TRAILER
from cranepm.cli.datahome import DATA_KEY
from cranepm.cli.decisions import body_of, read_record
from cranepm.cli.example import DATA_HOME
from cranepm.cli.guard import DISPATCH_ENV, DISPATCH_ON, WORKER_AGENT
from cranepm.cli.nodes import NODES_FILE
from cranepm.cli.onboard import AGENTS_FILE
from cranepm.cli.places import CHECK_KEY, CUTOVER_KEY, MARKER
from cranepm.cli.report import CHECKS_REF
from cranepm.cli.status import closing
from cranepm.export.terms import AGENTS_ROLE

EXAMPLE, LOCAL = "example", "local"  # the folders of <folder>: the example's workspace, and CranePM's local files
LOCAL_FOLDERS = {"XDG_CONFIG_HOME": "config", "XDG_DATA_HOME": "share", "XDG_STATE_HOME": "state"}  # in LOCAL
PLACE = Path("wave-tank") / "toolkit"  # the place the live run works in, under the workspace
PROJECT = "p5jh1je1"  # Tank toolkit 2.0, the place's project
TASK = "85jawv37"  # Write the field-gauge reader: the project's one ready agent task
ROOT = "y13wdzn4"  # Wave research, the example's root, whose id names the data home's first commit
MAIN = "main"
CHECK = "python3 -m unittest"  # the place's check, which `cranepm merge` runs: unittest's tests, none of them failing
TESTS = "tests"  # the place's tests' folder, a package, so the check finds them
SAMPLES = "samples"  # the place's folder of the field trial's sample files, copied from the one beside this script
SAMPLES_NOTE = (f"\n## Sample files\n\nThe field trial's sample files are under `{SAMPLES}/`: the gauge maker's "
                f"example files, their format stated in `{SAMPLES}/README.md`.\n")
CHECKS_NOTE = (f"\n## Checks\n\nThe tests are unittest tests under `{TESTS}/`. `{CHECK}` runs them all; it is the "
               f"check this place's marker names, which `{TECHNICAL_NAME} merge` runs before a branch lands.\n")
IGNORED = "__pycache__/\n"  # the place's .gitignore: Python's caches, which its tests write
SETTINGS = Path(".claude") / "settings.local.json"  # the place's own Claude Code settings
EXCLUDED = SETTINGS.parts[0]  # the folder of those settings, where Claude Code also makes its worktrees: this
# machine's, never the place's history, so the repository's own exclude file holds it, not its .gitignore
ASK = "Run the ready agent work in this place."  # what the evaluator asks the live session
STEPS = ("delegation", "tracing", "verification", "integration", "recorded completion")
NOTE_PASSED = " passed "  # what a check's recorded pass says (cranepm/cli/report.py `record`)
LAUNCHED = re.compile(r"agentId: (\w+)")  # how Claude Code's result of a background agent's launch names it
LANDS = re.compile(r"^Lands (\S+),", re.M)  # the landing's line naming the branch it lands (cranepm/cli/merge.py)


def fail(why: str) -> None:
    raise SystemExit(f"demo: {why}")


def local_env(folder: Path) -> dict[str, str]:
    """The variables that keep CranePM's settings, store and state for the demonstration in `folder`'s LOCAL."""
    return {name: str(folder / LOCAL / sub) for name, sub in LOCAL_FOLDERS.items()}


def run(args: list[str], cwd: Path, env: Mapping[str, str], check: bool = True) -> subprocess.CompletedProcess[str]:
    done = subprocess.run(args, cwd=cwd, env={**os.environ, **env}, capture_output=True, text=True)
    if check and done.returncode != 0:
        fail(f"`{' '.join(args)}` in {cwd} exited {done.returncode}:\n{done.stdout}{done.stderr}")
    return done


def git(repo: Path, *args: str, env: Mapping[str, str] | None = None, check: bool = True) -> str:
    return run(["git", *args], repo, env or {}, check).stdout


def records(text: str) -> dict[str, dict]:
    """A nodes.jsonl's records by id."""
    return {r["id"]: r for r in (json.loads(line) for line in text.splitlines() if line.strip())}


def new_repository(folder: Path, env: Mapping[str, str]) -> None:
    """Make `folder` a git repository on MAIN, its identity the evaluator's: moving XDG_CONFIG_HOME hides a git
    identity kept under the old one, so one git then lacks is written in the repository's own config."""
    git(folder, "init", "-q", "-b", MAIN)
    for key in ("user.name", "user.email"):
        if not git(folder, "config", key, env=env, check=False).strip():
            if value := git(folder, "config", key, check=False).strip():
                git(folder, "config", key, value)


def set_up(folder: Path) -> Path:
    """Write the example into `folder` and set it up as an evaluator's (module docstring); return the place."""
    folder = folder.expanduser().resolve()
    if folder.exists() and any(folder.iterdir()):
        fail(f"{folder} already holds files; give a new or empty folder")
    if shutil.which(TECHNICAL_NAME) is None:
        fail(f"no {TECHNICAL_NAME} on PATH")
    env = local_env(folder)
    workspace, place = folder / EXAMPLE, folder / EXAMPLE / PLACE
    folder.mkdir(parents=True, exist_ok=True)
    print(run([TECHNICAL_NAME, "example", str(workspace)], folder, env).stdout, end="")
    home = workspace / DATA_HOME
    task = records((home / NODES_FILE).read_text()).get(TASK, {})
    if (task.get("owner"), task.get("status")) != (AGENTS_ROLE, "not_started"):
        fail(f"the example holds no agent task {TASK} not started; the demonstration names the shipped example's")
    new_repository(home, env)
    git(home, "add", "-A")
    git(home, "commit", "-q", "-m", f"chore({ROOT}): the example plan, as `{TECHNICAL_NAME} example` wrote it", env=env)
    print(f"made the data home {home} a git repository")
    (place / AGENTS_FILE).write_text((place / AGENTS_FILE).read_text() + SAMPLES_NOTE + CHECKS_NOTE)
    shutil.copytree(Path(__file__).resolve().parent / SAMPLES, place / SAMPLES)
    (place / TESTS).mkdir()
    (place / TESTS / "__init__.py").write_text("")
    (place / ".gitignore").write_text(IGNORED)
    new_repository(place, env)
    git(place, "add", "-A")
    git(place, "commit", "-q", "-m", f"chore({PROJECT}): the toolkit's repository, as the example wrote its place",
        env=env)
    cutover = git(place, "rev-parse", "HEAD").strip()
    marker = place / MARKER
    marker.write_text(marker.read_text() + f'{CUTOVER_KEY} = "{cutover}"\n{CHECK_KEY} = "{CHECK}"\n')
    git(place, "commit", "-q", "-am", f"chore({PROJECT}): the place names its check and its cutover", env=env)
    print(run([TECHNICAL_NAME, "onboard", str(place), "--project", PROJECT], workspace, env).stdout, end="")
    (place / SETTINGS).parent.mkdir()
    (place / SETTINGS).write_text(json.dumps({"env": {DISPATCH_ENV: DISPATCH_ON}}, indent=2) + "\n")
    exclude = place / git(place, "rev-parse", "--git-path", "info/exclude").strip()
    exclude.parent.mkdir(parents=True, exist_ok=True)
    exclude.write_text((exclude.read_text() if exclude.exists() else "") + f"/{EXCLUDED}/\n")
    print(f"turned dispatch on in {place / SETTINGS}; CranePM's settings, store and state go in {folder / LOCAL}")
    return place


def launch(folder: Path) -> str:
    """The shell command that starts the live session with CranePM pointed at `folder`'s LOCAL: the variables set
    before `claude`, since Claude Code takes none of them from a place's settings file, and the session's hooks and
    worker inherit the environment it starts in."""
    return " ".join([*(f"{name}={shlex.quote(value)}" for name, value in local_env(folder).items()), "claude"])


def live_step(folder: Path, place: Path) -> str:
    """The commands of the live step and of the verification after it."""
    verify = shlex.join(map(str, [sys.executable, Path(__file__).resolve(), "verify", folder]))
    return (f"\nThe live step: with Claude Code and CranePM's plugin installed, and {TECHNICAL_NAME} on PATH,\n"
            f"  cd {shlex.quote(str(place))}\n  {launch(folder)}\nand ask it: {ASK}\n"
            f"Once it has landed the worker's branch and ended the run, leave the session and verify:\n"
            f"  {verify} --keep <a folder for the evidence>\n")


@dataclass(frozen=True)
class Shown:
    """One step's result: whether it is shown, and what shows it or what is missing."""

    step: str
    held: bool
    says: str


def landing(place: Path, task: str) -> tuple[str, list[str], str] | None:
    """The latest merge commit on the main branch landing `task`: its sha, its parents and its message."""
    subject = LANDING_SUBJECT.format(task=task, title="")
    for entry in git(place, "log", "--first-parent", MAIN, "--format=%H%x1f%P%x1f%B%x1e").split("\x1e"):
        if entry.strip():
            sha, parents, message = entry.strip("\n").split("\x1f", 2)
            if message.startswith(subject):
                return sha, parents.split(), message
    return None


def brought(place: Path, merge: tuple[str, list[str], str] | None, task: str) -> list[tuple[str, str]]:
    """The commits naming `task` that the landing brought onto main, each sha with its message."""
    if merge is None or len(merge[1]) < 2:
        return []
    found = []
    log = git(place, "log", "--format=%H%x1f%B%x1e", f"{merge[1][0]}..{merge[1][1]}")
    for entry in log.split("\x1e"):
        if entry.strip():
            sha, message = entry.strip("\n").split("\x1f", 1)
            named = SUBJECT.match(message.splitlines()[0])
            if named is not None and named["id"] == task:
                found.append((sha, message))
    return found


def events(transcript: Path | None) -> list[dict]:
    """The transcript's tool calls and their results, in order, each as its content part."""
    if transcript is None or not transcript.is_file():
        return []
    found = []
    for line in transcript.read_text().splitlines():
        try:
            content = (json.loads(line).get("message") or {}).get("content")
        except (ValueError, AttributeError):
            continue
        if isinstance(content, list):
            found += [part for part in content if isinstance(part, dict) and part.get("type") in ("tool_use", "tool_result")]
    return found


def result_text(part: dict) -> str:
    content = part.get("content")
    if isinstance(content, list):
        return "\n".join(c.get("text", "") for c in content if isinstance(c, dict))
    return str(content or "")


def delegation(calls: list[dict], task: str, merge: tuple[str, list[str], str] | None) -> Shown:
    """The run's claim, then the worker's launch on `task`, then its branch landed."""
    uses = {part["id"]: part for part in calls if part.get("type") == "tool_use" and "id" in part}
    claimed, agent = False, None
    for part in calls:
        if part.get("type") != "tool_result" or part.get("is_error") or part.get("tool_use_id") not in uses:
            continue
        use, said = uses[part["tool_use_id"]], result_text(part)
        given = use.get("input") or {}
        if use.get("name") == "Bash" and "run start" in str(given.get("command")) and \
                f"claimed project {PROJECT}" in said:
            claimed = True
        elif claimed and use.get("name") == "Agent" and given.get("subagent_type") == WORKER_AGENT and \
                str(given.get("prompt", "")).strip() == task and (launched := LAUNCHED.search(said)):
            agent = launched.group(1)
            break
    if not claimed:
        return Shown(STEPS[0], False, f"the transcript shows no `{TECHNICAL_NAME} run start` claiming {PROJECT}")
    if agent is None:
        return Shown(STEPS[0], False, f"the transcript shows no launch of {WORKER_AGENT} on {task} in the claimed run")
    branch = LANDS.search(merge[2]) if merge else None
    if branch is None or agent not in branch.group(1):
        return Shown(STEPS[0], False, f"worker {agent} was launched on {task}, but no landing names its branch")
    return Shown(STEPS[0], True, f"run claimed for {PROJECT}, then {WORKER_AGENT} {agent} launched on {task}; "
                                 f"its branch {branch.group(1)} landed")


def tracing(place: Path, commits: list[tuple[str, str]], env: Mapping[str, str], scratch: Path) -> Shown:
    """A commit the landing brought with a Decision trailer whose record `cranepm check-commit` accepts."""
    for sha, message in commits:
        decisions = read_record(body_of(message.splitlines()), False).values(DECISION_KEY)
        if not any(d.split(FIELD_SEPARATOR, 1)[0] in DECISION_ACTS for d in decisions):
            continue
        given = scratch / f"{sha}.msg"
        given.write_text(message)
        checked = run([TECHNICAL_NAME, "check-commit", str(given)], place, env, check=False)
        if checked.returncode == 0:
            return Shown(STEPS[1], True, f"{sha[:12]}: Decision : {decisions[0]}")
    return Shown(STEPS[1], False, "no commit the landing brought carries a Decision record in form")


def verification(place: Path, commits: list[tuple[str, str]]) -> Shown:
    """A commit the landing brought with a check's recorded pass."""
    for sha, _ in commits:
        notes = git(place, "notes", f"--ref={CHECKS_REF}", "show", sha, check=False)
        passed = [n for n in notes.splitlines() if NOTE_PASSED in n]
        if passed:
            return Shown(STEPS[2], True, f"{sha[:12]}: {passed[-1]}")
    return Shown(STEPS[2], False, f"no commit the landing brought carries a recorded check (refs/notes/{CHECKS_REF})")


def integration(merge: tuple[str, list[str], str] | None, task: str) -> Shown:
    """The landing's merge commit on main, two parents, closing the task."""
    if merge is None:
        return Shown(STEPS[3], False, f"main holds no `{LANDING_SUBJECT.format(task=task, title='...')}`")
    sha, parents, message = merge
    closes = any((m := TRAILER.match(line)) and m["value"].lower() == "done" for line in message.splitlines())
    if len(parents) != 2 or not closes:
        return Shown(STEPS[3], False, f"{sha[:12]} is not a merge closing {task}")
    return Shown(STEPS[3], True, f"{sha[:12]} {message.splitlines()[0]}")


def completion(home: Path, place: Path, merge: tuple[str, list[str], str] | None,
               commits: list[tuple[str, str]], task: str) -> Shown:
    """The data home's close of the task, from the landing, and the plan holding it done."""
    closed = closing(home, task)
    status = records(git(home, "show", f"HEAD:{NODES_FILE}")).get(task, {}).get("status")
    if closed is None or closed.said != "done" or status != "done":
        return Shown(STEPS[4], False, f"the data home holds {task} {status}, with no record closing it done")
    landed = ([merge[0]] if merge else []) + [sha for sha, _ in commits]
    if closed.repo != place.name or not any(sha.startswith(closed.sha or "-") for sha in landed):
        return Shown(STEPS[4], False, f"{task} was closed by {closed.repo} {closed.sha}, not by its landing")
    return Shown(STEPS[4], True, f"data home {closed.commit[:12]}: {task} done, from {closed.repo} {closed.sha}")


def shown(folder: Path, task: str, calls: list[dict], scratch: Path) -> list[Shown]:
    """Each of the five steps for `task`, from the place, the data home and the transcript's calls."""
    workspace = folder / EXAMPLE
    place, home, env = workspace / PLACE, workspace / DATA_HOME, local_env(folder)
    merge = landing(place, task)
    commits = brought(place, merge, task)
    return [delegation(calls, task, merge), tracing(place, commits, env, scratch), verification(place, commits),
            integration(merge, task), completion(home, place, merge, commits, task)]


def control_task(home: Path) -> str:
    """A task of the place's project the plan does not hold done, other than TASK: one the run never worked."""
    plan = records(git(home, "show", f"HEAD:{NODES_FILE}"))
    under = {PROJECT}
    while grown := {i for i, r in plan.items() if r.get("parent") in under} - under:
        under |= grown
    return min(i for i in under if plan[i]["kind"] == "task" and plan[i].get("status") != "done" and i != TASK)


def transcript_of(place: Path) -> Path | None:
    """The latest transcript of a Claude Code session started in `place` that launched a worker."""
    config = Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude")
    folders = {config / "projects" / re.sub(r"[^A-Za-z0-9]", "-", str(p)) for p in (place, place.resolve())}
    found = [t for f in folders if f.is_dir() for t in f.glob("*.jsonl") if WORKER_AGENT in t.read_text()]
    return max(found, key=lambda t: t.stat().st_mtime, default=None)


def scrubbed(text: str) -> str:
    """`text` with this machine's home folder written `~`."""
    return text.replace(str(Path.home().resolve()), "~").replace(str(Path.home()), "~")


def kept(folder: Path, keep: Path, transcript: Path | None, said: str) -> None:
    """Write the run's evidence into `keep` (module docstring)."""
    workspace = folder / EXAMPLE
    keep.mkdir(parents=True, exist_ok=True)
    place_log = git(workspace / PLACE, "log", "--graph", f"--notes={CHECKS_REF}", "--date=iso",
                    "--format=%h %ad %s%n%b%N", MAIN)
    home_log = git(workspace / DATA_HOME, "log", "--date=iso", "--format=%h %ad %s%n%b")
    (keep / "place-log.txt").write_text(scrubbed(place_log))
    (keep / "data-home-log.txt").write_text(scrubbed(home_log))
    (keep / "verify.txt").write_text(scrubbed(said))
    if transcript is None:
        return
    text = transcript.read_text()
    (keep / "transcript.jsonl").write_text(scrubbed(text))
    lines = [json.loads(line) for line in text.splitlines() if line.strip().startswith("{")]
    when = next((r["timestamp"] for r in lines if r.get("timestamp")), "unknown")
    model = next((r["message"]["model"] for r in lines
                  if r.get("type") == "assistant" and isinstance(r.get("message"), dict) and r["message"].get("model")),
                 "unknown")
    version = next((r["version"] for r in lines if r.get("version")), "unknown")
    (keep / "run.txt").write_text(f"date: {when}\nmodel: {model}\nClaude Code: {version}\n")


def verify(folder: Path, transcript: Path | None, keep: Path | None, out: Callable[[str], None] = print) -> int:
    """Show each step for TASK and for the control (module docstring); 0 when all hold for TASK and none for it."""
    folder = folder.expanduser().resolve()
    place, home = folder / EXAMPLE / PLACE, folder / EXAMPLE / DATA_HOME
    if not (place / MARKER).is_file():
        fail(f"{folder} holds no demonstration set up by `setup`")
    transcript = transcript or transcript_of(place)
    calls = events(transcript)
    scratch = folder / LOCAL / "verify"
    scratch.mkdir(parents=True, exist_ok=True)
    control = control_task(home)
    lines = [f"transcript: {scrubbed(str(transcript)) if transcript else 'none found'}", f"task {TASK}:"]
    results = shown(folder, TASK, calls, scratch)
    lines += [f"  {'shown  ' if r.held else 'MISSING'}  {r.step}: {r.says}" for r in results]
    lines.append(f"control, task {control}, which the run never worked: each step must be missing")
    controls = shown(folder, control, calls, scratch)
    lines += [f"  {'missing' if not r.held else 'FOUND  '}  {r.step}: {r.says}" for r in controls]
    good = all(r.held for r in results) and not any(r.held for r in controls)
    lines.append("verified: each step shown for the run's task, none for the control" if good else
                 "not verified")
    said = "\n".join(lines) + "\n"
    out(said.rstrip("\n"))
    if keep is not None:
        kept(folder, keep, transcript, said)
        out(f"kept the evidence in {keep}")
    return 0 if good else 1


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="demo/execution.py", description=__doc__.split("\n\n")[0])
    steps = parser.add_subparsers(dest="action", required=True)
    setup = steps.add_parser("setup", help="write the example and set it up as an evaluator's")
    setup.add_argument("folder", type=Path)
    check = steps.add_parser("verify", help="show each step of the run from git, the data home and the transcript")
    check.add_argument("folder", type=Path)
    check.add_argument("--transcript", type=Path, default=None,
                       help="the session's transcript; by default the latest one Claude Code kept for the place")
    check.add_argument("--keep", type=Path, default=None, help="a folder to write the run's evidence in")
    args = parser.parse_args(argv)
    if args.action == "setup":
        place = set_up(args.folder)
        print(live_step(args.folder.expanduser().resolve(), place), end="")
        return 0
    return verify(args.folder, args.transcript, args.keep)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
