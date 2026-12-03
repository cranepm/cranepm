"""The PSPLIB quality benchmark: each instance of PSPLIB's
single-mode sets solved by PyJobShop on CP-SAT with CranePM's own solver parameters
(`engine.pyjobshop_scheduler.SolverParameters`: one worker, a fixed seed, the work limit), minimizing
the makespan; a metric, not pass or fail.

The seam it exercises is the solver and its parameters. A PSPLIB task demands several resources at
several amounts, which a CranePM task (one owner at demand 1) cannot state, so the instances enter through
PyJobShop's own reader, not through CranePM's translation.

The sets live outside the repository (their terms of use are open), in `$XDG_DATA_HOME/cranepm/psplib/`
(default `~/.local/share/cranepm/psplib/`): each set's instances unpacked in a folder of its name
(`j30/j301_1.sm`), and beside them its reference files as PSPLIB publishes them: `<set>.hrs`, the best
known makespans; `<set>.opt`, the proven optima, for a set fully solved; `<set>.lb`, the published lower
bounds, for some instances of the others. An instance's optimum is proven when its set's OPT file gives
it, or when its lower bound equals its best known makespan, as PSPLIB's LB files define.

Each instance's result is appended to `reports/quality-<date>.jsonl` as it finishes, so a run that stops
resumes where it stopped; the report, `reports/quality-<date>.md`, is rendered from those results.

usage: python benchmarks/rcpsp_benchmark.py [--folder DIR] [--sets j30 j60 j120] [--every j120=5]
"""

import argparse
import json
import os
import re
import statistics
import time
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import asdict, dataclass
from datetime import date
from pathlib import Path

from machine import load, load_text, machine
from cranepm import TECHNICAL_NAME

SETS = ("j30", "j60", "j120")
SOURCE = ("Kolisch, R. and Sprecher, A. (1996): PSPLIB, a project scheduling problem library, European "
          "Journal of Operational Research 96(1), 205-216; the single-mode sets and their HRS, OPT and LB "
          "files from https://www.om-db.wi.tum.de/psplib/getdata.php?mode=sm")
ROW = re.compile(r"^\s*(\d+)\s+(\d+)\s+(\d+)(?:\s|$)")
SOLVED = ("OPTIMAL", "FEASIBLE")


def default_folder() -> Path:
    """`$XDG_DATA_HOME/cranepm/psplib`, or `~/.local/share/cranepm/psplib`: outside any repository."""
    base = os.environ.get("XDG_DATA_HOME") or str(Path.home() / ".local" / "share")
    return Path(base) / TECHNICAL_NAME / "psplib"


# ----- the reference values -----


def reference_rows(text: str) -> dict[tuple[int, int], int]:
    """The (parameter, instance) -> value rows of a PSPLIB OPT, HRS or LB file: the first three whole
    numbers of each data line; header lines carry none."""
    rows = {}
    for line in text.splitlines():
        if m := ROW.match(line):
            rows[(int(m[1]), int(m[2]))] = int(m[3])
    return rows


@dataclass(frozen=True)
class Reference:
    """What PSPLIB publishes for one instance: its best known makespan (HRS), its proven optimum when
    there is one, and its lower bound when one is published."""

    best_known: int
    optimum: int | None
    lower_bound: int | None


def references(folder: Path, set_name: str) -> dict[tuple[int, int], Reference]:
    """Each instance's reference values, from the set's HRS file and its OPT or LB file (module docstring)."""

    def rows(suffix: str) -> dict[tuple[int, int], int] | None:
        path = folder / f"{set_name}.{suffix}"
        return reference_rows(path.read_text(errors="replace")) if path.exists() else None

    best, opt, lb = rows("hrs"), rows("opt"), rows("lb") or {}
    if best is None:
        raise FileNotFoundError(f"{folder / f'{set_name}.hrs'}: the set's best known makespans are missing")
    found = {}
    for key, ub in best.items():
        bound = lb.get(key)
        optimum = opt.get(key) if opt is not None else (ub if bound == ub else None)
        found[key] = Reference(ub, optimum, bound)
    return found


def instance_key(set_name: str, stem: str) -> tuple[int, int]:
    """An instance's (parameter, instance) from its file stem: `j3010_1` in set j30 is (10, 1)."""
    if not stem.startswith(set_name):
        raise ValueError(f"{stem}: not an instance of set {set_name}")
    parameter, sep, instance = stem[len(set_name):].partition("_")
    if not (sep and parameter.isdigit() and instance.isdigit()):
        raise ValueError(f"{stem}: not of the form {set_name}<parameter>_<instance>")
    return int(parameter), int(instance)


