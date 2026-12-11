"""The example plan's dates (cranepm/cli/example.py, its showcase): written on any day, the plan is current, and the
only late tasks are the two it means to show.

Its files are written around the Monday ANCHOR, and `write_example` moves every date and instant in
them by whole weeks to the week it is written, an instant in the plan's time zone, so a local
time stays as it is across a change of daylight saving time. Written on a day of an ordinary
week, of the week daylight saving time ends, of Thanksgiving week and of the weeks from Christmas to
New Year, whose holidays stay on their own dates while the plan moves, and scheduled at that day,
from its first minute on Monday to its last quarter-hour on Sunday, the late tasks are exactly the
outline sent to co-authors (soft deadline) and the bug fix in progress (hard deadline), and those two
alone will miss their deadlines. The written plan carries its saved baseline, solved where it is
written at the Sunday night before that week, and against it the tasks whose estimates grew since have
slipped: what holds on every machine, though the solver may place tasks differently on another. A
baseline solved with one estimate changed is another.

Each day's check takes one solve, of the plan at that day's instant, so it runs once: the baseline's test
checks its three days at its own solve, and each other day has its own. Every run checks each kind of day in
each week, EACH_KIND's: its Monday's first minute, one midweek day at noon and its Sunday's last quarter-hour.
The milestone tier checks all 35 days, 5 weeks of 7: `make example-days` runs this file with DAYS_KEY set to ALL,
as `make deep` runs the property tests with HYPOTHESIS_PROFILE set to deep.
"""

import os
import re
import subprocess
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path

import pytest

from cranepm.cli import baselines
from cranepm.cli.datahome import read_data_home
from cranepm.cli.example import (ANCHOR, BASELINE, BASELINE_NAME, DATED, EARLIER_HOURS, PLACEHOLDER, SAVED_AT, SHOWCASE,
                                 baseline_text, showcase_zone, shifted, write_example)
from cranepm.cli.scheduling import scheduled
from cranepm.domain.model import State
from cranepm.engine.baseline import compare
from cranepm.engine.schedule import Schedule
from session_machine import REPO_ROOT
from repository_files import MAKEFILE

ZONE = showcase_zone()
LATE = {"azmc30n5", "10zmh5m4"}  # Send the outline to co-authors; Fix the unit bug a user reported
WEEKS = {  # the Monday of each week written in
    "ordinary": date(2027, 4, 19),
    "daylight-saving-ends": date(2026, 10, 26),  # the clocks go back on its Sunday, 1 November
    "thanksgiving": date(2026, 11, 23),
    "christmas": date(2026, 12, 21),
    "new-year": date(2026, 12, 28),
}
FIRST, LAST = 0, 6  # Monday and Sunday, by the day of the week
CLOCKS = ("00:00", "12:00", "12:00", "12:00", "12:00", "12:00", "23:45")  # Monday's first minute, Sunday's last quarter-hour
MIDWEEK = {  # the midweek day every run checks: the day that sets a week apart, else its middle
    "ordinary": 2,  # Wednesday
    "daylight-saving-ends": 5,  # Saturday 31 October, the last day before the clocks go back
    "thanksgiving": 3,  # Thanksgiving, 26 November
    "christmas": 3,  # Christmas Eve, the baseline's day of this week, so it takes no solve of its own
    "new-year": 4,  # New Year's Day
}
YEAR = re.compile(r"\b(19|20)\d\d\b")
DAYS_KEY = "EXAMPLE_PLAN_DAYS"  # the environment variable that chooses the days a run checks
EACH_KIND, ALL = "each-kind", "all"  # its values: each kind of day in each week, the default, or all 35


def instant_of(week: str, day: int) -> datetime:
    """The instant the plan written on `day` of `week` is scheduled at: that day, at its clock, in its zone."""
    return datetime.combine(WEEKS[week] + timedelta(days=day), time.fromisoformat(CLOCKS[day]), ZONE)


DAYS = {(week, day): instant_of(week, day) for week in WEEKS for day in range(7)}
CHOICES = {
    EACH_KIND: {(week, day): DAYS[week, day] for week in WEEKS for day in (FIRST, MIDWEEK[week], LAST)},
    ALL: DAYS,
}
SLIPPING_DAYS = {  # a day the plan is written and the instant it is scheduled at, each in another week
    "ordinary-monday": DAYS["ordinary", 0],
    "christmas-thursday": DAYS["christmas", 3],
    "daylight-saving-ends-sunday": DAYS["daylight-saving-ends", 6],
}


