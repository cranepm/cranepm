"""`cranepm init` (cranepm/cli/init.py): at a terminal it sets the machine up; from an agent's answers it makes
the data home with its root.

At a terminal init shows its three defaults behind one [Y/n], asks each on n, saves the settings, offers
Claude Code's three rules, and makes no data home. From settled answers it writes user.toml, the root's
GOVERNANCE.md, nodes.jsonl holding the root alone, the root's place with its marker, git with the data
home's pre-commit hook and a first commit, and the settings; every command runs on the empty tree it makes.
Every folder, settings file and git configuration is a scratch one; expected text is written by hand.
"""

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from cranepm import TECHNICAL_NAME
from cranepm.cli import claude_settings
from cranepm.cli.datahome import (DATA_KEY, GOVERNANCE_SKILL, NO_DATA_HOME_YET, WORKSPACE_KEY, ZONE_KEY, machine_zone,
                                  settings_path)
from cranepm.cli.hook import HOOK
from cranepm.cli.init import DEFAULT_FOLDER, ROOT_CATEGORY
from cranepm.cli.interview import GOVERNANCE_FILE, TRACE
from cranepm.cli.nodes import NODES_FILE
from cranepm.cli.onboard import AGENT_INSTRUCTIONS, AGENTS_FILE
from cranepm.cli.places import MARKER, marker_text
from cranepm.store.sqlite import SqliteRepository
from conftest import scratch_workspace_line
from datahome_builder import records

ROOT = Path(__file__).resolve().parents[2]

ANSWERS = {
    "title": "Coastal work",
    "human": "Ada",
    "timezone": "Europe/Berlin",
    "purpose": [{"slug": "know-the-coast", "text": "The coast is understood."}],
    "intent": [{"slug": "measure-and-model", "text": "Measure the coast and model it."}],
    "objectives": [{"slug": "models-hold", "text": "The models match the measurements.", "check": "the residuals stay small"}],
}
GOVERNANCE = """# Governance of Coastal work

## Purpose
- know-the-coast. The coast is understood.

## Intent
- measure-and-model. Measure the coast and model it.

## Objectives
- models-hold. The models match the measurements. Check: the residuals stay small.
"""


@pytest.fixture()
def git_env(tmp_path: Path) -> dict[str, str]:
    """git with a scratch global configuration naming a test identity, and no system one."""
    config = tmp_path / "gitconfig"
    config.write_text("[user]\n\tname = test\n\temail = test@example.invalid\n[init]\n\tdefaultBranch = main\n")
    return {**os.environ, "PYTHONPATH": str(ROOT / "src"), "GIT_CONFIG_GLOBAL": str(config), "GIT_CONFIG_NOSYSTEM": "1"}


def run(env: dict[str, str], *args: str | Path, cwd: Path = ROOT, stdin: str = "") -> subprocess.CompletedProcess[str]:
    return subprocess.run([sys.executable, "-m", "cranepm.cli.main", *map(str, args)], input=stdin,
                          capture_output=True, text=True, env=env, cwd=cwd)


def answers_file(folder: Path, answers: dict[str, object] = ANSWERS) -> Path:
    path = folder / "answers.json"
    path.write_text(json.dumps(answers))
    return path


