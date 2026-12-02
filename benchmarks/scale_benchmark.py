"""The scale benchmark: CranePM's own model, through its translation
and scheduler, on generated networks of about 100, 200 and 400 tasks with the user's real calendars,
attended share and weekly targets; each stage's status, value and deterministic time, the solve's wall
time, and the wall time of the provisional schedule, which is what `cranepm brief` takes to place the plan
when no solve of it is cached yet, against size; a metric, not pass or fail. On the project tree it also
times the commands as the user and the hook run them (`command_times`).

The networks are `tests/property/networks.sized_state`'s. The calendars, attended share and registries
are the user's `user.toml`, read through CranePM's own reader from the data home the user's settings name
(`cranepm.cli.datahome`), or from `--data-home`, and never written. Every network takes one data date, so
size and seed are the only things that vary. When the data home's project tree loads, it is solved too, as the
anchor row: the size the project tree has today.

The scheduler runs as CranePM runs it, or with another starting schedule (`--start`) or worker count
(`--workers`), for comparing them; each result carries the sha256 of the exported schedule, so two runs
in fresh processes show whether they give the same bytes.

Each network's result is appended to `reports/scale-<date>[-<label>].jsonl` under
`$XDG_DATA_HOME/cranepm/scale/` (default `~/.local/share/cranepm/scale/`) as it finishes, so a run that stops
resumes where it stopped; the report, `reports/scale-<date>[-<label>].md`, is rendered from those
results. A run with other settings takes its own `--label`, so it never resumes from another's results.

usage: python benchmarks/scale_benchmark.py [--sizes 100 200 400] [--seeds 3] [--data-home DIR]
       [--start serial-placement|serial-lft|parallel-lft|serial-edd|parallel-edd] [--workers N] [--label L]
"""

import argparse
import hashlib
import json
import os
import shutil
import statistics
import subprocess
import sys
import tempfile
import time
from collections.abc import Callable, Mapping, Sequence
from dataclasses import asdict, dataclass, replace
from datetime import date, datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

from machine import machine

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tests"), str(ROOT / "tests" / "property")]

from cranepm import TECHNICAL_NAME
from cranepm.cli.datahome import DATA_KEY, WORKSPACE_KEY, ZONE_KEY, read_data_home, read_settings, state_from_files  # noqa: E402
from cranepm.cli.nodes import NODES_FILE, canonical_text  # noqa: E402
from cranepm.cli.places import MARKER  # noqa: E402
from cranepm.cli.scheduling import PROVISIONAL  # noqa: E402
from cranepm.domain.model import State, Status  # noqa: E402
from cranepm.engine.errors import SolverError  # noqa: E402
from cranepm.engine.objective import TIERS  # noqa: E402
from cranepm.engine.pyjobshop_scheduler import PyJobShopScheduler, SolverParameters  # noqa: E402
from cranepm.engine.translation import Start  # noqa: E402
from cranepm.export.writer import export_json  # noqa: E402
from networks import TASKS_PER_PROJECT, sized_state  # noqa: E402

SIZES = (100, 200, 400)
DATA_DATE = datetime(2026, 11, 30, 14, 0, tzinfo=timezone.utc)  # a Monday morning in New York
PROJECT_TREE = "the project tree today"
STARTS: dict[str, Start] = {"serial-placement": None, "serial-lft": ("serial", "lft"),
                            "parallel-lft": ("parallel", "lft"), "serial-edd": ("serial", "edd"),
                            "parallel-edd": ("parallel", "edd")}


def start_name(start: Start) -> str:
    return next(name for name, s in STARTS.items() if s == start)


def default_folder() -> Path:
    """`$XDG_DATA_HOME/cranepm/scale`, or `~/.local/share/cranepm/scale`: outside any repository."""
    base = os.environ.get("XDG_DATA_HOME") or str(Path.home() / ".local" / "share")
    return Path(base) / TECHNICAL_NAME / "scale"


@dataclass(frozen=True)
class Stage:
    tier: str
    status: str
    value: int
    bound: float
    deterministic_seconds: float


@dataclass(frozen=True)
class Result:
    """One network solved: its size, the stages it reached, the error that stopped it if one did, and
    the wall time of the stages and of the whole run, translation and dating included, and the sha256
    of the exported schedule (None when no schedule came), with the deterministic seconds of the solve
    that completes the starting schedule into the first stage's hint, and the wall time of the provisional
    schedule (`PyJobShopScheduler.provisional`), the placement a brief shows before the solve ends."""

    network: str
    seed: int | None
    tasks: int
    open_tasks: int
    dependencies: int
    stages: list[Stage]
    error: str | None
    solve_wall_seconds: float
    wall_seconds: float
    schedule_sha256: str | None = None
    completion_deterministic_seconds: float = 0.0
    provisional_wall_seconds: float = 0.0
    commands: list["CommandTime"] | None = None


