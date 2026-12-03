"""No user data is in any public file of this repository.

The user's inputs live in the user's own data home, never in the source. The scan looks in every
file of the repository's public copy (tests/public_copy.py) for the path of
the data home the user's settings name and for any node id in its nodes.jsonl, in any form text can
hold it: bare, quoted, in a path or a link, in either case, or inside a longer run of letters and digits,
such as an escaped quote's `%22` before it. It looks for the data home's own ids, never for an id's
pattern, so a word or an example id of an id's shape passes; an id is eight random characters of 32,
so one stands inside other text by chance about once in 10^12 places. What it looks
for comes from the settings of whoever runs it and one read of the data home, both when this module is
imported, before the tests' own settings take their place, so a node another session adds later changes
nothing the scan compares. With no data home found, the scan has nothing of the user's to look for and
reports itself skipped, naming why.

Beside the user's data, the scan looks for three marks of whoever maintains the source, whatever their
settings: a path into their home folder (`maintainer_marks`), such as an agent tool's settings folder
or an absolute home path, where the paths CranePM itself uses there (`~/.config`, `~/.local`, `~/.cache`) and
example folders stay public, and so does Claude Code's own default for its settings folder,
`${CLAUDE_CONFIG_DIR:-$HOME/.claude}`, the folder every user's Claude Code reads when no other is
set; a dated attribution, a name or role with a date in parentheses, the
form a record of who decided what and when takes; and a personal email address, any address but the
maintainer's public one, which pyproject.toml's maintainers give (`MAINTAINER_ADDRESS`), the project's
role addresses (`PROJECT_ADDRESSES`), and those on a domain that names no one: the domains reserved for
examples and tests, and GitHub's no-reply addresses (`personal_addresses`). The checks are functions (`findings`, `maintainer_marks`), so another scan of a
copy can run them too.
"""

import re
import subprocess
import tomllib
from dataclasses import dataclass
from pathlib import Path

import pytest

from cranepm.cli.places import MARKER
from cranepm.cli.datahome import DATA_KEY, read_settings, settings_path
from public_copy import git_env, public_files
from session_machine import users_own

ROOT = Path(__file__).resolve().parents[1]
DATA_HOME_ID = re.compile(r'^\{"id": "([0-9a-hjkmnp-tv-z]{8})"')


def data_home() -> tuple[Path | None, str]:
    """The data home the running user's settings name, when there is one on this machine, else
    None and why there is none."""
    home = read_settings().data_home
    if home is None:
        return None, f"no data home is set in {settings_path()}"
    if not home.is_dir():
        return None, f"the data home {home} the settings name is not a folder on this machine"
    return home, ""


def path_needle(home: Path) -> str:
    """How the data home's path appears in text: from the user's home folder when it lies under it,
    so `~/...` and the absolute path both match, else whole."""
    resolved = home.expanduser().resolve()
    user = Path.home().resolve()
    return resolved.relative_to(user).as_posix() if user in resolved.parents else resolved.as_posix()


@dataclass(frozen=True)
class UserData:
    """What the scan looks for, from one read of the data home: its path as text, the node ids in its
    nodes.jsonl, and that read's count of nodes, one a line."""
    needle: str
    ids: frozenset[str]
    nodes: int


def read_user_data(home: Path) -> UserData:
    """The data home's marks, its ids and its node count all taken from one read of nodes.jsonl."""
    path = home / "nodes.jsonl"
    lines = [line for line in path.read_text().splitlines() if line.strip()] if path.exists() else []
    ids = frozenset(m.group(1) for line in lines if (m := DATA_HOME_ID.match(line)))
    return UserData(path_needle(home), ids, len(lines))


def holds_every_node(data: UserData) -> bool:
    """Whether the scan looks for the data home's path and one id for each of its nodes (an empty set
    would pass every file unread)."""
    return data.nodes > 0 and len(data.ids) == data.nodes and bool(data.needle)


with users_own():  # the user's own settings, which the session's machine sets aside (tests/session_machine.py)
    HOME, NO_HOME = data_home()
    USER = read_user_data(HOME) if HOME else None
NEEDLE = USER.needle if USER else None
IDS = USER.ids if USER else frozenset()


# Each stretch of eight letters or digits, overlapping, so an id is found wherever it stands in text.
WINDOW = re.compile(r"(?=([0-9a-z]{8}))")


