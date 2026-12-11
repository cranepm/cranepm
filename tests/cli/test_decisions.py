"""A traced decision's record (cranepm/cli/decisions.py) is checked against one form: a valid record in a scratch
workspace passes with nothing to note, and each refusal the form holds is caught by a fault planted in that
record alone (REFUSALS, one row each), a record with no Decision is checked for the statements it names, and a
body claiming no trace is left unchecked. The one reader gives
a record written before its repository's cutover in the new form, and reads an older key after it as a finding."""

from collections.abc import Callable
from pathlib import Path

import pytest

from cranepm.cli.commits import (
    ACCEPTS_KEY, ADDING_SUBJECT, AGENT_KIND, CONFIRMS_KEY, DECISION_KEY, LEGACY_REVIEW_KEY, OBJECTIVES_SECTION,
    PRINCIPLES_SECTION, RECORD_SECTIONS, REVIEW_ACT, REVISES_KEY, SCOPE_KIND, SERVES_KEY, SETTLED_KEY, TRAILER_KEY,
    TRAILER_KEYS, check_message, commit_in, kinds_in, principle_slugs, trailer_line, working_principles,
)
from cranepm.cli.decisions import (
    Context, before_cutover, check_note, check_record, governance_state, place_context, read_record,
)
from cranepm.cli.governance import WORKSPACE_PREFIX
from cranepm.cli.places import CUTOVER_KEY, MARKER, PRINCIPLES_KEY
from scratch_git import git

PROJECT, ROOT_PROJECT = "code/proj", "code/root"
GOVERNANCE = "GOVERNANCE.md"
PRINCIPLE = "one-home-per-idea"  # a working principle
WIDTH = max(map(len, TRAILER_KEYS))
TASK_ID = "kvksfbxw"  # a task's id the message names


def governance_repo(folder: Path, objective: str) -> str:
    """A repository holding a committed GOVERNANCE.md with the one objective given; its blob."""
    folder.mkdir(parents=True)
    git(folder, "init", "-q", "-b", "main")
    (folder / GOVERNANCE).write_text(f"# Governance\n\n## Purpose\n- goal-{objective}. The goal.\n\n## Intent\n"
                                     f"- intent-{objective}. The intent.\n\n## Objectives\n"
                                     f"- {objective}. It holds. Check: a look.\n")
    git(folder, "add", GOVERNANCE)
    git(folder, "commit", "-q", "-m", "governance")
    return git(folder, "rev-parse", f"HEAD:{GOVERNANCE}").strip()


@pytest.fixture()
def workspace(tmp_path: Path) -> Path:
    workspace = tmp_path / "ws"
    governance_repo(workspace / PROJECT, "obj-a")
    governance_repo(workspace / ROOT_PROJECT, "obj-root")
    return workspace


def context(workspace: Path, legacy: bool = False) -> Context:
    text = working_principles().read_text()
    return Context(frozenset(kinds_in(text)), frozenset(principle_slugs(text)), legacy,
                   commit_in(workspace / PROJECT), governance_state(workspace))


def blob(workspace: Path, place: str) -> str:
    return git(workspace / place, "rev-parse", f"HEAD:{GOVERNANCE}").strip()[:12]


def valid(workspace: Path) -> str:
    """A record in the one form, a choice taken for review that climbed to the project above."""
    return "\n".join([
        "The prose says why.", "",
        f"{OBJECTIVES_SECTION}:", "- obj-a : the record serves it", "- obj-root : the climb settles it",
        f"{PRINCIPLES_SECTION}:", f"- {PRINCIPLE} : the key set has one home",
        "Grounds: the files.", "Expected: one form.", "Alternatives: two forms.", "",
        trailer_line(SERVES_KEY, f"{WORKSPACE_PREFIX}{PROJECT}/{GOVERNANCE}@{blob(workspace, PROJECT)} | obj-a", WIDTH),
        trailer_line(SETTLED_KEY, f"{WORKSPACE_PREFIX}{ROOT_PROJECT}/{GOVERNANCE}@{blob(workspace, ROOT_PROJECT)} | obj-root",
                     WIDTH),
        trailer_line(DECISION_KEY, f"{REVIEW_ACT} | name | the key names", WIDTH),
        trailer_line(TRAILER_KEY, "done", WIDTH),
        trailer_line("Co-Authored-By", "A Contributor <a@example.invalid>", WIDTH),
    ])


def line_of(key: str, text: str) -> str:
    return next(line for line in text.splitlines() if line.startswith(f"{key} ") or line.startswith(f"{key}:"))


