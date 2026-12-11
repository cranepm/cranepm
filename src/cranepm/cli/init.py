"""`cranepm init [folder]`: set this machine up for CranePM, or, from an agent's answers, make the data home
with its root.

At a terminal, init sets the machine up and makes no data home. It shows its three defaults, the data
home, the projects folder (the setting WORKSPACE_KEY) and the time zone, behind one [Y/n], and on n asks
each, Enter keeping the default (`chosen`). It saves them as the settings (`_settings`), then offers
those of Claude Code's three rules for cranepm's commands and drafts (cranepm/cli/claude_settings.py) its settings
lack, after a line saying what they do, and writes them on a yes, which Enter gives (`offer`).
It ends by telling the user to start Claude Code and type /cranepm:governance: the governance skill
interviews them in chat and makes the data home with its root, through the agent's route below. In an
agent tool other than Claude Code, the agent drafts the root's governance with the person the same way
and hands its settled draft to that route.

The data home defaults to the settings' DATA_KEY, else `cranepm-data` in the current folder. The
projects folder defaults to the settings' own, else to the folder the data home's root is recorded
in (`placed_workspace`), else to the data home's folder, unless that folder holds the user's home
folder: every refresh searches the whole projects folder for markers, so there none is offered
(`offered_workspace`). A folder inside CranePM's source tree, or holding files that are not a data
home, is refused (`target`).

Given a folder that already holds a data home, a clone of one on another machine among them, init
changes nothing in its files or its history, and also installs its pre-commit hook, which git does not
clone, and names the one edit an older clone's root pointer needs (`moved_root_pointer`). Each step
says what it did or that it was already done, so a rerun changes nothing.

From an agent's answers (`--answers`, the JSON itself or a file holding it), init makes a new data home in
one step, writing nothing until `--settled` says the person who holds the work has settled the draft it
printed:

- `user.toml`: the human, named as the views show them, and the agents, each with the spec's default
  availability in the time zone, and the root's category, ROOT_CATEGORY, in the registry;
- `GOVERNANCE.md`, the root's Purpose, Intent and Objectives, from the answers (cranepm/cli/interview.py);
- `nodes.jsonl` holding the root alone, pointing to that GOVERNANCE.md as `cranepm onboard` points a
  project (`pointer_text`), relative to the data home, so a clone anywhere reads it; when the data home
  lies under the projects folder, the data home is the root's place, with its marker and the AGENTS.md
  `cranepm onboard` gives a place, as `cranepm example` sets up its places;
- git: the folder is a repository, with the pre-commit hook `cranepm install-hook` writes, and its
  first commit holds all of the above, checked by that hook, the root's trace in its message;
- the settings, as above.

The answers are the interview's keys, beside `human`, `timezone`, `workspace` and `category`, each
optional, defaulting to the settings and to what a terminal offers. Given a data home that exists, the
only answers taken are `workspace` and `timezone`. From answers init writes no Claude Code rule: it says
that a terminal offers them.
"""

import getpass
import shlex
import subprocess
from collections.abc import Callable
from dataclasses import dataclass
from importlib.metadata import PackageNotFoundError, metadata
from pathlib import Path
from typing import Any

from cranepm import TECHNICAL_NAME
from cranepm.cli import claude_settings
from cranepm.cli.datahome import (
    DATA_KEY,
    GOVERNANCE_SKILL,
    SOURCE_ROOT,
    WORKSPACE_KEY,
    ZONE_KEY,
    Settings,
    is_zone,
    new_id,
    read_data_home,
    read_settings,
    settings_path,
)
from cranepm.cli.governance import governance_path, pointer_text
from cranepm.cli.hook import install_hook
from cranepm.cli.inputs import InputError, short
from cranepm.cli.interview import (DRAFT_KEYS, EXISTS, Answers, Draft, answers_where, draft_from_answers, problems, read_answers,
                                   shown, trace, write)
