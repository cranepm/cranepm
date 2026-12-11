"""Each job the tests share has one home, and every test file uses it.

The homes (HOMES): conftest.py calls cranepm, in process with `cli` or, in a test marked `as_program`, as a program;
scratch_git.py runs git; datahome_builder.py builds a scratch data home and conftest.py names it in the settings;
session_machine.py holds the machine, this repository's root and its git identity among it; state_builder.py builds
the engine's values; scratch_governance.py writes GOVERNANCE.md files; scratch_copy.py copies this repository's
files to plant a fault in; registries.py holds the registries; repository_files.py holds the paths of this repository's
files that two or more test files read. Each module constant of a home is that value's home, and a name two homes bind
is refused.

`drift` reads the syntax of every Python module under pyproject.toml's testpaths but the homes and this file, whose
plants are its own data: each test file, and each module beside them, a helper the tests import or a program the checks
run. It finds, in any of them:
- a module constant bound under the name of a home's, or a home's value written out again, a path joined from its
  parts among them, whether joined from the root or from another home's path, alone or as the start of a longer one;
- a path from this repository's root that no home holds, written out in this file and in another module the scan
  reads: each such path has one home among the shared test modules, which both use;
- a file of this repository parsed again, its text read whole from its path and given to a parser (PARSERS): where a
  home holds the file's parsed text, as that value written out, whatever the parser and the read; where none does and
  another module the scan reads parses the file too, in each: its parsed text has one home, which both use;
- a node's record written out, a mapping whose kind is a node's, which datahome_builder's records build;
- the session's git identity written out, which session_machine.py holds.

In each module but a program, one with a top-level `if __name__ == "__main__":`, it finds as well each shared job done
outside its home. A program runs outside a test, where the homes' jobs fail (scratch_git's git and conftest's
cranepm_program fail the test they run in), so it starts git and cranepm and finds this repository's root itself:
- a function defined under the name of a home's public function, which does that home's job again;
- this repository's root written out again, a path from the file's own `__file__` that climbs to it, whatever the
  name it is bound to (the home's own is the one that climbs there from session_machine.py);
- this repository's files copied other than by scratch_copy: shutil copying a path written from the root's name, or
  a file written with the text of one;
- cranepm started as a program other than by conftest's cranepm_program: an argument list running `-m cranepm`, or
  one starting with the command's name, or a fresh interpreter (`sys.executable, "-c"`), or a script that runs
  `-m cranepm`;
- cranepm's `main` called other than by conftest's cli;
- git started other than by scratch_git: an argument list starting with "git".

The fast tier (hooks/pre-commit) runs `drift` on the modules a commit stages alone, so a commit that does a shared
job again is refused at the commit rather than at its landing; make full runs it on every module.

That cranepm runs as a program only in a test marked for it is held where it runs: conftest's cranepm_program fails
any test not marked `as_program`. That a call in process changes nothing for the next is held here too, by a planted
leak, and in src by tests/test_process_state.py.
"""

import ast
import importlib
import os
import tomllib
from pathlib import Path

import pytest

import cranepm.cli.main
from cranepm.domain.model import NodeKind
import conftest
from conftest import AS_PROGRAM, cli, cranepm_program
from scratch_copy import repository_copy
from scratch_git import commit_file, git, new_repo, staged
from session_machine import GIT_IDENTITY, REPO_ROOT

TESTS = Path(__file__).resolve().parent
HOMES = ("conftest.py", "scratch_git.py", "datahome_builder.py", "session_machine.py", "state_builder.py",
         "scratch_governance.py", "scratch_copy.py", "registries.py", "repository_files.py")
COPIES = ("copy", "copy2", "copyfile", "copytree")  # shutil's functions that copy a file or a folder
# the forms of a value a test could write out, a path joined from its parts among them
WRITTEN = (ast.Call, ast.Tuple, ast.List, ast.Dict, ast.GeneratorExp, ast.BinOp)
MAIN_MODULE = "cranepm.cli.main"
# the parsers a test reads a file's text through, and the reads that give them the whole file
PARSERS = ("json.loads", "json.load", "tomllib.loads", "tomllib.load", "yaml.safe_load", "yaml.load", "ast.parse")
READS = ("read_text", "read_bytes", "open")
WRITES, PARSES = "writes out", "parses"  # the uses of a path two modules can share, as the scan names each


def shared_names(folder: Path = TESTS) -> dict[str, str]:
    """Each public function of a home, by its name, with the home that holds it."""
    names = {}
    for home in HOMES:
        for node in ast.parse((folder / home).read_text()).body:
            if isinstance(node, ast.FunctionDef) and not node.name.startswith(("_", "pytest_")):
                names[node.name] = home
    return names


def _module_constants(folder: Path, homes: tuple[str, ...]) -> list[tuple[str, str, ast.expr]]:
    """Each module constant of `homes`, a name in capitals bound once at the top of a home: its name, its home and
    its value's syntax."""
    return [(node.targets[0].id, home, node.value) for home in homes
            for node in ast.parse((folder / home).read_text()).body
            if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name)
            and node.targets[0].id.isupper()]


