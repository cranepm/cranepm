"""The lockups' wordmark is the outline brand/wordmark.py makes from its face: a rerun changes no file, so
each lockup's lettering is FACE's, and a change of face is FACE and `make brand`."""

import shutil
import subprocess
import sys
from pathlib import Path

import pytest

pytest.importorskip("uharfbuzz", reason="the wordmark script needs uharfbuzz, in the dev extra (`make env`)")
pytest.importorskip("brotli", reason="fontTools reads woff2 with brotli, in the dev extra (`make env`)")

BRAND = Path(__file__).resolve().parents[1] / "brand"


def check(root: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run([sys.executable, str(BRAND / "wordmark.py"), "--check", str(root)],
                          capture_output=True, text=True)


def test_a_rerun_changes_no_lockup() -> None:
    result = check(BRAND)
    assert (result.returncode, result.stdout) == (0, "")


def test_planted_a_lockup_off_its_outline_is_caught(tmp_path: Path) -> None:
    for folder in ("svg", "fonts"):
        shutil.copytree(BRAND / folder, tmp_path / folder)
    shutil.copy(BRAND / "README.md", tmp_path / "README.md")
    assert check(tmp_path).returncode == 0  # the copy agrees before the plant
    lockup = tmp_path / "svg" / "horizontal-light.svg"
    lockup.write_text(lockup.read_text().replace('translate(280 190)', 'translate(281 190)'))
    result = check(tmp_path)
    assert (result.returncode, result.stdout) == (1, "svg/horizontal-light.svg: differs from its outline in "
                                                     "fonts/inter-latin-500-normal.woff2\n")

