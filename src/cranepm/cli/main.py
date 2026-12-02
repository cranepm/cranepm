"""The cranepm command: set this machine up (init) and, from an agent's answers, make a data home with its root
(init) or a project's GOVERNANCE.md (governance), load inputs, register categories and task types, add or edit a node, draw an id,
write nodes.jsonl in its canonical form, install the data home's commit hook and check its staged
nodes.jsonl, export the data file and open the dashboard on it, report the schedule's health, try changes on a copy (what-if),
set a task's status or record a commit's effect on its task, brief or find a node, diff two
revisions of the inputs, onboard a repository to the commit convention, and check a commit message
against it.

The inputs' one home is the data home, set in the user's settings or given with --data-home; the
SQLite store is a cache rebuilt from it, and from each project's GOVERNANCE.md, by `cranepm load`,
and by `cranepm brief` and `cranepm dashboard` when a file load read has changed since
(`inputs_newer_than`). Categories and task types are registries: `register` is the only way to add
a value, and creating a task or project never registers anything.

The CLI is where the outside world enters: it reads the clock when no data date is given, builds
time zones from their names, and passes both into the engine as data. A dependency cycle stops the
export with an error naming its tasks; it never reaches the file.
"""

import argparse
import json
import os
import sys
from datetime import datetime, timedelta, timezone
from importlib.metadata import PackageNotFoundError, version as installed_version
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from cranepm import TECHNICAL_NAME
from cranepm.cli.brief import ARCHIVED_FLAG, BriefError, project_brief, resolve, task_brief
from cranepm.cli.commits import check_message
from cranepm.cli.datahome import (
    DATA_KEY,
    DataHomeLocked,
    appended,
    checked_nodes,
    checked_data_home,
    chore,
    commit_file,
    commit_node,
    committed_text,
    inputs_newer_than,
    locked,
    new_id,
    read_data_home,
    read_data_home_at,
    read_settings,
    settings_path,
    state_from_files,
    uncommitted,
)
from cranepm.cli import baselines, status, whatif
from cranepm.cli.diff import compare
from cranepm.cli.find import find
from cranepm.cli.health import render as render_health
from cranepm.cli.hook import install_hook, staged_problems
from cranepm.cli.inputs import InputError, id_problem, short
from cranepm.cli.edit import changed_fields, subject as edit_subject, with_added, with_edited
from cranepm.cli.example import example
from cranepm.cli.init import governance as governance_command, init as init_command
from cranepm.cli.drafts import done_with, read_note, said as drafts_said
from cranepm.cli.interview import ANSWERS_FORM, answers_source
from cranepm.cli.nodes import NODES_FILE, canonical_text, ids_by_kind, named, parse, read_records, upgraded
from cranepm.cli.onboard import OnboardError, apply_changes, commit_place, foreign_hooks, is_data_home, planned_changes
from cranepm.cli.places import check_places, nearest_marker
from cranepm.cli.reads import recorded
from cranepm.cli.scheduling import PROVISIONAL, brief_schedule, checked, day_schedule, now_on_the_grid, scheduled
from cranepm.domain.model import Category, DomainError, State, TaskType
from cranepm.engine.baseline import compare as compare_with_baseline, freeze
from cranepm.engine.errors import CycleError, SchedulingInputError, SolverError
from cranepm.engine.health import health
from cranepm.engine.schedule import Schedule
from cranepm.engine.whatif import what_if
from cranepm.engine.slots import NoAvailabilityError
from cranepm.store.sqlite import SqliteRepository, StoreError

SLOT = timedelta(minutes=15)
__all__ = ["main", "now_on_the_grid", "scheduled"]


def default_db() -> Path:
    """`$XDG_DATA_HOME/cranepm/cranepm.db`, or `~/.local/share/cranepm/cranepm.db`: outside any repository."""
    base = os.environ.get("XDG_DATA_HOME") or str(Path.home() / ".local" / "share")
    return Path(base) / TECHNICAL_NAME / f"{TECHNICAL_NAME}.db"


def parse_instant(text: str) -> datetime:
    """A UTC instant such as `2026-11-16T14:00:00Z`."""
    try:
        value = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError as error:
        raise argparse.ArgumentTypeError(f"not an ISO 8601 instant: {text!r}") from error
    if value.tzinfo is None or value.utcoffset() != timedelta(0):
        raise argparse.ArgumentTypeError(f"the data date must be in UTC, written with Z: {text!r}")
    return value.astimezone(timezone.utc)