def shared_constants(folder: Path = TESTS, homes: tuple[str, ...] = HOMES) -> dict[str, tuple[str, str]]:
    """Each module constant of a home, by its name, with the home that holds it and its value's syntax. A name two
    homes bind is refused, since it would name two values."""
    constants: dict[str, tuple[str, str]] = {}
    for name, home, value in _module_constants(folder, homes):
        if name in constants:
            raise ValueError(f"{name} is bound in {constants[name][0]} and in {home}; a shared name has one home")
        constants[name] = (home, ast.dump(value))
    return constants


def _climbs(node: ast.AST) -> int | None:
    """How many folders above its own file the path `node` names, when it is written from `__file__`: Path(__file__)
    names the file, each `.parent` climbs one and `.parents[k]` k + 1, through `.resolve()`; None for any other."""
    if isinstance(node, ast.Subscript) and isinstance(node.value, ast.Attribute) and node.value.attr == "parents" \
            and isinstance(node.slice, ast.Constant) and isinstance(node.slice.value, int):
        below = _climbs(node.value.value)
        return None if below is None else below + node.slice.value + 1
    if isinstance(node, ast.Attribute) and node.attr == "parent":
        below = _climbs(node.value)
        return None if below is None else below + 1
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "resolve":
        return _climbs(node.func.value)
    if isinstance(node, ast.Call) and ast.unparse(node.func) == "Path" \
            and [ast.unparse(arg) for arg in node.args] == ["__file__"]:
        return 0
    return None


def repository_root(folder: Path = TESTS) -> tuple[str, str]:
    """The name and the home of the constant that holds this repository's root: the one a home writes from its own
    path, one folder above the home's."""
    found = [(name, home) for name, home, value in _module_constants(folder, HOMES) if _climbs(value) == 2]
    assert len(found) == 1, found
    return found[0]


ROOT_NAME, ROOT_HOME = repository_root()


def _path_parts(node: ast.AST, paths: dict[str, tuple[str, ...]]) -> tuple[str, ...] | None:
    """The parts of the path from this repository's root that `node` names, or None: ROOT_NAME names the root, a home's
    path constant (`paths`) its path, Path() and str() pass a path through, and each `/ "part"` joins its parts."""
    if isinstance(node, ast.Name):
        return () if node.id == ROOT_NAME else paths.get(node.id)
    if isinstance(node, ast.Call) and ast.unparse(node.func) in ("Path", "str") and len(node.args) == 1:
        return _path_parts(node.args[0], paths)
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Div) and isinstance(node.right, ast.Constant) \
            and isinstance(node.right.value, str):
        base = _path_parts(node.left, paths)
        return None if base is None else base + tuple(part for part in node.right.value.split("/") if part)
    return None


def shared_paths(folder: Path = TESTS, homes: tuple[str, ...] = HOMES) -> dict[str, tuple[str, ...]]:
    """Each module constant of a home that names a path from this repository's root, by its name, with its parts: a
    home may join its path to another home's."""
    constants, paths = _module_constants(folder, homes), {}
    while found := {name: parts for name, _, value in constants
                    if name not in paths and (parts := _path_parts(value, paths))}:
        paths |= found
    return paths


def _parsed_parts(node: ast.AST, paths: dict[str, tuple[str, ...]]) -> tuple[str, ...] | None:
    """The parts of the path from this repository's root whose file `node` parses, or None: a parser of PARSERS
    given the file's text, read whole from a path _path_parts names."""
    if isinstance(node, ast.Call) and ast.unparse(node.func) in PARSERS and node.args:
        read = node.args[0]
        if isinstance(read, ast.Call) and isinstance(read.func, ast.Attribute) and read.func.attr in READS:
            return _path_parts(read.func.value, paths)
    return None


def shared_parses(paths: dict[str, tuple[str, ...]], folder: Path = TESTS,
                  homes: tuple[str, ...] = HOMES) -> dict[str, tuple[str, ...]]:
    """Each module constant of a home that holds a file's parsed text, by its name, with the parts of the file's path
    from this repository's root."""
    return {name: parts for name, _, value in _module_constants(folder, homes)
            if (parts := _parsed_parts(value, paths)) is not None}


def _parses(tree: ast.AST, paths: dict[str, tuple[str, ...]]) -> list[tuple[ast.Call, tuple[str, ...]]]:
    """Each file of this repository that `tree` parses, with the parts of its path, at the call that parses it."""
    return [(node, parts) for node in ast.walk(tree) if isinstance(node, ast.Call)
            and (parts := _parsed_parts(node, paths)) is not None]


def _joins(tree: ast.AST, paths: dict[str, tuple[str, ...]]) -> list[tuple[ast.BinOp, tuple[str, ...]]]:
    """Each path from this repository's root that `tree` writes out, with its parts: the longest join of each chain
    of `/ "part"` on a path _path_parts names."""
    joins = {id(node): (node, parts) for node in ast.walk(tree) if isinstance(node, ast.BinOp)
             and isinstance(node.op, ast.Div) and (parts := _path_parts(node, paths))}
    inner = {id(node.left) for node, _ in joins.values()}
    return [(node, parts) for key, (node, parts) in joins.items() if key not in inner]


