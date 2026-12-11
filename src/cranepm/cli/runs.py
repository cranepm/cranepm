"""`cranepm run start`, `cranepm run end` and `cranepm run list`: one run of a project's workers at a time.

Two runs on one project would start the same ready tasks twice, and a worktree sweep made while a run is live
could remove a worker's new worktree before its first commit. So a run, a lead's or that of the session the human
works in, which runs the workers itself, claims its project before it starts any task, and releases it when it ends; a second claim on the project is refused while the first is
live, and a sweep asks which runs are live before it removes anything.

The claim is a run file, `<project>.json` in the runs folder of CranePM's local state on this machine,
beside the store, never in the data home, which holds the plan rather than who is working it now. It is a
file, since every session on the machine reads it, where an environment variable one session sets reaches
no other. It holds (Run) the project, the place the run started in, the session, the claiming process and
when that process started, when the claim was made, and the data home's revision then: the run's start,
which `cranepm check-found --since` reads.

The claiming process is the agent tool's, which lives as long as its session: Claude Code names it in
PROCESS_ENV and the session in SESSION_ENV in every shell command it runs. In another tool the process is
the one that ran cranepm, a terminal's shell, and the session is unnamed. A claim whose process has exited,
or whose process id now names a process started at another time, is stale: `run start` and `run list`
clear it, saying so. Every read and change of the run files is made under one lock, so two leads claiming
at once never both hold the project.

`run end` releases the place's project's claim when this session's process holds it, and refuses one
another live run holds, naming it. `run list` prints each live run, one line each; given a folder, only
those whose project has a place in the git repository that holds the folder, a marker the repository holds
naming the project.

Whoever runs the workers can stop the run or halt it, from any session: `run stop` winds it down, `run halt` ends
it at once, and either keeps the claim, so no other lead starts the project's work meanwhile. The run file holds
the run's state (RUNNING, STOPPING or HALTED), when it was stopped or halted, and each worker launch the lead
asked for, in order, with the refusal of each Claude Code's permission classifier refused and the maintainer's
decision task that holds it, and the agent id of each worker that has ended, as Claude Code names the subagent in
the input of its final report, which the guard reads (cranepm/cli/guard.py `record_report`), so the run counts the
workers still running (`Run.running`). The guard
(cranepm/cli/guard.py) reads them: it records each launch, refuses a launch while the run is not RUNNING or while the
run's last refusals in a row hold three decisions still open (REFUSALS_THAT_STOP), refuses the session's own launch
while the workers still running fill the agents' capacity (`launch`), and holds a worker in a stopping run to its
wind-down for GRACE, then to its report alone.
`run stop` waits out the grace, so whoever stopped the run stops each worker still running when it returns.
"""

import ctypes
import fcntl
import json
import os
import struct
import subprocess
import sys
from collections.abc import Callable, Iterator
from contextlib import contextmanager
import time
from dataclasses import asdict, dataclass, field, replace
from datetime import datetime, timedelta, timezone
from pathlib import Path

from cranepm.cli.inputs import InputError, short
from cranepm.cli.places import MARKER, read_marker

RUNS = "runs"  # the folder of run files, beside the store
LOCK = ".lock"  # the lock every read and change of the run files holds
SESSION_ENV = "CLAUDE_CODE_SESSION_ID"  # the session, as Claude Code names it in each shell command
PROCESS_ENV = "CLAUDE_PID"  # the Claude Code process, which lives as long as its session
UNNAMED = "unnamed"  # the session of a claim made outside Claude Code
RUNNING, STOPPING, HALTED = "running", "stopping", "halted"  # a run's states
GRACE = timedelta(minutes=3)  # how long a stopping run's workers may commit and report: a commit's fast tier and a
# report take about a minute in this repository, so three leave room for a slower machine and still end the run soon
REFUSALS_THAT_STOP = 3  # the refused launches in a row, their decisions still open, that stop a run's launches
STAMP = "%Y-%m-%dT%H:%M:%SZ"  # how a run file writes a time, in UTC
LIBPROC = "/usr/lib/libproc.dylib"  # macOS's reader of the process table
PROC_PIDTBSDINFO, BSD_INFO_SIZE, BSD_START = 3, 136, 120  # libproc.h: the BSD record, its size, its start's offset
LSTART = "%a %b %e %H:%M:%S %Y"  # `ps -o lstart`'s form, in the C locale


