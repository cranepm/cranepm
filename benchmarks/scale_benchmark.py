"""The scale benchmark: CranePM's own model, through its translation
and scheduler, on generated networks of about 100, 200 and 400 tasks with the example plan's calendars,
attended share and weekly targets; each stage's status, value and deterministic time, the solve's wall
time, and the wall time of the provisional schedule, which is what `cranepm brief` takes to place the plan
when no solve of it is cached yet, against size; a metric, not pass or fail.

The networks are `tests/property/networks.sized_state`'s. The calendars, attended share and registries
are the showcase's `user.toml`, as `cranepm example` writes it in the week of the data date
(`example_user`), read through CranePM's own reader, so the report holds nothing of the user's and is the
one to publish. Every network takes one data date, so size and seed are the only things
that vary.

A run on the user's own plan is private (`--own-plan`): the calendars, attended share and registries are
the `user.toml` of the data home the user's settings name (`cranepm.cli.datahome`), or of `--data-home`,
read and never written, and the data home's project tree is solved too, as the anchor row: the size the
project tree has today. On the project tree it also times the commands as the user and the hook run them
(`command_times`). Its report is named `own-plan` and says it is private; it holds the user's settings and plan.
Beside it, a run that solved the project tree writes `reports/real-plan-<date>[-<label>].md` (`plan_summary`):
the project tree's size, its solve's times and the commands' answer times alone, naming no task, setting or
calendar, the one part of such a run made to publish.

Each result carries the key of the settings it was solved under (`settings_key`: the user.toml read, whether the
project tree is solved, the solver's parameters and starting schedule), and a run resumes only from results of
its own key: a results file holding another's, such as a default run's and an own-plan run's on one date, is
refused with nothing solved, so one report never mixes two settings.

The scheduler runs as CranePM runs it, or with another starting schedule (`--start`) or worker count
(`--workers`), for comparing them; each result carries the sha256 of the exported schedule, so two runs
in fresh processes show whether they give the same bytes.

Each network's result is appended to `reports/scale-<date>[-own-plan][-<label>].jsonl` under
`$XDG_DATA_HOME/cranepm/scale/` (default `~/.local/share/cranepm/scale/`) as it finishes, so a run that stops
resumes where it stopped; the report, `reports/scale-<date>[-own-plan][-<label>].md`, is rendered from those
results. A run with other settings takes its own `--label`, so it never resumes from another's results.

usage: python benchmarks/scale_benchmark.py [--sizes 100 200 400] [--seeds 3] [--own-plan [--data-home DIR]]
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
from dataclasses import asdict, dataclass, field, replace
from datetime import date, datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

from machine import load, load_text, machine

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tests"), str(ROOT / "tests" / "property")]

from cranepm import TECHNICAL_NAME
from cranepm.cli.example import DATA_HOME, SHOWCASE, showcase_zone, write_example  # noqa: E402
from cranepm.cli.datahome import DATA_KEY, WORKSPACE_KEY, ZONE_KEY, read_data_home, read_settings, state_from_files  # noqa: E402
from cranepm.cli.nodes import NODES_FILE, canonical_text  # noqa: E402
from cranepm.cli.places import MARKER  # noqa: E402
from cranepm.cli.scheduling import PROVISIONAL  # noqa: E402
from cranepm.domain.model import SLOTS_PER_HOUR, State, Status  # noqa: E402
from cranepm.engine.errors import SolverError  # noqa: E402
from cranepm.engine.objective import TIERS  # noqa: E402
from cranepm.engine.weeks import QUARTERS  # noqa: E402
from cranepm.engine.pyjobshop_scheduler import PyJobShopScheduler, SolverParameters, StageReport  # noqa: E402
from cranepm.engine.translation import Start  # noqa: E402
from cranepm.export.writer import export_json  # noqa: E402
from networks import TASKS_PER_PROJECT, sized_state  # noqa: E402

SIZES = (100, 200, 400)
FIRST, PROVING = "first", "proving"  # a run's solves, as the scheduler's module docstring tells them apart
DATA_DATE = datetime(2026, 11, 30, 14, 0, tzinfo=timezone.utc)  # a Monday morning in New York
PROJECT_TREE = "the project tree today"
OWN_PLAN = "own-plan"  # the name of a run on the user's own plan, beside the date
EXAMPLE_USER = SHOWCASE / DATA_HOME / "user.toml"
EXAMPLE_INPUTS = (f"the showcase `cranepm example` writes (`{EXAMPLE_USER.relative_to(SHOWCASE.parents[2]).as_posix()}`), "
                  "its dates moved to the week of the data date")
REAL_PLAN = "real-plan"  # the name of the publishable summary of a run on the user's own plan
AFTER_CHANGE = "right after a change"  # when `command_times` times a command
SOLVED = "once the solve has ended"
PRIVATE = ("Private: this run read the user's own plan, so the report holds the user's settings and project tree; "
           "it is not for publishing.")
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
    """One network solved: its size, the stages its first solve reached and those of its proving solve
    (`proving`, empty when that did not run), the error that stopped it if one did, and the wall time of
    every solve's stages (`solve_wall_seconds`, the proving solve's share of it `proving_wall_seconds`) and
    of the whole run, translation and dating included, and the sha256 of the exported schedule (None when no
    schedule came), with the deterministic seconds of the solve that completes the starting schedule into
    the first stage's hint, and the wall time of the provisional schedule (`PyJobShopScheduler.provisional`),
    the placement a brief shows before the solve ends."""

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
    settings: str | None = None
    proving: list[Stage] = field(default_factory=list)
    proving_wall_seconds: float = 0.0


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
        found = [timed(AFTER_CHANGE, "brief", "--here")]
        edit()
        found.append(timed(AFTER_CHANGE, "brief", task))
        timed("waits for the solve", "health")
        found.append(timed(SOLVED, "brief", task))
        return found


class TimedScheduler(PyJobShopScheduler):
    """CranePM's scheduler, unchanged, with each solve of its last run recorded in `solves`, in order, as its
    stages and their wall time: the first solve, then the proving solve when it ran. Each solve's stages are
    taken as it ends, since a proving solve that raises leaves its own in `stages`."""

    solves: list[tuple[list[StageReport], float]] = []

    def schedule(self, state, data_date, zones):
        self.solves = []
        return super().schedule(state, data_date, zones)

    def _solve(self, tr, zone):
        started = time.perf_counter()
        try:
            return super()._solve(tr, zone)
        finally:
            self.solves.append((list(self.stages), time.perf_counter() - started))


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
    [(first, _), *proving] = scheduler.solves
    return Result(network, seed, len(state.tasks), open_tasks, sum(len(t.dependencies) for t in state.tasks),
                  stages(first), error, sum(seconds for _, seconds in scheduler.solves), wall, sha,
                  0.0 if scheduler.completion is None else scheduler.completion.deterministic_seconds, provisional,
                  proving=[s for reports, _ in proving for s in stages(reports)],
                  proving_wall_seconds=sum(seconds for _, seconds in proving))


def stages(reports: Sequence[StageReport]) -> list[Stage]:
    return [Stage(s.tier, s.status, s.value, s.bound, s.deterministic_seconds) for s in reports]


def read_user(home: Path) -> State:
    """The user's resources, availability and registries, from `user.toml` alone (no nodes)."""
    return state_from_files({"user.toml": (home / "user.toml").read_text()}, home)


