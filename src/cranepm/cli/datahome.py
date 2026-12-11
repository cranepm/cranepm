"""The user's settings and data home: the one home of the inputs.

Settings live in `$XDG_CONFIG_HOME/cranepm/config.toml` (default `~/.config/cranepm/config.toml`):

    cranepm_data = "~/cranepm-data"               # the data home, the private directory of inputs
    display_zone = "America/New_York"             # the zone times are shown in; unset, the machine's own
    workspace = "~/work"                          # the folder places are recorded relative to; unset,
                                                  # no place is searched for

The data home holds the inputs as files, kept in git for history:

    user.toml      resources and availability, the registries, and health's settings:
                   [[resources]], [[categories]], [[task_types]], [health] (the keys of cranepm/cli/inputs.py)
    nodes.jsonl    every node, a project, a group or a task, one per line in its canonical form
                   (cranepm/cli/nodes.py; the node schema is contract/nodes.schema.json)
    GOVERNANCE.md  the root's governance, the why of all the work, where `cranepm init` writes it

The working tree's nodes have one root, the one project with no parent (`root_problem`), which every
reader of the working tree and so every writer holds them to; `cranepm init` writes a data home with it.

Every id is eight characters drawn once from Crockford's base32 alphabet (`new_id`). The commit
hook `cranepm install-hook` writes checks nodes.jsonl at every commit (cranepm/cli/hook.py).

Every writer of the data home commits its own change, and only it, under the writers' lock (`locked`),
around its whole read, change, commit and write. A writer of one node (`cranepm add`, `cranepm edit`,
`cranepm status`, `cranepm onboard`) commits through `commit_node`: the commit holds the data home's
last commit with that one node changed, so a change another session made and did not commit stays in
the working file, uncommitted and its own. A node the working file holds otherwise than the last
commit is someone's uncommitted change, and a writer of that node is refused rather than mix the two.
The writers of a whole file (`cranepm register` on user.toml, `cranepm fmt` on nodes.jsonl, `cranepm
baseline save` on its baseline's file) commit through `commit_file`, the last commit's file with
their change made. A commit that changes no node names the root (`chore`).

A data home inside CranePM's own source tree is refused, so personal inputs never enter CranePM's source.
"""

import fcntl
import os
import subprocess
import sys
import tempfile
import time
import tomllib
from collections.abc import Callable, Iterator, Mapping, Sequence
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from cranepm import TECHNICAL_NAME
from cranepm.cli.inputs import CODE_ALPHABET, ID_LENGTH, InputError, short, state_from_mapping
from cranepm.cli.nodes import NODES_FILE, GovernanceUnread, canonical_text, check_tree_of, named, parse, upgraded
from cranepm.cli.reads import changed, read_text
from cranepm.domain.model import State

SOURCE_ROOT = Path(__file__).resolve().parents[3]
LOCALTIME = Path("/etc/localtime")
DATA_KEY = f"{TECHNICAL_NAME}_data"  # the data home's setting
WORKSPACE_KEY = "workspace"  # the folder places are recorded relative to
ZONE_KEY = "display_zone"
SETTING_KEYS = {DATA_KEY, ZONE_KEY, WORKSPACE_KEY}
USER_KEYS = {"categories", "task_types", "resources", "health", "estimator"}
INPUT_FILES = ("user.toml", NODES_FILE)
LOCK_FILE = f"{TECHNICAL_NAME}.lock"  # the writers' lock, in the data home's git directory
LOCK_WAIT = 30.0  # seconds a writer waits for the lock before it is refused
GOVERNANCE_SKILL = f"/{TECHNICAL_NAME}:governance"  # the plugin's skill that makes the data home with the user
NO_DATA_HOME_YET = "no data home yet at"  # what every command says while the settings name a folder not made yet


@dataclass(frozen=True)
class Settings:
    data_home: Path | None
    display_zone: str
    workspace: Path | None


def settings_path() -> Path:
    base = os.environ.get("XDG_CONFIG_HOME") or str(Path.home() / ".config")
    return Path(base) / TECHNICAL_NAME / "config.toml"


def default_db() -> Path:
    """`$XDG_DATA_HOME/cranepm/cranepm.db`, or `~/.local/share/cranepm/cranepm.db`: outside any repository."""
    base = os.environ.get("XDG_DATA_HOME") or str(Path.home() / ".local" / "share")
    return Path(base) / TECHNICAL_NAME / f"{TECHNICAL_NAME}.db"