def days_chosen(choice: str) -> dict[tuple[str, int], datetime]:
    """The days DAYS_KEY's value `choice` checks; a value it does not name is refused, so a run never checks fewer days
    than it was asked for."""
    if choice not in CHOICES:
        raise ValueError(f"{DAYS_KEY}={choice!r}: it is {EACH_KIND} or {ALL}")
    return CHOICES[choice]


def late_only(days: dict[tuple[str, int], datetime]) -> list[tuple[str, int]]:
    """The days of `days` the baseline's test does not check: each has its own solve."""
    return [day for day, instant in days.items() if instant not in SLIPPING_DAYS.values()]


RUN = days_chosen(os.environ.get(DAYS_KEY, EACH_KIND))


def kinds_missing(days: dict[tuple[str, int], datetime]) -> list[str]:
    """Each week of WEEKS and kind of day in it that `days` misses: the Monday at its first minute, a day from
    Tuesday to Saturday, and the Sunday at its last quarter-hour."""
    kinds = {"Monday 00:00": lambda t: t.weekday() == FIRST and t.time() == time(0, 0),
             "midweek": lambda t: FIRST < t.weekday() < LAST,
             "Sunday 23:45": lambda t: t.weekday() == LAST and t.time() == time(23, 45)}
    return [f"{week}: {kind}" for week, monday in WEEKS.items() for kind, holds in kinds.items()
            if not any(holds(t) for t in days.values() if t.date() - timedelta(days=t.weekday()) == monday)]


def files(folder: Path) -> dict[str, str]:
    return {p.relative_to(folder).as_posix(): p.read_text() for p in sorted(folder.rglob("*")) if p.is_file()}


def check_only_the_intended_are_late(state: State, schedule: Schedule) -> None:
    tasks = {t.id for t in state.tasks}
    assert {i for i in tasks if schedule.tasks[i].late} == LATE
    assert {i for i in tasks if (schedule.tasks[i].lateness_hours or 0) > 0} == LATE


def test_every_run_checks_each_kind_of_day_in_each_week() -> None:
    assert kinds_missing(CHOICES[EACH_KIND]) == []
    assert set(SLIPPING_DAYS.values()) <= set(CHOICES[EACH_KIND].values())  # the baseline's days take no solve more
    assert len(CHOICES[EACH_KIND]) == 3 * len(WEEKS)


def test_planted_a_week_or_a_kind_of_day_dropped_from_every_run_is_found() -> None:
    each = CHOICES[EACH_KIND]
    assert kinds_missing({d: t for d, t in each.items() if d != ("thanksgiving", LAST)}) == ["thanksgiving: Sunday 23:45"]
    assert kinds_missing({d: t for d, t in each.items() if d[0] != "new-year"}) == [
        "new-year: Monday 00:00", "new-year: midweek", "new-year: Sunday 23:45"]
    late_monday = {**each, ("ordinary", FIRST): DAYS["ordinary", FIRST] + timedelta(hours=9)}
    assert kinds_missing(late_monday) == ["ordinary: Monday 00:00"]


def test_the_milestone_run_checks_all_35_days_and_each_day_run_is_solved_once() -> None:
    assert days_chosen(ALL) == DAYS and len(DAYS) == 35
    for days in CHOICES.values():
        solved = [days[d] for d in late_only(days)] + list(SLIPPING_DAYS.values())
        assert sorted(solved) == sorted(days.values())
    with pytest.raises(ValueError, match=DAYS_KEY):
        days_chosen("al")  # a misspelt choice is refused, never run as the default


def example_days_command(root: Path) -> str:
    """What `make example-days` would run in root, apart from any make this test runs under."""
    env = {k: v for k, v in os.environ.items() if k not in ("MAKEFLAGS", "MFLAGS", "MAKELEVEL")}
    return subprocess.run(["make", "-n", "-s", "example-days"], cwd=root, env=env, capture_output=True, text=True,
                          check=True).stdout


def runs_all_days_of_this_file(command: str) -> bool:
    return f"{DAYS_KEY}={ALL} " in command and Path(__file__).resolve().relative_to(REPO_ROOT).as_posix() in command