from cranepm.cli.nodes import NODES_FILE, canonical_text, parse
from cranepm.cli.onboard import AGENT_INSTRUCTIONS, AGENTS_FILE
from cranepm.cli.places import GOVERNANCE_FILE, MARKER, marker_text, read_marker
from cranepm.cli.revise import revise as revised
from cranepm.domain.model import Category, DomainError

DEFAULT_FOLDER = f"{TECHNICAL_NAME}-data"  # the data home's folder, named as its setting, DATA_KEY, names it
ROOT_CATEGORY = "general"  # the root's category; the root holds no task of its own, so it weighs on no schedule
INIT_KEYS = DRAFT_KEYS | {"human", "timezone", "workspace", "category"}
MACHINE_KEYS = {"timezone", "workspace"}  # the answers a data home that exists takes: its root's are its own
NOT_SETTLED = ("Nothing is written. Once the person who holds the work settles this draft, run the same command "
               "with --settled to write it.")
NO_ANSWERS = (f"{TECHNICAL_NAME} governance writes a GOVERNANCE.md from your agent's answers (--answers).\n"
              f"In Claude Code: run claude in the project's folder and type {GOVERNANCE_SKILL}.\n"
              "In another agent tool: your agent drafts it with you and passes the settled draft with --answers, "
              "as the manual's Start your plan page shows.")

Ask = Callable[[str], str]
Say = Callable[[str], None]


@dataclass(frozen=True)
class Machine:
    """What init sets this machine up with: the data home, the projects folder and the time zone."""

    home: Path
    workspace: Path | None
    zone: str


@dataclass(frozen=True)
class Setup:
    """What init writes a new data home from: the answers, each settled."""

    human: str
    zone: str
    workspace: Path | None
    category: str
    draft: Draft


def default_human() -> str:
    """The name git commits under, else the login name."""
    try:
        named = subprocess.run(["git", "config", "user.name"], capture_output=True, text=True).stdout.strip()
    except OSError:
        named = ""
    return named or getpass.getuser()


def target(home: Path) -> bool:
    """Whether the folder `home` holds a data home already; refused when it lies inside CranePM's source tree,
    or holds files that are not a data home."""
    if home == SOURCE_ROOT or SOURCE_ROOT in home.parents:
        raise InputError(f"{short(home)} is inside CranePM's source tree {short(SOURCE_ROOT)}; keep your plan outside it")
    if (home / NODES_FILE).is_file():
        return True
    if home.exists() and (not home.is_dir() or any(home.iterdir())):
        raise InputError(f"{short(home)} already holds files and no data home ({NODES_FILE}); give a new or empty folder "
                         "for a new data home, or a data home to set this machine up for")
    return False


def default_home(folder: Path | None, settings: Settings) -> Path:
    """The data home: the folder given, else the settings', else DEFAULT_FOLDER in the current folder."""
    return (folder or settings.data_home or Path(DEFAULT_FOLDER)).expanduser().resolve()


def offered_workspace(home: Path) -> Path | None:
    """The projects folder init offers for the data home `home`: its folder, unless that folder is the user's
    home folder or holds it, since the places check on every refresh would then search the whole home folder."""
    folder, user = home.parent, Path.home().resolve()
    return None if folder == user or folder in user.parents else folder


def default_workspace(home: Path, settings: Settings) -> Path | None:
    """The projects folder: the settings', else the one the data home's root is recorded in, else the one offered."""
    if settings.workspace is not None:
        return settings.workspace.expanduser().resolve()
    return ((placed_workspace(home) if (home / NODES_FILE).is_file() else None)
            or offered_workspace(home))


