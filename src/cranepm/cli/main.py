"""The cranepm command: set this machine up (init) and, from an agent's answers, make a data home with its root
(init) or a project's GOVERNANCE.md (governance), load inputs, register categories and task types, add or edit a node, draw an id,
write nodes.jsonl in its canonical form, install the data home's commit hook and check its staged
nodes.jsonl, export the data file and open the dashboard on it, report the schedule's health, try changes on a copy (what-if),
report the done tasks' ratios of actual to estimated hours and a new task's suggested estimate (estimate),
set a task's status or record a commit's effect on its task, brief or find a node, write a project's public
roadmap of its groups (roadmap), diff two
revisions of the inputs, onboard a repository to the commit convention, check a commit message
against it, assemble a worker's report on a task from git (report) and record on HEAD that a check passed
(record-check), list the choices awaiting the maintainer's review in a project's work (reviews), say whether
the plan shows a task a worker found in scope (check-found), claim a place's project for a run of its workers, so one
run works it at a time, and stop or halt that run, holding its tasks for the maintainer where its work went wrong
or a launch was refused, and count its workers still running (run), land a worker's branch on its place's main branch (merge), and refuse a worker session's call that reaches beyond this machine, that git cannot
restore or that lands a branch or moves main (check-action). The commands on the export's path, load, export and
example, live in cranepm/cli/exporting.py, which `main` hands them to; this module holds every other command.

The inputs' one home is the data home, set in the user's settings or given with --data-home; the
SQLite store is a cache rebuilt from it, and from each project's GOVERNANCE.md, by `cranepm load`,
and by `cranepm brief`, `cranepm roadmap` and `cranepm dashboard` when a file load read has changed since
(`inputs_newer_than`). Categories and task types are registries: `register` is the only way to add
a value, and creating a task or project never registers anything.

The CLI is where the outside world enters: it reads the clock when no data date is given, builds
time zones from their names, and passes both into the engine as data. A dependency cycle stops the
export with an error naming its tasks; it never reaches the file.

A command imports the modules it alone uses where it runs, and this module loads at its start only what parsing the
command line needs and what most commands share: hooks start CranePM at every commit (check-commit and status
--commit) and before every tool call they check (check-action and shell-prefix), so each command starts in the time
of what it uses (tests/cli/test_command_imports.py).
"""

import argparse
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import TYPE_CHECKING, Any

from cranepm import TECHNICAL_NAME
from cranepm.cli import exporting
from cranepm.cli.brief import ARCHIVED_FLAG
from cranepm.cli.datahome import DATA_KEY, data_home, default_db, locked, read_settings
from cranepm.cli.drafts import said as drafts_said
from cranepm.cli.inputs import InputError, id_problem, short
from cranepm.cli.interview import ANSWERS_FORM, answers_source
from cranepm.cli.merge import COMMAND as MERGE, WAIT as MERGE_WAIT
from cranepm.cli.nodes import NODES_FILE, named, read_records
from cranepm.cli.scheduling import now_on_the_grid, parse_instant, scheduled

if TYPE_CHECKING:
    from cranepm.cli import status
    from cranepm.domain.model import Category, State, Status, TaskType
    from cranepm.store.sqlite import SqliteRepository

SLOT = timedelta(minutes=15)
__all__ = ["main", "now_on_the_grid", "scheduled"]


class VersionAction(argparse.Action):
    """`--version`: print `cranepm <version>` and exit 0. The version is the installed package's metadata, its one
    home, which a release stamps (copy.bara.sky's VERSION_FILE) and an editable install holds as the source names
    it; read only when asked, so a parser built where the package is not installed still builds."""

    def __init__(self, option_strings: list[str], dest: str = argparse.SUPPRESS, **kwargs: Any) -> None:
        super().__init__(option_strings, dest, nargs=0, default=argparse.SUPPRESS, **kwargs)

    def __call__(self, parser: argparse.ArgumentParser, namespace: argparse.Namespace, values: Any,
                 option_string: str | None = None) -> None:
        from importlib.metadata import PackageNotFoundError, version as installed_version
        try:
            print(f"{TECHNICAL_NAME} {installed_version(TECHNICAL_NAME)}")
        except PackageNotFoundError:
            parser.exit(1, f"{TECHNICAL_NAME}: not installed, so it has no version\n")
        parser.exit(0)


