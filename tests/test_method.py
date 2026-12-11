"""The method ships as a Claude Code plugin whose claims hold: the repository's marketplace names the
plugin in `method/`; its SessionStart hooks, in a session started in a place of a CranePM project, print
the working principles whole unless a CLAUDE.md the session loads already imports them, then who holds
the work in CranePM, and, from a second hook, the project's brief (`cranepm brief --here`) or a plain
message that cranepm is not on PATH, and print nothing elsewhere; the principles fit under the cap Claude
Code puts on what one hook adds to a session's context (HOOK_OUTPUT_CAP), however long the brief, so
such a session gets the principles at full length, once; every file the hook and the skills name under the plugin's root is in the plugin,
since an installed plugin is a copy of its folder alone; every `cranepm` command the skills and the subagents run is a
command of the CLI, given as one plain command, so they hold no logic the CLI lacks; each subagent inherits the model of
the agent that starts it and sets no effort, so a worker runs the lead's model at its effort; the worker lists its tools, so it holds
no message tool and cannot stop another agent; and the worker names the
principles and the method in the plugin, as a task brief says it reads them; the worker runs the tests of what it
changed and records them with `cranepm record-check`, leaving the place's full check, which its marker names, to
`cranepm merge`, so it runs once for a task; the lead checks each task a worker
added with `cranepm check-found` given as the CLI
takes it, so a found task starts from the plan's data, never a worker's word; the lead, the worker and the spec each point to
the plugin's found-work.md, which draws the flow of found work in one diagram; the lead takes the run's start from `cranepm run start` alone; and each skill says it is invoked by the
name Claude Code gives a plugin's skill, `/<plugin>:<skill>`, as the README names it. The exact forms the skills
and the subagents quote, the decision record's and the work steps', are checked in tests/test_forms.py. Each check
runs on this repository
and on a scratch copy with a planted fault."""

import argparse
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from cranepm import TECHNICAL_NAME
from cranepm.cli.brief import PRINCIPLES_POINTER
from cranepm.cli.guard import DISPATCH_ENV, dispatch_on
from cranepm.cli.main import build_parser
from cranepm.cli.places import MARKER, read_marker
from cranepm.cli.report import RECORD_COMMAND
from scratch_copy import plant, repository_copy
from session_machine import REPO_ROOT
from repository_files import PLUGIN, README_FILE

MARKETPLACE = Path(".claude-plugin") / "marketplace.json"
PRINCIPLES = "working-principles.md"
IN_CRANEPM = "in-cranepm.md"
# Where a request to run the work goes, the start-up text's last line: to the lead, or, where the place turns dispatch
# on, to the session itself.
RUN_BY_LEAD, RUN_BY_SESSION = "run-by-lead.md", "run-by-session.md"
# The start-up text where dispatch is off, as it stood before dispatch, so a place without the setting sees no change.
BEFORE_DISPATCH = ("In CranePM, the human who holds the work is the user, for their own projects, and the maintainer,\n"
                   "for CranePM's; the model is the agent that works with them.\n\n"
                   "A request to report, list or show a place's ready work is answered from `cranepm brief --here`, which\n"
                   "claims no run and starts no worker. Only a request to run the work goes to the lead, `cranepm:lead`.\n")
