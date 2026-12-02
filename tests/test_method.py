"""The method ships as a Claude Code plugin whose claims hold: the repository's marketplace names the
plugin in `method/`; its SessionStart hooks, in a session started in a place of a CranePM project, print
the working principles whole unless a CLAUDE.md the session loads already imports them, then who holds
the work in CranePM, and, from a second hook, the project's brief (`cranepm brief --here`) or a plain
message that cranepm is not on PATH, and print nothing elsewhere; the principles fit under the cap Claude
Code puts on what one hook adds to a session's context (HOOK_OUTPUT_CAP), however long the brief, so
such a session gets the principles at full length, once; every file the hook and the skills name under the plugin's root is in the plugin,
since an installed plugin is a copy of its folder alone; every `cranepm` command the skills run is a
command of the CLI, given as one plain command, so the skills hold no logic the CLI lacks; and each skill says it is invoked by the
name Claude Code gives a plugin's skill, `/<plugin>:<skill>`, as the README names it; and the trace-decision skill
gives a trace's record the exact forms review and the post-commit hook read: the review line as the developer guide
writes it, and the commit convention's closing trailer. Each check runs on this repository and on a scratch copy with
a planted fault."""

import argparse
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from cranepm.cli.commits import TASK_STATUS_VALUES, TRAILER_KEY
from cranepm.cli.main import build_parser
from cranepm.cli.places import MARKER

ROOT = Path(__file__).resolve().parents[1]
MARKETPLACE = Path(".claude-plugin") / "marketplace.json"
PRINCIPLES = "working-principles.md"
IN_CRANEPM = "in-cranepm.md"
# Claude Code adds a hook's plain stdout to the session's context up to 10,000 characters; past that the
# session gets a 2,000-character preview and a file path (code.claude.com/docs/en/hooks, JSON output).
HOOK_OUTPUT_CAP = 10_000
ROOT_PATH = re.compile(r"\$\{CLAUDE_PLUGIN_ROOT\}/([\w./-]+[\w])")
COMMAND = re.compile(r"(?<![\w-])cranepm ([a-z][a-z-]+)")
INVOKED = re.compile(r"Invoked as (/[\w:-]+)\.")
GUIDE = "CONTRIBUTING.md"
REVIEW_LINE = re.compile(r"`(Marked-for-review: [^`]+)`")  # the guide's form of a choice taken for review
CLOSING = "done"  # the trailer value that closes a task


def plugin_folder(root: Path) -> Path:
    """The folder the repository's marketplace names for its one plugin, checked to hold that plugin."""
    market = json.loads((root / MARKETPLACE).read_text())
    [entry] = market["plugins"]
    folder = (root / entry["source"]).resolve()
    manifest = json.loads((folder / ".claude-plugin" / "plugin.json").read_text())
    assert manifest["name"] == entry["name"], (manifest["name"], entry["name"])
    return folder


def session_start_outputs(folder: Path, session: Path, home: Path, path: str = "/usr/bin:/bin") -> list[str]:
    """What each of the plugin's SessionStart hooks prints, in the order hooks.json lists them, run as Claude
    Code runs them: its root set, the session started in `session`, the user's home folder and Claude
    Code's config under `home`, and `path` as PATH (by default one holding no cranepm), so nothing of the
    machine running the test is read. Claude Code caps each hook's output alone."""
    hooks = json.loads((folder / "hooks" / "hooks.json").read_text())["hooks"]["SessionStart"]
    env = {"CLAUDE_PLUGIN_ROOT": str(folder), "PATH": path, "HOME": str(home),
           "CLAUDE_CONFIG_DIR": str(home / ".claude"), "CLAUDE_PROJECT_DIR": str(session)}
    printed = []
    for group in hooks:
        for hook in group["hooks"]:
            result = subprocess.run(["sh", "-c", hook["command"]], capture_output=True, text=True,
                                    cwd=home, env=env)
            assert result.returncode == 0, result.stderr
            printed.append(result.stdout)
    return printed


def session_start_output(folder: Path, session: Path, home: Path) -> str:
    """What the plugin's first SessionStart hook, the principles' one, prints."""
    return session_start_outputs(folder, session, home)[0]