@dataclass(frozen=True)
class CommandTime:
    """One command run as a process on a copy of the data home: what it ran, when, its answer time, and
    whether its schedule figures were provisional."""

    command: str
    when: str
    seconds: float
    provisional: bool


EDITED = " (edited)"  # the change `command_times` makes to a task's title, and takes back, between commands


def command_times(home: Path) -> list[CommandTime]:
    """The answer time of `cranepm brief --here` and `cranepm brief <task>`, each run as a process right after
    a change to the plan, and of `cranepm brief <task>` once the solve has ended, on a copy of the data home
    with the user's display zone and workspace, so the places check runs as it does for the user. The
    copy's store is built first; `cranepm health`, which waits for the day's solve, runs before the last."""
    settings = read_settings()
    with tempfile.TemporaryDirectory() as scratch:
        root = Path(scratch)
        data = root / "data"
        shutil.copytree(home, data, symlinks=True)
        (root / "config" / TECHNICAL_NAME).mkdir(parents=True)
        lines = [f'{DATA_KEY} = "{data}"', f'{ZONE_KEY} = "{settings.display_zone}"']
        if settings.workspace is not None:
            lines.append(f'{WORKSPACE_KEY} = "{settings.workspace}"')
        (root / "config" / TECHNICAL_NAME / "config.toml").write_text("\n".join(lines) + "\n")
        env = {**os.environ, "XDG_CONFIG_HOME": str(root / "config"), "XDG_DATA_HOME": str(root / "share"),
               "PYTHONPATH": str(ROOT / "src")}
        state = read_data_home(data)
        top = next(p.id for p in state.projects if p.parent is None)
        task = min(t.id for t in state.tasks if t.status is Status.NOT_STARTED)
        place = root / "place"
        place.mkdir()
        (place / MARKER).write_text(f'project = "{top}"\n')

        def timed(when: str, *args: str) -> CommandTime:
            started = time.perf_counter()
            done = subprocess.run([sys.executable, "-m", TECHNICAL_NAME, *args], capture_output=True, text=True,
                                  env=env, cwd=place)
            seconds = time.perf_counter() - started
            if done.returncode != 0:
                raise RuntimeError(f"cranepm {' '.join(args)}: {done.stderr.strip()}")
            return CommandTime(f"cranepm {' '.join(args)}", when, seconds, done.stdout.startswith(PROVISIONAL))

        def edit() -> None:
            records = [json.loads(line) for line in (data / NODES_FILE).read_text().splitlines() if line.strip()]
            for record in records:
                if record["id"] == task:
                    title = record["title"]
                    record["title"] = title.removesuffix(EDITED) if title.endswith(EDITED) else title + EDITED
            (data / NODES_FILE).write_text(canonical_text(records))

        subprocess.run([sys.executable, "-m", TECHNICAL_NAME, "load"], capture_output=True, env=env, check=True)
        edit()
        found = [timed("right after a change", "brief", "--here")]
        edit()
        found.append(timed("right after a change", "brief", task))
        timed("waits for the solve", "health")
        found.append(timed("once the solve has ended", "brief", task))
        return found


class TimedScheduler(PyJobShopScheduler):
    """CranePM's scheduler, unchanged, with the wall time of its stages recorded."""

    solve_wall = 0.0

    def _solve(self, tr, zone):
        started = time.perf_counter()
        try:
            return super()._solve(tr, zone)
        finally:
            self.solve_wall = time.perf_counter() - started


def solve(network: str, seed: int | None, state: State, dd: datetime,
          scheduler: TimedScheduler | None = None) -> Result:
    """One run of `scheduler` (CranePM's own, as the CLI runs it, by default) over `state` at `dd`."""
    zones = {a.timezone: ZoneInfo(a.timezone) for a in state.availabilities}
    scheduler = scheduler or TimedScheduler()
    error, sha = None, None
    started = time.perf_counter()
    try:
        schedule = scheduler.schedule(state, dd, zones)
    except SolverError as failure:
        error = str(failure)
    wall = time.perf_counter() - started
    started = time.perf_counter()
    scheduler.provisional(state, dd, zones)
    provisional = time.perf_counter() - started
    if error is None:
        sha = hashlib.sha256(export_json(state, schedule).encode()).hexdigest()
    open_tasks = sum(t.status in (Status.NOT_STARTED, Status.IN_PROGRESS) for t in state.tasks)
    return Result(network, seed, len(state.tasks), open_tasks, sum(len(t.dependencies) for t in state.tasks),
                  [Stage(s.tier, s.status, s.value, s.bound, s.deterministic_seconds) for s in scheduler.stages],
                  error, scheduler.solve_wall, wall, sha,
                  0.0 if scheduler.completion is None else scheduler.completion.deterministic_seconds, provisional)