# Claude Code adds a hook's plain stdout to the session's context up to 10,000 characters; past that the
# session gets a 2,000-character preview and a file path (code.claude.com/docs/en/hooks, JSON output).
HOOK_OUTPUT_CAP = 10_000
ROOT_PATH = re.compile(r"\$\{CLAUDE_PLUGIN_ROOT\}/([\w./-]+[\w])")
COMMAND = re.compile(r"(?<![\w-])cranepm ([a-z][a-z-]+)")
INVOKED = re.compile(r"Invoked as (/[\w:-]+)\.")
FOUND_CHECK = re.compile(r"`(cranepm check-found [^`]+)`")  # the lead's check of a task a worker added
PLACEHOLDER = re.compile(r"<[^>]+>")  # a value the lead fills in, such as <run's start>
SPEC = Path("docs") / "SPEC.md"
TARGETED = "the tests of what you changed"  # what the worker runs before it reports, the place's full check left to the merge
FOUND_WORK = "found-work.md"  # the plugin's one drawing of the flow of found work, and its rule
DIAGRAM = "```mermaid"
SUBAGENTS = ("agents/lead", "agents/worker")  # the plugin's subagents, by the keys `instructions` gives them
# A subagent's `model: inherit` runs it on the model of the agent that starts it, ahead of
# CLAUDE_CODE_SUBAGENT_MODEL, which an omitted model would yield to; with no `effort` it runs at the effort of
# the subagent that started it, else the session's (code.claude.com/docs/en/sub-agents, Choose a model and
# Choose an effort level).
INHERITED_MODEL = "inherit"
# A subagent whose definition lists no `tools` gets every tool of the agent that starts it
# (code.claude.com/docs/en/sub-agents, Available tools), the message tool among them. The worker talks to no other
# agent and stops none: it reads its task from its brief and returns its report, as decided on 2026-12-05.
WORKER_DENIED = ("SendMessage", "TaskStop")
# The lead stops the workers it started, each by its agent id, with TaskStop, so whoever runs the workers can stop
# them: a lead with no stop tool could not stop the workers it started.
LEAD_STOPS = "TaskStop"
REPORT_ONLY = "cranepm brief --here"  # what answers a request to report the ready work, which starts nothing
CHILDREN_LIMIT = "issue 82104"  # the known limit of a halt, stated wherever halt is described
FRONTMATTER = re.compile(r"\A---\n(.*?)\n---\n", re.S)


def plugin_folder(root: Path) -> Path:
    """The folder the repository's marketplace names for its own plugin, CranePM's, checked to hold that plugin; the
    marketplace also lists the organization's plugins kept in other repositories, such as Draco."""
    market = json.loads((root / MARKETPLACE).read_text())
    [entry] = [e for e in market["plugins"] if e["name"] == TECHNICAL_NAME]
    folder = (root / entry["source"]).resolve()
    manifest = json.loads((folder / ".claude-plugin" / "plugin.json").read_text())
    assert manifest["name"] == entry["name"], (manifest["name"], entry["name"])
    return folder


def session_start_outputs(folder: Path, session: Path, home: Path, path: str = "/usr/bin:/bin",
                          dispatch: str | None = None) -> list[str]:
    """What each of the plugin's SessionStart hooks prints, in the order hooks.json lists them, run as Claude
    Code runs them: its root set, the session started in `session`, the user's home folder and Claude
    Code's config under `home`, and `path` as PATH (by default one holding no cranepm), so nothing of the
    machine running the test is read, and `dispatch`, when given, as the place's dispatch setting. Claude Code caps each
    hook's output alone."""
    hooks = json.loads((folder / "hooks" / "hooks.json").read_text())["hooks"]["SessionStart"]
    env = {"CLAUDE_PLUGIN_ROOT": str(folder), "PATH": path, "HOME": str(home),
           "CLAUDE_CONFIG_DIR": str(home / ".claude"), "CLAUDE_PROJECT_DIR": str(session)}
    env |= {} if dispatch is None else {DISPATCH_ENV: dispatch}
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


def instructions(folder: Path) -> dict[str, Path]:
    """The plugin's instruction files: each skill by its name, and each subagent as `agents/<name>`."""
    return {**{path.parent.name: path for path in sorted((folder / "skills").glob("*/SKILL.md"))},
            **{f"agents/{path.stem}": path for path in sorted((folder / "agents").glob("*.md"))}}


def named_files(folder: Path) -> dict[str, list[str]]:
    """Each file of the plugin's hooks, skills and subagents, with the paths under the plugin's root it names
    that the plugin folder does not hold, a path that climbs out of it among them."""
    texts = [folder / "hooks" / "hooks.json", *sorted((folder / "hooks").glob("*.sh")),
             *(folder / name for name in (IN_CRANEPM, RUN_BY_LEAD, RUN_BY_SESSION)),
             *instructions(folder).values()]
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
    """Each skill and subagent with the `cranepm <command>` names it runs that the CLI does not have."""
    known = cli_commands()
    return {name: sorted(set(COMMAND.findall(path.read_text())) - known) for name, path in instructions(folder).items()}


def invocations(folder: Path) -> dict[str, list[str]]:
    """Each skill with the names its text says it is invoked as."""
    return {path.parent.name: INVOKED.findall(path.read_text()) for path in sorted((folder / "skills").glob("*/SKILL.md"))}


def scratch(tmp_path: Path) -> Path:
    return repository_copy(tmp_path, [".claude-plugin", "method"])