def example_user_toml(dd: datetime) -> str:
    """The showcase's user.toml as `cranepm example` writes it in the week of `dd` (in the showcase's zone), so its
    calendars meet the data date as they meet the day it is written."""
    with tempfile.TemporaryDirectory() as scratch:
        home = write_example(Path(scratch) / "example", today=dd.astimezone(showcase_zone()).date(), baseline=False)
        return (home / "user.toml").read_text()


def example_user(dd: datetime) -> State:
    """The showcase's resources, availability and registries, from `example_user_toml`."""
    return state_from_files({"user.toml": example_user_toml(dd)}, EXAMPLE_USER.parent)


class OtherSettings(ValueError):
    """A results file holds results solved under other settings than the run's."""


def settings_key(user_toml: str, project_tree: bool, parameters: SolverParameters, start: Start) -> str:
    """The key of the settings a run solves under: the sha256 of the user.toml it reads, whether it solves a
    project tree, and the solver's parameters and starting schedule."""
    inputs = [user_toml, project_tree, asdict(parameters), start_name(start)]
    return hashlib.sha256(json.dumps(inputs, sort_keys=True).encode()).hexdigest()


def run(sizes: Sequence[int], seeds: int, user: State, dd: datetime, home: Path | None,
        results: Path, settings: str, scheduler: Callable[[], TimedScheduler] = TimedScheduler) -> list[Result]:
    """Solve the project tree (when `home` loads) and each size's networks, each with a fresh `scheduler()`,
    appending each result, with the key of its `settings`, to `results` as it finishes; networks already there
    are not solved again. A results file holding a result of other settings is refused (OtherSettings)."""
    earlier = read_results(results)
    if any(r.settings != settings for r in earlier):
        raise OtherSettings(f"{results} holds results solved under other settings than this run's; "
                            "give this run another --label or --date")
    done = {(r.network, r.seed): r for r in earlier}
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
            result = replace(solve(network, seed, state, dd, scheduler()), settings=settings)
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
                      "proving": [Stage(**s) for s in r.get("proving", [])],
                      "commands": None if r.get("commands") is None else [CommandTime(**c) for c in r["commands"]]})
            for r in rows]


