"""`cranepm onboard <folder> --project <id>`: make a folder a place of a project.

It writes the two records of the link together, each only when it differs from what
onboarding wants:
- the marker `.cranepm` in the folder, naming the project, with every other key it holds kept, so a marker
  already naming the project is left as it is (cranepm/cli/places.py `marked`);
- the folder's path relative to the workspace, added to the places of the project's node in the data
  home's nodes.jsonl, committed there alone, as every writer of one node commits its change
  (`commit_node`, cranepm/cli/datahome.py), before any other change is made, so a refused commit
  changes nothing.
A project exists only with its governance, so the GOVERNANCE.md is written in the folder first
and the folder onboarded after: onboarding reads the folder's GOVERNANCE.md
and the one the project's pointer names, and refuses when neither states the project's purpose,
intent and objectives. When the project's pointer names no GOVERNANCE.md the reader accepts,
onboarding points it to the folder's.
In a repository other than the data home's it also prepares the repository to commit in the
convention; the data home's own commits are CranePM's records, which name the task each records and
count as work on none, so the data home, or a folder in its repository, takes the place's two
records alone (`is_data_home`):
- the local commit-msg hook (in the repository's hooks directory, never tracked), which runs
  `cranepm check-commit`, so the rules stay in CranePM (cranepm/cli/commits.py), by CranePM's own interpreter
  whatever PATH holds (HOOK_COMMAND, cranepm/cli/hook.py);
- beside it the post-commit hook, which runs `cranepm status --commit HEAD`, so each commit's effect on
  its task reaches the data home through the status command (cranepm/cli/status.py), and the post-merge
  hook, which runs `cranepm status --commit ORIG_HEAD..HEAD`, so the close a merge brings onto the main
  branch reaches it too, since git runs no post-commit hook for a fast-forward or a merge's own commit;
- the commit template under the repository's git directory, and `git config commit.template`;
- in the repository's agent instructions (CLAUDE.md when present, else AGENTS.md, the file Claude Code
  reads when no CLAUDE.md is present): the import of the folder's GOVERNANCE.md (GOVERNANCE_IMPORT),
  when the folder is the repository's top and its GOVERNANCE.md states the project's why, so every
  session and subagent there loads the governance whole; and the agent line, the work steps in one
  sentence (AGENT_LINE, cranepm/cli/work_steps.py), which replaces an earlier
  form of the line where one stands (EARLIER_AGENT_LINES). The instructions are that file and each file
  of the repository it imports, as Claude Code reads them (`instruction_files`), so a line any of them
  holds is held, an earlier form is rewritten in the file that holds it, and a line none holds is added
  to the file itself. An import standing outside a fenced block and a code span, on a line of its own or
  within prose, as `@./GOVERNANCE.md` too, is kept as it is (`imports`).
- the commit of the place's own record of the onboarding (`commit_place`), under the data home's lock with
  the data home's commit, so no other writer falls between them; the post-commit hook it runs takes no lock
  for it, since it names a project (cranepm/cli/main.py `status_command`): the marker, the agent instructions'
  lines and the folder's GOVERNANCE.md the project is brought in with, the marker and the lines each as
  the last commit's file with onboarding's change made, committed alone (`commit_alone`,
  cranepm/cli/datahome.py), so a change the repository holds uncommitted stays uncommitted. Its subject
  names the project, `chore(<project id>): onboarded, <title>` (cranepm/cli/commits.py RECORD_TYPE), as the
  data home's own commit does, so the hook it installed accepts it and no task is made up for it; its
  body carries the note given, the decision record that brings the governance in.
A hook that onboarding did not write is never overwritten: the plan lists the hook it would write
there once that one is moved aside, naming it (`foreign_hooks`), so a dry run lists every change and
then names each such hook, and onboarding itself changes nothing while one stands. A hook it wrote
is rewritten when its text is not the current one, and a folder whose marker
names another project, or that another project already expects, is refused: a place belongs
to one project. Every change is checked before any is made: nodes.jsonl, once changed, loads as
`cranepm load` reads it, and is written in its canonical form.
"""

