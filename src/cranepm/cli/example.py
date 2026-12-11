"""The example data homes (`cranepm example <folder>`): plans to run CranePM on before building one's own.

Two examples ship inside the package, each a data home, data/ (user.toml, nodes.jsonl and its root's
GOVERNANCE.md), beside the GOVERNANCE.md of each of its other projects:

- the showcase, cranepm/example/showcase/, what `cranepm example` writes: several projects running from a
  one-task errand to a program of projects, which together use every input CranePM reads;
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

The showcase also carries a saved baseline, BASELINE_NAME, which `write_example` solves where it writes
the plan, since the solver can place tasks differently on another machine: the plan as it stood the night
before the week it is written, Sunday at 23:00 in its time zone, when the tasks of EARLIER_HOURS had those
smaller estimates. So `cranepm health` lists those tasks among the slipped, and `cranepm example` takes one
solve's time, which it says, SOLVING, before it starts the solve, so the command never looks hung.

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
from collections.abc import Callable, Mapping
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

from cranepm.cli import baselines
from cranepm.cli.datahome import (DATA_KEY, SOURCE_ROOT, WORKSPACE_KEY, ZONE_KEY, machine_zone, read_data_home_with,
                                  settings_path)
from cranepm.cli.inputs import InputError, short
from cranepm.cli.nodes import INSTANT_FORM, NODES_FILE, canonical_text
from cranepm.cli.onboard import AGENT_INSTRUCTIONS, AGENTS_FILE
from cranepm.cli.places import MARKER, marker_text
from cranepm.cli.scheduling import scheduled
from cranepm.engine.baseline import freeze
from cranepm.export.terms import HUMAN_ROLE

EXAMPLES = Path(__file__).resolve().parents[1] / "example"
SMALL = EXAMPLES / "small"
SHOWCASE = EXAMPLES / "showcase"
PLACEHOLDER = "@GOVERNANCE@"
DATA_HOME = "data"
ANCHOR = date(2026, 11, 16)  # the Monday the showcase's dates are written around
DATED = re.compile(r"\b(\d{4}-\d{2}-\d{2})(T\d{2}:\d{2}:\d{2}Z)?")  # a date, or an instant in UTC
BASELINE = "7z6dc1aq"  # the id of the showcase's saved baseline
BASELINE_NAME = "first-plan"
EARLIER_HOURS = {"54wnh1zq": 4, "80vbjc90": 8}  # Write tests for the calibration (now 6); Write the results and discussion (now 10)
SAVED_AT = time(23, 0)  # on the Sunday before the week the showcase is written, in its time zone
SOLVING = "solving the example's saved baseline on this machine; this takes about ten seconds..."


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


def baseline_text(home: Path, saved_at: datetime, earlier_hours: Mapping[str, float] = EARLIER_HOURS) -> str:
    """The showcase's saved baseline, as its file's text: the showcase written in `home`, its tasks of
    `earlier_hours` given those hours, scheduled at `saved_at` and frozen under BASELINE and BASELINE_NAME.
    Nothing in `home` is written."""
    records = [json.loads(line) for line in (home / NODES_FILE).read_text().splitlines()]
    earlier = [{**r, "hours": earlier_hours[r["id"]]} if r["id"] in earlier_hours else r for r in records]
    schedule = scheduled(read_data_home_with(home, NODES_FILE, canonical_text(earlier)), saved_at)
    return baselines.to_json(freeze(schedule, BASELINE, BASELINE_NAME, saved_at, None, False))


def write_example(folder: Path, small: bool = False, today: date | None = None, baseline: bool = True,
                  say: Callable[[str], None] = lambda line: None) -> Path:
    """Write the showcase, or with `small` the small example, into `folder`, its governance pointers
    naming `folder`; return its data home. The showcase's dates move to the week of `today`, by
    default today in its time zone, and its saved baseline is solved and written last, after `say`
    is given SOLVING; with `baseline` false it is left out, for a caller that reads no baseline. A folder
    that holds anything already, or lies inside CranePM's source tree, is refused."""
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
    home = folder / DATA_HOME
    if zone is not None and baseline:
        night = datetime.combine(ANCHOR + timedelta(weeks=weeks, days=-1), SAVED_AT, zone).astimezone(timezone.utc)
        saved = home / baselines.FOLDER / f"{BASELINE}.json"
        saved.parent.mkdir()
        say(SOLVING)
        saved.write_text(baseline_text(home, night))
    return home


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
    """`cranepm example [--small] <folder>`: write the example, and the settings when the user has none,
    saying at once when it starts the showcase's solve; return what to tell the user."""
    home = write_example(folder, small, say=lambda line: print(line, flush=True))
    set_up_places(home.parent)
    lines = settings_lines(folder)
    path = settings_path()
    if path.exists():
        return (f"wrote the example data home in {short(home)}\n"
                f"your settings ({short(path)}) are unchanged; to run CranePM on the example, set in them:\n{lines}")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(lines)
    return f"wrote the example data home in {short(home)}\nwrote the settings that point CranePM at it in {short(path)}\n"