def machine_zone() -> str:
    """The machine's time zone by name: `TZ` when it names one, else the zone /etc/localtime links
    to (macOS and Linux), else UTC."""
    named = os.environ.get("TZ", "").removeprefix(":")
    if named and is_zone(named):
        return named
    try:
        target = os.readlink(LOCALTIME)
    except OSError:
        return "UTC"
    _, found, name = target.partition("zoneinfo/")
    return name if found and is_zone(name) else "UTC"


def is_zone(name: str) -> bool:
    try:
        ZoneInfo(name)
    except (ZoneInfoNotFoundError, ValueError):
        return False
    return True


def read_settings() -> Settings:
    """The user's settings; absent file or keys give no data home, the machine's zone and no workspace. Read as an
    input (`read_text`), since a governance pointer relative to the workspace resolves through them."""
    path = settings_path()
    if not path.exists():
        return Settings(None, machine_zone(), None)
    try:
        data = tomllib.loads(read_text(path))
    except tomllib.TOMLDecodeError as error:
        raise InputError(f"{short(path)}: not valid TOML: {error}") from error
    unknown = sorted(set(data) - SETTING_KEYS)
    if unknown:
        raise InputError(f"{short(path)}: unknown setting(s) {', '.join(unknown)}")
    home = data.get(DATA_KEY)
    zone = data.get(ZONE_KEY) or machine_zone()
    workspace = data.get(WORKSPACE_KEY)
    if home is not None and not isinstance(home, str):
        raise InputError(f"{short(path)}: {DATA_KEY} must be a path")
    if not isinstance(zone, str):
        raise InputError(f"{short(path)}: {ZONE_KEY} must be a time zone name")
    if workspace is not None and (not isinstance(workspace, str) or not workspace):
        raise InputError(f"{short(path)}: {WORKSPACE_KEY} must be a path")
    return Settings(None if home is None else Path(home).expanduser(), zone,
                    None if workspace is None else Path(workspace).expanduser())


def checked_data_home(path: Path) -> tuple[Path, str | None]:
    """The data home resolved, and a warning when it is not a git repository.

    Refused when it lies inside CranePM's own source tree."""
    home = path.expanduser().resolve()
    if home == SOURCE_ROOT or SOURCE_ROOT in home.parents:
        raise InputError(f"the data home {short(home)} is inside CranePM's source tree {short(SOURCE_ROOT)}; "
                         "keep personal inputs outside it")
    if not home.exists():
        raise InputError(f"{NO_DATA_HOME_YET} {short(home)}: in Claude Code, type {GOVERNANCE_SKILL} to make it")
    if not home.is_dir():
        raise InputError(f"the data home {short(home)} is not a directory")
    warning = None
    if not (home / ".git").exists():
        warning = f"the data home {short(home)} is not a git repository; its inputs have no history"
    return home, warning


def data_home(given: Path | None) -> Path:
    """The data home given, or the one in the settings; checked, with a warning when not in git."""
    path = given or read_settings().data_home
    if path is None:
        raise InputError(f"no data home: give --data-home, or set {DATA_KEY} in {short(settings_path())}")
    home, warning = checked_data_home(path)
    if warning:
        print(f"{TECHNICAL_NAME}: warning: {warning}", file=sys.stderr)
    return home


def read_data_home(home: Path) -> State:
    """The inputs in the data home's working tree, which hold its root (`root_problem`)."""
    files = {str(p.relative_to(home)): read_text(p) for p in _input_files(home)}
    return rooted(state_from_files(files, home), home)


def read_data_home_at(home: Path, revision: str) -> State:
    """The inputs in the data home at a git revision (for `cranepm diff`)."""
    listed = _git(home, "ls-tree", "-r", "--name-only", revision).splitlines()
    files = {n: _git(home, "show", f"{revision}:{n}") for n in INPUT_FILES if n in listed}
    return state_from_files(files, home, revision)