def chosen(ask: Ask, say: Say, folder: Path | None, settings: Settings) -> Machine:
    """The machine's setup, as the user settles it at a terminal: the defaults behind one [Y/n], and on n each
    one asked, Enter keeping it."""
    home = default_home(folder, settings)
    workspace, zone = default_workspace(home, settings), settings.display_zone
    rows = (("data home", short(home), "the folder for your plan"),
            ("projects folder", _shown(workspace), "where your projects live"), ("time zone", zone, ""))
    width = max(len(row[1]) for row in rows)
    say("Set up CranePM on this machine.\n\n"
        + "\n".join(f"  {name:<16} {value:<{width}}  {what}".rstrip() for name, value, what in rows) + "\n")
    if ask("Use these? [Y/n] ").strip().lower() not in ("n", "no"):
        return Machine(home, workspace, zone)
    say("Press Enter to keep each one.")
    typed = ask(f"Data home [{short(home)}]: ").strip()
    if typed and Path(typed).expanduser().resolve() != home:
        home = Path(typed).expanduser().resolve()
        workspace = default_workspace(home, settings)
    typed = ask(f"Projects folder [{_shown(workspace)}]: ").strip()
    workspace = Path(typed).expanduser().resolve() if typed else workspace
    while True:
        typed = ask(f"Time zone [{zone}]: ").strip()
        if not typed or is_zone(typed):
            return Machine(home, workspace, typed or zone)
        say(f"{typed} is not a time zone. Try one like Europe/Berlin.")


def setup_from_answers(path: Answers, home: Path, settings: Settings) -> Setup:
    data = read_answers(path, INIT_KEYS)
    where = answers_where(path)
    for key in ("human", "timezone", "workspace", "category"):
        if key in data and (not isinstance(data[key], str) or not data[key].strip()):
            raise InputError(f"{where}: {key} must be text")
    given, workspace = data.get("workspace"), settings.workspace
    if given is not None and workspace is not None and Path(given).expanduser().resolve() != workspace.resolve():
        raise InputError(f"{where}: the settings ({short(settings_path())}) name the projects folder {short(workspace)}; "
                         "leave workspace out of the answers, or change the settings")
    chosen_workspace = (workspace.expanduser().resolve() if workspace else
                        Path(given).expanduser().resolve() if given else offered_workspace(home))
    return checked_setup(Setup(data.get("human", "").strip() or default_human(),
                               data.get("timezone") or settings.display_zone, chosen_workspace,
                               data.get("category", ROOT_CATEGORY), draft_from_answers(data, where)))


def checked_setup(setup: Setup) -> Setup:
    found = problems(setup.draft)
    if not is_zone(setup.zone):
        found.append(f"timezone {setup.zone!r} is not a time zone name, such as Europe/Berlin")
    try:
        Category(setup.category)
    except DomainError as error:
        found.append(str(error))
    if found:
        raise InputError("the answers cannot be written:\n" + "\n".join(found))
    return setup


def user_toml(setup: Setup) -> str:
    """The human, the agents and the root's category; the availability is the spec's default, to be edited."""
    zone, name = setup.zone, setup.human.replace("\\", "\\\\").replace('"', '\\"')
    weekdays = ", ".join(f'{day} = [["09:00", "17:00"]]' for day in ("mon", "tue", "wed", "thu", "fri"))
    every_day = ", ".join(f'{day} = [["09:00", "17:00"]]' for day in ("mon", "tue", "wed", "thu", "fri", "sat", "sun"))
    return f"""# Who works when, and the registries of categories and task types; the plan itself is in {NODES_FILE}.
# Written by {TECHNICAL_NAME} init with the default hours: change them here to the hours you and your agents
# work (the manual's Configure page gives every key).

[[categories]]
name = "{setup.category}"

[[resources]]
id = "human"
name = "{name}"
kind = "renewable"
unit = "hours"
capacity = 1

[resources.availability]
timezone = "{zone}"
holidays = "us-federal"
weekly = {{ {weekdays} }}

[[resources]]
id = "agents"
name = "Agents"
kind = "renewable"
unit = "hours"
capacity = 5

[resources.availability]
timezone = "{zone}"
holidays = "none"
weekly = {{ {every_day} }}
"""


