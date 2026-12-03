"""The manual's Validation page, manual/validation.md, generated from the benchmark reports where the benchmarks
write them (`make validation`, FOLDERS), at a milestone right after the runs; the page is committed and the reports
are not. The page asks one question a section, answers it with one table and states
the answer's limit: are CranePM's schedules good (PSPLIB), are they good on a real plan (the maintainer's plan,
stage by stage), is it fast enough (the generated plans and the real plan in one table), and how to read and
rerun these. Its lead gives three claims, each with its number. Each table is the reports' figures transposed,
measures as rows, a few columns wide, so it fits the manual's column. Every number on the page is a report's.

A report to publish is a benchmark's default run, `quality-<date>.md` (benchmarks/rcpsp_benchmark.py) or
`scale-<date>.md` (benchmarks/scale_benchmark.py, on the showcase's settings). A labelled run, or a private run on the user's own plan
(`scale-<date>-own-plan.md`), has another name and is never read; of such a run, only its summary to publish,
`real-plan-<date>.md` (scale_benchmark.plan_summary), is shown, as the maintainer's own plan. Of each kind, the
latest date shown. A scale report holding the user's project tree, from a run before the default took the
showcase's settings, is refused (`generated_sizes`).

usage: python benchmarks/validation_page.py [--reports FOLDER_OR_FILE ...] [--out FILE]
"""

import argparse
import re
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from rcpsp_benchmark import default_folder as quality_folder
from scale_benchmark import PROJECT_TREE, REAL_PLAN
from scale_benchmark import default_folder as scale_folder

ROOT = Path(__file__).resolve().parents[1]
# Where the benchmarks write their reports, the PSPLIB benchmark's and the scale benchmark's (the real plan's summary
# among the latter's).
FOLDERS = (quality_folder() / "reports", scale_folder() / "reports")
PAGE = ROOT / "manual" / "validation.md"
QUALITY = "quality"
SCALE = "scale"
PUBLISHED = re.compile(rf"^({QUALITY}|{SCALE}|{REAL_PLAN})-(\d{{4}}-\d{{2}}-\d{{2}})\.md$")
FIELD = re.compile(r"^(Source|Solver|Gap|Machine|Load): .*$", re.M)
# The machine the page's prose calls a lightweight laptop; a report from another machine needs that prose changed.
LAPTOP = "MacBook Air"
LOAD = re.compile(r"\d+\.\d+")  # the load averages in a report's Load line, as the run started and as it ended
RESTRICTIONS = re.compile(r"^Solver: .*?(one worker), random seed (\d+), a work limit of (\S+) deterministic seconds")
# The objective's tiers as a reader names them (engine/objective.py's TIERS, in its order).
STAGES = {"hard-deadline lateness": "hard deadlines", "soft-deadline lateness": "soft deadlines",
          "weekly-target shortfall": "weekly targets", "finish": "finish order"}
# The commands that rerun each benchmark and the page, from a clone set up as the developer guide says.
RERUN = [
    "make benchmark-quality   # PSPLIB; its problem sets go in ~/.local/share/cranepm/psplib/",
    "make benchmark-scale     # the generated plans",
    "python benchmarks/scale_benchmark.py --own-plan   # your own plan, kept private",
    "make validation          # this page, from the reports the runs just wrote",
]


@dataclass(frozen=True)
class Report:
    """One committed report: its file name, its date, its own lines by their lead word, and the table of each
    `## Summary by` section by the section's name, header first."""

    name: str
    day: str
    fields: dict[str, str]
    tables: dict[str, list[str]]

    @property
    def table(self) -> list[str]:
        """The first summary table."""
        return next(iter(self.tables.values()))

    def rows(self, section: str | None = None) -> list[dict[str, str]]:
        """The rows of a summary table, the first by default, each a mapping of column to cell."""
        table = self.table if section is None else self.tables[section]

        def cells(line: str) -> list[str]:
            return [c.strip() for c in line.strip().strip("|").split("|")]
        header = cells(table[0])
        return [dict(zip(header, cells(line), strict=True)) for line in table[2:]]


def read_report(path: Path) -> Report:
    """The report at `path`: its fields and the table of each `## Summary by` section."""
    text = path.read_text()
    fields = {m[1]: m[0] for m in FIELD.finditer(text)}
    tables = {s.split("\n", 1)[0]: [line for line in s.splitlines() if line.startswith("|")]
              for s in re.split(r"^## ", text, flags=re.M) if s.startswith("Summary by")}
    if not tables or "Machine" not in fields or "Load" not in fields:
        raise ValueError(f"{path}: a benchmark report names its machine and load and has a '## Summary by' section")
    match = PUBLISHED.match(path.name)
    assert match is not None  # narrows types only: latest() reads published names alone
    return Report(path.name, match[2], fields, tables)


