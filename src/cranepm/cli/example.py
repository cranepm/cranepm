"""The example data homes (`cranepm example <folder>`): plans to run CranePM on before building one's own.

Two examples ship inside the package, each a data home, data/ (user.toml, nodes.jsonl and its root's
GOVERNANCE.md), beside the GOVERNANCE.md of each of its other projects:

- the showcase, cranepm/example/showcase/, what `cranepm example` writes: several projects running from a
  one-task errand to a program of projects, which together use every input CranePM reads, with a saved
  baseline in data/baselines/;
- the small example, cranepm/example/small/, what `cranepm example --small` writes: two projects, a paper
  (fx/) and a talk (tk/). It is the contract fixture's data home: loaded and exported at
  2026-11-16T14:00Z, it gives contract/fixtures/minimal.json exactly (`make fixture`), and the
  tests build theirs with it.

A governance pointer is an absolute path, so the shipped nodes name each one under the placeholder
@GOVERNANCE@, and `write_example` writes an example into a folder with the placeholder replaced by
that folder. The small example's dates are fixed. The showcase's are written around one Monday,
ANCHOR, and `write_example` moves every date and instant in its files by the whole weeks that bring
ANCHOR to the Monday of the week it is written, that week taken in the showcase's time zone, the
human's; the placeholder is replaced after, so a date in the folder's own name stays as it is. An instant moves in that zone's calendar, so 09:00 stays 09:00 across a change of daylight
saving time; a date moves by the same days. So the plan is current whatever day it is written: what
it means to be late is due before ANCHOR, what it means to be on time is due weeks after it, and
work in progress started before it. The holidays stay on their own dates.

For a newcomer, `cranepm example` also sets the example up as places: the folder is the example's workspace,
each project's place is the folder its GOVERNANCE.md sits in, and each place holds its marker, so
the places check finds the plan and the disk agreeing, and the AGENTS.md `cranepm onboard` writes, so an
agent session started there knows to ask CranePM. The shipped files carry no places, since the
tests load them under workspaces of their own, and no marker or AGENTS.md, since the source tree holds none. The
settings name the data home and the workspace: `cranepm example` writes them when the user has no settings
file, and otherwise prints the two lines and keeps the user's settings as they are.
"""

import json
import re
import tomllib
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

from cranepm.cli.datahome import DATA_KEY, SOURCE_ROOT, WORKSPACE_KEY, ZONE_KEY, machine_zone, settings_path
from cranepm.cli.inputs import InputError, short
from cranepm.cli.nodes import INSTANT_FORM, NODES_FILE, canonical_text
from cranepm.cli.onboard import AGENT_INSTRUCTIONS, AGENTS_FILE
from cranepm.cli.places import MARKER, marker_text
from cranepm.export.terms import HUMAN_ROLE

EXAMPLES = Path(__file__).resolve().parents[1] / "example"
SMALL = EXAMPLES / "small"
SHOWCASE = EXAMPLES / "showcase"
PLACEHOLDER = "@GOVERNANCE@"
DATA_HOME = "data"
ANCHOR = date(2026, 11, 16)  # the Monday the showcase's dates are written around
DATED = re.compile(r"\b(\d{4}-\d{2}-\d{2})(T\d{2}:\d{2}:\d{2}Z)?")  # a date, or an instant in UTC


def example_zone(example: Path) -> ZoneInfo:
    """An example's time zone, SHOWCASE's or SMALL's: its human's, from its user.toml."""
    user = tomllib.loads((example / DATA_HOME / "user.toml").read_text())
    human = next(r for r in user["resources"] if r["id"] == HUMAN_ROLE)
    return ZoneInfo(human["availability"]["timezone"])


def showcase_zone() -> ZoneInfo:
    """The showcase's time zone, the one its dates move in."""
    return example_zone(SHOWCASE)


