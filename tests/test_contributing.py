"""The developer guide's claims about this repository hold: every `make <target>` CONTRIBUTING.md names
is a target of the Makefile, and AGENTS.md carries onboard's agent line whole, on a line of its own, and the
import of GOVERNANCE.md, so `cranepm onboard` run in a clone (which writes both into AGENTS.md when no
CLAUDE.md is present) changes nothing in the tracked file. Each check runs on this repository and on a scratch copy with a
planted fault."""

import re
import shutil
from pathlib import Path

from cranepm.cli.onboard import AGENT_LINE, AGENTS_FILE, GOVERNANCE_IMPORT, imports_governance

ROOT = Path(__file__).resolve().parents[1]
GUIDE = "CONTRIBUTING.md"
NAMED = re.compile(r"`make ([a-z-]+)")
TARGET = re.compile(r"^([a-z-]+):", re.M)


def missing_targets(root: Path) -> list[str]:
    """The make targets the guide names that the Makefile does not define."""
    defined = set(TARGET.findall((root / "Makefile").read_text()))
    return sorted(set(NAMED.findall((root / GUIDE).read_text())) - defined)


def carries_agent_line(root: Path) -> bool:
    text = (root / AGENTS_FILE).read_text()
    return AGENT_LINE in text.splitlines() and imports_governance(text)


def scratch(tmp_path: Path) -> Path:
    for name in ("Makefile", GUIDE, AGENTS_FILE):
        shutil.copy(ROOT / name, tmp_path / name)
    return tmp_path


def test_every_make_target_the_guide_names_exists() -> None:
    assert NAMED.findall((ROOT / GUIDE).read_text())  # the guide names targets, so the check can find a missing one
    assert missing_targets(ROOT) == []


def test_a_planted_missing_target_is_found(tmp_path: Path) -> None:
    root = scratch(tmp_path)
    (root / "Makefile").write_text((root / "Makefile").read_text().replace("\ncommits:", "\ncommit-form:"))
    assert missing_targets(root) == ["commits"]


def test_agents_file_carries_the_agent_line_whole() -> None:
    assert carries_agent_line(ROOT)


def test_a_planted_change_to_the_agent_line_is_found(tmp_path: Path) -> None:
    root = scratch(tmp_path)
    (root / AGENTS_FILE).write_text((root / AGENTS_FILE).read_text().replace(AGENT_LINE, AGENT_LINE[:-1] + ";"))
    assert not carries_agent_line(root)


def test_a_planted_removal_of_the_governance_import_is_found(tmp_path: Path) -> None:
    root = scratch(tmp_path)
    (root / AGENTS_FILE).write_text((root / AGENTS_FILE).read_text().replace(f"\n{GOVERNANCE_IMPORT}\n", "\n"))
    assert not carries_agent_line(root)
