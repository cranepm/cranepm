"""The engine and domain read no clock.

import-linter forbids I/O and clock modules (tests/test_layers.py); this scan
catches clock reads through modules it cannot forbid, such as datetime.
"""

import ast
from pathlib import Path
from repository_files import PACKAGE_FOLDER

CLOCK_CALLS = {("datetime", "now"), ("datetime", "utcnow"), ("datetime", "today"), ("date", "today"), ("time", "time")}


def clock_calls(root: Path) -> list[str]:
    """Return 'file:line call' for every clock read under root."""
    found = []
    for path in sorted(root.rglob("*.py")):
        for node in ast.walk(ast.parse(path.read_text(), str(path))):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
                owner = node.func.value
                name = owner.attr if isinstance(owner, ast.Attribute) else getattr(owner, "id", None)
                if (name, node.func.attr) in CLOCK_CALLS:
                    found.append(f"{path}:{node.lineno} {name}.{node.func.attr}")
    return found


def test_engine_and_domain_read_no_clock() -> None:
    assert clock_calls(PACKAGE_FOLDER / "engine") + clock_calls(PACKAGE_FOLDER / "domain") == []


def test_scan_catches_a_planted_clock_read(tmp_path: Path) -> None:
    (tmp_path / "plant.py").write_text("import datetime\nx = datetime.datetime.now()\ny = datetime.date.today()\n")
    assert len(clock_calls(tmp_path)) == 2
