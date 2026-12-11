"""`cranepm governance <folder> --revise`: revise the folder's GOVERNANCE.md from an agent's answers, and commit it,
with the open tasks that serve an objective it retires given the objectives they serve now.

The answers are the interview's (cranepm/cli/interview.py), drafted with the person who holds the project as a
first draft is, and they hold the whole file as it is to read after the revision: every statement that stays
keeps its slug, since tasks cite it, and a statement the answers leave out retires its slug for good. The draft
is checked by the interview's rule and by one more, that it reuses no retired slug for another statement: a slug
comes back only as the statement an earlier version held under it, so a revision reverted can be made again.
CranePM keeps no list of retired slugs: the file's git history is their record, so a retired slug is one some
committed version of the file held and its last version does not (`retired_slugs`). The last version is the file
as its last commit holds it, or, never committed, as it stands.

An open task of the project that serves an objective the revised file will not hold, or none, would keep the data
home from loading (cranepm/cli/serving.py), so the revision names each and asks which of the file's objectives it
serves now: the answers' SERVES_KEY gives each, by its id, `{"<task id>": ["<objective>", ...]}`. A done or
cancelled task keeps what it served. Answers holding SERVES_KEY alone, or none, given by no `--answers`, change
nothing in the file: they ask the same of the open tasks serving objectives the file as it stands no longer holds,
after a hand edit, a revert or a pull, and re-point them.

Without `--settled` it prints the draft, its trace and its gaps, and the open tasks to re-point with the answers
given them, and writes nothing. With it, it is refused while an open task to re-point has no answer; it checks the
data home as it will be with the file and the tasks both written (`checked_nodes`, cranepm/cli/datahome.py), then
commits the revised file alone in the folder's repository (`commit_alone`), so nothing else staged or changed there
enters the commit, and then the tasks re-pointed in the data home (`commit_nodes`), and writes the files; a commit
git refuses writes nothing. All of it is made under the data home's writers' lock (`locked`), as every writer of the
data home makes its own, so no writer reads the one without the other, and no other writer's commit falls between
the last commit this one is built on and this one. When the folder is the data home, the file and the tasks are one
commit. The revision's commit is CranePM's own record of the project in its place, as onboarding's is
(cranepm/cli/onboard.py), so its subject names the project, `chore(<project id>): governance revised, <title>`
(cranepm/cli/commits.py RECORD_TYPE), and its body holds the note given, the revision's decision record, then the
revision's trace, each statement new or changed with what it serves and each slug retired. The data home's commit,
`chore(<project id>): serves re-pointed, <title>`, names each task with what it serves and served, and the
revision's commit, or, with the file unchanged, holds the note. The project is the one the folder's marker names,
or, in a data home without one, its root.
"""

import os
import subprocess
from collections.abc import Mapping, Sequence
from contextlib import nullcontext
from pathlib import Path
from typing import Any

from cranepm import TECHNICAL_NAME
from cranepm.cli.commits import RECORD_TYPE
from cranepm.cli.datahome import (checked_nodes, commit_alone, commit_nodes, data_home_env, locked, nodes_committed,
                                  read_settings)
from cranepm.cli.governance import statements_in
from cranepm.cli.inputs import InputError, short
from cranepm.cli.interview import (DRAFT_KEYS, GOVERNANCE_FILE, Answers, answers_where, draft_from_answers, problems,
                                   read_answers, render, revision_problems, revision_trace, shown)
from cranepm.cli.nodes import NODES_FILE, read_records
from cranepm.cli.places import MARKER, read_marker
from cranepm.cli.serving import SERVES_KEY, Repointing, answered, objectives_in, repointing

NOT_SETTLED = ("Nothing is written. Once the person who holds the work settles this revision, run the same command "
               "with --settled to commit it.")
NOTHING_OFF = "Every open task of project {project} serves objectives {file} holds; nothing to re-point.\n"
NOTHING_REVISED = "nothing is revised"


