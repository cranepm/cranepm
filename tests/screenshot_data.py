"""The data the manual's pictures of the views are drawn from (`make screenshots`, and the check in `make manual`):
`cranepm example`'s plan, the showcase, written at ANCHOR's week, loaded and exported as a reader's
`cranepm example` and `cranepm dashboard` would, at SEEN, the morning after ANCHOR in the showcase's time zone.

The dates are pinned so every run draws the same pictures: `cranepm example` moves the showcase to the week it
runs in, and the export's data date is the views' today. Everything happens in `folder`, the settings and the
store's home included (XDG_CONFIG_HOME and XDG_DATA_HOME), so nothing of the user's plan is read.

    python tests/screenshot_data.py <folder>      # prints the data file's path
"""

import os
import subprocess
import sys
from datetime import datetime, time, timedelta, timezone
from pathlib import Path

from cranepm.cli.example import ANCHOR, showcase_zone, write_example

SEEN = time(10, 0)  # the hour of the morning the views are seen at


def data_date() -> str:
    """The day after ANCHOR at SEEN in the showcase's time zone, in UTC, as `cranepm export` takes it."""
    seen = datetime.combine(ANCHOR + timedelta(days=1), SEEN, showcase_zone())
    return seen.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def main(folder: Path) -> Path:
    """Write, load and export the showcase in `folder`; return the data file."""
    env = {**os.environ, "XDG_CONFIG_HOME": str(folder / "config"), "XDG_DATA_HOME": str(folder / "share")}
    home = write_example(folder / "example", today=ANCHOR)
    store, out = folder / "store.db", folder / "dashboard-data.json"
    for command in (["load", "--data-home", str(home), "--db", str(store)],
                    ["export", "--db", str(store), "--data-date", data_date(), "--out", str(out)]):
        subprocess.run(["cranepm", *command], env=env, check=True, capture_output=True)
    return out


if __name__ == "__main__":
    print(main(Path(sys.argv[1]).resolve()))
