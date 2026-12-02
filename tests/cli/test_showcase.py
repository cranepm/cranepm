"""The showcase's dates (cranepm/cli/example.py): written on any day, its plan is current, and the only
late tasks are the two it means to show.

Its files are written around the Monday ANCHOR, and `write_example` moves every date and instant in
them by whole weeks to the week it is written, an instant in the showcase's time zone, so a local
time stays as it is across a change of daylight saving time. Written on each day of an ordinary
week, of the week daylight saving time ends, of Thanksgiving week and of the weeks from Christmas to
New Year, whose holidays stay on their own dates while the plan moves, and scheduled at that day,
from its first minute on Monday to its last quarter-hour on Sunday, the late tasks are exactly the
outline sent to co-authors (soft deadline) and the bug fix in progress (hard deadline), and those two
alone will miss their deadlines. The shipped baseline is what its recipe makes
(tests/showcase_baseline.py), and a recipe with one estimate changed makes another.
"""

import re
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path

import pytest

from cranepm.cli.datahome import read_data_home
from cranepm.cli.example import ANCHOR, DATED, PLACEHOLDER, SHOWCASE, showcase_zone, shifted, write_example
from cranepm.cli.scheduling import scheduled
from showcase_baseline import EARLIER_HOURS, SHIPPED, recipe

ZONE = showcase_zone()
LATE = {"azmc30n5", "10zmh5m4"}  # Send the outline to co-authors; Fix the unit bug a user reported
WEEKS = {  # the Monday of each week written in
    "ordinary": date(2027, 4, 19),
    "daylight-saving-ends": date(2026, 10, 26),  # the clocks go back on its Sunday, 1 November
    "thanksgiving": date(2026, 11, 23),
    "christmas": date(2026, 12, 21),
    "new-year": date(2026, 12, 28),
}
CLOCKS = ("00:00", "12:00", "12:00", "12:00", "12:00", "12:00", "23:45")  # Monday's first minute, Sunday's last quarter-hour
YEAR = re.compile(r"\b(19|20)\d\d\b")


def files(folder: Path) -> dict[str, str]:
    return {p.relative_to(folder).as_posix(): p.read_text() for p in sorted(folder.rglob("*")) if p.is_file()}


@pytest.mark.parametrize(("week", "day"), [(w, d) for w in WEEKS for d in range(7)])
def test_written_on_any_day_only_the_intended_tasks_are_late(tmp_path: Path, week: str, day: int) -> None:
    today = WEEKS[week] + timedelta(days=day)
    home = write_example(tmp_path / "showcase", today=today)
    state = read_data_home(home)
    data_date = datetime.combine(today, time.fromisoformat(CLOCKS[day]), ZONE).astimezone(timezone.utc)
    schedule = scheduled(state, data_date)
    tasks = {t.id for t in state.tasks}
    assert {i for i in tasks if schedule.tasks[i].late} == LATE
    assert {i for i in tasks if (schedule.tasks[i].lateness_hours or 0) > 0} == LATE


def test_written_in_its_own_week_the_showcase_is_its_shipped_files(tmp_path: Path) -> None:
    folder = tmp_path / "showcase"
    write_example(folder, today=ANCHOR + timedelta(days=6))
    assert files(folder) == {name: text.replace(PLACEHOLDER, str(folder.resolve()))
                             for name, text in files(SHOWCASE).items()}


def test_every_date_moves_by_whole_weeks_and_every_instant_keeps_its_local_time(tmp_path: Path) -> None:
    folder = tmp_path / "showcase"
    later = date(2027, 7, 14)  # in daylight saving time, as the shipped dates are not
    weeks = (later - timedelta(days=later.weekday()) - ANCHOR).days // 7
    write_example(folder, today=later)
    written = files(folder)
    hours_changed = 0
    for name, text in files(SHOWCASE).items():
        before = [m.group(0) for m in DATED.finditer(text)]
        after = [m.group(0) for m in DATED.finditer(written[name])]
        assert len(before) == len(after), name
        for old, new in zip(before, after):
            if "T" not in old:
                assert date.fromisoformat(new) - date.fromisoformat(old) == timedelta(weeks=weeks)
                continue
            was, now = (datetime.fromisoformat(s.replace("Z", "+00:00")) for s in (old, new))
            assert now.astimezone(ZONE).time() == was.astimezone(ZONE).time()
            assert now.astimezone(ZONE).date() - was.astimezone(ZONE).date() == timedelta(weeks=weeks)
            hours_changed += now.hour != was.hour
    assert hours_changed  # the planted control: daylight saving time moved the instants' hours in UTC


def test_a_date_in_the_folders_name_is_not_moved(tmp_path: Path) -> None:
    folder = (tmp_path / "example-2026-11-27").resolve()
    home = write_example(folder, today=date(2027, 7, 14))
    state = read_data_home(home)  # each project's GOVERNANCE.md is found where its pointer names it
    assert state.projects and all(p.governance_path.startswith(f"{folder}/") for p in state.projects)


def test_the_showcase_holds_no_date_the_shift_would_miss() -> None:
    for name, text in files(SHOWCASE).items():
        assert not YEAR.search(DATED.sub("", text)), name
    planted = 'deadline Nov 2027, and "2026-11-16T14:00:00Z"'
    assert YEAR.search(DATED.sub("", planted))  # a year outside a date the shift reads is found
    assert shifted("2026-11-16 and 2026-11-16T14:00:00Z", 1, ZONE) == "2026-11-23 and 2026-11-23T14:00:00Z"


def test_the_shipped_baseline_is_what_its_recipe_makes() -> None:
    assert SHIPPED.read_text() == recipe(), (f"{SHIPPED.name} is not what its recipe makes; "
                                             "`make showcase-baseline` writes it again")


def test_planted_a_recipe_with_one_estimate_changed_makes_another_baseline() -> None:
    changed = {**EARLIER_HOURS, "80vbjc90": EARLIER_HOURS["80vbjc90"] + 1}
    assert SHIPPED.read_text() != recipe(changed)