def make(home: Path, setup: Setup) -> tuple[str, list[str]]:
    """Write the data home from the settled setup; return the root's id and what was done, a line each."""
    home.mkdir(parents=True, exist_ok=True)
    (home / "user.toml").write_text(user_toml(setup))
    governance = write(home, setup.draft)
    root = new_id(set())
    record: dict[str, Any] = {"id": root, "kind": "project", "title": " ".join(setup.draft.title.split()),
                              "governance": pointer_text(governance, home, setup.workspace), "category": setup.category}
    workspace = setup.workspace
    under = workspace is not None and (home == workspace.resolve() or workspace.resolve() in home.parents)
    if under:
        assert workspace is not None
        record["places"] = [home.relative_to(workspace.resolve()).as_posix() or "."]
        (home / MARKER).write_text(marker_text(root))
        (home / AGENTS_FILE).write_text(AGENT_INSTRUCTIONS)
    (home / NODES_FILE).write_text(canonical_text([record]))
    read_data_home(home)  # the data home loads as `cranepm load` reads it, its root included
    done = [f"wrote the data home {short(home)}: user.toml, {NODES_FILE} holding the root {record['title']} ({root}), "
            f"and the root's {governance.name}"]
    done.append(f"the data home is the root's place, {record['places'][0]}, with its marker and the {AGENTS_FILE} "
                f"`{TECHNICAL_NAME} onboard` gives a place" if under else
                f"the data home lies outside the projects folder {short(workspace)}, so the root has no place yet"
                if workspace is not None else
                f"no projects folder is set, since {short(home.parent)} holds your home folder, whose whole tree every "
                f"refresh would search for markers; the root has no place yet. Set {WORKSPACE_KEY}, the folder your "
                f"projects' folders live under, in the settings")
    done += _git(home, root, record["title"], trace(setup.draft))
    done.append(_settings(home, workspace, setup.zone))
    return root, done


def _git(home: Path, root: str, title: str, traced: str) -> list[str]:
    """Make the data home a repository with its pre-commit hook, and commit it, the root's trace in the
    message's body; a step git refuses is said, with git's own words, for the user to take."""
    try:
        made = subprocess.run(["git", "init", "-q", str(home)], capture_output=True, text=True)
    except OSError as error:
        return [f"warning: git could not run ({error.strerror}), so the data home has no history; install git, "
                f"then run `git init` and `{TECHNICAL_NAME} install-hook --data-home {shell_short(home)}` there"]
    if made.returncode != 0:
        return [f"warning: git init failed: {made.stderr.strip()}"]
    done = [install_hook(home)]
    message = f"chore({root}): the data home and its root, {title}, written by {TECHNICAL_NAME} init"
    added = subprocess.run(["git", "-C", str(home), "add", "-A"], capture_output=True, text=True)
    committed = (subprocess.run(["git", "-C", str(home), "commit", "-q", "-m", message, "-m", traced.rstrip("\n")],
                                capture_output=True, text=True)
                 if added.returncode == 0 else added)
    if committed.returncode != 0:
        said = (committed.stderr.strip() or committed.stdout.strip()).splitlines()
        return done + [f"warning: the first commit failed: {' '.join(said)}; commit the data home yourself, "
                       f"with `git -C {shell_short(home)} commit`, once git can"]
    return done + [f"committed it in the data home: {message}"]


def shell_short(path: Path) -> str:
    """`path` as a command in a message names it: from ~ as short() shows it, quoted after the ~/ so the shell
    still expands the ~ and a space stays inside the one word."""
    shown = short(path)
    return "~/" + shlex.quote(shown[2:]) if shown.startswith("~/") else shlex.quote(shown)


def _shown(path: Path | None) -> str:
    return short(path) if path is not None else "(none)"


def _settings(home: Path, workspace: Path | None, zone: str) -> str:
    """Save the settings naming the data home, unless they name another one, which they keep, and say which."""
    lines = f'{DATA_KEY} = "{home}"\n' + (f'{WORKSPACE_KEY} = "{workspace}"\n' if workspace else "") + f'{ZONE_KEY} = "{zone}"\n'
    path = settings_path()
    if path.exists():
        named = read_settings().data_home
        if named is not None and named.expanduser().resolve() != home:
            return (f"Your settings in {short(path)} name another data home, so they are unchanged. To use this one, "
                    "set there:\n" + "".join(f"  {line}\n" for line in lines.splitlines()).rstrip("\n"))
        if path.read_text() == lines:
            return f"Your settings in {short(path)} already say this."
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(lines)
    return f"Saved your settings in {short(path)}."


