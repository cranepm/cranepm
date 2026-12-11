"""make manual fails on any docutils message, in a page's text and in the help text the commands page renders, and
builds the commands page as it stands silent, on any builder's machine. sphinx-argparse parses each subcommand's help
as a document of its own, whose messages manual/conf.py routes through Sphinx's logging (`HELP_SOURCE`), so -W fails
on them as on a page's. Each build runs sphinx-build with make manual's own options, read from the Makefile, on a
scratch copy of the commands page under the manual's configuration. Seen failing with the rerouting removed from
manual/conf.py, on the planted help text, with -W dropped from the Makefile's recipe, on both plants, and with the
drafts folder's rule no longer put in the help's place by manual/conf.py, on a home whose folder ends in "_".
"""

import os
import re
import runpy
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from cranepm.cli.drafts import FOLDER_RULE
from session_machine import REPO_ROOT, SOURCE
from repository_files import MAKEFILE

MANUAL = REPO_ROOT / "manual"
OPTIONS = re.search(r"sphinx-build (?P<options>.+?) manual manual/_build/html$", MAKEFILE.read_text(), re.M)
HELP_SOURCE = runpy.run_path(str(MANUAL / "conf.py"))["HELP_SOURCE"]
INVALID = "A paragraph's line,\nand its last line:\n  indented with no blank line before it.\n"
PLANTED_MODULE = "planted_help"


def build(source: Path, out: Path, home: Path | None = None) -> subprocess.CompletedProcess[str]:
    """sphinx-build of `source` with make manual's options and configuration, the scratch modules importable, on a
    machine whose home and cache folders are under `home`, when given."""
    assert OPTIONS is not None, "the Makefile's manual recipe runs no sphinx-build"
    env = {**os.environ, "PYTHONPATH": os.pathsep.join([str(source), SOURCE])}
    if home is not None:
        env |= {"HOME": str(home), "XDG_CACHE_HOME": str(home / ".cache")}
    return subprocess.run([sys.executable, "-m", "sphinx", *OPTIONS["options"].split(), "-c", str(MANUAL), str(source),
                           str(out)], env=env, capture_output=True, text=True)


@pytest.fixture
def page(tmp_path: Path) -> Path:
    """The commands page, copied as the root page of a scratch manual."""
    source = tmp_path / "source"
    source.mkdir()
    shutil.copy2(MANUAL / "commands.md", source / "index.md")
    return source


def test_the_commands_page_as_it_stands_builds_silent(page: Path, tmp_path: Path) -> None:
    built = build(page, tmp_path / "out")
    assert (built.returncode, built.stderr) == (0, ""), built.stderr


def test_the_commands_page_names_the_drafts_folder_by_its_rule_whatever_the_builders_home(page: Path,
                                                                                          tmp_path: Path) -> None:
    """A home whose folder's name ends in "_", as one tempfile.mkdtemp name in 37 does, which reStructuredText reads
    as a reference wherever the builder's path reaches the help it parses."""
    home = tmp_path / "home_"
    built = build(page, tmp_path / "out", home)
    assert (built.returncode, built.stderr) == (0, ""), built.stderr
    html = (tmp_path / "out" / "index.html").read_text()
    assert FOLDER_RULE in html and str(home) not in html


def test_plant_a_docutils_error_in_a_page_fails_the_build(page: Path, tmp_path: Path) -> None:
    with (page / "index.md").open("a") as text:
        text.write(f"\n```{{eval-rst}}\n{INVALID}```\n")
    built = build(page, tmp_path / "out")
    assert built.returncode != 0
    assert "index.md:" in built.stderr and "Unexpected indentation." in built.stderr, built.stderr


def test_plant_a_docutils_error_in_a_subcommands_epilog_fails_the_build(page: Path, tmp_path: Path) -> None:
    (page / f"{PLANTED_MODULE}.py").write_text(
        "import argparse\n\n\n"
        "def build_parser():\n"
        "    parser = argparse.ArgumentParser(prog='planted')\n"
        "    commands = parser.add_subparsers(dest='command')\n"
        f"    commands.add_parser('sub', help='A subcommand.', epilog={INVALID!r})\n"
        "    return parser\n")
    with (page / "index.md").open("a") as text:
        text.write(f"\n```{{eval-rst}}\n.. argparse::\n   :module: {PLANTED_MODULE}\n   :func: build_parser\n"
                   "   :prog: planted\n```\n")
    built = build(page, tmp_path / "out")
    assert built.returncode != 0
    assert f"{HELP_SOURCE}:3: ERROR: Unexpected indentation." in built.stderr, built.stderr