import os
import re
import subprocess
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from cranepm import TECHNICAL_NAME
from cranepm.cli.commits import RECORD_TYPE, commit_template
from cranepm.cli.datahome import WORKSPACE_KEY, checked_nodes, commit_alone, commit_node, data_home_env
from cranepm.cli.edit import changed_fields
from cranepm.cli.governance import governance_path, pointer_text, read_governance_file
from cranepm.cli.hook import HOOK_COMMAND
from cranepm.cli.inputs import InputError, short
from cranepm.cli.nodes import NODES_FILE, named, read_records
from cranepm.cli.places import GOVERNANCE_FILE, MARKER, PROJECT_KEY, marked, read_marker
from cranepm.cli.work_steps import AGENT_LINE

HOOK_MARKER = f"# installed by {TECHNICAL_NAME} onboard"
# The markers of the hooks onboard wrote under an earlier name: a hook carrying one is its own, rewritten.
EARLIER_HOOK_MARKERS = ("# installed by cpm onboard",)
HOOK = f"""#!/bin/sh
{HOOK_MARKER}: checks the commit message against the convention.
exec {HOOK_COMMAND} check-commit "$1"
"""
POST_HOOK = f"""#!/bin/sh
{HOOK_MARKER}: records the commit's effect on its task in the data home.
exec {HOOK_COMMAND} status --commit HEAD --repo "$(git rev-parse --show-toplevel)"
"""
MERGE_HOOK = f"""#!/bin/sh
{HOOK_MARKER}: records in the data home the closes the merge brought onto the main branch.
exec {HOOK_COMMAND} status --commit ORIG_HEAD..HEAD --repo "$(git rev-parse --show-toplevel)"
"""
HOOKS = (("commit-msg", HOOK), ("post-commit", POST_HOOK), ("post-merge", MERGE_HOOK))  # each hook's name and text
# Every earlier form of AGENT_LINE (cranepm/cli/work_steps.py), newest last, each kept literal: running onboard
# again rewrites one in place.
EARLIER_AGENT_LINES = (
    "Before working on a task, run `cpm brief <id>`; commit as `<type>(<id>): <summary>`.",
    "Before working on a task, run `cpm brief <id>`; commit as `<type>(<id>): <summary>`; "
    "add work found along the way with `cpm add task` under the goal it serves, "
    "and correct a task with `cpm edit <id>`.",
    "Before working on a task, run `cranepm brief <id>`; commit as `<type>(<id>): <summary>`; "
    "add work found along the way with `cranepm add task` under the goal it serves, "
    "and correct a task with `cranepm edit <id>`.",
    "Before working on a task, run `cranepm brief <id>` and start it with "
    "`cranepm status <id> in_progress` before your first edit; commit as `<type>(<id>): <summary>`; "
    "add work found along the way with `cranepm add task` under the goal it serves, "
    "and correct a task with `cranepm edit <id>`.",
)
# The line that loads a place's GOVERNANCE.md into every session started there, relative to the agent
# instructions beside it, so the tracked file names no path of the machine.
GOVERNANCE_IMPORT = f"@{GOVERNANCE_FILE}"
# An import, `@<file>` at a line's start or after a space, its path ending at the first space a backslash does
# not escape, resolved relative to the file it stands in: Claude Code's own pattern, `(?:^|\s)@((?:[^\s\\]|\\ )+)`.
_IMPORT = re.compile(r"(?:^|(?<=\s))@((?:[^\s\\]|\\ )+)")
_CODE_SPAN = re.compile(r"(?<!`)(`+)(?!`).+?(?<!`)\1(?!`)")  # a code span, whose text Claude Code reads as code
_FENCE = re.compile(r"^\s*(```|~~~)")
# The agent instructions onboarding writes in a new file, at a place holding its GOVERNANCE.md.
AGENT_INSTRUCTIONS = f"{GOVERNANCE_IMPORT}\n\n{AGENT_LINE}\n"
AGENTS_FILE = "AGENTS.md"  # the agent instructions every agent tool reads, Claude Code too when no CLAUDE.md is present
TEMPLATE_NAME = "cranepm-commit-template"


class OnboardError(Exception):
    """The repository cannot be onboarded as asked."""