def test_make_example_days_runs_this_file_on_all_its_days(tmp_path: Path) -> None:
    assert runs_all_days_of_this_file(example_days_command(REPO_ROOT))
    text = MAKEFILE.read_text()
    (tmp_path / "Makefile").write_text(text.replace(f"{DAYS_KEY}=", "EXAMPLE_DAYS="))
    assert not runs_all_days_of_this_file(example_days_command(tmp_path))  # planted: a name the file does not read


@pytest.mark.parametrize(("week", "day"), late_only(RUN))
def test_the_example_plan_written_on_any_day_has_only_the_intended_tasks_late(tmp_path: Path, week: str,
                                                                               day: int) -> None:
    home = write_example(tmp_path / "showcase", today=DAYS[week, day].date(), baseline=False)
    state = read_data_home(home)
    check_only_the_intended_are_late(state, scheduled(state, DAYS[week, day].astimezone(timezone.utc)))


def test_the_example_plan_written_in_its_own_week_is_its_shipped_files(tmp_path: Path) -> None:
    folder = tmp_path / "showcase"
    write_example(folder, today=ANCHOR + timedelta(days=6), baseline=False)
    assert files(folder) == {name: text.replace(PLACEHOLDER, str(folder.resolve()))
                             for name, text in files(SHOWCASE).items()}


def test_the_example_plans_every_date_moves_by_whole_weeks_and_every_instant_keeps_its_local_time(
        tmp_path: Path) -> None:
    folder = tmp_path / "showcase"
    later = date(2027, 7, 14)  # in daylight saving time, as the shipped dates are not
    weeks = (later - timedelta(days=later.weekday()) - ANCHOR).days // 7
    write_example(folder, today=later, baseline=False)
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


def test_a_date_in_the_example_plans_folder_name_is_not_moved(tmp_path: Path) -> None:
    folder = (tmp_path / "example-2026-11-27").resolve()
    home = write_example(folder, today=date(2027, 7, 14), baseline=False)
    state = read_data_home(home)  # each project's GOVERNANCE.md is found where its pointer names it
    assert state.projects and all(p.governance_path.startswith(f"{folder}/") for p in state.projects)


def test_the_example_plan_holds_no_date_the_shift_would_miss() -> None:
    for name, text in files(SHOWCASE).items():
        assert not YEAR.search(DATED.sub("", text)), name
    planted = 'deadline Nov 2027, and "2026-11-16T14:00:00Z"'
    assert YEAR.search(DATED.sub("", planted))  # a year outside a date the shift reads is found
    assert shifted("2026-11-16 and 2026-11-16T14:00:00Z", 1, ZONE) == "2026-11-23 and 2026-11-23T14:00:00Z"


@pytest.mark.parametrize("seen", SLIPPING_DAYS.values(), ids=SLIPPING_DAYS.keys())
def test_the_written_example_plan_carries_its_baseline_and_the_grown_estimates_slip_against_it(
        tmp_path: Path, seen: datetime) -> None:
    home = write_example(tmp_path / "showcase", today=seen.date())
    [baseline] = baselines.saved(home)
    monday = seen.date() - timedelta(days=seen.weekday())
    night = datetime.combine(monday - timedelta(days=1), SAVED_AT, ZONE)
    assert (baseline.id, baseline.name, baseline.saved_at, baseline.data_date) == (BASELINE, BASELINE_NAME, night, night)
    state = read_data_home(home)
    assert {t.id for t in state.tasks} <= set(baseline.tasks)
    schedule = compare(scheduled(state, seen.astimezone(timezone.utc)), baseline)
    assert set(EARLIER_HOURS) <= {i for i, t in schedule.tasks.items() if t.slipped}
    check_only_the_intended_are_late(state, schedule)  # this day's own check, at its one solve


def test_planted_the_example_plans_baseline_with_one_estimate_changed_is_another(tmp_path: Path) -> None:
    home = write_example(tmp_path / "showcase", today=ANCHOR)
    night = datetime.combine(ANCHOR - timedelta(days=1), SAVED_AT, ZONE).astimezone(timezone.utc)
    changed = {**EARLIER_HOURS, "80vbjc90": EARLIER_HOURS["80vbjc90"] + 1}
    assert (home / baselines.FOLDER / f"{BASELINE}.json").read_text() != baseline_text(home, night, changed)