def fake_cranepm(tmp_path: Path) -> str:
    """A PATH whose `cranepm` prints the arguments it was given and the folder it ran in."""
    bin_folder = tmp_path / "bin"
    bin_folder.mkdir()
    fake = bin_folder / "cranepm"
    fake.write_text('#!/bin/sh\necho "$* in $(pwd -P)"\n')
    fake.chmod(0o755)
    return f"{bin_folder}:/usr/bin:/bin"


def named_files(folder: Path) -> dict[str, list[str]]:
    """Each file of the plugin's hooks and skills, with the paths under the plugin's root it names that
    the plugin folder does not hold, a path that climbs out of it among them."""
    texts = [folder / "hooks" / "hooks.json", *sorted((folder / "hooks").glob("*.sh")),
             *sorted((folder / "skills").glob("*/SKILL.md"))]
    found = {}
    for path in texts:
        missing = [m for m in ROOT_PATH.findall(path.read_text()) if ".." in m.split("/") or not (folder / m).is_file()]
        found[path.relative_to(folder).as_posix()] = missing
    return found


def cli_commands() -> set[str]:
    parser = build_parser()
    [commands] = [a for a in parser._actions if isinstance(a, argparse._SubParsersAction)]
    return set(commands.choices)


def unknown_commands(folder: Path) -> dict[str, list[str]]:
    """Each skill with the `cranepm <command>` names it runs that the CLI does not have."""
    known = cli_commands()
    return {path.parent.name: sorted(set(COMMAND.findall(path.read_text())) - known)
            for path in sorted((folder / "skills").glob("*/SKILL.md"))}


def invocations(folder: Path) -> dict[str, list[str]]:
    """Each skill with the names its text says it is invoked as."""
    return {path.parent.name: INVOKED.findall(path.read_text()) for path in sorted((folder / "skills").glob("*/SKILL.md"))}


def scratch(tmp_path: Path) -> Path:
    shutil.copytree(ROOT / ".claude-plugin", tmp_path / ".claude-plugin")
    shutil.copytree(ROOT / "method", tmp_path / "method")
    return tmp_path


def test_the_marketplace_names_the_plugin_in_its_folder() -> None:
    assert plugin_folder(ROOT) == ROOT / "method"


def places(tmp_path: Path) -> tuple[Path, Path, Path]:
    """A home folder, a place of a project in it (marked as `cranepm onboard` marks one) with a folder
    under it where the session starts, and a folder in no place."""
    home = tmp_path / "home"
    place = home / "work" / "notes"
    (place / "drafts").mkdir(parents=True)
    (place / MARKER).write_text('project = "abcd2345"\n')
    (home / "elsewhere").mkdir()
    (home / ".claude").mkdir()
    return home, place / "drafts", home / "elsewhere"


def whole(folder: Path) -> str:
    return (folder / PRINCIPLES).read_text() + "\n" + (folder / IN_CRANEPM).read_text()


def test_a_session_in_a_place_starts_with_the_working_principles_whole_then_who_holds_the_work(tmp_path: Path) -> None:
    folder = plugin_folder(ROOT)
    home, session, elsewhere = places(tmp_path)
    assert session_start_output(folder, session, home) == whole(folder)
    assert session_start_outputs(folder, elsewhere, home) == ["", ""]


def test_a_session_in_a_place_gets_its_brief_from_the_place_and_one_elsewhere_gets_nothing(tmp_path: Path) -> None:
    folder = plugin_folder(ROOT)
    home, session, elsewhere = places(tmp_path)
    path = fake_cranepm(tmp_path)
    assert session_start_outputs(folder, session, home, path) == [whole(folder), f"brief --here in {session.resolve()}\n"]
    assert session_start_outputs(folder, elsewhere, home, path) == ["", ""]  # a cranepm there, so the empty is the hook's


def test_a_session_in_a_place_without_cranepm_on_path_is_told_so(tmp_path: Path) -> None:
    folder = plugin_folder(ROOT)
    home, session, elsewhere = places(tmp_path)
    principles, brief = session_start_outputs(folder, session, home)
    assert principles == whole(folder)
    assert "cranepm" in brief and "not on PATH" in brief and "cranepm brief --here" in brief
    assert session_start_outputs(folder, elsewhere, home) == ["", ""]