class VersionAction(argparse.Action):
    """`--version`: print `cranepm <version>` and exit 0. The version is the installed package's metadata, its one
    home, which a release stamps (copy.bara.sky's VERSION_FILE) and an editable install holds as the source names
    it; read only when asked, so a parser built where the package is not installed still builds."""

    def __init__(self, option_strings: list[str], dest: str = argparse.SUPPRESS, **kwargs: Any) -> None:
        super().__init__(option_strings, dest, nargs=0, default=argparse.SUPPRESS, **kwargs)

    def __call__(self, parser: argparse.ArgumentParser, namespace: argparse.Namespace, values: Any,
                 option_string: str | None = None) -> None:
        try:
            print(f"{TECHNICAL_NAME} {installed_version(TECHNICAL_NAME)}")
        except PackageNotFoundError:
            parser.exit(1, f"{TECHNICAL_NAME}: not installed, so it has no version\n")
        parser.exit(0)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog=TECHNICAL_NAME, description="Schedule work and export the frontend data file.")
    parser.add_argument("--version", action=VersionAction, help="print the installed CranePM's version and exit")
    archived_help = ("include archived work, an archived node and every node beneath it, which is left out by "
                     "default, as the views leave it out")
    db_help = "the store, CranePM's cache of the inputs (default: cranepm/cranepm.db under $XDG_DATA_HOME or ~/.local/share)"
    commands = parser.add_subparsers(dest="command", required=True)
    home_help = f"the data home of inputs (default: {DATA_KEY} in the settings, cranepm/config.toml under $XDG_CONFIG_HOME or ~/.config)"
    answers_help = ("the answers an agent drafted with you, as JSON, given itself or as a file holding it; the draft is "
                    "printed and nothing is written unless --settled is given")
    settled_help = "with --answers: the person who holds the work has settled the printed draft, so write it"
    starting = commands.add_parser("init", help="set this machine up: the data home, projects folder and time zone "
                                                "your settings name, and Claude Code's rules for cranepm's commands; "
                                                "given a data home, a clone among them, also its pre-commit hook. From "
                                                "an agent's answers, make the data home with its root, whose "
                                                "GOVERNANCE.md they hold, then its hook and first commit",
                                     epilog=ANSWERS_FORM + " From answers, init also takes human, timezone, workspace "
                                     "and category, each optional.")
    starting.add_argument("folder", type=Path, nargs="?", default=None,
                          help="a new or empty folder, or a data home (default: the settings' data home, else cranepm-data in this folder)")
    starting.add_argument("--answers", type=answers_source, default=None, help=answers_help)
    starting.add_argument("--settled", action="store_true", help=settled_help)
    governing = commands.add_parser("governance", help="write a project's GOVERNANCE.md, its purpose, intent and "
                                                       "objectives, from an agent's answers, or revise it",
                                    epilog=drafts_said(ANSWERS_FORM), formatter_class=argparse.RawDescriptionHelpFormatter)
    governing.add_argument("folder", type=Path, help="the project's folder, where its GOVERNANCE.md goes")
    governing.add_argument("--answers", type=answers_source, default=None, help=answers_help)
    governing.add_argument("--settled", action="store_true", help=settled_help)
    governing.add_argument("--revise", action="store_true",
                           help="the answers revise the folder's GOVERNANCE.md, whole as it is to read after: every slug "
                                "that stays is kept and none retired is reused; settled, it is committed alone in the "
                                "folder's repository, with the trace of each statement new, changed or retired")
    governing.add_argument("--note-file", type=Path, default=None, help="with --revise: a file holding the body of the "
                                                                       "revision's commit, its decision record")
    load = commands.add_parser("load", help="rebuild the store from the data home, its saved baselines included")
    load.add_argument("--data-home", type=Path, default=None, help=home_help)
    load.add_argument("--db", type=Path, default=None, help=db_help)
    register = commands.add_parser("register", help="add a category or task type to its registry in the store")
    kinds = register.add_subparsers(dest="registry", required=True)
    category = kinds.add_parser("category", help="register a project category")
    category.add_argument("name")
    category.add_argument("--one-at-a-time", action="store_true", help="the category holds one task at a time")
    category.add_argument("--weekly-target", type=float, default=None, metavar="H",
                          help="hours per week you aim to spend in the category")
    category.add_argument("--db", type=Path, default=None, help="write to this store instead of the data home")
    category.add_argument("--data-home", type=Path, default=None, help=home_help)
    task_type = kinds.add_parser("type", help="register a task type")
    task_type.add_argument("name")
    task_type.add_argument("--db", type=Path, default=None, help="write to this store instead of the data home")
    task_type.add_argument("--data-home", type=Path, default=None, help=home_help)
    fields_help = ("the node's fields as field=value words, in the node schema's names; "
                   "lists take commas, dependencies id[:lag],..., deadline and usage JSON")
    add = commands.add_parser("add", help="add a node to nodes.jsonl with a fresh id, checked first, and commit it "
                                           "in the data home; prints the id")
    add.add_argument("kind", choices=["project", "group", "task"], help="the node's kind (a new task is not started)")
    add.add_argument("fields", nargs="+", metavar="FIELD=VALUE", help=fields_help)
    add.add_argument("--note", default=None, help="a note for the data home's commit message")
    add.add_argument("--data-home", type=Path, default=None, help=home_help)
    edit = commands.add_parser("edit", help="change a node in nodes.jsonl, its kind and parent included, checked first, "
                                            "and commit it in the data home; FIELD= with no value removes the field")
    edit.add_argument("id", help="the node's id, which never changes")
    edit.add_argument("fields", nargs="+", metavar="FIELD=VALUE", help=fields_help)
    edit.add_argument("--note", default=None, help="a note for the data home's commit message")
    edit.add_argument("--data-home", type=Path, default=None, help=home_help)
    new = commands.add_parser("new-id", help="draw a fresh node id")
    new.add_argument("--data-home", type=Path, default=None, help=home_help)
    new.add_argument("--db", type=Path, default=None, help="avoid the ids in this store instead of the data home")
    fmt = commands.add_parser("fmt", help="write nodes.jsonl in its canonical form")
    fmt.add_argument("--check", action="store_true", help="report the lines that would change, and change nothing; "
                                                         "exit 1 when any would")
    fmt.add_argument("--data-home", type=Path, default=None, help=home_help)
    hook = commands.add_parser("install-hook", help="install the data home's pre-commit hook, which checks the staged "
                                                     "nodes.jsonl at every commit")
    hook.add_argument("--data-home", type=Path, default=None, help=home_help)
    nodes_check = commands.add_parser("check-nodes", help="check the staged nodes.jsonl against the node schema, the tree "
                                                          "and its canonical form (run by the data home's pre-commit hook)")
    nodes_check.add_argument("--data-home", type=Path, default=None, help=home_help)
    export = commands.add_parser("export", help="schedule the stored inputs and write the data file, compared against "
                                                "the most recently saved baseline")
    export.add_argument("--out", type=Path, required=True, help="path of the data file to write")
    export.add_argument("--data-date", type=parse_instant, default=None,
                        help="'now' for the schedule, in UTC (default: the clock, rounded down to 15 minutes)")
    export.add_argument("--db", type=Path, default=None, help=db_help)
    shown = commands.add_parser("dashboard", help="schedule the stored inputs, write the data file and open the "
                                                  "dashboard on it in the browser, served on this machine from the "
                                                  "views CranePM carries; Ctrl-C stops it")
    shown.add_argument("--out", type=Path, default=None,
                       help="path of the data file to write (default: dashboard-data.json beside the store)")
    shown.add_argument("--port", type=int, default=0, help="the port on 127.0.0.1 to serve it at (default: a free one)")
    shown.add_argument("--no-browser", action="store_true", help="print the dashboard's address and open no browser")
    shown.add_argument("--data-date", type=parse_instant, default=None,
                       help="'now' for the schedule, in UTC (default: the clock, rounded down to 15 minutes)")
    shown.add_argument("--db", type=Path, default=None, help=db_help)
    brief = commands.add_parser("brief", help="print what a task or project is for, when it runs and what it depends on")
    brief.add_argument("id", nargs="?", default=None, help="a node id: a task's, a group's or a project's")
    which = brief.add_mutually_exclusive_group()
    which.add_argument("--here", action="store_true",
                       help="brief the project whose marker is in this folder or the nearest one above it; "
                            "outside any marker, print nothing (run by a session-start hook)")
    which.add_argument("--task", action="store_true", help="read the id as a task's or a group's")
    which.add_argument("--project", action="store_true", help="read the id as a project's")
    brief.add_argument("--all", action="store_true", dest="all_tasks",
                       help="in a project brief, list every task, done and cancelled ones included")
    brief.add_argument(ARCHIVED_FLAG, action="store_true", help=archived_help)
    brief.add_argument("--data-date", type=parse_instant, default=None,
                       help="'now' for the schedule, in UTC (default: the clock, rounded down to 15 minutes)")
    brief.add_argument("--db", type=Path, default=None, help=db_help)
    finder = commands.add_parser("find", help="list the nodes whose words contain every word given")
    finder.add_argument("words", nargs="+")
    finder.add_argument("--data-date", type=parse_instant, default=None,
                        help="'now' for the statuses, in UTC (default: the clock, rounded down to 15 minutes)")
    finder.add_argument("--db", type=Path, default=None, help=db_help)
    differ = commands.add_parser("diff", help="what changed in the network and the schedule between two revisions "
                                              "of the data home")
    differ.add_argument("before", help="a git revision of the data home")
    differ.add_argument("after", help="a git revision of the data home")
    differ.add_argument("--data-home", type=Path, default=None, help=home_help)
    differ.add_argument("--data-date", type=parse_instant, default=None,
                        help="'now' for both schedules, in UTC (default: the clock, rounded down to 15 minutes)")
    onboard = commands.add_parser("onboard", help="make a folder a place of a project: write its marker and add it "
                                                  "to the project's node, pointing a project that names no "
                                                  "governance to the folder's GOVERNANCE.md; in a repository, install "
                                                  "the commit-msg hook and template, point its agents to "
                                                  "`cranepm brief`, and commit the files it wrote there with the "
                                                  "folder's new GOVERNANCE.md. Write that GOVERNANCE.md, "
                                                  "with its Purpose, Intent and Objectives, first")
    onboard.add_argument("folder", type=Path, help="the folder to make a place, under the workspace")
    onboard.add_argument("--project", required=True, help="the project id the folder's work belongs to")
    onboard.add_argument("--dry-run", action="store_true", help="list what would change and change nothing")
    noting = onboard.add_mutually_exclusive_group()
    noting.add_argument("--note", default=None, help="the body of the place's commit: the decision record that "
                                                     "brings the governance in")
    noting.add_argument("--note-file", type=Path, default=None, help="a file holding the body of the place's commit, "
                                                                     "as --note gives it")
    onboard.add_argument("--data-home", type=Path, default=None, help=home_help)
    baseline = commands.add_parser("baseline", help="save a frozen copy of the schedule in the data home, or, from the "
                                                    "store, list the saved ones or report the late and slipped tasks "
                                                    "against one")
    actions = baseline.add_subparsers(dest="action", required=True)
    saving = actions.add_parser("save", help="schedule the stored inputs and save the schedule's dates under a name, "
                                             "in the data home's baselines/ folder")
    saving.add_argument("name", help="the name to find it by, lowercase letters and digits joined by hyphens, e.g. "
                                     "q1-plan; it may repeat, and the baseline also gets an id of its own")
    listing_parser = actions.add_parser("list", help="the saved baselines, oldest first")
    comparing = actions.add_parser("compare", help="the late tasks, and the tasks that slipped against a baseline")
    comparing.add_argument("name", nargs="?", default=None,
                           help="the baseline's id, or its name, meaning the most recent with that name "
                                "(default: the most recently saved)")
    for sub in (saving, comparing):
        sub.add_argument("--data-date", type=parse_instant, default=None,
                         help="'now' for the schedule, in UTC (default: the clock, rounded down to 15 minutes)")
        sub.add_argument("--db", type=Path, default=None, help=db_help)
    saving.add_argument("--saved-at", type=parse_instant, default=None,
                        help="when it is saved, in UTC (default: the clock)")
    saving.add_argument("--data-home", type=Path, default=None, help=home_help)
    listing_parser.add_argument("--db", type=Path, default=None, help=db_help)
    healthy = commands.add_parser("health", help="what is wrong with the schedule, or about to be: late, will miss, "
                                                 "at risk, slipped, budgets and each week's hours")
    healthy.add_argument(ARCHIVED_FLAG, action="store_true", help=archived_help)
    healthy.add_argument("--baseline", default=None,
                         help="the baseline to compare against, by id or name (default: the most recently saved)")
    healthy.add_argument("--data-date", type=parse_instant, default=None,
                         help="'now' for the schedule, in UTC (default: the clock, rounded down to 15 minutes)")
    healthy.add_argument("--db", type=Path, default=None, help=db_help)
    trying = commands.add_parser("what-if", help="make changes to a copy of the data home's nodes, in the words of "
                                                 "`cranepm add` and `cranepm edit`, and print what moved: finish dates, "
                                                 "tasks that newly will miss a deadline, weekly hours; nothing is "
                                                 "stored")
    trying.add_argument("changes", nargs="+", metavar="CHANGE",
                        help="add <kind> FIELD=VALUE ... or edit <id> FIELD=VALUE ..., several joined by `then`")
    trying.add_argument("--data-home", type=Path, default=None, help=home_help)
    trying.add_argument("--data-date", type=parse_instant, default=None,
                        help="'now' for both schedules, in UTC (default: the clock, rounded down to 15 minutes)")
    setting = commands.add_parser("status", help="set a task's status, actual dates and remaining work, and commit "
                                                 "the change in the data home with an optional note; or, with "
                                                 "--commit, record a commit's effect on its task")
    setting.add_argument("id", nargs="?", default=None, help="the task's id")
    setting.add_argument("words", nargs="*", metavar="STATUS|remaining=H",
                         help="not_started, in_progress, done or cancelled, and/or remaining=<hours>")
    setting.add_argument("--at", type=parse_instant, default=None,
                         help="when the status changed, in UTC (default: the clock)")
    setting.add_argument("--note", default=None, help="a note for the data home's commit message")
    setting.add_argument("--commit", default=None, metavar="REV",
                         help="record this commit's effect on the task it names, by the commit convention "
                              "(run by the post-commit hook)")
    setting.add_argument("--repo", type=Path, default=None, help="the repository of --commit (default: this folder)")
    setting.add_argument("--data-home", type=Path, default=None, help=home_help)
    sample = commands.add_parser("example", help="write the example data home, a showcase of several projects to run "
                                                 "CranePM on, into a new folder, and the settings that point CranePM at it when "
                                                 "there are none")
    sample.add_argument("folder", type=Path, help="a new or empty folder, outside CranePM's source tree")
    sample.add_argument("--small", action="store_true",
                        help="write the small example instead: two projects with fixed dates, the tests' fixture")
    check = commands.add_parser("check-commit", help="check a commit message against the convention "
                                                     "(run by the commit-msg hook)")
    check.add_argument("message", type=Path, help="the file holding the commit message")
    check.add_argument("--data-home", type=Path, default=None, help=home_help)
    return parser