def read_user(home: Path) -> State:
    """The user's resources, availability and registries, from `user.toml` alone (no nodes)."""
    return state_from_files({"user.toml": (home / "user.toml").read_text()}, home)


def run(sizes: Sequence[int], seeds: int, user: State, dd: datetime, home: Path | None,
        results: Path, scheduler: Callable[[], TimedScheduler] = TimedScheduler) -> list[Result]:
    """Solve the project tree (when `home` loads) and each size's networks, each with a fresh `scheduler()`,
    appending each result to `results` as it finishes; networks already there are not solved again."""
    done = {(r.network, r.seed): r for r in read_results(results)}
    results.parent.mkdir(parents=True, exist_ok=True)
    jobs: list[tuple[str, int | None]] = [(PROJECT_TREE, None)] if home is not None else []
    jobs += [(str(n), seed) for n in sizes for seed in range(seeds)]
    found = []
    for network, seed in jobs:
        result = done.get((network, seed))
        if result is None:
            if network == PROJECT_TREE:
                assert home is not None  # narrows types only
                state = read_data_home(home)
            else:
                assert seed is not None  # narrows types only
                state = sized_state(seed, int(network), user, dd)
            result = solve(network, seed, state, dd, scheduler())
            if network == PROJECT_TREE:
                assert home is not None  # narrows types only
                result = replace(result, commands=command_times(home))
            with results.open("a") as out:
                out.write(json.dumps(asdict(result)) + "\n")
            print(f"{network} seed {seed}: {result.open_tasks} open, "
                  f"{', '.join(f'{s.tier} {s.status}' for s in result.stages)}"
                  f"{'; ' + result.error if result.error else ''}; {result.wall_seconds:.1f} s", flush=True)
        found.append(result)
    return found


def read_results(path: Path) -> list[Result]:
    if not path.exists():
        return []
    rows = [json.loads(line) for line in path.read_text().splitlines() if line.strip()]
    return [Result(**{**r, "stages": [Stage(**s) for s in r["stages"]],
                      "commands": None if r.get("commands") is None else [CommandTime(**c) for c in r["commands"]]})
            for r in rows]


# ----- the report -----


def stopped_early(result: Result) -> bool:
    """Whether a stage stopped before proving its optimum within the work limit, or no schedule came."""
    return result.error is not None or any(s.status != "OPTIMAL" for s in result.stages)