class RenamedSwitch(argparse.Action):
    """A switch's released name, kept working after its rename to `replacement`: it sets what the new name sets
    and says on stderr which name replaces it. Its help is hidden, so the help names only the new name."""

    def __init__(self, option_strings: list[str], dest: str, replacement: str, **kwargs: Any) -> None:
        super().__init__(option_strings, dest, nargs=0, default=False, help=argparse.SUPPRESS, **kwargs)
        self.replacement = replacement

    def __call__(self, parser: argparse.ArgumentParser, namespace: argparse.Namespace, values: Any,
                 option_string: str | None = None) -> None:
        print(f"{TECHNICAL_NAME}: warning: {option_string} is deprecated; use {self.replacement}", file=sys.stderr)
        setattr(namespace, self.dest, True)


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
                                "that stays is kept and none retired is reused for another statement; settled, it is "
                                "committed alone in the folder's repository, with the trace of each statement new, "
                                'changed or retired. The answers\' serves, {"<task id>": ["<objective>", ...]}, gives '
                                "each open task serving an objective the file will not hold the objectives it serves, "
                                "re-pointed in the data home with it; answers holding serves alone, or no answers, "
                                "leave the file as it stands and ask the same of the open tasks it no longer serves")
    governing.add_argument("--note-file", type=Path, default=None, help="with --revise: a file holding the body of the "
                                                                       "revision's commit, its decision record")
    exporting.load_parser(commands, home_help, db_help)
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
                                                     "nodes.jsonl and user.toml at every commit")
    hook.add_argument("--data-home", type=Path, default=None, help=home_help)
    nodes_check = commands.add_parser("check-nodes", help="check the staged nodes.jsonl against the node schema, the tree "
                                                          "and its canonical form, and that the staged user.toml loads "
                                                          "with it (run by the data home's pre-commit hook)")
    nodes_check.add_argument("--data-home", type=Path, default=None, help=home_help)
    exporting.export_parser(commands, db_help)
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
                       help="brief the project whose marker is in this folder or the nearest one above it: "
                            "what it serves and its work in progress, ready and waiting on you, within what a "
                            "session-start hook passes on; outside any marker, print nothing")
    which.add_argument("--as-task", action="store_true", help="read the id as a task's or a group's")
    which.add_argument("--as-project", action="store_true", help="read the id as a project's")
    which.add_argument("--task", action=RenamedSwitch, dest="as_task", replacement="--as-task")
    which.add_argument("--project", action=RenamedSwitch, dest="as_project", replacement="--as-project")
    brief.add_argument("--all", action="store_true", dest="all_tasks",
                       help="in a project brief, list every task, done and cancelled ones included")
    brief.add_argument(ARCHIVED_FLAG, action="store_true", help=archived_help)
    brief.add_argument("--data-date", type=parse_instant, default=None,
                       help="'now' for the schedule, in UTC (default: the clock, rounded down to 15 minutes)")
    brief.add_argument("--db", type=Path, default=None, help=db_help)
    mapping = commands.add_parser("roadmap", help="a project's public roadmap: its groups, each with its status and "
                                                  "its purpose, as a Markdown table, printed or written into a page "
                                                  "between its generated-roadmap markers; refused, naming each cause, "
                                                  "when it would publish an id, a home-folder path or a place")
    mapping.add_argument("id", help="the project's id")
    mapping.add_argument("--page", type=Path, default=None,
                         help="the Markdown page whose lines <!-- BEGIN GENERATED ROADMAP --> and "
                              "<!-- END GENERATED ROADMAP --> the table goes between")
    mapping.add_argument("--data-date", type=parse_instant, default=None,
                         help="'now' for the statuses and the order, in UTC (default: the clock, rounded down to 15 "
                              "minutes)")
    mapping.add_argument("--db", type=Path, default=None, help=db_help)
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
    estimating = commands.add_parser("estimate", help="the ratio of actual to estimated hours of the done tasks, by "
                                                      "task type and resource, and a new task's suggested estimate; "
                                                      "nothing is stored. Beta: it suggests and never changes the "
                                                      "plan's dates, and its ratios are under test")
    estimating.add_argument("words", nargs="*", metavar="FIELD=VALUE",
                            help="a new task's type=<type> owner=<resource> hours=<hours>, as `cranepm add` takes them")
    estimating.add_argument("--credibility-tasks", type=float, default=None, metavar="K",
                            help="the effective count of tasks at which a class's own ratio and its parent's weigh "
                                 "alike (default: the estimator's)")
    estimating.add_argument("--data-date", type=parse_instant, default=None,
                            help="the instant the ratios are taken as of, in UTC (default: the clock, rounded down to "
                                 "15 minutes)")
    estimating.add_argument("--data-home", type=Path, default=None, help=home_help)
    setting = commands.add_parser("status", help="set a task's status, actual dates and remaining work, and commit "
                                                 "the change in the data home with an optional note; with unchanged, "
                                                 "commit the note alone, a decision's record about the task; or, with "
                                                 "--commit, record a commit's effect on its task")
    setting.add_argument("id", nargs="?", default=None, help="the task's id")
    setting.add_argument("words", nargs="*", metavar="STATUS|remaining=H|serves=O",
                         help="not_started, in_progress, done or cancelled, and/or remaining=<hours>; with a status "
                              "that opens the task, serves=<objective>,... gives the objectives it serves, which a "
                              "done or cancelled task reopened needs when its own are gone; or unchanged alone, with a "
                              "--note holding a decision's record")
    setting.add_argument("--at", type=parse_instant, default=None,
                         help="when the status changed, in UTC (default: the clock)")
    setting.add_argument("--note", default=None, help="a note for the data home's commit message")
    setting.add_argument("--commit", default=None, metavar="REV",
                         help="record this commit's effect on the task it names, by the commit convention "
                              "(run by the post-commit hook); a range <from>..<to>, or a merge commit, records "
                              "the closes on the main branch of the commits the merge brought (run by the "
                              "post-merge hook)")
    setting.add_argument("--history", action="store_true",
                         help="record the effect of every commit of the repository's local branches on the task it "
                              "names, as each would have made it, where the data home holds no later word on the "
                              "task; a run again changes nothing")
    setting.add_argument("--repo", type=Path, default=None,
                         help="the repository of --commit or --history (default: this folder)")
    setting.add_argument("--data-home", type=Path, default=None, help=home_help)
    exporting.example_parser(commands)
    reporting = commands.add_parser("report", help="a worker's report on a task from git, in the repository its work is "
                                                   "committed in: the branch, the commits naming the task, their "
                                                   "choices taken for review, the other commits and the checks' recorded "
                                                   "result")
    reporting.add_argument("id", help="the task's id")
    reporting.add_argument("--base", default=None,
                           help="the revision the branch's commits are counted from (default: the main branch, or the "
                                "upstream of HEAD's branch when HEAD is on it)")
    reviewing = commands.add_parser("reviews", help="every choice taken for the maintainer's review in a project's "
                                                    "work that no Accepts or Revises answers yet, one row for each "
                                                    "task, its choices beneath it, read from the "
                                                    "main branch of each place's repository and of the data home, "
                                                    "from each one's cutover on")
    reviewing.add_argument("id", nargs="?", default=None,
                           help="the project's id (default: the project of the place this folder is in)")
    reviewing.add_argument("--data-home", type=Path, default=None, help=home_help)
    recording = commands.add_parser("record-check", help="record on HEAD, as a git note, that a check passed now, for "
                                                         "`cranepm report` to give (run by a check once it has passed)")
    recording.add_argument("name", help="the check, as the report names it: `make full`, for one")
    vetting = commands.add_parser("check-found", help="whether the plan shows a task a worker found in scope, so the "
                                                      "lead may start it without the maintainer: under the parent of "
                                                      "the task that found it, or of an earlier task it waits on, "
                                                      "serving only that task's objectives at the run's start, owned "
                                                      "by the agents, and within found_task_max_hours; exits 1 when "
                                                      "it is held")
    vetting.add_argument("id", help="the found task's id")
    vetting.add_argument("--by", required=True, help="the id of the task whose worker found it")
    vetting.add_argument("--since", required=True, help="the data home's revision at the run's start")
    vetting.add_argument("--data-home", type=Path, default=None, help=home_help)
    running = commands.add_parser("run", help="claim this place's project for a run of its workers, a lead's or "
                                              "this session's, so one run is live on a project at a time and every "
                                              "worker starts in one, release it when the run ends, or list the live "
                                              "runs; a claim is a file in CranePM's local state on this machine")
    run_actions = running.add_subparsers(dest="action", required=True)
    claiming = run_actions.add_parser("start", help="claim the project of the place this folder is in for this "
                                                    "session's run and print the run's start, the data home's "
                                                    "revision; exits 1, naming the session, while another live "
                                                    "run holds it, and clears a claim whose process has exited")
    claiming.add_argument("--data-home", type=Path, default=None, help=home_help)
    run_actions.add_parser("end", help="release this session's claim on the project of the place this folder is in")
    run_actions.add_parser("stop", help="stop the run of the project of the place this folder is in, from any session: "
                                        "no worker starts, and each running one commits what it has and reports; it "
                                        "waits out the grace, then names the workers to stop that still run")
    halting = run_actions.add_parser("halt", help="halt the run of the project of the place this folder is in, from "
                                                  "any session, for work going wrong: every worker's call is refused "
                                                  "at once, its edits left uncommitted, and each task the run started "
                                                  "waits on one decision task of the maintainer's")
    halting.add_argument("--data-home", type=Path, default=None, help=home_help)
    refusing = run_actions.add_parser("record-refusal", help="hold the task whose worker's launch Claude Code's "
                                                             "permission classifier refused, from the PermissionDenied "
                                                             "hook's input on stdin: it waits on a decision task of the "
                                                             "maintainer's naming the refusal; for a worker's refused "
                                                             "shell command, take away the guard's mark for it (run by "
                                                             "the plugin's PermissionDenied hook)")
    refusing.add_argument("--data-home", type=Path, default=None, help=home_help)
    run_actions.add_parser("record-worker-end", help="read the SubagentStop hook's input on stdin and record "
                                                     "nothing: a worker comes off its run's count when it hands in its "
                                                     "report, which the guard reads (run by the SubagentStop hook "
                                                     "of a copy of the plugin installed before that)")
    listing_runs = run_actions.add_parser("list", help="each live run, one line each, clearing each claim whose "
                                                       "process has exited")
    listing_runs.add_argument("folder", type=Path, nargs="?", default=None,
                              help="only the runs whose project has a place in the git repository holding this folder")
    landing = commands.add_parser(MERGE, help="land workers' branches on the place's main branch: one branch is "
                                              "rebased on main in its worktree, checked by the command the place's "
                                              "marker names, and on a pass merged with a commit naming its task and "
                                              "carrying Task-Status: done, then its worktree and branch removed, a "
                                              "failure merging nothing and naming the failing check or the conflict; "
                                              "several land in batches of branches that hold no conflicting pair, "
                                              "each batch checked once, a failing batch split to find the branch "
                                              "that broke it")
    landing.add_argument("branches", nargs="+", metavar="branch",
                         help="a branch to land, checked out in a worktree of this place's repository; several land "
                              "in the order given, in batches")
    landing.add_argument("--task", default=None,
                         help="the task the merge closes, when the branch's commits name none or several; with one "
                              "branch alone")
    landing.add_argument("--wait", type=float, default=MERGE_WAIT, metavar="SECONDS",
                         help="how long to wait while another merge of the repository lands, naming it, before "
                              f"giving up with nothing merged (default: {MERGE_WAIT:g})")
    landing.add_argument("--data-home", type=Path, default=None, help=home_help)
    commands.add_parser("check-action", help="refuse a worker session's action that reaches beyond this machine, that git "
                                             "cannot restore or that lands a branch or moves main: read a PreToolUse hook's input on stdin and print the "
                                             "decision that denies it (run by the plugin's PreToolUse hook)")
    prefix = commands.add_parser("shell-prefix", help="run a command line Claude Code built, as its shell prefix: a "
                                                      "worker's command the guard marked runs with its writes held to "
                                                      "its worktree, any other as given (run by the plugin's "
                                                      "hooks/shell-prefix.sh)")
    prefix.add_argument("line", help="the command line, as Claude Code passes it to its shell prefix")
    check = commands.add_parser("check-commit", help="check a commit message against the convention and its decision "
                                                     "record against the place's principles, its cutover and the "
                                                     "commits of the current folder's repository (run by the "
                                                     "commit-msg hook)")
    check.add_argument("message", type=Path, help="the file holding the commit message")
    check.add_argument("--data-home", type=Path, default=None, help=home_help)
    return parser


