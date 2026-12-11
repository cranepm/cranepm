"""The commands on the export's path, whose run makes the data file the dashboard reads: `cranepm example` writes a
data home, `cranepm load` rebuilds the store from one, and `cranepm export` schedules the stored inputs and writes the
data file, compared against the most recently saved baseline. make fixture runs the three to make the contract's
fixture, so this module lies on the frontend's boundary (tests/frontend_reach.py's REACHES); cranepm/cli/main.py,
which holds every other command, registers their parsers here and hands them over (`run`). `cranepm dashboard` and a
stale store's rebuild reuse the steps they share with them: `write_data` and `rebuilt`.
"""

import argparse
import sys
from datetime import datetime
from pathlib import Path
from typing import TYPE_CHECKING

from cranepm import TECHNICAL_NAME
from cranepm.cli.datahome import data_home, default_db, read_data_home, read_settings
from cranepm.cli.governance import NOT_ON_THIS_MACHINE
from cranepm.cli.inputs import short
from cranepm.cli.places import check_places
from cranepm.cli.reads import recorded
from cranepm.cli.scheduling import parse_instant, scheduled

if TYPE_CHECKING:
    from cranepm.domain.model import State
    from cranepm.engine.schedule import Schedule
    from cranepm.store.sqlite import SqliteRepository

COMMANDS = ("load", "export", "example")


def load_parser(commands: "argparse._SubParsersAction[argparse.ArgumentParser]", home_help: str, db_help: str) -> None:
    load = commands.add_parser("load", help="rebuild the store from the data home, its saved baselines included")
    load.add_argument("--data-home", type=Path, default=None, help=home_help)
    load.add_argument("--db", type=Path, default=None, help=db_help)


def export_parser(commands: "argparse._SubParsersAction[argparse.ArgumentParser]", db_help: str) -> None:
    export = commands.add_parser("export", help="schedule the stored inputs and write the data file, compared against "
                                                "the most recently saved baseline")
    export.add_argument("--out", type=Path, required=True, help="path of the data file to write")
    export.add_argument("--data-date", type=parse_instant, default=None,
                        help="'now' for the schedule, in UTC (default: the clock, rounded down to 15 minutes)")
    export.add_argument("--db", type=Path, default=None, help=db_help)


def example_parser(commands: "argparse._SubParsersAction[argparse.ArgumentParser]") -> None:
    sample = commands.add_parser("example", help="write the example data home, a showcase of several projects to run "
                                                 "CranePM on, into a new folder, and the settings that point CranePM at it when "
                                                 "there are none")
    sample.add_argument("folder", type=Path, help="a new or empty folder, outside CranePM's source tree")
    sample.add_argument("--small", action="store_true",
                        help="write the small example instead: two projects with fixed dates, the tests' fixture")


def run(args: argparse.Namespace) -> int:
    """Run `cranepm load`, `export` or `example` (COMMANDS) on the store, the one --db names or the default; their
    errors reach main.py's."""
    from cranepm.cli.example import example
    from cranepm.store.sqlite import SqliteRepository
    repository = SqliteRepository(getattr(args, "db", None) or default_db())
    if args.command == "load":
        print(load(data_home(args.data_home), repository))
    elif args.command == "example":
        print(example(args.folder, args.small), end="")
    else:
        print(write_export(repository.load_state(), repository, args.data_date, args.out))
    return 0


def load(home: Path, repository: "SqliteRepository") -> str:
    """`cranepm load`: rebuild the store from the data home (`rebuilt`); return the line saying what was
    loaded, and where."""
    nodes, saved = rebuilt(home, repository)
    return f"loaded {nodes}" + (f", {saved}," if saved else "") + f" into {short(repository.path)}"


def rebuilt(home: Path, repository: "SqliteRepository") -> tuple[str, str]:
    """Rebuild the store from the data home, its saved baselines included, with the places check's
    findings on stderr; return what was loaded, the nodes counted and the baselines (empty for none)."""
    from cranepm.cli import baselines
    with recorded() as reads:
        state = read_data_home(home)
        saved = tuple(baselines.saved(home))
    repository.replace_state(state, saved, tuple(reads.values()))
    for line in load_reports(state):
        print(line, file=sys.stderr)
    sys.stderr.flush()
    return (f"{counted(state.projects, 'project')}, {counted(state.groups, 'group')} and "
            f"{counted(state.tasks, 'task')}", f"with {counted(saved, 'baseline')}" if saved else "")


def load_reports(state: "State") -> list[str]:
    """What `cranepm load` reports and never blocks on: each project not on this machine, then the places check."""
    absent = [f"{TECHNICAL_NAME}: project {p.id} ({p.title}) is {NOT_ON_THIS_MACHINE}: the folder of its GOVERNANCE.md, "
              f"{short(Path(p.governance_path).parent)}, is absent, so its governance is unread; the rest of it loaded "
              "from the data home" for p in state.projects if not p.on_this_machine]
    return absent + [f"{TECHNICAL_NAME}: places: {finding}" for finding in check_places(state.projects, read_settings().workspace)]


def counted(items: tuple[object, ...], noun: str) -> str:
    return f"{len(items)} {noun}" + ("" if len(items) == 1 else "s")


def write_export(state: "State", repository: "SqliteRepository", data_date: datetime | None, out: Path) -> str:
    """Schedule `state`, write the data file to `out`, compared against the most recently saved baseline,
    and return the line saying so."""
    schedule = scheduled(state, data_date)
    write_data(state, schedule, repository, out)
    return f"wrote {short(out)} at data date {schedule.data_date.strftime('%Y-%m-%dT%H:%M:%SZ')}"


def write_data(state: "State", schedule: "Schedule", repository: "SqliteRepository", out: Path) -> None:
    """Write the data file of `schedule` to `out`, compared against the most recently saved baseline."""
    saved = repository.load_baselines()
    out.parent.mkdir(parents=True, exist_ok=True)
    from cranepm.export.writer import export_json  # the contract's models load only for an export
    out.write_text(export_json(state, schedule, saved[-1] if saved else None))
