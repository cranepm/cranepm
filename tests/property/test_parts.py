"""A property runs in parts that together draw the profile's examples, each from seeds of its own (property/parts.py),
so make deep's parts draw as many distinct networks as one run of the whole span would, and no fewer examples."""

import inspect
from collections.abc import Iterator
from contextlib import contextmanager

import pytest
from hypothesis import settings

from property.parts import DEEP, DEEP_PARTS, SEED_SPAN, Split, given_in_parts, split


@contextmanager
def profile_loaded(name: str) -> Iterator[None]:
    """The Hypothesis profile `name` loaded for the block, and the one loaded before it loaded again after."""
    before = settings.get_current_profile_name()
    settings.load_profile(name)
    try:
        yield
    finally:
        settings.load_profile(before)


def drawn_seeds(parts: int) -> list[int]:
    """Every seed a property under the deep profile is given, over its `parts` parts, as make deep's workers run them."""
    seen: list[int] = []
    with profile_loaded(DEEP):

        @given_in_parts()
        def record(seed: int) -> None:
            seen.append(seed)

    for part in range(parts):
        record(part=part)
    return seen


def test_the_deep_profile_runs_each_property_in_parts_whose_examples_add_up_to_its_own() -> None:
    deep = split(DEEP)
    assert deep.parts == DEEP_PARTS > 1
    assert deep.parts * deep.examples == settings.get_profile(DEEP).max_examples
    ranges = [deep.seeds(part) for part in range(deep.parts)]  # one after another, from 0 to the span's end
    assert [r.start for r in ranges] == [0, *(r.stop for r in ranges[:-1])] and ranges[-1].stop == SEED_SPAN


def test_the_default_profile_runs_each_property_whole() -> None:
    assert split("ci") == Split(1, settings.get_profile("ci").max_examples, SEED_SPAN)


def test_under_the_default_profile_a_property_is_given_its_seed_as_given_alone_gives_it() -> None:
    """No parts and no wrapper, so the property's derandomized draws are those it drew before there were parts."""
    with profile_loaded("ci"):

        @given_in_parts()
        def record(seed: int) -> None:
            pass

    assert not hasattr(record, "pytestmark") and list(inspect.signature(record.hypothesis.inner_test).parameters) == ["seed"]


def test_the_parts_draw_as_many_distinct_seeds_as_the_profile_has_examples_each_from_its_own_range() -> None:
    deep = split(DEEP)
    seeds = drawn_seeds(deep.parts)
    assert len(seeds) == len(set(seeds)) == settings.get_profile(DEEP).max_examples
    assert all(sum(s in deep.seeds(part) for s in seeds) == deep.examples for part in range(deep.parts))


def test_a_planted_split_whose_parts_share_one_range_draws_fewer_distinct_seeds(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(Split, "seeds", lambda self, part: range(SEED_SPAN))
    seeds = drawn_seeds(split(DEEP).parts)
    assert len(seeds) == settings.get_profile(DEEP).max_examples > len(set(seeds))