def test_a_planted_brief_printed_by_the_principles_hook_is_found(tmp_path: Path) -> None:
    folder = plugin_folder(scratch(tmp_path / "copy"))
    hooks = folder / "hooks" / "hooks.json"
    hooks.write_text(hooks.read_text().replace('session-start.sh\\" principles', 'session-start.sh\\" brief'))
    home, session, _ = places(tmp_path)
    assert session_start_output(folder, session, home) != whole(folder)


def test_a_session_whose_claude_md_imports_the_principles_gets_them_once(tmp_path: Path) -> None:
    folder = plugin_folder(ROOT)
    home, session, _ = places(tmp_path)
    line = (folder / IN_CRANEPM).read_text()
    (home / ".claude" / "CLAUDE.md").write_text(f"# Working with me\n\n@{folder / PRINCIPLES}\n")
    assert session_start_output(folder, session, home) == line
    (home / ".claude" / "CLAUDE.md").unlink()
    shutil.copy(folder / PRINCIPLES, home / PRINCIPLES)
    (session.parent / "CLAUDE.md").write_text(f"@~/{PRINCIPLES}\n")
    assert session_start_output(folder, session, home) == line
    (session.parent / "CLAUDE.md").write_text(f"@../../{PRINCIPLES}\n")
    assert session_start_output(folder, session, home) == line


def test_a_planted_import_in_a_fence_or_of_a_missing_file_keeps_the_principles_printed(tmp_path: Path) -> None:
    folder = plugin_folder(ROOT)
    home, session, _ = places(tmp_path)
    claude_md = home / ".claude" / "CLAUDE.md"
    claude_md.write_text(f"```\n@{folder / PRINCIPLES}\n```\n")
    assert session_start_output(folder, session, home) == whole(folder)
    claude_md.write_text(f"@{home / 'gone' / PRINCIPLES}\n")
    assert session_start_output(folder, session, home) == whole(folder)


def test_the_working_principles_name_no_role_of_cranepm() -> None:
    principles = (ROOT / "method" / PRINCIPLES).read_text()
    assert "CranePM, the human who holds the work" not in principles
    assert "In CranePM, the human who holds the work is the user" in (ROOT / "method" / IN_CRANEPM).read_text()


def test_a_planted_hook_that_prints_another_file_is_found(tmp_path: Path) -> None:
    folder = plugin_folder(scratch(tmp_path / "copy"))
    script = folder / "hooks" / "session-start.sh"
    script.write_text(script.read_text().replace(f"/{PRINCIPLES}\"", "/decision-method.md\""))
    home, session, _ = places(tmp_path)
    assert session_start_output(folder, session, home) != whole(folder)


def test_the_principles_hooks_output_fits_under_the_cap(tmp_path: Path) -> None:
    folder = plugin_folder(ROOT)
    home, session, _ = places(tmp_path)
    assert 1_000 < len(session_start_output(folder, session, home)) <= HOOK_OUTPUT_CAP


def test_a_planted_growth_past_the_cap_is_found(tmp_path: Path) -> None:
    folder = plugin_folder(scratch(tmp_path / "copy"))
    (folder / PRINCIPLES).write_text((folder / PRINCIPLES).read_text() * 2)
    home, session, _ = places(tmp_path)
    assert len(session_start_output(folder, session, home)) > HOOK_OUTPUT_CAP


def test_every_file_the_hooks_and_skills_name_is_in_the_plugin() -> None:
    found = named_files(plugin_folder(ROOT))
    assert set(found) == {"hooks/hooks.json", "hooks/session-start.sh", "skills/governance/SKILL.md",
                          "skills/trace-decision/SKILL.md"}
    assert found == {name: [] for name in found}


def test_a_planted_file_outside_the_plugin_is_found(tmp_path: Path) -> None:
    folder = plugin_folder(scratch(tmp_path))
    skill = folder / "skills" / "trace-decision" / "SKILL.md"
    skill.write_text(skill.read_text() + "\nSee `${CLAUDE_PLUGIN_ROOT}/../manual/start.md`.\n")
    assert named_files(folder)["skills/trace-decision/SKILL.md"] == ["../manual/start.md"]


