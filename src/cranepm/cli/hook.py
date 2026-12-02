"""The data home's commit hook: nodes.jsonl is checked at every commit.

`cranepm install-hook` writes the data home's pre-commit hook, the way `cranepm onboard` writes a
repository's commit-msg hook (cranepm/cli/onboard.py): in the repository's hooks directory, never
tracked, and never over a hook it did not write, and rewritten when its text is not the current one.
Every hook CranePM writes runs it as HOOK_COMMAND, by the absolute path of the interpreter running
it and `-m` with its package, so it runs this CranePM whatever PATH holds, even none; `-P` keeps the
repository the hook runs in off the import path, so a folder there named as the package does not
shadow it. The hook runs `cranepm check-nodes`, so the rules stay in CranePM: the nodes.jsonl about to be
committed (the staged one) must hold the node schema and the tree, with no file read beyond it,
and be in its canonical form. It reads no GOVERNANCE.md, so a data home whose projects still
await theirs commits; `cranepm load` reports those.
"""

import shlex
import subprocess
import sys
from pathlib import Path

from cranepm import TECHNICAL_NAME
from cranepm.cli.inputs import InputError, short
from cranepm.cli.nodes import NODES_FILE, canonical_text, check_tree_of, parse

HOOK_COMMAND = f"{shlex.quote(sys.executable)} -P -m {__name__.partition('.')[0]}"
HOOK_MARKER = f"# installed by {TECHNICAL_NAME} install-hook"
# The markers of the hooks install-hook wrote under an earlier name: a hook carrying one is its own, rewritten.
EARLIER_HOOK_MARKERS = ("# installed by cpm install-hook",)
HOOK = f"""#!/bin/sh
{HOOK_MARKER}: checks the staged nodes.jsonl against the node schema, the tree and its canonical form.
exec {HOOK_COMMAND} check-nodes --data-home "$(git rev-parse --show-toplevel)"
"""


def _git(home: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(["git", "-C", str(home), *args], capture_output=True, text=True)


def install_hook(home: Path) -> str:
    """Write the data home's pre-commit hook; what was done, as one line."""
    found = _git(home, "rev-parse", "--git-path", "hooks")
    if found.returncode != 0:
        raise InputError(f"{short(home)} is not a git repository; the hook guards its commits")
    hooks = Path(found.stdout.strip())
    hook = (hooks if hooks.is_absolute() else home / hooks) / "pre-commit"
    if hook.exists():
        current = hook.read_text()
        if not any(marker in current for marker in (HOOK_MARKER, *EARLIER_HOOK_MARKERS)):
            raise InputError(f"{short(hook)} exists and was not written by cranepm install-hook; move it aside first")
        if current == HOOK:
            return f"the pre-commit hook {short(hook)} is already installed"
    hook.parent.mkdir(parents=True, exist_ok=True)
    hook.write_text(HOOK)
    hook.chmod(0o755)
    return f"wrote the pre-commit hook {short(hook)}"


def staged_problems(home: Path) -> list[str]:
    """Why the staged nodes.jsonl may not be committed, one reason a line; empty when it may.

    Refused when the data home is not a git repository: there is no staged file to check, and a
    check that read nothing must say so rather than pass."""
    if _git(home, "rev-parse", "--git-dir").returncode != 0:
        raise InputError(f"{short(home)} is not a git repository, so nothing is staged to check; "
                         "check-nodes checks the nodes.jsonl a commit would take")
    staged = _git(home, "show", f":{NODES_FILE}")
    if staged.returncode != 0:
        return []  # nodes.jsonl is not in the commit
    where = f"{NODES_FILE} (staged)"
    try:
        records = parse(staged.stdout, where)
        check_tree_of(records, where)
    except InputError as error:
        return str(error).splitlines()
    if canonical_text(records) != staged.stdout:
        return [f"{where} is not in its canonical form; run `cranepm fmt` and stage the file again"]
    return []