# ----- the report -----


def stopped_early(result: Result) -> bool:
    """Whether a stage of any solve stopped before proving its optimum within the work limit, or no schedule came:
    the run's schedule is not proven optimal (`PyJobShopScheduler.optimal`)."""
    return result.error is not None or any(s.status != "OPTIMAL" for s in [*result.stages, *result.proving])


def solver_line(parameters: SolverParameters, start: Start) -> str:
    workers = "one worker" if parameters.workers == 1 else f"{parameters.workers} workers under interleaved search"
    return (f"Solver: {workers}, random seed {parameters.random_seed}, a work limit of {parameters.work_limit:g} "
            f"deterministic seconds per stage, the first stage starting from {start_name(start)}")


def report(results: Sequence[Result], inputs: str, dd: datetime, machine_text: str, day: date,
           parameters: SolverParameters = SolverParameters(), start: Start = None, private: bool = False,
           load_text: str = "") -> str:
    """The scale report: source, the inputs named by `inputs`, machine, the load the run met (`load_text`, its line
    left out when empty), parameters and starting schedule; by size,
    the open tasks, the stages' statuses and the times; then every network, stage by stage. A `private` report,
    a run on the user's own plan, says so under its title."""
    reached = {s.tier for r in results for s in r.stages}
    tiers = [t.name for t in TIERS if t.name in reached]  # the objective's order
    lines = [
        f"# CranePM scale benchmark, {day.isoformat()}",
        "",
        *([PRIVATE, ""] if private else []),
        "Source: CranePM's own model through its translation and scheduler (`PyJobShopScheduler`), on networks "
        f"from `tests/property/networks.sized_state` (about {TASKS_PER_PROJECT} tasks a project; the task "
        "mix of the property tests: about 55% not started, 15% each in progress, done and cancelled, half "
        "owned by the human, deadlines within 30 days on about 30%), with the resources, calendars, attended "
        f"share and weekly targets of {inputs}; data date {dd.isoformat().replace('+00:00', 'Z')}.",
        "",
        f"Machine: {machine_text}.",
        "",
        *([f"Load: {load_text}.", ""] if load_text else []),
        f"{solver_line(parameters, start)}; networks solved one at a time. Wall is the whole run, translation and dating included; stages wall is the solver's "
        "stages alone, of every solve: the first and, when its every stage ends optimal over a horizon shorter than "
        "the proven one, the proving solve over that horizon, whose stages det-s and every stage optimal count too; "
        "provisional wall is the provisional schedule's, what a brief takes to place the plan "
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
        det = [sum(s.deterministic_seconds for s in [*r.stages, *r.proving]) for r in mine]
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
        f"Each stage: status, value, bound, deterministic seconds. A row for each solve: the {FIRST} solve's, and the "
        f"{PROVING} solve's beneath it when that ran; stages wall is that solve's, and wall the whole run's.",
        "",
        "| network | seed | solve | tasks | open | " + " | ".join(tiers) + " | stages wall-s | wall-s |",
        "|---|---|---|---|---|" + "---|" * len(tiers) + "---|---|",
    ]
    for r in results:
        solves = [(FIRST, r.stages, r.solve_wall_seconds - r.proving_wall_seconds)]
        if r.proving:
            solves.append((PROVING, r.proving, r.proving_wall_seconds))
        for solve_name, solved, solve_wall in solves:
            by_tier = {s.tier: s for s in solved}
            cells = [f"{s.status} {s.value} (bound {s.bound:g}) {s.deterministic_seconds:.2f}"
                     if (s := by_tier.get(t)) else "-" for t in tiers]
            lines.append("| " + " | ".join([r.network, "-" if r.seed is None else str(r.seed), solve_name,
                                            str(r.tasks), str(r.open_tasks), *cells, f"{solve_wall:.2f}",
                                            f"{r.wall_seconds:.2f}"]) + " |")
        if r.error:
            lines.append(f"| | | | | | {r.error} |" + " |" * (len(tiers) + 1))
    lines.append("")
    return "\n".join(lines)


