"""The scale benchmark's own code (benchmarks/scale_benchmark.py) and the sized networks it solves
(tests/property/networks.sized_state), on small networks only: by default on the showcase's settings, never
the user's, and with `--own-plan` on the fixture's data home with a weekly target added."""

import json
import os
import re
import sys
from datetime import date, datetime, timezone
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "benchmarks"))

from datahome_builder import records, write_data_home  # noqa: E402
from scale_benchmark import (  # noqa: E402
    EXAMPLE_INPUTS, OWN_PLAN, PRIVATE, PROJECT_TREE, REAL_PLAN, Result, Stage, TimedScheduler, example_user, main,
    read_user, report, solve, stopped_early)
from cranepm import TECHNICAL_NAME  # noqa: E402
from cranepm.cli.datahome import DATA_KEY  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "property"))

from networks import sized_state  # noqa: E402

DD = datetime(2026, 11, 30, 14, 0, tzinfo=timezone.utc)


def home_with_a_target(tmp_path: Path) -> Path:
    """The fixture's data home, its research category given a weekly target of six hours and its human
    an attended share of 0.75, so its inputs differ from the property networks' own."""
    home = write_data_home(tmp_path / "home")
    user = home / "user.toml"
    text = user.read_text()
    research, human = 'name = "research"\n', 'id = "human"\n'
    assert text.count(research) == 1 and text.count(human) == 1
    user.write_text(text.replace(research, research + "weekly_target_hours = 6\n")
                    .replace(human, human + "attended_share = 0.75\n"))
    return home


def test_a_sized_network_has_its_size_and_the_users_resources_calendars_and_registries(tmp_path: Path) -> None:
    user = read_user(home_with_a_target(tmp_path))
    state = sized_state(7, 45, user, DD)
    assert len(state.tasks) == 45
    assert len(state.projects) == 2  # about twenty tasks a project
    assert (state.resources, state.availabilities, state.categories, state.task_types) == (
        user.resources, user.availabilities, user.categories, user.task_types)
    assert {p.category for p in state.projects} <= {c.name for c in user.categories}
    assert {t.type for t in state.tasks} == {user.task_types[0].name}
    assert sized_state(7, 45, user, DD) == state
    assert sized_state(8, 45, user, DD) != state


def test_a_sized_network_depends_only_on_earlier_tasks(tmp_path: Path) -> None:
    state = sized_state(3, 120, read_user(home_with_a_target(tmp_path)), DD)
    position = {t.id: k for k, t in enumerate(state.tasks)}
    edges = [(position[d.predecessor], k) for k, t in enumerate(state.tasks) for d in t.dependencies]
    assert len(edges) > 60  # positive control: the network has dependencies to check
    assert all(before < after for before, after in edges)


def test_a_stage_short_of_its_optimum_or_a_run_with_no_schedule_is_flagged() -> None:
    optimal = Stage("finish", "OPTIMAL", 10, 10.0, 0.1)
    feasible = Stage("finish", "FEASIBLE", 12, 10.0, 10.0)

    def result(stages: list[Stage], error: str | None = None) -> Result:
        return Result("100", 0, 100, 70, 90, stages, error, 1.0, 1.0)

    assert not stopped_early(result([optimal]))
    assert stopped_early(result([optimal, feasible]))
    assert stopped_early(result([], "no schedule within the work limit"))


def test_the_report_orders_the_stages_as_the_objective_does() -> None:
    def stage(tier: str) -> Stage:
        return Stage(tier, "OPTIMAL", 0, 0.0, 0.0)

    no_hard = Result("100", 0, 100, 70, 90, [stage("soft-deadline lateness"), stage("finish")], None, 1.0, 1.0)
    every = Result("100", 1, 100, 70, 90, [stage("hard-deadline lateness"), stage("soft-deadline lateness"),
                                            stage("finish")], None, 1.0, 1.0)
    text = report([no_hard, every], "`user.toml`", DD, "a machine", date(2026, 1, 2))
    assert "| network | seed | tasks | open | hard-deadline lateness | soft-deadline lateness | finish |" in text


def settings_naming(home: Path) -> None:
    """The scratch settings (conftest's isolated_settings) name `home` as the user's data home."""
    config = Path(os.environ["XDG_CONFIG_HOME"]) / TECHNICAL_NAME / "config.toml"
    config.write_text(config.read_text() + f'{DATA_KEY} = "{home}"\n')


def test_a_run_by_default_takes_the_showcases_settings_never_the_users(tmp_path: Path) -> None:
    home = home_with_a_target(tmp_path)
    settings_naming(home)  # a user plan the default run must not read
    folder = tmp_path / "scale"
    out = main(["--sizes", "8", "--seeds", "1", "--folder", str(folder), "--date", "2026-01-02"])
    text = out.read_text()
    assert out == folder / "reports" / "scale-2026-01-02.md"
    assert EXAMPLE_INPUTS in text and PRIVATE not in text
    assert str(home) not in text and PROJECT_TREE not in text
    [row] = [json.loads(line) for line in (folder / "reports" / "scale-2026-01-02.jsonl").read_text().splitlines()]
    example, users = example_user(DD), read_user(home)
    assert example != users  # positive control: the two settings give different networks
    assert [c.weekly_target_hours for c in example.categories][:3] == [12, 6, 3]  # the showcase's targets
    assert row["schedule_sha256"] == solve("8", 0, sized_state(0, 8, example, DD), DD, TimedScheduler()).schedule_sha256
    assert row["schedule_sha256"] != solve("8", 0, sized_state(0, 8, users, DD), DD, TimedScheduler()).schedule_sha256