def weeks_to(today: date) -> int:
    """The whole weeks from ANCHOR to the Monday of the week holding `today`."""
    return (today - timedelta(days=today.weekday()) - ANCHOR).days // 7


def shifted(text: str, weeks: int, zone: ZoneInfo) -> str:
    """`text` with every date and every instant in it moved by `weeks` weeks, an instant in `zone`'s
    calendar."""
    def moved(match: re.Match[str]) -> str:
        if match.group(2) is None:
            return (date.fromisoformat(match.group(1)) + timedelta(weeks=weeks)).isoformat()
        local = datetime.fromisoformat(match.group(0).replace("Z", "+00:00")).astimezone(zone)
        return (local + timedelta(weeks=weeks)).astimezone(timezone.utc).strftime(INSTANT_FORM)
    return DATED.sub(moved, text)


def write_example(folder: Path, small: bool = False, today: date | None = None) -> Path:
    """Write the showcase, or with `small` the small example, into `folder`, its governance pointers
    naming `folder`; return its data home. The showcase's dates move to the week of `today`, by
    default today in its time zone. A folder that holds anything already, or lies inside CranePM's source
    tree, is refused."""
    folder = folder.expanduser().resolve()
    if folder == SOURCE_ROOT or SOURCE_ROOT in folder.parents:
        raise InputError(f"{short(folder)} is inside CranePM's source tree {short(SOURCE_ROOT)}; write the example outside it")
    if folder.exists() and (not folder.is_dir() or any(folder.iterdir())):
        raise InputError(f"{short(folder)} already holds files; give a new or empty folder for the example")
    source, zone = (SMALL, None) if small else (SHOWCASE, showcase_zone())
    weeks = 0 if zone is None else weeks_to(today or datetime.now(zone).date())
    for path in sorted(p for p in source.rglob("*") if p.is_file()):
        target = folder / path.relative_to(source)
        target.parent.mkdir(parents=True, exist_ok=True)
        text = path.read_text() if zone is None else shifted(path.read_text(), weeks, zone)
        target.write_text(text.replace(PLACEHOLDER, str(folder)))  # after the shift, so the folder's name never moves
    return folder / DATA_HOME


def set_up_places(folder: Path) -> None:
    """Give each project of the example written in `folder` its place, the folder its GOVERNANCE.md
    sits in, relative to `folder` as the workspace, and write the place's marker and the agent instructions
    `cranepm onboard` gives a place with none, so a session started there knows to ask CranePM."""
    nodes = folder / DATA_HOME / NODES_FILE
    records = [json.loads(line) for line in nodes.read_text().splitlines() if line.strip()]
    for record in records:
        if record["kind"] == "project":
            place = Path(record["governance"]).parent
            record["places"] = [place.relative_to(folder).as_posix()]
            (place / MARKER).write_text(marker_text(record["id"]))
            (place / AGENTS_FILE).write_text(AGENT_INSTRUCTIONS)
    nodes.write_text(canonical_text(records))


def settings_lines(folder: Path) -> str:
    """The settings that run CranePM on the example written in `folder`: its data home, its workspace and
    the machine's time zone."""
    folder = folder.expanduser().resolve()
    return f'{DATA_KEY} = "{folder / DATA_HOME}"\n{WORKSPACE_KEY} = "{folder}"\n{ZONE_KEY} = "{machine_zone()}"\n'


def example(folder: Path, small: bool = False) -> str:
    """`cranepm example [--small] <folder>`: write the example, and the settings when the user has none;
    return what to tell the user."""
    home = write_example(folder, small)
    set_up_places(home.parent)
    lines = settings_lines(folder)
    path = settings_path()
    if path.exists():
        return (f"wrote the example data home in {short(home)}\n"
                f"your settings ({short(path)}) are unchanged; to run CranePM on the example, set in them:\n{lines}")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(lines)
    return f"wrote the example data home in {short(home)}\nwrote the settings that point CranePM at it in {short(path)}\n"