def swap(key: str, value: str) -> Callable[[str, Path], str]:
    """A plant: the trailer `key` given `value`."""
    return lambda text, _: text.replace(line_of(key, text), trailer_line(key, value, WIDTH))


def drop(line: str) -> Callable[[str, Path], str]:
    return lambda text, _: text.replace(f"\n{line}", "")


def add(trailer: str) -> Callable[[str, Path], str]:
    return lambda text, _: f"{text}\n{trailer}"


def without(section: str) -> Callable[[str, Path], str]:
    """A plant: the record's `section` dropped, its label and its lines."""
    def plant(text: str, _: Path) -> str:
        lines = text.splitlines()
        start = next(at for at, line in enumerate(lines) if line.startswith(f"{section}:"))
        end = next(at for at in range(start + 1, len(lines))
                   if not lines[at].strip() or any(lines[at].startswith(f"{s}:") for s in RECORD_SECTIONS))
        return "\n".join(lines[:start] + lines[end:])
    return plant


def dirty(text: str, workspace: Path) -> str:
    (workspace / PROJECT / GOVERNANCE).write_text((workspace / PROJECT / GOVERNANCE).read_text() + "\nmore\n")
    return text


def absent_slug(text: str, workspace: Path) -> str:
    return text.replace("| obj-a", "| obj-z").replace("- obj-a :", "- obj-z :")


def old_blob(text: str, workspace: Path) -> str:
    return text.replace(blob(workspace, PROJECT), "0123abc")


REFUSALS: list[tuple[str, Callable[[str, Path], str], str]] = [
    ("a key outside the set", add(trailer_line("Reviewed-by", "A <a@b.c>", WIDTH)), "the trailer key 'Reviewed-by' is none of"),
    ("a key's case", add("decision : take | agent | x"), "write the trailer key as 'Decision', not 'decision'"),
    ("a malformed Decision", swap(DECISION_KEY, f"{REVIEW_ACT} | name"), f"is not '{DECISION_KEY} : "),
    ("free text holding the separator", swap(DECISION_KEY, f"{REVIEW_ACT} | name | a | b"), f"is not '{DECISION_KEY} : "),
    ("an unknown act", swap(DECISION_KEY, "keep | name | x"), f"is not '{DECISION_KEY} : "),
    ("a kind of no principles file", swap(DECISION_KEY, f"{REVIEW_ACT} | names | x"), "the kind 'names' is none of"),
    ("a malformed Serves", swap(SERVES_KEY, f"code/proj/{GOVERNANCE} | obj-a"), f"is not '{SERVES_KEY} : "),
    ("a malformed attribution", swap("Co-Authored-By", "Claude"), "is not 'Co-Authored-By : "),
    ("a Serves slug not among the Objectives", drop("- obj-a : the record serves it"), "which is not among the Objectives"),
    ("a slug absent from its file", absent_slug, f"'obj-z', which is no statement of {PROJECT}/{GOVERNANCE}"),
    ("an objective in no governance named", lambda t, _: t.replace("- obj-root : the climb", "- obj-made-up : the climb"),
     "the objective 'obj-made-up' is no statement"),
    ("a principle in no principles file", lambda t, _: t.replace(f"- {PRINCIPLE} :", "- no-such-principle :"),
     "the principle 'no-such-principle' is in neither"),
    ("a malformed Objectives line", lambda t, _: t.replace("- obj-a : the record", "- obj-a the record"),
     f"the {OBJECTIVES_SECTION} line '- obj-a the record serves it' is not"),
    ("a blob that is not the file as committed", old_blob, "at 0123abc, which is not the file as committed"),
    ("a named file with uncommitted changes", dirty, "holds uncommitted changes"),
    ("a Settled-by with no Serves", lambda t, w: drop(line_of(SERVES_KEY, t))(t, w).replace(
        f"{REVIEW_ACT} | name |", f"take | {AGENT_KIND} |").replace("- obj-a : the record serves it\n", ""),
     f"a {SETTLED_KEY} with no {SERVES_KEY}"),
    ("a Revises naming no commit", add(trailer_line(REVISES_KEY, "deadbeef | x", WIDTH)), "Revises names 'deadbeef', which is no commit"),
    ("a Confirms naming no commit", add(trailer_line(CONFIRMS_KEY, "deadbeef | x", WIDTH)), "Confirms names 'deadbeef', which is no commit"),
    ("an Accepts naming no commit", lambda t, w: add(trailer_line(ACCEPTS_KEY, "deadbeef | x", WIDTH))(
        t.replace("The prose says why.", "The prose says why.\n> Keep it."), w), "Accepts names 'deadbeef', which is no commit"),
    ("an Accepts with no quoted answer", lambda t, w: add(trailer_line(ACCEPTS_KEY, git(w / PROJECT, "rev-parse", "HEAD").strip()[:9] + " | x",
                                                                       WIDTH))(t, w), "quotes the maintainer's answer"),
    ("a review with no Serves", lambda t, w: drop(line_of(SERVES_KEY, t))(t, w).replace(line_of(SETTLED_KEY, t) + "\n", ""),
     f"it lacks the statement it {SERVES_KEY}"),
    *[(f"a review with no {section}", without(section), f"it lacks {section}") for section in RECORD_SECTIONS],
    ("a review with a bare Grounds label", lambda t, _: t.replace("Grounds: the files.", "Grounds:"), "it lacks Grounds"),
    ("a review of the agent's kind", swap(DECISION_KEY, f"{REVIEW_ACT} | {AGENT_KIND} | x"), "is the agent's, taken"),
    ("two decisions", add(trailer_line(DECISION_KEY, f"take | {AGENT_KIND} | y", WIDTH)), "one traced decision per commit"),
    ("an older key after the cutover", lambda t, _: t.replace("The prose says why.", f"{LEGACY_REVIEW_KEY}: name | x"),
     f"the older key '{LEGACY_REVIEW_KEY}'"),
    ("a trailer outside the last paragraph", lambda t, _: t.replace("Alternatives: two forms.\n",
                                                                    f"Alternatives: two forms.\n\n{TRAILER_KEY}: done\n"),
     "stands outside the message's last paragraph"),
]