def data_home(given: Path | None) -> Path:
    """The data home given, or the one in the settings; checked, with a warning when not in git."""
    path = given or read_settings().data_home
    if path is None:
        raise InputError(f"no data home: give --data-home, or set {DATA_KEY} in {short(settings_path())}")
    home, warning = checked_data_home(path)
    if warning:
        print(f"{TECHNICAL_NAME}: warning: {warning}", file=sys.stderr)
    return home


def warn_of_old_settings() -> None:
    """Print, once a command, each warning the settings carry: a key read under its old name. A settings
    file that cannot be read is left to the command that reads it, which reports why."""
    try:
        warnings = read_settings().warnings
    except InputError:
        return
    for warning in warnings:
        print(f"{TECHNICAL_NAME}: warning: {warning}", file=sys.stderr)


def main(argv: list[str] | None = None) -> int:
    """Run one command and return its exit status: 0 done, 1 an input or scheduling error, 2 a usage error."""
    args = build_parser().parse_args(sys.argv[1:] if argv is None else argv)
    repository = SqliteRepository(getattr(args, "db", None) or default_db())
    if args.command == "brief" and (args.id is None) != args.here:
        print(f"{TECHNICAL_NAME} brief: error: give a task's or a project's id, or --here", file=sys.stderr)
        return 2
    warn_of_old_settings()
    try:
        if args.command in ("init", "governance"):
            try:
                print(init_command(args.folder, args.answers, args.settled)
                      if args.command == "init" else governance_command(args.folder, args.answers, args.settled, args.revise,
                                                       read_note(args.note_file) if args.note_file else None), end="")
                if args.settled:
                    done_with(args.answers)
                    done_with(getattr(args, "note_file", None))
            except (EOFError, KeyboardInterrupt):
                print(f"\n{TECHNICAL_NAME} {args.command}: stopped; nothing was written", file=sys.stderr)
                return 1
            return 0
        if args.command == "load":
            print(load(data_home(args.data_home), repository))
            return 0
        if args.command == "fmt":
            return fmt(data_home(args.data_home), args.check)
        if args.command == "install-hook":
            print(install_hook(data_home(args.data_home)))
            return 0
        if args.command == "check-nodes":
            problems = staged_problems(data_home(args.data_home))
            for problem in problems:
                print(f"{TECHNICAL_NAME}: commit refused: {problem}", file=sys.stderr)
            return 1 if problems else 0
        if args.command == "register":
            return register(args, repository)
        if args.command == "add":
            print(add_node(args))
            return 0
        if args.command == "edit":
            print(edit_node(args))
            return 0
        if args.command == "new-id":
            if args.db:
                taken = node_ids(repository.load_state()) | {b.id for b in repository.load_baselines()}
            else:
                home = data_home(args.data_home)
                taken = node_ids(read_data_home(home)) | baselines.ids(home)
            print(new_id(taken))
            return 0
        if args.command == "diff":
            home = data_home(args.data_home)
            when = args.data_date or now_on_the_grid()
            before, after = read_data_home_at(home, args.before), read_data_home_at(home, args.after)
            print(compare(before, scheduled(before, when), after, scheduled(after, when)), end="")
            return 0
        if args.command == "what-if":
            return what_if_command(args)
        if args.command == "status":
            return status_command(args)
        if args.command == "brief" and args.here:
            return brief_here(args, repository)
        if args.command == "onboard":
            return onboard(args)
        if args.command == "example":
            print(example(args.folder, args.small), end="")
            return 0
        if args.command == "check-commit":
            ids = ids_by_kind(data_home(args.data_home))
            reasons = check_message(args.message.read_text(), ids["task"], ids["project"])
            for reason in reasons:
                print(f"{TECHNICAL_NAME}: commit rejected: {reason}", file=sys.stderr)
            return 1 if reasons else 0
        if args.command == "baseline" and args.action == "list":
            print(baselines.listing(repository.load_baselines()), end="")
            return 0
        if args.command == "dashboard":
            return dashboard_command(args, repository)
        if args.command == "brief":
            refresh(args, repository)
        state = repository.load_state()
        if args.command == "baseline":
            return baseline(args, state, repository)
        if args.command == "health":
            saved = repository.load_baselines()
            chosen = (baselines.chosen(saved, args.baseline, f"the store at {short(repository.path)}")
                      if saved or args.baseline else None)
            zone = ZoneInfo(read_settings().display_zone)
            found = health(state, day_schedule(state, args.data_date, repository.path, zone), chosen)
            print(render_health(state, found, chosen, zone, args.archived), end="")
            return 0
        if args.command == "find":
            schedule = day_schedule(state, args.data_date, repository.path, ZoneInfo(read_settings().display_zone))
            print(find(state, schedule, args.words), end="")
            return 0
        if args.command == "brief":
            kind = resolve(state, args.id, as_task=args.task, as_project=args.project,
                           store=f"the store at {short(repository.path)}")
            zone = ZoneInfo(read_settings().display_zone)
            schedule, provisional = brief_schedule(state, args.data_date, repository.path, zone)
            print_provisional(provisional)
            text = (project_brief(state, schedule, args.id, zone, args.all_tasks, args.archived) if kind == "project"
                    else task_brief(state, schedule, args.id, zone, args.archived))
            print(text, end="")
            return 0
        print(write_export(state, repository, args.data_date, args.out))
        return 0
    except CycleError as error:
        print(f"{TECHNICAL_NAME}: error: {error}", file=sys.stderr)
        return 1
    except (BriefError, OnboardError, InputError, DomainError, SchedulingInputError, SolverError, NoAvailabilityError,
            StoreError, ZoneInfoNotFoundError, OSError) as error:
        for line in str(error).splitlines():
            print(f"{TECHNICAL_NAME}: error: {line}", file=sys.stderr)
        return 1