def next_steps() -> str:
    """What init says once the data home is made: bring in each project, with the governance skill or by the
    manual's steps; the manual is found at the package's Documentation address, its one home (pyproject.toml),
    when it is installed."""
    try:
        listed = metadata(TECHNICAL_NAME).get_all("Project-URL") or []
    except PackageNotFoundError:
        listed = []
    found = next((u.split(",", 1)[1].strip() for u in listed if u.split(",", 1)[0].strip() == "Documentation"), None)
    where = f" ({found})" if found else ""
    return f"""
Next: bring in your projects, one at a time, each beneath the root above. In Claude Code, type {GOVERNANCE_SKILL} in a project's folder; or follow Bring in a project, on the manual's Onboard a project page{where}."""


def with_agent(workspace: Path | None) -> str:
    """What init tells the user to do once the machine is set up: start Claude Code, with CranePM's plugin
    installed first when it is not on, and type the governance skill's command."""
    steps = []
    if not claude_settings.plugin_enabled(claude_settings.settings_file()):
        steps.append("Install CranePM's plugin for Claude Code:\n"
                     + "".join(f"     {line}\n" for line in claude_settings.PLUGIN_INSTALL).rstrip("\n"))
    steps.append("Start Claude Code in your projects folder:\n     " + (f"cd {shell_short(workspace)} && claude"
                                                                     if workspace else "claude"))
    steps.append(f"Type {GOVERNANCE_SKILL}. Your agent reads your projects, asks what your work is for, and makes your plan.")
    return "Next:\n" + "\n".join(f"  {i}. {step}" for i, step in enumerate(steps, 1)) + "\n"


def init(folder: Path | None, answers: Answers | None, settled: bool, ask: Ask = input, say: Say = print) -> str:
    """`cranepm init`: at a terminal, set this machine up; from answers, make the data home, or set this machine
    up for the one the folder holds. Return what to tell the user; from answers not yet settled, the draft or
    the plan, and nothing written."""
    if settled and answers is None:
        raise InputError("--settled goes with --answers")
    settings = read_settings()
    if answers is None:
        return set_up(folder, settings, ask, say)
    home = default_home(folder, settings)
    if target(home):
        return join(home, answers, settled, settings)
    setup = setup_from_answers(answers, home, settings)
    if not settled:
        return (f"The data home {short(home)}, for {setup.human}, time zone {setup.zone}, projects folder "
                f"{_shown(setup.workspace)}, with this root:\n\n" + shown(setup.draft) + "\n" + NOT_SETTLED + "\n")
    _, done = make(home, setup)
    done.append(permit(None))
    return "\n".join(done) + "\n" + next_steps() + "\n"


def set_up(folder: Path | None, settings: Settings, ask: Ask, say: Say) -> str:
    """At a terminal: settle the machine's setup and the Claude Code rules, then write them, and on a data home
    that exists, its hook; return what was done and what to do next."""
    machine = chosen(ask, say, folder, settings)
    existing = target(machine.home)
    allowed = offer(ask, say)
    done = [_settings(machine.home, machine.workspace, machine.zone)]
    if existing:
        done += on_this_machine(machine.home)
    done.append(permit(allowed))
    ending = (f"This machine is set up for the plan in {short(machine.home)}.\n" if existing
              else with_agent(machine.workspace))
    return "\n" + "\n\n".join(done) + "\n\n" + ending


