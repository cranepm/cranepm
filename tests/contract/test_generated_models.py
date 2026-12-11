"""The readers' and the export's models derive from their schemas.

`make models` is the one home of the generator's commands: the export's models from
contract/dashboard-data.schema.json, the readers' node models from contract/nodes.schema.json.
Regenerating into temporary files must give each committed file byte for byte; a hand-edited
copy must not.
"""

import difflib
import subprocess
from pathlib import Path

import pytest
from session_machine import REPO_ROOT
from repository_files import PACKAGE_FOLDER

COMMITTED = {"MODELS_OUT": PACKAGE_FOLDER / "export" / "contract_models.py",
             "NODE_MODELS_OUT": PACKAGE_FOLDER / "cli" / "node_models.py"}


def regenerate(folder: Path) -> dict[str, str]:
    outs = {name: folder / f"{name}.py" for name in COMMITTED}
    subprocess.run(["make", "-s", "models", *(f"{name}={out}" for name, out in outs.items()), "RUN="], cwd=REPO_ROOT,
                   check=True, capture_output=True, text=True)
    return {name: out.read_text() for name, out in outs.items()}


def differences(expected: str, actual: str) -> list[str]:
    return list(difflib.unified_diff(expected.splitlines(), actual.splitlines(), lineterm=""))


@pytest.fixture(scope="module")
def regenerated(tmp_path_factory: pytest.TempPathFactory) -> dict[str, str]:
    return regenerate(tmp_path_factory.mktemp("models"))


@pytest.mark.parametrize("name", list(COMMITTED))
def test_regenerated_models_equal_the_committed_file(name: str, regenerated: dict[str, str]) -> None:
    assert differences(regenerated[name], COMMITTED[name].read_text()) == []


@pytest.mark.parametrize("name", list(COMMITTED))
def test_plant_a_hand_edit_to_the_models_is_caught(name: str, regenerated: dict[str, str]) -> None:
    edited = COMMITTED[name].read_text().replace("extra='forbid'", "extra='allow'", 1)
    assert edited != COMMITTED[name].read_text()
    assert differences(regenerated[name], edited) != []