def write_export(state: State, repository: SqliteRepository, data_date: datetime | None, out: Path) -> str:
    """Schedule `state`, write the data file to `out`, compared against the most recently saved baseline,
    and return the line saying so."""
    schedule = scheduled(state, data_date)
    write_data(state, schedule, repository, out)
    return f"wrote {short(out)} at data date {schedule.data_date.strftime('%Y-%m-%dT%H:%M:%SZ')}"


def write_data(state: State, schedule: Schedule, repository: SqliteRepository, out: Path) -> None:
    """Write the data file of `schedule` to `out`, compared against the most recently saved baseline."""
    saved = repository.load_baselines()
    out.parent.mkdir(parents=True, exist_ok=True)
    from cranepm.export.writer import export_json  # the contract's models load only for an export
    out.write_text(export_json(state, schedule, saved[-1] if saved else None))


def dashboard_command(args: argparse.Namespace, repository: SqliteRepository) -> int:
    """`cranepm dashboard`: read the plan, schedule it, write the data file and serve the dashboard on it,
    saying before each step that can take time what it is doing, so the command never looks hung; a step
    that fails is named before its error, and Ctrl-C at any step says the command stopped."""
    from cranepm.cli.dashboard import DATA_FILE, built, serve
    step = "finding the dashboard's views"
    try:
        built()  # refused before scheduling, when there are no views to show the schedule in
        step = "reading your plan"
        setting = read_settings().data_home
        print(f"reading your plan from the data home {short(setting)}..." if args.db is None and setting
              else f"reading your plan from the store {short(repository.path)}...", flush=True)
        refresh(args, repository)
        state = repository.load_state()
        step = "scheduling your plan"
        print(f"scheduling {counted(state.tasks, 'task')}...", flush=True)
        schedule = scheduled(state, args.data_date)
        step = "writing the dashboard's data"
        out = args.out or repository.path.parent / DATA_FILE
        print(f"writing the dashboard's data to {short(out)}, at data date {schedule.data_date:%Y-%m-%d %H:%M} UTC...",
              flush=True)
        write_data(state, schedule, repository, out)
        step = "serving the dashboard"
        serve(out, args.port, not args.no_browser)
    except KeyboardInterrupt:
        print(f"\nstopped while {step}; the dashboard was not started", flush=True)
        return 1
    except Exception:
        print(f"{TECHNICAL_NAME}: {step} failed:", file=sys.stderr, flush=True)
        raise
    return 0