def test_a_valid_record_passes_with_nothing_to_note(workspace: Path) -> None:
    assert check_record(valid(workspace).splitlines(), context(workspace)) == ([], [])


@pytest.mark.parametrize("name, plant, reason", REFUSALS, ids=[r[0] for r in REFUSALS])
def test_each_refusal_is_caught_by_its_planted_fault(workspace: Path, name: str, plant: Callable[[str, Path], str],
                                                     reason: str) -> None:
    reasons, _ = check_record(plant(valid(workspace), workspace).splitlines(), context(workspace))
    assert any(reason in r for r in reasons), (name, reasons)


def test_a_file_not_on_this_machine_is_noted_never_refused(workspace: Path) -> None:
    text = valid(workspace).replace(f"{WORKSPACE_PREFIX}{ROOT_PROJECT}/", f"{WORKSPACE_PREFIX}code/elsewhere/")
    reasons, notes = check_record(text.splitlines(), context(workspace))
    assert reasons == [] and notes == [f"{SETTLED_KEY} names {WORKSPACE_PREFIX}code/elsewhere/{GOVERNANCE}, which is "
                                       "not on this machine; its statement and blob are unchecked"]


def test_control_a_choice_taken_needs_no_section_and_no_serves(workspace: Path) -> None:
    text = valid(workspace)
    for section in RECORD_SECTIONS:
        text = without(section)(text, workspace)
    text = text.replace(line_of(SERVES_KEY, text) + "\n", "").replace(line_of(SETTLED_KEY, text) + "\n", "")
    assert check_record(text.splitlines(), context(workspace))[0] != []  # the control: for review, it is refused
    taken = text.replace(f"{REVIEW_ACT} | name |", f"take | {AGENT_KIND} |")
    assert check_record(taken.splitlines(), context(workspace)) == ([], [])
    assert check_record(text.replace(f"{REVIEW_ACT} | name |", "take | name |").splitlines(), context(workspace)) == ([], [])


def no_decision(workspace: Path) -> str:
    """The valid record with its Decision dropped: a trace that names its statements and takes no decision."""
    return valid(workspace).replace(line_of(DECISION_KEY, valid(workspace)) + "\n", "")


def test_a_record_with_no_decision_is_checked_for_the_statements_it_names(workspace: Path) -> None:
    assert check_record(no_decision(workspace).splitlines(), context(workspace)) == ([], [])  # the control
    reasons, _ = check_record(old_blob(no_decision(workspace), workspace).splitlines(), context(workspace))
    assert any("at 0123abc, which is not the file as committed" in r for r in reasons), reasons
    reasons, _ = check_record(absent_slug(no_decision(workspace), workspace).splitlines(), context(workspace))
    assert any(f"'obj-z', which is no statement of {PROJECT}/{GOVERNANCE}" in r for r in reasons), reasons
    no_serves = no_decision(workspace).replace(line_of(SERVES_KEY, valid(workspace)) + "\n", "").replace(
        line_of(SETTLED_KEY, valid(workspace)) + "\n", "").replace("- obj-a : the record", "- obj-a the record")
    reasons, _ = check_record(no_serves.splitlines(), context(workspace))
    assert any(f"the {OBJECTIVES_SECTION} line '- obj-a the record serves it' is not" in r for r in reasons), reasons