def git(home: Path, env: dict[str, str], *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(["git", "-C", str(home), *args], capture_output=True, text=True, env=env)


@pytest.fixture()
def newcomer(isolated_settings: Path) -> Path:
    """A newcomer: no settings file; returns the folder their projects live under."""
    settings_path().unlink()
    return isolated_settings


def test_init_writes_the_data_home_with_its_root_committed_and_the_settings(
        newcomer: Path, git_env: dict[str, str], tmp_path: Path) -> None:
    home = newcomer / "plan"
    made = run(git_env, "init", home, "--answers", answers_file(tmp_path), "--settled")
    assert made.returncode == 0, made.stderr
    assert (home / GOVERNANCE_FILE).read_text() == GOVERNANCE
    [root] = records(home)
    assert {k: v for k, v in root.items() if k != "id"} == {
        "kind": "project", "title": "Coastal work", "governance": GOVERNANCE_FILE,  # relative to the data home
        "category": ROOT_CATEGORY, "places": ["plan"]}
    assert (home / MARKER).read_text() == marker_text(root["id"])
    assert (home / AGENTS_FILE).read_text() == AGENT_INSTRUCTIONS
    user = (home / "user.toml").read_text()
    assert 'name = "Ada"' in user and 'timezone = "Europe/Berlin"' in user and f'name = "{ROOT_CATEGORY}"' in user
    assert (home / ".git" / "hooks" / "pre-commit").read_text() == HOOK
    assert git(home, git_env, "status", "--porcelain").stdout == ""
    assert git(home, git_env, "log", "--format=%s").stdout == (
        f"chore({root['id']}): the data home and its root, Coastal work, written by {TECHNICAL_NAME} init\n")
    assert git(home, git_env, "log", "--format=%b").stdout == (  # the root's trace, kept out of GOVERNANCE.md
        f"{TRACE}\n- Intent measure-and-model pursues know-the-coast.\n- Objective models-hold shows measure-and-model.\n\n")
    assert settings_path().read_text() == (f'{DATA_KEY} = "{home.resolve()}"\n{WORKSPACE_KEY} = "{newcomer.resolve()}"\n'
                                           f'{ZONE_KEY} = "Europe/Berlin"\n')
    assert f"holding the root Coastal work ({root['id']})" in made.stdout   # the id the manual's steps take
    assert made.stdout.endswith(NEXT)



def test_under_the_home_folder_init_names_every_path_from_a_tilde_and_writes_them_in_full(
        newcomer: Path, git_env: dict[str, str], tmp_path: Path) -> None:
    user = newcomer.parent  # the scratch folders' parent, standing in for the home folder
    home, settings = newcomer / "plan", settings_path().resolve().relative_to(user.resolve())
    made = run({**git_env, "HOME": str(user)}, "init", home, "--answers", answers_file(tmp_path), "--settled")
    assert made.returncode == 0, made.stderr
    shown = f"~/{newcomer.name}/plan"
    assert made.stdout.startswith(f"wrote the data home {shown}: user.toml")
    assert f"Saved your settings in ~/{settings.as_posix()}.\n" in made.stdout
    assert str(user.resolve()) not in made.stdout
    assert settings_path().read_text().startswith(f'{DATA_KEY} = "{home.resolve()}"\n')  # the file keeps it in full
    machine = answers_file(tmp_path, {"timezone": "Europe/Berlin"})
    planned = run({**git_env, "HOME": str(user)}, "init", home, "--answers", machine)
    assert planned.stdout.startswith(f"{shown} holds a data home: init changes nothing in it"), planned.stderr
    joined = run({**git_env, "HOME": str(user)}, "init", home, "--answers", machine, "--settled")
    assert joined.stdout.startswith(f"the data home {shown} is unchanged\n"), joined.stderr

# What init prints last once the data home is made, written by hand: bring in each project, with the governance skill
# or by the manual's steps, at the package's Documentation address.
NEXT = f"""
Next: bring in your projects, one at a time, each beneath the root above. In Claude Code, type {GOVERNANCE_SKILL} in a project's folder; or follow Bring in a project, on the manual's Onboard a project page (https://docs.cranepm.org).
"""


def test_the_next_steps_name_no_commit_and_point_to_the_manuals_section() -> None:
    from cranepm.cli.init import next_steps
    assert next_steps() + "\n" == NEXT and "commit" not in NEXT
    assert "## Bring in a project" in (ROOT / "manual" / "onboard.md").read_text().splitlines()


def test_every_command_runs_on_the_empty_tree_init_makes(newcomer: Path, git_env: dict[str, str], tmp_path: Path) -> None:
    home = newcomer / "plan"
    assert run(git_env, "init", home, "--answers", answers_file(tmp_path), "--settled").returncode == 0
    db, root = tmp_path / "s.db", records(home)[0]["id"]
    loaded = run(git_env, "load", "--db", db)
    assert (loaded.returncode, loaded.stdout) == (0, f"loaded 1 project, 0 groups and 0 tasks into {db}\n")
    assert "places" not in loaded.stderr  # the root's place and marker agree with the disk
    here = run(git_env, "brief", "--here", "--db", db, cwd=home)
    assert f"\nPROJECT {root} · Coastal work · {ROOT_CATEGORY}\npart of: (top level)\nplaces: plan\n" in here.stdout  # after the line that its first schedule is provisional
    assert "state: 0% · 0 done · 0 open · 0 cancelled · finish none" in here.stdout
    for args in (("health",), ("find", "coastal"), ("export", "--out", tmp_path / "d.json")):
        result = run(git_env, *args, "--db", db)
        assert result.returncode == 0, (args, result.stderr)
    assert [p["name"] for p in json.loads((tmp_path / "d.json").read_text())["projects"]] == ["Coastal work"]


def test_a_root_given_a_scope_is_loaded_with_it(newcomer: Path, git_env: dict[str, str], tmp_path: Path) -> None:
    home, db = newcomer / "plan", tmp_path / "s.db"
    scoped = {**ANSWERS, "scope": {"in": ["The coast's science."], "open": ["Whether to take on the estuary."]}}
    made = run(git_env, "init", home, "--answers", json.dumps(scoped), "--settled")
    assert made.returncode == 0, made.stderr
    assert (home / GOVERNANCE_FILE).read_text() == GOVERNANCE + (
        "\n## Scope\n- The coast's science.\n\n### Open questions\n- Whether to take on the estuary.\n")
    assert run(git_env, "load", "--db", db).returncode == 0
    [root] = SqliteRepository(db).load_state().projects
    assert (root.scope_in, root.scope_open) == (("The coast's science.",), ("Whether to take on the estuary.",))


def test_the_hook_init_installs_guards_the_data_homes_commits(newcomer: Path, git_env: dict[str, str], tmp_path: Path) -> None:
    home = newcomer / "plan"
    assert run(git_env, "init", home, "--answers", answers_file(tmp_path), "--settled").returncode == 0
    broken = {**records(home)[0], "kind": "planet"}
    (home / NODES_FILE).write_text(json.dumps(broken) + "\n")
    git(home, git_env, "add", NODES_FILE)
    refused = git(home, git_env, "commit", "-m", "a broken node")
    assert refused.returncode != 0
    assert f"{TECHNICAL_NAME}: commit refused" in refused.stderr


def test_answers_not_settled_print_the_draft_and_write_nothing(newcomer: Path, git_env: dict[str, str], tmp_path: Path) -> None:
    home = newcomer / "plan"
    shown = run(git_env, "init", home, "--answers", answers_file(tmp_path))
    assert shown.returncode == 0, shown.stderr
    assert shown.stdout.startswith(f"The data home {home.resolve()}, for Ada, time zone Europe/Berlin, projects folder "
                                   f"{newcomer.resolve()}, with this root:\n\n{GOVERNANCE}")
    assert not home.exists() and not settings_path().exists()


def test_with_no_folder_given_the_data_home_is_its_default_in_this_folder(
        newcomer: Path, git_env: dict[str, str], tmp_path: Path) -> None:
    made = run(git_env, "init", "--answers", answers_file(tmp_path), "--settled", cwd=newcomer)
    assert made.returncode == 0, made.stderr
    assert records(newcomer / DEFAULT_FOLDER)[0]["places"] == [DEFAULT_FOLDER]


@pytest.mark.parametrize("home_folder", ["", "me"])
def test_run_in_the_home_folder_or_above_it_init_offers_no_workspace(
        home_folder: str, newcomer: Path, git_env: dict[str, str], tmp_path: Path) -> None:
    """A workspace holding the home folder would make every refresh search all of it for markers (82 s on a
    real home folder), so there init sets no workspace unless one is given."""
    env = {**git_env, "HOME": str((newcomer / home_folder).resolve())}
    home = newcomer / "plan"
    made = run(env, "init", home, "--answers", answers_file(tmp_path), "--settled")
    assert made.returncode == 0, made.stderr
    assert "places" not in records(home)[0] and not (home / MARKER).exists()
    assert f"{WORKSPACE_KEY} = " not in settings_path().read_text()
    assert f"{newcomer.resolve()} holds your home folder" in made.stdout


def test_settings_naming_another_data_home_are_kept_and_the_lines_printed(git_env: dict[str, str], isolated_settings: Path,
                                                                         tmp_path: Path) -> None:
    settings_path().write_text(f'{DATA_KEY} = "{tmp_path / "mine"}"\n' + scratch_workspace_line())
    before = settings_path().read_text()
    home = isolated_settings / "plan"
    made = run(git_env, "init", home, "--answers", answers_file(tmp_path), "--settled")
    assert made.returncode == 0, made.stderr
    assert settings_path().read_text() == before
    assert "name another data home, so they are unchanged" in made.stdout
    assert f'  {DATA_KEY} = "{home.resolve()}"\n' in made.stdout


def test_a_failed_first_commit_is_said_and_the_data_home_stands(newcomer: Path, git_env: dict[str, str],
                                                                tmp_path: Path) -> None:
    no_identity = tmp_path / "noidentity"
    no_identity.write_text("[user]\n\tuseConfigOnly = true\n")
    env = {**git_env, "GIT_CONFIG_GLOBAL": str(no_identity)}
    env = {k: v for k, v in env.items() if not k.startswith(("GIT_AUTHOR_", "GIT_COMMITTER_"))}
    home = newcomer / "plan"
    made = run(env, "init", home, "--answers", answers_file(tmp_path), "--settled")
    assert made.returncode == 0, made.stderr
    assert "warning: the first commit failed:" in made.stdout
    assert (home / GOVERNANCE_FILE).read_text() == GOVERNANCE


@pytest.mark.parametrize("where", ["holding", "source"])
def test_a_folder_holding_files_or_inside_the_source_tree_is_refused(where: str, git_env: dict[str, str],
                                                                      tmp_path: Path) -> None:
    folder = tmp_path / "holding" if where == "holding" else ROOT / "scratch-data-home"
    if where == "holding":
        folder.mkdir()
        (folder / "mine.txt").write_text("keep me\n")
    refused = run(git_env, "init", folder, "--answers", answers_file(tmp_path), "--settled")
    assert refused.returncode == 1
    assert ("already holds files" if where == "holding" else "inside CranePM's source tree") in refused.stderr
    assert (sorted(p.name for p in folder.iterdir()) == ["mine.txt"]) if where == "holding" else not folder.exists()


# A second machine: init on a data home it did not make, a clone of one, sets up the machine and changes
# nothing in the data home; every rerun changes nothing at all.

def machine(tmp_path: Path, name: str, env: dict[str, str]) -> tuple[dict[str, str], Path]:
    """A machine of its own: a home folder holding the folder the projects live under, and its data and cache;
    returns its env and that workspace."""
    home_folder = tmp_path / name
    (home_folder / "work").mkdir(parents=True)
    own = {key: value for key, value in env.items() if key not in ("XDG_DATA_HOME", "XDG_CACHE_HOME")}
    return {**own, "HOME": str(home_folder.resolve())}, (home_folder / "work").resolve()


def tree(folder: Path) -> dict[str, bytes]:
    """Every file under `folder` but git's own, by its path within it."""
    return {p.relative_to(folder).as_posix(): p.read_bytes() for p in sorted(folder.rglob("*"))
            if p.is_file() and ".git" not in p.relative_to(folder).parts}


@pytest.fixture()
def cloned(newcomer: Path, git_env: dict[str, str], tmp_path: Path) -> tuple[dict[str, str], Path]:
    """A data home made by init on one machine, cloned to the same place under a second machine's home folder,
    which has no settings yet; returns the second machine's env and the clone."""
    first, first_work = machine(tmp_path, "first", git_env)
    answers = answers_file(tmp_path, {**ANSWERS, "workspace": str(first_work)})  # the root's place is plans/mine
    made = run(first, "init", first_work / "plans" / "mine", "--answers", answers, "--settled")
    assert made.returncode == 0, made.stderr
    second, second_work = machine(tmp_path, "second", git_env)
    clone = second_work / "plans" / "mine"
    assert git(second_work, second, "clone", "-q", str(first_work / "plans" / "mine"), str(clone)).returncode == 0
    first_work.rename(first_work.parent / "elsewhere")  # the first machine's files are not on the second
    settings_path().unlink()
    return second, clone


def test_init_on_a_cloned_data_home_sets_up_this_machine_and_changes_nothing_in_it(
        cloned: tuple[dict[str, str], Path], tmp_path: Path) -> None:
    env, clone = cloned
    before, head = tree(clone), git(clone, env, "rev-parse", "HEAD").stdout
    made = run(env, "init", clone, stdin="\nn\n")  # the defaults, then no rules
    assert made.returncode == 0, made.stderr
    assert "  projects folder  ~/work " in made.stdout  # the folder the root's place is recorded in
    assert tree(clone) == before and git(clone, env, "rev-parse", "HEAD").stdout == head
    assert git(clone, env, "status", "--porcelain").stdout == ""
    assert (clone / ".git" / "hooks" / "pre-commit").read_text() == HOOK  # git clones no hook
    assert settings_path().read_text() == (f'{DATA_KEY} = "{clone}"\n{WORKSPACE_KEY} = "{clone.parent.parent}"\n'
                                           f'{ZONE_KEY} = "{machine_zone()}"\n')  # the workspace from the root's place
    loaded = run(env, "load", "--db", tmp_path / "s.db")
    assert loaded.returncode == 0, loaded.stderr  # the root's governance pointer resolves here too
    assert "places" not in loaded.stderr
    again = run(env, "init", clone, stdin="\nn\n")
    assert again.returncode == 0, again.stderr
    assert tree(clone) == before and git(clone, env, "status", "--porcelain").stdout == ""
    assert "already say this" in again.stdout and "is already installed" in again.stdout
    assert again.stdout.endswith("This machine is set up for the plan in ~/work/plans/mine.\n")


# A clone at another place under the home folder than the one it was made in loads: the root's pointer is
# relative to the data home.
def test_a_clone_at_another_place_under_the_home_folder_loads(newcomer: Path, git_env: dict[str, str],
                                                               tmp_path: Path) -> None:
    first, first_work = machine(tmp_path, "first", git_env)
    made = run(first, "init", first_work / "plans" / "mine", "--answers",
               answers_file(tmp_path, {**ANSWERS, "workspace": str(first_work)}), "--settled")
    assert made.returncode == 0, made.stderr
    first_work.rename(first_work.parent / "moved")  # the place it was made in holds nothing now
    clone = first_work.parent / "elsewhere" / "deep" / "mine"
    assert git(first_work.parent, first, "clone", "-q", str(first_work.parent / "moved" / "plans" / "mine"),
               str(clone)).returncode == 0
    settings_path().unlink()
    set_up = run(first, "init", clone, stdin="\nn\n")  # the defaults, then no rules
    assert set_up.returncode == 0 and "does not load" not in set_up.stdout, set_up.stdout + set_up.stderr
    loaded = run(first, "load", "--db", tmp_path / "s.db")
    assert loaded.returncode == 0, loaded.stderr


# A data home made when the root's pointer named its GOVERNANCE.md by the home folder: on a clone elsewhere, init
# names the edit that points to it relative to the data home, and once made the clone and the original both load.
def test_on_a_clone_of_an_older_data_home_init_names_the_edit_that_both_places_load_by(
        newcomer: Path, git_env: dict[str, str], tmp_path: Path) -> None:
    first, first_work = machine(tmp_path, "first", git_env)
    original = first_work / "plans" / "mine"
    assert run(first, "init", original, "--answers", answers_file(tmp_path, {**ANSWERS, "workspace": str(first_work)}),
               "--settled").returncode == 0
    [root] = records(original)
    older = run(first, "edit", root["id"], "governance=~/work/plans/mine/GOVERNANCE.md")
    assert older.returncode == 0, older.stderr
    second, second_work = machine(tmp_path, "second", git_env)
    clone = second_work / "elsewhere" / "mine"
    assert git(second_work, second, "clone", "-q", str(original), str(clone)).returncode == 0
    settings_path().unlink()
    set_up = run(second, "init", clone, stdin="\nn\n")  # the defaults, then no rules
    edit = f"{TECHNICAL_NAME} edit {root['id']} governance={GOVERNANCE_FILE}"
    assert set_up.returncode == 0 and f"`{edit}`" in set_up.stdout, set_up.stdout + set_up.stderr
    assert run(second, "load", "--db", tmp_path / "s.db").returncode == 1
    assert run(second, *edit.split()[1:]).returncode == 0
    loaded = run(second, "load", "--db", tmp_path / "s.db")
    assert loaded.returncode == 0, loaded.stderr
    assert git(original, first, "pull", "-q", str(clone), "main").returncode == 0
    back = run(first, "load", "--data-home", original, "--db", tmp_path / "o.db")
    assert back.returncode == 0, back.stderr
    assert edit not in run(second, "init", clone, stdin="\nn\n").stdout  # nothing left to change


def test_from_answers_init_on_a_data_home_writes_only_once_settled(
        cloned: tuple[dict[str, str], Path], tmp_path: Path) -> None:
    env, clone = cloned
    answers = answers_file(tmp_path, {"timezone": "Europe/Berlin"})
    shown = run(env, "init", clone, "--answers", answers)
    assert shown.returncode == 0, shown.stderr
    assert "Nothing is written" in shown.stdout and not settings_path().exists()
    assert not (clone / ".git" / "hooks" / "pre-commit").exists()
    made = run(env, "init", clone, "--answers", answers, "--settled")
    assert made.returncode == 0, made.stderr
    assert f'{ZONE_KEY} = "Europe/Berlin"\n' in settings_path().read_text()
    assert not claude_settings.settings_file().exists()  # only a yes at a terminal writes the permission
    assert f"`{TECHNICAL_NAME} init` at a terminal offers to change that" in made.stdout
    drafted = run(env, "init", clone, "--answers", answers_file(tmp_path), "--settled")
    assert drafted.returncode == 1 and "unknown answer(s)" in drafted.stderr  # the root's governance is the data home's


# At a terminal: init shows the three defaults behind one [Y/n], asks each on n, saves the settings, offers Claude
# Code's three rules and makes no data home; the agent's answers then make it where the settings say.

def defaults_shown(home: Path, workspace: str, zone: str) -> str:
    width = max(len(str(home)), len(workspace), len(zone))
    return (f"Set up CranePM on this machine.\n\n"
            f"  data home        {str(home):<{width}}  the folder for your plan\n"
            f"  projects folder  {workspace:<{width}}  where your projects live\n"
            f"  time zone        {zone}\n\nUse these? [Y/n] ")


def with_agent(start: str, plugin: bool = False) -> str:
    install = ("" if plugin else
               f"  1. Install CranePM's plugin for Claude Code:\n"
               f"     claude plugin marketplace add {TECHNICAL_NAME}/{TECHNICAL_NAME}\n"
               f"     claude plugin install {TECHNICAL_NAME}@{TECHNICAL_NAME}\n")
    first = 1 if plugin else 2
    return (f"Next:\n{install}"
            f"  {first}. Start Claude Code in your projects folder:\n     {start}\n"
            f"  {first + 1}. Type {GOVERNANCE_SKILL}. Your agent reads your projects, asks what your work is for, and "
            "makes your plan.\n")


def test_at_a_terminal_init_saves_its_three_defaults_and_makes_no_data_home(newcomer: Path, git_env: dict[str, str]) -> None:
    made = run(git_env, "init", stdin="\nn\n", cwd=newcomer)  # the defaults, then no rules
    assert made.returncode == 0, made.stderr
    home, work, zone = (newcomer / DEFAULT_FOLDER).resolve(), newcomer.resolve(), machine_zone()
    assert made.stdout.startswith(defaults_shown(home, str(work), zone))
    assert settings_path().read_text() == f'{DATA_KEY} = "{home}"\n{WORKSPACE_KEY} = "{work}"\n{ZONE_KEY} = "{zone}"\n'
    assert not home.exists()
    assert made.stdout.endswith(f"Claude Code will ask before each {TECHNICAL_NAME} command. Run `{TECHNICAL_NAME} init` "
                                f"again to change that.\n\n" + with_agent(f"cd {work} && claude"))
    again = run(git_env, "init", stdin="\nn\n", cwd=newcomer)  # the settings now give the defaults
    assert again.returncode == 0, again.stderr
    assert f"Your settings in {settings_path()} already say this." in again.stdout


def test_on_n_init_asks_each_default_and_enter_keeps_it(newcomer: Path, git_env: dict[str, str]) -> None:
    other = newcomer / "plans" / "mine"
    lines = ["n", str(other), "", "Mars/Base", "Europe/Berlin", "n"]  # a new data home, its folder kept, a zone retried
    made = run(git_env, "init", stdin="\n".join(lines) + "\n", cwd=newcomer)
    assert made.returncode == 0, made.stderr
    assert (f"Data home [{(newcomer / DEFAULT_FOLDER).resolve()}]: Projects folder [{other.parent.resolve()}]: "
            "Time zone [") in made.stdout  # the projects folder offered follows the data home given
    assert "Mars/Base is not a time zone. Try one like Europe/Berlin.\n" in made.stdout
    assert settings_path().read_text() == (f'{DATA_KEY} = "{other.resolve()}"\n{WORKSPACE_KEY} = "{other.parent.resolve()}"\n'
                                           f'{ZONE_KEY} = "Europe/Berlin"\n')
    kept = run(git_env, "init", stdin="n\n\n\n\nn\n", cwd=newcomer)  # every default kept, then no rules
    assert kept.returncode == 0, kept.stderr
    assert f"Your settings in {settings_path()} already say this." in kept.stdout


def test_a_stop_at_a_terminal_writes_nothing(newcomer: Path, git_env: dict[str, str]) -> None:
    for typed in ("", "\n"):  # before the defaults are settled, and before the rules are
        stopped = run(git_env, "init", stdin=typed, cwd=newcomer)
        assert stopped.returncode == 1
        assert stopped.stderr == f"\n{TECHNICAL_NAME} init: stopped; nothing was written\n"
        assert not settings_path().exists() and not claude_settings.settings_file().exists()


def test_in_the_home_folder_init_offers_no_projects_folder(newcomer: Path, git_env: dict[str, str]) -> None:
    env = {**git_env, "HOME": str(newcomer.resolve())}
    made = run(env, "init", newcomer / "plan", stdin="\nn\n", cwd=newcomer)  # the defaults, then no rules
    assert made.returncode == 0, made.stderr
    assert made.stdout.startswith(defaults_shown(Path("~/plan"), "(none)", machine_zone()))
    assert f"{WORKSPACE_KEY} = " not in settings_path().read_text()
    assert made.stdout.endswith(with_agent("claude"))


def test_after_init_at_a_terminal_the_agents_answers_make_the_data_home_the_settings_name(
        newcomer: Path, git_env: dict[str, str], tmp_path: Path) -> None:
    other = (newcomer / "plans" / "mine").resolve()
    set_up = run(git_env, "init", stdin="\n".join(["n", str(other), "", "Asia/Tokyo", "n"]) + "\n", cwd=newcomer)
    assert set_up.returncode == 0, set_up.stderr
    db = tmp_path / "s.db"
    not_yet = run(git_env, "load", "--db", db)  # what the governance skill reads to know there is no data home
    assert not_yet.returncode == 1
    assert not_yet.stderr == (f"{TECHNICAL_NAME}: error: {NO_DATA_HOME_YET} {other}: in Claude Code, type {GOVERNANCE_SKILL} "
                              "to make it\n")
    governance_only = {key: value for key, value in ANSWERS.items() if key not in ("human", "timezone")}
    made = run(git_env, "init", "--answers", answers_file(tmp_path, governance_only), "--settled")  # in the source tree
    assert made.returncode == 0, made.stderr
    [root] = records(other)
    assert root["places"] == ["mine"]  # under the projects folder init offered, plans
    assert 'timezone = "Asia/Tokyo"' in (other / "user.toml").read_text()
    assert f"Your settings in {settings_path()} already say this." in made.stdout
    assert git(other, git_env, "log", "--format=%b").stdout.startswith(TRACE)
    loaded = run(git_env, "load", "--db", db)
    assert loaded.returncode == 0, loaded.stderr


# Claude Code's permission for cranepm's commands: every command allowed, init still asked, since it grants them,
# and the drafts an agent hands cranepm written without asking in their folder alone.

def test_the_rules_allow_every_command_ask_for_init_and_allow_writing_drafts(scratch_cache: Path) -> None:
    cache = scratch_cache.resolve()  # a scratch folder outside the home folder
    assert claude_settings.rules() == (("allow", f"Bash({TECHNICAL_NAME} *)"), ("ask", f"Bash({TECHNICAL_NAME} init *)"),
                                       ("allow", f"Edit(/{cache}/{TECHNICAL_NAME}/drafts/**)"))
    assert claude_settings.rule_path(Path.home() / ".cache" / "x") == "~/.cache/x"


def test_a_yes_backs_up_the_file_and_adds_only_the_three_rules(newcomer: Path, git_env: dict[str, str]) -> None:
    path = claude_settings.settings_file()
    assert str(path).startswith(os.environ["CLAUDE_CONFIG_DIR"])  # a scratch file, never the user's own
    path.parent.mkdir(parents=True, exist_ok=True)
    mine = {"model": "x", "permissions": {"allow": ["Bash(ls *)"], "deny": ["Bash(rm *)"]},
            "enabledPlugins": {f"{TECHNICAL_NAME}@{TECHNICAL_NAME}": True}}
    original = json.dumps(mine)
    path.write_text(original)
    made = run(git_env, "init", stdin="\ny\n", cwd=newcomer)
    assert made.returncode == 0, made.stderr
    allow, ask, drafts = (rule for _, rule in claude_settings.rules())
    assert json.loads(path.read_text()) == {**mine, "permissions": {"allow": ["Bash(ls *)", allow, drafts],
                                                                    "deny": ["Bash(rm *)"], "ask": [ask]}}
    backup = path.with_name(path.name + claude_settings.BACKUP_SUFFIX)
    assert backup.read_text() == original
    assert (f"Added 3 rules to {path}:\n  allow  {allow}\n  ask    {ask}\n  allow  {drafts}\nTo undo, delete them. The file as it was is "
            f"in {backup}.\n") in made.stdout
    assert made.stdout.endswith(with_agent(f"cd {newcomer.resolve()} && claude", plugin=True))  # the plugin is on
    again = run(git_env, "init", stdin="\n", cwd=newcomer)  # nothing is asked, since nothing is missing
    assert again.returncode == 0, again.stderr
    assert json.loads(path.read_text())["permissions"]["ask"] == [ask] and backup.read_text() == original
    assert f"Claude Code already lets agents run {TECHNICAL_NAME} ({path})." in again.stdout


def test_enter_adds_the_rules_after_a_line_saying_what_they_do(newcomer: Path, git_env: dict[str, str]) -> None:
    made = run(git_env, "init", stdin="\n\n", cwd=newcomer)  # the defaults, then Enter at the rules
    assert made.returncode == 0, made.stderr
    allow, ask, drafts = (rule for _, rule in claude_settings.rules())
    assert json.loads(claude_settings.settings_file().read_text()) == {"permissions": {"allow": [allow, drafts], "ask": [ask]}}
    assert (f"Use these? [Y/n] \nWith these rules, your agent runs {TECHNICAL_NAME} commands and writes the drafts it "
            f"hands {TECHNICAL_NAME} without asking you each time, and Claude Code still asks you before `{TECHNICAL_NAME} "
            "init`. You can undo them later.\nAdd them to Claude Code? [Y/n] ") in made.stdout


def test_a_set_up_machine_is_offered_the_one_rule_its_settings_lack(
        newcomer: Path, git_env: dict[str, str], tmp_path: Path) -> None:
    """A machine set up before the drafts rule existed: a data home, and the other two rules."""
    made = run(git_env, "init", newcomer / "plan", "--answers", answers_file(tmp_path), "--settled")
    assert made.returncode == 0, made.stderr
    (_, allow), (_, ask), (_, drafts) = claude_settings.rules()
    path = claude_settings.settings_file()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"permissions": {"allow": [allow], "ask": [ask]}}))
    again = run(git_env, "init", stdin="\n\n", cwd=newcomer)  # the defaults the settings give, then Enter at the rule
    assert again.returncode == 0, again.stderr
    assert json.loads(path.read_text()) == {"permissions": {"allow": [allow, drafts], "ask": [ask]}}
    assert (f"\nWith this rule, your agent writes the drafts it hands {TECHNICAL_NAME} without asking you each time. You "
            "can undo it later.\nAdd it to Claude Code? [Y/n] ") in again.stdout
    assert f"Added 1 rule to {path}:\n  allow  {drafts}\nTo undo, delete it." in again.stdout
    assert allow not in again.stdout and ask not in again.stdout  # nothing said of the rules already there


def test_a_yes_with_no_file_names_no_backup(newcomer: Path, git_env: dict[str, str]) -> None:
    made = run(git_env, "init", stdin="\ny\n", cwd=newcomer)
    assert made.returncode == 0, made.stderr
    path = claude_settings.settings_file()
    allow, ask, drafts = (rule for _, rule in claude_settings.rules())
    assert json.loads(path.read_text()) == {"permissions": {"allow": [allow, drafts], "ask": [ask]}}
    assert "To undo, delete them.\n" in made.stdout and not path.with_name(path.name + claude_settings.BACKUP_SUFFIX).exists()


def test_an_unreadable_file_is_left_as_it_was_and_said(cloned: tuple[dict[str, str], Path]) -> None:
    env, clone = cloned
    path = claude_settings.settings_file()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("{ not json")
    unreadable = run(env, "init", clone, stdin="\n")  # the defaults; the rules are not offered
    assert unreadable.returncode == 0, unreadable.stderr
    assert path.read_text() == "{ not json" and "cannot be read as JSON" in unreadable.stdout
    assert all(rule in unreadable.stdout for _, rule in claude_settings.rules())