# Each tier's value in hours, as engine/objective.py counts it, and the word that says what the hours are:
# lateness in calendar slots, the weekly-target shortfall in quarters of the human's slots. The finish tier's
# value, a sum of slot positions, has no meaning to a reader and is not given.
LATENESS = ("hard-deadline lateness", "soft-deadline lateness")
TIER_HOURS = {**{tier: (SLOTS_PER_HOUR, "late") for tier in LATENESS},
              "weekly-target shortfall": (QUARTERS * SLOTS_PER_HOUR, "short")}


def dated_solve(result: Result) -> tuple[str, list[Stage]]:
    """The solve whose schedule a run dates, by name, and its stages: the proving solve when it ran, else the
    first, as `PyJobShopScheduler.optimal` reads them. A run that raised dates no schedule, since a solve that
    raises, the proving one included, ends the run (`PyJobShopScheduler.schedule`); it gives the first solve's
    stages, those the run reached before any proving solve began."""
    return (PROVING, result.proving) if result.proving and result.error is None else (FIRST, result.stages)


def stage_rows(tree: Result) -> list[str]:
    """The project tree's stages in the objective's order, as rows of stage, proven best and result, from the solve
    whose schedule the run dates (`dated_solve`): each tier the plan has, whether that solve proved its value the
    least possible, and that value in hours; a tier the plan has nothing for, none."""
    reached = {s.tier: s for s in dated_solve(tree)[1]}
    rows = []
    for tier in (t.name for t in TIERS):
        stage = reached.get(tier)
        if stage is None:  # the tier's term is None: no open task has such a deadline, or no category a target
            rows.append(f"| {tier} | - | {'none set in the plan' if tier not in LATENESS else 'no open task has one'} |")
            continue
        proven = "yes" if stage.status == "OPTIMAL" else "no"
        if tier in TIER_HOURS:
            per_hour, word = TIER_HOURS[tier]
            result = f"{stage.value / per_hour:g} h {word}"
        else:
            result = "the best found within the work limit" if proven == "no" else "proven least"
        rows.append(f"| {tier} | {proven} | {result} |")
    return rows


def stages_source(tree: Result) -> str:
    """The line that names the solve `stage_rows` takes its stages from, and whether the run dated a schedule."""
    if tree.error is not None:
        return (f"Each stage's result is the {FIRST} solve's, as far as it reached; the run stopped with no schedule, "
                "since a solve ended short of one within the work limit, so CranePM dates none.")
    if dated_solve(tree)[0] == PROVING:
        return (f"Each stage's result is the {PROVING} solve's, over the proven horizon, which ran because every stage "
                f"of the {FIRST} solve ended optimal; its schedule is the one CranePM dates.")
    return f"Each stage's result is the {FIRST} solve's, the run's only solve; its schedule is the one CranePM dates."


def plan_summary(tree: Result, dd: datetime, machine_text: str, day: date, parameters: SolverParameters = SolverParameters(),
                 start: Start = None, load_text: str = "") -> str:
    """The publishable summary of a run on the user's own plan: the project tree's size, the wall time of its
    solve and of its provisional schedule, and the slowest brief right after a change and the brief once the
    solve has ended (`command_times`), and each stage's result from the solve whose schedule the run dates, which
    it names (`stage_rows`, `stages_source`); nothing that names a task, a setting or a calendar."""
    commands = tree.commands or []
    after = max(c.seconds for c in commands if c.when == AFTER_CHANGE)
    solved = next(c.seconds for c in commands if c.when == SOLVED)
    return "\n".join([
        f"# CranePM on a real plan, {day.isoformat()}",
        "",
        "Source: a private run of the scale benchmark on the user's own plan (`benchmarks/scale_benchmark.py "
        "--own-plan`), its project tree solved as `cranepm` solves it, at data date "
        f"{dd.isoformat().replace('+00:00', 'Z')}; of that run, only these figures, which name no task, setting "
        "or calendar of the plan. `cranepm brief` is timed as a process, right after a change to the plan, while "
        "its schedule is provisional, and once the solve has ended.",
        "",
        f"Machine: {machine_text}.",
        "",
        *([f"Load: {load_text}.", ""] if load_text else []),
        f"{solver_line(parameters, start)}.",
        "",
        "## Summary by plan",
        "",
        "| plan | tasks | open tasks | dependencies | full solve wall-s | provisional wall-s "
        "| `cranepm brief` right after a change, slowest s | `cranepm brief` once the solve has ended, s |",
        "|---|---|---|---|---|---|---|---|",
        f"| the user's own plan | {tree.tasks} | {tree.open_tasks} | {tree.dependencies} | {tree.wall_seconds:.2f} "
        f"| {tree.provisional_wall_seconds:.2f} | {after:.2f} | {solved:.2f} |",
        "",
        "## Summary by stage",
        "",
        stages_source(tree),
        "",
        "| stage | proven best | result |",
        "|---|---|---|",
        *stage_rows(tree),
        "",
    ])


