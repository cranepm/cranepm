"""Run a command while holding the machine's lock for `make full`, so every caller on the machine, a worker,
a merge or a person, runs the full tier one at a time and none starves the others of the processor.

    python tests/machine_lock.py --wait SECONDS --limit SECONDS [--lock PATH] -- COMMAND...

The lock is an operating system lock (flock) on a file on the local disk, by default `make-full.lock` in
`$XDG_STATE_HOME/cranepm` or `~/.local/state/cranepm`. The system lets go of it the moment its process ends,
however it ends, and no child keeps it: the file is open only here, and the command starts with no open file
of this process (close_fds), so a stop or a crash releases the lock at once.

While the lock is held, its file names the holder: its worktree, process and start time; a waiter reads it
only after its try to take the lock fails, and prints it. A waiter gives up after --wait seconds, naming the
holder (exit GAVE_UP). The holder stops the command, and every process of its session, past --limit seconds
(exit STOPPED). A call made inside a held lock, such as a `make full` that a `make full` runs, finds the lock's
path in HELD_KEY and runs its command at once.
"""

import argparse
import fcntl
import os
import signal
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

HELD_KEY = "CRANEPM_FULL_LOCK"  # the path of the lock the calling process holds, set for the command it runs
LOCK_NAME = "make-full.lock"
POLL = 0.5  # seconds between a waiter's tries
GRACE = 10  # seconds a stopped command has to end after SIGTERM, before SIGKILL
GAVE_UP = 75  # EX_TEMPFAIL: the lock stayed held past --wait
STOPPED = 124  # timeout(1)'s: the command ran past --limit
NAME = "make full"


def default_lock() -> Path:
    """`$XDG_STATE_HOME/cranepm/make-full.lock`, or `~/.local/state/cranepm/make-full.lock`: on the local disk,
    outside every repository and worktree."""
    base = os.environ.get("XDG_STATE_HOME") or str(Path.home() / ".local" / "state")
    return Path(base) / "cranepm" / LOCK_NAME


def holder(fd: int) -> str:
    """The holder the lock's file names, empty while it is free or between a holder's taking it and naming itself."""
    os.lseek(fd, 0, os.SEEK_SET)
    return os.read(fd, 4096).decode(errors="replace").strip()


def take(fd: int, lock: Path, wait: float) -> bool:
    """Take the lock, waiting up to `wait` seconds and printing each holder it waits on; False if it gave up."""
    deadline = time.monotonic() + wait
    shown = ""
    while True:
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            return True
        except BlockingIOError:
            pass
        named = holder(fd)
        if named and named != shown:
            shown = named
            print(f"{NAME} waits, up to {wait:g} s: the lock at {lock} is held by {shown}", file=sys.stderr, flush=True)
        left = deadline - time.monotonic()
        if left <= 0:
            print(f"{NAME} gave up after {wait:g} s: the lock at {lock} is held by {shown or 'a holder not yet named'}",
                  file=sys.stderr, flush=True)
            return False
        time.sleep(min(POLL, left))


def run(command: list[str], lock: Path, limit: float) -> int:
    """Run `command` in a session of its own, passing on a stop it is sent and stopping it past `limit` seconds."""
    child = subprocess.Popen(command, env={**os.environ, HELD_KEY: str(lock)}, start_new_session=True)

    def stop(sig: int) -> None:
        try:
            os.killpg(child.pid, sig)
        except ProcessLookupError:
            pass

    for sig in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP):
        signal.signal(sig, lambda received, _frame: stop(received))
    try:
        code = child.wait(timeout=limit)
    except subprocess.TimeoutExpired:
        print(f"{NAME} stopped after {limit:g} s, its limit", file=sys.stderr, flush=True)
        stop(signal.SIGTERM)
        try:
            child.wait(timeout=GRACE)
        except subprocess.TimeoutExpired:
            pass
        stop(signal.SIGKILL)
        child.wait()
        return STOPPED
    return 128 - code if code < 0 else code


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--wait", type=float, required=True, help="seconds a waiter waits before it gives up")
    parser.add_argument("--limit", type=float, required=True, help="seconds the command may run before it is stopped")
    parser.add_argument("--lock", type=Path, default=None, help="the lock's file (default: make-full.lock in $XDG_STATE_HOME/cranepm or ~/.local/state/cranepm)")
    parser.add_argument("command", nargs="+", help="the command, after --")
    args = parser.parse_args(argv)
    lock = (args.lock or default_lock()).absolute()
    if os.environ.get(HELD_KEY) == str(lock):
        os.execvp(args.command[0], args.command)
    lock.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(lock, os.O_RDWR | os.O_CREAT, 0o644)  # never truncated on open: a waiter's open keeps the holder's name
    try:
        if not take(fd, lock, args.wait):
            return GAVE_UP
        os.ftruncate(fd, 0)
        os.pwrite(fd, f"{NAME} in {os.getcwd()} (process {os.getpid()}, since {datetime.now().astimezone():%Y-%m-%d %H:%M:%S %Z})\n"
                  .encode(), 0)
        try:
            return run(args.command, lock, args.limit)
        finally:
            os.ftruncate(fd, 0)
    finally:
        os.close(fd)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