def path_uses(files: list[Path], paths: dict[str, tuple[str, ...]] | None = None
              ) -> dict[tuple[str, tuple[str, ...]], set[Path]]:
    """Each use `files` make of a path from this repository's root, WRITES its path written out or PARSES its file
    parsed, by the use and the path's parts, with the files that make it."""
    paths = shared_paths() if paths is None else paths
    uses: dict[tuple[str, tuple[str, ...]], set[Path]] = {}
    for path in files:
        tree = ast.parse(path.read_text(), str(path))
        for use, found in ((WRITES, _joins(tree, paths)), (PARSES, _parses(tree, paths))):
            for _, parts in found:
                uses.setdefault((use, parts), set()).add(path)
    return uses


def _home_path(node: ast.AST, homes: dict[tuple[str, ...], str], paths: dict[str, tuple[str, ...]]) -> str | None:
    """The home constant whose path the join `node`, or the longest join it is made on, writes out, or None."""
    while isinstance(node, ast.BinOp):
        name = homes.get(_path_parts(node, paths) or ())
        if name:
            return name
        node = node.left
    return None


def scanned_files(root: Path = REPO_ROOT) -> list[Path]:
    """Every Python module under the test paths of the repository at `root` but the homes and this file, whose plants
    are the scan's own data."""
    testpaths = tomllib.loads((root / "pyproject.toml").read_text())["tool"]["pytest"]["ini_options"]["testpaths"]
    homes = {(root / TESTS.name / home).resolve() for home in HOMES} | {Path(__file__).resolve()}
    return sorted(p for folder in testpaths for p in (root / folder).rglob("*.py") if p.resolve() not in homes)


def is_program(tree: ast.Module) -> bool:
    """Whether the module `tree` runs as a program, with a top-level `if __name__ == "__main__":`."""
    return any(isinstance(node, ast.If) and ast.unparse(node.test) == "__name__ == '__main__'"
               for node in tree.body)


def staged_files(root: Path = REPO_ROOT) -> list[Path]:
    """The scanned modules a commit in `root` adds or changes, as its index holds them."""
    names = {root / name for name in staged(root)}
    return [path for path in scanned_files(root) if path in names]


def _constant(node: ast.AST) -> object:
    return node.value if isinstance(node, ast.Constant) else None


def _starts_cranepm(elements: list[ast.expr], started: bool) -> str | None:
    """Why an argument list starts cranepm as a program, or None; `started`, whether a subprocess call is given it."""
    values = [_constant(e) for e in elements]
    for before, after in zip(values, values[1:]):
        if before == "-m" and isinstance(after, str) and (after == "cranepm" or after.startswith("cranepm.")):
            return f"runs -m {after}"
    first = elements[0] if elements else None
    if started and (_constant(first) == "cranepm" or (isinstance(first, ast.Name) and first.id == "TECHNICAL_NAME")):
        return "starts the cranepm command"
    if len(elements) >= 2 and ast.unparse(elements[0]) == "sys.executable" and values[1] == "-c":
        return "starts a fresh interpreter"
    return None


def _from_root(node: ast.AST) -> bool:
    """Whether the expression `node` is written from ROOT_NAME, the name of this repository's root in its home."""
    while isinstance(node, (ast.BinOp, ast.Attribute, ast.Call, ast.Subscript)):
        node = node.left if isinstance(node, ast.BinOp) else node.func if isinstance(node, ast.Call) else node.value
    return isinstance(node, ast.Name) and node.id == ROOT_NAME


def _copies_the_repository(call: ast.Call) -> bool:
    """Whether `call` copies a file or folder of this repository: shutil's copy of a path from the repository's root,
    or a file written with the text read from one."""
    called = ast.unparse(call.func)
    if called in {f"shutil.{name}" for name in COPIES}:
        return bool(call.args) and _from_root(call.args[0])
    return called.endswith(".write_text") and any(
        isinstance(arg, ast.Call) and ast.unparse(arg.func).endswith(".read_text") and _from_root(arg.func)
        for arg in call.args)


def _main_aliases(tree: ast.Module) -> tuple[set[str], set[str]]:
    """The names bound to cranepm's main function, and to the module that holds it."""
    functions, modules = set(), set()
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.module == MAIN_MODULE:
            functions |= {a.asname or a.name for a in node.names if a.name == "main"}
        elif isinstance(node, ast.ImportFrom) and node.module == "cranepm.cli":
            modules |= {a.asname or a.name for a in node.names if a.name == "main"}
        elif isinstance(node, ast.Import):
            modules |= {a.asname for a in node.names if a.name == MAIN_MODULE and a.asname}
    return functions, modules


