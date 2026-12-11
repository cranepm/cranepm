"""`cranepm reviews [<project>]` (cranepm/cli/reviews.py): every choice taken for the maintainer's review in a project's
work that no Accepts, Revises or Confirms answers, one row for each node, its records beneath. In a scratch data home whose
fixture paper has one place, a git repository holding its marker and a cutover: a review planted on a task of the paper
is listed in its task's row, with its repository, commit, kind and choice, and gone once an Accepts names it by a short
hash; three reviews of one task are one row, which one commit naming the three answers, while a second task's review
stays its own row, and after an Accepts naming two of the three the row holds the third. Each part has its
control: a Revises and a Confirms answer too, while a review beside them that none names stays; a choice taken, not for review, a review of another project's
task in the same repository, and an older Marked-for-review line before the cutover are not listed, the last counted;
a review on a commit naming no node of the plan is listed apart; the data home's own reviews are read too, from its
cutover on, and an Accepts its writer records, `cranepm status <id> unchanged`, answers one; with no id, the project is the one of the place the command runs in. A task's brief counts the choices
its commits took for review, in either form, and points to the commit that closed it: its place's, when a commit there
closed it, else the data home's record; a task with neither shows no such row."""

from pathlib import Path
from typing import NamedTuple

import pytest

from cranepm.cli.commits import (
    ACCEPTS_KEY, CONFIRMS_KEY, DECISION_KEY, FIELD_SEPARATOR, LEGACY_REVIEW_KEY, REVIEW_ACT, REVISES_KEY, TRAILER_KEY, UNCHANGED,
)
from cranepm.cli.brief import ROW_SEPARATOR
from cranepm.cli.inputs import short
from cranepm.cli.places import CUTOVER_KEY, MARKER, marker_text
from cranepm.cli.reviews import RECORD_INDENT, REVIEWS_COMMAND, UNCLAIMED
from conftest import cli, settings_naming
from datahome_builder import committed_data_home, update_node
from scratch_git import commit_file, head, new_repo
from scratch_governance import PAPER

TASK = "f84kdjss"  # Collect conference dates: directly under the fixture paper
GROUPED = "j8x8j1cf"  # Run analysis: a task of the paper under its group Analysis
TALK_TASK = "vzqq7f7r"  # Make slides: a task of the fixture talk
UNKNOWN = "zz9zz9zz"  # an id no node of the plan holds


class Scene(NamedTuple):
    home: Path  # the data home
    place: Path  # the paper's place, a repository on main from its cutover on


def message(subject: str, *trailers: tuple[str, str]) -> str:
    """A commit message in the record's form: its subject, a line of prose, and its trailers as one block."""
    width = max(len(key) for key, _ in trailers)
    return f"{subject}\n\nWhy.\n\n" + "\n".join(f"{key.ljust(width)} : {value}" for key, value in trailers)


def decided(act: str, kind: str, choice: str) -> tuple[str, str]:
    return DECISION_KEY, FIELD_SEPARATOR.join((act, kind, choice))


def linked(key: str, commit: str, choice: str) -> tuple[str, str]:
    return key, f"{commit[:7]}{FIELD_SEPARATOR}{choice}"


def commit(repo: Path, name: str, text: str) -> str:
    return commit_file(repo, name, name + "\n", text, hooks=False)


@pytest.fixture()
def scene(tmp_path: Path, isolated_settings: Path) -> Scene:
    """The paper's place in the workspace: an older-form review of TASK, then the onboarding, the cutover, and the
    marker naming it."""
    home = committed_data_home(tmp_path / "data")
    update_node(home, PAPER, places=["paper"])
    settings_naming(home)
    place = new_repo(isolated_settings / "paper", hooks=False)
    commit(place, "older", f"feat({TASK}): before the form\n\nWhy.\n\n{LEGACY_REVIEW_KEY}: name | an older choice")
    cutover = commit_file(place, MARKER, marker_text(PAPER), f"chore({PAPER}): onboard", hooks=False)
    commit_file(place, MARKER, marker_text(PAPER) + f'{CUTOVER_KEY} = "{cutover}"\n', f"chore({PAPER}): the cutover",
                hooks=False)
    return Scene(home, place)


def reviews(scene: Scene, *args: str, cwd: Path | None = None) -> str:
    done = cli("reviews", *args, cwd=cwd, check=True)
    return done.stdout


def record(repo: Path, taken: str, kind: str, choice: str) -> str:
    """A record's line beneath its row."""
    return f"{RECORD_INDENT}{repo.name}  {taken[:7]}  {kind}{FIELD_SEPARATOR}{choice}"