def revise(folder: Path, answers: Answers | None, settled: bool, note: str | None) -> str:
    """Check the revision the answers hold of `folder`'s GOVERNANCE.md, with the open tasks it re-points, and return
    what to tell the user: not settled, the draft, its trace and its gaps, and the tasks to re-point; settled, what
    was committed, with the trace."""
    folder = folder.expanduser().resolve()
    path = folder / GOVERNANCE_FILE
    if not path.is_file():
        raise InputError(f"{short(path)} does not exist; --revise revises a GOVERNANCE.md, and without it "
                         f"`{TECHNICAL_NAME} governance` drafts a new one")
    top = _top(folder)
    name = path.relative_to(top).as_posix()
    versions = _versions(top, name)
    last = versions[0] if versions else path.read_text()
    where = "--revise" if answers is None else answers_where(answers)
    data = {} if answers is None else read_answers(answers, DRAFT_KEYS | {SERVES_KEY})
    given = answered(data.pop(SERVES_KEY, {}), where)
    title, traced, draft = "", None, None
    if data:  # the whole file as it is to read after
        before = statements_in(last)
        draft = draft_from_answers(data, where)
        found = problems(draft) + revision_problems(draft, retired_slugs(versions, before))
        if found:
            raise InputError("the revision cannot be written:\n" + "\n".join(found))
        text, traced, title = render(draft), revision_trace(draft, before), " ".join(draft.title.split())
    else:
        text = path.read_text()
    project = _project(folder)
    home = _data_home(top)
    records = read_records(home) if home is not None else []
    plan = repointing(records, project, objectives_in(text), given, home)
    asked = plan.question(retires=traced is not None) or (
        "" if traced is not None else NOTHING_OFF.format(project=project, file=short(path)))
    if not settled:
        return (shown(draft, traced) + "\n" if draft is not None else "") + asked + NOT_SETTLED + "\n"
    if plan.unanswered:
        raise InputError("the revision cannot be written: these open tasks serve an objective the file will not hold, "
                         f"or none, and the answers' {SERVES_KEY} gives them none:\n" + asked.rstrip())
    revised = text if traced is not None and text != last else None
    if revised is None and not plan.changes:
        raise InputError(f"the revision is {short(path)} as its last version holds it, and it re-points no open task; "
                         + NOTHING_REVISED)
    subject = f"{RECORD_TYPE}({project}): governance revised, {title}"
    by = f"Revised by {TECHNICAL_NAME} governance --revise: {name}."
    message = "\n\n".join([subject, *([note.strip()] if note and note.strip() else []), (traced or "").rstrip(), by]) + "\n"
    with locked(home) if home is not None else nullcontext():
        said = _committed(top, path, revised, message, home, plan, note)
    return said + (traced or "")


def _committed(top: Path, path: Path, text: str | None, message: str, home: Path | None, plan: Repointing,
               note: str | None) -> str:
    """Commit the revised file, `text` (None when it is unchanged), in its repository, `top`, with `message`, and the
    tasks `plan` re-points in the data home `home`, the data home checked first as it will be once both are written;
    then write them. Return what was committed, a line each."""
    name = path.relative_to(top).as_posix()
    nodes_text, content = None, ""
    if plan.changes:
        assert home is not None  # a task re-pointed is read from the data home
        nodes_text, state = checked_nodes(home, list(plan.records), None if text is None else {path.resolve(): text})
        if state is not None:
            from cranepm.cli.scheduling import checked
            checked(state)
        content = nodes_committed(home, plan.changes)  # refused here, before any commit, on an uncommitted change
    said = []
    if text is not None:
        files = {name: text}
        one = nodes_text is not None and home == top  # the folder is the data home: the file and the tasks, one commit
        if one:
            files[NODES_FILE] = content
            message = message.rstrip("\n") + "\n\n" + _repointed(plan, None)
        made = commit_alone(top, files, message, data_home_env() if home == top else os.environ)
        if made.returncode != 0:
            raise InputError(f"{short(top)}: the revision's commit failed, so nothing is written: "
                             f"{(made.stderr or made.stdout).strip()}")
        path.write_text(text)
        if one:
            assert nodes_text is not None and home is not None
            (home / NODES_FILE).write_text(nodes_text)
        for written in files:
            subprocess.run(["git", "-C", str(top), "reset", "-q", "--", written], capture_output=True)
        commit = _git(top, "rev-parse", "--short", "HEAD")
        said.append(f"revised {short(path)}, committed in {short(top)} as {commit}: {message.splitlines()[0]}\n")
        if one:
            said.append(f"re-pointed in the same commit:\n{plan.traced()}")
            nodes_text = None
    if nodes_text is not None:
        assert home is not None
        made_in = None if text is None else f"{short(top)} {_git(top, 'rev-parse', '--short', 'HEAD')}"
        body = _repointed(plan, made_in) + ("" if made_in is not None or not note or not note.strip()
                                            else f"\n{note.strip()}\n")
        try:
            made_as = commit_nodes(home, nodes_text, plan.changes,
                                   f"chore({plan.project}): serves re-pointed, {_title(plan.records, plan.project)}"
                                   f"\n\n{body}")
        except InputError as error:
            if made_in is None:
                raise
            raise InputError(f"{error}\nThe revision is committed as {made_in}, and its open tasks are not re-pointed; "
                             f"run `{TECHNICAL_NAME} governance {short(path.parent)} --revise` to re-point them") from error
        count = len(plan.changes)
        said.append(f"re-pointed {count} open {'task' if count == 1 else 'tasks'}, committed in the data home as "
                    f"{made_as}:\n{plan.traced()}")
    return "".join(said)