@dataclass(frozen=True)
class Run:
    """A run, as its run file holds it: `process_started` is the claiming process's start, as `ps`
    gives it, so a reused process id never counts as the claiming process."""

    project: str
    place: str
    session: str
    process: int
    process_started: str
    started: str
    revision: str
    state: str = RUNNING
    stopped: str = ""  # when the run was stopped or halted
    launches: list[dict[str, str]] = field(default_factory=list)  # each launch asked for, in order: its `task`, and
    # for one the classifier refused, the `refused` reason and the `decision` task that holds it
    ended: list[str] = field(default_factory=list)  # the agent id of each worker of the run that has ended, once each

    def described(self) -> str:
        return (f"project {self.project} is claimed by the run of session {self.session} (process {self.process}), "
                f"started {self.started} in {short(self.place)}" + ("" if self.state == RUNNING else
                                                                         f", {self.state} since {self.stopped}"))

    def grace_ends(self) -> datetime:
        """When a stopping run's grace ends."""
        return datetime.strptime(self.stopped, STAMP).replace(tzinfo=timezone.utc) + GRACE

    def launched(self) -> list[str]:
        """The tasks of the launches the classifier did not refuse, each once, in order."""
        return list(dict.fromkeys(launch["task"] for launch in self.launches if not launch.get("refused")))

    def running(self) -> int:
        """How many of the run's workers still run: its launches the classifier did not refuse, each counted, since a
        task's worker may be launched again, less the workers that have ended."""
        return max(0, sum(1 for launch in self.launches if not launch.get("refused")) - len(self.ended))

    def refusals_in_a_row(self) -> list[str]:
        """The decision tasks of the run's last refused launches in a row, the latest last."""
        found: list[str] = []
        for launch in reversed(self.launches):
            if not launch.get("refused"):
                break
            found.insert(0, launch["decision"])
        return found


def process_started(pid: int) -> str | None:
    """When process `pid` started, as `ps -o lstart` gives it; None when no such process of this user runs. On
    macOS it is read from the system's process table (libproc), since `ps` there runs as root, which a worker's
    shell command, held by the guard's sandbox (cranepm/cli/hold.py), may not start."""
    if sys.platform == "darwin":
        return _darwin_started(pid)
    shown = subprocess.run(["ps", "-o", "lstart=", "-p", str(pid)], capture_output=True, text=True,
                           env={**os.environ, "LC_ALL": "C"})
    return (shown.stdout.strip() or None) if shown.returncode == 0 else None


def _darwin_started(pid: int) -> str | None:
    """`process_started` on macOS: the start in the process's BSD record (PROC_PIDTBSDINFO, a `proc_bsdinfo` of
    BSD_INFO_SIZE bytes whose start in seconds lies at BSD_START), in `ps`'s form."""
    record = ctypes.create_string_buffer(BSD_INFO_SIZE)
    if ctypes.CDLL(LIBPROC).proc_pidinfo(pid, PROC_PIDTBSDINFO, ctypes.c_uint64(0), record, BSD_INFO_SIZE) != BSD_INFO_SIZE:
        return None
    return time.strftime(LSTART, time.localtime(struct.unpack_from("=Q", record.raw, BSD_START)[0]))


def this_session() -> tuple[str, int]:
    """The session running this command and its process: Claude Code's, else this command's parent."""
    return os.environ.get(SESSION_ENV) or UNNAMED, int(os.environ.get(PROCESS_ENV) or os.getppid())


