"""Schedule generation schemes: a priority rule's placement of the open tasks within precedence,
availability and capacity, for the scheduler's first stage to start from. Provenance: the serial
and parallel schemes are Kolisch's (1996) standard heuristics for resource-constrained project
scheduling; here they place each task on its own working slots.

- A job is one modelled task as a scheme sees it: its work in slots, its working slots, the resources
  it holds with its demand on each, its earliest start, and the predecessors whose finish plus lag
  bounds its start. A job with no work holds nothing and sits at its bound, as in the serial placement.
- A job holds its resources over its whole span, from its first working slot to the end of its last,
  breaks included, as the solver's capacity constraint counts it.
- The serial scheme takes the eligible job (every predecessor placed) first in priority, and places it
  at the first start at or after its bound where every slot of its span has room on every resource.
- The parallel scheme steps through decision times, from the data date to each later finish or bound:
  at each, every eligible job whose bound has passed, in priority, starts at its first working slot at
  or after that time if its span has room, and waits for a later time otherwise.
- A priority is a key, lowest first, that is unique per job, so the placement is determined.
"""

import heapq
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Literal

import numpy as np
import numpy.typing as npt

from cranepm.engine.slots import WorkingSlots

Scheme = Literal["serial", "parallel"]
Priority = tuple[float, ...]  # whole numbers, and infinity for a key that sorts after every one


@dataclass(frozen=True)
class Job:
    """One modelled task as a scheme sees it (module docstring); boundaries are absolute slots."""

    id: str
    work: int
    slots: WorkingSlots
    holds: Mapping[str, int]
    earliest: int
    predecessors: tuple[tuple[str, int], ...]  # (predecessor, lag in the job's working slots)


class _Profile:
    """Each resource's use in each slot from `origin` on, grown as placements reach later slots."""

    def __init__(self, origin: int, capacity: Mapping[str, int]) -> None:
        self.origin = origin
        self.capacity = capacity
        self.use: dict[str, npt.NDArray[np.int64]] = {r: np.zeros(0, dtype=np.int64) for r in capacity}  # pragma: no mutate (equivalent: a first length or a type for the zeros only changes storage; uses are small whole numbers)

    def _span(self, resource: str, start: int, end: int) -> npt.NDArray[np.int64]:
        use, needed = self.use[resource], end - self.origin  # pragma: no mutate (equivalent at `end + origin`: a longer need only grows the profile further)
        if len(use) < needed:  # pragma: no mutate (equivalent at `<=`: growing when exactly long enough adds only spare zeros)
            use = self.use[resource] = np.concatenate([use, np.zeros(max(needed, 2 * len(use)) - len(use), dtype=np.int64)])  # pragma: no mutate (equivalent: how far the profile grows, and the type of its zeros, change no use)
        return use[start - self.origin:end - self.origin]

    def last_conflict(self, holds: Mapping[str, int], start: int, end: int) -> int | None:
        """The last slot in [start, end) where a held resource has no room for the demand, or None."""
        lasts = [start + int(over[-1]) for resource, demand in holds.items()
                 if (over := np.flatnonzero(self._span(resource, start, end) + demand > self.capacity[resource])).size]
        return max(lasts, default=None)

    def book(self, holds: Mapping[str, int], start: int, end: int) -> None:
        for resource, demand in holds.items():
            self._span(resource, start, end)[:] += demand


def generate(jobs: Sequence[Job], priority: Mapping[str, Priority], capacity: Mapping[str, int],
             origin: int, scheme: Scheme) -> dict[str, tuple[int, int]]:
    """Each job's start and finish under `scheme`. Every demand is within its resource's capacity (the
    domain model holds each capacity at one or more, and the translation's demands within it), so
    every job finds room once the jobs before it have finished."""
    place = _serial if scheme == "serial" else _parallel
    return place(jobs, priority, _Profile(origin, capacity), origin)


def _bound(job: Job, finish: Mapping[str, int]) -> int:
    return max([job.earliest, *(job.slots.advance(finish[p], lag) for p, lag in job.predecessors)])


def _span_at(job: Job, at: int) -> tuple[int, int]:
    start = job.slots.first_at_or_after(at)
    return start, job.slots.advance(start, job.work)


class _Eligible:
    """The jobs whose every predecessor is placed, first in priority first."""

    def __init__(self, jobs: Sequence[Job], priority: Mapping[str, Priority], finish: Mapping[str, int]) -> None:
        self.priority = priority
        self.by_id = {j.id: j for j in jobs}
        self.waiting = {j.id: sum(p not in finish for p, _ in j.predecessors) for j in jobs}
        self.after: dict[str, list[str]] = {j.id: [] for j in jobs}
        for j in jobs:
            for p, _ in j.predecessors:
                if p in self.after:
                    self.after[p].append(j.id)
        self.heap = [(priority[i], i) for i, n in self.waiting.items() if n == 0]
        heapq.heapify(self.heap)

    def placed(self, ident: str) -> None:
        for s in self.after[ident]:
            self.waiting[s] -= 1
            if self.waiting[s] == 0:
                heapq.heappush(self.heap, (self.priority[s], s))


def _serial(jobs: Sequence[Job], priority: Mapping[str, Priority], profile: _Profile,
            origin: int) -> dict[str, tuple[int, int]]:
    finish: dict[str, int] = {}
    eligible = _Eligible(jobs, priority, finish)
    placed: dict[str, tuple[int, int]] = {}
    while eligible.heap:
        _, ident = heapq.heappop(eligible.heap)
        job = eligible.by_id[ident]
        at = _bound(job, finish)
        if job.work == 0:
            placed[ident] = (at, at)
        else:
            while (conflict := profile.last_conflict(job.holds, *_span_at(job, at))) is not None:
                at = conflict + 1
            placed[ident] = _span_at(job, at)
            profile.book(job.holds, *placed[ident])
        finish[ident] = placed[ident][1]
        eligible.placed(ident)
    return placed


def _parallel(jobs: Sequence[Job], priority: Mapping[str, Priority], profile: _Profile,
              origin: int) -> dict[str, tuple[int, int]]:
    finish: dict[str, int] = {}
    eligible = _Eligible(jobs, priority, finish)
    placed: dict[str, tuple[int, int]] = {}
    now = origin
    while eligible.heap:
        waiting: list[tuple[Priority, str]] = []
        while eligible.heap:
            key, ident = heapq.heappop(eligible.heap)
            job = eligible.by_id[ident]
            at = _bound(job, finish)
            if job.work == 0 and at <= now:
                placed[ident] = (at, at)
            elif at <= now and profile.last_conflict(job.holds, *_span_at(job, now)) is None:
                placed[ident] = _span_at(job, now)
                profile.book(job.holds, *placed[ident])
            else:
                waiting.append((key, ident))
                continue
            finish[ident] = placed[ident][1]
            eligible.placed(ident)
        if not waiting:
            break
        later = [f for f in finish.values() if f > now]
        later += [b for _, i in waiting if (b := _bound(eligible.by_id[i], finish)) > now]
        now = min(later)
        eligible.heap = waiting
        heapq.heapify(eligible.heap)
    return placed