def latest(reports: Sequence[Path], benchmark: str) -> Report:
    """The latest published report of `benchmark` among `reports`, each a folder or a file."""
    files = [f for path in reports for f in (sorted(path.iterdir()) if path.is_dir() else [path])]
    names = sorted((m[2], f) for f in files if (m := PUBLISHED.match(f.name)) and m[1] == benchmark)
    if not names:
        raise FileNotFoundError(f"no {benchmark}-<date>.md report in {', '.join(map(str, reports))}")
    return read_report(names[-1][1])


def generated_sizes(report: Report) -> list[dict[str, str]]:
    """A scale report's rows, each a generated plan; a row of the user's project tree, which only a run before the
    default took the showcase's settings holds, refuses the report."""
    rows = report.rows()
    if any(r["network"] == PROJECT_TREE for r in rows):
        raise ValueError(f"{report.name} holds the user's own project tree; rerun the scale benchmark, which now "
                         "runs on the showcase's settings")
    return rows


def listed(items: Sequence[str]) -> str:
    return items[0] if len(items) == 1 else f"{', '.join(items[:-1])} and {items[-1]}"


def table(header: Sequence[str], rows: Sequence[Sequence[str]]) -> list[str]:
    return ["| " + " | ".join(header) + " |", "|" + "---|" * len(header), *("| " + " | ".join(r) + " |" for r in rows), ""]


def mean(cell: str) -> str:
    """The mean of a "mean, max" cell."""
    return cell.split(",")[0]


@dataclass(frozen=True)
class Shown:
    """The reports the page shows, and the figures its lead and its sections share."""

    quality: Report
    scale: Report
    plan: Report

    @property
    def sets(self) -> list[dict[str, str]]:
        return self.quality.rows()

    @property
    def sizes(self) -> list[dict[str, str]]:
        return generated_sizes(self.scale)

    @property
    def real(self) -> dict[str, str]:
        [row] = self.plan.rows("Summary by plan")
        return row

    @property
    def stages(self) -> list[dict[str, str]]:
        return self.plan.rows("Summary by stage")


def lead(shown: Shown) -> list[str]:
    sets, sizes, real = shown.sets, shown.sizes, shown.real
    gaps = [f"{r['mean gap %']}% at {r['activities']}" for r in sets]
    gaps[0] = f"{sets[0]['mean gap %']}% longer than the best known at {sets[0]['activities']} activities"
    first = [f"{mean(r['provisional wall-s (mean, max)'])} s for {r['network']}" for r in sizes]
    first[0] += " tasks"
    met = [f"{STAGES[s['stage']]} {s['result']}" for s in shown.stages if s["proven best"] == "yes"]
    return [
        "# Validation",
        "",
        "<!-- Generated by `make validation` (benchmarks/validation_page.py); edit there, not here. -->",
        "",
        f"- **Good schedules.** On PSPLIB's standard problems, CranePM's schedules are on average "
        f"{listed(gaps)}.",
        f"- **Fast answers.** A first schedule in {listed(first)}; on the maintainer's {real['tasks']}-task plan, "
        f"`cranepm brief` answers in {real['`cranepm brief` right after a change, slowest s']} s.",
        f"- **Works on a real plan.** On the maintainer's own plan: {listed(met)}, "
        f"{'both' if len(met) == 2 else 'each'} proven the best possible.",
        "",
    ]


def quality(shown: Shown) -> list[str]:
    sets, report = shown.sets, shown.quality

    def problems(row: dict[str, str]) -> str:
        count = row["instances run"].partition(" (")[0]  # "120 of 600 (1 in 5, from the first)"
        return count.split(" of ")[0] if count.split(" of ")[0] == count.split(" of ")[-1] else count

    def one_in(row: dict[str, str]) -> str:
        one, _, every = row["instances run"].partition(" (")[2].split(",")[0].partition(" in ")  # "1 in 5"
        return f" At {row['activities']} activities, {one} problem in {every} was run."

    sampled = [one_in(r) for r in sets if " (" in r["instances run"]]
    rows = [
        ["problems", *(problems(r) for r in sets)],
        ["solved", *(r["solved"] for r in sets)],
        ["proven best", *(r["CP-SAT optimal"] for r in sets)],
        ["matched the best known", *(r["at the reference"] for r in sets)],
        ["mean gap", *(f"{r['mean gap %']}%" for r in sets)],
        ["worst gap", *(f"{r['worst gap %'].partition(' ')[0]}%" for r in sets)],
        ["mean time, s", *(r["mean wall-s"] for r in sets)],
        ["max time, s", *(r["max wall-s"] for r in sets)],
    ]
    return [
        "## 1. Are its schedules good?",
        "",
        "PSPLIB is the standard set of project scheduling problems, each with a best known schedule. The gap is how "
        f"much longer CranePM's schedule is.{''.join(sampled)}",
        "",
        *table(["", *(f"{r['activities']} activities" for r in sets)], rows),
        "PSPLIB tests the solver and its settings, not the rest of CranePM: its problems have no calendars, "
        "deadlines or weekly targets, and their tasks need several resources at once, which CranePM can't express. "
        "Section 2 tests the whole model.",
        "",
        report.fields["Source"],
        "",
    ]