def test_the_marketplace_names_the_plugin_in_its_folder() -> None:
    assert plugin_folder(REPO_ROOT) == PLUGIN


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


def in_cranepm(folder: Path, dispatch: bool = False) -> str:
    """Who holds the work in CranePM, as the start-up hook prints it: its routing, the lead's or, where dispatch is on,
    the session's, on its last line, each path under the plugin's root resolved."""
    routing = (folder / (RUN_BY_SESSION if dispatch else RUN_BY_LEAD)).read_text()
    return (folder / IN_CRANEPM).read_text().rstrip("\n") + " " + routing.replace("${CLAUDE_PLUGIN_ROOT}", str(folder))


def whole(folder: Path) -> str:
    return (folder / PRINCIPLES).read_text() + "\n" + in_cranepm(folder)


def test_a_session_in_a_place_starts_with_the_working_principles_whole_then_who_holds_the_work(tmp_path: Path) -> None:
    folder = plugin_folder(REPO_ROOT)
    home, session, elsewhere = places(tmp_path)
    assert session_start_output(folder, session, home) == whole(folder)
    assert session_start_outputs(folder, elsewhere, home) == ["", ""]


def test_a_session_in_a_place_gets_its_brief_from_the_place_and_one_elsewhere_gets_nothing(tmp_path: Path) -> None:
    folder = plugin_folder(REPO_ROOT)
    home, session, elsewhere = places(tmp_path)
    path = fake_cranepm(tmp_path)
    assert session_start_outputs(folder, session, home, path) == [whole(folder), f"brief --here in {session.resolve()}\n"]
    assert session_start_outputs(folder, elsewhere, home, path) == ["", ""]  # a cranepm there, so the empty is the hook's


def test_a_session_in_a_place_without_cranepm_on_path_is_told_so(tmp_path: Path) -> None:
    folder = plugin_folder(REPO_ROOT)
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
    folder = plugin_folder(REPO_ROOT)
    home, session, _ = places(tmp_path)
    line = in_cranepm(folder)
    (home / ".claude" / "CLAUDE.md").write_text(f"# Working with me\n\n@{folder / PRINCIPLES}\n")
    assert session_start_output(folder, session, home) == line
    (home / ".claude" / "CLAUDE.md").unlink()
    shutil.copy(folder / PRINCIPLES, home / PRINCIPLES)
    (session.parent / "CLAUDE.md").write_text(f"@~/{PRINCIPLES}\n")
    assert session_start_output(folder, session, home) == line
    (session.parent / "CLAUDE.md").write_text(f"@../../{PRINCIPLES}\n")
    assert session_start_output(folder, session, home) == line


def test_a_planted_import_in_a_fence_or_of_a_missing_file_keeps_the_principles_printed(tmp_path: Path) -> None:
    folder = plugin_folder(REPO_ROOT)
    home, session, _ = places(tmp_path)
    claude_md = home / ".claude" / "CLAUDE.md"
    claude_md.write_text(f"```\n@{folder / PRINCIPLES}\n```\n")
    assert session_start_output(folder, session, home) == whole(folder)
    claude_md.write_text(f"@{home / 'gone' / PRINCIPLES}\n")
    assert session_start_output(folder, session, home) == whole(folder)


def test_where_dispatch_is_off_a_session_starts_with_the_text_before_dispatch(tmp_path: Path) -> None:
    folder = plugin_folder(REPO_ROOT)
    home, session, _ = places(tmp_path)
    (home / ".claude" / "CLAUDE.md").write_text(f"@{folder / PRINCIPLES}\n")
    assert in_cranepm(folder) == BEFORE_DISPATCH
    assert session_start_output(folder, session, home) == BEFORE_DISPATCH


@pytest.mark.parametrize("value", ["on", " on\n", "", "off", "1", "on on"])
def test_a_session_where_dispatch_is_on_is_sent_to_run_the_work_itself(tmp_path: Path, value: str,
                                                                        monkeypatch: pytest.MonkeyPatch) -> None:
    """The start-up text follows the place's dispatch setting as the guard reads it."""
    folder = plugin_folder(REPO_ROOT)
    home, session, _ = places(tmp_path)
    (home / ".claude" / "CLAUDE.md").write_text(f"@{folder / PRINCIPLES}\n")
    monkeypatch.setenv(DISPATCH_ENV, value)
    on = dispatch_on()
    printed = session_start_outputs(folder, session, home, dispatch=value)[0]
    assert printed == in_cranepm(folder, dispatch=on)
    assert ("`cranepm run start`" in printed and "${CLAUDE_PLUGIN_ROOT}" not in printed
            and f"{folder}/agents/lead.md" in printed) == on
    assert ("Only a request to run the work goes to the lead" in printed) != on