def _repointed(plan: Repointing, revised: str | None) -> str:
    """The paragraph that records the tasks re-pointed: to the objectives of the revision `revised`, its repository
    and commit, or of the file it is committed with or as it stands."""
    to = f"the revision {revised}" if revised is not None else "its GOVERNANCE.md"
    return (f"Open tasks re-pointed to the objectives of {to}; done and cancelled tasks keep what they served:\n"
            + plan.traced())


def _data_home(top: Path) -> Path | None:
    """The data home whose tasks the revision re-points: the folder's repository when it is the data home, else the
    one the settings name, None when they name none."""
    if (top / NODES_FILE).is_file():
        return top
    named_home = read_settings().data_home
    return None if named_home is None else named_home.expanduser().resolve()


def _title(records: Sequence[Mapping[str, Any]], project: str) -> str:
    """The project's title in the data home, else its id."""
    return next((str(r["title"]) for r in records if r["id"] == project), project)


def retired_slugs(versions: list[str], before: dict[str, tuple[str, str, str]]) -> dict[str, set[tuple[str, str, str]]]:
    """The slugs some version of the file in `versions` held and its last version, `before`, does not, each with
    every statement, its section, text and check, a version held under it."""
    retired: dict[str, set[tuple[str, str, str]]] = {}
    for version in versions:
        for slug, statement in statements_in(version).items():
            if slug not in before:
                retired.setdefault(slug, set()).add(statement)
    return retired


def _versions(top: Path, name: str) -> list[str]:
    """Each version of the file at `name`, from the repository's top, its history holds, newest first; none when
    no commit holds it."""
    found = subprocess.run(["git", "-C", str(top), "log", "--format=%H", "--", name], capture_output=True, text=True)
    shas = found.stdout.split() if found.returncode == 0 else []
    shown_ = (subprocess.run(["git", "-C", str(top), "show", f"{sha}:{name}"], capture_output=True, text=True)
              for sha in shas)
    return [run.stdout for run in shown_ if run.returncode == 0]


def _top(folder: Path) -> Path:
    """The top of the repository `folder` lies in, whose history is the record of the slugs retired."""
    found = subprocess.run(["git", "-C", str(folder), "rev-parse", "--show-toplevel"], capture_output=True, text=True)
    if found.returncode != 0:
        raise InputError(f"{short(folder)} is in no git repository; a revision is committed, and its history is the "
                         "record of every slug retired")
    return Path(found.stdout.strip()).resolve()


def _project(folder: Path) -> str:
    """The id of the project whose GOVERNANCE.md `folder` holds: the one its marker names, else, in a data home,
    its root."""
    marker = folder / MARKER
    project = read_marker(marker, short(folder)).project if marker.is_file() else None
    if project:
        return project
    roots = [r["id"] for r in read_records(folder) if r.get("kind") == "project" and not r.get("parent")]
    if len(roots) == 1:
        return str(roots[0])
    raise InputError(f"{short(folder)} is no place of a project, so no project's record can name the revision: "
                     f"onboard it first, `{TECHNICAL_NAME} onboard {short(folder)} --project <id>`")


def _git(top: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(top), *args], capture_output=True, text=True).stdout.strip()