def drift(path: Path, names: dict[str, str], constants: dict[str, tuple[str, str]] | None = None,
          root: Path = REPO_ROOT, uses: dict[tuple[str, tuple[str, ...]], set[Path]] | None = None) -> list[str]:
    """'file:line why' for each place `path`, a module under the repository at `root`, holds a shared value outside its
    home, `constants` by default every home's, or writes out a path from the repository's root, or parses its file,
    where another module of `uses` (path_uses) does too, none by default, or, unless it is a program, does a shared
    job outside its home."""
    constants = shared_constants() if constants is None else constants
    values = {value: (name, home) for name, (home, value) in constants.items()}
    paths = shared_paths()
    homes = {parts: name for name, parts in paths.items()}
    parsed = {parts: name for name, parts in shared_parses(paths).items()}
    uses = path_uses([path], paths) if uses is None else uses
    tree = ast.parse(path.read_text(), str(path))
    depth = len(path.resolve().relative_to(root.resolve()).parts) if path.resolve().is_relative_to(root.resolve()) \
        else None  # how many folders above the file its repository's root is
    jobs = not is_program(tree)  # a program does its own jobs, outside a test
    found = [f"{node.lineno} defines {node.name}, whose home is {names[node.name]}"
             for node in tree.body if jobs and isinstance(node, ast.FunctionDef) and node.name in names]
    found += [f"{node.lineno} binds {target.id}, whose home is {constants[target.id][0]}"
              for node in tree.body if isinstance(node, (ast.Assign, ast.AnnAssign))
              for target in (node.targets if isinstance(node, ast.Assign) else [node.target])
              if isinstance(target, ast.Name) and target.id in constants]
    functions, modules = _main_aliases(tree)
    started = {id(call.args[0]) for call in ast.walk(tree) if isinstance(call, ast.Call) and call.args
               and ast.unparse(call.func).startswith("subprocess.")}
    caught: set[int] = set()  # the nodes inside a home's value written out, found once, as that value
    for node in ast.walk(tree):
        line = getattr(node, "lineno", 0)
        if jobs and isinstance(node, (ast.List, ast.Tuple)):
            why = _starts_cranepm(node.elts, id(node) in started)
            if why:
                found.append(f"{line} {why}; conftest's cranepm_program starts it")
            if node.elts and _constant(node.elts[0]) == "git":
                found.append(f"{line} starts git; scratch_git's git runs it")
        if isinstance(node, ast.Dict) and any(_constant(key) == "kind" and _constant(value) in set(NodeKind)
                                              for key, value in zip(node.keys, node.values)):
            found.append(f"{line} writes out a node's record; datahome_builder's task_record, project_record and "
                         "group_record build it")
        if isinstance(node, WRITTEN) and ast.dump(node) in values and id(node) not in caught \
                and not (isinstance(node, ast.BinOp) and _path_parts(node, paths)):  # a path is found as a path, below
            name, home = values[ast.dump(node)]
            found.append(f"{line} writes out {name}, whose home is {home}")
            caught |= {id(inside) for inside in ast.walk(node)}
        if jobs and depth is not None and isinstance(node, (ast.Attribute, ast.Subscript)) and _climbs(node) == depth:
            found.append(f"{line} writes out this repository's root; {ROOT_HOME}'s {ROOT_NAME} holds it")
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            if jobs and "-m cranepm" in node.value:
                found.append(f"{line} writes a script that runs -m cranepm; conftest's cranepm_on_path writes it")
            if node.value == GIT_IDENTITY[1]:
                found.append(f"{line} names the git identity; session_machine's GIT_IDENTITY holds it")
        elif jobs and isinstance(node, ast.Call):
            if _copies_the_repository(node):
                found.append(f"{line} copies this repository's files; scratch_copy's repository_copy copies them")
            called = node.func
            if (isinstance(called, ast.Name) and called.id in functions) or (
                    isinstance(called, ast.Attribute) and called.attr == "main"
                    and isinstance(called.value, ast.Name) and called.value.id in modules):
                found.append(f"{line} calls cranepm's main; conftest's cli calls it")

    def others(use: str, parts: tuple[str, ...]) -> str:
        return ", ".join(sorted(other.relative_to(root).as_posix() if other.is_relative_to(root) else other.name
                                for other in uses.get((use, parts), set()) - {path}))

    for call, parts in _parses(tree, paths):  # a parse found holds no second finding of the path inside it
        name, shared = parsed.get(parts), others(PARSES, parts)
        if id(call) in caught or not (name or shared):
            continue
        found.append(f"{call.lineno} writes out {name}, whose home is {constants[name][0]}" if name else
                     f"{call.lineno} parses {'/'.join(parts)}, which {shared} parses too; a file's parsed text two "
                     "test modules read has one home among the shared test modules")
        caught |= {id(inside) for inside in ast.walk(call)}
    for node, parts in _joins(tree, paths):
        if id(node) in caught:
            continue
        name, shared = _home_path(node, homes, paths), others(WRITES, parts)
        if name:
            found.append(f"{node.lineno} writes out {name}, whose home is {constants[name][0]}")
        elif shared:
            found.append(f"{node.lineno} writes out {'/'.join(parts)}, which {shared} writes too; a path "
                         "two test modules write has one home among the shared test modules")
    shown = path.relative_to(REPO_ROOT) if path.is_relative_to(REPO_ROOT) else path.name
    return [f"{shown}:{line}" for line in found]


def test_every_test_file_uses_the_shared_helpers_homes() -> None:
    names, uses = shared_names(), path_uses(scanned_files())
    assert [line for path in scanned_files() for line in drift(path, names, uses=uses)] == []


def test_each_test_file_a_commit_stages_uses_the_shared_helpers_homes() -> None:
    """The fast tier's run: the scan of the files the commit stages, read from its snapshot of the commit, each against
    every test file for the paths two of them write."""
    names, uses = shared_names(), path_uses(scanned_files())
    assert [line for path in staged_files() for line in drift(path, names, uses=uses)] == []