def listed_rows(listed: str) -> dict[str, list[str]]:
    """Each row of the list, by the node it heads, with the record lines beneath it: the lines from the blank line
    after the header to the next blank line or the end."""
    lines = listed.splitlines()
    start = lines.index("") + 1
    end = lines.index("", start) if "" in lines[start:] else len(lines)
    found: dict[str, list[str]] = {}
    for line in lines[start:end]:
        if line.startswith("- "):
            node = line[2:].split("  ")[0]
            assert node not in found, f"{node} heads two rows"
            found[node] = []
        else:
            found[list(found)[-1]].append(line)
    return found


def test_a_review_is_listed_in_its_task_s_row_until_an_accepts_names_it(scene: Scene) -> None:
    taken = commit(scene.place, "a", message(f"feat({TASK}): a change", decided(REVIEW_ACT, "scope", "the planted choice")))
    listed = reviews(scene, PAPER)
    assert f"- {TASK}  Collect conference dates\n{record(scene.place, taken, 'scope', 'the planted choice')}\n" in listed
    assert "Waiting : 1 in 1 node," in listed

    (scene.place / "sub").mkdir()
    assert reviews(scene, cwd=scene.place / "sub") == listed  # with no id, the place's project

    commit(scene.place, "b", message(f"docs({TASK}): kept\n\n> yes", linked(ACCEPTS_KEY, taken, "the planted choice")))
    after = reviews(scene, PAPER)
    assert "the planted choice" not in after
    assert "Waiting : 0 in 0 nodes," in after


def test_a_task_s_records_are_one_row_which_one_commit_naming_them_all_answers(scene: Scene) -> None:
    choices = ("the code", "its spec sentence", "its changelog entry")
    taken = [commit(scene.place, f"t{i}", message(f"feat({TASK}): part {i}", decided(REVIEW_ACT, "scope", choice)))
             for i, choice in enumerate(choices)]
    other = commit(scene.place, "o", message(f"feat({GROUPED}): its own", decided(REVIEW_ACT, "name", "another task's")))
    others = {GROUPED: [record(scene.place, other, "name", "another task's")]}
    assert listed_rows(reviews(scene, PAPER)) == others | {
        TASK: [record(scene.place, t, "scope", c) for t, c in reversed(list(zip(taken, choices)))]}  # newest first

    commit(scene.place, "a2", message(f"docs({TASK}): two kept\n\n> yes",
                                      *(linked(ACCEPTS_KEY, t, c) for t, c in zip(taken[:2], choices))))
    assert listed_rows(reviews(scene, PAPER)) == others | {  # the row clears record by record
        TASK: [record(scene.place, taken[2], "scope", choices[2])]}

    commit(scene.place, "a3", message(f"docs({TASK}): the row kept\n\n> yes",
                                      *(linked(ACCEPTS_KEY, t, c) for t, c in zip(taken, choices))))
    assert listed_rows(reviews(scene, PAPER)) == others

def test_each_record_is_listed_or_left_out_by_its_own_rule(scene: Scene) -> None:
    revised = commit(scene.place, "r", message(f"feat({TASK}): revised later", decided(REVIEW_ACT, "name", "revised")))
    confirmed = commit(scene.place, "c", message(f"feat({GROUPED}): confirmed", decided(REVIEW_ACT, "name", "confirmed")))
    waiting = commit(scene.place, "g", message(f"feat({GROUPED}): waiting", decided(REVIEW_ACT, "name", "still waiting")))
    commit(scene.place, "t", message(f"feat({TASK}): taken", decided("take", "agent", "the agent's own")))
    commit(scene.place, "k", message(f"feat({TALK_TASK}): the talk's", decided(REVIEW_ACT, "scope", "the talk's choice")))
    stray = commit(scene.place, "u", message(f"feat({UNKNOWN}): stray", decided(REVIEW_ACT, "format", "no node's")))
    commit(scene.place, "v", message(f"fix({TASK}): revision", linked(REVISES_KEY, revised, "revised"),
                                     decided("take", "agent", "the revision")))
    commit(scene.place, "w", message(f"docs({TASK}): re-traced", linked(CONFIRMS_KEY, confirmed, "confirmed")))

    listed = reviews(scene, PAPER)
    assert record(scene.place, waiting, "name", "still waiting") in listed  # a group's task is the paper's
    for left_out in ("revised", "confirmed", "the agent's own", "the talk's choice", "the revision", "an older choice"):
        assert left_out not in listed
    assert "Older   : 1 marked for review" in listed
    assert f"{UNCLAIMED} (1)" in listed
    assert f"- {stray[:7]}  {UNKNOWN}  format{FIELD_SEPARATOR}no node's" in listed