def main(argv: list[str] | None = None) -> int:
    """Run one command and return its exit status: 0 done, 1 an input or scheduling error, 2 a usage error."""
    args = build_parser().parse_args(sys.argv[1:] if argv is None else argv)
    if args.command == "check-action":  # before the store and the settings: it runs before every tool call a hook checks
        from cranepm.cli.guard import decision
        print(decision(sys.stdin.read()), end="")
        return 0
    if args.command == "shell-prefix":  # before the store and the settings: it runs before every shell command it holds
        from cranepm.cli.hold import shell_prefix
        shell_prefix(args.line)
    if args.command == "run":  # before the store: a run's claim reads none of it
        return run_command(args)
    if args.command == MERGE:  # before the store: a merge reads the data home's nodes alone
        return merge_command(args)
    if args.command == "reviews":  # before the store: it reads the data home's nodes and git alone
        return reviews_command(args)
    if args.command == "brief" and (args.id is None) != args.here:
        print(f"{TECHNICAL_NAME} brief: error: give a task's or a project's id, or --here", file=sys.stderr)
        return 2
    if args.command == "brief" and args.here and args.all_tasks:
        print(f"{TECHNICAL_NAME} brief: error: --all lists a project brief's every task; give the project's id",
              file=sys.stderr)
        return 2
    try:
        if args.command in ("init", "governance"):
            from cranepm.cli.drafts import done_with, read_note
            from cranepm.cli.init import governance as governance_command, init as init_command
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
        if args.command == "fmt":
            return fmt(data_home(args.data_home), args.check)
        if args.command == "install-hook":
            from cranepm.cli.hook import install_hook
            print(install_hook(data_home(args.data_home)))
            return 0
        if args.command == "check-nodes":
            from cranepm.cli.hook import staged_problems
            problems = staged_problems(data_home(args.data_home))
            for problem in problems:
                print(f"{TECHNICAL_NAME}: commit refused: {problem}", file=sys.stderr)
            return 1 if problems else 0
        if args.command == "add":
            print(add_node(args))
            return 0
        if args.command == "edit":
            print(edit_node(args))
            return 0
        if args.command == "new-id" and not args.db:
            from cranepm.cli import baselines
            from cranepm.cli.datahome import new_id, read_data_home
            home = data_home(args.data_home)
            print(new_id(node_ids(read_data_home(home)) | baselines.ids(home)))
            return 0
        if args.command == "diff":
            from cranepm.cli.datahome import read_data_home_at
            from cranepm.cli.diff import compare
            home = data_home(args.data_home)
            when = args.data_date or now_on_the_grid()
            before, after = read_data_home_at(home, args.before), read_data_home_at(home, args.after)
            print(compare(before, scheduled(before, when), after, scheduled(after, when)), end="")
            return 0
        if args.command == "what-if":
            return what_if_command(args)
        if args.command == "estimate":
            return estimate_command(args)
        if args.command == "status":
            return status_command(args)
        if args.command == "onboard":
            return onboard(args)
        if args.command == "report":
            from cranepm.cli.report import report
            print(report(Path.cwd(), args.id, args.base), end="")
            return 0
        if args.command == "record-check":
            from cranepm.cli.report import record
            print(record(Path.cwd(), args.name))
            return 0
        if args.command == "check-found":
            from cranepm.cli.found import check_found
            text, held = check_found(data_home(args.data_home), args.id, args.by, args.since)
            print(text, end="")
            return 1 if held else 0
        if args.command == "check-commit":
            return check_commit(args.message, data_home(args.data_home))
        if args.command in exporting.COMMANDS:
            return exporting.run(args)
        return stored_command(args)
    except Exception as error:
        from cranepm.engine.errors import CycleError
        if isinstance(error, CycleError):
            print(f"{TECHNICAL_NAME}: error: {error}", file=sys.stderr)
            return 1
        if not isinstance(error, reported_errors()):
            raise
        for line in str(error).splitlines():
            print(f"{TECHNICAL_NAME}: error: {line}", file=sys.stderr)
        return 1


def reported_errors() -> tuple[type[Exception], ...]:
    """The errors a command reports as `cranepm: error:` lines, exiting 1, rather than with a traceback. Their
    modules are imported once an error is raised, so a command starts without them."""
    from zoneinfo import ZoneInfoNotFoundError
    from cranepm.cli.brief import BriefError
    from cranepm.cli.roadmap import RoadmapError
    from cranepm.cli.onboard import OnboardError
    from cranepm.domain.model import DomainError
    from cranepm.engine.errors import SchedulingInputError, SolverError
    from cranepm.engine.slots import NoAvailabilityError
    from cranepm.store.sqlite import StoreError
    return (BriefError, RoadmapError, OnboardError, InputError, DomainError, SchedulingInputError, SolverError,
            NoAvailabilityError, StoreError, ZoneInfoNotFoundError, OSError)


def check_commit(message: Path, home: Path) -> int:
    """`cranepm check-commit` (run by the commit-msg hook): refuse a commit message that breaks the convention,
    naming each reason, and say each note on its decision record (cranepm/cli/commits.py, cranepm/cli/decisions.py)."""
    from cranepm.cli.commits import check_message, commit_in, message_lines
    from cranepm.cli.decisions import body_of, check_record, place_context
    from cranepm.cli.nodes import ids_by_kind
    ids = ids_by_kind(home)
    known = commit_in(Path.cwd())
    context = place_context(Path.cwd(), read_settings().workspace, known)
    reasons = check_message(message.read_text(), ids["task"], ids["project"], known, context)
    for reason in reasons:
        print(f"{TECHNICAL_NAME}: commit rejected: {reason}", file=sys.stderr)
    if not reasons:
        for line in check_record(body_of(message_lines(message.read_text())), context)[1]:
            print(f"{TECHNICAL_NAME}: note: {line}", file=sys.stderr)
    return 1 if reasons else 0