def test_the_working_principles_name_no_role_of_cranepm() -> None:
    principles = (PLUGIN / PRINCIPLES).read_text()
    assert "CranePM, the human who holds the work" not in principles
    assert "In CranePM, the human who holds the work is the user" in (PLUGIN / IN_CRANEPM).read_text()


def test_a_planted_hook_that_prints_another_file_is_found(tmp_path: Path) -> None:
    folder = plugin_folder(scratch(tmp_path / "copy"))
    script = folder / "hooks" / "session-start.sh"
    script.write_text(script.read_text().replace(f"/{PRINCIPLES}\"", "/decision-method.md\""))
    home, session, _ = places(tmp_path)
    assert session_start_output(folder, session, home) != whole(folder)


def test_the_principles_hooks_output_fits_under_the_cap(tmp_path: Path) -> None:
    folder = plugin_folder(REPO_ROOT)
    home, session, _ = places(tmp_path)
    assert 1_000 < len(session_start_output(folder, session, home)) <= HOOK_OUTPUT_CAP


def test_a_planted_growth_past_the_cap_is_found(tmp_path: Path) -> None:
    folder = plugin_folder(scratch(tmp_path / "copy"))
    (folder / PRINCIPLES).write_text((folder / PRINCIPLES).read_text() * 2)
    home, session, _ = places(tmp_path)
    assert len(session_start_output(folder, session, home)) > HOOK_OUTPUT_CAP


def test_every_file_the_hooks_and_skills_name_is_in_the_plugin() -> None:
    found = named_files(plugin_folder(REPO_ROOT))
    assert set(found) == {"hooks/hooks.json", "hooks/guard.sh", "hooks/place.sh", "hooks/refused.sh",
                          "hooks/session-start.sh",
                          "hooks/shell-prefix.sh", IN_CRANEPM, RUN_BY_LEAD, RUN_BY_SESSION,
                          "skills/governance/SKILL.md",
                          "skills/trace-decision/SKILL.md", *(f"{name}.md" for name in SUBAGENTS)}
    assert found == {name: [] for name in found}


def test_a_planted_file_outside_the_plugin_is_found(tmp_path: Path) -> None:
    folder = plugin_folder(scratch(tmp_path))
    skill = folder / "skills" / "trace-decision" / "SKILL.md"
    skill.write_text(skill.read_text() + "\nSee `${CLAUDE_PLUGIN_ROOT}/../manual/start.md`.\n")
    assert named_files(folder)["skills/trace-decision/SKILL.md"] == ["../manual/start.md"]


def test_every_cranepm_command_the_skills_run_is_a_command_of_the_cli() -> None:
    folder = plugin_folder(REPO_ROOT)
    found = unknown_commands(folder)
    assert all(COMMAND.findall(path.read_text()) for path in instructions(folder).values())
    assert found == {name: [] for name in ("governance", "trace-decision", *SUBAGENTS)}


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
    """Each skill and subagent with the `cranepm` commands it gives that hold more shell than one plain command."""
    return {name: [span for span in SPAN.findall(path.read_text()) if SHELL.search(span)]
            for name, path in instructions(folder).items()}


def test_every_cranepm_command_the_skills_run_is_one_plain_command(tmp_path: Path) -> None:
    assert shell_commands(plugin_folder(REPO_ROOT)) == {name: [] for name in ("governance", "trace-decision", *SUBAGENTS)}
    folder = plugin_folder(scratch(tmp_path))
    skill = folder / "skills" / "governance" / "SKILL.md"
    skill.write_text(skill.read_text().replace("--note-file <file>`", "--note \"$(cat <<'EOF' ... EOF)\"`", 1))
    assert shell_commands(folder)["governance"] == ["cranepm onboard <folder> --project <id> --note \"$(cat <<'EOF' ... EOF)\""]


def test_each_skill_is_invoked_by_its_plugins_name() -> None:
    folder = plugin_folder(REPO_ROOT)
    plugin = json.loads((folder / ".claude-plugin" / "plugin.json").read_text())["name"]
    found = invocations(folder)
    assert found == {name: [f"/{plugin}:{name}"] for name in found} and set(found) == {"governance", "trace-decision"}
    readme = README_FILE.read_text()
    assert all(f"`/{plugin}:{name}`" in readme for name in found)


