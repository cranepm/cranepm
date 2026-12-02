"""The recipe of the showcase's saved baseline, src/cranepm/example/showcase/data/baselines/<BASELINE>.json.

The baseline is the plan as it stood the night before ANCHOR, when two estimates were smaller than
the showcase's: the showcase written at ANCHOR, those two tasks given their earlier hours, scheduled
at Sunday 23:00 in its time zone with the production solver, and frozen under the shipped id and the
name first-plan, outside git. The shipped file is what this recipe makes, byte for byte
(tests/cli/test_showcase.py); a change to the showcase's hours, dependencies or dates changes it, and
`make showcase-baseline` writes it again.

    python tests/showcase_baseline.py      # rewrite the shipped baseline (`make showcase-baseline`)
"""

import json
import tempfile
from datetime import datetime, time, timedelta, timezone
from pathlib import Path

from cranepm.cli import baselines
from cranepm.cli.datahome import read_data_home
from cranepm.cli.example import ANCHOR, DATA_HOME, SHOWCASE, showcase_zone, write_example
from cranepm.cli.nodes import NODES_FILE, canonical_text
from cranepm.cli.scheduling import scheduled
from cranepm.engine.baseline import freeze

BASELINE = "7z6dc1aq"
NAME = "first-plan"
SHIPPED = SHOWCASE / DATA_HOME / baselines.FOLDER / f"{BASELINE}.json"
EARLIER_HOURS = {"54wnh1zq": 4, "80vbjc90": 8}  # Write tests for the calibration (now 6); Write the results and discussion (now 10)


def saved_at() -> datetime:
    """The night before ANCHOR, 23:00 in the showcase's time zone, in UTC."""
    night = datetime.combine(ANCHOR - timedelta(days=1), time(23, 0), showcase_zone())
    return night.astimezone(timezone.utc)


def recipe(earlier_hours: dict[str, float] = EARLIER_HOURS) -> str:
    """The baseline's text as the recipe makes it, with `earlier_hours` as the tasks' hours then."""
    with tempfile.TemporaryDirectory() as scratch:
        home = write_example(Path(scratch) / "showcase", today=ANCHOR)
        nodes = home / NODES_FILE
        records = [json.loads(line) for line in nodes.read_text().splitlines()]
        assert set(earlier_hours) <= {r["id"] for r in records}, "a task of the recipe is not in the showcase"
        for record in records:
            if record["id"] in earlier_hours:
                record["hours"] = earlier_hours[record["id"]]
        nodes.write_text(canonical_text(records))
        when = saved_at()
        schedule = scheduled(read_data_home(home), when)
    return baselines.to_json(freeze(schedule, BASELINE, NAME, when, None, False))


if __name__ == "__main__":
    SHIPPED.write_text(recipe())
    print(f"wrote {SHIPPED}")
