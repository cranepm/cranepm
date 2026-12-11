"""The files a command reads, recorded as it reads them, as a compiler's depfile records the headers it
opened: `cranepm load` reads inside `recorded()`, and every reader of an input reads a file through
`read_text`, lists a folder through `listed` and asks whether one is there through `is_folder`, so the record is what was read and no second list
names it. The store keeps the record (`inputs_read`, cranepm/store/sqlite.py), and `changed` says
whether the disk still matches it.

A read is (path, st_mtime_ns, st_size), taken before the file is read, so a write landing during the
read makes a record the disk no longer matches. A folder listed is taken the same way, since its own
time moves when an entry is added or removed; a folder that does not exist is taken as absent, its
time and size None, so its making is a change.
"""

from collections.abc import Iterable, Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from pathlib import Path

Read = tuple[str, int | None, int | None]

_recording: ContextVar[dict[str, Read] | None] = ContextVar("recording", default=None)


def _fingerprint(path: Path) -> Read:
    try:
        status = path.stat()
    except FileNotFoundError:
        return str(path), None, None
    return str(path), status.st_mtime_ns, status.st_size


def _take(path: Path) -> None:
    recording = _recording.get()
    if recording is not None and str(path) not in recording:  # the first read of a path is the one recorded
        recording[str(path)] = _fingerprint(path)


@contextmanager
def recorded() -> Iterator[dict[str, Read]]:
    """Record every read in the block, a path each: the mapping fills as the block reads."""
    recording: dict[str, Read] = {}
    token = _recording.set(recording)
    try:
        yield recording
    finally:
        _recording.reset(token)


def read_text(path: Path) -> str:
    """The text of the file at `path`, recorded when a block is recording."""
    _take(path)
    return path.read_text()


def listed(folder: Path, pattern: str) -> list[Path]:
    """The entries of `folder` matching `pattern`, sorted, or none when it is no folder; the folder
    recorded when a block is recording."""
    _take(folder)
    return sorted(folder.glob(pattern)) if folder.is_dir() else []


def is_folder(folder: Path) -> bool:
    """Whether `folder` is a folder, recorded when a block is recording, so its making is a change."""
    _take(folder)
    return folder.is_dir()


def changed(reads: Iterable[Read]) -> bool:
    """Whether any recorded read no longer matches the disk: a time or size that differs, a file
    gone, or a folder made where none was."""
    return any(_fingerprint(Path(path)) != (path, mtime, size) for path, mtime, size in reads)
