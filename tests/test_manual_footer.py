"""The manual's footer names CranePM's copyright holder and year, as the LICENSE's copyright line gives them,
their one home: manual/conf.py's `copyright` is that line's holder and year, never empty. Seen failing on a
planted empty copyright and on a LICENSE whose line names another year.
"""

import re
import runpy
import shutil
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
CONF = "manual/conf.py"
LICENSE = "LICENSE"
LICENSE_LINE = re.compile(r"^Copyright \(c\) (.+)$", re.M)
CONF_READS = [CONF, LICENSE, "brand/README.md", "frontend/src/styles/variables.css"]  # what conf.py reads at load


def copyright_problems(root: Path) -> list[str]:
    """How the copyright manual/conf.py under `root` sets differs from the LICENSE's holder and year."""
    licensed = LICENSE_LINE.search((root / LICENSE).read_text())
    if licensed is None:
        return [f"{LICENSE} has no copyright line"]
    footer = runpy.run_path(str(root / CONF)).get("copyright")
    if not footer:
        return [f"{CONF} sets no copyright"]
    if footer != licensed.group(1):
        return [f"{CONF} sets copyright {footer!r}, {LICENSE} {licensed.group(1)!r}"]
    return []


def test_the_manuals_footer_names_the_licenses_holder_and_year() -> None:
    assert copyright_problems(ROOT) == []


@pytest.fixture
def copy(tmp_path: Path) -> Path:
    """The files manual/conf.py reads, copied, which agree before any plant."""
    for name in CONF_READS:
        (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / name, tmp_path / name)
    assert copyright_problems(tmp_path) == []
    return tmp_path


def test_plant_an_empty_copyright_is_found(copy: Path) -> None:
    conf = copy / CONF
    conf.write_text(conf.read_text() + '\ncopyright = ""\n')
    assert copyright_problems(copy) == [f"{CONF} sets no copyright"]


def test_plant_a_copyright_written_in_the_manual_apart_from_the_license_is_found(copy: Path) -> None:
    licensed = LICENSE_LINE.search((copy / LICENSE).read_text())
    assert licensed is not None
    conf = copy / CONF
    conf.write_text(conf.read_text() + f'\ncopyright = "{licensed.group(1)}"\n')
    license_text = (copy / LICENSE).read_text()
    (copy / LICENSE).write_text(license_text.replace(licensed.group(0), licensed.group(0).replace("(c) ", "(c) 1999-")))
    assert copyright_problems(copy) == [f"{CONF} sets copyright {licensed.group(1)!r}, {LICENSE} "
                                        f"{'1999-' + licensed.group(1)!r}"]
