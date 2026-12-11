"""The files and folders of this repository that two or more test modules read, each by its path, and the parsed
text of those two or more read whole.

A path from the repository's root that a second test module writes out gets its home here, unless a home closer to
its subject holds it: session_machine.py holds the root and its source folder, datahome_builder.py the contract
fixture. The parsed texts are read and never changed: a test that changes one changes a deep copy.
"""

import json
import tomllib
from pathlib import Path

from session_machine import REPO_ROOT, SOURCE

PACKAGE_FOLDER = Path(SOURCE) / "cranepm"  # the package's source
PLUGIN = REPO_ROOT / "method"  # this tree's Claude Code plugin
PLUGIN_HOOKS_FILE = PLUGIN / "hooks" / "hooks.json"  # the plugin's hook settings
PLUGIN_HOOKS = json.loads(PLUGIN_HOOKS_FILE.read_text())
SHELL_PREFIX = PLUGIN / "hooks" / "shell-prefix.sh"  # the plugin's shell prefix, the program Claude Code runs a command by
MAKEFILE = REPO_ROOT / "Makefile"
PYPROJECT_FILE = REPO_ROOT / "pyproject.toml"  # the package's metadata and the tools' settings
PYPROJECT = tomllib.loads(PYPROJECT_FILE.read_text())
README_FILE = REPO_ROOT / "README.md"  # the README, the package's description among its readers
BENCHMARKS = REPO_ROOT / "benchmarks"  # the benchmarks' scripts, which their tests import
BRIEF_GOLDENS = REPO_ROOT / "tests" / "fixtures" / "briefs"  # the briefs the fixture's data home gives, as committed
RELEASE_WORKFLOW = REPO_ROOT / ".github" / "workflows" / "release.yml"  # the public repository's release
DASHBOARD_SCHEMA_FILE = REPO_ROOT / "contract" / "dashboard-data.schema.json"  # the data file's schema
DASHBOARD_SCHEMA = json.loads(DASHBOARD_SCHEMA_FILE.read_text())
NODE_SCHEMA_FILE = REPO_ROOT / "contract" / "nodes.schema.json"  # the schema of nodes.jsonl's records
NODE_SCHEMA = json.loads(NODE_SCHEMA_FILE.read_text())
