"""Shared builders for engine tests: the fixture's availability (contract/fixtures/README.md)."""

from datetime import datetime, time, timezone
from zoneinfo import ZoneInfo

from cranepm.domain.model import Availability, FixedBlock, TimeRange

NY = ZoneInfo("America/New_York")
NINE_TO_FIVE = (TimeRange(time(9), time(17)),)
WEEKDAYS = tuple(NINE_TO_FIVE if d < 5 else () for d in range(7))
EVERY_DAY = tuple(NINE_TO_FIVE for _ in range(7))


def utc(text: str) -> datetime:
    """A UTC instant from 'YYYY-MM-DDTHH:MM'."""
    return datetime.fromisoformat(text).replace(tzinfo=timezone.utc)


def availability(resource: str = "human", weekly: tuple[tuple[TimeRange, ...], ...] = WEEKDAYS,
                 holidays: str | None = "us-federal", fixed_blocks: tuple[FixedBlock, ...] = ()) -> Availability:
    return Availability(resource_id=resource, timezone="America/New_York", weekly=weekly,
                        holidays=holidays, fixed_blocks=fixed_blocks)
