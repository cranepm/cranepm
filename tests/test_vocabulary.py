"""No bare identifier 'calendar' in src/, and none of the retired words in code, messages and
tests.

"Availability" is when a resource can work; "calendar view" is the combined output.
"""

import ast
import re
from pathlib import Path
from scratch_git import tracked
from session_machine import REPO_ROOT, SOURCE

SRC = Path(SOURCE)


def bare_calendar(root: Path) -> list[str]:
    """Return 'file:line' for every identifier spelled exactly 'calendar'."""
    found = []
    for path in sorted(root.rglob("*.py")):
        for node in ast.walk(ast.parse(path.read_text(), str(path))):
            names: list[str | None] = []
            if isinstance(node, ast.Name):
                names = [node.id]
            elif isinstance(node, ast.Attribute):
                names = [node.attr]
            elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                names = [node.name]
            elif isinstance(node, ast.arg):
                names = [node.arg]
            elif isinstance(node, ast.alias):
                names = [node.name, node.asname]
            if "calendar" in names:
                found.append(f"{path}:{getattr(node, 'lineno', 0)}")
    return found


def test_src_has_no_bare_calendar() -> None:
    assert bare_calendar(SRC) == []


def test_lint_catches_a_planted_calendar(tmp_path: Path) -> None:
    (tmp_path / "plant.py").write_text("calendar = {}\ndef f(calendar: int) -> None: ...\n")
    assert len(bare_calendar(tmp_path)) == 2


# One vocabulary: a node is a project, a group or a task. The retired words name no node, so
# code, messages and tests use none of them. The pattern is built from parts so that this file
# does not match it.

RETIRED = re.compile("|".join([
    "parent" + "[ _]task",
    "(^|[^a-z])" + "le" + "af" + "([^a-z]|$)",
    "(^|[^a-z])" + "le" + "aves" + "([^a-z]|$)",
    "new" + "-slug",
    "task" + " slug",
    # Attended and unattended name the two agent classes, and a node's
    # lookup is by its id, which is no slug.
    "super" + "vised",
    "independent" + " agent",
    "by" + "slug",
]), re.IGNORECASE)
SCANNED = ("src", "tests", "frontend/src")


def retired_words(paths: list[Path]) -> list[str]:
    """'file:line' for every line holding a retired word."""
    found = []
    for path in paths:
        try:
            lines = path.read_text().splitlines()
        except UnicodeDecodeError:
            continue
        found += [f"{path}:{n}" for n, line in enumerate(lines, start=1) if RETIRED.search(line)]
    return found


def tracked_under(*folders: str) -> list[Path]:
    """This repository's tracked files under `folders`."""
    return [REPO_ROOT / name for name in tracked(REPO_ROOT) if name.startswith(tuple(f"{folder}/" for folder in folders))]


def test_code_messages_and_tests_use_no_retired_word() -> None:
    assert retired_words(tracked_under(*SCANNED)) == []


def test_plant_each_retired_word_is_caught(tmp_path: Path) -> None:
    plant = tmp_path / "plant.py"
    plant.write_text("\n".join(["a parent" + " task", "parent" + "_task = 1", "one " + "le" + "af", "the " + "le" + "aves",
                                "cranepm " + "new" + "-slug", "the task" + " slug", "an un" + "super" + "vised lane",
                                "an independent" + " agent task", "get" + "TaskBy" + "Slug(id)", "a leafy word",
                                "groups and tasks", "attended and unattended agents", "getTaskById(id)"]))
    assert retired_words([plant]) == [f"{plant}:{n}" for n in range(1, 10)]