def status_command(args: argparse.Namespace) -> int:
    """`cranepm status`: set a task's status, or record a commit's effect on its task, and commit that change
    alone in the data home (cranepm/cli/status.py), under the writers' lock (`locked`). The post-commit
    hook's run (`--commit`) that waits out the lock fails open: the commit stands, and a warning says
    how to record its effect."""
    home = data_home(args.data_home)
    if args.commit is None:
        with locked(home):
            return set_status(args, home, None)
    repo = args.repo or Path.cwd()
    if is_data_home(repo, home):
        print(f"{short(repo)} is the data home, whose commits are {TECHNICAL_NAME}'s own records, each naming the task it "
              f"records; a commit there counts as work on no task, so {args.commit} changes nothing")
        return 0
    read = status.read_commit(repo, args.commit)
    if read is None:
        return 0
    try:
        with locked(home):
            return set_status(args, home, read)
    except DataHomeLocked as error:
        print(f"{TECHNICAL_NAME}: warning: {error}. The commit stands; record its effect on {read.task} with "
              f"`{TECHNICAL_NAME} status --commit {read.sha} --repo {short(repo)}`", file=sys.stderr)
        return 0


def set_status(args: argparse.Namespace, home: Path, read: status.CommitRead | None) -> int:
    """`cranepm status` on the data home's nodes as they are once its lock is held: `read`, the commit whose
    effect is recorded, or None for the status the arguments give."""
    records = read_records(home)
    if read is not None:
        raw = next((r for r in records if r["id"] == read.task and r["kind"] == "task"), None)
        if raw is None and any(r["id"] == read.task and r["kind"] == "project" for r in records):
            return 0  # CranePM's own record of a project in its place (cranepm/cli/commits.py): work on no task
        if raw is None:
            print(f"{TECHNICAL_NAME}: warning: {read.source} names {read.task}, which is no task in {short(home / NODES_FILE)}",
                  file=sys.stderr)
            return 0
        change, warning = status.change_from(read, raw)
        if warning is not None:
            print(f"{TECHNICAL_NAME}: warning: {warning}", file=sys.stderr)
        if change is None:
            return 0
        note: str | None = f"{read.repo} commit {read.sha}: {read.subject}"
    else:
        if args.id is None or (args.repo is not None):
            raise InputError("give a task's id and its status or remaining=<hours>, or --commit <rev> [--repo <folder>]")
        check_id("task", args.id)
        raw = status.task_record(records, args.id)
        change = status.change_of(args.words, args.at or datetime.now(timezone.utc).replace(microsecond=0))
        note = args.note
    changed = status.applied(raw, change)
    unused = status.unused_at(changed, change.at) if read is None and args.at is not None else None
    if unused is not None:
        print(f"{TECHNICAL_NAME}: warning: {unused}", file=sys.stderr)
    if changed == raw:
        print(f"{named(raw)} is already {status.SAID[raw['status']]}; nothing changed")
        return 0
    message = status.subject(raw, changed, read) + noted(note)
    made = write_committed(home, [changed if r is raw else r for r in records], raw, changed, message)
    print(f"{message.splitlines()[0]}; committed in the data home as {made}" if made is not None
          else f"recorded in {short(home / NODES_FILE)}: {message.splitlines()[0]}")
    return 0