def state_from_files(files: Mapping[str, str], home: Path, revision: str | None = None,
                     read_governance: bool = True, governance: Mapping[Path, str] | None = None) -> State:
    """`user.toml` and `nodes.jsonl` as one validated `State`; a data home with no nodes.jsonl yet has
    no nodes. Every node that breaks the node schema, and every project whose governance cannot be
    read, is named in one error, a line each, so each can be fixed in one pass. With `read_governance`
    false, no GOVERNANCE.md is read, and `governance` gives the text of those it names by their path
    (`domain_nodes`)."""
    where = "" if revision is None else f"@{revision}"
    if "user.toml" not in files:
        raise InputError(f"{short(home)}{where}: user.toml is missing")
    user = _parse("user.toml", files["user.toml"], home, where)
    _only(user, USER_KEYS, f"{short(home / 'user.toml')}{where}")
    label = f"{short(home / NODES_FILE)}{where}"
    records = parse(files.get(NODES_FILE, ""), label)
    return state_from_mapping({**user, "nodes": records}, label, home, read_governance, governance)


def root_problem(state: State, home: Path) -> str | None:
    """Why the data home has no root, or None when it has one. The root is the one project with no
    parent: every other project lies beneath it, and its GOVERNANCE.md states the why of all the work.
    The working tree is held to it, and a past revision is not, so `cranepm diff` reaches back before the
    root was written."""
    tops = sorted(p.id for p in state.projects if p.parent is None)
    if len(tops) == 1:
        return None
    if not tops:  # no project at all: parent links form no cycle, so any project leads up to one with no parent
        return (f"{short(home)}: the data home has no root, the one project above all the others, whose GOVERNANCE.md "
                f"states the why of all your work; write its governance with `{TECHNICAL_NAME} governance {short(home)}`, "
                f"then add it with `{TECHNICAL_NAME} add project title=<title> category=<category> "
                f"governance={short(home / 'GOVERNANCE.md')}`; `{TECHNICAL_NAME} init` makes a new data home with its root")
    return (f"{short(home)}: {len(tops)} projects have no parent ({', '.join(tops)}), and a data home has one root, the "
            "project above all the others; give every other project a parent, the root or a project beneath it: "
            f"parent=<id> in `{TECHNICAL_NAME} add`, or `{TECHNICAL_NAME} edit <id> parent=<id>`")


def inputs_newer_than(home: Path, cache: Path) -> bool:
    """Whether the store at `cache` is older than its inputs: whether any file `cranepm load` read to
    build it, as the store records them (cranepm/cli/reads.py), no longer matches the disk, or the
    store was built from another data home than `home`. A store that does not exist or keeps no
    record is older than every input. It keeps the store, CranePM's cache of the inputs, fresh
    against them; the day's schedule is keyed on the state the store gives
    (cranepm/cli/scheduling.py), so it follows the store."""
    from cranepm.store.sqlite import StoreError, inputs_read
    if not cache.exists():
        return True
    try:
        reads = inputs_read(cache)
    except StoreError:
        return True
    return str(home / "user.toml") not in {path for path, _, _ in reads} or changed(reads)


def new_id(existing: set[str], choose: Callable[[str], str] | None = None) -> str:
    """A fresh node id: eight characters of Crockford's base32, each drawn by `choose` (default
    `secrets.choice`), drawn again until no existing node's id has it."""
    import secrets
    choose = choose or secrets.choice
    for _ in range(10_000):
        ident = "".join(choose(CODE_ALPHABET) for _ in range(ID_LENGTH))
        if ident not in existing:
            return ident
    raise InputError("no free id found")


def appended(text: str, block: str) -> str:
    """`text` with `block` (TOML text) added after one blank line; the text before it is kept as written."""
    return text + ("" if not text or text.endswith("\n") else "\n") + "\n" + block


def read_data_home_with(home: Path, name: str, text: str, governance: Mapping[Path, str] | None = None) -> State:
    """The inputs in the data home's working tree, with the file `name` (relative to the home)
    read as `text`, and each GOVERNANCE.md `governance` names by its path as the text it gives:
    what `cranepm load` would read once they are written."""
    files = {str(p.relative_to(home)): p.read_text() for p in _input_files(home)}
    files[name] = text
    return rooted(state_from_files(files, home, governance=governance), home)


class Rootless(InputError):
    """The data home read in full but for its root (`root_problem`). A writer of nodes.jsonl still takes a
    change, so the ones that give it its root can be written (`checked_nodes`)."""


def rooted(state: State, home: Path) -> State:
    """`state`, refused when it has no root."""
    problem = root_problem(state, home)
    if problem:
        raise Rootless(problem)
    return state