def findings(text: str, needle: str | None = None, ids: frozenset[str] | set[str] | None = None) -> list[str]:
    """The user-data marks in `text`: the data home's path, and each of its node ids in any form, matched
    against every eight-character stretch of the text in lower case (WINDOW). The path and ids are the
    module's (NEEDLE, IDS), read when this is called, unless given."""
    needle = NEEDLE if needle is None else needle
    ids = IDS if ids is None else ids
    found = [needle] if needle and needle in text else []
    return found + sorted({m.group(1) for m in WINDOW.finditer(text.lower())} & set(ids))


# A path into a home folder that names a dot-folder other than CranePM's own settings, data and cache, and the
# Claude Code settings file cranepm init writes its rules to (cranepm/cli/claude_settings.py), or an
# absolute home path; and a name or role followed by a date, inside parentheses.
HOME_PATH = re.compile(r"(?:~|\$HOME|\$\{HOME\})/\.(?!config\b|local\b|cache\b|claude/settings\.json\b)[A-Za-z][\w.-]*"
                       r"|(?<![\w}])/(?:Users|home)/[A-Za-z][\w.-]*")
DATED_ATTRIBUTION = re.compile(r"\([^()\d]{1,60}?,\s*(?:19|20)\d{2}-\d{2}-\d{2}\b")
# Claude Code's settings folder as every user has it: its variable, else its default, and nothing inside it.
SHELL_DEFAULT = re.compile(re.escape("${CLAUDE_CONFIG_DIR:-$HOME/.claude}"))


# An email address, begun at no word, address or escape it would continue (`\n@GOVERNANCE.md` is none).
ADDRESS = re.compile(r"(?<![\w.%+\\-])[\w.%+-]+@(?P<domain>[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,})(?![\w-])")
# The domains that name no one: those RFC 2606 and RFC 6761 reserve for examples and tests, and GitHub's
# no-reply addresses, which stand in for a person's own.
NO_ONE = re.compile(r"(?:^|\.)(?:example\.(?:com|net|org)|example|invalid|test|localhost)$|^users\.noreply\.github\.com$",
                    re.IGNORECASE)


def maintainer_address(root: Path = ROOT) -> str:
    """The maintainer's public address, the one personal address a public file may carry: the first
    maintainer's email in pyproject.toml, its one home."""
    return str(tomllib.loads((root / "pyproject.toml").read_text())["project"]["maintainers"][0]["email"])


MAINTAINER_ADDRESS = maintainer_address()
# The project's role addresses, each by itself, as SECURITY.md, CODE_OF_CONDUCT.md and the README give them: a
# role's, not a person's, so they pass while any other address on the project's domain is still flagged.
PROJECT_ADDRESSES = frozenset({"security@cranepm.org", "conduct@cranepm.org", "hello@cranepm.org"})


def personal_addresses(text: str, maintainer: str = MAINTAINER_ADDRESS) -> list[str]:
    """The personal email addresses in `text`: each address but the maintainer's public one, the project's
    role addresses (PROJECT_ADDRESSES) and those on a domain that names no one (NO_ONE)."""
    return [m.group(0) for m in ADDRESS.finditer(text)
            if (address := m.group(0).lower()) != maintainer.lower() and address not in PROJECT_ADDRESSES
            and not NO_ONE.search(m["domain"])]


def maintainer_marks(text: str) -> list[str]:
    """The maintainer's marks in `text`: home-folder paths and dated attributions, outside Claude Code's
    default settings folder (SHELL_DEFAULT), and personal email addresses."""
    defaults = [m.span() for m in SHELL_DEFAULT.finditer(text)]
    return [m.group(0) for pattern in (HOME_PATH, DATED_ATTRIBUTION) for m in pattern.finditer(text)
            if not any(start <= m.start() and m.end() <= end for start, end in defaults)] + personal_addresses(text)


def test_no_public_file_carries_user_data() -> None:
    if HOME is None:
        pytest.skip(f"nothing of the user's to look for: {NO_HOME}")
    texts = public_texts()
    assert len(texts) > 100  # positive control on the listing itself
    assert {name: marks for name, text in texts.items() if (marks := findings(text))} == {}


def public_texts() -> dict[str, str]:
    """Every text file of the public copy, by name."""
    texts = {}
    for name, path in public_files().items():
        try:
            texts[name] = path.read_text()
        except UnicodeDecodeError:
            continue
    return texts


def test_no_public_file_carries_a_maintainers_home_path_dated_attribution_or_personal_address() -> None:
    texts = public_texts()
    assert len(texts) > 100  # positive control on the listing itself
    assert {name: marks for name, text in texts.items() if (marks := maintainer_marks(text))} == {}


