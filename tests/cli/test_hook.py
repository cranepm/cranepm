"""The data home's commit hook: `cranepm install-hook` writes it,
and a commit of a nodes.jsonl that breaks the node schema, the tree or the canonical form is refused,
as is a commit whose user.toml would not load with it.

Each refusal is a planted error in an otherwise valid data home; the control is the same commit
without the hook, which git takes.
"""

import json
import subprocess
from pathlib import Path

import pytest

from cranepm import TECHNICAL_NAME
from cranepm.cli.hook import EARLIER_HOOK_MARKERS, HOOK, HOOK_MARKER
from datahome_builder import committed_data_home, records, write_records
from scratch_git import git, git_result
from conftest import cli


def commit(home: Path, message: str = "change") -> subprocess.CompletedProcess[str]:
    """Stage every change and commit it, the hook run: the finished commit, refused or made."""
    git(home, "add", "-A")
    return git_result(home, "commit", "-q", "-m", message)


@pytest.fixture()
def home(tmp_path: Path) -> Path:
    built = committed_data_home(tmp_path / "data")
    return built


@pytest.fixture()
def hooked(home: Path) -> Path:
    result = cli("install-hook", "--data-home", home)
    assert result.returncode == 0, result.stderr
    return home


def plant_owner_on_the_group(home: Path) -> None:
    write_records(home, [{**r, "owner": "human"} if r["id"] == "hnc9x8q1" else r for r in records(home)])


def test_install_hook_writes_the_pre_commit_hook_once(home: Path) -> None:
    first = cli("install-hook", "--data-home", home)
    hook = home / ".git" / "hooks" / "pre-commit"
    assert first.returncode == 0 and first.stdout == f"wrote the pre-commit hook {hook}\n"
    assert HOOK_MARKER in hook.read_text() and hook.stat().st_mode & 0o111
    second = cli("install-hook", "--data-home", home)
    assert second.stdout == f"the pre-commit hook {hook} is already installed\n"


# The hook as install-hook wrote it before HOOK_COMMAND and before the rename, as it stands in the data homes set up
# then but for its citation of the spec; kept literal, so the old marker it carries stays pinned
# whatever HOOK_MARKER is.
INSTALLED_HOOK = ("#!/bin/sh\n# installed by cpm install-hook: checks the staged nodes.jsonl against the node schema, the tree "
                  'and its canonical form.\nexec cpm check-nodes --data-home "$(git rev-parse --show-toplevel)"\n')


@pytest.mark.parametrize("older", [
    f'#!/bin/sh\n{HOOK_MARKER}: checks.\nexec {TECHNICAL_NAME} check-nodes --data-home "$(git rev-parse --show-toplevel)"\n',
    INSTALLED_HOOK,
], ids=["runs-the-command-from-path", "installed-under-the-old-name"])
def test_install_hook_rewrites_a_hook_it_wrote_in_an_older_form(home: Path, older: str) -> None:
    # The older forms ran the command from PATH; the current one runs CranePM's own interpreter (HOOK_COMMAND).
    hook = home / ".git" / "hooks" / "pre-commit"
    hook.write_text(older)
    result = cli("install-hook", "--data-home", home)
    assert result.stdout == f"wrote the pre-commit hook {hook}\n" and hook.read_text() == HOOK
    assert not any(marker in HOOK for marker in EARLIER_HOOK_MARKERS)


def test_planted_a_hook_whose_marker_is_no_name_of_install_hook_is_refused(home: Path) -> None:
    # The control: the old marker is recognised only as written, so a near miss is no hook of install-hook's.
    hook = home / ".git" / "hooks" / "pre-commit"
    near = INSTALLED_HOOK.replace("# installed by cpm install-hook", "# installed by cpmx install-hook")
    hook.write_text(near)
    result = cli("install-hook", "--data-home", home)
    assert result.returncode == 1 and "was not written by" in result.stderr and hook.read_text() == near


def test_install_hook_never_overwrites_a_hook_it_did_not_write(home: Path) -> None:
    hook = home / ".git" / "hooks" / "pre-commit"
    hook.write_text("#!/bin/sh\nexit 0\n")
    result = cli("install-hook", "--data-home", home)
    assert result.returncode == 1 and "was not written by cranepm install-hook" in result.stderr
    assert hook.read_text() == "#!/bin/sh\nexit 0\n"


def test_a_valid_change_commits(hooked: Path) -> None:
    write_records(hooked, [{**r, "title": "Gather the sources"} if r["id"] == "d370knsv" else r
                           for r in records(hooked)])
    result = commit(hooked)
    assert result.returncode == 0, result.stderr