def report(results: Sequence[Result], user_toml: Path, dd: datetime, machine_text: str, day: date,
           parameters: SolverParameters = SolverParameters(), start: Start = None) -> str:
    """The scale report: source, machine, parameters and starting schedule; by size, the open tasks,
    the stages' statuses and the times; then every network, stage by stage."""
    workers = "one worker" if parameters.workers == 1 else f"{parameters.workers} workers under interleaved search"
    reached = {s.tier for r in results for s in r.stages}
    tiers = [t.name for t in TIERS if t.name in reached]  # the objective's order
    lines = [
        f"# CranePM scale benchmark, {day.isoformat()}",
        "",
        "Source: CranePM's own model through its translation and scheduler (`PyJobShopScheduler`), on networks "
        f"from `tests/property/networks.sized_state` (about {TASKS_PER_PROJECT} tasks a project; the task "
        "mix of the property tests: about 55% not started, 15% each in progress, done and cancelled, half "
        "owned by the human, deadlines within 30 days on about 30%), with the resources, calendars, attended "
        f"share and weekly targets of `{user_toml}`; data date {dd.isoformat().replace('+00:00', 'Z')}.",
        "",
        f"Machine: {machine_text}.",
        "",
        f"Solver: {workers}, random seed {parameters.random_seed}, a work limit of {parameters.work_limit:g} "
        f"deterministic seconds per stage, the first stage starting from {start_name(start)}; networks solved "
        "one at a time. Wall is the whole run, translation and dating included; stages wall is the solver's "
        "stages alone; provisional wall is the provisional schedule's, what a brief takes to place the plan "
        "before its solve ends.",
        "",
        "## Summary by size",
        "",
        "| network | runs | tasks | open tasks (mean) | dependencies (mean) | every stage optimal "
        "| det-s (mean, max) | stages wall-s (mean, max) | wall-s (mean, max) | provisional wall-s (mean, max) |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]
    networks = list(dict.fromkeys(r.network for r in results))
    for network in networks:
        mine = [r for r in results if r.network == network]
        det = [sum(s.deterministic_seconds for s in r.stages) for r in mine]
        lines.append("| " + " | ".join([
            network, str(len(mine)), ", ".join(str(n) for n in sorted({r.tasks for r in mine})),
            f"{statistics.fmean(r.open_tasks for r in mine):.0f}",
            f"{statistics.fmean(r.dependencies for r in mine):.0f}",
            f"{sum(not stopped_early(r) for r in mine)} of {len(mine)}",
            f"{statistics.fmean(det):.2f}, {max(det):.2f}",
            f"{statistics.fmean(r.solve_wall_seconds for r in mine):.2f}, {max(r.solve_wall_seconds for r in mine):.2f}",
            f"{statistics.fmean(r.wall_seconds for r in mine):.2f}, {max(r.wall_seconds for r in mine):.2f}",
            f"{statistics.fmean(r.provisional_wall_seconds for r in mine):.2f}, "
            f"{max(r.provisional_wall_seconds for r in mine):.2f}",
        ]) + " |")
    timed = [(r, c) for r in results for c in r.commands or []]
    if timed:
        lines += ["", "## Command times on the project tree", "",
                  "Each command run as a process on a copy of the data home, with the user's display zone and "
                  "workspace; the schedule a brief shows is provisional until the day's solve ends.", "",
                  "| command | when | seconds | schedule |", "|---|---|---|---|"]
        lines += [f"| `{c.command}` | {c.when} | {c.seconds:.2f} | {'provisional' if c.provisional else 'solved'} |"
                  for _, c in timed]
    lines += [
        "",
        "## Every network, stage by stage",
        "",
        "Each stage: status, value, bound, deterministic seconds.",
        "",
        "| network | seed | tasks | open | " + " | ".join(tiers) + " | stages wall-s | wall-s |",
        "|---|---|---|---|" + "---|" * len(tiers) + "---|---|",
    ]
    for r in results:
        by_tier = {s.tier: s for s in r.stages}
        cells = [f"{s.status} {s.value} (bound {s.bound:g}) {s.deterministic_seconds:.2f}" if (s := by_tier.get(t))
                 else "-" for t in tiers]
        lines.append("| " + " | ".join([r.network, "-" if r.seed is None else str(r.seed), str(r.tasks),
                                        str(r.open_tasks), *cells, f"{r.solve_wall_seconds:.2f}",
                                        f"{r.wall_seconds:.2f}"]) + " |")
        if r.error:
            lines.append(f"| | | | | {r.error} |" + " |" * (len(tiers) + 1))
    lines.append("")
    return "\n".join(lines)


# ----- the command -----


def main(argv: Sequence[str] | None = None) -> Path:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--sizes", nargs="+", type=int, default=list(SIZES))
    parser.add_argument("--seeds", type=int, default=3, help="networks per size")
    parser.add_argument("--data-home", type=Path, default=None,
                        help="the data home whose user.toml is read (default: data_home in the user's settings)")
    parser.add_argument("--no-project-tree", action="store_true", help="leave the data home's project tree out")
    parser.add_argument("--folder", type=Path, default=default_folder(), help="where the reports go")
    parser.add_argument("--date", type=date.fromisoformat, default=date.today(), help="the report's date")
    parser.add_argument("--start", choices=list(STARTS), default=None,
                        help="the first stage's starting schedule (default: the scheduler's own)")
    parser.add_argument("--workers", type=int, default=SolverParameters().workers, help="CP-SAT workers")
    parser.add_argument("--label", default="", help="names this run's results and report beside the date")
    args = parser.parse_args(argv)
    home = args.data_home or read_settings().data_home
    if home is None:
        parser.error(f"no data home: give --data-home, or set {DATA_KEY} in the user's settings")
    home = home.expanduser()
    reports = args.folder / "reports"
    parameters = SolverParameters(workers=args.workers)
    start = PyJobShopScheduler().start if args.start is None else STARTS[args.start]
    name = f"scale-{args.date.isoformat()}" + (f"-{args.label}" if args.label else "")
    results = run(args.sizes, args.seeds, read_user(home), DATA_DATE, None if args.no_project_tree else home,
                  reports / f"{name}.jsonl", lambda: TimedScheduler(parameters, start=start))
    out = reports / f"{name}.md"
    out.write_text(report(results, home / "user.toml", DATA_DATE, machine(), args.date, parameters, start))
    print(f"report: {out}")
    return out


if __name__ == "__main__":
    main()