@dataclass(frozen=True)
class Change:
    """One change onboarding makes: what, where, and (for a file) the full new contents; a change to
    nodes.jsonl that another change's contents carry has none of its own. The write of nodes.jsonl
    carries the project's node before and after, the change its commit holds, with the folder's place."""
    description: str
    path: Path
    contents: str | None = None
    executable: bool = False
    config_value: str | None = None
    node: tuple[dict[str, Any], dict[str, Any], str] | None = None
    foreign: bool = False  # a hook stands at `path` that onboarding did not write
    commit: tuple[dict[str, str], str] | None = None  # the place's commit: each path from the top and its text, the subject


def _git(repo: Path, *args: str) -> str:
    result = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True)
    if result.returncode != 0:
        raise OnboardError(f"{short(repo)}: git {' '.join(args)} failed: {result.stderr.strip()}")
    return result.stdout.strip()


def _git_path(repo: Path, name: str) -> Path:
    path = Path(_git(repo, "rev-parse", "--git-path", name))
    return path if path.is_absolute() else (repo / path).resolve()


def planned_changes(folder: Path, project: str, workspace: Path | None, home: Path) -> list[Change]:
    """What onboarding would change to make `folder` a place of `project`, in order; empty when it
    already is one. `workspace` is the folder places are recorded under; `home` is the data home."""
    if not folder.is_dir():
        raise OnboardError(f"{short(folder)} is not a directory")
    if workspace is None:
        raise OnboardError(f"no workspace is set: set {WORKSPACE_KEY}, the folder places are recorded relative to, in the "
                           "settings, then onboard the folder")
    folder, workspace = folder.resolve(), workspace.expanduser().resolve()
    if folder != workspace and workspace not in folder.parents:
        raise OnboardError(f"{short(folder)} is not under the workspace {short(workspace)}; a place is a folder under the workspace")
    place = folder.relative_to(workspace).as_posix()
    changes = _place_changes(folder, place, project, home, workspace)
    inside = subprocess.run(["git", "-C", str(folder), "rev-parse", "--show-toplevel"], capture_output=True, text=True)
    if inside.returncode == 0 and not is_data_home(folder, home):
        changes += _repository_changes(folder, project)
        title = next(r["title"] for r in read_records(home) if r["id"] == project)
        arriving = any(c.node is not None and c.node[2] not in c.node[0].get("places", []) for c in changes)
        changes += _place_commit(folder, project, title, arriving)
    return changes


def is_data_home(folder: Path, home: Path) -> bool:
    """Whether `folder` lies in the data home's repository, whose commits are CranePM's own records: the
    data home itself, or, outside git, a folder within it."""
    def top(path: Path) -> Path | None:
        found = subprocess.run(["git", "-C", str(path), "rev-parse", "--show-toplevel"], capture_output=True,
                               text=True, env=data_home_env())
        return Path(found.stdout.strip()).resolve() if found.returncode == 0 else None
    home_top = top(home)
    if home_top is None:
        return folder.resolve() == home.resolve() or home.resolve() in folder.resolve().parents
    return top(folder) == home_top


def _place_changes(folder: Path, place: str, project: str, home: Path, workspace: Path) -> list[Change]:
    """The marker and the place in the project's node: the two records of the link."""
    changes: list[Change] = []
    marker = folder / MARKER
    if marker.exists():
        found = read_marker(marker, place)
        if found.project is not None and found.project != project:
            raise OnboardError(f"{short(marker)} names project {found.project}; a place belongs to one project")
        text = marker.read_text()
        wanted = _marked(text, project, marker)
        if wanted != text:
            changes.append(Change(f"rewrite the marker {short(marker)}", marker, wanted))
    else:
        changes.append(Change(f"write the marker {short(marker)}", marker, _marked(None, project, marker)))

    path = home / NODES_FILE
    records = read_records(home)
    raw = next((r for r in records if r["id"] == project), None)
    if raw is None or raw["kind"] != "project":
        raise OnboardError(f"no project {project} in {short(path)}; a project enters the data home as its node first")
    pointer = raw.get("governance")
    in_folder = folder / GOVERNANCE_FILE
    pointed = bool(pointer) and _states_the_why(governance_path(pointer, f"project {project}", home, workspace), project)
    if not pointed and not _states_the_why(in_folder, project):
        named = f" or the one its pointer names ({pointer})" if pointer else ""
        raise OnboardError(f"project {project}: no purpose, intent and objectives in {short(in_folder)}{named}; a project exists only "
                           "with its governance, so write its GOVERNANCE.md in the folder first, then onboard it")
    for other in records:
        if other["id"] != project and place in other.get("places", []):
            raise OnboardError(f"project {other['id']} already expects {place}; a place belongs to one project")
    changed = dict(raw)
    if not pointed:
        changed["governance"] = pointer_text(in_folder, home, workspace)
        changes.append(Change(f"point the governance of project {project} to {changed['governance']}", path))
    places = list(raw.get("places", []))
    if place not in places:
        changed["places"] = [*places, place]
        changes.append(Change(f"add the place {place} to project {project}", path))
    if changed != raw:
        text, _ = checked_nodes(home, [changed if r is raw else r for r in records])
        changes[-1] = Change(f"{changes[-1].description} in {short(path)}", path, text,  # the one write carries both
                             node=(raw, changed, place))
    return changes