def test_every_cranepm_command_the_skills_run_is_a_command_of_the_cli() -> None:
    found = unknown_commands(plugin_folder(ROOT))
    assert all(COMMAND.findall((ROOT / "method" / "skills" / name / "SKILL.md").read_text()) for name in found)
    assert found == {"governance": [], "trace-decision": []}


def test_a_planted_unknown_command_is_found(tmp_path: Path) -> None:
    folder = plugin_folder(scratch(tmp_path))
    skill = folder / "skills" / "governance" / "SKILL.md"
    skill.write_text(skill.read_text().replace("cranepm governance", "cranepm govern"))
    assert unknown_commands(folder)["governance"] == ["govern"]


# A command a skill runs, as its text gives it in code; one holding shell syntax beyond one plain command (a
# substitution, a heredoc, a pipe or a list) may not read as one `cranepm` command to Claude Code's allow rule.
SPAN = re.compile(r"`(cranepm [^`]*)`")
SHELL = re.compile(r"\$\(|<<|\||;|&&|`")


def shell_commands(folder: Path) -> dict[str, list[str]]:
    """Each skill with the `cranepm` commands it gives that hold more shell than one plain command."""
    return {path.parent.name: [span for span in SPAN.findall(path.read_text()) if SHELL.search(span)]
            for path in sorted((folder / "skills").glob("*/SKILL.md"))}


def test_every_cranepm_command_the_skills_run_is_one_plain_command(tmp_path: Path) -> None:
    assert shell_commands(plugin_folder(ROOT)) == {"governance": [], "trace-decision": []}
    folder = plugin_folder(scratch(tmp_path))
    skill = folder / "skills" / "governance" / "SKILL.md"
    skill.write_text(skill.read_text().replace("--note-file <file>`", "--note \"$(cat <<'EOF' ... EOF)\"`", 1))
    assert shell_commands(folder)["governance"] == ["cranepm onboard <folder> --project <id> --note \"$(cat <<'EOF' ... EOF)\""]


def test_each_skill_is_invoked_by_its_plugins_name() -> None:
    folder = plugin_folder(ROOT)
    plugin = json.loads((folder / ".claude-plugin" / "plugin.json").read_text())["name"]
    found = invocations(folder)
    assert found == {name: [f"/{plugin}:{name}"] for name in found} and set(found) == {"governance", "trace-decision"}
    readme = (ROOT / "README.md").read_text()
    assert all(f"`/{plugin}:{name}`" in readme for name in found)


def test_a_planted_bare_invocation_is_found(tmp_path: Path) -> None:
    folder = plugin_folder(scratch(tmp_path))
    skill = folder / "skills" / "governance" / "SKILL.md"
    skill.write_text(skill.read_text().replace("Invoked as /cranepm:governance.", "Invoked as /governance."))
    assert invocations(folder)["governance"] == ["/governance"]


def record_forms() -> list[str]:
    """The exact lines a trace's record carries: the guide's review line, and the closing trailer."""
    [review] = REVIEW_LINE.findall((ROOT / GUIDE).read_text())
    assert CLOSING in TASK_STATUS_VALUES
    return [review, f"{TRAILER_KEY}: {CLOSING}"]


def missing_record_forms(folder: Path) -> list[str]:
    """The record forms the trace-decision skill does not give whole, in code."""
    skill = (folder / "skills" / "trace-decision" / "SKILL.md").read_text()
    return [form for form in record_forms() if f"`{form}`" not in skill]


def test_the_trace_skill_gives_the_review_line_and_the_closing_trailer_whole() -> None:
    assert missing_record_forms(plugin_folder(ROOT)) == []


@pytest.mark.parametrize("plant", [0, 1])
def test_a_planted_form_in_prose_is_found(tmp_path: Path, plant: int) -> None:
    folder = plugin_folder(scratch(tmp_path))
    skill = folder / "skills" / "trace-decision" / "SKILL.md"
    form = record_forms()[plant]
    skill.write_text(skill.read_text().replace(f"`{form}`", "a line saying so"))
    assert missing_record_forms(folder) == [form]