def checked_nodes(home: Path, records: list[dict[str, Any]],
                  governance: Mapping[Path, str] | None = None) -> tuple[str, State | None]:
    """The canonical text of nodes.jsonl holding `records`, checked before any writer writes it, against the data
    home as it will be once it is written: the node schema and the tree always hold, and when the data home then
    loads as `cranepm load` reads it, that state is returned. `governance` gives the text a GOVERNANCE.md will hold,
    by its path, for a writer that writes it with the nodes (cranepm/cli/revise.py).

    A data home that will not load is judged against the data home as it is. One that loads as it is takes no
    change that breaks it: refused with the load's error. One that does not load only for what a change to its
    nodes mends takes a change, so the one that mends it can be written: a project whose GOVERNANCE.md cannot be
    read yet (`GovernanceUnread`), or no one root (`Rootless`); a change after which it still waits is checked as
    the load reads the data home but for what it waits on, the governance of its projects, and the root while it
    has none, and a warning on stderr says so, naming why; no state is returned. One that does not load for any
    other reason, a user.toml or a node the load refuses, each break named a line each, takes a change that mends
    at least one of them and adds none, so a home broken in several nodes is mended an edit at a time: a warning
    on stderr names what stays broken, and no state is returned. Any other change, one that mends none or adds a
    break, is refused with nothing written, naming what keeps the data home from loading once it is written."""
    text = canonical_text(records)
    label = short(home / NODES_FILE)
    check_tree_of(parse(text, label), label)
    try:
        return text, read_data_home_with(home, NODES_FILE, text, governance)  # as it will be, read in full
    except InputError as error:
        after = error
    try:
        read_data_home(home)
    except (GovernanceUnread, Rootless) as waiting:
        _waiting(home, text, waiting, governance)
        return text, None
    except InputError as before:
        _mended(home, before, after)
        return text, None
    raise after


def _waiting(home: Path, text: str, waiting: InputError, governance: Mapping[Path, str] | None) -> None:
    """Check `text` as the load reads the data home but for what it waits on, `waiting`, a project's governance or
    its root, and warn that it was; refused, naming the load's error, when the data home does not load for any
    other reason."""
    files = {str(p.relative_to(home)): p.read_text() for p in _input_files(home)}
    unread = isinstance(waiting, GovernanceUnread)
    try:
        before = state_from_files(files, home, read_governance=not unread, governance=governance)
    except InputError as error:  # what the governance read first hid
        raise _unloaded(home, error) from error
    rootless = root_problem(before, home)
    root = rootless is None
    after = state_from_files({**files, NODES_FILE: text}, home, read_governance=not unread, governance=governance)
    if root:
        rooted(after, home)
    waits = " and ".join([*(["the governance of its projects"] if unread else []), *([] if root else ["its root"])])
    print(f"{TECHNICAL_NAME}: warning: the data home {short(home)} does not load yet, so this change was checked as "
          f"`{TECHNICAL_NAME} load` reads it but for {waits}, which it waits on:\n"
          + "".join(f"  {line}\n" for line in [*str(waiting).splitlines(), *([rootless] if unread and rootless else [])]),
          end="", file=sys.stderr)


def _mended(home: Path, before: InputError, after: InputError) -> None:
    """Take a change to a data home that does not load as it is, `before`, and will not once it is written, `after`,
    when what keeps it from loading after is part of what kept it before, warning of what stays; refuse it
    otherwise, naming what keeps it from loading once written. Each break is a line of the load's error, the nodes
    file's label before the first taken off, since which break comes first moves as others are mended."""
    label = f"{short(home / NODES_FILE)}: "
    was, stays = ({line.removeprefix(label) for line in str(error).splitlines()} for error in (before, after))
    if stays < was:
        print(f"{TECHNICAL_NAME}: warning: this change mends part of what keeps the data home {short(home)} from "
              f"loading; it still does not load:\n" + "".join(f"  {line}\n" for line in str(after).splitlines()),
              end="", file=sys.stderr)
        return
    if stays <= was:
        raise _unloaded(home, after)
    raise InputError(f"the data home {short(home)} does not load as it is, and this change adds to what keeps it "
                     f"from loading, so nothing is written; once written, it would not load:\n{after}")