@contextmanager
def held(folder: Path) -> Iterator[None]:
    """Hold the run files' lock, an exclusive `flock` on LOCK in `folder`, for a read and change of them."""
    folder.mkdir(parents=True, exist_ok=True)
    with (folder / LOCK).open("a") as handle:
        fcntl.flock(handle, fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(handle, fcntl.LOCK_UN)


def read(path: Path) -> Run:
    try:
        return Run(**json.loads(path.read_text()))
    except (OSError, ValueError, TypeError) as error:
        raise InputError(f"the run file {short(path)} cannot be read ({error}); remove it once no lead runs "
                         f"project {path.stem}") from None


def write(path: Path, run: Run) -> None:
    """Write `run` to its run file `path` whole, by a rename, so a reader never reads one half written."""
    written = path.with_suffix(".tmp")
    written.write_text(json.dumps(asdict(run), indent=2) + "\n")
    written.replace(path)


def live_or_cleared(path: Path) -> tuple[Run | None, str]:
    """The run `path` holds while its process runs; else None, the file removed, and the line saying so."""
    if not path.is_file():
        return None, ""
    run = read(path)
    if process_started(run.process) == run.process_started:
        return run, ""
    path.unlink()
    return None, (f"cleared the stale claim on project {run.project} of session {run.session}, whose process "
                  f"{run.process} has exited")


def start(folder: Path, place: Path, project: str, home: Path, now: datetime) -> str:
    """Claim `project` for a run started in `place`, with the data home `home` at its revision now; refuse
    while another live run holds it."""
    revision = subprocess.run(["git", "-C", str(home), "rev-parse", "HEAD"], capture_output=True, text=True)
    if revision.returncode != 0:
        raise InputError(f"the data home {short(home)} has no revision for the run's start: "
                         f"{revision.stderr.strip()}")
    session, process = this_session()
    begun = process_started(process)
    if begun is None:
        raise InputError(f"the claiming process {process} is not running")
    path = folder / f"{project}.json"
    with held(folder):
        holder, cleared = live_or_cleared(path)
        if holder is not None:
            raise InputError(f"{holder.described()}; one lead runs a project at a time, so this run starts "
                             f"nothing (its claim: {short(path)})")
        run = Run(project, str(place), session, process, begun, now.strftime(STAMP), revision.stdout.strip())
        write(path, run)
    return "".join(line + "\n" for line in (cleared, f"claimed project {project} for this run of session {session}, "
                                                      "until `cranepm run end` releases it",
                                            f"the run's start, the data home's revision: {run.revision}") if line)


def end(folder: Path, project: str) -> str:
    """Release this session's claim on `project`; refuse a claim another live run holds."""
    path = folder / f"{project}.json"
    with held(folder):
        holder, cleared = live_or_cleared(path)
        if holder is None:
            return "".join(line + "\n" for line in (cleared, f"no run claims project {project}") if line)
        if (holder.session, holder.process) != this_session():
            raise InputError(f"{holder.described()}, not by this session, so its claim stays "
                             f"(its claim: {short(path)})")
        path.unlink()
    return f"released project {project}: the run of session {holder.session} has ended\n"


def changed(folder: Path, project: str, change: Callable[[Run], Run]) -> Run:
    """The live run of `project` once `change` has changed it and it is written; refused when no live run claims it."""
    path = folder / f"{project}.json"
    with held(folder):
        run, _ = live_or_cleared(path)
        if run is None:
            raise InputError(f"no live run claims project {project}, so there is no run to change")
        run = change(run)
        write(path, run)
    return run


def of_project(folder: Path, project: str) -> Run | None:
    """The live run of `project`, or None."""
    with held(folder):
        return live_or_cleared(folder / f"{project}.json")[0]


def stop(folder: Path, project: str, now: datetime) -> Run:
    """Stop `project`'s run: no worker starts, and each running one winds down until the grace ends. A run already
    stopping keeps its grace; a halted one stays halted."""
    return changed(folder, project, lambda run: run if run.state != RUNNING else
                   replace(run, state=STOPPING, stopped=now.strftime(STAMP)))


def halt(folder: Path, project: str, now: datetime) -> Run:
    """Halt `project`'s run: no worker starts, and every worker's call is refused at once."""
    return changed(folder, project, lambda run: run if run.state == HALTED else
                   replace(run, state=HALTED, stopped=now.strftime(STAMP)))


class AtCapacity(Exception):
    """A launch refused, nothing recorded, since `running` of the run's workers still run, the cap's number or more."""

    def __init__(self, running: int) -> None:
        super().__init__(running)
        self.running = running


def launch(folder: Path, project: str, task: str, cap: int | None = None) -> None:
    """Record a launch of a worker for `task`, the lead's or the session's own, in `project`'s run; with `cap`, only
    while fewer than `cap` of its workers still run (`Run.running`), else AtCapacity, read and recorded under one hold
    of the lock, so two launches at once never both take the last room."""
    def launched(run: Run) -> Run:
        if cap is not None and run.running() >= cap:
            raise AtCapacity(run.running())
        return replace(run, launches=[*run.launches, {"task": task}])
    changed(folder, project, launched)


def worker_ended(folder: Path, project: str, agent: str) -> None:
    """Record that the worker `agent`, as Claude Code names the subagent, has ended in `project`'s run, once however
    often its end is reported, so it no longer counts as running."""
    changed(folder, project, lambda run: run if agent in run.ended else replace(run, ended=[*run.ended, agent]))


def refuse(folder: Path, project: str, task: str, reason: str, decision: str) -> Run:
    """Record that the classifier refused the launch of `task`'s worker, held on `decision`: the task's last launch
    not yet refused, or a new one when there is none."""
    def refused(run: Run) -> Run:
        launches = [dict(launch) for launch in run.launches]
        at = next((i for i in reversed(range(len(launches)))
                   if launches[i]["task"] == task and not launches[i].get("refused")), None)
        if at is None:
            launches.append({"task": task})
            at = len(launches) - 1
        launches[at] |= {"refused": reason, "decision": decision}
        return replace(run, launches=launches)
    return changed(folder, project, refused)


def wait_out(run: Run, now: datetime) -> None:
    """Wait until `run`'s grace ends, from `now`."""
    time.sleep(max(0.0, (run.grace_ends() - now).total_seconds()))


def live(folder: Path, within: Path | None = None) -> list[Run]:
    """Each live run, clearing each stale claim and saying so on stderr; with `within`, only the runs whose
    project has a place in the git repository holding that folder."""
    projects = None if within is None else repository_projects(within)
    found = []
    with held(folder):
        for path in sorted(folder.glob("*.json")):
            run, cleared = live_or_cleared(path)
            if cleared:
                print(cleared, file=sys.stderr)
            if run is not None and (projects is None or run.project in projects):
                found.append(run)
    return found


def listing(runs: list[Run]) -> str:
    return "".join(f"{run.described()}, at the data home's revision {run.revision}\n" for run in runs)


def repository_projects(within: Path) -> set[str]:
    """The projects whose markers the git repository holding `within` holds, tracked or not, from its main
    checkout, so a worktree of it answers as the repository does."""
    common = subprocess.run(["git", "-C", str(within), "rev-parse", "--path-format=absolute", "--git-common-dir"],
                            capture_output=True, text=True)
    if common.returncode != 0:
        raise InputError(f"{short(within)} is in no git repository: {common.stderr.strip()}")
    main = Path(common.stdout.strip()).parent
    files = subprocess.run(["git", "-C", str(main), "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
                           capture_output=True, text=True)
    if files.returncode != 0:
        raise InputError(f"git ls-files in {short(main)}: {files.stderr.strip()}")
    markers = [main / name for name in files.stdout.split("\0") if Path(name).name == MARKER]
    return {project for path in markers if path.is_file()
            if (project := read_marker(path, str(path.parent)).project) is not None}