def stored_command(args: argparse.Namespace) -> int:
    """The commands that read the store, a cache of the data home (cranepm/store/sqlite.py), but for load and
    export (cranepm/cli/exporting.py): register, new-id --db, baseline, dashboard, health, roadmap, find and brief."""
    from zoneinfo import ZoneInfo
    from cranepm.store.sqlite import SqliteRepository
    repository = SqliteRepository(getattr(args, "db", None) or default_db())
    if args.command == "register":
        return register(args, repository)
    if args.command == "new-id":
        from cranepm.cli.datahome import new_id
        print(new_id(node_ids(repository.load_state()) | {b.id for b in repository.load_baselines()}))
        return 0
    if args.command == "baseline" and args.action == "list":
        from cranepm.cli import baselines
        print(baselines.listing(repository.load_baselines()), end="")
        return 0
    if args.command == "dashboard":
        return dashboard_command(args, repository)
    if args.command == "brief" and args.here:
        return brief_here(args, repository)
    if args.command in ("brief", "roadmap"):
        refresh(args, repository)
    state = repository.load_state()
    if args.command == "baseline":
        return baseline(args, state, repository)
    if args.command == "health":
        from cranepm.cli import baselines
        from cranepm.cli.health import render as render_health
        from cranepm.cli.scheduling import day_schedule
        from cranepm.engine.health import health
        saved = repository.load_baselines()
        chosen = (baselines.chosen(saved, args.baseline, f"the store at {short(repository.path)}")
                  if saved or args.baseline else None)
        zone = ZoneInfo(read_settings().display_zone)
        found = health(state, day_schedule(state, args.data_date, repository.path, zone), chosen)
        print(render_health(state, found, chosen, zone, args.archived), end="")
        return 0
    if args.command == "roadmap":
        return roadmap_command(args, state, repository)
    if args.command == "find":
        from cranepm.cli.find import find
        from cranepm.cli.scheduling import day_schedule
        schedule = day_schedule(state, args.data_date, repository.path, ZoneInfo(read_settings().display_zone))
        print(find(state, schedule, args.words), end="")
        return 0
    # brief, the one command left
    from cranepm.cli.brief import project_brief, resolve, task_brief
    from cranepm.cli.datahome import checked_data_home
    from cranepm.cli.scheduling import brief_schedule
    kind = resolve(state, args.id, as_task=args.as_task, as_project=args.as_project,
                   store=f"the store at {short(repository.path)}")
    zone = ZoneInfo(read_settings().display_zone)
    schedule, provisional = brief_schedule(state, args.data_date, repository.path, zone)
    print_provisional(provisional)
    settings = read_settings()
    home = None if args.db is not None or settings.data_home is None else checked_data_home(settings.data_home)[0]
    found_in_git = ([] if kind != "task" or home is None else
              task_record(state, args.id, schedule.tasks[args.id].status, home, settings.workspace))
    text = (project_brief(state, schedule, args.id, zone, args.all_tasks, args.archived) if kind == "project"
            else task_brief(state, schedule, args.id, zone, args.archived, settings.workspace, found_in_git))
    print(text, end="")
    return 0


def roadmap_command(args: argparse.Namespace, state: "State", repository: "SqliteRepository") -> int:
    """`cranepm roadmap` (cranepm/cli/roadmap.py): the project's roadmap, from the day's schedule as `find` reads it,
    printed, or written into the page `--page` names and a line saying so."""
    from zoneinfo import ZoneInfo
    from cranepm.cli.roadmap import into_page, private_names, roadmap
    from cranepm.cli.scheduling import day_schedule
    settings = read_settings()
    schedule = day_schedule(state, args.data_date, repository.path, ZoneInfo(settings.display_zone))
    ids = node_ids(state) | {b.id for b in repository.load_baselines()}
    table = roadmap(state, schedule, args.id, ids, private_names(state, settings.workspace))
    if args.page is None:
        print(table, end="")
        return 0
    args.page.write_text(into_page(args.page, table))
    print(f"wrote the roadmap of {table.count(chr(10)) - 2} groups into {short(args.page)}")
    return 0


def dashboard_command(args: argparse.Namespace, repository: "SqliteRepository") -> int:
    """`cranepm dashboard`: read the plan, schedule it, write the data file and serve the dashboard on it,
    saying before each step that can take time what it is doing, so the command never looks hung; a step
    that fails is named before its error, and Ctrl-C at any step says the command stopped."""
    from cranepm.cli.exporting import counted, write_data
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
    """`cranepm status`: set a task's status, or record the effect of a commit, of the commits a merge
    brought, or of a repository's whole history, on their tasks, and commit each change alone in the data home
    (cranepm/cli/status.py), under the writers' lock (`locked`), held once for them all. The hooks' run
    (`--commit`) that waits out the lock fails open: the commits stand, and a warning says how to record the
    effect of each. A commit that is CranePM's own record of a project changes no task, so the hooks' run on it
    takes no lock: the writer that makes it, such as a governance revision (cranepm/cli/revise.py), may hold the
    lock while its commit's hook runs."""
    from cranepm.cli import status
    from cranepm.cli.datahome import DataHomeLocked, DataHomeUnwritable
    from cranepm.cli.onboard import is_data_home
    home = data_home(args.data_home)
    if args.commit is None and not args.history:
        with locked(home):
            set_status(args, home, None)
            return 0
    if args.commit is not None and args.history:
        raise InputError("give --commit <rev> or --history, not both")
    if args.id is not None:
        raise InputError("--commit and --history read the task each commit names; give no task's id with them")
    repo = args.repo or Path.cwd()
    if is_data_home(repo, home):
        print(f"{short(repo)} is the data home, whose commits are {TECHNICAL_NAME}'s own records, each naming the task it "
              f"records; a commit there counts as work on no task, so "
              + ("its history changes nothing" if args.history else f"{args.commit} changes nothing"))
        return 0
    if args.history:
        reads = status.history(repo)
        with locked(home):
            return record_history(args, home, repo, reads)
    from cranepm.cli.nodes import unchecked_records
    projects = {r.get("id") for r in unchecked_records(home) if r.get("kind") == "project"}
    reads = [read for read in status.read_commits(repo, args.commit) if read.task not in projects]
    if not reads:  # none, or CranePM's own records of a project, which change no task and so take no lock
        return 0
    try:
        with locked(home):
            for read in reads:
                set_status(args, home, read)
            return 0
    except (DataHomeLocked, DataHomeUnwritable) as error:
        for read in reads:
            print(f"{TECHNICAL_NAME}: warning: {error}. The commit stands; record its effect on {read.task} with "
                  f"`{TECHNICAL_NAME} status --commit {read.sha} --repo {short(repo)}`", file=sys.stderr)
        return 0


def record_history(args: argparse.Namespace, home: Path, repo: Path, reads: "list[status.CommitRead]") -> int:
    """`cranepm status --history`, once the data home's lock is held: record each commit's effect on its task
    (`set_status`), and say what was read and what changed: the commits naming a task, the tasks they name,
    the changes recorded, and the commits naming no task. A commit whose effect the nodes as they stand
    already answer (`status.change_from`) is passed over without reading them again, so a run again on a
    long history answers at once; CranePM's own records of a project count as work on no task."""
    from cranepm.cli import status
    records = read_records(home)
    projects = {r["id"] for r in records if r["kind"] == "project"}
    tasks = {r["id"]: r for r in records if r["kind"] == "task"}
    counted, changes, unknown = 0, 0, 0
    for read in reads:
        raw = tasks.get(read.task)
        if raw is None:
            unknown += read.task not in projects
            continue
        counted += 1
        if status.change_from(read, raw)[0] is not None and set_status(args, home, read):
            changes += 1
            tasks = {r["id"]: r for r in read_records(home) if r["kind"] == "task"}
    named_tasks = len({read.task for read in reads if read.task in tasks})
    name = reads[0].repo if reads else short(repo)
    print(f"{name}: {counted} {'commit names' if counted == 1 else 'commits name'} {named_tasks} "
          f"{'task' if named_tasks == 1 else 'tasks'}; {changes} {'change' if changes == 1 else 'changes'} recorded"
          + ("" if not unknown else f"; {unknown} {'commit names' if unknown == 1 else 'commits name'} no task in "
             f"{short(home / NODES_FILE)}"))
    return 0