def _unloaded(home: Path, error: InputError) -> InputError:
    """The refusal of a writer whose change mends nothing in a data home that does not load, naming what keeps it
    from loading."""
    return InputError(f"the data home {short(home)} does not load as it is, so nothing is written until it is "
                      f"mended:\n{error}")


# The variables that say where the user's git configuration lives: the user's, never set by git for a
# repository, so they stay when the data home's git drops the rest.
GIT_CONFIG_LOCATIONS = frozenset({"GIT_CONFIG_GLOBAL", "GIT_CONFIG_SYSTEM", "GIT_CONFIG_NOSYSTEM"})


def data_home_env() -> dict[str, str]:
    """The environment for git in the data home: every variable git sets for the repository a hook runs in
    dropped, so a hook's commit lands in the data home, made by the data home's own identity at its own
    time; a linked worktree's hook, for one, is given that worktree's GIT_DIR and GIT_INDEX_FILE, and
    the commit's GIT_AUTHOR_DATE. The variables locating the user's git configuration stay, so that
    identity is the user's configured one (GIT_CONFIG_LOCATIONS)."""
    return {k: v for k, v in os.environ.items() if not k.startswith("GIT_") or k in GIT_CONFIG_LOCATIONS}


def uncommitted(home: Path) -> list[str]:
    """The paths the data home holds uncommitted, as `git status --porcelain` names them; none when it is
    not a git repository."""
    found = subprocess.run(["git", "-C", str(home), "status", "--porcelain"], capture_output=True, text=True,
                           env=data_home_env())
    return [] if found.returncode != 0 else [line[3:] for line in found.stdout.splitlines() if line.strip()]


class DataHomeLocked(InputError):
    """Another writer held the data home's lock for longer than a writer waits."""


class DataHomeUnwritable(InputError):
    """This process may not open the data home's lock for writing, as a worker's held shell command may not
    (cranepm/cli/guard.py)."""


def lock_path(home: Path) -> Path:
    """The writers' lock file: `cranepm.lock` in the data home's git directory, which git never tracks, or
    beside nodes.jsonl when the data home is not a git repository, where nothing is committed."""
    found = subprocess.run(["git", "-C", str(home), "rev-parse", "--git-path", LOCK_FILE], capture_output=True,
                           text=True, env=data_home_env())
    return home / (found.stdout.strip() if found.returncode == 0 else f".{LOCK_FILE}")


@contextmanager
def locked(home: Path) -> Iterator[None]:
    """Hold the data home's writers' lock, an exclusive `flock` on `lock_path`, for a read, change, commit
    and write of its files; wait at most LOCK_WAIT seconds for another writer to release it, then
    refuse with nothing written. The file is never removed, so every writer locks the same one. A process that
    may not open it for writing is refused with nothing written, its reason naming the worker's held shell."""
    path = lock_path(home)
    deadline = time.monotonic() + LOCK_WAIT
    try:
        opened = path.open("a")
    except PermissionError:
        raise DataHomeUnwritable(
            f"this process may not write the data home {short(home)} (the lock {short(path)}), as a worker's shell "
            f"command, held to its worktree, may not; {TECHNICAL_NAME} run alone in a call of its own writes it") from None
    with opened as handle:
        while True:
            try:
                fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except BlockingIOError:
                if time.monotonic() >= deadline:
                    raise DataHomeLocked(
                        f"another {TECHNICAL_NAME} command held the data home {short(home)} for more than {LOCK_WAIT:g} s "
                        f"(the lock {short(path)}), so nothing is written over what it writes; run this again once it "
                        "finishes, since its process releases the lock when it ends") from None
                time.sleep(0.05)
        try:
            yield
        finally:
            fcntl.flock(handle, fcntl.LOCK_UN)


def committed_text(home: Path, name: str) -> str | None:
    """The file `name`, relative to the data home, as the data home's last commit holds it; None when the
    data home is not a git repository, has no commit yet, or its last commit holds no such file."""
    path = _repository_path(home, name)
    if path is None or _run(home, "rev-parse", "--verify", "-q", "HEAD").returncode != 0:
        return None
    shown = _run(home, "show", f"HEAD:{path}")
    return shown.stdout if shown.returncode == 0 else None