def test_a_planted_bare_invocation_is_found(tmp_path: Path) -> None:
    folder = plugin_folder(scratch(tmp_path))
    skill = folder / "skills" / "governance" / "SKILL.md"
    skill.write_text(skill.read_text().replace("Invoked as /cranepm:governance.", "Invoked as /governance."))
    assert invocations(folder)["governance"] == ["/governance"]


def frontmatter(path: Path) -> dict[str, str]:
    """A subagent definition's frontmatter, one `key: value` to a line."""
    match = FRONTMATTER.match(path.read_text())
    assert match, path
    return dict(line.split(": ", 1) for line in match[1].splitlines())


def own_model_or_effort(folder: Path) -> dict[str, list[str]]:
    """Each subagent with what it sets of its own for its model or its effort: a model other than the one
    it inherits, or any effort."""
    found = {}
    for name, path in instructions(folder).items():
        if name.startswith("agents/"):
            fields = frontmatter(path)
            found[name] = [f"{key}: {fields[key]}" for key in ("model", "effort")
                           if key in fields and (key, fields[key]) != ("model", INHERITED_MODEL)]
            if "model" not in fields:
                found[name].append("model unset")
    return found


def test_every_subagent_runs_the_model_and_effort_of_the_agent_that_starts_it() -> None:
    assert own_model_or_effort(plugin_folder(REPO_ROOT)) == {name: [] for name in SUBAGENTS}


@pytest.mark.parametrize("before, after, found", [("model: inherit", "model: sonnet", "model: sonnet"),
                                                  ("model: inherit", "model: inherit\neffort: high", "effort: high"),
                                                  ("model: inherit\n", "", "model unset")])
def test_a_planted_model_or_effort_of_a_subagents_own_is_found(tmp_path: Path, before: str, after: str,
                                                                found: str) -> None:
    folder = plugin_folder(scratch(tmp_path))
    worker = folder / "agents" / "worker.md"
    worker.write_text(worker.read_text().replace(before, after, 1))
    assert own_model_or_effort(folder)["agents/worker"] == [found]


def worker_tools_open(folder: Path) -> list[str]:
    """The tools the worker's definition opens to it that it should not hold: each tool of WORKER_DENIED it
    lists, or every tool, when it lists none."""
    fields = frontmatter(folder / "agents" / "worker.md")
    if "tools" not in fields:
        return ["tools unset"]
    tools = [tool.strip() for tool in fields["tools"].split(",")]
    return [tool for tool in WORKER_DENIED if tool in tools]


def test_the_worker_lists_its_tools_without_the_message_tool() -> None:
    assert worker_tools_open(plugin_folder(REPO_ROOT)) == []


@pytest.mark.parametrize("before, after, found", [("Agent\n", "Agent, SendMessage\n", "SendMessage"),
                                                  ("Agent\n", "Agent, TaskStop\n", "TaskStop"),
                                                  ("tools: ", "no-tools: ", "tools unset")])
def test_a_planted_open_tool_of_the_worker_is_found(tmp_path: Path, before: str, after: str, found: str) -> None:
    folder = plugin_folder(scratch(tmp_path))
    worker = folder / "agents" / "worker.md"
    worker.write_text(worker.read_text().replace(before, after, 1))
    assert worker_tools_open(folder) == [found]


def stop_unready(folder: Path, root: Path) -> list[str]:
    """What keeps a request to report the ready work from being answered without the lead, or the lead from
    stopping its workers: the lead's tools without LEAD_STOPS; its description, or the session's start-up text, not
    sending a request to report to REPORT_ONLY; a description of halt, in the lead, the spec or the manual, without
    its known limit."""
    lead = (folder / "agents" / "lead.md").read_text()
    tools = [tool.strip() for tool in frontmatter(folder / "agents" / "lead.md").get("tools", "").split(",")]
    broken = [] if LEAD_STOPS in tools else [f"lead: no {LEAD_STOPS}"]
    description = frontmatter(folder / "agents" / "lead.md").get("description", "")
    broken += [] if "report" in description and REPORT_ONLY in description else ["lead: report not routed"]
    broken += [] if REPORT_ONLY in (folder / IN_CRANEPM).read_text() else [f"{IN_CRANEPM}: report not routed"]
    for name, text in (("lead", lead), (SPEC.as_posix(), (root / SPEC).read_text()),
                       ("manual/onboard.md", (root / "manual" / "onboard.md").read_text())):
        broken += [] if "cranepm run halt" in text and CHILDREN_LIMIT in text else [f"{name}: halt without its limit"]
    return broken