def set_status(args: argparse.Namespace, home: Path, read: "status.CommitRead | None") -> bool:
    """`cranepm status` on the data home's nodes as they are once its lock is held: `read`, the commit whose
    effect is recorded, or None for the status the arguments give; whether a change was recorded. A commit
    read belatedly (cranepm/cli/status.py `CommitRead`) changes its task only where the data home holds no
    later word on it (`later_word`), and says nothing its making said: no warning of a task it names that is
    no task, or of a task already closed."""
    from cranepm.cli import status
    from cranepm.cli.commits import UNCHANGED
    from cranepm.cli.datahome import commit_note
    from cranepm.cli.nodes import unchecked_records
    if read is not None:
        # Its effect is decided from its task's line read as JSON only, since most commits change nothing, and the
        # nodes are read checked once it changes the task; a line holding no status read checked names what breaks it.
        records = unchecked_records(home)
        raw = next((r for r in records if r.get("id") == read.task and r.get("kind") == "task"), None)
        if raw is not None and raw.get("status") not in status.SAID:
            records = read_records(home)
        if raw is None and any(r.get("id") == read.task and r.get("kind") == "project" for r in records):
            return False  # CranePM's own record of a project in its place (cranepm/cli/commits.py): work on no task
        if raw is None:
            if not read.belated:
                print(f"{TECHNICAL_NAME}: warning: {read.source} names {read.task}, which is no task in "
                      f"{short(home / NODES_FILE)}", file=sys.stderr)
            return False
        change, warning = status.change_from(read, raw)
        held = status.held_close(read)
        if held is not None and (change is not None or not read.belated):
            print(held)
        if warning is not None:
            print(f"{TECHNICAL_NAME}: warning: {warning}", file=sys.stderr)
        if change is None or (read.belated and status.later_word(home, read, change)):
            return False
        records = read_records(home)
        raw = next(r for r in records if r["id"] == read.task and r["kind"] == "task")
        note: str | None = f"{read.repo} commit {read.sha}: {read.subject}"
    else:
        records = read_records(home)
        if args.id is None or (args.repo is not None):
            raise InputError("give a task's id and its status or remaining=<hours>, or --commit <rev> [--repo <folder>]")
        check_id("task", args.id)
        checked_note(args.note, home)
        raw = status.task_record(records, args.id)
        if UNCHANGED in args.words:
            message = status.recorded(raw, args.words, args.at, args.note) + noted(args.note)
            print(f"{message.splitlines()[0]}; committed in the data home as {commit_note(home, message)}")
            return True
        change = status.change_of(args.words, args.at or datetime.now(timezone.utc).replace(microsecond=0))
        note = args.note
    changed = status.applied(raw, change)
    if read is None:
        from cranepm.cli.serving import reopen_problem
        asked = reopen_problem(home, records, raw, changed)
        if asked is not None:
            raise InputError(asked)
    unused = status.unused_at(changed, change.at) if read is None and args.at is not None else None
    if unused is not None:
        print(f"{TECHNICAL_NAME}: warning: {unused}", file=sys.stderr)
    if changed == raw:
        print(f"{named(raw)} is already {status.SAID[raw['status']]}; nothing changed")
        return False
    message = status.subject(raw, changed, read) + noted(note)
    made = write_committed(home, [changed if r is raw else r for r in records], raw, changed, message)
    print(f"{message.splitlines()[0]}; committed in the data home as {made}" if made is not None
          else f"recorded in {short(home / NODES_FILE)}: {message.splitlines()[0]}")
    return True


def what_if_command(args: argparse.Namespace) -> int:
    """`cranepm what-if`: schedule the data home's nodes as they are and with the changes made, at one data date,
    and print what moved (cranepm/cli/whatif.py); nothing is written."""
    from zoneinfo import ZoneInfo
    from cranepm.cli import baselines, whatif
    from cranepm.cli.datahome import checked_nodes, read_data_home
    from cranepm.engine.whatif import what_if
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


def estimate_command(args: argparse.Namespace) -> int:
    """`cranepm estimate`: the done tasks' ratios of actual to estimated hours, and a new task's suggested estimate
    when its words are given (cranepm/cli/estimate.py); nothing is written."""
    from cranepm.cli import estimate
    from cranepm.cli.datahome import read_data_home
    from cranepm.cli.inputs import half_life_days
    from cranepm.engine.estimator import CREDIBILITY_TASKS, calibrate
    home = data_home(args.data_home)
    state = read_data_home(home)
    task = estimate.new_task(args.words, state)
    if args.credibility_tasks is not None and not args.credibility_tasks > 0:
        raise InputError(f"--credibility-tasks takes a number of tasks above 0, got {args.credibility_tasks}")
    found = calibrate(estimate.actuals(state, home, read_settings().workspace), args.data_date or now_on_the_grid(),
                      half_life_days(estimate.user_inputs(home)),
                      CREDIBILITY_TASKS if args.credibility_tasks is None else args.credibility_tasks)
    print(estimate.render(found, task), end="")
    return 0


def baseline(args: argparse.Namespace, state: "State", repository: "SqliteRepository") -> int:
    """Save a baseline of the stored inputs' schedule in the data home, or report late and slipped tasks
    against one read from the store (cranepm/cli/baselines.py)."""
    from cranepm.cli import baselines
    from cranepm.cli.datahome import chore, commit_file, new_id
    from cranepm.engine.baseline import compare as compare_with_baseline, freeze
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
    planned and made under the data home's writers' lock (`locked`), the project's node committed there alone
    and the place's record committed in the place, both under it, so no other writer falls between them; the
    place's post-commit hook takes no lock for that record, which names a project (`status_command`)
    (cranepm/cli/onboard.py). The dry run lists every change, then names each hook onboarding
    did not write, which stops onboarding until it is moved aside, and exits 1 when one stands."""
    from cranepm.cli.drafts import done_with, read_note
    from cranepm.cli.onboard import apply_changes, commit_place, foreign_hooks, is_data_home, planned_changes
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
    note = read_note(args.note_file) if args.note_file else args.note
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
        placed = commit_place(changes, note)
    if placed is not None:
        print(f"committed onboarding's record in the place as {placed}")
        done_with(args.note_file)
    print(f"run `{TECHNICAL_NAME} load` to refresh the store")
    return 0


def run_command(args: argparse.Namespace) -> int:
    """`cranepm run start`, `end` and `list` (cranepm/cli/runs.py), on the run files beside the store."""
    from cranepm.cli import runs
    from cranepm.cli.places import MARKER, nearest_marker
    folder = default_db().parent / runs.RUNS
    try:
        if args.action == "list":
            print(runs.listing(runs.live(folder, args.folder)), end="")
            return 0
        if args.action == "record-refusal":
            print(launch_refused(folder, sys.stdin.read(), args.data_home), end="")
            return 0
        if args.action == "record-worker-end":
            # A copy of the plugin installed before the end was read from the worker's report still runs this on
            # SubagentStop, whose input lists the stopping worker among the session's background work, so it ended
            # nothing that counted. It records nothing and exits 0 in silence, since a SubagentStop hook that exits 2
            # keeps the worker running; it goes once no installed plugin runs it.
            sys.stdin.read()
            return 0
        found = nearest_marker(Path.cwd())
        project = None if found is None else found[1].project
        if found is None or project is None:
            raise InputError(f"{short(Path.cwd())} is in no place of a project: no {MARKER} here or above names one")
        if args.action == "start":
            print(runs.start(folder, found[0], project, data_home(args.data_home), datetime.now(timezone.utc)), end="")
        elif args.action == "stop":
            stop_run(folder, project)
        elif args.action == "halt":
            print(halt_run(folder, project, data_home(args.data_home)), end="")
        else:
            print(runs.end(folder, project), end="")
        return 0
    except (InputError, OSError) as error:
        print(f"{TECHNICAL_NAME}: error: {error}", file=sys.stderr)
        return 1


def stop_run(folder: Path, project: str) -> None:
    """`cranepm run stop`: stop the run, say so at once, wait out its grace, then name what is left to stop."""
    from cranepm.cli import runs
    now = datetime.now(timezone.utc)
    run = runs.stop(folder, project, now)
    if run.state == runs.HALTED:
        print(f"the run of project {project} is halted already; stop every worker it started that still runs")
        return
    ends = run.grace_ends().strftime(runs.STAMP)
    print(f"stopped the run of project {project}: no worker starts, and each running worker commits what it has and "
          f"returns its report, its other calls refused, until the grace ends at {ends}; waiting for it", flush=True)
    runs.wait_out(run, now)
    print(f"the grace has ended: stop each worker of the run that has not returned its report (TaskStop); its task stays "
          f"in progress, its branch and worktree kept, for a fresh session to resume. The claim stays until "
          f"`{TECHNICAL_NAME} run end`")


def halt_run(folder: Path, project: str, home: Path) -> str:
    """`cranepm run halt`: halt the run, then hold each task it started on one decision task of the maintainer's."""
    from cranepm.cli import runs
    now = datetime.now(timezone.utc)
    run = runs.halt(folder, project, now)
    halted = (f"halted the run of project {project}: every call of its workers is refused from now; stop every worker "
              f"it started at once (TaskStop), its edits left uncommitted in its worktree. A halt may not reach the "
              f"helpers a worker started, since in Claude Code stopping an agent does not stop the agents it started "
              f"(anthropics/claude-code issue 82104); the guard refuses their calls in this place all the same\n")
    day = datetime.strptime(run.started, runs.STAMP).date().isoformat()
    title = f"Review the work the run of {day} halted"
    with locked(home):
        records = read_records(home)
        if any(r.get("title") == title and r.get("status") not in ("done", "cancelled") for r in records):
            return halted + f"its tasks wait already on the open decision {title!r}\n"
        held = [r for r in records if r["id"] in run.launched() and r.get("status") not in ("done", "cancelled")]
        if not held:
            return halted + "it started no task still open, so none is held\n"
        decision = held_on_decision(home, records, project, held, title,
                                    f"The run of {day} was halted as its work went wrong, its workers killed and their "
                                    "edits left uncommitted in their worktrees; the work it started resumes only once "
                                    "the maintainer reviews it.",
                                    "Each task waiting on this is reviewed in its worktree, its uncommitted edits kept, "
                                    "committed or discarded. Closing this lets them start again; cancelling a held task "
                                    "(cranepm status <id> cancelled) drops it, and cranepm edit <id> changes it.")
    return halted + f"each task it started, {', '.join(r['id'] for r in held)}, waits on the decision {decision}\n"