def test_the_scan_covers_every_module_and_every_home() -> None:
    files = scanned_files()
    assert len(files) > 80 and TESTS / "cli" / "test_brief.py" in files and TESTS / "engine" / "test_slots.py" in files
    assert {TESTS / "oracle" / "fixture.py", TESTS / "property" / "networks.py"} <= set(files)  # helpers beside the tests
    release = {REPO_ROOT / "release" / "release.py", REPO_ROOT / "release" / "test_release.py"}  # private to the copy
    assert release <= set(files) if (REPO_ROOT / "release").exists() else not release & set(files)
    assert not {TESTS / home for home in HOMES} & set(files) and Path(__file__).resolve() not in files
    assert {"cli", "cli_process", "cranepm_program", "git", "git_result", "committed_data_home", "settings_naming",
            "node", "task_record", "project_record", "group_record", "repository_copy", "plant", "utc", "task",
            "state"} <= set(shared_names())
    constants = shared_constants()
    assert {"NY", "ZONES", "NINE_TO_FIVE", "WEEKDAYS", "HUMAN", "AGENTS", "REPO_ROOT", "FIXTURE_HOME", "FIXTURE_ROOT",
            "FIXTURE_FILE", "FIXTURE_DATA", "GIT_PLACES", "AS_PROGRAM", "TASK_TYPES", "PLUGIN", "MAKEFILE",
            "DASHBOARD_SCHEMA"} <= set(constants)
    assert {home for home, _ in constants.values()} == set(HOMES) - {"scratch_copy.py"}   # which binds none
    assert {"FIXTURE_DATA", "DASHBOARD_SCHEMA", "NODE_SCHEMA", "PLUGIN_HOOKS", "PYPROJECT"} \
        <= set(shared_parses(shared_paths()))
    assert getattr(importlib.import_module(Path(ROOT_HOME).stem), ROOT_NAME) == REPO_ROOT


def test_a_name_two_homes_bind_is_refused(tmp_path: Path) -> None:
    (tmp_path / "one.py").write_text("PLACES = ('a',)\nKEPT = 1\n")
    (tmp_path / "two.py").write_text("PLACES = ('b',)\n")
    with pytest.raises(ValueError, match="PLACES is bound in one.py and in two.py"):
        shared_constants(tmp_path, ("one.py", "two.py"))
    assert set(shared_constants(tmp_path, ("one.py",))) == {"PLACES", "KEPT"}