def test_a_body_claiming_no_trace_is_unchecked(workspace: Path) -> None:
    body = ["The prose says why, naming no statement and no slug.", "",
            trailer_line(TRAILER_KEY, "done", WIDTH), trailer_line("Co-Authored-By", "A Contributor <a@example.invalid>",
                                                                   WIDTH)]
    assert check_record(body, context(workspace)) == ([], [])


def test_before_the_cutover_only_the_trailer_block_claims_a_trace(workspace: Path) -> None:
    older = ["Why.", f"{PRINCIPLES_SECTION}: {PRINCIPLE} (the key set has one home); claims-carry-their-check.", "",
             trailer_line(TRAILER_KEY, "done", WIDTH)]
    assert check_record(older, context(workspace, legacy=True)) == ([], [])
    assert check_record(older, context(workspace))[0] != []  # the control: read in the new form, it is refused
    reasons, _ = check_record(old_blob(no_decision(workspace), workspace).splitlines(), context(workspace, legacy=True))
    assert any("at 0123abc, which is not the file as committed" in r for r in reasons), reasons


def test_before_the_cutover_an_older_key_is_read_in_the_new_form(workspace: Path) -> None:
    body = ["Why.", f"{LEGACY_REVIEW_KEY}: scope | the task added", "", f"{TRAILER_KEY}: done", "",
            "Co-Authored-By: A Contributor <a@example.invalid>"]
    legacy = read_record(body, legacy=True)
    assert legacy.reviews == [f"{DECISION_KEY} : {REVIEW_ACT} | scope | the task added"]
    assert legacy.values(TRAILER_KEY) == ["done"] and legacy.findings == ()
    assert check_record(body, context(workspace, legacy=True)) == ([], [])
    current = read_record(body, legacy=False)
    assert current.reviews == [] and len(current.findings) == 2  # the older key, and Task-Status outside the block


def test_a_kind_and_a_principle_of_the_places_brief_are_known(workspace: Path, tmp_path: Path) -> None:
    place = workspace / PROJECT
    (place / "PRINCIPLES.md").write_text("| a-brief-principle | **It.** | none |\n\n- A change (kind `look`).\n")
    text = valid(workspace).replace(f"{REVIEW_ACT} | name |", f"{REVIEW_ACT} | look |").replace(
        f"- {PRINCIPLE} :", "- a-brief-principle :")
    without = place_context(place, workspace, commit_in(place))
    assert len(check_record(text.splitlines(), without)[0]) == 2  # the control: neither is known without the brief
    (place / MARKER).write_text(f'project = "k7qdm3vx"\n{PRINCIPLES_KEY} = "PRINCIPLES.md"\n'
                                f'{CUTOVER_KEY} = "{git(place, "rev-parse", "HEAD").strip()}"\n')
    with_brief = place_context(place, workspace, commit_in(place))
    assert not with_brief.legacy and check_record(text.splitlines(), with_brief)[0] == []


def test_a_commit_is_before_the_cutover_only_when_the_cutover_follows_it(workspace: Path) -> None:
    repo = workspace / PROJECT
    first = git(repo, "rev-parse", "HEAD").strip()
    git(repo, "commit", "-q", "--allow-empty", "-m", "second")
    second = git(repo, "rev-parse", "HEAD").strip()
    assert before_cutover(repo, first, second) and not before_cutover(repo, second, second)
    assert not before_cutover(repo, second, first) and before_cutover(repo, second, None)
    assert not before_cutover(repo, first, "deadbeef")  # a cutover naming no commit puts every commit in the new form


def test_a_commit_checked_again_needs_a_version_its_path_has_held(workspace: Path) -> None:
    text, named = valid(workspace), blob(workspace, PROJECT)
    file = workspace / PROJECT / GOVERNANCE
    file.write_text(file.read_text().replace("- obj-a. It holds.", "- obj-b. It holds."))
    git(workspace / PROJECT, "commit", "-q", "-am", "obj-a retired")
    again = Context(**{**context(workspace).__dict__, "governance": governance_state(workspace, held=True)})
    assert check_record(text.splitlines(), again) == ([], [])  # the version it named, though since revised
    assert any("which is not the file as committed" in r for r in check_record(text.splitlines(), context(workspace))[0])
    reasons, _ = check_record(text.replace(named, "0123abc").splitlines(), again)
    assert any("at 0123abc, which is not the file as committed" in r for r in reasons)  # a blob it never held