def test_the_data_home_is_read_from_its_cutover_its_links_answer_its_own_and_a_place_off_this_machine_noted(scene: Scene) -> None:
    before = commit(scene.home, "older.txt", message(f"chore({TASK}): added", decided(REVIEW_ACT, "scope", "pre-form")))
    commit_file(scene.home, MARKER, marker_text(PAPER) + f'{CUTOVER_KEY} = "{before}"\n', "chore: marker",
                hooks=False)
    note = commit(scene.home, "note.txt", message(f"chore({TASK}): edited", decided(REVIEW_ACT, "scope", "the note's choice")))
    update_node(scene.home, PAPER, places=["paper", "elsewhere"])

    listed = reviews(scene, PAPER)
    assert "the note's choice" in listed and "pre-form" in listed  # the cutover itself is in the new form
    assert "elsewhere: not on this machine, so unread" in listed

    commit(scene.place, "elsewhere.txt", message(f"docs({TASK}): kept\n\n> yes", linked(ACCEPTS_KEY, note, "the note's")))
    assert "the note's choice" in reviews(scene, PAPER)  # a link answers a commit of its own repository alone
    commit(scene.home, "kept.txt", message(f"chore({TASK}): kept\n\n> yes", linked(ACCEPTS_KEY, note, "the note's")))
    after = reviews(scene, PAPER)
    assert "the note's choice" not in after and "pre-form" in after


def test_an_accepts_the_data_home_writer_records_answers_its_review(scene: Scene) -> None:
    cutover = commit_file(scene.home, MARKER, marker_text(PAPER), "chore: marker", hooks=False)
    commit_file(scene.home, MARKER, marker_text(PAPER) + f'{CUTOVER_KEY} = "{cutover}"\n', "chore: cutover", hooks=False)
    taken = commit(scene.home, "note.txt", message(f"chore({TASK}): edited", decided(REVIEW_ACT, "scope", "the kept choice")))
    assert "the kept choice" in reviews(scene, PAPER)
    note = "Kept.\n\n> accept\n\n" + " : ".join(linked(ACCEPTS_KEY, taken, "the kept choice"))
    cli("status", TASK, UNCHANGED, "--note", note, check=True)
    assert "the kept choice" not in reviews(scene, PAPER)


def test_an_id_that_is_no_project_is_refused(scene: Scene) -> None:
    done = cli("reviews", TASK)
    assert done.returncode == 1
    assert f"{TASK} is not a project in the data home" in done.stderr


def test_a_cutover_naming_no_commit_puts_every_commit_in_the_new_form(scene: Scene) -> None:
    assert "records no cutover, so every commit is in the older form" in reviews(scene, PAPER)  # the data home's
    commit_file(scene.place, MARKER, marker_text(PAPER) + f'{CUTOVER_KEY} = "{"0" * 40}"\n', "chore: no such commit",
                hooks=False)
    commit(scene.place, "n", message(f"feat({TASK}): after", decided(REVIEW_ACT, "name", "read in the new form")))
    listed = reviews(scene, PAPER)
    assert "read in the new form" in listed
    assert "Older   : 0 marked for review" in listed


def header_row(brief: str, label: str) -> str | None:
    """The value of a task brief's header row `label`, None when its header has none: the rows from the brief's
    title, past any line before it saying its schedule is provisional, to the first blank line."""
    lines = brief.splitlines()
    title = next(i for i, line in enumerate(lines) if ROW_SEPARATOR in line) - 1
    header = lines[title + 1:lines.index("", title)]
    return next((line.split(ROW_SEPARATOR, 1)[1] for line in header if line.split(ROW_SEPARATOR, 1)[0].rstrip() == label),
                None)


def test_a_task_brief_counts_its_reviews_and_points_to_the_commit_that_closed_it(scene: Scene) -> None:
    commit(scene.place, "a", message(f"feat({TASK}): a change", decided(REVIEW_ACT, "scope", "the planted choice")))
    commit(scene.place, "t", message(f"feat({TASK}): taken", decided("take", "agent", "the agent's own")))
    commit(scene.place, "k", message(f"feat({TALK_TASK}): the talk's, after ({TASK})",
                                     decided(REVIEW_ACT, "scope", "the talk's choice")))
    brief = cli("brief", TASK, check=True).stdout
    # the older line before the cutover and the planted one: not the choice taken, nor the review of another task
    # whose subject names this one in passing
    assert header_row(brief, "Review") == (f"2 marked for review in its commits; {REVIEWS_COMMAND.format(id=PAPER)} "
                                           "lists those awaiting an answer")
    assert header_row(brief, "Outcome") is None  # open: nothing closed it

    closed = commit(scene.place, "c", message(f"feat({TASK}): the last step", (TRAILER_KEY, "done")))
    cli("status", "--commit", closed, "--repo", scene.place, check=True)
    assert header_row(cli("brief", TASK, check=True).stdout, "Outcome") == f"done: git -C {short(scene.place)} show {closed[:7]}"

    other = cli("brief", GROUPED, check=True).stdout  # the control: a task its commits took nothing for review in
    assert header_row(other, "Review") is None and header_row(other, "Outcome") is None
    cli("status", GROUPED, "cancelled", "--note", "Not pursued.", check=True)
    assert header_row(cli("brief", GROUPED, check=True).stdout, "Outcome") == (
        f"cancelled: git -C {short(scene.home)} show {head(scene.home)[:7]}")