PLANTS = {
    "a helper of a home's name": "def git(repo, *args):\n    pass\n",
    "a data home's node": "def node(home, ident):\n    pass\n",
    "cranepm by -m": "import subprocess, sys\nsubprocess.run([sys.executable, '-m', 'cranepm.cli.main', 'load'])\n",
    "cranepm by its command": "import subprocess\nfrom cranepm import TECHNICAL_NAME\nsubprocess.run([TECHNICAL_NAME, 'load'])\n",
    "cranepm by name": "import subprocess\nsubprocess.Popen(['cranepm', 'merge'])\n",
    "a fresh interpreter": "import subprocess, sys\nsubprocess.run([sys.executable, '-c', 'print(1)'])\n",
    "a shim": "SHIM = '#!/bin/sh\\nexec python -m cranepm \"$@\"\\n'\n",
    "main in process": "from cranepm.cli.main import main\nmain(['load'])\n",
    "main through its module": "from cranepm.cli import main as cli_main\ncli_main.main(['load'])\n",
    "main through an import": "import cranepm.cli.main as entry\nentry.main(['load'])\n",
    "git by subprocess": "import subprocess\nsubprocess.run(['git', '-C', '.', 'status'])\n",
    "the identity": "ENV = {'GIT_AUTHOR_EMAIL': 'test@example.invalid'}\n",
    "an engine task": "def task(ident, hours=8):\n    pass\n",
    "a node's record": "def test_x():\n    nodes = [{'id': 'aa000001', 'kind': 'task', 'title': 'One'}]\n",
    "a node record's builder": "def group_record(ident, title, parent):\n    pass\n",
    "a copy of a repository file": f"import shutil\nshutil.copy({ROOT_NAME} / 'CITATION.cff', tmp / 'CITATION.cff')\n",
    "a copy of a repository folder": f"import shutil\nshutil.copytree({ROOT_NAME} / 'manual', tmp / 'manual')\n",
    "a repository file's text written out": f"def test_x(tmp_path):\n    (tmp_path / 'f').write_text(({ROOT_NAME} / 'f').read_text())\n",
    "a plant of a test file's own": "def plant(path, old, new):\n    pass\n",
    "an engine constant's name": "WEEKDAYS = {'mon': [['09:00', '17:00']]}\n",
    "the human written out": "RESOURCES = (Resource('human', 'Alex', ResourceKind.RENEWABLE, 'hours', 1),)\n",
    "nine to five written out": "WEEK = tuple((TimeRange(time(9), time(17)),) if d < 5 else () for d in range(7))\n",
    "the zone written out": "def test_x():\n    assert zone == ZoneInfo('America/New_York')\n",
    "the repository's root written again": "TOP = Path(__file__).resolve().parents[1]\n",
    "the repository's root climbed to": "SETTINGS = Path(__file__).parent.parent / 'pyproject.toml'\n",
    "the repository's root's name": f"{ROOT_NAME} = Path('.')\n",
    "the fixture's data home written out": "HOME = fixture_home()\n",
    "the fixture's root node's name": "FIXTURE_ROOT = 'aa000001'\n",
    "git's places written out": "PLACES = ('GIT_DIR', 'GIT_WORK_TREE', 'GIT_INDEX_FILE')\n",
    "conftest's mark's name": "AS_PROGRAM = 'slow'\n",
    "the registries' name": "TASK_TYPES = ()\n",
    "the contract fixture's path written out": f"DATA = {ROOT_NAME} / 'contract' / 'fixtures' / 'minimal.json'\n",
    "the contract fixture's text parsed again": "DATA = json.loads(FIXTURE_FILE.read_text())\n",
    "a home's path at the start of a longer one": f"GUARD = {ROOT_NAME} / 'method' / 'hooks' / 'guard.sh'\n",
    "a home's path joined from another home's": "PREFIX = PLUGIN / 'hooks/shell-prefix.sh'\n",
    "a home's path written out within str": f"SRC = str({ROOT_NAME} / 'src')\n",
    "a home's path written out within Path": f"SRC = Path({ROOT_NAME} / 'src')\n",
    "the data file's schema parsed again": "SCHEMA = json.loads(DASHBOARD_SCHEMA_FILE.read_text())\n",
    "a home's parsed text read and parsed otherwise": "HOOKS = json.load(PLUGIN_HOOKS_FILE.open())\n",
    "a home's parsed text parsed from the root":
        f"HOOKS = json.loads(({ROOT_NAME} / 'method/hooks/hooks.json').read_bytes())\n",
}
QUIET = ("from conftest import cli\nfrom scratch_git import git\nimport subprocess, sys\n"
         "from cranepm.cli.main import build_parser\nfrom cranepm.cli import main as cli_main\n"
         "LINE = 'cranepm = \"cranepm.cli.main:main\"'\n"
         "def scratch(tmp_path):\n    return tmp_path\n"
         "from state_builder import HUMAN, NY, WEEKDAYS\nRESOURCES = (HUMAN,)\n"
         "def week():\n    WEEKDAYS = ()\n    return (TimeRange(time(9), time(12)),), ZoneInfo('UTC')\n"
         "LAZY = replace(HUMAN, attended_share=1.0)\n"
         "from datahome_builder import task_record\nCHORE = {**task_record('aa000001', 'aa000000'), 'kind': 'chore'}\n"
         "EVENT = {'kind': 'push', 'id': 'aa000001'}\n"
         "import shutil\nshutil.copyfile(home / 'GOVERNANCE.md', moved / 'GOVERNANCE.md')\n"
         "from scratch_copy import plant, repository_copy\ncopied = repository_copy(tmp, ['Makefile'])\n"
         "plant(copied / 'Makefile', 'a', 'b')\n"
         "NAMES = {'TECHNICAL_NAME': (TECHNICAL_NAME, 'cranepm')}\n"
         "def run(seed):\n    return subprocess.run([sys.executable, '-m', 'property.networks', str(seed)])\n"
         "def test_x(monkeypatch):\n    monkeypatch.setattr(cli_main, 'HOOK_OUTPUT_CAP', 1)\n"
         "    cli('load')\n    git('.', 'status')\n    subprocess.run([sys.executable, 'script.py'])\n"
         "    assert 'git push' and 'a@example.invalid'\n"
         f"from session_machine import {ROOT_NAME}\nCITATION_FILE = {ROOT_NAME} / 'CITATION.cff'\n"
         "from datahome_builder import FIXTURE_HOME\nPAPER_GOVERNANCE = FIXTURE_HOME.parent / 'fx' / 'GOVERNANCE.md'\n"
         "from datahome_builder import FIXTURE_DATA, FIXTURE_FILE\nTASKS = FIXTURE_DATA['tasks']\n"
         "TEXT = FIXTURE_FILE.read_text()\nSIBLING = FIXTURE_FILE.parent / 'README.md'\n"
         "from repository_files import PLUGIN, DASHBOARD_SCHEMA\nGUARD = PLUGIN / 'hooks' / 'guard.sh'\n"
         f"SPEC = {ROOT_NAME} / 'docs' / 'SPEC.md'\nSRC = Path(SOURCE)\nCOPY = {ROOT_NAME} / 'docs' / 'SPEC.md'\n"
         "PROPERTIES = DASHBOARD_SCHEMA['properties']\n"
         "from repository_files import PLUGIN_HOOKS, RELEASE_WORKFLOW\n[GROUP] = PLUGIN_HOOKS['hooks']['Stop']\n"
         "FLOW = yaml.safe_load(RELEASE_WORKFLOW.read_text())\n"
         f"PINS = yaml.safe_load(({ROOT_NAME} / 'environment.yml').open())\n"
         "SCRIPT = Path(__file__).resolve().parent / 'check_commits.py'\n"
         "PROPERTY = Path(__file__).resolve().parents[0] / 'property'\n"
         "PACKAGE = Path(cranepm.__file__).resolve().parents[1]\n")