def test_a_run_on_the_users_own_plan_reports_the_map_and_each_network_stage_by_stage_with_the_machine(
        tmp_path: Path) -> None:
    home = home_with_a_target(tmp_path)
    folder = tmp_path / "scale"
    args = ["--sizes", "8", "--seeds", "2", "--own-plan", "--data-home", str(home), "--folder", str(folder),
            "--date", "2026-01-02"]
    out = main(args)
    text = out.read_text()
    assert out == folder / "reports" / f"scale-2026-01-02-{OWN_PLAN}.md"
    assert text.splitlines()[2] == PRIVATE  # under the title: the report holds the user's plan
    assert "Machine: " in text and "OR-Tools" in text
    assert re.search(r"^Load: one-minute load average \d+\.\d\d as the run started and \d+\.\d\d as it ended\.$",
                     text, re.M)
    assert f"`{home / 'user.toml'}`" in text
    assert "| hard-deadline lateness | soft-deadline lateness | weekly-target shortfall | finish |" in text
    assert f"| {PROJECT_TREE} | 1 | 13 |" in text  # the fixture's project tree, thirteen tasks
    assert "| 8 | 2 | 8 |" in text
    shown = [line.split(" | ")[1:] for line in text.splitlines() if line.startswith("| `cranepm brief")]
    assert [(when, schedule.rstrip(" |")) for when, _, schedule in shown] == [
        ("right after a change", "provisional"), ("right after a change", "provisional"),
        ("once the solve has ended", "solved")]  # the commands timed on the project tree, as the user runs them
    results = folder / "reports" / f"scale-2026-01-02-{OWN_PLAN}.jsonl"
    rows = [json.loads(line) for line in results.read_text().splitlines()]
    assert [(r["network"], r["seed"]) for r in rows] == [(PROJECT_TREE, None), ("8", 0), ("8", 1)]
    assert all(r["stages"][-1]["tier"] == "finish" for r in rows)
    summary = (folder / "reports" / f"{REAL_PLAN}-2026-01-02.md").read_text()
    tree = rows[0]
    after = max(c["seconds"] for c in tree["commands"] if c["when"] == "right after a change")
    assert (f"| the user's own plan | 13 | {tree['open_tasks']} | {tree['dependencies']} | {tree['wall_seconds']:.2f} "
            f"| {tree['provisional_wall_seconds']:.2f} | {after:.2f} |") in summary
    stages = {s["tier"]: s for s in tree["stages"]}
    soft = stages["soft-deadline lateness"]
    assert (f"| soft-deadline lateness | {'yes' if soft['status'] == 'OPTIMAL' else 'no'} | "
            f"{soft['value'] / 4:g} h late |") in summary  # calendar slots, four an hour
    assert "| weekly-target shortfall |" in summary and "| finish |" in summary
    ids = {r["id"] for r in records(home)}
    assert len(ids) > 13 and not any(i in summary for i in ids)  # names no node of the plan, its tasks among them
    assert str(home) not in summary and "Machine: " in summary and "Load: " in summary
    main(args)  # a second run reads the results and solves nothing again
    assert len(results.read_text().splitlines()) == 3
    assert (home / "user.toml").read_text().count("weekly_target_hours = 6") == 1  # read, never written


def test_a_run_with_other_settings_keeps_its_own_results_and_names_them(tmp_path: Path) -> None:
    home = home_with_a_target(tmp_path)
    folder = tmp_path / "scale"
    common = ["--sizes", "8", "--seeds", "1", "--own-plan", "--data-home", str(home), "--folder", str(folder),
              "--date", "2026-01-02", "--no-project-tree"]
    main(common)
    out = main([*common, "--start", "parallel-edd", "--workers", "2", "--label", "trial"])
    assert out == folder / "reports" / f"scale-2026-01-02-{OWN_PLAN}-trial.md"
    assert "2 workers under interleaved search" in out.read_text()
    assert "starting from parallel-edd" in out.read_text()
    assert "one worker" in (folder / "reports" / f"scale-2026-01-02-{OWN_PLAN}.md").read_text()
    rows = [json.loads((folder / "reports" / f"scale-2026-01-02-{OWN_PLAN}{label}.jsonl").read_text())
            for label in ("", "-trial")]
    assert all(len(r["schedule_sha256"]) == 64 and r["completion_deterministic_seconds"] > 0 for r in rows)


def test_the_data_home_goes_only_with_the_own_plan(tmp_path: Path) -> None:
    with pytest.raises(SystemExit):
        main(["--sizes", "8", "--seeds", "1", "--data-home", str(home_with_a_target(tmp_path)),
              "--folder", str(tmp_path / "scale")])
    assert not (tmp_path / "scale").exists()


def test_a_run_never_resumes_from_results_of_other_settings(tmp_path: Path) -> None:
    folder = tmp_path / "scale"
    args = ["--sizes", "8", "--seeds", "1", "--folder", str(folder), "--date", "2026-01-02"]
    out = main(args)
    report_text, results = out.read_text(), folder / "reports" / "scale-2026-01-02.jsonl"
    rows = results.read_text()
    with pytest.raises(SystemExit):  # the same date and name, another worker count
        main([*args, "--workers", "2"])
    # the case that happened: the date's results file written by an earlier run on the user's own settings
    [row] = [json.loads(line) for line in rows.splitlines()]
    results.write_text(json.dumps({**row, "settings": None}) + "\n")
    with pytest.raises(SystemExit):
        main(args)
    assert out.read_text() == report_text  # refused with nothing written
    results.write_text(rows)
    assert main(args).read_text().count("| 8 | 1 | 8 |") == 1  # its own results resume
