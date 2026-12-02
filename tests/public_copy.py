"""The public copy of a repository: which of its tracked files are public, and as what text.
`public_files` is the one answer, read by every scan of what is public, such as tests/test_no_user_data.py
and tests/test_brand.py.

A repository without a Copybara config at its root (CONFIG) keeps nothing private: every tracked file is
public, read where it is. A repository with one keeps the paths that config names private: its public
copy is what the config's `copy` workflow writes, from a folder of the tracked files, into a scratch
folder, its version line stamped, so the list of private paths has one home, the config, and the scans
read what would be published. Only that case runs Copybara (`copybara`).
"""

import atexit
import importlib.util
import os
import shutil
import subprocess
import tempfile
from functools import cache
from pathlib import Path
from types import ModuleType

ROOT = Path(__file__).resolve().parents[1]
CONFIG = "copy.bara.sky"
WORKFLOW = "copy"
UNRELEASED = "0000.00.00.0"  # the version a scanned copy is stamped with: no release's form or value


GIT_PLACES = ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE")  # set by the fast tier for its own snapshot


def git_env(root: Path) -> dict[str, str]:
    """git's environment for the repository at `root`: the caller's for this repository, whose fast tier
    names its snapshot's index this way, and none of GIT_PLACES for any other."""
    if root.resolve() == ROOT:
        return dict(os.environ)
    return {key: value for key, value in os.environ.items() if key not in GIT_PLACES}


def tracked(root: Path) -> list[str]:
    """The files of the index that the working tree holds, by their path from `root`."""
    listed = subprocess.run(["git", "-C", str(root), "ls-files", "-z"], capture_output=True, text=True, check=True,
                            env=git_env(root))
    return [name for name in listed.stdout.split("\0") if name and (root / name).is_file()]


def copybara() -> ModuleType:
    """The Copybara runner that a repository with a CONFIG keeps in a folder beside this one; loaded only
    where a CONFIG is present."""
    spec = importlib.util.spec_from_file_location("copybara_runner", ROOT / "release" / "copybara.py")
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@cache
def public_files(root: Path = ROOT) -> dict[str, Path]:
    """Each public file of the repository at `root`, by its path from the root, to where its public text
    is read: the copy Copybara writes, where `root` holds a CONFIG, else the tracked file itself."""
    names = tracked(root)
    if not (root / CONFIG).is_file():
        return {name: root / name for name in names}
    scratch = Path(tempfile.mkdtemp(prefix="public-copy-"))
    atexit.register(shutil.rmtree, scratch, True)
    origin, copy = scratch / "tracked", scratch / "copy"
    for name in names:
        (origin / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(root / name, origin / name)
    copy.mkdir()
    ran = copybara().run("migrate", str(root / CONFIG), WORKFLOW, str(origin), "--folder-dir", str(copy),
                         "--labels", f"version:{UNRELEASED}", "--output-root", str(scratch / "output"),
                         home=scratch / "home")
    if ran.returncode != 0:
        raise RuntimeError(f"Copybara's {WORKFLOW} workflow failed on {root}:\n{(ran.stdout + ran.stderr)[-3000:]}")
    return {path.relative_to(copy).as_posix(): path for path in sorted(copy.rglob("*")) if path.is_file()}