@pytest.mark.parametrize("plant", PLANTS)
def test_the_scan_catches_each_planted_drift(plant: str, tmp_path: Path) -> None:
    (tmp_path / "tests").mkdir()
    planted = tmp_path / "tests" / "test_plant.py"
    planted.write_text(PLANTS[plant])
    assert len(drift(planted, shared_names(), root=tmp_path)) == 1, plant


def test_the_fast_tiers_scan_reads_the_staged_modules_alone(tmp_path: Path) -> None:
    """A planted copy staged in a test file or in a helper module beside it is found, a quiet file staged passes, and
    a planted copy committed before, left unstaged, staged in a home or staged outside the test paths is no part of the
    commit's scan."""
    repo = repository_copy(new_repo(tmp_path / "repo", hooks=False), ["pyproject.toml"])
    planted, copied = PLANTS["a copy of a repository file"], PLANTS["the contract fixture's path written out"]
    commit_file(repo, "tests/test_committed.py", planted, "a drift committed before", hooks=False)
    (repo / "tests" / "oracle").mkdir()
    (repo / "docs").mkdir()
    staging = {"tests/test_planted.py": planted, "tests/test_quiet.py": QUIET, "tests/oracle/fixture.py": copied,
               "tests/registries.py": copied, "docs/planted.py": copied}
    for name, text in {**staging, "tests/test_unstaged.py": planted}.items():
        (repo / name).write_text(text)
    git(repo, "add", "--", "pyproject.toml", *staging)
    names = shared_names()
    helper, test_file = repo / "tests" / "oracle" / "fixture.py", repo / "tests" / "test_planted.py"
    assert staged_files(repo) == [helper, test_file, repo / "tests" / "test_quiet.py"]
    found = [line for path in staged_files(repo) for line in drift(path, names)]
    assert len(found) == 2 and found == drift(helper, names) + drift(test_file, names)


PROGRAM = (f"import subprocess\nfrom pathlib import Path\nROOT = Path(__file__).resolve().parents[1]\n"
           f"def git(*args):\n    return subprocess.run(['git', *args])\n"
           f"DATA = {ROOT_NAME} / 'contract' / 'fixtures' / 'minimal.json'\n")


def test_a_program_does_its_own_jobs_and_holds_the_homes_values_in_them(tmp_path: Path) -> None:
    """A program, which runs outside a test, defines and starts its own git and finds the root itself, and a copy of
    a home's value in it is found; the same text imported as a helper is found for each job too."""
    (tmp_path / "tests").mkdir()
    program, helper = tmp_path / "tests" / "check_plant.py", tmp_path / "tests" / "plant.py"
    program.write_text(PROGRAM + 'if __name__ == "__main__":\n    git("status")\n')
    helper.write_text(PROGRAM)
    found = drift(program, shared_names(), root=tmp_path)
    assert len(found) == 1 and "writes out FIXTURE_FILE" in found[0]
    assert len(drift(helper, shared_names(), root=tmp_path)) == 4   # git defined and started, the root, the fixture


PAIR = f"SPEC = {ROOT_NAME} / 'docs' / 'SPEC.md'\n"  # a path no home holds
PAIRED = f"def test_x():\n    assert ({ROOT_NAME} / 'docs/SPEC.md').read_text()\n"  # the same path, split otherwise


def test_a_path_no_home_holds_written_out_in_two_test_files_is_found_in_each(tmp_path: Path) -> None:
    """The planted pair: one finding in each file, naming the other; a path in one file alone, or a home's path read
    through its name in both, stays quiet."""
    (tmp_path / "tests" / "cli").mkdir(parents=True)
    one, two, alone = tmp_path / "tests" / "test_one.py", tmp_path / "tests" / "cli" / "test_two.py", \
        tmp_path / "tests" / "test_alone.py"
    one.write_text(PAIR + "ENV = {'CLAUDE_PLUGIN_ROOT': str(PLUGIN)}\n")
    two.write_text(PAIRED + "HOOKS = PLUGIN_HOOKS_FILE.read_text()\n")
    alone.write_text(f"LICENCE = {ROOT_NAME} / 'LICENSE'\n")
    names, uses = shared_names(), path_uses([one, two, alone])
    assert [len(drift(path, names, root=tmp_path, uses=uses)) for path in (one, two, alone)] == [1, 1, 0]
    assert "docs/SPEC.md, which tests/cli/test_two.py writes too" in drift(one, names, root=tmp_path, uses=uses)[0]
    assert "tests/test_one.py writes too" in drift(two, names, root=tmp_path, uses=uses)[0]
    assert drift(one, names, root=tmp_path) == []   # a file alone, as drift reads it with no other file


# a file no home holds the parsed text of, parsed in two files; the path joined from the root, parsed in two files
PARSE_PAIR = ("FLOW = yaml.safe_load(RELEASE_WORKFLOW.read_text())\n"
              f"PINS = yaml.safe_load(({ROOT_NAME} / 'environment.yml').read_text())\n")
PARSE_PAIRED = ("def test_x():\n    assert yaml.safe_load(RELEASE_WORKFLOW.open())\n"
                f"    assert yaml.load(({ROOT_NAME} / 'environment.yml').read_bytes(), yaml.SafeLoader)\n")


