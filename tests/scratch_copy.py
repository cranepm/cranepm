"""A scratch copy of this repository's files, for a test that plants a fault in what a check reads, and the plant.

- `repository_copy`: each file or folder named, by its path from the root, copied into a scratch folder at the same
  path, so a check run on the folder reads the copy as it reads the repository.
- `plant`: text replaced in a copied file; a plant whose text the file does not hold fails the test, so no plant
  plants nothing.
"""

import shutil
from collections.abc import Iterable
from pathlib import Path

from session_machine import REPO_ROOT


def repository_copy(folder: Path, names: Iterable[str | Path], root: Path = REPO_ROOT) -> Path:
    """`folder`, holding a copy of each file or folder of `root`, this repository by default, that `names` names by
    its path from `root`, at the same path; returns `folder`."""
    for name in names:
        source, target = root / name, folder / name
        target.parent.mkdir(parents=True, exist_ok=True)
        if source.is_dir():
            shutil.copytree(source, target)
        else:
            shutil.copy2(source, target)
    return folder


def plant(path: Path, old: str, new: str, count: int = -1) -> None:
    """Replace `old` in the file at `path` with `new`, at its first `count` places, every one by default."""
    text = path.read_text()
    assert old in text, f"{path} holds no {old!r} to plant over"
    path.write_text(text.replace(old, new, count))