def launch_refused(folder: Path, text: str, given_home: Path | None) -> str:
    """`cranepm run record-refusal`: from a PermissionDenied hook's input, hold the task whose worker's launch the
    classifier refused on a decision task of the maintainer's naming the refusal, and record it in the run; for a
    worker's refused shell command, take away the mark the guard left for it, saying nothing; nothing for any other
    refused call, or outside a run."""
    from cranepm.cli import runs
    from cranepm.cli.guard import WORKER_AGENT, launched_task, place_run, unmark_refused
    try:
        hook = json.loads(text)
    except json.JSONDecodeError:
        return ""
    if isinstance(hook, dict):
        unmark_refused(hook)
    given = hook.get("tool_input") or {} if isinstance(hook, dict) else {}
    if not isinstance(hook, dict) or hook.get("tool_name") != "Agent" or given.get("subagent_type") != WORKER_AGENT:
        return ""
    placed = place_run(hook)
    if placed is None or placed[1] is None:
        return ""
    project, run = placed
    task = launched_task(given)
    reason = " ".join(str(hook.get("reason") or "no reason given").split())
    home = data_home(given_home)
    day = datetime.strptime(run.started, runs.STAMP).date().isoformat()
    with locked(home):
        records = read_records(home)
        held = [r for r in records if r["id"] == task]
        if not held:
            return f"the refused launch names {task!r}, no task of the plan, so nothing is held\n"
        decision = held_on_decision(home, records, project, held, f"Rule on the refused start of {task}",
                                    f"The run of {day} asked to start a worker for {task} ({held[0]['title']}), and "
                                    f"Claude Code's permission classifier refused it: {reason}. The task starts only "
                                    "once the maintainer rules on the refusal.",
                                    "The refusal is ruled on: closing this lets the task start again, cancelling the "
                                    f"task (cranepm status {task} cancelled) drops it, and cranepm edit {task} changes "
                                    "it.")
    run = runs.refuse(folder, project, task, reason, decision)
    stopped = len(run.refusals_in_a_row()) >= runs.REFUSALS_THAT_STOP
    return (f"held {task} on the decision {decision}, for the refusal of its launch"
            + (f"; {len(run.refusals_in_a_row())} launches in a row are refused, so the run starts no worker until "
               "the maintainer rules on them" if stopped else "") + "\n")


DECISION_TYPE = "decision"  # the task type a held task's decision takes, where the registry holds it


def held_on_decision(home: Path, records: list[dict[str, Any]], project: str, held: list[dict[str, Any]], title: str,
                     purpose: str, criteria: str) -> str:
    """Add a decision task of the maintainer's to `project`, serving the objectives the `held` tasks serve, and make
    each of them wait on it, committing each change alone; its id. Run under the data home's lock. Its type is
    DECISION_TYPE where the registry holds it, else the first held task's own."""
    from cranepm.cli import baselines
    from cranepm.cli.datahome import read_data_home
    from cranepm.cli.edit import subject as edit_subject, with_added, with_edited
    types = {t.name for t in read_data_home(home).task_types}
    serves = list(dict.fromkeys(s for r in held for s in r.get("serves", [])))
    fields = [f"title={title}", f"parent={project}", "owner=human",
              f"type={DECISION_TYPE if DECISION_TYPE in types else held[0]['type']}", "hours=0.25",
              f"purpose={purpose}", f"acceptance_criteria={criteria}", *([f"serves={','.join(serves)}"] if serves else [])]
    records, ident = with_added(records, "task", fields, baselines.ids(home))
    added = next(r for r in records if r["id"] == ident)
    write_committed(home, records, None, added, edit_subject(None, added))
    for task in held:
        dependencies = [f"{d['predecessor']}:{d.get('lag_hours', 0.0)}" for d in task.get("dependencies", [])]
        records, raw, changed = with_edited(records, task["id"], [f"dependencies={','.join([*dependencies, ident])}"],
                                            short(home / NODES_FILE))
        write_committed(home, records, raw, changed, edit_subject(raw, changed) + "\n\nChanged: dependencies.")
    return ident


def merge_command(args: argparse.Namespace) -> int:
    """`cranepm merge <branch>...` (cranepm/cli/merge.py), from the place this folder is in."""
    from cranepm.cli.merge import merge, merge_batch
    try:
        records = read_records(data_home(args.data_home))
        if len(args.branches) == 1:
            print(merge(Path.cwd(), args.branches[0], args.task, records, args.wait), end="")
            return 0
        if args.task is not None:
            raise InputError("merged nothing: --task names the task of one branch; give it with that branch alone")
        text, landed = merge_batch(Path.cwd(), args.branches, records, args.wait)
        print(text, end="")
        if not landed:
            print(f"{TECHNICAL_NAME}: error: the run did not land every branch, or its exhaustive tier failed; "
                  "each line above says which", file=sys.stderr)
        return 0 if landed else 1
    except (InputError, OSError) as error:
        for line in str(error).splitlines():
            print(f"{TECHNICAL_NAME}: error: {line}", file=sys.stderr)
        return 1


