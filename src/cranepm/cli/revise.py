"""`cranepm governance <folder> --revise`: revise the folder's GOVERNANCE.md from an agent's answers, and commit it.

The answers are the interview's (cranepm/cli/interview.py), drafted with the person who holds the project as a
first draft is, and they hold the whole file as it is to read after the revision: every statement that stays
keeps its slug, since tasks cite it, and a statement the answers leave out retires its slug for good. The draft
is checked by the interview's rule and by one more, that it reuses no retired slug. CranePM keeps no list of
retired slugs: the file's git history is their record, so a retired slug is one some committed version of the
file held and its last version does not (`retired_slugs`). The last version is the file as its last commit holds
it, or, never committed, as it stands.

Without `--settled` it prints the draft, its trace and its gaps, and writes nothing. With it, it commits the
revised file alone in the folder's repository (`commit_alone`, cranepm/cli/datahome.py), so nothing else staged
or changed there enters the commit, and then writes the file; a commit git refuses writes nothing. The commit is
CranePM's own record of the project in its place, as onboarding's is (cranepm/cli/onboard.py), so its subject
names the project, `chore(<project id>): governance revised, <title>` (cranepm/cli/commits.py RECORD_TYPE), and
its body holds the note given, the revision's decision record, then the revision's trace, each statement new or
changed with what it serves and each slug retired. The project is the one the folder's marker names, or, in a
data home without one, its root. In the data home's repository the commit and the write are made under the data
home's writers' lock (`locked`), as every writer of the data home makes its own, so no other writer's commit falls
between the last commit this one is built on and this one.
"""

import os
import subprocess
from contextlib import nullcontext
from pathlib import Path

from cranepm import TECHNICAL_NAME
from cranepm.cli.commits import RECORD_TYPE
from cranepm.cli.datahome import commit_alone, data_home_env, locked
from cranepm.cli.governance import statements_in
from cranepm.cli.inputs import InputError, short
from cranepm.cli.interview import (GOVERNANCE_FILE, Answers, answers_where, draft_from_answers, problems, read_answers,
                                   render, revision_problems, revision_trace, shown)
from cranepm.cli.nodes import NODES_FILE, read_records
from cranepm.cli.places import marker_file, read_marker

NOT_SETTLED = ("Nothing is written. Once the person who holds the work settles this revision, run the same command "
               "with --settled to commit it.")


def revise(folder: Path, answers: Answers, settled: bool, note: str | None) -> str:
    """Check the revision the answers hold of `folder`'s GOVERNANCE.md and return what to tell the user: not
    settled, the draft, its trace and its gaps; settled, what was committed, with the trace."""
    folder = folder.expanduser().resolve()
    path = folder / GOVERNANCE_FILE
    if not path.is_file():
        raise InputError(f"{short(path)} does not exist; --revise revises a GOVERNANCE.md, and without it "
                         f"`{TECHNICAL_NAME} governance` drafts a new one")
    top = _top(folder)
    name = path.relative_to(top).as_posix()
    versions = _versions(top, name)
    last = versions[0] if versions else path.read_text()
    before = statements_in(last)
    draft = draft_from_answers(read_answers(answers), answers_where(answers))
    found = problems(draft) + revision_problems(draft, retired_slugs(versions, before))
    if found:
        raise InputError("the revision cannot be written:\n" + "\n".join(found))
    project = _project(folder)
    traced = revision_trace(draft, before)
    if not settled:
        return shown(draft, traced) + "\n" + NOT_SETTLED + "\n"
    text = render(draft)
    if text == last:
        raise InputError(f"the revision is {short(path)} as its last version holds it; nothing is revised")
    subject = f"{RECORD_TYPE}({project}): governance revised, {' '.join(draft.title.split())}"
    by = f"Revised by {TECHNICAL_NAME} governance --revise: {name}."
    message = "\n\n".join([subject, *([note.strip()] if note and note.strip() else []), traced.rstrip(), by]) + "\n"
    in_data_home = (top / NODES_FILE).is_file()
    with locked(top) if in_data_home else nullcontext():
        made = commit_alone(top, {name: text}, message, data_home_env() if in_data_home else os.environ)
        if made.returncode != 0:
            raise InputError(f"{short(top)}: the revision's commit failed, so nothing is written: "
                             f"{(made.stderr or made.stdout).strip()}")
        path.write_text(text)
        subprocess.run(["git", "-C", str(top), "reset", "-q", "--", name], capture_output=True)
    commit = _git(top, "rev-parse", "--short", "HEAD")
    return f"revised {short(path)}, committed in {short(top)} as {commit}: {subject}\n{traced}"


def retired_slugs(versions: list[str], before: dict[str, tuple[str, str, str]]) -> set[str]:
    """The slugs some version of the file in `versions` held and its last version, `before`, does not."""
    return {slug for version in versions for slug in statements_in(version)} - set(before)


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
    marker = marker_file(folder)
    project = read_marker(marker, short(folder)).project if marker else None
    if project:
        return project
    roots = [r["id"] for r in read_records(folder) if r.get("kind") == "project" and not r.get("parent")]
    if len(roots) == 1:
        return str(roots[0])
    raise InputError(f"{short(folder)} is no place of a project, so no project's record can name the revision: "
                     f"onboard it first, `{TECHNICAL_NAME} onboard {short(folder)} --project <id>`")


def _git(top: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(top), *args], capture_output=True, text=True).stdout.strip()