def what_if_command(args: argparse.Namespace) -> int:
    """`cranepm what-if`: schedule the data home's nodes as they are and with the changes made, at one data date,
    and print what moved (cranepm/cli/whatif.py); nothing is written."""
    home = data_home(args.data_home)
    made = whatif.changes(args.changes, build_parser())
    before = read_data_home(home)
    records = whatif.changed(read_records(home), made, baselines.ids(home), short(home / NODES_FILE))
    _, after = checked_nodes(home, records)
    assert after is not None  # the data home loaded as it is (`before`), so the changed one is read in full
    when = args.data_date or now_on_the_grid()
    moved = what_if(before, scheduled(before, when), after, scheduled(after, when))
    print(whatif.render(args.changes, before, after, moved, ZoneInfo(read_settings().display_zone)), end="")
    return 0


def baseline(args: argparse.Namespace, state: State, repository: SqliteRepository) -> int:
    """Save a baseline of the stored inputs' schedule in the data home, or report late and slipped tasks
    against one read from the store (cranepm/cli/baselines.py)."""
    schedule = scheduled(state, args.data_date)
    if args.action == "save":
        home = data_home(args.data_home)
        saved_at = args.saved_at or datetime.now(timezone.utc).replace(microsecond=0)
        with locked(home):
            commit, changed = baselines.commit_of(home)
            ident = new_id(node_ids(state) | baselines.ids(home))
            path, text = baselines.file_of(home, freeze(schedule, ident, args.name, saved_at, commit, changed))
            made = commit_file(home, path.relative_to(home).as_posix(), text, text,
                               chore(home, f"baseline saved, {args.name} ({ident})"))
        print(f"saved baseline {args.name!r} as {ident} at {short(path)}"
              + ("" if made is None else f"; committed in the data home as {made}")
              + f"; run `{TECHNICAL_NAME} load` to read it into the store")
        return 0
    chosen = baselines.chosen(repository.load_baselines(), args.name, f"the store at {short(repository.path)}")
    print(baselines.report(state, compare_with_baseline(schedule, chosen), chosen), end="")
    return 0


def onboard(args: argparse.Namespace) -> int:
    """`cranepm onboard`: list, or make, the changes that make a folder a place of a project; the changes are
    planned and made under the data home's writers' lock (`locked`), and the project's node is committed
    there alone (cranepm/cli/onboard.py). The dry run lists every change, then names each hook onboarding
    did not write, which stops onboarding until it is moved aside, and exits 1 when one stands."""
    check_id("project", args.project)
    home = data_home(args.data_home)
    if is_data_home(args.folder, home):
        print(f"{args.folder} is in the data home, whose commits are {TECHNICAL_NAME}'s own records and count as "
              "work on no task: it takes its marker and its place alone, with no commit hook, commit template or agent line")
    if args.dry_run:
        changes = planned_changes(args.folder, args.project, read_settings().workspace, home)
        for change in changes:
            print(f"would {change.description}")
        if not changes:
            print(f"{args.folder} is already onboarded")
        standing = foreign_hooks(changes)
        for line in standing:
            print(f"{TECHNICAL_NAME}: error: {line}", file=sys.stderr)
        return 1 if standing else 0
    with locked(home):
        changes = planned_changes(args.folder, args.project, read_settings().workspace, home)
        made = apply_changes(changes)
    for change in changes:
        print(change.description)
    if not changes:
        print(f"{args.folder} is already onboarded")
        return 0
    if made is not None:
        print(f"committed the project's change in the data home as {made}")
    note = read_note(args.note_file) if args.note_file else args.note
    placed = commit_place(changes, note)  # its post-commit hook takes the lock released above
    if placed is not None:
        print(f"committed onboarding's record in the place as {placed}")
        done_with(args.note_file)
    print(f"run `{TECHNICAL_NAME} load` to refresh the store")
    return 0


