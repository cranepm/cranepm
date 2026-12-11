"""CranePM hands the process that runs it back as it found it, so the tests call it in their own process (conftest's `cli`).

A command writes no environment variable, changes no folder, configures no logging, rebinds no module's
name (`global`) and keeps no cache whose answer depends on the data it reads: anything a call left behind
would reach the next call in the same process. Nor does it bind a standard stream at import, as a default
argument or a module's name, since a call then writes to the stream the import found rather than the one
the call is given. The scan reads src/cranepm's syntax, as test_purity.py's does.

The caches CranePM keeps are in PURE_CACHES, each with why its answer depends on its arguments and the code
alone, never on a data home, a setting or the clock; any other cache is refused.
"""

import ast
from pathlib import Path
from repository_files import PACKAGE_FOLDER

ENVIRON_WRITES = {"update", "pop", "popitem", "setdefault", "clear"}  # os.environ's methods that change it
PROCESS_CALLS = {("os", "putenv"), ("os", "unsetenv"), ("os", "chdir"), ("os", "fchdir"), ("contextlib", "chdir"),
                 ("logging", "basicConfig"), ("logging", "disable"), ("logging", "captureWarnings"),
                 ("config", "dictConfig"), ("config", "fileConfig")}
LOGGER_CALLS = {"addHandler", "setLevel"}  # a logger's methods that configure it
CACHES = {"cache", "lru_cache", "cached_property"}
STREAMS = {("sys", "stdout"), ("sys", "stderr"), ("sys", "stdin")}
PURE_CACHES = {
    "cli/nodes.py:models": "the node schema's models, the same classes on every call: it takes no argument",
    "engine/holidays_us.py:observed_holidays": "a year's federal holidays, fixed by the year alone",
    "cli/scheduling.py:_field_types": "a dataclass's field types, fixed by the class alone",
}


def _dotted(node: ast.AST) -> tuple[str, ...]:
    """The names of an attribute chain, `os.environ.update` as ('os', 'environ', 'update'), and of a chain on a call's
    result from the call on, `getLogger().setLevel` as ('setLevel',); () for any other node."""
    if isinstance(node, ast.Name):
        return (node.id,)
    if isinstance(node, ast.Attribute):
        return (*_dotted(node.value), node.attr)
    return ()


def _is_environ(node: ast.AST) -> bool:
    return _dotted(node)[-1:] == ("environ",)


def _is_stream(node: ast.AST | None) -> bool:
    return node is not None and tuple(_dotted(node)[-2:]) in STREAMS


def process_changes(root: Path) -> list[str]:
    """'file:line what' for each change to the process, each cache outside PURE_CACHES and each standard stream
    bound at import, under `root`."""
    found = []
    for path in sorted(root.rglob("*.py")):
        name = path.relative_to(root).as_posix()
        tree = ast.parse(path.read_text(), str(path))
        found += [f"{name}:{node.lineno} binds a standard stream at import" for node in tree.body
                  if isinstance(node, (ast.Assign, ast.AnnAssign)) and _is_stream(node.value)]
        for node in ast.walk(tree):
            where = f"{name}:{getattr(node, 'lineno', 0)}"
            if isinstance(node, ast.arguments) and any(map(_is_stream, [*node.defaults, *node.kw_defaults])):
                found.append(f"{where} binds a standard stream at import (a default argument)")
            if isinstance(node, (ast.Assign, ast.AugAssign, ast.Delete)):
                targets = node.targets if isinstance(node, (ast.Assign, ast.Delete)) else [node.target]
                found += [f"{where} writes os.environ" for t in targets
                          if isinstance(t, ast.Subscript) and _is_environ(t.value)]
            elif isinstance(node, ast.Call):
                called = _dotted(node.func)
                if len(called) >= 2 and called[-1] in ENVIRON_WRITES and _is_environ(node.func.value):  # type: ignore[attr-defined]
                    found.append(f"{where} writes os.environ ({called[-1]})")
                elif tuple(called[-2:]) in PROCESS_CALLS:
                    found.append(f"{where} calls {'.'.join(called[-2:])}")
                elif called and called[-1] in LOGGER_CALLS:
                    found.append(f"{where} configures logging ({called[-1]})")
            elif isinstance(node, ast.Global):
                found.append(f"{where} rebinds module names ({', '.join(node.names)})")
            elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                for decorator in node.decorator_list:
                    target = decorator.func if isinstance(decorator, ast.Call) else decorator
                    if _dotted(target)[-1:] and _dotted(target)[-1] in CACHES and f"{name}:{node.name}" not in PURE_CACHES:
                        found.append(f"{where} caches {node.name} (@{_dotted(target)[-1]})")
    return found