def test_plant_a_home_path_and_a_dated_attribution_are_flagged() -> None:
    # Each plant is joined from parts, so this file, which the scan reads too, carries none whole.
    tool, user, when = "/." + "claude", "/Us" + "ers/someone", "2026" + "-11-28"
    assert maintainer_marks(f"The method lives in ~{tool}/reference/decision-method.md.") == [f"~{tool}"]
    assert maintainer_marks(f"~{tool}/settings.local.json") == [f"~{tool}"]  # only the user settings init writes pass
    assert maintainer_marks(f'python3 "$HOME{tool}/hooks/check.py"') == [f"$HOME{tool}"]
    assert maintainer_marks(f"see {user}/code/x") == [user]
    assert maintainer_marks(f"the whole brief (the maintainer, {when}: 'option B')") == [f"(the maintainer, {when}"]
    assert maintainer_marks(f"the guide is CONTRIBUTING.md (A. Person, {when})") == [f"(A. Person, {when}"]
    assert maintainer_marks(f'cat "${{CLAUDE_CONFIG_DIR:-$HOME{tool}/reference/brief.md}}"') == [f"$HOME{tool}"]
    assert maintainer_marks(f'cat "${{CLAUDE_CONFIG_DIR:-$HOME{tool}}}/CLAUDE.md" "$HOME{tool}/notes.md"') == [f"$HOME{tool}"]
    mine = "/." + "mytools"
    assert maintainer_marks(f'run "${{TOOLS:-$HOME{mine}}}/bin/x"') == [f"$HOME{mine}"]


def test_plant_a_personal_address_is_flagged_and_the_maintainers_the_projects_and_no_ones_are_not() -> None:
    # Each plant is joined from parts, so this file, which the scan reads too, carries none whole.
    someone, at = "someone", "@" + "gmail.com"
    maintainer = MAINTAINER_ADDRESS
    assert maintainer.endswith(".com") and personal_addresses(f"write to {maintainer}") == []
    assert maintainer_marks(f"write to {someone}{at}") == [f"{someone}{at}"]
    assert personal_addresses(f"<{someone}{at}>, or {maintainer}") == [f"{someone}{at}"]
    assert personal_addresses(f"x{maintainer}") == [f"x{maintainer}"]  # an address the maintainer's only ends
    assert personal_addresses(f"{maintainer}.evil") == [f"{maintainer}.evil"]
    assert personal_addresses(f"{maintainer.upper()}") == []
    for role in PROJECT_ADDRESSES:
        assert personal_addresses(f"write to {role}, or {role.upper()}") == [], role
    stranger = "stranger" + "@cranepm.org"  # the project's domain, but no role of it
    assert personal_addresses(f"write to security@cranepm.org or {stranger}") == [stranger]
    held = ["x" + "security@cranepm.org", "security@cranepm.org" + ".evil"]  # addresses that only hold a role's
    assert personal_addresses(" or ".join(held)) == held
    for text in ("ada" + "@example.org", "test" + "@example.invalid", "checks" + "@users.noreply.github.com",
                 "x" + "@mail.example", "@GOVERNANCE.md", "\\n" + "@GOVERNANCE.md", "react" + "@18.3.1",
                 "pypa/gh-action-pypi-publish" + "@release/v1"):
        assert personal_addresses(text) == [], text


def test_plant_cranepms_own_home_paths_and_plain_dates_are_not_flagged() -> None:
    for text in ("~/.config/cranepm/config.toml", "~/.local/share/cranepm/cranepm.db", "~/.cache/cranepm/drafts", "~/work/thesis",
                 "~/cranepm-example/data", f"{{tmp_path}}/home/nodes.jsonl", "data date (2026-11-28)",
                 "Start: Sat 2026-11-28 19:32 EST", "${CLAUDE_PLUGIN_ROOT}/working-principles.md",
                 'imports "${CLAUDE_CONFIG_DIR:-$HOME/.claude}/CLAUDE.md"', "~/.claude/settings.json"):
        assert maintainer_marks(text) == [], text


def test_the_scan_holds_every_node_id_of_the_users_data_home() -> None:
    """Positive control on what the scan looks for: with a data home set, it holds one id for each
    of its nodes and its path."""
    if USER is None:
        pytest.skip(f"nothing of the user's to look for: {NO_HOME}")
    assert holds_every_node(USER)
    planted = sorted(USER.ids)[0]
    assert findings(f'{{"id": "{planted}"}}', USER.needle, USER.ids)
    assert findings(f"data home: ~/{USER.needle}\n", USER.needle, USER.ids)