def test_a_note_knows_the_brief_of_the_place_it_is_written_from(workspace: Path) -> None:
    home, place = workspace / "data", workspace / PROJECT
    home.mkdir()
    (place / "PRINCIPLES.md").write_text("| a-brief-principle | **It.** | none |\n")
    (place / MARKER).write_text(f'project = "k7qdm3vx"\n{PRINCIPLES_KEY} = "PRINCIPLES.md"\n')
    note = valid(workspace).replace(f"- {PRINCIPLE} :", "- a-brief-principle :")
    assert check_note(note, home, workspace, None, place) == ([], [])
    assert len(check_note(note, home, workspace, None)[0]) == 1  # the control: from no place, the brief is unknown


def test_a_hooks_git_variables_never_reach_the_governance_of_another_repository(workspace: Path,
                                                                                monkeypatch: pytest.MonkeyPatch) -> None:
    # A commit-msg hook in a linked worktree runs with that worktree's GIT_DIR and GIT_INDEX_FILE; the governance a
    # record names is in another repository, here in a subfolder of it, as governance/schedule/GOVERNANCE.md is.
    nested = workspace / PROJECT / "sub"
    nested.mkdir()
    (nested / GOVERNANCE).write_text((workspace / PROJECT / GOVERNANCE).read_text())
    git(workspace / PROJECT, "add", "sub")
    git(workspace / PROJECT, "commit", "-q", "-m", "nested governance")
    named = git(workspace / PROJECT, "rev-parse", f"HEAD:sub/{GOVERNANCE}").strip()
    hooked = workspace / ROOT_PROJECT
    git(hooked, "worktree", "add", "-q", str(workspace / "linked"))
    gitdir = Path(git(workspace / "linked", "rev-parse", "--absolute-git-dir").strip())
    monkeypatch.setenv("GIT_DIR", str(gitdir))
    monkeypatch.setenv("GIT_INDEX_FILE", str(gitdir / "index"))
    state = governance_state(workspace)(f"{PROJECT}/sub/{GOVERNANCE}", named)
    assert state is not None and state.committed and not state.dirty
    (nested / GOVERNANCE).write_text((nested / GOVERNANCE).read_text() + "\nmore\n")
    assert governance_state(workspace)(f"{PROJECT}/sub/{GOVERNANCE}", named).dirty  # type: ignore[union-attr]


# A Confirms records the independent re-trace that reached the same outcome, so it carries that trace: a planted bare
# Confirms is refused, naming what it lacks, and one beside the whole trace passes.
def test_a_confirms_carries_the_re_trace_it_records(workspace: Path) -> None:
    confirmed = trailer_line(CONFIRMS_KEY, git(workspace / PROJECT, "rev-parse", "HEAD").strip()[:9] + " | the choice", WIDTH)
    bare, _ = check_record(["The re-trace reached the same outcome.", "", confirmed], context(workspace))
    assert any(f"a {CONFIRMS_KEY} records the independent re-trace" in r and "it lacks Objectives" in r for r in bare), bare
    whole = valid(workspace).replace(line_of(DECISION_KEY, valid(workspace)), confirmed)
    assert check_record(whole.splitlines(), context(workspace)) == ([], [])


# A task added serves an existing objective of its project, so adding it is the agent's: the data home's commit of a
# task `cranepm add` adds, planted with its choice taken for review as scope, is refused; its control, the same record
# on a task edited, passes, as does the add taken rather than for review.
def test_a_task_added_for_scope_review_is_refused_and_its_take_passes(workspace: Path) -> None:
    scoped = valid(workspace).replace(line_of(DECISION_KEY, valid(workspace)),
                                      trailer_line(DECISION_KEY, f"{REVIEW_ACT} | {SCOPE_KIND} | the task added", WIDTH))
    added = check_message(ADDING_SUBJECT.format(id=TASK_ID, title="A task") + "\n\n" + scoped, {TASK_ID},
                          context=context(workspace))
    assert any("a task added serves an existing objective of its project" in r for r in added), added
    assert check_message(f"chore({TASK_ID}): edited, A task\n\n{scoped}", {TASK_ID}, context=context(workspace)) == []
    taken = scoped.replace(f"{REVIEW_ACT} | {SCOPE_KIND} |", f"take | {SCOPE_KIND} |")
    assert check_message(ADDING_SUBJECT.format(id=TASK_ID, title="A task") + "\n\n" + taken, {TASK_ID},
                         context=context(workspace)) == []
