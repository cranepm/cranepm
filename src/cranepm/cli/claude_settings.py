"""Claude Code's permission for cranepm's commands, which `cranepm init` offers on every machine.

Claude Code asks before each shell command an agent runs, unless a rule in its settings says otherwise.
A Claude Code plugin cannot add such rules, so init offers three, `rules()`, those the settings lack, and writes
them on the user's yes, which Enter gives:

- `Bash(cranepm *)` in `permissions.allow`, so an agent runs every cranepm command without asking;
- `Bash(cranepm init *)` in `permissions.ask`, so init, which grants these rules, still asks. Claude
  Code checks ask rules before allow rules, so the ask wins;
- `Edit(<drafts folder>/**)` in `permissions.allow`, so an agent writes the drafts it hands to cranepm by path
  into CranePM's drafts folder (cranepm/cli/drafts.py) without asking. An Edit rule covers every tool that
  edits files, Write among them; its path is from the home folder, `~/`, when the drafts folder lies there,
  else from the disk's root, `//`, as Claude Code's rules name a path.

They go in the user's Claude Code settings, `$CLAUDE_CONFIG_DIR/settings.json`, else
`~/.claude/settings.json`, the file Claude Code reads in every project. Before it writes, init copies
the file as it was beside it (`backup_file`), adds only the rules missing, and keeps every other key
and rule as it was, so a rerun changes nothing. A file that is not a JSON object, or whose
`permissions.allow` or `permissions.ask` is not a list, is left untouched and said.

The same file says whether CranePM's Claude Code plugin is on (`plugin_enabled`), so init names the
commands that install it only when it is not.
"""

import json
import os
import shutil
from pathlib import Path
from typing import Any

from cranepm import TECHNICAL_NAME
from cranepm.cli.drafts import drafts_folder
from cranepm.cli.inputs import InputError, short


def rules() -> tuple[tuple[str, str], ...]:
    """The rules init offers, each with the list it goes in."""
    return (("allow", f"Bash({TECHNICAL_NAME} *)"), ("ask", f"Bash({TECHNICAL_NAME} init *)"),
            ("allow", f"Edit({rule_path(drafts_folder())}/**)"))


def rule_path(folder: Path) -> str:
    """`folder` as a Claude Code rule names it: from the home folder, `~/...`, when it lies there, else `//...`."""
    folder = folder.expanduser().resolve()
    home = Path.home().resolve()
    return f"~/{folder.relative_to(home).as_posix()}" if folder.is_relative_to(home) else f"/{folder.as_posix()}"

BACKUP_SUFFIX = f".before-{TECHNICAL_NAME}"  # the settings file as it was before init's rules
PLUGIN = f"{TECHNICAL_NAME}@{TECHNICAL_NAME}"  # the plugin, as its marketplace names it
# The organization's plugin catalogue, its own public repository, which names itself TECHNICAL_NAME.
MARKETPLACE_REPOSITORY = f"{TECHNICAL_NAME}/marketplace"
PLUGIN_INSTALL = (f"claude plugin marketplace add {MARKETPLACE_REPOSITORY}", f"claude plugin install {PLUGIN}")


def settings_file() -> Path:
    """The user's Claude Code settings, which apply in every project."""
    base = os.environ.get("CLAUDE_CONFIG_DIR")
    return (Path(base).expanduser() if base else Path.home() / ".claude") / "settings.json"


def backup_file(path: Path) -> Path:
    return path.with_name(path.name + BACKUP_SUFFIX)


def _read(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text())
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as error:
        raise InputError(f"{short(path)} cannot be read as JSON ({error}); it is left as it was") from error
    if not isinstance(data, dict):
        raise InputError(f"{short(path)} does not hold one JSON object; it is left as it was")
    permissions = data.get("permissions", {})
    if not isinstance(permissions, dict) or not all(isinstance(permissions.get(kind, []), list) for kind, _ in rules()):
        raise InputError(f"{short(path)}: permissions.allow or permissions.ask is not a list of rules; it is left as it was")
    return data


def missing(path: Path) -> list[tuple[str, str]]:
    """The rules of `rules()` that `path` does not yet hold, each with the list it goes in."""
    permissions = _read(path).get("permissions", {})
    return [(kind, rule) for kind, rule in rules() if rule not in permissions.get(kind, [])]


def add(path: Path, new: list[tuple[str, str]]) -> Path | None:
    """Add the rules `new` to `path`, keeping everything else in the file; return the copy of the file as it
    was, None when there was no file."""
    data = _read(path)
    backup = None
    if path.exists():
        backup = backup_file(path)
        shutil.copy2(path, backup)
    permissions = data.setdefault("permissions", {})
    for kind, rule in new:
        rules = permissions.setdefault(kind, [])
        if rule not in rules:
            rules.append(rule)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n")
    return backup


def plugin_enabled(path: Path) -> bool:
    """Whether `path` turns CranePM's plugin on, from any marketplace; a file that cannot be read says no."""
    try:
        enabled = _read(path).get("enabledPlugins", {})
    except InputError:
        return False
    return isinstance(enabled, dict) and any(name.split("@")[0] == TECHNICAL_NAME and on is True
                                             for name, on in enabled.items())