def on_this_machine(home: Path) -> list[str]:
    """Set this machine up for the data home `home`, changing nothing in it: its hook, a check that it loads,
    and the edit an older clone's root pointer needs."""
    done = []
    try:
        done.append(install_hook(home))
    except InputError as error:
        done.append(f"warning: {error}")
    try:
        read_data_home(home)
    except InputError as error:
        done.append(f"warning: the data home does not load on this machine:\n{error}")
    return done + moved_root_pointer(home)


def placed_workspace(home: Path) -> Path | None:
    """The projects folder the data home's own record implies: the folder its marker's project places it in, read
    from that project's places; None when the data home is no place, or its records cannot be read."""
    found = home / MARKER
    project = read_marker(found, ".").project if found.is_file() else None
    try:
        records = parse((home / NODES_FILE).read_text(), str(home / NODES_FILE))
    except (OSError, InputError):
        return None
    places = next((r.get("places", []) for r in records if r.get("id") == project), [])
    for place in places:
        parts = Path(place).parts
        if not parts:
            return home
        if home.parts[-len(parts):] == parts:
            return Path(*home.parts[:-len(parts)])
    return None


def join(home: Path, answers: Answers, settled: bool, settings: Settings) -> str:
    """From answers: set this machine up for the data home `home` holds, changing nothing in it, and return what
    was done, or, not settled, what would be."""
    data = read_answers(answers, MACHINE_KEYS)
    for key in MACHINE_KEYS & set(data):
        if not isinstance(data[key], str) or not data[key].strip():
            raise InputError(f"{answers_where(answers)}: {key} must be text")
    zone, given = data.get("timezone", settings.display_zone), data.get("workspace")
    if not is_zone(zone):
        raise InputError(f"{answers_where(answers)}: timezone {zone!r} is not a time zone name, such as Europe/Berlin")
    workspace = (settings.workspace or placed_workspace(home) or (Path(given).expanduser().resolve() if given else None)
                 or offered_workspace(home))
    if not settled:
        return (f"{short(home)} holds a data home: init changes nothing in it, and sets up this machine to use it: the "
                f"settings naming it, its projects folder {_shown(workspace)} and the time zone {zone}; its "
                f"pre-commit hook.\nNothing is written. Run the same command with --settled to write it.\n")
    done = [f"the data home {short(home)} is unchanged", _settings(home, workspace, zone), *on_this_machine(home),
            permit(None)]
    return "\n".join(done) + "\n"


def moved_root_pointer(home: Path) -> list[str]:
    """What to change when the data home holds the root's GOVERNANCE.md but the root's pointer names
    another file by a path of the home folder or the disk, as a clone of a data home made before pointers
    could be relative to it does, the pointer naming the place the data home was made in: a line naming
    the edit that points to the data home's own, by a path every clone reads relative to the data home;
    none otherwise."""
    own = home / GOVERNANCE_FILE
    try:
        root = next(r for r in parse((home / NODES_FILE).read_text(), str(home / NODES_FILE)) if "parent" not in r)
        pointer = root["governance"]
        named = governance_path(pointer, "root") if pointer.startswith(("~", "/")) else None
    except (OSError, InputError, StopIteration, KeyError, AttributeError):
        return []
    if named is None or not own.is_file() or named.resolve() == own.resolve():
        return []
    return [f"the root's governance pointer {pointer} names the folder the data home was made in, not the "
            f"{GOVERNANCE_FILE} in it; point it there by a path every clone reads relative to the data home: "
            f"`{TECHNICAL_NAME} edit {root['id']} governance={GOVERNANCE_FILE}`"]


def offer(ask: Ask, say: Say) -> bool:
    """At a terminal: whether the user takes the Claude Code rules not yet in their settings, after one line saying
    what those rules do; Enter says yes. Asked only when some are missing and the file can take them, so a machine
    set up before a rule existed is offered that rule alone."""
    try:
        missing = claude_settings.missing(claude_settings.settings_file())
    except InputError:
        return False  # said by `permit`
    if not missing:
        return False
    say("\n" + what_they_do(missing))
    return ask(f"Add {'it' if len(missing) == 1 else 'them'} to Claude Code? [Y/n] ").strip().lower() not in ("n", "no")