def brief_here(args: argparse.Namespace, repository: SqliteRepository) -> int:
    """`cranepm brief --here`: the brief of the project whose marker is in the current folder or the
    nearest one above it. Outside any marker it prints nothing, so a session-start hook adds nothing
    to a session begun outside the project tree. The store is read only once a marker is found."""
    found = nearest_marker(Path.cwd())
    if found is None:
        return 0
    folder, marker = found
    refresh(args, repository)
    state = repository.load_state()
    if marker.project is None or not any(p.id == marker.project for p in state.projects):
        named = "no project" if marker.project is None else f"project {marker.project}"
        print(f"{TECHNICAL_NAME}: the marker {short(folder / marker.name)} names {named}, which is not in the store at "
              f"{short(repository.path)}")
        return 0
    zone = ZoneInfo(read_settings().display_zone)
    schedule, provisional = brief_schedule(state, args.data_date, repository.path, zone)
    print_provisional(provisional)
    print(project_brief(state, schedule, marker.project, zone, args.all_tasks, args.archived), end="")
    return 0


def print_provisional(provisional: bool) -> None:
    """The line saying a brief's schedule figures are provisional (`scheduling.PROVISIONAL`), and a blank line,
    before the brief, in its output, so whoever reads the brief reads it first; nothing for a solved schedule."""
    if provisional:
        print(PROVISIONAL + "\n")


def load(home: Path, repository: SqliteRepository) -> str:
    """`cranepm load`: rebuild the store from the data home (`rebuilt`); return the line saying what was
    loaded, and where."""
    nodes, saved = rebuilt(home, repository)
    return f"loaded {nodes}" + (f", {saved}," if saved else "") + f" into {short(repository.path)}"


def rebuilt(home: Path, repository: SqliteRepository) -> tuple[str, str]:
    """Rebuild the store from the data home, its saved baselines included, with the places check's
    findings on stderr; return what was loaded, the nodes counted and the baselines (empty for none)."""
    with recorded() as reads:
        state = read_data_home(home)
        saved = tuple(baselines.saved(home))
    repository.replace_state(state, saved, tuple(reads.values()))
    for line in load_reports(state):
        print(line, file=sys.stderr)
    sys.stderr.flush()
    return (f"{counted(state.projects, 'project')}, {counted(state.groups, 'group')} and "
            f"{counted(state.tasks, 'task')}", f"with {counted(saved, 'baseline')}" if saved else "")


REBUILT = (TECHNICAL_NAME + ": rebuilt the store, which was older than its inputs\n"
           "  from {home}\n  loaded {loaded}\n  into {store}")


def refresh(args: argparse.Namespace, repository: SqliteRepository) -> None:
    """Rebuild the default store from the settings' data home when an input it was built from has changed
    (`inputs_newer_than`), so a brief or the dashboard reads the plan as its files hold it, saying so in
    short lines (REBUILT); a rebuild that fails stops the command with its error. A store given with --db is read as given, since it may be built from another data home,
    and with no data home set there is nothing to compare."""
    setting = read_settings().data_home
    if args.db is not None or setting is None:
        return
    home, warning = checked_data_home(setting)
    if not inputs_newer_than(home, repository.path):
        return
    if warning:
        print(f"{TECHNICAL_NAME}: warning: {warning}", file=sys.stderr)
    nodes, saved = rebuilt(home, repository)
    print(REBUILT.format(home=short(home), loaded=nodes + (f", {saved}" if saved else ""), store=short(repository.path)),
          file=sys.stderr)


def load_reports(state: State) -> list[str]:
    """What `cranepm load` reports and never blocks on: the places check."""
    return [f"{TECHNICAL_NAME}: places: {finding}" for finding in check_places(state.projects, read_settings().workspace)]


def counted(items: tuple[object, ...], noun: str) -> str:
    return f"{len(items)} {noun}" + ("" if len(items) == 1 else "s")


def node_ids(state: State) -> set[str]:
    """Every node's id: the ids a fresh one must differ from."""
    return {p.id for p in state.projects} | {g.id for g in state.groups} | {t.id for t in state.tasks}


def fmt(home: Path, check: bool) -> int:
    """`cranepm fmt`: write nodes.jsonl in its canonical form, or with `check` report what would change.
    It moves each project's parents to parent first (`upgraded`); a file that then breaks the node schema
    is reported, never rewritten. The write is made under the writers' lock and commits its own change alone (`commit_file`): the last commit's nodes.jsonl in its canonical
    form, when that differs from it. The lines of the working file the last commit lacks are a session's
    uncommitted change, written in their canonical form and kept uncommitted."""
    path = home / NODES_FILE
    shown = short(path)
    if not path.exists():
        raise InputError(f"no {shown}; the data home's nodes live there")
    if check:
        text = path.read_text()
        differing, moved = rewritten(text, canonical_text(parse(upgraded(text)[0], shown)))
        if differing is None:
            print(f"{shown}: nothing to change")
            return 0
        print(f"{shown}: not in its canonical form{moved}; `cranepm fmt` writes it", file=sys.stderr)
        for line in differing:
            print(f"  {json.loads(line)['id']}: {line}", file=sys.stderr)
        return 1
    with locked(home):
        text = path.read_text()
        upgrade, parents_moved = upgraded(text)
        wanted = canonical_text(parse(upgrade, shown))
        last = committed_text(home, NODES_FILE)
        own = None if last is None else canonical_text(parse(upgraded(last)[0], f"{shown} (last commit)"))
        differing, moved = rewritten(text, wanted)
        whose = "1 project's" if parents_moved == 1 else f"{parents_moved} projects'"
        lifted = f"; {whose} parents moved to parent" if parents_moved else ""
        moved += lifted
        if own is not None and own != last:
            made = commit_file(home, NODES_FILE, own, wanted,
                               chore(home, f"formatted, {NODES_FILE} in its canonical form{lifted}"))
            said = f"; committed in the data home as {made}"
        elif differing is None:
            print(f"{shown}: nothing to change")
            return 0
        else:
            path.write_text(wanted)
            said = ("" if last is None else
                    "; the lines it rewrote are an uncommitted change in the data home, so nothing is committed")
    print(f"{shown}: wrote its canonical form ({len(differing or [])} lines rewritten{moved}){said}")
    return 0