def sampled(set_name: str, paths: Iterable[Path], every: int) -> list[Path]:
    """Every `every`-th instance in (parameter, instance) order, from the first: a stated, deterministic sample."""
    ordered = sorted(paths, key=lambda p: instance_key(set_name, p.stem))
    return ordered[::every]


def gap(makespan: int, reference: Reference) -> tuple[float, str]:
    """The percent gap to the proven optimum, or to the best known when none is proven, and which it is."""
    if reference.optimum is not None:
        return 100 * (makespan - reference.optimum) / reference.optimum, "optimum"
    return 100 * (makespan - reference.best_known) / reference.best_known, "best known"


# ----- the solve -----


@dataclass(frozen=True)
class Result:
    """One instance solved: its status, the makespan found and CP-SAT's own bound, and its times."""

    set: str
    instance: str
    activities: int
    status: str
    makespan: int | None
    solver_bound: float | None
    deterministic_seconds: float
    wall_seconds: float


def solve(set_name: str, path: Path) -> Result:
    """One instance through PyJobShop's reader, solved with CranePM's solver parameters."""
    from ortools.sat.python.cp_model import CpSolver
    from pyjobshop import read
    from pyjobshop.solvers.ortools.CPModel import CPModel

    from cranepm.engine.pyjobshop_scheduler import SolverParameters

    data = read(path, instance_format="psplib")
    cp = CPModel(data)
    solver = CpSolver()
    SolverParameters().apply(solver)
    started = time.perf_counter()
    status = solver.status_name(solver.solve(cp.model))
    wall = time.perf_counter() - started
    solved = status in SOLVED
    return Result(set_name, path.stem, len(data.tasks) - 2,  # PSPLIB's jobs count a supersource and a sink
                  status, round(solver.objective_value) if solved else None,
                  solver.best_objective_bound if solved else None, solver.deterministic_time, wall)


def run(folder: Path, sets: Sequence[str], every: Mapping[str, int], results: Path) -> list[Result]:
    """Solve each set's (sampled) instances in order, appending each result to `results` as it
    finishes; instances already there are not solved again."""
    done = {(r.set, r.instance): r for r in read_results(results)}
    results.parent.mkdir(parents=True, exist_ok=True)
    found = []
    for set_name in sets:
        for path in sampled(set_name, (folder / set_name).glob("*.sm"), every.get(set_name, 1)):
            result = done.get((set_name, path.stem))
            if result is None:
                result = solve(set_name, path)
                with results.open("a") as out:
                    out.write(json.dumps(asdict(result)) + "\n")
                print(f"{set_name} {path.stem}: {result.status} {result.makespan} "
                      f"{result.deterministic_seconds:.2f} det-s {result.wall_seconds:.2f} s", flush=True)
            found.append(result)
    return found


def read_results(path: Path) -> list[Result]:
    if not path.exists():
        return []
    return [Result(**json.loads(line)) for line in path.read_text().splitlines() if line.strip()]


# ----- the report -----


