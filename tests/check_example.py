"""Run the commands manual/example.md gives, as a reader would, and compare the output the page prints (`make example`,
in the milestone tier).

    python tests/check_example.py [manual/example.md]

The commands are read from the page itself: every `sh` block, in order, each line a command, its `# ...`
comment dropped, so a change to a command on the page is a change to what runs. They run in a scratch home
(HOME, the settings, the store and git's configuration all inside it), so `~/cranepm-example` is the scratch
one and nothing of the user's is read or written. `cd` moves the folder the next commands run in.
`cranepm dashboard` runs with `--no-browser` and passes when it prints its address, and is then stopped.
Every command must exit 0.

What the page prints is compared where it says so: a `text` block after a paragraph that opens with a command
the page ran ("`cranepm brief e8k8447m` shows ...") is a selection of that command's output: each of its lines
is a line of the output, in the page's order, where a line ending in `  ...` stands for one that starts with
what comes before it, and a line `...` marks a cut, though the page may cut lines anywhere; the command
must be one the page runs, and the page must show at least one such output. A `text` block that draws a
folder (its first line `~/<folder>/`) must name only folders the commands wrote.

Exit 0 when all of it holds; otherwise it stops at the first failure, naming it. Standard library only.
"""

import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from session_machine import REPO_ROOT

PAGE = REPO_ROOT / "manual" / "example.md"
BLOCK = re.compile(r"^```(\w+)\n(.*?)^```", re.M | re.S)
SHOWS = re.compile(r"`([^`]+)`[^`\n]*$")  # the command a paragraph opens with, before the block it introduces
ANY_LINES = "..."
ANY_REST = "  ..."
DASHBOARD = ["cranepm", "dashboard"]
WAIT = 300  # seconds a command may take: the first that schedules the plan solves it


def fail(why: str) -> None:
    raise SystemExit(f"example check: {why}")


def blocks(page: str) -> list[tuple[str, str, str]]:
    """Each fenced block as (language, body, the paragraph before it)."""
    found = []
    for match in BLOCK.finditer(page):
        before = page[:match.start()].rstrip("\n").rsplit("\n\n", 1)[-1]
        found.append((match.group(1), match.group(2), before))
    return found


def commands(body: str) -> list[list[str]]:
    """The commands of an `sh` block, one a line, comments dropped."""
    return [words for line in body.splitlines() if (words := shlex.split(line, comments=True))]


def same(shown: str, line: str) -> bool:
    """A line the page shows is this printed line: whole, or its start where the page ends it in `  ...`."""
    line = line.rstrip()
    return line.startswith(shown[:-len(ANY_REST)]) if shown.endswith(ANY_REST) else line == shown.rstrip()


def unmatched(shown: list[str], printed: list[str]) -> str | None:
    """The first line the page shows that the output, read on in order, does not print; None when it prints all."""
    rest = iter(printed)
    for line in shown:
        if line != ANY_LINES and not any(same(line, out) for out in rest):
            return line
    return None


def drawn_folders(body: str, home: Path) -> list[Path]:
    """The folders a drawing of one names, each under the one it is indented beneath."""
    lines = body.splitlines()
    root = home / lines[0].strip().removeprefix("~/").rstrip("/")
    stack: list[tuple[int, Path]] = [(-1, root)]
    found = [root]
    for line in lines[1:]:
        name = line.strip().split()[0] if line.strip() else ""
        if not name.endswith("/"):
            continue
        indent = len(line) - len(line.lstrip())
        while stack[-1][0] >= indent:
            stack.pop()
        folder = stack[-1][1] / name.rstrip("/")
        stack.append((indent, folder))
        found.append(folder)
    return found


def expand(words: list[str], home: Path) -> list[str]:
    return [str(home / word[2:]) if word.startswith("~/") else str(home) if word == "~" else word for word in words]


def dashboard(words: list[str], env: dict[str, str], cwd: Path) -> str:
    """`cranepm dashboard` without the browser: it passes when it prints its address."""
    process = subprocess.Popen([*words, "--no-browser"], env=env, cwd=cwd, stdout=subprocess.PIPE,
                               stderr=subprocess.STDOUT, text=True)
    said: list[str] = []
    try:
        assert process.stdout is not None
        while not (said and said[-1].startswith("http://")):
            said.append(process.stdout.readline())
            if not said[-1]:
                fail(f"`{shlex.join(words)}` stopped before it served the views:\n{''.join(said)}")
        return "".join(said)
    finally:
        process.terminate()
        process.wait(timeout=30)


def main(argv: list[str]) -> None:
    page_path = Path(argv[0]) if argv else PAGE
    page = page_path.read_text()
    found = blocks(page)
    if not any(language == "sh" for language, _, _ in found):
        fail(f"{page_path} gives no commands")
    scratch = Path(tempfile.mkdtemp(prefix="cranepm-example-check-"))
    home = scratch / "home"
    home.mkdir()
    env = {**os.environ, "HOME": str(home), "XDG_CONFIG_HOME": str(home / ".config"),
           "XDG_DATA_HOME": str(home / ".local" / "share"), "GIT_CONFIG_NOSYSTEM": "1",
           "GIT_AUTHOR_NAME": "Example check", "GIT_AUTHOR_EMAIL": "example@example.org",
           "GIT_COMMITTER_NAME": "Example check", "GIT_COMMITTER_EMAIL": "example@example.org"}
    env.pop("GIT_CONFIG_GLOBAL", None)
    if shutil.which("cranepm", path=env.get("PATH")) is None:
        fail("no cranepm on PATH")
    cwd, outputs, ran, compared = home, {}, 0, 0
    for language, body, before in found:
        if language == "sh":
            for words in commands(body):
                words = expand(words, home)
                if words[0] == "cd":
                    cwd = Path(words[1]) if Path(words[1]).is_absolute() else cwd / words[1]
                    if not cwd.is_dir():
                        fail(f"`cd {words[1]}`: no such folder")
                    continue
                if words[:2] == DASHBOARD:
                    outputs[shlex.join(words)] = dashboard(words, env, cwd)
                else:
                    done = subprocess.run(words, env=env, cwd=cwd, capture_output=True, text=True, timeout=WAIT)
                    if done.returncode != 0:
                        fail(f"`{shlex.join(words)}` exited {done.returncode}:\n{done.stdout}{done.stderr}")
                    outputs[shlex.join(words)] = done.stdout
                ran += 1
        elif language == "text" and body.startswith("~/"):
            missing = [str(f.relative_to(home)) for f in drawn_folders(body, home) if not f.is_dir()]
            if missing:
                fail(f"the page draws folders the commands did not write: {missing}")
        elif language == "text" and (shown := SHOWS.match(before.split("\n", 1)[0])):
            command = shlex.join(expand(shlex.split(shown.group(1)), home))
            if command not in outputs:
                fail(f"the page shows the output of `{shown.group(1)}`, a command it does not run")
            compared += 1
            if (line := unmatched(body.splitlines(), outputs[command].splitlines())) is not None:
                fail(f"`{shown.group(1)}` did not print the page's line {line!r}, in its order:\n{outputs[command]}")
            print(f"example check: `{shown.group(1)}` printed what the page shows")
    if not compared:
        fail(f"{page_path} shows no command's output to compare")  # the comparison's positive control
    print(f"example check: {ran} commands of {page_path.name} ran as written, in {scratch}")


if __name__ == "__main__":
    main(sys.argv[1:])
