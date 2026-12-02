"""`cranepm check-commit` and `cranepm onboard`, on temporary repositories, roots and data homes only.

The commit convention's checker accepts valid messages and rejects each invalid one with its
reason; each invalid message is a planted error the check must catch. Onboarding writes
the marker, the place in the project's node in nodes.jsonl and, in a repository, the hook, the template, the git
setting and one agent-instructions line, rewriting an earlier form of that line in place; a dry
run lists exactly those changes and changes nothing; a second run changes nothing; and a real `git commit` with a bad message is rejected
by the installed hook. After onboarding, the places check reports nothing of the new place:
the two records of the link agree. Onboarding then commits what it wrote in the place, with the governance
the project is brought in with, as CranePM's own record of the project, `chore(<project id>): ...`, which
the hook it installed accepts and the post-commit hook reads as work on no task; the commit holds
onboarding's lines alone, keeps the person's changes uncommitted, makes a repository's first commit,
and, refused by the place's own hook, keeps the files and says why. The check reads the task ids from the data home's nodes.jsonl,
never the store: a valid commit passes while the store is absent or unreadable, and while a node
breaks the node schema; an unknown id, a missing data home and an unreadable nodes.jsonl are
refused, each naming its reason.
"""

import hashlib
import json
import os
import sqlite3
import subprocess
import sys
from pathlib import Path

import pytest

from cranepm import TECHNICAL_NAME
from cranepm.cli.commits import COMMIT_TYPES, TASK_STATUS_VALUES, check_message, commit_template
from cranepm.cli.drafts import drafts_folder
from cranepm.cli.datahome import DATA_KEY, GOVERNANCE_SKILL, NO_DATA_HOME_YET, WORKSPACE_KEY, settings_path
from cranepm.cli.places import MARKER
from cranepm.cli.onboard import AGENT_INSTRUCTIONS, AGENT_LINE, GOVERNANCE_IMPORT, HOOK, POST_HOOK, TEMPLATE_NAME, OnboardError, apply_changes, foreign_hooks, planned_changes
from conftest import scratch_workspace_line
from datahome_builder import point_governance, records, update_node, write_data_home
from scratch_governance import PAPER, TALK, fixture_home

MARKED_BEFORE = ".cpm"  # the marker's name before the rename, literal, as places marked then hold it

ROOT = Path(__file__).resolve().parents[2]
FIXTURE_HOME = fixture_home()
KNOWN = {"kvksfbxw", "vzqq7f7r"}
GIT_ENV = {"GIT_AUTHOR_NAME": "test", "GIT_AUTHOR_EMAIL": "test@example.invalid",
           "GIT_COMMITTER_NAME": "test", "GIT_COMMITTER_EMAIL": "test@example.invalid"}


# Valid messages pass.
@pytest.mark.parametrize("message", [
    "feat(kvksfbxw): add the composition map\n",
    "feat(kvksfbxw)!: drop the old export format\n",
    "paper(vzqq7f7r): draft the results section\n\nWhy it matters.\n",
    "analysis(kvksfbxw): rerun the classification\n\nTask-Status: done\n",
    "chore(kvksfbxw): drop the old export\n\nTask-Status: cancelled\n",
    "fix(vzqq7f7r): correct a label\n# Please enter the commit message for your changes.\n",
    "Merge branch 'main' into topic\n",
    "fixup! feat(kvksfbxw): add the composition map\n",
    'Revert "feat(kvksfbxw): add the composition map"\n',
])
def test_d3_valid_messages_pass(message: str) -> None:
    assert check_message(message, KNOWN) == []


def test_d3_the_template_passes_once_a_subject_is_written() -> None:
    assert check_message("feat(kvksfbxw): x\n" + commit_template(), KNOWN) == []
    assert check_message(commit_template(), KNOWN) == ["the message is empty"]


# Each invalid message is a planted error, rejected with its reason.
@pytest.mark.parametrize(("message", "reason"), [
    ("", "the message is empty"),
    ("add the composition map\n", "is not '<type>(<id>): <summary>'"),
    ("feat!(kvksfbxw): add it\n", "is not '<type>(<id>): <summary>'"),
    ("feat(kvksfbxw)!add it\n", "is not '<type>(<id>): <summary>'"),
    ("feat(kvksfbxw)!!: add it\n", "is not '<type>(<id>): <summary>'"),
    ("feat(kvksfbxw) !: add it\n", "is not '<type>(<id>): <summary>'"),
    ("feature(kvksfbxw): add it\n", "unknown type 'feature'"),
    ("feat(zzzzzzzz): add it\n", "unknown task id 'zzzzzzzz'"),
    ("feat(kvksfbxw): \n", "the summary after"),
    ("feat(kvksfbxw): add it\n\nTask-Status: finished\n", "Task-Status 'finished' is not one of"),
    ("feat(kvksfbxw): add it\n\ntask-status: done\n", "write the trailer key as 'Task-Status'"),
    ("feat(kvksfbxw): add it\n\nTask-Status: cancelled\nTask-Status: done\n", "more than one Task-Status trailer"),
    ("feat(kvksfbxw): add it\n\nTask-Status: progress\n", "Task-Status 'progress' is not one of: done, cancelled, unchanged"),
])
def test_d3_invalid_messages_are_rejected_with_their_reason(message: str, reason: str) -> None:
    reasons = check_message(message, KNOWN)
    assert any(reason in r for r in reasons), reasons


def test_d3_the_closed_lists_are_the_spec_and_plan_values() -> None:
    assert TASK_STATUS_VALUES == ("done", "cancelled", "unchanged")
    assert {"feat", "fix", "docs", "paper", "analysis", "data"} <= set(COMMIT_TYPES)