def _marked(text: str | None, project: str, marker: Path) -> str:
    """Marker `text` naming `project` with every other key it holds kept (places.py `marked`), or refused naming the
    marker, when its project key cannot be set keeping the others."""
    made = marked(text, project)
    if made is None:
        raise OnboardError(f"{short(marker)}: its {PROJECT_KEY} key cannot be set keeping its other keys; write "
                           f"{PROJECT_KEY} = \"{project}\" on a line of its own, then onboard the folder")
    return made


def _states_the_why(governance: Path, project: str) -> bool:
    """Whether `governance` is a GOVERNANCE.md the reader accepts, which states purpose, intent and objectives."""
    if not governance.is_file():
        return False
    try:
        read_governance_file(governance, f"project {project}")
    except InputError:
        return False
    return True


def _repository_changes(folder: Path, project: str) -> list[Change]:
    """The commit-msg, post-commit and post-merge hooks (HOOKS), the commit template and its setting, and the agent instructions'
    import of the governance and their line."""
    top = Path(_git(folder, "rev-parse", "--show-toplevel")).resolve()
    changes: list[Change] = []

    for name, wanted_hook in HOOKS:
        hook = _git_path(top, "hooks") / name
        if hook.exists():
            current = hook.read_text()
            if not any(marker in current for marker in (HOOK_MARKER, *EARLIER_HOOK_MARKERS)):
                changes.append(Change(f"write the {name} hook {short(hook)}, once the hook there, which {TECHNICAL_NAME} "
                                      "onboard did not write, is moved aside", hook, wanted_hook, executable=True,
                                      foreign=True))
            elif current != wanted_hook:
                changes.append(Change(f"rewrite the {name} hook {short(hook)}", hook, wanted_hook, executable=True))
        else:
            changes.append(Change(f"write the {name} hook {short(hook)}", hook, wanted_hook, executable=True))

    template = _git_path(top, TEMPLATE_NAME)
    wanted = commit_template()
    if not template.exists() or template.read_text() != wanted:
        changes.append(Change(f"write the commit template {short(template)}", template, wanted))
    configured = subprocess.run(["git", "-C", str(top), "config", "--local", "--get", "commit.template"],
                                capture_output=True, text=True).stdout.strip()
    if configured != str(template):
        changes.append(Change(f"set git config commit.template {short(template)}", top, config_value=str(template)))

    made, texts = _instructed(folder, project, top, lambda path: path.read_text() if path.is_file() else None)
    last = {path: i for i, (_, path) in enumerate(made)}  # each file's last change carries its whole new text
    changes += [Change(description, path, texts[path] if last[path] == i else None)
                for i, (description, path) in enumerate(made)]
    return changes


def _instructions(top: Path) -> Path:
    """The repository's agent instructions: CLAUDE.md when present, else AGENTS.md."""
    return top / "CLAUDE.md" if (top / "CLAUDE.md").exists() else top / AGENTS_FILE


def instruction_files(root: Path, top: Path, read: Callable[[Path], str | None]) -> dict[Path, str]:
    """The agent instructions `root`, with its text as `read` gives it, empty where it gives none, then each
    file of the repository at `top` it imports, directly or through another (`imports`), with its text. A
    file `read` gives no text for, or outside the repository, which no other clone holds, is left out."""
    texts = {root: read(root) or ""}
    pending = [root]
    while pending:
        importing = pending.pop(0)
        for path in imports(importing, texts[importing]):
            if path not in texts and top in path.parents and (text := read(path)) is not None:
                texts[path] = text
                pending.append(path)
    return texts


