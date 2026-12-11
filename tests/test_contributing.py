"""The developer guide's claims about this repository hold: every `make <target>` CONTRIBUTING.md names is a target
of the Makefile. The check runs on this repository and on a scratch copy with a planted fault. The exact forms the
guide and AGENTS.md quote, the agent line among them, are checked in tests/test_forms.py."""

import re
from pathlib import Path

from scratch_copy import repository_copy
from session_machine import REPO_ROOT

GUIDE = "CONTRIBUTING.md"
NAMED = re.compile(r"`make ([a-z-]+)")
TARGET = re.compile(r"^([a-z-]+):", re.M)


def missing_targets(root: Path) -> list[str]:
    """The make targets the guide names that the Makefile does not define."""
    defined = set(TARGET.findall((root / "Makefile").read_text()))
    return sorted(set(NAMED.findall((root / GUIDE).read_text())) - defined)


def scratch(tmp_path: Path) -> Path:
    return repository_copy(tmp_path, ["Makefile", GUIDE])


def test_every_make_target_the_guide_names_exists() -> None:
    assert NAMED.findall((REPO_ROOT / GUIDE).read_text())  # the guide names targets, so the check can find a missing one
    assert missing_targets(REPO_ROOT) == []


def test_a_planted_missing_target_is_found(tmp_path: Path) -> None:
    root = scratch(tmp_path)
    (root / "Makefile").write_text((root / "Makefile").read_text().replace("\ncommits:", "\ncommit-form:"))
    assert missing_targets(root) == ["commits"]