def test_cranepm_hands_the_process_back_as_it_found_it() -> None:
    assert process_changes(PACKAGE_FOLDER) == []


def test_each_pure_cache_is_still_in_the_source() -> None:
    """An entry whose function is gone would let a new function of its name in."""
    for entry in PURE_CACHES:
        file, function = entry.split(":")
        assert f"def {function}(" in (PACKAGE_FOLDER / file).read_text(), entry


PLANTS = {
    "environ_item.py": "import os\nos.environ['X'] = '1'\n",
    "environ_update.py": "import os\nos.environ.update(X='1')\n",
    "environ_pop.py": "import os\nos.environ.pop('X', None)\n",
    "environ_del.py": "import os\ndel os.environ['X']\n",
    "putenv.py": "import os\nos.putenv('X', '1')\n",
    "chdir.py": "import os\nos.chdir('/')\n",
    "contextlib_chdir.py": "import contextlib\nwith contextlib.chdir('/'):\n    pass\n",
    "basic_config.py": "import logging\nlogging.basicConfig()\n",
    "dict_config.py": "import logging.config\nlogging.config.dictConfig({})\n",
    "handler.py": "import logging\nlogging.getLogger('x').addHandler(logging.NullHandler())\n",
    "level.py": "import logging\nlogging.getLogger().setLevel(10)\n",
    "cache.py": "from functools import cache\n@cache\ndef plan(home):\n    return home\n",
    "lru_cache.py": "import functools\n@functools.lru_cache(maxsize=8)\ndef plan(home):\n    return home\n",
    "cached_property.py": "from functools import cached_property\nclass A:\n    @cached_property\n    def plan(self):\n        return 1\n",
    "global.py": "PLAN = None\ndef load(home):\n    global PLAN\n    PLAN = home\n",
    "pure_name_elsewhere.py": "from functools import cache\n@cache\ndef models():\n    return {}\n",
    "stream_default.py": "import sys\ndef land(out=sys.stderr):\n    out.write('x')\n",
    "stream_keyword_default.py": "import sys\ndef land(*, out=sys.stdout):\n    out.write('x')\n",
    "stream_name.py": "import sys\nOUT = sys.stderr\n",
}


def test_the_scan_catches_each_planted_change_to_the_process(tmp_path: Path) -> None:
    for name, text in PLANTS.items():
        (tmp_path / name).write_text(text)
    assert sorted(line.split(":")[0] for line in process_changes(tmp_path)) == sorted(PLANTS)


def test_the_scan_stays_quiet_on_reads_and_on_a_pure_cache_where_it_is_listed(tmp_path: Path) -> None:
    (tmp_path / "cli").mkdir()
    (tmp_path / "reads.py").write_text("import os, sys\nx = os.environ.get('X')\ny = dict(os.environ)\nz = os.getcwd()\n"
                                       "env = {**os.environ}\nenv['X'] = '1'\n"
                                       "def say(out=None):\n    out = sys.stderr if out is None else out\n"
                                       "    print('x', file=sys.stderr)\n")
    (tmp_path / "cli" / "nodes.py").write_text("from functools import cache\n@cache\ndef models():\n    return {}\n")
    assert process_changes(tmp_path) == []