def reviews_command(args: argparse.Namespace) -> int:
    """`cranepm reviews [<project>]` (cranepm/cli/reviews.py), for the project given or the one of the place this
    folder is in."""
    from cranepm.cli.reviews import project_here, reviews
    from cranepm.domain.model import DomainError
    try:
        project = args.id or project_here(Path.cwd())
        print(reviews(data_home(args.data_home), project, read_settings().workspace), end="")
        return 0
    except (InputError, DomainError, OSError) as error:
        for line in str(error).splitlines():
            print(f"{TECHNICAL_NAME}: error: {line}", file=sys.stderr)
        return 1


def brief_here(args: argparse.Namespace, repository: "SqliteRepository") -> int:
    """`cranepm brief --here`: the place brief (`place_brief`) of the project whose marker is in the current
    folder or the nearest one above it, within the hook output cap with the provisional line before it.
    Outside any marker it prints nothing, so a session-start hook adds nothing to a session begun outside
    the project tree. The store is read only once a marker is found."""
    from zoneinfo import ZoneInfo
    from cranepm.cli.brief import HOOK_OUTPUT_CAP, place_brief
    from cranepm.cli.places import MARKER, nearest_marker
    from cranepm.cli.scheduling import PROVISIONAL, brief_schedule
    found = nearest_marker(Path.cwd())
    if found is None:
        return 0
    folder, marker = found
    refresh(args, repository)
    state = repository.load_state()
    if marker.project is None or not any(p.id == marker.project for p in state.projects):
        named = "no project" if marker.project is None else f"project {marker.project}"
        print(f"{TECHNICAL_NAME}: the marker {short(folder / MARKER)} names {named}, which is not in the store at "
              f"{short(repository.path)}")
        return 0
    zone = ZoneInfo(read_settings().display_zone)
    schedule, provisional = brief_schedule(state, args.data_date, repository.path, zone)
    print_provisional(provisional)
    budget = HOOK_OUTPUT_CAP - (len((PROVISIONAL + "\n\n").encode()) if provisional else 0)
    print(place_brief(state, schedule, marker.project, zone, budget, args.archived), end="")
    return 0


def print_provisional(provisional: bool) -> None:
    """The line saying a brief's schedule figures are provisional (`scheduling.PROVISIONAL`), and a blank line,
    before the brief, in its output, so whoever reads the brief reads it first; nothing for a solved schedule."""
    from cranepm.cli.scheduling import PROVISIONAL
    if provisional:
        print(PROVISIONAL + "\n")


REBUILT = (TECHNICAL_NAME + ": rebuilt the store, which was older than its inputs\n"
           "  from {home}\n  loaded {loaded}\n  into {store}")


def task_record(state: "State", ident: str, now: "Status", home: Path, workspace: Path | None) -> list[tuple[str, str]]:
    """A task brief's rows of what git holds of the task (cranepm/cli/brief.py), read from the main branch of the
    repository of each place of its project on this machine and of the data home `home`: its Outcome, when it is
    closed, the command that shows the commit that closed it (cranepm/cli/status.py `closing`), its place's commit
    when a place on this machine holds it, else the data home's record; and its Review, when its commits took
    choices for review, how many (cranepm/cli/reviews.py `marked`) and the command that lists those awaiting. A git
    read that fails gives its Review row its error, so the brief still answers."""
    from cranepm.cli import status
    from cranepm.cli.reviews import REVIEWS_COMMAND, marked, repositories as project_repositories
    from cranepm.domain.model import Status
    project = state.project_of[ident]
    tops, _ = project_repositories(state, project, workspace, home)
    found: list[tuple[str, str]] = []
    if now in (Status.DONE, Status.CANCELLED):
        closed = status.closing(home, ident)
        place = None if closed is None else next((t for t in tops if t.name == closed.repo and closed.sha), None)
        found.append(("Outcome", "none recorded in the data home" if closed is None else
                      f"{closed.said}: git -C {short(place or home)} show "
                      f"{(closed.sha if place is not None and closed.sha else closed.commit)[:7]}"))
    found += time_on_task_row(state, ident, [t for t in tops if t.resolve() != home.resolve()], home)
    try:
        count = marked(tops, ident)
    except InputError as error:
        return [*found, ("Review", f"unread: {error}")]
    if count:
        found.append(("Review", f"{count} marked for review in its commits; "
                                f"{REVIEWS_COMMAND.format(id=project)} lists those awaiting an answer"))
    return found


TIME_ON_TASK_LABEL = "Time on task"  # a task brief's row of the effort, elapsed and working time its records show


def time_on_task_row(state: "State", ident: str, places: list[Path], home: Path) -> list[tuple[str, str]]:
    """A task brief's row of the task's time on task (cranepm/engine/time_on_task.py), when a commit of its project's
    `places`, on any local branch, names it: its records are its actual start and finish, which the data home `home`
    holds, and each such commit's author date; its sessions split at the gap threshold of its owner's resource in
    the data home's user.toml (cranepm/cli/inputs.py `session_gap_hours`), and its working time counts the slots its
    estimated hours are placed in. The data home's own commits name the task too, but record its plan, not its
    work, so they count only through its actual dates. A landing, the merge commit `cranepm merge` lands it by
    (cranepm/cli/status.py `CommitRead.lands`), is the machine's time, so its time stands after the rest, which leave
    it and the close it sets out. A read that fails gives the row its error, so the brief still answers."""
    import tomllib
    from zoneinfo import ZoneInfo
    from cranepm.cli import status
    from cranepm.cli.brief import hours
    from cranepm.cli.inputs import session_gap_hours
    from cranepm.engine.critical_path import resource_slots, task_slots
    from cranepm.engine.errors import SchedulingInputError
    from cranepm.engine.time_on_task import of_task
    from cranepm.export.terms import HUMAN_ROLE
    task = next(t for t in state.tasks if t.id == ident)
    try:
        reads = [read for top in places for read in status.history(top, ident)]
        if not reads:
            return []
        gap = session_gap_hours(tomllib.loads((home / "user.toml").read_text()), task.owner)
        zones = {a.timezone: ZoneInfo(a.timezone) for a in state.availabilities}
        found = of_task(task, [r.at for r in reads if not r.lands], gap,
                        task_slots(task, resource_slots(state, zones), HUMAN_ROLE), [r.at for r in reads if r.lands])
    except (InputError, SchedulingInputError, tomllib.TOMLDecodeError) as error:
        return [(TIME_ON_TASK_LABEL, f"unread: {error}")]
    if found is None:  # its landing alone names it, with no actual start to measure from
        return []
    count = len(found.sessions)
    landed = "" if found.landing_hours is None else f"; landing {hours(found.landing_hours)}, the machine's"
    return [(TIME_ON_TASK_LABEL, f"effort {hours(found.effort_hours)} in {count} session{'s' * (count != 1)}, "
                                 f"elapsed {hours(found.elapsed_hours)}, working {hours(found.working_hours)} "
                                 f"(gap {hours(gap)}, {task.owner}){landed}")]


def refresh(args: argparse.Namespace, repository: "SqliteRepository") -> None:
    """Rebuild the default store from the settings' data home when an input it was built from has changed
    (`inputs_newer_than`), so a brief or the dashboard reads the plan as its files hold it, saying so in
    short lines (REBUILT); a rebuild that fails stops the command with its error. A store given with --db is read as given, since it may be built from another data home,
    and with no data home set there is nothing to compare."""
    from cranepm.cli.datahome import checked_data_home, inputs_newer_than
    from cranepm.cli.exporting import rebuilt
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


def node_ids(state: "State") -> set[str]:
    """Every node's id: the ids a fresh one must differ from."""
    return {p.id for p in state.projects} | {g.id for g in state.groups} | {t.id for t in state.tasks}