def git(repo: Path, *args: str, env: dict[str, str] | None = None) -> subprocess.CompletedProcess[str]:
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True,
                          env={**os.environ, **GIT_ENV, **(env or {})})


@pytest.fixture()
def repo(tmp_path: Path) -> Path:
    path = tmp_path / "work"
    path.mkdir()
    assert git(path, "init", "-q", "-b", "main").returncode == 0
    (path / "README.md").write_text("work\n")
    git(path, "add", "README.md")
    assert git(path, "commit", "-q", "-m", "chore(kvksfbxw): start").returncode == 0
    return path


def snapshot(repo: Path) -> dict[str, str]:
    """Every file under the work tree and its git directory, with a hash of its contents."""
    return {str(p.relative_to(repo)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(repo.rglob("*")) if p.is_file() and "objects" not in p.parts}


@pytest.fixture()
def home(tmp_path: Path) -> Path:
    """The fixture as a data home, named in the settings with the workspace `tmp_path`, which holds `repo`."""
    built = write_data_home(tmp_path / "data")
    settings_path().write_text(f'{DATA_KEY} = "{built}"\n{WORKSPACE_KEY} = "{tmp_path}"\n')
    return built


PLACE_SUBJECT = f"chore({PAPER}): onboarded, Fixture paper"  # CranePM's own record of the fixture's paper in a place


# What onboarding plans, in a repository without CLAUDE.md.
def test_d4_plan_lists_exactly_the_eight_changes(repo: Path, home: Path, tmp_path: Path) -> None:
    descriptions = [c.description for c in planned_changes(repo, PAPER, tmp_path, home)]
    git_dir = (repo / ".git").resolve()
    assert descriptions == [
        f"write the marker {repo.resolve() / MARKER}",
        f"add the place work to project {PAPER} in {home / 'nodes.jsonl'}",
        f"write the commit-msg hook {git_dir / 'hooks' / 'commit-msg'}",
        f"write the post-commit hook {git_dir / 'hooks' / 'post-commit'}",
        f"write the commit template {git_dir / TEMPLATE_NAME}",
        f"set git config commit.template {git_dir / TEMPLATE_NAME}",
        f"create {repo.resolve() / 'AGENTS.md'}: {AGENT_LINE}",
        f"commit {MARKER}, AGENTS.md in {repo.resolve()} as {PLACE_SUBJECT}",
    ]


@pytest.mark.parametrize("name", ["commit-msg", "post-commit"])
def test_d4_a_foreign_hook_is_never_overwritten(repo: Path, home: Path, tmp_path: Path, name: str) -> None:
    # The plan lists every change, the hook's in place of the one there; making it is refused, naming the hook.
    hook = repo / ".git" / "hooks" / name
    hook.write_text("#!/bin/sh\nexit 0\n")
    changes = planned_changes(repo, PAPER, tmp_path, home)
    assert len(changes) == 8
    assert [c.description for c in changes if c.foreign] == [
        f"write the {name} hook {hook.resolve()}, once the hook there, which {TECHNICAL_NAME} onboard did not write, "
        "is moved aside"]
    assert foreign_hooks(changes) == [f"{hook.resolve()} exists and was not written by {TECHNICAL_NAME} onboard; move it "
                                      "aside, then onboard the folder"]
    before, nodes = snapshot(repo), (home / "nodes.jsonl").read_text()
    with pytest.raises(OnboardError, match=f"was not written by {TECHNICAL_NAME} onboard"):
        apply_changes(changes)
    assert snapshot(repo) == before and (home / "nodes.jsonl").read_text() == nodes


def test_a_plain_folder_gets_only_its_marker_and_place(home: Path, tmp_path: Path) -> None:
    folder = tmp_path / "notes" / "fx"
    folder.mkdir(parents=True)
    descriptions = [c.description for c in planned_changes(folder, PAPER, tmp_path, home)]
    assert descriptions == [f"write the marker {folder.resolve() / MARKER}",
                            f"add the place notes/fx to project {PAPER} in {home / 'nodes.jsonl'}"]


def test_a_place_marked_under_the_old_name_has_its_marker_moved(home: Path, tmp_path: Path) -> None:
    folder = tmp_path / "notes" / "fx"
    folder.mkdir(parents=True)
    (folder / MARKED_BEFORE).write_text(f'project = "{PAPER}"\n')
    changes = planned_changes(folder, PAPER, tmp_path, home)
    assert changes[0].description == f"move the marker {folder.resolve() / MARKED_BEFORE} to {folder.resolve() / MARKER}"
    apply_changes(changes)
    assert (folder / MARKER).read_text() == f'project = "{PAPER}"\n' and not (folder / MARKED_BEFORE).exists()
    assert planned_changes(folder, PAPER, tmp_path, home) == []


def test_a_place_marked_under_the_old_name_for_another_project_is_refused(home: Path, tmp_path: Path) -> None:
    folder = tmp_path / "talks" / "tk"
    folder.mkdir(parents=True)
    (folder / MARKED_BEFORE).write_text(f'project = "{TALK}"\n')
    with pytest.raises(OnboardError, match=f"{MARKED_BEFORE} names project {TALK}; a place belongs to one project"):
        planned_changes(folder, PAPER, tmp_path, home)


def test_a_folder_outside_the_workspace_is_refused(home: Path, tmp_path: Path) -> None:
    outside = tmp_path.parent / f"{tmp_path.name}-outside"
    outside.mkdir()
    with pytest.raises(OnboardError, match="is not under the workspace"):
        planned_changes(outside, PAPER, tmp_path, home)


def test_with_no_workspace_set_onboarding_is_refused_naming_the_setting(home: Path, tmp_path: Path) -> None:
    folder = tmp_path / "notes" / "fx"
    folder.mkdir(parents=True)
    with pytest.raises(OnboardError, match=f"no workspace is set: set {WORKSPACE_KEY}"):
        planned_changes(folder, PAPER, None, home)


def test_a_folder_marked_for_another_project_is_refused(home: Path, tmp_path: Path) -> None:
    folder = tmp_path / "talks" / "tk"
    folder.mkdir(parents=True)
    (folder / MARKER).write_text(f'project = "{TALK}"\n')
    with pytest.raises(OnboardError, match=f"names project {TALK}; a place belongs to one project"):
        planned_changes(folder, PAPER, tmp_path, home)


def cranepm_env(tmp_path: Path) -> dict[str, str]:
    """A `cranepm` on PATH running this checkout, a data directory whose store holds the fixture, and
    settings naming the fixture as the data home and `tmp_path` as the workspace."""
    home = write_data_home(tmp_path / "data")
    settings_path().write_text(f'{DATA_KEY} = "{home}"\n{WORKSPACE_KEY} = "{tmp_path}"\n')
    shim = tmp_path / "bin"
    shim.mkdir(exist_ok=True)
    (shim / TECHNICAL_NAME).write_text(f'#!/bin/sh\nexec "{sys.executable}" -m cranepm.cli.main "$@"\n')
    (shim / TECHNICAL_NAME).chmod(0o755)
    env = {**os.environ, **GIT_ENV, "PATH": f"{shim}{os.pathsep}{os.environ['PATH']}",
           "XDG_DATA_HOME": str(tmp_path / "data"), "PYTHONPATH": str(ROOT / "src")}
    loaded = subprocess.run([sys.executable, "-m", "cranepm.cli.main", "load", "--data-home", str(FIXTURE_HOME)],
                            capture_output=True, text=True, env=env, cwd=ROOT)
    assert loaded.returncode == 0, loaded.stderr
    return env


def cranepm(env: dict[str, str], *args: str | Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run([TECHNICAL_NAME, *map(str, args)], capture_output=True, text=True, env=env, cwd=ROOT)


def test_d4_dry_run_lists_the_changes_and_changes_nothing(repo: Path, tmp_path: Path) -> None:
    env = cranepm_env(tmp_path)
    before = snapshot(repo)
    project_file = tmp_path / "data" / "nodes.jsonl"
    before_file = project_file.read_text()
    result = cranepm(env, "onboard", repo, "--project", PAPER, "--dry-run")
    assert result.returncode == 0, result.stderr
    assert [line.split(" ", 2)[1] for line in result.stdout.splitlines()] == [
        "write", "add", "write", "write", "write", "set", "create", "commit"]
    assert project_file.read_text() == before_file
    assert all(line.startswith("would ") for line in result.stdout.splitlines())
    assert snapshot(repo) == before
    assert git(repo, "config", "--local", "--get", "commit.template").stdout == ""


def test_the_dry_run_lists_every_change_then_names_each_hook_onboard_did_not_write(repo: Path, tmp_path: Path) -> None:
    env = cranepm_env(tmp_path)
    hooks = repo / ".git" / "hooks"
    for name in ("commit-msg", "post-commit"):
        (hooks / name).write_text("#!/bin/sh\nexit 0\n")
    before, nodes = snapshot(repo), (tmp_path / "data" / "nodes.jsonl").read_text()
    dry = cranepm(env, "onboard", repo, "--project", PAPER, "--dry-run")
    assert dry.returncode == 1
    assert [line.split(" ", 2)[1] for line in dry.stdout.splitlines()] == [
        "write", "add", "write", "write", "write", "set", "create", "commit"]
    assert [line for line in dry.stderr.splitlines() if ": warning: " not in line] == [
        f"{TECHNICAL_NAME}: error: {(hooks / name).resolve()} exists and was not written by {TECHNICAL_NAME} onboard; "
        "move it aside, then onboard the folder" for name in ("commit-msg", "post-commit")]
    refused = cranepm(env, "onboard", repo, "--project", PAPER)
    assert refused.returncode == 1 and refused.stderr == dry.stderr and refused.stdout == ""
    assert snapshot(repo) == before and (tmp_path / "data" / "nodes.jsonl").read_text() == nodes
    for name in ("commit-msg", "post-commit"):   # moved aside, onboarding goes on and its hooks take their place
        (hooks / name).rename(hooks / f"{name}.mine")
    assert cranepm(env, "onboard", repo, "--project", PAPER).returncode == 0
    assert (hooks / "commit-msg").read_text() == HOOK and (hooks / "post-commit").read_text() == POST_HOOK


def test_d4_onboarding_then_a_second_run_changes_nothing(repo: Path, tmp_path: Path) -> None:
    env = cranepm_env(tmp_path)
    (repo / "CLAUDE.md").write_text("# Work\n")
    git(repo, "add", "CLAUDE.md")
    git(repo, "commit", "-q", "-m", "docs(kvksfbxw): add instructions")
    first = cranepm(env, "onboard", repo, "--project", PAPER)
    assert first.returncode == 0, first.stderr
    hook = repo / ".git" / "hooks" / "commit-msg"
    assert hook.read_text() == HOOK and os.access(hook, os.X_OK)
    post = repo / ".git" / "hooks" / "post-commit"
    assert post.read_text() == POST_HOOK and os.access(post, os.X_OK)
    template = (repo / ".git" / TEMPLATE_NAME).resolve()
    assert template.read_text() == commit_template()
    assert git(repo, "config", "--local", "--get", "commit.template").stdout.strip() == str(template)
    assert (repo / "CLAUDE.md").read_text() == "# Work\n\n" + AGENT_LINE + "\n"
    assert not (repo / "AGENTS.md").exists()
    assert (repo / MARKER).read_text() == f'project = "{PAPER}"\n'
    assert git(repo, "status", "--porcelain").stdout == ""   # onboarding committed what it wrote
    assert git(repo, "show", "--name-only", "--format=%s", "HEAD").stdout == f"{PLACE_SUBJECT}\n\n{MARKER}\nCLAUDE.md\n"
    project_file = tmp_path / "data" / "nodes.jsonl"
    # The place is added to the project's node, and every other line of nodes.jsonl is as it was.
    before_lines = (FIXTURE_HOME / "nodes.jsonl").read_text().splitlines()
    after_lines = project_file.read_text().splitlines()
    changed = [line for line in after_lines if line not in before_lines]
    assert [json.loads(line) for line in changed] == [
        {**json.loads(next(line for line in before_lines if json.loads(line)["id"] == PAPER)), "places": ["work"]}]
    assert [line for line in before_lines if line not in after_lines] == [
        next(line for line in before_lines if json.loads(line)["id"] == PAPER)]
    after_first = snapshot(repo), project_file.read_text()
    second = cranepm(env, "onboard", repo, "--project", PAPER)
    assert second.returncode == 0 and second.stdout == f"{repo} is already onboarded\n"
    assert (snapshot(repo), project_file.read_text()) == after_first


# The line in each form onboard wrote before, kept literal (the old name's form among them), so a change to
# EARLIER_AGENT_LINES that drops one fails here.
WRITTEN_BEFORE = (
    "Before working on a task, run `cpm brief <id>`; commit as `<type>(<id>): <summary>`.",
    "Before working on a task, run `cpm brief <id>`; commit as `<type>(<id>): <summary>`; add work found along the way "
    "with `cpm add task` under the goal it serves, and correct a task with `cpm edit <id>`.",
    "Before working on a task, run `cranepm brief <id>`; commit as `<type>(<id>): <summary>`; add work found along "
    "the way with `cranepm add task` under the goal it serves, and correct a task with `cranepm edit <id>`.",
)


@pytest.mark.parametrize("earlier", WRITTEN_BEFORE, ids=["first", "under-the-old-name", "before-the-start"])
@pytest.mark.parametrize("instructions", ["CLAUDE.md", "AGENTS.md"])
def test_onboarding_again_rewrites_an_earlier_agent_line_in_place(repo: Path, tmp_path: Path, instructions: str,
                                                                 earlier: str) -> None:
    # A repository onboarded when the line had an earlier form: the line is rewritten where it
    # stands, never added a second time, and the text around it is kept.
    env = cranepm_env(tmp_path)
    assert cranepm(env, "onboard", repo, "--project", PAPER).returncode == 0
    assert earlier != AGENT_LINE and earlier not in AGENT_LINE
    git(repo, "rm", "-q", "AGENTS.md")
    path = repo / instructions
    path.write_text(f"# Work\n\n{earlier}\n\nMore notes.\n")
    git(repo, "add", instructions)
    assert git(repo, "commit", "-q", "-m", "docs(kvksfbxw): the instructions as an earlier onboarding left them").returncode == 0
    dry = cranepm(env, "onboard", repo, "--project", PAPER, "--dry-run")
    assert dry.stdout == (f"would rewrite the line in {path.resolve()}: {AGENT_LINE}\n"
                          f"would commit {instructions} in {repo.resolve()} as {PLACE_SUBJECT}\n"), dry.stderr
    assert cranepm(env, "onboard", repo, "--project", PAPER).returncode == 0
    assert path.read_text() == f"# Work\n\n{AGENT_LINE}\n\nMore notes.\n"
    again = cranepm(env, "onboard", repo, "--project", PAPER)
    assert again.stdout == f"{repo} is already onboarded\n"


def test_the_manuals_onboarding_page_quotes_the_line_onboard_writes() -> None:
    # The page shows the import and the line as onboarding writes them, so the quote follows them.
    assert f"\n{AGENT_INSTRUCTIONS}" in (ROOT / "manual" / "onboard.md").read_text()


# The governance reaches every session at a place: where the repository's top is the place and holds the
# project's GOVERNANCE.md, onboarding imports it in the agent instructions, beside the line, once.
def test_a_place_at_the_top_holding_its_governance_has_it_imported_once(repo: Path, tmp_path: Path) -> None:
    env = cranepm_env(tmp_path)
    (repo / "GOVERNANCE.md").write_text(FX_GOVERNANCE)
    agents = repo.resolve() / "AGENTS.md"
    dry = cranepm(env, "onboard", repo, "--project", PAPER, "--dry-run")
    assert dry.stdout.endswith(f"would create {agents}: {GOVERNANCE_IMPORT}\nwould append to {agents}: {AGENT_LINE}\n"
                               f"would commit {MARKER}, AGENTS.md, GOVERNANCE.md in {repo.resolve()} as {PLACE_SUBJECT}\n"), dry.stderr
    assert cranepm(env, "onboard", repo, "--project", PAPER).returncode == 0
    assert agents.read_text() == AGENT_INSTRUCTIONS == f"{GOVERNANCE_IMPORT}\n\n{AGENT_LINE}\n"
    assert cranepm(env, "onboard", repo, "--project", PAPER).stdout == f"{repo} is already onboarded\n"


# A place onboarded before the import is given it on the next run, after the line it holds.
def test_onboarding_again_adds_the_import_to_a_place_onboarded_without_it(repo: Path, tmp_path: Path) -> None:
    env = cranepm_env(tmp_path)
    (repo / "AGENTS.md").write_text(f"{AGENT_LINE}\n")
    (repo / "GOVERNANCE.md").write_text(FX_GOVERNANCE)
    assert cranepm(env, "onboard", repo, "--project", PAPER).returncode == 0
    assert (repo / "AGENTS.md").read_text() == f"{AGENT_LINE}\n\n{GOVERNANCE_IMPORT}\n"


# An import already standing, in either form, is kept; one inside a fenced block imports nothing, as
# Claude Code reads it, so the import is added.
@pytest.mark.parametrize(("before", "after"), [
    ("# Work\n\n@./GOVERNANCE.md\n", f"# Work\n\n@./GOVERNANCE.md\n\n{AGENT_LINE}\n"),
    ("@GOVERNANCE.md\n# Work\n", f"@GOVERNANCE.md\n# Work\n\n{AGENT_LINE}\n"),
    ("# Work\n\n```\n@GOVERNANCE.md\n```\n", f"# Work\n\n```\n@GOVERNANCE.md\n```\n\n{GOVERNANCE_IMPORT}\n\n{AGENT_LINE}\n"),
], ids=["dot-slash", "at-the-top", "fenced"])
def test_an_import_standing_is_kept_and_a_fenced_one_is_not_an_import(repo: Path, tmp_path: Path, before: str,
                                                                       after: str) -> None:
    env = cranepm_env(tmp_path)
    (repo / "CLAUDE.md").write_text(before)
    (repo / "GOVERNANCE.md").write_text(FX_GOVERNANCE)
    assert cranepm(env, "onboard", repo, "--project", PAPER).returncode == 0
    assert (repo / "CLAUDE.md").read_text() == after


# A place below the repository's top takes the line alone: the instructions at the top serve the whole
# repository, so they import no one folder's governance.
def test_a_place_below_the_top_takes_the_line_alone(repo: Path, tmp_path: Path) -> None:
    env = cranepm_env(tmp_path)
    (repo / "fx").mkdir()
    (repo / "fx" / "GOVERNANCE.md").write_text(FX_GOVERNANCE)
    assert cranepm(env, "onboard", repo / "fx", "--project", PAPER).returncode == 0
    assert (repo / "AGENTS.md").read_text() == f"{AGENT_LINE}\n"


def test_after_onboarding_the_places_check_reports_nothing_of_the_place(repo: Path, tmp_path: Path) -> None:
    env = cranepm_env(tmp_path)
    assert cranepm(env, "onboard", repo, "--project", PAPER).returncode == 0
    loaded = cranepm(env, "load", "--db", tmp_path / "s.db")
    assert loaded.returncode == 0, loaded.stderr
    places = [line for line in loaded.stderr.splitlines() if line.startswith(f"{TECHNICAL_NAME}: places: ") and "governance" not in line]
    assert places == []
    (repo / MARKER).unlink()
    unmarked = cranepm(env, "load", "--db", tmp_path / "s.db")
    assert f"{TECHNICAL_NAME}: places: project {PAPER}: expected place work has no marker" in unmarked.stderr


def test_d4_an_unknown_project_is_refused(repo: Path, tmp_path: Path) -> None:
    env = cranepm_env(tmp_path)
    result = cranepm(env, "onboard", repo, "--project", "zzzzzzzz")
    assert result.returncode == 1 and "no project zzzzzzzz in" in result.stderr and "nodes.jsonl" in result.stderr
    assert not (repo / MARKER).exists()
    assert not (repo / ".git" / "hooks" / "commit-msg").exists()


# A project exists only with its governance: its GOVERNANCE.md is written in
# the folder first, then the folder is onboarded. Onboarding reads the folder's GOVERNANCE.md and
# the one the project's pointer names, refuses when neither states purpose, intent and objectives,
# and points a project whose pointer names no GOVERNANCE.md stating them to the folder's. A project node whose
# governance is not a pointer breaks the node schema and is refused before anything changes.

FX_GOVERNANCE = (fixture_home().parent / "fx" / "GOVERNANCE.md").read_text()  # the fixture paper's governance


def without_governance_file(home: Path, tmp_path: Path) -> Path:
    """nodes.jsonl with the paper's pointer naming a GOVERNANCE.md that does not exist."""
    point_governance(home, PAPER, tmp_path / "nowhere" / "GOVERNANCE.md")
    return home / "nodes.jsonl"


def test_a_project_naming_no_governance_is_pointed_to_the_folders(repo: Path, tmp_path: Path) -> None:
    env = cranepm_env(tmp_path)
    without_governance_file(tmp_path / "data", tmp_path)
    (repo / "GOVERNANCE.md").write_text(FX_GOVERNANCE)
    result = cranepm(env, "onboard", repo, "--project", PAPER)
    assert result.returncode == 0, result.stderr
    pointer = repo.resolve() / "GOVERNANCE.md"
    assert f"point the governance of project {PAPER} to {pointer}\n" in result.stdout
    paper = next(r for r in records(tmp_path / "data") if r["id"] == PAPER)
    assert (paper["governance"], paper["places"]) == (str(pointer), ["work"])
    loaded = cranepm(env, "load", "--db", tmp_path / "s.db")
    assert loaded.returncode == 0, loaded.stderr
    assert not [line for line in loaded.stderr.splitlines() if line.startswith(f"{TECHNICAL_NAME}: places: project {PAPER}")]


@pytest.mark.parametrize("section", ["Purpose", "Intent", "Objectives"])
def test_onboarding_with_no_full_governance_in_the_folder_or_the_pointer_changes_nothing(
        section: str, repo: Path, tmp_path: Path) -> None:
    env = cranepm_env(tmp_path)
    path = without_governance_file(tmp_path / "data", tmp_path)
    (repo / "GOVERNANCE.md").write_text(FX_GOVERNANCE.replace(f"## {section}\n", ""))
    before = path.read_bytes()
    result = cranepm(env, "onboard", repo, "--project", PAPER)
    assert (result.returncode, result.stderr.strip().splitlines()[-1]) == (
        1, f"{TECHNICAL_NAME}: error: project {PAPER}: no purpose, intent and objectives in {repo.resolve() / 'GOVERNANCE.md'} or "
           f"the one its pointer names ({tmp_path / 'nowhere' / 'GOVERNANCE.md'}); a project exists only with its governance, so "
           "write its GOVERNANCE.md in the folder first, then onboard it")
    assert not (repo / MARKER).exists()
    assert not (repo / ".git" / "hooks" / "commit-msg").exists()
    assert path.read_bytes() == before


def test_a_pointer_with_no_full_governance_and_no_folder_governance_is_refused_naming_both(home: Path, tmp_path: Path) -> None:
    empty = tmp_path / "elsewhere" / "GOVERNANCE.md"
    empty.parent.mkdir()
    empty.write_text("# Governance\n\n## Purpose\n")
    point_governance(home, PAPER, empty)
    folder = tmp_path / "notes" / "fx"
    folder.mkdir(parents=True)
    with pytest.raises(OnboardError) as refused:
        planned_changes(folder, PAPER, tmp_path, home)
    assert str(refused.value) == (
        f"project {PAPER}: no purpose, intent and objectives in {folder.resolve() / 'GOVERNANCE.md'} or the one its "
        "pointer names "
        f"({empty}); a project exists only with its governance, so write its GOVERNANCE.md in the folder first, "
        "then onboard it")


def test_a_pointer_under_the_home_folder_is_written_with_a_tilde(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    from cranepm.cli.onboard import pointer_text
    monkeypatch.setenv("HOME", str(tmp_path))
    data = tmp_path / "code" / "plan"
    assert pointer_text(tmp_path.resolve() / "code" / "fx" / "GOVERNANCE.md", data) == "~/code/fx/GOVERNANCE.md"
    assert pointer_text(Path("/elsewhere/GOVERNANCE.md"), data) == "/elsewhere/GOVERNANCE.md"
    assert pointer_text(data / "GOVERNANCE.md", data) == "GOVERNANCE.md"  # in the data home: relative to it



def test_under_the_home_folder_the_plan_names_its_paths_from_a_tilde(home: Path, tmp_path: Path,
                                                                     monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("HOME", str(tmp_path))
    folder = tmp_path / "notes" / "fx"
    folder.mkdir(parents=True)
    descriptions = [c.description for c in planned_changes(folder, PAPER, tmp_path, home)]
    assert descriptions == [f"write the marker ~/notes/fx/{MARKER}",
                            f"add the place notes/fx to project {PAPER} in ~/data/nodes.jsonl"]
    with pytest.raises(OnboardError, match="^~/missing is not a directory$"):
        planned_changes(tmp_path / "missing", PAPER, tmp_path, home)

def test_onboarding_a_project_whose_node_holds_its_governance_changes_nothing(repo: Path, tmp_path: Path) -> None:
    env = cranepm_env(tmp_path)
    update_node(tmp_path / "data", PAPER, governance={"purpose": []})
    path = tmp_path / "data" / "nodes.jsonl"
    before = path.read_bytes()
    result = cranepm(env, "onboard", repo, "--project", PAPER)
    assert result.returncode == 1
    assert (f"line 1: project {PAPER} (Fixture paper): governance: Input should be a valid string"
            in result.stderr.strip().splitlines()[-1]), result.stderr
    assert not (repo / MARKER).exists()
    assert not (repo / ".git" / "hooks" / "commit-msg").exists()
    assert path.read_bytes() == before


def test_d4_end_to_end_the_hook_rejects_a_bad_commit_and_accepts_a_good_one(repo: Path, tmp_path: Path) -> None:
    env = cranepm_env(tmp_path)
    assert cranepm(env, "onboard", repo, "--project", PAPER).returncode == 0
    (repo / "notes.txt").write_text("a\n")
    git(repo, "add", "notes.txt", env=env)
    bad = git(repo, "commit", "-q", "-m", "add notes", env=env)
    assert bad.returncode != 0
    assert f"{TECHNICAL_NAME}: commit rejected: the subject 'add notes' is not '<type>(<id>): <summary>'" in bad.stderr
    unknown = git(repo, "commit", "-q", "-m", "feat(zzzzzzzz): add notes", env=env)
    assert unknown.returncode != 0 and "unknown task id 'zzzzzzzz'" in unknown.stderr
    good = git(repo, "commit", "-q", "-m", "feat(kvksfbxw): add notes", "-m", "Task-Status: done", env=env)
    assert good.returncode == 0, good.stderr
    assert git(repo, "log", "-1", "--format=%s").stdout.strip() == "feat(kvksfbxw): add notes"


# `cranepm check-commit` reads the task ids from the data home's nodes.jsonl, their one home, and never
# from the store, a cache `cranepm load` rebuilds: a stale or unreadable store, or a node a stricter
# load rule refuses, never blocks a commit. A missing data home, a missing nodes.jsonl or a line
# that is not JSON is a real fault, and the check refuses naming it.
UNREADABLE_STORE = "CREATE TABLE tasks (id TEXT PRIMARY KEY);"  # a store whose tasks have no title column


def check_commit(tmp_path: Path, subject: str, store: str | None = None) -> subprocess.CompletedProcess[str]:
    """`cranepm check-commit` on a message with `subject`, its store under `tmp_path` absent, or built
    by the SQL `store`."""
    message = tmp_path / "COMMIT_EDITMSG"
    message.write_text(subject + "\n")
    data = tmp_path / "xdg-data"
    if store is not None:
        (data / TECHNICAL_NAME).mkdir(parents=True)
        connection = sqlite3.connect(data / TECHNICAL_NAME / f"{TECHNICAL_NAME}.db")
        connection.executescript(store)
        connection.close()
    env = {**os.environ, "XDG_DATA_HOME": str(data), "PYTHONPATH": str(ROOT / "src")}
    return subprocess.run([sys.executable, "-m", "cranepm.cli.main", "check-commit", str(message)],
                          capture_output=True, text=True, env=env, cwd=ROOT)


def refusals(result: subprocess.CompletedProcess[str]) -> list[str]:
    """What the check said, less the warning that a scratch data home is not a git repository."""
    return [line for line in result.stderr.splitlines() if not line.startswith(f"{TECHNICAL_NAME}: warning: ")]


def settings_naming(home: Path) -> None:
    settings_path().write_text(f'{DATA_KEY} = "{home}"\n' + scratch_workspace_line())


@pytest.mark.parametrize("store", [None, UNREADABLE_STORE], ids=["absent", "unreadable"])
def test_a_valid_commit_passes_whatever_the_store(tmp_path: Path, store: str | None) -> None:
    settings_naming(write_data_home(tmp_path / "data"))
    result = check_commit(tmp_path, "feat(kvksfbxw): add notes", store)
    assert (result.returncode, refusals(result)) == (0, []), result.stderr


def test_a_valid_commit_passes_while_a_node_breaks_the_node_schema(tmp_path: Path) -> None:
    home = write_data_home(tmp_path / "data")
    update_node(home, PAPER, unknown_field="a stricter load rule refuses this node")
    settings_naming(home)
    assert check_commit(tmp_path, "feat(kvksfbxw): add notes").returncode == 0


def test_an_unknown_task_id_is_refused(tmp_path: Path) -> None:
    settings_naming(write_data_home(tmp_path / "data"))
    result = check_commit(tmp_path, "feat(zzzzzzzz): add notes")
    assert result.returncode == 1
    assert refusals(result) == [f"{TECHNICAL_NAME}: commit rejected: unknown task id 'zzzzzzzz'; find it with `cranepm find <words>`"]
    assert check_commit(tmp_path, f"feat({PAPER}): add notes").returncode == 1  # a project's id names no task


# The breaking-change mark `!` stands between the closing parenthesis and the colon, and nowhere else in the form.
@pytest.mark.parametrize("subject", ["feat!(kvksfbxw): drop the old export", "feat(kvksfbxw)!drop the old export"])
def test_check_commit_passes_a_breaking_commit_and_refuses_the_mark_anywhere_else(tmp_path: Path, subject: str) -> None:
    settings_naming(write_data_home(tmp_path / "data"))
    passed = check_commit(tmp_path, "feat(kvksfbxw)!: drop the old export")
    assert (passed.returncode, refusals(passed)) == (0, []), passed.stderr
    refused = check_commit(tmp_path, subject)
    assert refused.returncode == 1
    assert refusals(refused) == [f"{TECHNICAL_NAME}: commit rejected: the subject {subject!r} is not "
                                 "'<type>(<id>): <summary>', or '<type>(<id>)!: <summary>' for a breaking change"]


def test_no_data_home_is_refused_naming_the_reason(tmp_path: Path) -> None:
    unset = check_commit(tmp_path, "feat(kvksfbxw): add notes")
    assert unset.returncode == 1 and unset.stderr.startswith(f"{TECHNICAL_NAME}: error: no data home: give --data-home"), unset.stderr
    settings_naming(tmp_path / "missing")
    missing = check_commit(tmp_path, "feat(kvksfbxw): add notes")
    assert missing.returncode == 1
    assert refusals(missing) == [f"{TECHNICAL_NAME}: error: {NO_DATA_HOME_YET} {(tmp_path / 'missing').resolve()}: "
                                 f"in Claude Code, type {GOVERNANCE_SKILL} to make it"]


def test_a_data_home_without_readable_nodes_is_refused_naming_the_fault(tmp_path: Path) -> None:
    home = write_data_home(tmp_path / "data").resolve()
    settings_naming(home)
    bad_line = len(records(home)) + 1
    (home / "nodes.jsonl").write_text((home / "nodes.jsonl").read_text() + "{not json\n")
    broken = check_commit(tmp_path, "feat(kvksfbxw): add notes")
    assert broken.returncode == 1
    assert [line.split(": not valid JSON (")[0] for line in refusals(broken)] == [
        f"{TECHNICAL_NAME}: error: {home / 'nodes.jsonl'} line {bad_line}"]
    (home / "nodes.jsonl").unlink()
    absent = check_commit(tmp_path, "feat(kvksfbxw): add notes")
    assert absent.returncode == 1
    assert refusals(absent) == [f"{TECHNICAL_NAME}: error: no {home / 'nodes.jsonl'}; the data home's nodes live there"]


# CranePM's own record of a project in its place: `chore(<project id>): <summary>` is the one form a project's id
# takes, so onboarding commits what it wrote in the place under the project's id, through the hook it installed,
# with no task made up for it. The plants: a project's id under another type, and a project the plan does not hold.
def test_a_projects_id_passes_as_cranepms_record_and_under_no_other_type() -> None:
    assert check_message(f"chore({PAPER}): onboarded, Fixture paper\n", KNOWN, {PAPER}) == []
    [reason] = check_message(f"feat({PAPER}): add notes\n", KNOWN, {PAPER})
    assert reason.startswith(f"'{PAPER}' is a project's id, which names only CranePM's own record of the project")
    assert check_message(f"chore({TALK}): onboarded\n", KNOWN, {PAPER}) == [
        f"unknown task id '{TALK}'; find it with `cranepm find <words>`"]


def place_commit(repo: Path) -> tuple[str, list[str]]:
    """The place's last commit: its message, and the paths it changed."""
    message = git(repo, "log", "-1", "--format=%B").stdout
    paths = git(repo, "show", "--name-only", "--format=", "HEAD").stdout.split()
    return message, sorted(paths)


def test_onboarding_commits_its_record_in_the_place_with_the_governance_it_brings_in(repo: Path, tmp_path: Path,
                                                                                    scratch_cache: Path) -> None:
    env = cranepm_env(tmp_path)
    without_governance_file(tmp_path / "data", tmp_path)
    (repo / "GOVERNANCE.md").write_text(FX_GOVERNANCE)
    (repo / "notes.txt").write_text("a draft in progress\n")    # the person's own changes, staged and not
    git(repo, "add", "notes.txt")
    (repo / "README.md").write_text("work, edited\n")
    note = drafts_folder() / "note.txt"  # where the governance skill writes it (cranepm/cli/drafts.py)
    note.parent.mkdir(parents=True)
    note.write_text("Objective: the project’s governance, `stated`.\n")
    result = cranepm(env, "onboard", repo, "--project", PAPER, "--note-file", note)
    assert result.returncode == 0, result.stderr
    assert "committed onboarding's record in the place as " in result.stdout
    assert not note.exists()  # the draft, once written, is gone
    recorded = cranepm(env, "status", "--commit", "HEAD", "--repo", repo)   # as the post-commit hook runs it
    assert (recorded.returncode, recorded.stdout, "which is no task" in recorded.stderr) == (0, "", False), recorded.stderr
    message, paths = place_commit(repo)
    assert paths == sorted([MARKER, "AGENTS.md", "GOVERNANCE.md"])
    assert message == (f"chore({PAPER}): onboarded, Fixture paper\n\nObjective: the project’s governance, `stated`.\n\n"
                       f"Onboarded by {TECHNICAL_NAME} onboard: {MARKER}, AGENTS.md, GOVERNANCE.md.\n\n")
    assert git(repo, "status", "--porcelain").stdout == " M README.md\nA  notes.txt\n"
    again = cranepm(env, "onboard", repo, "--project", PAPER)
    assert again.stdout == f"{repo} is already onboarded\n"


def test_onboarding_commits_its_lines_alone_and_keeps_the_persons_edits_uncommitted(repo: Path, tmp_path: Path) -> None:
    env = cranepm_env(tmp_path)
    (repo / "CLAUDE.md").write_text("# Work\n")
    git(repo, "add", "CLAUDE.md")
    git(repo, "commit", "-q", "-m", "docs(kvksfbxw): add instructions")
    (repo / "CLAUDE.md").write_text("# Work\n\nAn edit in progress.\n")
    assert cranepm(env, "onboard", repo, "--project", PAPER).returncode == 0
    assert git(repo, "show", "HEAD:CLAUDE.md").stdout == "# Work\n\n" + AGENT_LINE + "\n"
    assert (repo / "CLAUDE.md").read_text() == "# Work\n\nAn edit in progress.\n\n" + AGENT_LINE + "\n"
    assert git(repo, "status", "--porcelain").stdout == " M CLAUDE.md\n"


def test_onboarding_makes_the_first_commit_of_a_repository_with_none(tmp_path: Path) -> None:
    env = cranepm_env(tmp_path)
    fresh = tmp_path / "thesis"
    fresh.mkdir()
    git(fresh, "init", "-q", "-b", "main")
    assert cranepm(env, "onboard", fresh, "--project", PAPER).returncode == 0
    message, paths = place_commit(fresh)
    assert message.startswith(f"chore({PAPER}): onboarded, ") and paths == sorted([MARKER, "AGENTS.md"])
    assert git(fresh, "status", "--porcelain").stdout == ""


def test_a_commit_the_places_own_hook_refuses_keeps_the_files_and_says_why(repo: Path, tmp_path: Path) -> None:
    env = cranepm_env(tmp_path)
    hook = repo / ".git" / "hooks" / "pre-commit"
    hook.write_text("#!/bin/sh\necho 'the lint failed' >&2\nexit 1\n")
    hook.chmod(0o755)
    result = cranepm(env, "onboard", repo, "--project", PAPER)
    assert result.returncode == 1
    assert "the commit of onboarding's record failed, so .cranepm, AGENTS.md stand uncommitted: the lint failed" in result.stderr
    assert (repo / MARKER).exists() and git(repo, "log", "--format=%s").stdout == "chore(kvksfbxw): start\n"


def test_a_file_the_repository_ignores_stays_out_of_onboardings_commit(repo: Path, tmp_path: Path) -> None:
    env = cranepm_env(tmp_path)
    (repo / ".git" / "info" / "exclude").write_text(f"{MARKER}\n")
    assert cranepm(env, "onboard", repo, "--project", PAPER).returncode == 0
    assert place_commit(repo)[1] == ["AGENTS.md"] and (repo / MARKER).exists()