def test_plant_a_node_added_after_the_read_keeps_the_scan_whole(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Another session adding a node between the scan's read and its check changes nothing it compares."""
    nodes = tmp_path / "nodes.jsonl"
    nodes.write_text('{"id": "k7qdm3vx", "kind": "task"}\n{"id": "m2xzp4ab", "kind": "task"}\n')
    monkeypatch.setitem(globals(), "HOME", tmp_path)
    monkeypatch.setitem(globals(), "USER", read_user_data(tmp_path))
    with nodes.open("a") as more:
        more.write('{"id": "q9rst2vw", "kind": "task"}\n')
    test_the_scan_holds_every_node_id_of_the_users_data_home()


def test_plant_no_data_home_is_named_as_the_reason_to_skip(tmp_path: Path) -> None:
    """The tests' scratch settings name no data home, then one that is not on this machine."""
    from conftest import scratch_workspace_line  # here, so a tool importing this module outside pytest loads no conftest
    assert data_home() == (None, f"no data home is set in {settings_path()}")
    missing = tmp_path / "gone"
    settings_path().write_text(scratch_workspace_line() + f'{DATA_KEY} = "{missing}"\n')
    assert data_home() == (None, f"the data home {missing} the settings name is not a folder on this machine")
    missing.mkdir()
    assert data_home() == (missing, "")


def test_plant_with_no_data_home_each_scan_reports_itself_skipped(monkeypatch: pytest.MonkeyPatch) -> None:
    for name, value in (("HOME", None), ("USER", None), ("NO_HOME", "no data home is set in x")):
        monkeypatch.setitem(globals(), name, value)
    for scan in (test_no_public_file_carries_user_data,
                 test_the_scan_holds_every_node_id_of_the_users_data_home):
        with pytest.raises(pytest.skip.Exception, match="no data home is set in x"):
            scan()


def test_plant_user_data_is_flagged_and_fixture_data_is_not() -> None:
    needle, ids = "work/plans", {"k7qdm3vx", "m2xzp4ab"}
    assert findings('id = "k7qdm3vx"\n', needle, ids) == ["k7qdm3vx"]
    assert findings("data home: ~/work/plans\n", needle, ids) == ["work/plans"]
    assert findings('id = "d370knsv"\nparent = "0ga8bnxh"\n', needle, ids) == []


PLAN_ID = "m2xzp4ab"  # a scratch plan's id; k7qdm3vx below is the repository's example id, in no plan


@pytest.mark.parametrize("text", [
    f"cranepm what-if edit {PLAN_ID} hours=40", f'"{PLAN_ID}"', f"// {PLAN_ID}: the timeline ends", f"a test ({PLAN_ID})",
    f"feat({PLAN_ID}): x", f"notes/{PLAN_ID}-brief.md", f"https://example.org/plan/{PLAN_ID}#why",
    f"?task={PLAN_ID}&x=1", f"%22{PLAN_ID}%22", f"fix_{PLAN_ID}_case", PLAN_ID.upper(), f"`{PLAN_ID}`"])
def test_plant_a_plan_id_is_flagged_in_every_form(text: str) -> None:
    """Bare in prose, quoted, in a path or a link, inside an identifier or an escape, or in capitals."""
    assert findings(text, None, {PLAN_ID}) == [PLAN_ID]


@pytest.mark.parametrize("text", [
    "research", "attended", "standard metadata", PLAN_ID[:-1] + "c", PLAN_ID[:-1], "k7qdm3vx", "feat(k7qdm3vx): x",
    "t4sk0006", "d370knsv"])
def test_plant_a_word_or_an_example_id_of_an_ids_shape_passes(text: str) -> None:
    """Negative control: eight-character words, an id one character off or one short, and example ids."""
    assert findings(text, None, {PLAN_ID}) == []


def test_plant_without_a_copybara_config_every_tracked_file_is_public(tmp_path: Path) -> None:
    """A repository with no config keeps nothing private, so the scan reads
    every tracked file where it is, a marker and a would-be private name among them, and no untracked one."""
    repo = tmp_path / "repo"
    for name in ("app.py", MARKER, "docs/" + "dispatches/x.md", "untracked.md"):
        (repo / name).parent.mkdir(parents=True, exist_ok=True)
        (repo / name).write_text("x\n")
    for args in (["init", "-q"], ["add", "app.py", MARKER, "docs"]):
        subprocess.run(["git", "-C", str(repo), *args], check=True, env=git_env(repo))
    assert public_files(repo) == {name: repo / name for name in ("app.py", MARKER, "docs/" + "dispatches/x.md")}