def test_the_hook_refuses_a_field_outside_its_kind_naming_the_node(hooked: Path) -> None:
    plant_owner_on_the_group(hooked)
    result = commit(hooked)
    assert result.returncode != 0
    assert f"{TECHNICAL_NAME}: commit refused: nodes.jsonl (staged) line 6: group hnc9x8q1 (Analysis): owner is not a field of a group" \
        in result.stderr
    assert git(hooked, "status", "--porcelain").strip() != ""  # nothing was committed


def test_plant_without_the_hook_the_same_commit_goes_through(home: Path) -> None:
    plant_owner_on_the_group(home)
    assert commit(home).returncode == 0


@pytest.mark.parametrize(("plant", "message"), [
    (lambda rs: [{**r, "parent": "kvksfbxw"} if r["id"] == "qm4gpp99" else r for r in rs],
     "qm4gpp99: its parent kvksfbxw is a task, and a task has no children"),
    (lambda rs: [{k: v for k, v in r.items() if k != "hours"} if r["id"] == "qm4gpp99" else r for r in rs],
     "task qm4gpp99 (Order poster tube): hours is required for a task"),
], ids=["tree", "required-field"])
def test_the_hook_refuses_a_broken_schema_or_tree(hooked: Path, plant, message: str) -> None:  # type: ignore[no-untyped-def]
    write_records(hooked, plant(records(hooked)))
    result = commit(hooked)
    assert result.returncode != 0 and message in result.stderr


def test_the_hook_refuses_a_file_out_of_its_canonical_form(hooked: Path) -> None:
    nodes = hooked / "nodes.jsonl"
    lines = nodes.read_text().splitlines()
    nodes.write_text("\n".join([lines[1], lines[0], *lines[2:]]) + "\n")
    result = commit(hooked)
    assert result.returncode != 0 and "is not in its canonical form; run `cranepm fmt`" in result.stderr


def test_the_hook_reads_no_governance_so_a_project_awaiting_its_file_commits(hooked: Path, tmp_path: Path) -> None:
    write_records(hooked, [{**r, "governance": str(tmp_path / "later" / "GOVERNANCE.md")} if r["kind"] == "project"
                           else r for r in records(hooked)])
    assert commit(hooked).returncode == 0
    assert json.loads((hooked / "nodes.jsonl").read_text().splitlines()[0])["governance"].endswith("later/GOVERNANCE.md")


# The agents' day as a871b5e wrote it in a data home: 23:59 lies off the availability's 15-minute grid.
OFF_THE_GRID = ('["09:00", "17:00"]], fri', '["09:00", "23:59"]], fri')
ON_THE_GRID = ('["09:00", "17:00"]], fri', '["09:00", "23:45"]], fri')


def change_user_toml(home: Path, old: str, new: str) -> None:
    user = home / "user.toml"
    text = user.read_text()
    assert old in text
    user.write_text(text.replace(old, new, 1))


def test_the_hook_refuses_a_user_toml_the_load_refuses_naming_its_error(hooked: Path) -> None:
    change_user_toml(hooked, *OFF_THE_GRID)
    result = commit(hooked)
    assert result.returncode != 0
    assert (f"{TECHNICAL_NAME}: commit refused: user.toml and nodes.jsonl (staged) do not load as `cranepm load` reads "
            "them: resource human availability weekly thu: time range bounds must be local times on the 15-minute "
            "grid, got 23:59:00") in result.stderr
    assert git(hooked, "status", "--porcelain").strip() != ""  # nothing was committed


def test_plant_without_the_hook_the_user_toml_off_the_grid_commits(home: Path) -> None:
    change_user_toml(home, *OFF_THE_GRID)
    assert commit(home).returncode == 0


def test_the_hook_takes_a_user_toml_that_loads(hooked: Path) -> None:
    change_user_toml(hooked, *ON_THE_GRID)
    result = commit(hooked)
    assert result.returncode == 0, result.stderr


def test_the_hook_reads_user_toml_with_the_staged_nodes_so_a_category_in_use_stays(hooked: Path) -> None:
    # The fixture's projects are in research, so a user.toml without it does not load with the staged nodes.
    change_user_toml(hooked, '[[categories]]\nname = "research"\n\n', "")
    result = commit(hooked)
    assert result.returncode != 0 and "category 'research' is not registered" in result.stderr


def test_check_nodes_outside_a_repository_says_nothing_was_staged_and_fails(tmp_path: Path) -> None:
    folder = tmp_path / "not-a-repository"
    folder.mkdir()
    result = cli("check-nodes", "--data-home", folder)
    assert result.returncode == 1
    assert f"{TECHNICAL_NAME}: error: {folder.resolve()} is not a git repository, so nothing is staged to check" in result.stderr


def test_control_check_nodes_in_a_repository_passes_a_valid_staged_file(home: Path) -> None:
    result = cli("check-nodes", "--data-home", home)
    assert result.returncode == 0, result.stderr