def commit_file(home: Path, name: str, content: str, text: str, message: str) -> str | None:
    """Commit one writer's change to the data home's file `name` (relative to the home) alone, with
    `message`: `content` is the last commit's file with that change made (`committed_text`), and
    `text` the working file with it, written once the commit is made. Return the commit's short hash,
    or None when the data home is not a git repository, where `text` is written alone.

    The commit is built in an index of its own, so the data home's pre-commit hook checks what is
    committed; the data home's index is then set to the commit for that file, and the working file
    holds this change and any other a session made and did not commit. A commit git refuses writes
    nothing."""
    target = home / name
    path = _repository_path(home, name)
    if path is None:
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text)
        return None
    made = commit_alone(home, {path: content}, message, data_home_env())
    if made.returncode != 0:
        raise InputError(f"the data home's commit failed, so nothing is written: {(made.stderr or made.stdout).strip()}")
    synced = _run(home, "reset", "-q", "--", path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text)
    made_as = _run(home, "rev-parse", "--short", "HEAD").stdout.strip()
    if synced.returncode != 0:
        raise InputError(f"committed in the data home as {made_as}, but its index was not set to the commit: "
                         f"{synced.stderr.strip()}; run `git -C {short(home)} reset -- {name}`")
    return made_as


def commit_alone(repo: Path, files: Mapping[str, str], message: str,
                 env: Mapping[str, str]) -> subprocess.CompletedProcess[str]:
    """Commit `files`, each a path from the top of `repo`'s repository and the text the commit holds there,
    on its last commit, or as its first, with `message` and alone: the commit is built in an index of its
    own, so the repository's hooks check what is committed, and nothing else staged or changed there
    enters it; with no files, the commit holds its last commit's tree and its message alone. Return git's run
    that failed, or the commit's; the repository's own index is left as it was."""
    def git(*args: str, stdin: str | None = None, index: Path | None = None) -> subprocess.CompletedProcess[str]:
        return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, input=stdin,
                              env={**env} if index is None else {**env, "GIT_INDEX_FILE": str(index)})
    born = git("rev-parse", "--verify", "-q", "HEAD").returncode == 0
    with tempfile.TemporaryDirectory() as scratch:
        index = Path(scratch) / "index"
        made = git("read-tree", "HEAD" if born else "--empty", index=index)
        for path, text in files.items():
            if made.returncode != 0:
                break
            made = blob = git("hash-object", "-w", "--stdin", stdin=text)
            if blob.returncode == 0:
                made = git("update-index", "--add", "--cacheinfo", f"100644,{blob.stdout.strip()},{path}", index=index)
        if made.returncode == 0:
            made = git("commit", "-q", *([] if files else ["--allow-empty"]), "-F", "-", stdin=message, index=index)
    return made


def commit_note(home: Path, message: str) -> str:
    """Commit `message` alone in the data home, a decision's record that changes no file (`commit_alone` with no
    files), so its pre-commit hook still checks the nodes as committed; return the commit's short hash. Refused,
    with nothing written, when the data home is not a git repository, which has no history to hold a note, or
    when git refuses the commit."""
    if _repository_path(home, NODES_FILE) is None:
        raise InputError(f"the data home {short(home)} is not a git repository, so a note alone has no history to "
                         "go in; nothing is written")
    made = commit_alone(home, {}, message, data_home_env())
    if made.returncode != 0:
        raise InputError(f"the data home's commit failed, so nothing is written: {(made.stderr or made.stdout).strip()}")
    return _run(home, "rev-parse", "--short", "HEAD").stdout.strip()


def commit_node(home: Path, text: str, before: dict[str, Any] | None, after: dict[str, Any],
                message: str) -> str | None:
    """Commit one node's change in the data home, `before` (None for a node added) to `after`, with
    `message`, then write `text`, the checked working nodes.jsonl holding it (`commit_nodes`)."""
    return commit_nodes(home, text, [(before, after)], message)


def commit_nodes(home: Path, text: str, changes: Sequence[tuple[dict[str, Any] | None, dict[str, Any]]],
                 message: str) -> str | None:
    """Commit the nodes' changes in the data home, each `before` (None for a node added) to `after`, in one
    commit with `message`, then write `text`, the checked working nodes.jsonl holding them (`commit_file`);
    return the commit's short hash, or None when the data home is not a git repository, where `text` is
    written alone. The commit holds the last commit's nodes.jsonl with those nodes changed (`nodes_committed`)."""
    if _repository_path(home, NODES_FILE) is None:
        return commit_file(home, NODES_FILE, text, text, message)
    return commit_file(home, NODES_FILE, nodes_committed(home, changes), text, message)


