"""The parts each property runs in, so make deep's wall time is bounded by its total over the workers, not by its slowest
property.

A property is given a network's seed, and `given_in_parts` runs it in parts, pytest's parametrized cases, which
pytest-xdist's workers take one at a time. Each part draws its share of the profile's examples from a range of seeds of
its own: SEED_SPAN split into ranges that do not overlap, so the parts together draw as many examples, of as many
distinct networks, as one run of the whole span would. The deep profile (`make deep`) runs each property in DEEP_PARTS
parts; ci, the default, runs each whole, as Hypothesis's given alone would, so it draws the examples it drew before
there were parts.
"""

import inspect
from collections.abc import Callable
from dataclasses import dataclass
from functools import update_wrapper
from typing import Any

import pytest
from hypothesis import given, note, settings, strategies as st

DEEP = "deep"  # the profile make deep loads (tests/conftest.py)
DEEP_PARTS = 8  # the parts of each property under DEEP: its slowest property's time over this is well under its total over 4 workers
SEED_SPAN = 2**32  # the seeds a property draws from, 0 up to this


@dataclass(frozen=True)
class Split:
    """How a property runs under a profile: in `parts` parts, each drawing `examples` examples from `width` seeds."""

    parts: int
    examples: int
    width: int

    def seeds(self, part: int) -> range:
        """The seeds part `part` draws from."""
        return range(part * self.width, (part + 1) * self.width)


def split(profile: str) -> Split:
    """The split of the Hypothesis profile named `profile`: its examples shared out over its parts, at least as many in all."""
    parts = DEEP_PARTS if profile == DEEP else 1
    return Split(parts, -(-settings.get_profile(profile).max_examples // parts), SEED_SPAN // parts)


def given_in_parts(*more: st.SearchStrategy[Any]) -> Callable[[Callable[..., None]], Callable[..., None]]:
    """Hypothesis's given, for a property whose first argument is a network's seed and whose others `more` draws, run in
    the parts of the loaded profile's split, or whole where it has one; the seed of a failing part is noted in its
    report."""
    run_split = split(settings.get_current_profile_name())

    def in_parts(test: Callable[..., None]) -> Callable[..., None]:
        if run_split.parts == 1:
            return given(st.integers(0, SEED_SPAN - 1), *more)(test)
        _, *rest = inspect.signature(test).parameters.values()
        own = [inspect.Parameter(name, inspect.Parameter.POSITIONAL_OR_KEYWORD, annotation=int) for name in ("part", "offset")]
        signature = inspect.signature(test).replace(parameters=[*own, *rest])

        def run(*args: Any, **kwargs: Any) -> None:
            drawn = signature.bind(*args, **kwargs).arguments
            seed = run_split.seeds(drawn.pop("part"))[drawn.pop("offset")]
            note(f"seed={seed}")
            test(seed, **drawn)

        update_wrapper(run, test)
        run.__signature__ = signature  # type: ignore[attr-defined]
        drawn = given(st.integers(0, run_split.width - 1), *more)(run)
        return pytest.mark.parametrize("part", range(run_split.parts))(settings(max_examples=run_split.examples)(drawn))

    return in_parts