def _instructed(folder: Path, project: str, top: Path,
                read: Callable[[Path], str | None]) -> tuple[list[tuple[str, Path]], dict[Path, str]]:
    """The repository's agent instructions, each file's text as `read` gives it (`instruction_files`), with the
    import of the governance and the agent line onboarding wants in them: each change described with the file
    it is made in, and each file changed with its new text."""
    root = _instructions(top)
    texts = instruction_files(root, top, read)
    made: list[tuple[str, Path]] = []
    changed: dict[Path, str] = {}

    def change(verb: str, path: Path, line: str, text: str) -> None:
        made.append((f"{verb} {short(path)}: {line}", path))
        texts[path] = changed[path] = text

    governance = folder.resolve() / GOVERNANCE_FILE
    if folder.resolve() == top and _states_the_why(governance, project) \
            and not any(governance in imports(path, text) for path, text in texts.items()):
        change(_verb(root, texts[root]), root, GOVERNANCE_IMPORT, _appended(texts[root], GOVERNANCE_IMPORT))
    if not any(AGENT_LINE in text for text in texts.values()):
        for path, text in list(texts.items()):
            lines = text.splitlines(keepends=True)
            earlier = [i for i, line in enumerate(lines) if line.rstrip("\r\n") in EARLIER_AGENT_LINES]
            for i in earlier:
                lines[i] = AGENT_LINE + lines[i][len(lines[i].rstrip("\r\n")):]
            if earlier:
                change("rewrite the line in", path, AGENT_LINE, "".join(lines))
        if not any(AGENT_LINE in text for text in texts.values()):
            change(_verb(root, texts[root]), root, AGENT_LINE, _appended(texts[root], AGENT_LINE))
    return made, changed


def _place_commit(folder: Path, project: str, title: str, arriving: bool) -> list[Change]:
    """The commit of onboarding's record in the place's repository, or none when its last commit holds it:
    the marker and the agent instructions, each the last commit's text with onboarding's change made, and the
    folder's GOVERNANCE.md as it stands when the last commit holds none there or the folder is `arriving`,
    becoming a place of the project now, so the governance the project is brought in with is committed and
    a revision in progress in a place onboarded before stays uncommitted. A path the repository ignores is
    left out, as `git add` without -f takes none: a repository that keeps these files out of its history keeps them out."""
    top = Path(_git(folder, "rev-parse", "--show-toplevel")).resolve()
    folder = folder.resolve()
    files: dict[str, str] = {}
    marker = (folder / MARKER).relative_to(top).as_posix()
    last_marker = _committed(top, marker)
    wanted = _marked(last_marker, project, folder / MARKER)
    if wanted != last_marker:
        files[marker] = wanted
    governance = folder / GOVERNANCE_FILE
    committed = _committed(top, governance.relative_to(top).as_posix())
    if _states_the_why(governance, project) and (committed is None or arriving) and committed != governance.read_text():
        files[governance.relative_to(top).as_posix()] = governance.read_text()
    _, texts = _instructed(folder, project, top, lambda path: _committed(top, path.relative_to(top).as_posix()))
    files |= {path.relative_to(top).as_posix(): text for path, text in texts.items()}
    ignored = [path for path in files if _ignored(top, path)]
    files = {path: text for path, text in files.items() if path not in ignored}
    if not files:
        return []
    subject = f"{RECORD_TYPE}({project}): onboarded, {title}"
    return [Change(f"commit {', '.join(sorted(files))} in {short(top)} as {subject}", top, commit=(files, subject))]


def _ignored(top: Path, path: str) -> bool:
    """Whether the repository ignores the untracked `path`, from its top, so `git add` would leave it out."""
    return subprocess.run(["git", "-C", str(top), "check-ignore", "-q", "--", path]).returncode == 0


def _committed(top: Path, path: str) -> str | None:
    """The file at `path`, from the repository's top, as its last commit holds it; None when it holds none."""
    shown = subprocess.run(["git", "-C", str(top), "show", f"HEAD:{path}"], capture_output=True, text=True)
    return shown.stdout if shown.returncode == 0 else None