def nodes_committed(home: Path, changes: Sequence[tuple[dict[str, Any] | None, dict[str, Any]]]) -> str:
    """The data home's last commit's nodes.jsonl with each node's change made, `before` (None for a node added) to
    `after`, in its canonical form. Refused, with nothing written, when the last commit holds a node otherwise than
    its `before` (an uncommitted change to the same node), or when a change rests on an uncommitted node."""
    shown = committed_text(home, NODES_FILE)
    label = f"{short(home / NODES_FILE)} (last commit)"
    last = parse(shown, label) if shown is not None else []
    by_id = {r["id"]: r for r in last}
    for before, after in changes:
        if by_id.get(after["id"]) != before:
            raise InputError(f"{named(after)} holds an uncommitted change in the data home {short(home)}, likely "
                             f"another session's; this change would mix with it, so nothing is written. Commit or undo "
                             f"that change first (`git -C {short(home)} diff -- {NODES_FILE}`), then run this again")
        by_id[after["id"]] = after
    content = canonical_text(list(by_id.values()))
    try:
        check_tree_of(parse(content, label), label)
    except InputError as error:
        names = ", ".join(named(after) for _, after in changes)
        raise InputError(f"{names}: the change rests on nodes the data home {short(home)} holds uncommitted, so "
                         f"nothing is written; commit them first. On the last commit:\n{error}") from error
    return content


def committed_root(home: Path) -> str | None:
    """The id of the root, the one project with no parent, in the data home's last commit; None when it holds
    no single one. A commit that changes no node, such as a registry's, names the root, as `cranepm init`'s
    first commit does. A last commit whose projects still carry parents is read as `cranepm fmt` moves them
    (`upgraded`), so the commit that moves them names the root too."""
    shown = committed_text(home, NODES_FILE)
    records = parse(upgraded(shown)[0], f"{short(home / NODES_FILE)} (last commit)") if shown is not None else []
    tops = [r["id"] for r in records if r["kind"] == "project" and "parent" not in r]
    return tops[0] if len(tops) == 1 else None


def chore(home: Path, summary: str) -> str:
    """The subject of a data home's commit that changes no node: `chore(<root id>): <summary>`, as
    `committed_root` names the root, or `chore: <summary>` in a data home with no root yet."""
    root = committed_root(home)
    return f"chore({root}): {summary}" if root else f"chore: {summary}"


def _repository_path(home: Path, name: str) -> str | None:
    """`name`, relative to the data home, as a path in its git repository; None when it is not one."""
    prefix = _run(home, "rev-parse", "--show-prefix")
    return None if prefix.returncode != 0 else prefix.stdout.strip() + name


def _run(home: Path, *args: str, stdin: str | None = None, index: Path | None = None) -> subprocess.CompletedProcess[str]:
    """git in the data home, in its own environment (`data_home_env`), with `index` as its index when given."""
    env = data_home_env()
    return subprocess.run(["git", "-C", str(home), *args], capture_output=True, text=True, input=stdin,
                          env=env if index is None else {**env, "GIT_INDEX_FILE": str(index)})


def _input_files(home: Path) -> list[Path]:
    user = home / "user.toml"
    if not user.exists():
        raise InputError(f"{short(home)}: user.toml is missing")
    nodes = home / NODES_FILE
    return [user, *([nodes] if nodes.exists() else [])]


def _parse(name: str, text: str, home: Path, where: str) -> dict[str, Any]:
    try:
        return tomllib.loads(text)
    except tomllib.TOMLDecodeError as error:
        raise InputError(f"{short(home / name)}{where}: not valid TOML: {error}") from error


def _only(raw: Mapping[str, Any], allowed: set[str], where: str) -> None:
    unknown = sorted(set(raw) - allowed)
    if unknown:
        raise InputError(f"{where}: unknown field(s) {', '.join(unknown)}")


def _git(home: Path, *args: str) -> str:
    result = subprocess.run(["git", "-C", str(home), *args], capture_output=True, text=True)
    if result.returncode != 0:
        raise InputError(f"git {' '.join(args)} in {short(home)}: {result.stderr.strip()}")
    return result.stdout