# ----- the command -----


def main(argv: Sequence[str] | None = None) -> Path:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--sizes", nargs="+", type=int, default=list(SIZES))
    parser.add_argument("--seeds", type=int, default=3, help="networks per size")
    parser.add_argument("--own-plan", action="store_true",
                        help="run on the user's own plan, a private report: its user.toml and its project tree "
                             "(default: the showcase's user.toml, no project tree, a report to publish)")
    parser.add_argument("--data-home", type=Path, default=None,
                        help="with --own-plan, the data home read (default: data_home in the user's settings)")
    parser.add_argument("--no-project-tree", action="store_true",
                        help="with --own-plan, leave the data home's project tree out")
    parser.add_argument("--folder", type=Path, default=default_folder(), help="where the reports go")
    parser.add_argument("--date", type=date.fromisoformat, default=date.today(), help="the report's date")
    parser.add_argument("--start", choices=list(STARTS), default=None,
                        help="the first stage's starting schedule (default: the scheduler's own)")
    parser.add_argument("--workers", type=int, default=SolverParameters().workers, help="CP-SAT workers")
    parser.add_argument("--label", default="", help="names this run's results and report beside the date")
    args = parser.parse_args(argv)
    if not args.own_plan and (args.data_home is not None or args.no_project_tree):
        parser.error("--data-home and --no-project-tree go with --own-plan")
    home = None
    if args.own_plan:
        home = args.data_home or read_settings().data_home
        if home is None:
            parser.error(f"no data home: give --data-home, or set {DATA_KEY} in the user's settings")
        home = home.expanduser()
    reports = args.folder / "reports"
    started = load()
    parameters = SolverParameters(workers=args.workers)
    start = PyJobShopScheduler().start if args.start is None else STARTS[args.start]
    label = [args.label] if args.label else []
    name = "-".join([f"scale-{args.date.isoformat()}", *([OWN_PLAN] if home else []), *label])
    user_toml = example_user_toml(DATA_DATE) if home is None else (home / "user.toml").read_text()
    user = state_from_files({"user.toml": user_toml}, EXAMPLE_USER.parent if home is None else home)
    tree_home = None if home is None or args.no_project_tree else home
    try:
        results = run(args.sizes, args.seeds, user, DATA_DATE, tree_home, reports / f"{name}.jsonl",
                      settings_key(user_toml, tree_home is not None, parameters, start),
                      lambda: TimedScheduler(parameters, start=start))
    except OtherSettings as refused:
        parser.error(str(refused))
    out = reports / f"{name}.md"
    inputs = EXAMPLE_INPUTS if home is None else f"`{home / 'user.toml'}`"
    machine_text, loaded = machine(), load_text(started, load())
    out.write_text(report(results, inputs, DATA_DATE, machine_text, args.date, parameters, start,
                          private=home is not None, load_text=loaded))
    print(f"report: {out}")
    tree = next((r for r in results if r.network == PROJECT_TREE), None)
    if tree is not None:
        summary = reports / "-".join([f"{REAL_PLAN}-{args.date.isoformat()}", *label])
        summary = summary.with_name(summary.name + ".md")
        summary.write_text(plan_summary(tree, DATA_DATE, machine_text, args.date, parameters, start, loaded))
        print(f"summary to publish: {summary}")
    return out


if __name__ == "__main__":
    main()
