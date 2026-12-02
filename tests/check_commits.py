"""The commit form CranePM's repository checks on every pull request (`make commits`, run by
.github/workflows/checks.yml): each commit holds CranePM's commit convention in form, and is signed off.

    python tests/check_commits.py <range>        e.g. main..HEAD

The convention's rules are cranepm's own (cranepm/cli/commits.py `check_message`): the subject is
`<type>(<id>): <summary>`, or `<type>(<id>)!: <summary>` for a breaking change, its type one of
COMMIT_TYPES and its summary not empty, with at most one Task-Status trailer of a known value. The id is checked for its form alone, a node id's
(cranepm/cli/inputs.py `NODE_ID`): a contributor's id names a task of their own plan, which this
repository cannot read. Each commit also carries the Developer Certificate of Origin's sign-off by its
author, a line `Signed-off-by: <author name> <author email>`, which `git commit -s` writes. Merge
commits are left out; the subjects git writes itself (revert, fixup) still need the sign-off.
"""

import re
import subprocess
import sys

from cranepm.cli.commits import GIT_WRITTEN_PREFIXES, SUBJECT, check_message, message_lines
from cranepm.cli.inputs import CODE_ALPHABET, ID_LENGTH, NODE_ID

SIGN_OFF = re.compile(r"^Signed-off-by: (?P<name>.+?) <(?P<email>[^<>]+)>$")


class AnyId:
    """Every id counts as known: the id is checked for its form, against NODE_ID, not against a plan."""

    def __contains__(self, ident: object) -> bool:
        return True


def problems(message: str, author: str, email: str) -> list[str]:
    """Every reason one commit's message breaks the form this repository checks; empty when it holds."""
    reasons = check_message(message, AnyId())
    lines = [line for line in message_lines(message) if line.strip()]
    subject = lines[0] if lines else ""
    match = SUBJECT.match(subject)
    if match is not None and not subject.startswith(GIT_WRITTEN_PREFIXES):
        if not NODE_ID.match(match["id"]):
            reasons.append(f"the id {match['id']!r} is not of a task id's form, {ID_LENGTH} characters of "
                           f"{CODE_ALPHABET} (e.g. k7qdm3vx): a task of your own plan, or any id of that form")
    signers = [(m["name"], m["email"]) for m in (SIGN_OFF.match(line) for line in lines[1:]) if m is not None]
    if (author, email) not in signers:
        reasons.append(f"no `Signed-off-by: {author} <{email}>` line, the sign-off of its author; "
                       "sign the commit off with `git commit -s` (CONTRIBUTING.md, Sign-off)")
    return reasons


def git(*args: str) -> str:
    return subprocess.run(["git", *args], capture_output=True, text=True, check=True).stdout


def main(argv: list[str]) -> int:
    if len(argv) != 1:
        print(__doc__.split("\n\n")[1], file=sys.stderr)
        return 2
    commits = git("rev-list", "--no-merges", "--reverse", argv[0]).split()
    failed = 0
    for commit in commits:
        message = git("log", "-1", "--format=%B", commit)
        author, email = git("log", "-1", "--format=%an%x00%ae", commit).strip().split("\0")
        reasons = problems(message, author, email)
        if reasons:
            failed += 1
            subject = message.splitlines()[0] if message.strip() else ""
            print(f"{commit[:10]} {subject}", file=sys.stderr)
            for reason in reasons:
                print(f"  {reason}", file=sys.stderr)
    print(f"commit form: {len(commits)} commit(s) in {argv[0]} checked, {failed} refused")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