def test_the_lead_stops_its_workers_and_a_request_to_report_goes_around_it() -> None:
    assert stop_unready(plugin_folder(REPO_ROOT), REPO_ROOT) == []


def test_a_planted_lead_without_its_stop_its_routing_or_its_limit_is_found(tmp_path: Path) -> None:
    folder = plugin_folder(scratch(tmp_path))
    root = repository_copy(tmp_path / "root", [SPEC, Path("manual") / "onboard.md"])
    lead = folder / "agents" / "lead.md"
    plant(lead, ", TaskStop\n", "\n", 1)
    plant(lead, CHILDREN_LIMIT, "an issue")
    plant(folder / IN_CRANEPM, REPORT_ONLY, "the brief")
    plant(root / "manual" / "onboard.md", CHILDREN_LIMIT, "an issue")
    assert stop_unready(folder, root) == [f"lead: no {LEAD_STOPS}", f"{IN_CRANEPM}: report not routed",
                                          "lead: halt without its limit", "manual/onboard.md: halt without its limit"]


def principles_unnamed(folder: Path) -> list[str]:
    """The files of the principles and the method that the worker does not name under the plugin's root,
    which a task brief says a worker reads there."""
    text = (folder / "agents" / "worker.md").read_text()
    return [name for name in (PRINCIPLES, "decision-method.md") if f"${{CLAUDE_PLUGIN_ROOT}}/{name}" not in text]


def test_the_worker_reads_the_principles_and_the_method_in_the_plugin() -> None:
    assert principles_unnamed(plugin_folder(REPO_ROOT)) == []
    assert PRINCIPLES in PRINCIPLES_POINTER and "decision-method.md" in PRINCIPLES_POINTER


def test_a_planted_worker_without_the_method_is_found(tmp_path: Path) -> None:
    folder = plugin_folder(scratch(tmp_path))
    worker = folder / "agents" / "worker.md"
    worker.write_text(worker.read_text().replace("${CLAUDE_PLUGIN_ROOT}/decision-method.md", "the decision method"))
    assert principles_unnamed(folder) == ["decision-method.md"]


def checks_misnamed(folder: Path, place_check: str) -> list[str]:
    """What the worker's definition gets wrong of the checks it runs before it reports: the targeted tests, or the
    command that records them for its report, unnamed, or the place's full check named, which `cranepm merge`
    runs once for the task."""
    text = (folder / "agents" / "worker.md").read_text()
    record = RECORD_COMMAND.split(" <")[0]
    return [*(f"no {name}" for name in (TARGETED, record) if name not in text), *([place_check] if place_check in text else [])]


PUBLIC_LANDING_CHECK = "make full"  # CONTRIBUTING's check where work lands, in a copy with no place's marker


def place_check() -> str:
    """The check this repository's marker names, the one `cranepm merge` runs before a branch lands; in the public
    copy, which keeps the marker private (copy.bara.sky's PRIVATE), the check a pull request lands with."""
    if not (REPO_ROOT / MARKER).exists():
        return PUBLIC_LANDING_CHECK
    check = read_marker(REPO_ROOT / MARKER, ".").check
    assert check is not None
    return check


def test_the_worker_runs_the_tests_of_what_it_changed_and_the_merge_runs_the_full_check() -> None:
    assert checks_misnamed(plugin_folder(REPO_ROOT), place_check()) == []


def test_a_planted_worker_that_runs_the_full_check_is_found(tmp_path: Path) -> None:
    folder = plugin_folder(scratch(tmp_path))
    worker = folder / "agents" / "worker.md"
    worker.write_text(worker.read_text().replace(TARGETED, f"`{place_check()}`", 1))
    assert checks_misnamed(folder, place_check()) == [f"no {TARGETED}", place_check()]


def test_a_planted_worker_that_records_nothing_is_found(tmp_path: Path) -> None:
    folder = plugin_folder(scratch(tmp_path))
    worker = folder / "agents" / "worker.md"
    worker.write_text(worker.read_text().replace("`cranepm record-check \"<the command you ran>\"`", "a note"))
    assert checks_misnamed(folder, place_check()) == ["no cranepm record-check"]


