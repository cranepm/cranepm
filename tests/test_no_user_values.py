"""No user-specific value in the code.

The two roles are `human` and `agents`; the human's display name and availability are inputs the user
configures. A quoted literal of the running user's display name, lowercased as a resource id would be,
in the Python package or the frontend source is flagged. The name comes from the human resource in the
user.toml of the data home the user's settings name, read once when this module is imported; with no
such name found, there is nothing to look for and the scan reports itself skipped, naming why. The planted
error below shows the scan finds such a literal.
"""

import re
import tomllib
from pathlib import Path

import pytest

from session_machine import users_own
from test_no_user_data import data_home

ROOT = Path(__file__).resolve().parents[1]
SCANNED = (ROOT / "src", ROOT / "frontend" / "src")
SUFFIXES = {".py", ".ts", ".tsx"}


def users_name(home: Path | None, no_home: str) -> tuple[str | None, str]:
    """The display name of the human resource in the data home `home`, else None and why there is none
    (`no_home` when there is no data home)."""
    if home is None:
        return None, no_home
    user = home / "user.toml"
    if not user.is_file():
        return None, f"the data home {home} has no user.toml"
    human = next((r for r in tomllib.loads(user.read_text()).get("resources", []) if r.get("id") == "human"), None)
    if human is None or not human.get("name"):
        return None, f"{user} names no human resource with a display name"
    return human["name"], ""


with users_own():  # the user's own settings, which the session's machine sets aside (tests/session_machine.py)
    NAME, NO_NAME = users_name(*data_home())


def personal_ids(roots: tuple[Path, ...], name: str | None = NAME) -> list[str]:
    if not name:
        return []
    literal = re.compile(rf"""["']{re.escape(name.lower())}["']""")
    found = []
    for root in roots:
        for path in sorted(root.rglob("*")):
            if path.suffix in SUFFIXES and path.is_file():
                for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
                    if literal.search(line):
                        found.append(f"{path.relative_to(root.parent)}:{number}")
    return found


def test_no_personal_resource_id_in_code() -> None:
    if NAME is None:
        pytest.skip(f"no name of the user's to look for: {NO_NAME}")
    assert personal_ids(SCANNED) == []


def test_plant_a_personal_resource_id_is_flagged(tmp_path: Path) -> None:
    (tmp_path / "pkg").mkdir()
    (tmp_path / "pkg" / "engine.py").write_text('ATTENDED_WITH = "ada"\n', encoding="utf-8")
    assert personal_ids((tmp_path / "pkg",), "Ada") == ["pkg/engine.py:1"]
    assert personal_ids((tmp_path / "pkg",), None) == []


def test_plant_each_missing_name_is_named_as_the_reason_to_skip(tmp_path: Path) -> None:
    assert users_name(None, "no data home") == (None, "no data home")
    assert users_name(tmp_path, "") == (None, f"the data home {tmp_path} has no user.toml")
    (tmp_path / "user.toml").write_text('[[resources]]\nid = "agents"\n')
    assert users_name(tmp_path, "") == (None, f"{tmp_path / 'user.toml'} names no human resource with a display name")
    (tmp_path / "user.toml").write_text('[[resources]]\nid = "human"\nname = "Ada"\n')
    assert users_name(tmp_path, "") == ("Ada", "")


def test_plant_with_no_name_the_scan_reports_itself_skipped(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setitem(globals(), "NAME", None)
    monkeypatch.setitem(globals(), "NO_NAME", "no data home is set in x")
    with pytest.raises(pytest.skip.Exception, match="no data home is set in x"):
        test_no_personal_resource_id_in_code()
