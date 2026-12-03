"""The import contracts (the layers, an engine and domain that read no files, network or clock, and no
pickle anywhere in CranePM) and strict typing.

Each runs on the repository and on a temporary copy carrying a planted error.
"""

import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
BIN = Path(sys.executable).parent


def copy_project(tmp_path: Path) -> Path:
    dest = tmp_path / "project"
    shutil.copytree(ROOT / "src", dest / "src")
    shutil.copy(ROOT / "pyproject.toml", dest / "pyproject.toml")
    return dest


def run(tool: str, cwd: Path, *args: str) -> subprocess.CompletedProcess[str]:
    env = {**os.environ, "PYTHONPATH": str(cwd / "src")}
    return subprocess.run([str(BIN / tool), *args], cwd=cwd, env=env, capture_output=True, text=True)


def test_import_contracts_kept() -> None:
    result = run("lint-imports", ROOT)
    assert result.returncode == 0, result.stdout


@pytest.mark.parametrize(
    ("layer", "plant", "broken"),
    [
        ("engine", "from cranepm import store\n", "Layers"),
        ("engine", "import zoneinfo\n", "Engine and domain read no files"),
        ("engine", "import pathlib\n", "Engine and domain read no files"),
        ("store", "from cranepm import export\n", "Layers"),
        ("export", "from cranepm import cli\n", "Layers"),
        ("engine", "from cranepm import cli\n", "Layers"),
        ("cli", "import pickle\n\ndef read(file):\n    return pickle.load(file)\n", "CranePM reads no pickle"),
        ("store", "from shelve import open as opened\n", "CranePM reads no pickle"),
    ],
    ids=["engine-imports-store", "engine-imports-zoneinfo", "engine-imports-pathlib",
         "store-imports-export", "export-imports-cli", "engine-imports-cli", "cli-loads-a-pickle",
         "store-opens-a-shelf"],
)
def test_import_contracts_catch_a_plant(tmp_path: Path, layer: str, plant: str, broken: str) -> None:
    project = copy_project(tmp_path)
    (project / "src" / "cranepm" / layer / "plant.py").write_text(plant)
    result = run("lint-imports", project)
    assert result.returncode != 0, result.stdout
    output = " ".join(result.stdout.split())
    assert f"{broken}" in output and "BROKEN" in output.split(broken, 1)[1].split("KEPT")[0], output


def test_cli_may_import_export(tmp_path: Path) -> None:
    """The CLI is the outermost layer and may import the export layer."""
    project = copy_project(tmp_path)
    (project / "src" / "cranepm" / "cli" / "plant.py").write_text("from cranepm import export\n")
    result = run("lint-imports", project)
    assert result.returncode == 0, result.stdout


def test_strict_typing_on_domain_and_engine() -> None:
    result = run("mypy", ROOT)
    assert result.returncode == 0, result.stdout


def test_strict_typing_catches_an_untyped_function(tmp_path: Path) -> None:
    project = copy_project(tmp_path)
    (project / "src" / "cranepm" / "engine" / "plant.py").write_text("def f(x):\n    return x\n")
    result = run("mypy", project)
    assert result.returncode != 0
    assert "plant.py" in result.stdout