def what_they_do(missing: list[tuple[str, str]]) -> str:
    """One plain line: what the rules `missing` let an agent do, and that they can be undone."""
    commands, init_asked, drafts = claude_settings.rules()
    unasked = [what for rule, what in ((commands, f"runs {TECHNICAL_NAME} commands"),
                                       (drafts, f"writes the drafts it hands {TECHNICAL_NAME}")) if rule in missing]
    said = ([f"your agent {' and '.join(unasked)} without asking you each time"] if unasked else []) \
        + ([f"Claude Code {'still ' if unasked else ''}asks you before `{TECHNICAL_NAME} init`"] if init_asked in missing else [])
    one = len(missing) == 1
    return (f"With {'this rule' if one else 'these rules'}, {', and '.join(said)}. "
            f"You can undo {'it' if one else 'them'} later.")


def _rules(rules: list[tuple[str, str]]) -> str:
    return "\n".join(f"  {kind:<6} {rule}" for kind, rule in rules)


def permit(allowed: bool | None) -> str:
    """Write the Claude Code rules missing when `allowed`, and say what was done and how to undo it; `allowed`
    None when they were not offered, from answers."""
    path = claude_settings.settings_file()
    try:
        missing = claude_settings.missing(path)
        if not missing:
            return f"Claude Code already lets agents run {TECHNICAL_NAME} ({short(path)})."
        if allowed:
            backup = claude_settings.add(path, missing)
            return (f"Added {len(missing)} rule{'s' if len(missing) > 1 else ''} to {short(path)}:\n{_rules(missing)}\n"
                    f"To undo, delete {'them' if len(missing) > 1 else 'it'}."
                    + (f" The file as it was is in {short(backup)}." if backup else ""))
    except InputError as error:
        return (f"{error}. To let agents run {TECHNICAL_NAME} without asking, add these rules to its permissions:\n"
                + _rules(list(claude_settings.rules())))
    if allowed is None:
        return f"Claude Code asks before each {TECHNICAL_NAME} command; `{TECHNICAL_NAME} init` at a terminal offers to change that."
    return f"Claude Code will ask before each {TECHNICAL_NAME} command. Run `{TECHNICAL_NAME} init` again to change that."


def governance(folder: Path, answers: Answers | None, settled: bool, revise: bool = False, note: str | None = None) -> str:
    """`cranepm governance <folder>`: write the folder's GOVERNANCE.md from an agent's answers and return what to
    tell the user; with answers not yet settled, the draft, and nothing written. With `revise`, the answers revise
    the GOVERNANCE.md the folder holds, or with none re-point the open tasks serving objectives it no longer holds,
    and `note` is the body of the revision's commit (cranepm/cli/revise.py)."""
    if note is not None and not revise:
        raise InputError("--note-file goes with --revise: a new GOVERNANCE.md is committed by onboarding, with its own note")
    if revise:  # with no answers, the file as it stands, and the open tasks serving objectives it no longer holds
        return revised(folder, answers, settled, note)
    if answers is None:
        raise InputError(NO_ANSWERS)
    folder = folder.expanduser().resolve()
    path = folder / "GOVERNANCE.md"
    if path.exists():
        raise InputError(f"{short(path)} {EXISTS}")
    draft = draft_from_answers(read_answers(answers), answers_where(answers))
    found = problems(draft)
    if found:
        raise InputError("the answers cannot be written:\n" + "\n".join(found))
    if not settled:
        return shown(draft) + "\n" + NOT_SETTLED + "\n"
    written = write(folder, draft)
    title = shlex.quote(f"title={' '.join(draft.title.split())}")
    return (f"wrote {short(written)}\n{trace(draft)}Next: add its project beneath its parent, and onboard the folder: "
            f"`{TECHNICAL_NAME} add project {title} governance={short(written)} category=<category> parent=<parent id>`, "
            f"then `{TECHNICAL_NAME} onboard {short(folder)} --project <id>`\n")