def rewritten(text: str, wanted: str) -> tuple[list[str] | None, str]:
    """The lines of `wanted`, a canonical nodes.jsonl, that `text` lacks, None when the two are the same, and
    the words that say a change moved lines alone."""
    if text == wanted:
        return None, ""
    have = text.splitlines()
    differing = [line for line in wanted.splitlines() if line not in have]
    return differing, "" if differing else "; its lines are out of order or spaced"


def check_id(kind: str, ident: str) -> None:
    problem = id_problem(ident)
    if problem:
        raise InputError(f"{kind} {problem}")


def add_node(args: argparse.Namespace) -> str:
    """`cranepm add`: add one node to the data home's nodes.jsonl, commit it, and return its fresh id, alone on
    stdout, so a script can take it; the commit is said on stderr (cranepm/cli/edit.py)."""
    home = data_home(args.data_home)
    with locked(home):
        records, ident = with_added(read_records(home), args.kind, args.fields, baselines.ids(home))
        added = next(r for r in records if r["id"] == ident)
        made = write_committed(home, records, None, added, edit_subject(None, added) + noted(args.note))
    if made is not None:
        print(f"added {named(added)}; committed in the data home as {made}", file=sys.stderr)
    return ident


def edit_node(args: argparse.Namespace) -> str:
    """`cranepm edit`: change one node in place, its id kept, commit the change, and say what changed
    (cranepm/cli/edit.py)."""
    home = data_home(args.data_home)
    check_id("node", args.id)
    with locked(home):
        records, raw, changed = with_edited(read_records(home), args.id, args.fields, short(home / NODES_FILE))
        fields = changed_fields(raw, changed)
        if not fields:
            return f"edited {named(changed)}: nothing changed"
        made = write_committed(home, records, raw, changed,
                               edit_subject(raw, changed) + f"\n\nChanged: {', '.join(fields)}." + noted(args.note))
    return f"edited {named(changed)}: {', '.join(fields)}" + ("" if made is None else
                                                               f"; committed in the data home as {made}")


def noted(note: str | None) -> str:
    """A commit message's note, as the paragraph after its subject; nothing when there is none."""
    return "" if not note else f"\n\n{note}"


def write_committed(home: Path, records: list[dict[str, Any]], before: dict[str, Any] | None,
                    after: dict[str, Any], message: str) -> str | None:
    """Write `records` as nodes.jsonl once they are checked (`checked_nodes`), and, when the data home
    loads, once the network's checks pass without a solve (no dependency cycle, every owner
    available), and commit the one node they change, `before` to `after`, alone, with `message`
    (`commit_node`); any error keeps the file and the data home as they were. The file is written in
    its canonical form. The commit's short hash, or None when the data home is not a git repository;
    other changes left uncommitted there are named in a warning."""
    text, state = checked_nodes(home, records)
    if state is not None:
        checked(state)
    made = commit_node(home, text, before, after, message)
    left = uncommitted(home) if made is not None else []
    if left:
        print(f"{TECHNICAL_NAME}: warning: the data home {short(home)} holds other uncommitted changes, left as they were: "
              f"{', '.join(left)}", file=sys.stderr)
    return made


def register(args: argparse.Namespace, repository: SqliteRepository) -> int:
    """Add a category or task type: to the store when --db is given, otherwise to the data home's user.toml."""
    noun = "category" if args.registry == "category" else "task type"
    value: Category | TaskType = (Category(args.name, args.one_at_a_time, args.weekly_target)
                                  if args.registry == "category" else TaskType(args.name))
    if args.db is not None or (args.data_home is None and read_settings().data_home is None):
        added = (repository.register_category(value) if isinstance(value, Category)
                 else repository.register_task_type(value))
        print(f"registered {noun} {args.name}" if added else f"{noun} {args.name} is already registered")
        return 0
    home = data_home(args.data_home)
    with locked(home):
        return register_in(home, value, noun)


def register_in(home: Path, value: Category | TaskType, noun: str) -> int:
    """`cranepm register` in the data home, once its lock is held: append the registry entry to user.toml and
    commit that entry alone (`commit_file`), the last commit's user.toml with the entry appended."""
    user = home / "user.toml"  # the registries alone: a data home still without its root registers what mends it
    known = state_from_files({user.name: user.read_text()}, home) if user.exists() else State((), (), ())
    if isinstance(value, Category):
        same_category = next((c for c in known.categories if c.name == value.name), None)
        if same_category is not None and same_category != value:
            raise InputError(f"category {value.name} is already registered with other settings")
        found = same_category is not None
        block = (f'[[categories]]\nname = "{value.name}"\n'
                 + ("one_at_a_time = true\n" if value.one_at_a_time else "")
                 + ("" if value.weekly_target_hours is None else f"weekly_target_hours = {value.weekly_target_hours}\n"))
    else:
        found = any(k.name == value.name for k in known.task_types)
        block = f'[[task_types]]\nname = "{value.name}"\n'
    if found:
        print(f"{noun} {value.name} is already registered")
        return 0
    last = committed_text(home, user.name)
    made = commit_file(home, user.name, appended(last or "", block),
                       appended(user.read_text() if user.exists() else "", block),
                       chore(home, f"registered, {noun} {value.name}"))
    print(f"registered {noun} {value.name} in {short(user)}"
          + ("" if made is None else f"; committed in the data home as {made}")
          + f"; run `{TECHNICAL_NAME} load` to refresh the store")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