def fmt(home: Path, check: bool) -> int:
    """`cranepm fmt`: write nodes.jsonl in its canonical form, or with `check` report what would change.
    It moves each project's parents to parent first (`upgraded`), and each governance pointer that names a
    GOVERNANCE.md in the data home or the workspace by a path of the home folder or the disk to the form
    relative to it (`pointers_moved`); a file that then breaks the node schema is reported, never rewritten.
    The write is made under the writers' lock and commits its own change alone (`commit_file`): the last
    commit's nodes.jsonl in its canonical form, when that differs from it. The lines of the working file the
    last commit lacks are a session's uncommitted change, written in their canonical form and kept
    uncommitted."""
    from cranepm.cli.datahome import chore, commit_file, committed_text
    from cranepm.cli.nodes import canonical_text, parse, pointers_moved, upgraded
    path = home / NODES_FILE
    shown = short(path)
    if not path.exists():
        raise InputError(f"no {shown}; the data home's nodes live there")
    workspace = read_settings().workspace

    def formed(text: str) -> tuple[str, int, int]:
        """`text` with its parents and its governance pointers moved, and how many of each it moved."""
        lifted, parents = upgraded(text)
        pointed, pointers = pointers_moved(lifted, home, workspace)
        return pointed, parents, pointers

    if check:
        text = path.read_text()
        differing, moved = rewritten(text, canonical_text(parse(formed(text)[0], shown)))
        if differing is None:
            print(f"{shown}: nothing to change")
            return 0
        print(f"{shown}: not in its canonical form{moved}; `cranepm fmt` writes it", file=sys.stderr)
        for line in differing:
            print(f"  {json.loads(line)['id']}: {line}", file=sys.stderr)
        return 1
    with locked(home):
        text = path.read_text()
        upgrade, parents_moved, pointers_made = formed(text)
        wanted = canonical_text(parse(upgrade, shown))
        last = committed_text(home, NODES_FILE)
        own = None if last is None else canonical_text(parse(formed(last)[0], f"{shown} (last commit)"))
        differing, moved = rewritten(text, wanted)
        whose = "1 project's" if parents_moved == 1 else f"{parents_moved} projects'"
        lifted = f"; {whose} parents moved to parent" if parents_moved else ""
        pointers = "1 governance pointer" if pointers_made == 1 else f"{pointers_made} governance pointers"
        lifted += f"; {pointers} made relative to the workspace or the data home" if pointers_made else ""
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
    from cranepm.cli import baselines
    from cranepm.cli.edit import checked_purpose, subject as edit_subject, with_added
    home = data_home(args.data_home)
    checked_note(args.note, home, adds_task=args.kind == "task")
    with locked(home):
        records, ident = with_added(read_records(home), args.kind, args.fields, baselines.ids(home))
        records, added = pointer_recorded(records, next(r for r in records if r["id"] == ident), home)
        checked_purpose(None, added)
        made = write_committed(home, records, None, added, edit_subject(None, added) + noted(args.note))
    if made is not None:
        print(f"added {named(added)}; committed in the data home as {made}", file=sys.stderr)
    return ident


def edit_node(args: argparse.Namespace) -> str:
    """`cranepm edit`: change one node in place, its id kept, commit the change, and say what changed
    (cranepm/cli/edit.py)."""
    from cranepm.cli.edit import changed_fields, checked_purpose, subject as edit_subject, with_edited
    home = data_home(args.data_home)
    check_id("node", args.id)
    checked_note(args.note, home)
    with locked(home):
        records, raw, changed = with_edited(read_records(home), args.id, args.fields, short(home / NODES_FILE))
        if any(word.startswith("governance=") for word in args.fields):
            records, changed = pointer_recorded(records, changed, home)
        fields = changed_fields(raw, changed)
        if not fields:
            return f"edited {named(changed)}: nothing changed"
        checked_purpose(raw, changed)
        made = write_committed(home, records, raw, changed,
                               edit_subject(raw, changed) + f"\n\nChanged: {', '.join(fields)}." + noted(args.note))
    return f"edited {named(changed)}: {', '.join(fields)}" + ("" if made is None else
                                                               f"; committed in the data home as {made}")


def pointer_recorded(records: list[dict[str, Any]], node: dict[str, Any],
                     home: Path) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """`records` and `node`, one of them, with the governance pointer `cranepm add` or `cranepm edit` was given
    in the form it is recorded in (`recorded_pointer`), so a path of the home folder naming a GOVERNANCE.md in
    the workspace is recorded relative to it."""
    from cranepm.cli.governance import recorded_pointer
    pointer = node.get("governance")
    if node["kind"] != "project" or not isinstance(pointer, str):
        return records, node
    recorded = recorded_pointer(pointer, home, read_settings().workspace)
    if recorded == pointer:
        return records, node
    moved = {**node, "governance": recorded}
    return [moved if r is node else r for r in records], moved


def noted(note: str | None) -> str:
    """A commit message's note, as the paragraph after its subject; nothing when there is none."""
    return "" if not note else f"\n\n{note}"


def checked_note(note: str | None, home: Path, adds_task: bool = False) -> None:
    """Refuse a writer's note whose decision record breaks its form (cranepm/cli/decisions.py), checked in the
    data home as the body of the commit it goes in, with the principles brief of the place it is run in, and as the
    note of a task added where `adds_task` says so; say on stderr each note on it."""
    from cranepm.cli.commits import commit_in
    from cranepm.cli.decisions import check_note
    if not note:
        return
    reasons, notes = check_note(note, home, read_settings().workspace, commit_in(home), Path.cwd(), adds_task)
    if reasons:
        raise InputError("the note's decision record: " + "; ".join(reasons))
    for line in notes:
        print(f"{TECHNICAL_NAME}: note: {line}", file=sys.stderr)


def write_committed(home: Path, records: list[dict[str, Any]], before: dict[str, Any] | None,
                    after: dict[str, Any], message: str) -> str | None:
    """Write `records` as nodes.jsonl once they are checked (`checked_nodes`), and, when the data home
    loads, once the network's checks pass without a solve (no dependency cycle, every owner
    available), and commit the one node they change, `before` to `after`, alone, with `message`
    (`commit_node`); any error keeps the file and the data home as they were. The file is written in
    its canonical form. The commit's short hash, or None when the data home is not a git repository;
    other changes left uncommitted there are named in a warning."""
    from cranepm.cli.datahome import checked_nodes, commit_node, uncommitted
    from cranepm.cli.scheduling import checked
    text, state = checked_nodes(home, records)
    if state is not None:
        checked(state)
    made = commit_node(home, text, before, after, message)
    left = uncommitted(home) if made is not None else []
    if left:
        print(f"{TECHNICAL_NAME}: warning: the data home {short(home)} holds other uncommitted changes, left as they were: "
              f"{', '.join(left)}", file=sys.stderr)
    return made


def register(args: argparse.Namespace, repository: "SqliteRepository") -> int:
    """Add a category or task type: to the store when --db is given, otherwise to the data home's user.toml."""
    from cranepm.domain.model import Category, TaskType
    noun = "category" if args.registry == "category" else "task type"
    value: "Category | TaskType" = (Category(args.name, args.one_at_a_time, args.weekly_target)
                                  if args.registry == "category" else TaskType(args.name))
    if args.db is not None or (args.data_home is None and read_settings().data_home is None):
        added = (repository.register_category(value) if isinstance(value, Category)
                 else repository.register_task_type(value))
        print(f"registered {noun} {args.name}" if added else f"{noun} {args.name} is already registered")
        return 0
    home = data_home(args.data_home)
    with locked(home):
        return register_in(home, value, noun)


def register_in(home: Path, value: "Category | TaskType", noun: str) -> int:
    """`cranepm register` in the data home, once its lock is held: append the registry entry to user.toml and
    commit that entry alone (`commit_file`), the last commit's user.toml with the entry appended."""
    from cranepm.cli.datahome import appended, chore, commit_file, committed_text, state_from_files
    from cranepm.domain.model import Category, State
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