def test_a_file_parsed_in_two_test_files_with_no_home_for_its_text_is_found_in_each(tmp_path: Path) -> None:
    """The planted pair: one finding for each parse in each file, naming the other, whatever the parser and the read,
    and none for the path a parse joins; a file parsed in one file alone stays quiet."""
    (tmp_path / "tests" / "cli").mkdir(parents=True)
    one, two, alone = tmp_path / "tests" / "test_one.py", tmp_path / "tests" / "cli" / "test_two.py", \
        tmp_path / "tests" / "test_alone.py"
    one.write_text(PARSE_PAIR)
    two.write_text(PARSE_PAIRED)
    alone.write_text(f"CITED = yaml.safe_load(({ROOT_NAME} / 'CITATION.cff').read_text())\n")
    names, uses = shared_names(), path_uses([one, two, alone])
    found = {path.name: drift(path, names, root=tmp_path, uses=uses) for path in (one, two, alone)}
    assert [len(lines) for lines in found.values()] == [2, 2, 0]
    assert "parses .github/workflows/release.yml, which tests/cli/test_two.py parses too" in found["test_one.py"][0]
    assert "parses environment.yml, which tests/test_one.py parses too" in found["test_two.py"][1]
    assert drift(one, names, root=tmp_path) == []   # a file alone, as drift reads it with no other file


@pytest.mark.parametrize(("committed", "staged_text", "named", "count"), [(PAIR, PAIRED, "writes too", 1),
                                                                          (PARSE_PAIR, PARSE_PAIRED, "parses too", 2)])
def test_the_fast_tiers_scan_finds_a_path_a_staged_file_shares_with_one_committed_before(
        committed: str, staged_text: str, named: str, count: int, tmp_path: Path) -> None:
    repo = repository_copy(new_repo(tmp_path / "repo", hooks=False), ["pyproject.toml"])
    commit_file(repo, "tests/test_committed.py", committed, "a path used once", hooks=False)
    (repo / "tests" / "test_staged.py").write_text(staged_text)
    git(repo, "add", "--", "tests/test_staged.py")
    names, uses = shared_names(), path_uses(scanned_files(repo))
    found = [line for path in staged_files(repo) for line in drift(path, names, root=repo, uses=uses)]
    assert len(found) == count and all(f"test_committed.py {named}" in line for line in found)


def test_the_scan_stays_quiet_on_the_homes_own_forms(tmp_path: Path) -> None:
    (tmp_path / "tests").mkdir()
    planted = tmp_path / "tests" / "test_quiet.py"
    planted.write_text(QUIET)
    assert drift(planted, shared_names(), root=tmp_path) == []


def test_a_call_that_changes_the_environment_and_the_folder_changes_nothing_for_the_next_call(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """The plant: a main that sets a variable, changes the folder and the zone, and replaces a standard stream, as a
    leaking command would; the next call sees none of it, and neither does the test."""
    planted = tmp_path / "elsewhere"
    planted.mkdir()
    seen: list[tuple[str | None, str, str | None]] = []
    real = cranepm.cli.main.main

    def leaking(argv: list[str]) -> int:
        seen.append((os.environ.get("CRANEPM_PLANTED"), os.getcwd(), os.environ.get("TZ")))
        os.environ["CRANEPM_PLANTED"] = "leaked"
        os.environ["TZ"] = "UTC"
        os.chdir(planted)
        print("said", flush=True)
        raise SystemExit("a refusal")

    folder, zone = os.getcwd(), os.environ["TZ"]
    monkeypatch.setattr(cranepm.cli.main, "main", leaking)
    first, second = cli("one"), cli("two", cwd=tmp_path)
    assert seen == [(None, folder, zone), (None, str(tmp_path), zone)]   # the second call sees none of the first's
    assert (os.environ.get("CRANEPM_PLANTED"), os.getcwd(), os.environ["TZ"]) == (None, folder, zone)
    assert (first.returncode, first.stdout, first.stderr) == (1, "said\n", "a refusal\n")   # SystemExit's text, as a program's
    monkeypatch.setattr(cranepm.cli.main, "main", real)
    assert cli("--version").returncode == 0 and cli("no-such-command").returncode == 2   # argparse's own exits


def test_an_environment_given_is_the_calls_whole_environment_and_the_tests_is_kept() -> None:
    os.environ["CRANEPM_KEPT"] = "the test's"
    try:
        given = cli("check-action", env={"PATH": os.environ["PATH"], "CRANEPM_ONLY": "given"}, stdin="{}")
        assert given.returncode == 0 and os.environ["CRANEPM_KEPT"] == "the test's" and "CRANEPM_ONLY" not in os.environ
    finally:
        del os.environ["CRANEPM_KEPT"]


def test_a_test_not_marked_as_program_cannot_start_cranepm() -> None:
    with pytest.raises(pytest.fail.Exception, match=f"only a test marked {AS_PROGRAM}"):
        cranepm_program()


@conftest.as_program
def test_a_test_marked_as_program_starts_this_trees_cranepm() -> None:
    assert cranepm_program()[1:] == ["-m", "cranepm"]
    assert conftest.cli_process("--version").returncode == 0