def on_real_plan(shown: Shown) -> list[str]:
    rows = [[STAGES[s["stage"]], s["proven best"], s["result"]] for s in shown.stages]
    return [
        "## 2. Are they good on a real plan?",
        "",
        "The maintainer's real plan. The scheduler takes its goals in order, keeping each result while it works on "
        "the next; \"proven best\" means no schedule does better at that stage.",
        "",
        *table(["stage", "proven best?", "result"], rows),
        "One plan is one case, not a sample.",
        "",
    ]


def speed(shown: Shown) -> list[str]:
    sizes, real = shown.sizes, shown.real
    rows = [
        ["tasks", *(r["tasks"] for r in sizes), real["tasks"]],
        ["open", *(r["open tasks (mean)"] for r in sizes), real["open tasks"]],
        ["dependencies", *(r["dependencies (mean)"] for r in sizes), real["dependencies"]],
        ["first answer, s", *(mean(r["provisional wall-s (mean, max)"]) for r in sizes), real["provisional wall-s"]],
        ["full solve, s", *(mean(r["wall-s (mean, max)"]) for r in sizes), real["full solve wall-s"]],
        ["brief after a change, s", *("-" for _ in sizes), real["`cranepm brief` right after a change, slowest s"]],
        ["brief once solved, s", *("-" for _ in sizes), real["`cranepm brief` once the solve has ended, s"]],
    ]
    proven = [r["every stage optimal"].split(" of ") for r in sizes]  # "0 of 3"
    runs = sorted({r["runs"] for r in sizes})
    return [
        "## 3. Is it fast enough?",
        "",
        f"The numbered columns are generated plans, the mean of {listed(runs)} each, using the example plan's people, "
        "calendars and targets. The first answer is the provisional schedule `cranepm brief` shows while the full "
        "solve runs in the background, so a brief never waits for it.",
        "",
        *table(["", *(r["network"] for r in sizes), "real plan"], rows),
        f"Of the {sum(int(n) for _, n in proven)} generated solves, {sum(int(p) for p, _ in proven)} proved every "
        "stage best; the rest stopped at their work limits, so their full-solve times mostly measure those limits.",
        "",
    ]


def reading(shown: Shown) -> list[str]:
    """How to read and rerun the figures: the machine and the solver's restrictions, the same in every report
    shown, each run's load, what depends on the machine, the full reports, and the commands."""
    reports = [shown.quality, shown.scale, shown.plan]
    machines = {", ".join(r.fields["Machine"].removeprefix("Machine: ").split(", ")[:3]) for r in reports}
    restrictions = {m.groups() if (m := RESTRICTIONS.match(r.fields["Solver"])) else None for r in reports}
    if len(machines) != 1 or not next(iter(machines)).startswith(f"{LAPTOP}, ") or len(restrictions) != 1 or None in restrictions:
        raise ValueError(f"the page describes one machine, a {LAPTOP}, and one set of solver restrictions; the reports "
                         f"give {sorted(machines)} and {sorted(map(str, restrictions))}")
    [workers, seed, limit] = next(iter(restrictions))

    def load(report: Report) -> str:
        start, end = LOAD.findall(report.fields["Load"])
        return f"{start} to {end}"

    loads = [f"{what} {load(r)}" for what, r in (("PSPLIB", shown.quality), ("generated plans", shown.scale),
                                                ("real plan", shown.plan))]
    return [
        "## 4. How to read and rerun these",
        "",
        f"All runs: a lightweight laptop ({shown.quality.fields['Machine'].removeprefix('Machine: ').rstrip('.')}); "
        f"{workers.replace('worker', 'solver worker')}, random seed {seed}, a work limit of {limit} deterministic "
        f"seconds a stage. One-minute load average, start to end: {listed(loads)}.",
        "",
        "The work limit counts solver work, not clock time, so a rerun on the same versions gives the same "
        "schedules, gaps and stage results. Only the times change with the machine and its load; a faster machine "
        "will likely be faster.",
        "",
        "Rerun them from a clone set up by the [developer guide](contribute.md):",
        "",
        "```sh",
        *RERUN,
        "```",
        "",
    ]


def page(reports: Sequence[Path] = FOLDERS) -> str:
    """The Validation page from the latest published reports among `reports`, folders or files."""
    shown = Shown(latest(reports, QUALITY), latest(reports, SCALE), latest(reports, REAL_PLAN))
    return "\n".join([*lead(shown), *quality(shown), *on_real_plan(shown), *speed(shown), *reading(shown)])


def main(argv: Sequence[str] | None = None) -> Path:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--reports", type=Path, nargs="+", default=list(FOLDERS),
                        help="the folders or files the reports are read from (default: where the benchmarks write them)")
    parser.add_argument("--out", type=Path, default=PAGE, help="where the page is written")
    args = parser.parse_args(argv)
    args.out.write_text(page(args.reports))
    print(f"wrote {args.out}")
    return args.out


if __name__ == "__main__":
    main()