def report(results: Sequence[Result], refs: Mapping[str, Mapping[tuple[int, int], Reference]],
           totals: Mapping[str, int], every: Mapping[str, int], machine_text: str, day: date,
           load_text: str = "") -> str:
    """The quality report: source, machine, the load the run met (`load_text`, its line left out when empty)
    and parameters; per set, the count solved, the gaps and the
    time against the number of activities; then every instance."""
    from cranepm.engine.pyjobshop_scheduler import SolverParameters

    parameters = SolverParameters()
    sets = [s for s in SETS if any(r.set == s for r in results)] + sorted(
        {r.set for r in results} - set(SETS))
    lines = [
        f"# PSPLIB quality benchmark, {day.isoformat()}",
        "",
        f"Source: {SOURCE}.",
        "",
        f"Machine: {machine_text}.",
        "",
        *([f"Load: {load_text}.", ""] if load_text else []),
        f"Solver: PyJobShop on OR-Tools CP-SAT with CranePM's parameters: one worker, random seed "
        f"{parameters.random_seed}, a work limit of {parameters.work_limit:g} deterministic seconds, "
        "minimizing the makespan; instances solved one at a time.",
        "",
        "Gap: to the proven optimum where there is one (the OPT file, or LB equal to the best known), "
        "otherwise to the best known (HRS), with the published lower bound beside it.",
        "",
        "## Summary by set",
        "",
        "| set | activities | instances run | solved | CP-SAT optimal | at the reference | mean gap % "
        "| worst gap % | mean det-s | max det-s | mean wall-s | max wall-s |",
        "|---|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    rows: list[str] = []
    for set_name in sets:
        mine = sorted((r for r in results if r.set == set_name), key=lambda r: instance_key(set_name, r.instance))
        gaps: list[tuple[float, str]] = []
        for r in mine:
            ref = refs[set_name][instance_key(set_name, r.instance)]
            g = None
            if r.makespan is not None:
                floor = ref.optimum if ref.optimum is not None else ref.lower_bound
                if floor is not None and r.makespan < floor:
                    raise ValueError(f"{r.instance}: makespan {r.makespan} is below the published bound {floor}; "
                                     "the reference files and instances are paired wrongly")
                g = gap(r.makespan, ref)
                gaps.append((g[0], r.instance))
            rows.append("| " + " | ".join([
                r.instance, str(r.activities), r.status, _or_dash(r.makespan),
                f"{ref.optimum if ref.optimum is not None else ref.best_known}",
                "optimum" if ref.optimum is not None else "best known",
                _or_dash(ref.lower_bound), _or_dash(None if r.solver_bound is None else round(r.solver_bound)),
                "-" if g is None else f"{g[0]:.1f}",
                f"{r.deterministic_seconds:.2f}", f"{r.wall_seconds:.2f}"]) + " |")
        solved = [r for r in mine if r.status in SOLVED]
        n_every = every.get(set_name, 1)
        run_text = f"{len(mine)} of {totals.get(set_name, len(mine))}" + (
            f" (1 in {n_every}, from the first)" if n_every > 1 else "")
        activities = sorted({r.activities for r in mine})
        lines.append("| " + " | ".join([
            set_name, ", ".join(map(str, activities)), run_text, str(len(solved)),
            str(sum(r.status == "OPTIMAL" for r in mine)),
            str(sum(g == 0 for g, _ in gaps)),
            f"{statistics.fmean(g for g, _ in gaps):.2f}" if gaps else "-",
            f"{max(gaps)[0]:.1f} ({max(gaps)[1]})" if gaps else "-",
            f"{statistics.fmean(r.deterministic_seconds for r in mine):.2f}",
            f"{max(r.deterministic_seconds for r in mine):.2f}",
            f"{statistics.fmean(r.wall_seconds for r in mine):.2f}",
            f"{max(r.wall_seconds for r in mine):.2f}"]) + " |")
    lines += [
        "",
        "## Every instance",
        "",
        "| instance | activities | status | makespan | reference | against | published LB | CP-SAT bound "
        "| gap % | det-s | wall-s |",
        "|---|---|---|---|---|---|---|---|---|---|---|",
        *rows,
        "",
    ]
    return "\n".join(lines)


def _or_dash(value: object) -> str:
    return "-" if value is None else str(value)


# ----- the command -----


def parse_every(items: Sequence[str]) -> dict[str, int]:
    every = {}
    for item in items:
        name, _, n = item.partition("=")
        if not n.isdigit() or int(n) < 1:
            raise argparse.ArgumentTypeError(f"--every takes SET=N with N a whole number of 1 or more: {item!r}")
        every[name] = int(n)
    return every


def main(argv: Sequence[str] | None = None) -> Path:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--folder", type=Path, default=default_folder(), help="the PSPLIB folder (module docstring)")
    parser.add_argument("--sets", nargs="+", default=list(SETS))
    parser.add_argument("--every", nargs="*", default=[], metavar="SET=N",
                        help="run every N-th instance of SET, in (parameter, instance) order")
    parser.add_argument("--date", type=date.fromisoformat, default=date.today(), help="the report's date")
    args = parser.parse_args(argv)
    every = parse_every(args.every)
    reports = args.folder / "reports"
    started = load()
    results_path = reports / f"quality-{args.date.isoformat()}.jsonl"
    results = run(args.folder, args.sets, every, results_path)
    refs = {s: references(args.folder, s) for s in args.sets}
    totals = {s: len(list((args.folder / s).glob("*.sm"))) for s in args.sets}
    out = reports / f"quality-{args.date.isoformat()}.md"
    out.write_text(report(results, refs, totals, every, machine(), args.date, load_text(started, load())))
    print(f"report: {out}")
    return out


if __name__ == "__main__":
    main()
