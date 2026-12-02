"""CranePM's drafts folder, where an agent writes what it hands to cranepm: the answers of a governance draft and
the note a commit carries.

Each reaches cranepm by its path (`--answers <path>`, `--note-file <path>`), so nothing the person settled passes
through the shell, whose quoting would decide whether the command reads as one plain `cranepm` command. The folder
is `$XDG_CACHE_HOME/cranepm/drafts`, else `~/.cache/cranepm/drafts`: a cache outside every repository, so a draft
never enters a commit, and there on every machine before any data home is, since the root's governance is
drafted before init makes one. `cranepm init` offers Claude Code a rule letting agents write there without asking
(cranepm/cli/claude_settings.py). `cranepm governance --help` prints the folder as this machine resolves it, whole on a
line of its own (`said`), so an agent takes the path from cranepm, the help it reads for the answers' form, and never
resolves the environment itself. A draft in the folder is removed once the command that took it has written what
it holds (`done_with`); a file elsewhere is the user's own, and stays.
"""

import os
import shutil
import textwrap
from pathlib import Path

from cranepm import TECHNICAL_NAME
from cranepm.cli.inputs import InputError, short


def drafts_folder() -> Path:
    """`$XDG_CACHE_HOME/cranepm/drafts`, else `~/.cache/cranepm/drafts`."""
    base = os.environ.get("XDG_CACHE_HOME") or str(Path.home() / ".cache")
    return Path(base) / TECHNICAL_NAME / "drafts"


def said(form: str) -> str:
    """`form` filled to the terminal's width, as argparse fills help, then the drafts folder, resolved as
    Claude Code's rule names it, whole on a line of its own: filled text breaks at a hyphen, which a path holds."""
    width = shutil.get_terminal_size().columns - 2
    where = "CranePM's drafts folder, where an agent writes the answers and a commit's note, each a file it names by path:"
    return "\n\n".join(textwrap.fill(text, width, break_on_hyphens=False) for text in (form, where)) \
        + f"\n  {drafts_folder().expanduser().resolve()}"


def read_note(path: Path) -> str:
    """The note the file at `path` holds."""
    try:
        return path.expanduser().read_text()
    except (OSError, UnicodeDecodeError) as error:
        raise InputError(f"--note-file {short(path)}: cannot be read: {error}") from error


def done_with(path: object) -> None:
    """Remove the draft at `path`, once written, when it lies in the drafts folder."""
    if isinstance(path, Path) and path.expanduser().resolve().is_relative_to(drafts_folder().expanduser().resolve()):
        path.expanduser().unlink(missing_ok=True)