def commit_place(changes: list[Change], note: str | None) -> str | None:
    """Make the place's commit the plan holds, its body the note, then the by-line; return its short hash, or
    None when the plan holds none. The repository's index is set to the commit for its paths, so the
    working files keep every change beside onboarding's, uncommitted. A commit git refuses keeps the
    files written, and is refused naming git's reason and the files left uncommitted."""
    planned = next((c for c in changes if c.commit is not None), None)
    if planned is None or planned.commit is None:
        return None
    files, subject = planned.commit
    by = f"Onboarded by {TECHNICAL_NAME} onboard: {', '.join(sorted(files))}."
    message = "\n\n".join([subject, *([note.strip()] if note and note.strip() else []), by]) + "\n"
    made = commit_alone(planned.path, files, message, os.environ)
    if made.returncode != 0:
        raise OnboardError(f"{short(planned.path)}: the commit of onboarding's record failed, so "
                           f"{', '.join(sorted(files))} stand uncommitted: {(made.stderr or made.stdout).strip()}")
    _git(planned.path, "reset", "-q", "--", *files)
    return _git(planned.path, "rev-parse", "--short", "HEAD")


def imports(path: Path, text: str) -> list[Path]:
    """The files agent instructions `text`, at `path`, import, as Claude Code reads them: each `@<file>` at a
    line's start or after a space, on a line of its own or within prose, outside a fenced block and a code
    span, which Claude Code reads as code and imports nothing from. The path ends at the first space a
    backslash does not escape, so `See @AGENTS.md first.` imports AGENTS.md, and a full stop right after a
    path is part of it, as Claude Code's pattern takes it; a quoted path imports nothing. The file is
    resolved from `path`'s folder, so `@GOVERNANCE.md` and `@./GOVERNANCE.md` name the same file."""
    found: list[Path] = []
    fenced = False
    for line in text.splitlines():
        if _FENCE.match(line):
            fenced = not fenced
        elif not fenced:
            for imported in _IMPORT.finditer(_CODE_SPAN.sub(" ", line)):
                named = imported.group(1).replace("\\ ", " ")
                if named[0] not in "\"'":
                    found.append((path.parent / Path(named).expanduser()).resolve())
    return found


def _verb(instructions: Path, text: str) -> str:
    return "append to" if instructions.exists() or text else "create"


def _appended(text: str, line: str) -> str:
    """`text` with `line` added as a paragraph of its own at its end."""
    joined = text if text.endswith("\n") or not text else text + "\n"
    return joined + ("\n" if joined else "") + line + "\n"


def foreign_hooks(changes: list[Change]) -> list[str]:
    """Why onboarding cannot make the planned changes yet, a line for each hook it did not write, which it
    never overwrites; none when it can."""
    return [f"{short(c.path)} exists and was not written by {TECHNICAL_NAME} onboard; move it aside, then onboard the folder"
            for c in changes if c.foreign]


def apply_changes(changes: list[Change]) -> str | None:
    """Make the planned changes: first the commit of the project's node in the data home (`commit_node`),
    which refuses an uncommitted change to that node with nothing written, then the others. Return the
    data home's commit, or None when nothing was committed there. A plan holding a hook onboarding did
    not write is refused, naming each such hook, with nothing changed."""
    standing = foreign_hooks(changes)
    if standing:
        raise OnboardError("\n".join(standing))
    made = None
    for change in changes:
        if change.node is not None:
            assert change.contents is not None
            before, after, place = change.node
            message = (f"chore({after['id']}): onboarded, {after['title']}\n\n"
                       f"Changed: {', '.join(changed_fields(before, after))}.\n\n"
                       f"The folder {place} is a place of {named(after)}, by {TECHNICAL_NAME} onboard.")
            made = commit_node(change.path.parent, change.contents, before, after, message)
    for change in changes:
        if change.config_value is not None:
            _git(change.path, "config", "--local", "commit.template", change.config_value)
            continue
        if change.contents is None or change.node is not None:  # nodes.jsonl or the place's commit: made apart
            continue
        change.path.parent.mkdir(parents=True, exist_ok=True)
        change.path.write_text(change.contents)
        if change.executable:
            change.path.chmod(0o755)
    return made
