"""GOVERNANCE.md files in scratch places, and the contract fixture's data home that points to them.

A project's governance comes only from the GOVERNANCE.md its pointer names,
and a pointer is an absolute path. The fixture's data home is the small example CranePM ships
(src/cranepm/example/small/, written by cranepm/cli/example.py's `write_example`), whose nodes name their
governance under the placeholder folder @GOVERNANCE@: `write_fixture_home` writes it into a scratch
folder, its data home in data/ and the placeholder replaced by that folder. The tests share one
scratch folder per run (`fixture_home`).

`write_governance` writes any other test's GOVERNANCE.md in the form cranepm/cli/governance.py reads.
"""

import atexit
import shutil
import tempfile
from collections.abc import Iterable
from functools import cache
from pathlib import Path

from cranepm.cli.example import PLACEHOLDER, SMALL, example_zone, write_example

PAPER = "0ga8bnxh"  # the fixture's project "Fixture paper" (contract/fixtures/README.md)
TALK = "ta3jcmwy"  # the fixture's project "Fixture talk"
FIXTURE_ROOT = "xbsm4k8p"  # the fixture's root, "Fixture work", the parent of the paper and the talk
FIXTURE_ZONE = example_zone(SMALL).key  # the fixture's time zone, its human's, which its goldens show times in


def write_fixture_home(folder: Path) -> Path:
    """Write the small example CranePM ships into `folder`, a new folder; returns its data home."""
    return write_example(folder, small=True)


@cache
def run_scratch() -> Path:
    """One scratch folder for this test run, removed when the run ends."""
    folder = Path(tempfile.mkdtemp(prefix="cranepm-governance-"))
    atexit.register(shutil.rmtree, folder, True)
    return folder


@cache
def fixture_home() -> Path:
    """The fixture's data home in this run's scratch folder, the example CranePM ships, loadable. Tests
    read it and never write it; a test that writes copies it first (datahome_builder.py)."""
    return write_fixture_home(run_scratch() / "fixture")


def fixture_golden(path: Path) -> str:
    """A brief golden's text (tests/fixtures/briefs), its @GOVERNANCE@ replaced by the folder the
    fixture's pointers name in this run."""
    return path.read_text().replace(PLACEHOLDER, str(fixture_home().parent))


DEFAULT_INTENT = (("small-steps", "Small steps, each checked."),)
DEFAULT_OBJECTIVES = (("it-holds", "It holds.", ""),)  # an open task under a project left at the defaults serves it-holds


def governance_text(purpose: Iterable[tuple[str, str]], intent: Iterable[tuple[str, str]] = (),
                    objectives: Iterable[tuple[str, str, str]] = (), title: str = "a test project") -> str:
    """A GOVERNANCE.md: each statement a `- slug. text` item, an objective's check after `Check:`. A project
    states its purpose, intent and objectives, so an intent or objectives left empty
    takes DEFAULT_INTENT or DEFAULT_OBJECTIVES."""
    lines = [f"# Governance of {title}", "", "## Purpose", *(f"- {s}. {t}" for s, t in purpose)]
    intent, objectives = list(intent) or list(DEFAULT_INTENT), list(objectives) or list(DEFAULT_OBJECTIVES)
    lines += ["", "## Intent", *(f"- {s}. {t}" for s, t in intent)]
    lines += ["", "## Objectives", *(f"- {s}. {t}" + (f" Check: {c}" if c else "") for s, t, c in objectives)]
    return "\n".join(lines) + "\n"


def write_governance(folder: Path, purpose: Iterable[tuple[str, str]], intent: Iterable[tuple[str, str]] = (),
                     objectives: Iterable[tuple[str, str, str]] = ()) -> Path:
    """Write `folder`/GOVERNANCE.md holding these statements and return its path."""
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / "GOVERNANCE.md"
    path.write_text(governance_text(purpose, intent, objectives))
    return path


def scratch_governance(name: str, purpose: Iterable[tuple[str, str]], intent: Iterable[tuple[str, str]] = (),
                       objectives: Iterable[tuple[str, str, str]] = ()) -> str:
    """The pointer to a GOVERNANCE.md written in a new folder, named from `name`, in this run's scratch
    folder: each call has its own file, so two modules' projects of one id never share one."""
    return str(write_governance(Path(tempfile.mkdtemp(prefix=f"{name}-", dir=run_scratch())), purpose, intent, objectives))