def found_checks_unparsed(folder: Path) -> list[str]:
    """The lead's `cranepm check-found` commands, which decide from the plan whether it starts a task a worker
    added, that the CLI's parser refuses once each placeholder is filled; the lead gives at least one."""
    commands = FOUND_CHECK.findall((folder / "agents" / "lead.md").read_text())
    assert commands, "the lead runs no cranepm check-found"
    parser, refused = build_parser(), []
    for command in commands:
        try:
            parser.parse_args(PLACEHOLDER.sub("x", command).split()[1:])
        except SystemExit:
            refused.append(command)
    return refused


def test_the_lead_checks_each_found_task_as_the_cli_takes_it(capsys: pytest.CaptureFixture[str]) -> None:
    assert found_checks_unparsed(plugin_folder(REPO_ROOT)) == []


def test_a_planted_check_the_cli_refuses_is_found(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    folder = plugin_folder(scratch(tmp_path))
    lead = folder / "agents" / "lead.md"
    lead.write_text(lead.read_text().replace("check-found <id> --by", "check-found <id> --found-by"))
    assert found_checks_unparsed(folder) == ["cranepm check-found <id> --found-by <the worker's task> --since <run's start>"]


def flow_unpointed(folder: Path, spec: Path) -> list[str]:
    """What breaks the found-work flow's one drawing: each subagent that does not name the plugin's
    found-work.md by the plugin's root, the spec when it does not point to it, and the file when it does not
    draw the flow in one diagram."""
    broken = [f"{name}: no {FOUND_WORK}" for name in SUBAGENTS
              if f"${{CLAUDE_PLUGIN_ROOT}}/{FOUND_WORK}" not in (folder / f"{name}.md").read_text()]
    broken += [] if f"`method/{FOUND_WORK}`" in spec.read_text() else [f"{SPEC.as_posix()}: no method/{FOUND_WORK}"]
    drawn = (folder / FOUND_WORK).read_text().count(DIAGRAM) if (folder / FOUND_WORK).is_file() else 0
    return broken + ([] if drawn == 1 else [f"{FOUND_WORK}: {drawn} diagrams"])


def test_the_lead_the_worker_and_the_spec_point_to_the_one_drawing_of_found_work() -> None:
    assert flow_unpointed(plugin_folder(REPO_ROOT), REPO_ROOT / SPEC) == []


def test_a_planted_missing_pointer_or_drawing_is_found(tmp_path: Path) -> None:
    folder = plugin_folder(scratch(tmp_path))
    spec = tmp_path / SPEC
    spec.parent.mkdir()
    spec.write_text((REPO_ROOT / SPEC).read_text().replace(f"`method/{FOUND_WORK}`", "the found-work flow"))
    worker = folder / "agents" / "worker.md"
    worker.write_text(worker.read_text().replace(f"${{CLAUDE_PLUGIN_ROOT}}/{FOUND_WORK}", "the spec"))
    drawing = folder / FOUND_WORK
    drawing.write_text(drawing.read_text().replace(DIAGRAM, "```text"))
    assert flow_unpointed(folder, spec) == [f"agents/worker: no {FOUND_WORK}", f"{SPEC.as_posix()}: no method/{FOUND_WORK}",
                                            f"{FOUND_WORK}: 0 diagrams"]


def run_start_sources(folder: Path) -> list[str]:
    """Where the lead takes the run's start from: `cranepm run start`, which records and prints it, and any
    second source, a `git rev-parse` of the data home's HEAD, which could read a later revision."""
    lead = (folder / "agents" / "lead.md").read_text()
    return [source for source in ("cranepm run start", "rev-parse") if source in lead]


def test_the_lead_takes_the_runs_start_from_run_start_alone() -> None:
    assert run_start_sources(plugin_folder(REPO_ROOT)) == ["cranepm run start"]


def test_a_planted_second_source_of_the_runs_start_is_found(tmp_path: Path) -> None:
    folder = plugin_folder(scratch(tmp_path))
    lead = folder / "agents" / "lead.md"
    lead.write_text(lead.read_text().replace("- `cranepm load` names the data home.",
                                             "- `cranepm load` names the data home; `git rev-parse HEAD` there is the run's start."))
    assert run_start_sources(folder) == ["cranepm run start", "rev-parse"]
