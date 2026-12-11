"""make full's machine lock (tests/machine_lock.py), run on a scratch lock's file: a second caller waits, naming
the holder, and runs once the holder ends; a holder killed outright releases the lock at once, while the
command it started still runs; a call inside a held lock runs at once; a waiter past its wait gives up, naming
the holder; and a command past its limit is stopped."""

import os
import signal
import subprocess
import sys
import time
from collections.abc import Iterator
from pathlib import Path

import pytest

from machine_lock import GAVE_UP, HELD_KEY, STOPPED

SCRIPT = Path(__file__).resolve().parent / "machine_lock.py"
SLEEPER = "import os, time; print(os.getpid(), flush=True); time.sleep(60)"  # prints its process, then holds on
QUICK = 10  # seconds a call that should not wait is given to end


def env(**extra: str) -> dict[str, str]:
    """The environment of a call outside any held lock: the make full this suite runs in holds one."""
    return {**{k: v for k, v in os.environ.items() if k != HELD_KEY}, **extra}


def call(lock: Path, *command: str, wait: float = 30, limit: float = 60, extra: dict[str, str] | None = None,
         ) -> subprocess.Popen[str]:
    return subprocess.Popen([sys.executable, str(SCRIPT), "--lock", str(lock), "--wait", str(wait), "--limit", str(limit),
                             "--", *command], env=env(**(extra or {})), stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                            text=True)


def alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    return True


@pytest.fixture
def lock(tmp_path: Path) -> Path:
    return tmp_path / "state" / "make-full.lock"


@pytest.fixture
def holder(lock: Path) -> Iterator[tuple[subprocess.Popen[str], int]]:
    """A call holding the lock, and the process of the command it runs, once that command has started."""
    held = call(lock, sys.executable, "-c", SLEEPER)
    assert held.stdout is not None
    child = int(held.stdout.readline())
    yield held, child
    for pid in (held.pid, child):
        if alive(pid):
            os.kill(pid, signal.SIGKILL)
    held.wait()


def test_a_second_caller_waits_naming_the_holder_and_runs_once_it_ends(lock: Path, holder: tuple) -> None:
    held, _ = holder
    second = call(lock, sys.executable, "-c", "print('second ran')")
    assert second.stderr is not None
    waiting = second.stderr.readline()
    assert "waits" in waiting and f"in {os.getcwd()} (process {held.pid}, since " in waiting
    time.sleep(1)
    assert second.poll() is None
    held.send_signal(signal.SIGTERM)  # passed on to its command, which ends, and the holder with it
    out, _ = second.communicate(timeout=QUICK)
    assert second.returncode == 0 and out == "second ran\n"


def test_a_killed_holder_releases_the_lock_at_once_while_its_command_runs(lock: Path, holder: tuple) -> None:
    held, child = holder
    os.kill(held.pid, signal.SIGKILL)
    held.wait()
    assert alive(child)  # the command still runs, and keeps no open file of the lock
    after = call(lock, sys.executable, "-c", "print('after ran')", wait=0)
    out, err = after.communicate(timeout=QUICK)
    assert after.returncode == 0 and out == "after ran\n", err
    assert alive(child)


def test_a_call_inside_the_held_lock_runs_at_once(lock: Path, holder: tuple) -> None:
    nested = call(lock, sys.executable, "-c", "print('nested ran')", wait=0, extra={HELD_KEY: str(lock)})
    out, err = nested.communicate(timeout=QUICK)
    assert nested.returncode == 0 and out == "nested ran\n", err


def test_a_waiter_past_its_wait_gives_up_naming_the_holder(lock: Path, holder: tuple) -> None:
    held, _ = holder
    waiter = call(lock, sys.executable, "-c", "print('waiter ran')", wait=1)
    out, err = waiter.communicate(timeout=QUICK)
    assert waiter.returncode == GAVE_UP and out == ""
    assert f"gave up after 1 s: the lock at {lock} is held by make full in {os.getcwd()} (process {held.pid}, " in err


def test_a_command_past_its_limit_is_stopped(lock: Path) -> None:
    started = time.monotonic()
    run = call(lock, sys.executable, "-c", SLEEPER, limit=1)
    out, err = run.communicate(timeout=QUICK)
    assert run.returncode == STOPPED and "stopped after 1 s, its limit" in err
    assert time.monotonic() - started < QUICK and not alive(int(out))
