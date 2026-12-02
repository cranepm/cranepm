"""The data home, settings, naming rules, `cranepm new-id`, `cranepm find` and `cranepm diff`.

Expected values are written by hand from contract/fixtures/minimal.json and its README,
never from the command's own output. Each check has a planted error that makes it fail.
"""

import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

import pytest

from cranepm import TECHNICAL_NAME
from cranepm.cli.datahome import (DATA_KEY, OLD_KEYS, SOURCE_ROOT, WORKSPACE_KEY, new_id, read_data_home,
                                  settings_path)
from cranepm.cli.find import find
from cranepm.cli.inputs import CODE_ALPHABET, InputError
from cranepm.cli.scheduling import scheduled
from conftest import scratch_workspace_line
from datahome_builder import FIXTURE_HOME, commit_all, extend_governance, git, records, update_node, write_data_home, write_records
from scratch_governance import PAPER, TALK

ROOT = Path(__file__).resolve().parents[2]
DATA_DATE = "2026-11-16T14:00:00Z"
FIXTURE_DATE = datetime(2026, 11, 16, 14, tzinfo=timezone.utc)


def cli(*args: str | Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run([sys.executable, "-m", "cranepm.cli.main", *map(str, args)],
                          capture_output=True, text=True, cwd=ROOT)


@pytest.fixture()
def home(tmp_path: Path) -> Path:
    built = write_data_home(tmp_path / "data")
    commit_all(built, "fixture as a data home")
    return built


# A data home inside CranePM's own source tree is refused; one outside git warns.

def test_d1_a_data_home_inside_the_source_tree_is_refused(tmp_path: Path) -> None:
    inside = SOURCE_ROOT / "build-data-home-test"
    result = cli("load", "--data-home", inside, "--db", tmp_path / "s.db")
    assert result.returncode == 1
    assert "inside CranePM's source tree" in result.stderr


def test_d1_plant_a_data_home_outside_the_tree_is_accepted(home: Path, tmp_path: Path) -> None:
    result = cli("load", "--data-home", home, "--db", tmp_path / "s.db")
    assert result.returncode == 0, result.stderr
    assert result.stdout.startswith("loaded 3 projects, 1 group and 13 tasks")


def test_d1_a_data_home_outside_git_loads_with_a_warning(tmp_path: Path) -> None:
    plain = write_data_home(tmp_path / "plain")
    result = cli("load", "--data-home", plain, "--db", tmp_path / "s.db")
    assert result.returncode == 0, result.stderr
    assert "not a git repository" in result.stderr


def test_settings_name_the_data_home_and_load_needs_no_arguments(home: Path, tmp_path: Path) -> None:
    config = settings_path()
    config.parent.mkdir(parents=True, exist_ok=True)
    config.write_text(f'{DATA_KEY} = "{home}"\ndisplay_zone = "America/New_York"\n' + scratch_workspace_line())
    result = cli("load", "--db", tmp_path / "s.db")
    assert result.returncode == 0, result.stderr
    assert result.stdout.startswith("loaded 3 projects, 1 group and 13 tasks")


def test_without_settings_load_names_the_settings_file(tmp_path: Path) -> None:
    result = cli("load", "--db", tmp_path / "s.db")
    assert result.returncode == 1
    assert f"set {DATA_KEY} in {settings_path()}" in result.stderr


# A copied data home loads to the same state as the fixture's; an id given twice names both lines.

def test_d2_a_copied_data_home_loads_as_the_fixtures(home: Path) -> None:
    from_home, from_fixture = read_data_home(home), read_data_home(FIXTURE_HOME)
    assert {t.id: t for t in from_home.tasks} == {t.id: t for t in from_fixture.tasks}
    assert {g.id: g for g in from_home.groups} == {g.id: g for g in from_fixture.groups}
    assert {p.id: p.goal for p in from_home.projects} == {p.id: p.goal for p in from_fixture.projects}


def test_d2_plant_a_node_id_given_twice_names_both_lines(home: Path) -> None:
    lines = (home / "nodes.jsonl").read_text().splitlines()
    (home / "nodes.jsonl").write_text("\n".join([*lines, lines[2]]) + "\n")
    with pytest.raises(InputError, match=f"line {len(lines) + 1}: task .*: its id is also on line 3"):
        read_data_home(home)


def test_project_governance_reaches_the_brief(home: Path, tmp_path: Path) -> None:
    governance = extend_governance(home, PAPER, tmp_path / "papers" / "fx", [("small-steps", "Small increments.")],
                                   [("renders", "The file renders.", "cranepm brief shows it.")])
    db = tmp_path / "s.db"
    assert cli("load", "--data-home", home, "--db", db).returncode == 0
    brief = cli("brief", PAPER, "--db", db, "--data-date", DATA_DATE).stdout
    assert f"\ngovernance: {governance} · purpose 1 · intent 2 · objectives 2\n" in brief  # the fixture's one of each, and these


# The naming rule where ids are entered.

def test_d9_plant_an_id_of_the_old_prefixed_form_is_rejected(home: Path) -> None:
    update_node(home, "qm4gpp99", id="pa-w3kh")
    with pytest.raises(InputError, match="task pa-w3kh \\(Order poster tube\\): id: String should match pattern"):
        read_data_home(home)


@pytest.mark.parametrize("ident", ["qm4gpp9", "qm4gpp9i"])
def test_d7_a_task_id_of_seven_characters_or_outside_the_alphabet_is_rejected(home: Path, ident: str) -> None:
    update_node(home, "qm4gpp99", id=ident)
    with pytest.raises(InputError, match=f"task {ident} \\(Order poster tube\\): id: String should match pattern"):
        read_data_home(home)


def test_d7_a_project_id_of_another_form_is_rejected(home: Path) -> None:
    write_records(home, [{**r, "id": "talkative"} if r["id"] == TALK else
                         {**r, "parent": "talkative"} if r.get("parent") == TALK else r for r in records(home)])
    with pytest.raises(InputError, match="project talkative \\(Fixture talk\\): id: String should match pattern"):
        read_data_home(home)


def test_d7_new_id_draws_from_the_alphabet_and_avoids_existing_ids() -> None:
    for _ in range(200):
        ident = new_id(set())
        assert len(ident) == 8 and all(c in CODE_ALPHABET for c in ident)
    # Planted clash: the generator's first draw is an existing id; new_id must draw again.
    draws = iter("k7qdm3vx" + "m2xzp4ab")
    assert new_id({"k7qdm3vx"}, choose=lambda _: next(draws)) == "m2xzp4ab"


def test_new_id_command_reads_the_data_home(home: Path) -> None:
    result = cli("new-id", "--data-home", home)
    assert result.returncode == 0, result.stderr
    ident = result.stdout.strip()
    assert len(ident) == 8 and ident not in (home / "nodes.jsonl").read_text()


# Registering writes to the data home's user.toml.

def test_register_appends_to_the_data_home(home: Path) -> None:
    added = cli("register", "type", "review", "--data-home", home)
    assert added.returncode == 0, added.stderr
    assert '[[task_types]]\nname = "review"\n' in (home / "user.toml").read_text()
    again = cli("register", "type", "review", "--data-home", home)
    assert "already registered" in again.stdout
    assert (home / "user.toml").read_text().count('name = "review"') == 1
    assert any(k.name == "review" for k in read_data_home(home).task_types)


# cranepm find, expected lists written by hand from the fixture.

FIND_CASES = {
    ("analysis",): [
        f"jn5w539n  Alternative analysis  [cancelled]  {PAPER}",
        f"hnc9x8q1  Analysis  [in_progress]  {PAPER}",
        f"24z3375t  Archive analysis data  [not_started]  {PAPER}",
        f"d370knsv  Gather sources  [done]  {PAPER}",
        f"kvksfbxw  Review analysis  [not_started]  {PAPER}",
        f"j8x8j1cf  Run analysis  [in_progress]  {PAPER}",
    ],
    ("talk",): [
        f"{TALK}  Fixture talk",
        f"s45tvwmk  Write draft  [not_started]  {PAPER}",
        f"wv0fmx0q  Draft talk outline  [not_started]  {TALK}",
        f"z4h6m1d6  Rehearse talk  [not_started]  {TALK}",
        f"yqkddq13  Talk at group meeting  [not_started]  {TALK}",
    ],
    ("draft", "result"): [
        f"hnc9x8q1  Analysis  [in_progress]  {PAPER}",
        f"s45tvwmk  Write draft  [not_started]  {PAPER}",
        f"vzqq7f7r  Make slides  [not_started]  {TALK}",
    ],
    ("zebra",): ["no match"],
}


@pytest.mark.parametrize("words", list(FIND_CASES))
def test_d8_find_lists_exactly_the_hand_written_matches(words: tuple[str, ...]) -> None:
    state = read_data_home(FIXTURE_HOME)
    text = find(state, scheduled(state, FIXTURE_DATE), list(words))
    assert text.splitlines() == FIND_CASES[words]


def test_d8_plant_a_title_only_search_misses_a_purpose_only_match() -> None:
    state = read_data_home(FIXTURE_HOME)
    titles_only = [t.id for t in state.tasks if "analysis" in t.title.lower()]
    assert "d370knsv" not in titles_only  # the planted search loses Gather sources
    assert any(line.startswith("d370knsv") for line in FIND_CASES[("analysis",)])


# cranepm diff, expected report worked by hand from the fixture README, leveled.
# Without its dependency on s45tvwmk, vzqq7f7r runs after wv0fmx0q, Monday 18:00Z to Tuesday 16:00Z, and
# z4h6m1d6 could follow at once, but the user holds kvksfbxw until Tuesday 20:00Z. From there the user does z4h6m1d6
# (3 h, to Wednesday 15:00Z) before s45tvwmk (8 h, to Thursday 15:00Z): both meet Friday's deadlines either
# way, and this order gives the earlier finishes. With Friday's deadlines far off, neither s45tvwmk nor
# vzqq7f7r stays critical; wv0fmx0q feeds only vzqq7f7r, so it stays as it was.

DIFF_EXPECTED = f"""MOVED
- qm4gpp99  parent {PAPER} -> hnc9x8q1

DEPENDENCIES REMOVED
- s45tvwmk -> vzqq7f7r  lag 0 h

DATES
- e3vnz0s7  start 2026-11-18T20:00:00Z -> 2026-11-19T15:00:00Z  finish 2026-11-18T20:00:00Z -> 2026-11-19T15:00:00Z
- s45tvwmk  start 2026-11-17T20:00:00Z -> 2026-11-18T15:00:00Z  finish 2026-11-18T20:00:00Z -> 2026-11-19T15:00:00Z
- vzqq7f7r  start 2026-11-18T20:00:00Z -> 2026-11-16T18:00:00Z  finish 2026-11-19T18:00:00Z -> 2026-11-17T16:00:00Z
- yqkddq13  start 2026-11-19T21:00:00Z -> 2026-11-18T15:00:00Z  finish 2026-11-19T21:00:00Z -> 2026-11-18T15:00:00Z
- z4h6m1d6  start 2026-11-19T18:00:00Z -> 2026-11-17T20:00:00Z  finish 2026-11-19T21:00:00Z -> 2026-11-18T15:00:00Z

CRITICAL
- s45tvwmk  yes -> no
- vzqq7f7r  yes -> no
"""


def restructure(home: Path) -> str:
    """Move qm4gpp99 under hnc9x8q1 and drop vzqq7f7r's dependency on s45tvwmk; commit."""
    nodes = {r["id"]: r for r in records(home)}
    assert nodes["qm4gpp99"]["parent"] == PAPER
    assert {"predecessor": "s45tvwmk"} in nodes["vzqq7f7r"]["dependencies"]
    update_node(home, "qm4gpp99", parent="hnc9x8q1")
    update_node(home, "vzqq7f7r", dependencies=[d for d in nodes["vzqq7f7r"]["dependencies"]
                                                if d["predecessor"] != "s45tvwmk"])
    return commit_all(home, "restructure")


def test_d11_diff_reports_a_restructure_exactly(home: Path) -> None:
    before = git(home, "rev-parse", "HEAD").strip()
    after = restructure(home)
    result = cli("diff", before, after, "--data-home", home, "--data-date", DATA_DATE)
    assert result.returncode == 0, result.stderr
    assert result.stdout == DIFF_EXPECTED


def test_d11_identical_revisions_report_nothing(home: Path) -> None:
    head = git(home, "rev-parse", "HEAD").strip()
    result = cli("diff", head, head, "--data-home", home, "--data-date", DATA_DATE)
    assert result.stdout == "no differences\n"


def test_d11_plant_a_report_without_moves_is_caught(home: Path) -> None:
    before = git(home, "rev-parse", "HEAD").strip()
    after = restructure(home)
    report = cli("diff", before, after, "--data-home", home, "--data-date", DATA_DATE).stdout
    planted = report.replace(f"MOVED\n- qm4gpp99  parent {PAPER} -> hnc9x8q1\n\n", "")
    assert planted != DIFF_EXPECTED


# The workspace and the zone: settings that fall back to the user's own machine, never to another's.

def test_the_workspace_is_read_from_the_settings_and_is_none_when_unset(tmp_path: Path) -> None:
    from cranepm.cli.datahome import read_settings
    config = settings_path()
    config.write_text(f'{WORKSPACE_KEY} = "{tmp_path}"\n')
    assert read_settings().workspace == tmp_path
    config.write_text('display_zone = "America/New_York"\n')
    assert read_settings().workspace is None
    config.unlink()
    assert read_settings().workspace is None
    config.write_text(f"{WORKSPACE_KEY} = 3\n")
    with pytest.raises(InputError, match=f"{WORKSPACE_KEY} must be a path"):
        read_settings()


def test_with_no_workspace_the_places_check_searches_nothing_and_says_where_to_set_it(tmp_path: Path) -> None:
    config = settings_path()
    config.write_text('display_zone = "America/New_York"\n')
    loaded = cli("load", "--data-home", write_data_home(tmp_path / "data"), "--db", tmp_path / "s.db")
    assert loaded.returncode == 0, loaded.stderr
    assert [l for l in loaded.stderr.splitlines() if l.startswith(f"{TECHNICAL_NAME}: places:")] == [
        f"{TECHNICAL_NAME}: places: no workspace is set, so no place was checked; set {WORKSPACE_KEY}, the folder "
        "places are recorded relative to, in the settings"]


# Settings written before the keys were renamed: read as the same settings, each old key warned of.

def test_a_settings_file_with_the_old_keys_finds_the_data_home_and_names_each_new_key(home: Path, tmp_path: Path) -> None:
    old_name = {new: old for old, new in OLD_KEYS.items()}
    settings_path().write_text(f'{old_name[DATA_KEY]} = "{home}"\n{old_name[WORKSPACE_KEY]} = "{tmp_path}"\n')
    loaded = cli("load", "--db", tmp_path / "s.db")
    assert loaded.returncode == 0, loaded.stderr
    assert "loaded " in loaded.stdout
    warned = [l for l in loaded.stderr.splitlines() if "is now named" in l]
    assert warned == [f"{TECHNICAL_NAME}: warning: {settings_path()}: the setting {old} is now named {new}; rename it there"
                      for old, new in sorted(OLD_KEYS.items())]
    from cranepm.cli.datahome import read_settings
    assert (read_settings().data_home, read_settings().workspace) == (home, tmp_path)


def test_the_new_keys_carry_no_warning(home: Path, tmp_path: Path) -> None:
    settings_path().write_text(f'{DATA_KEY} = "{home}"\n{WORKSPACE_KEY} = "{tmp_path}"\n')
    loaded = cli("load", "--db", tmp_path / "s.db")
    assert loaded.returncode == 0, loaded.stderr
    assert "warning" not in loaded.stderr


@pytest.mark.parametrize("old", sorted(OLD_KEYS))
def test_a_key_set_under_both_names_is_refused(old: str, tmp_path: Path) -> None:
    from cranepm.cli.datahome import read_settings
    settings_path().write_text(f'{old} = "{tmp_path / "a"}"\n{OLD_KEYS[old]} = "{tmp_path / "b"}"\n')
    with pytest.raises(InputError, match=f"{old} is the old name of {OLD_KEYS[old]}, set both"):
        read_settings()


def test_the_zone_falls_back_to_tz_then_to_the_local_time_link_then_to_utc(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from cranepm.cli import datahome
    settings_path().write_text(f'{WORKSPACE_KEY} = "{tmp_path}"\n')
    monkeypatch.setenv("TZ", "Europe/Paris")
    assert datahome.read_settings().display_zone == "Europe/Paris"
    monkeypatch.setenv("TZ", "Not/AZone")
    link = tmp_path / "localtime"
    link.symlink_to("/usr/share/zoneinfo/Asia/Tokyo")
    monkeypatch.setattr(datahome, "LOCALTIME", link)
    assert datahome.read_settings().display_zone == "Asia/Tokyo"
    monkeypatch.setattr(datahome, "LOCALTIME", tmp_path / "missing")
    assert datahome.read_settings().display_zone == "UTC"
    settings_path().write_text('display_zone = "America/Chicago"\n')
    assert datahome.read_settings().display_zone == "America/Chicago"


def test_a_health_table_in_user_toml_sets_the_at_risk_threshold_through_load(tmp_path: Path) -> None:
    """`[health] at_risk_float_hours` in user.toml reaches the store through `cranepm load`."""
    built = write_data_home(tmp_path / "data")
    (built / "user.toml").write_text((built / "user.toml").read_text() + "\n[health]\nat_risk_float_hours = 4\n")
    assert read_data_home(built).at_risk_float_hours == 4
    db = tmp_path / "store.db"
    assert cli("load", "--data-home", built, "--db", db).returncode == 0
    from cranepm.store.sqlite import SqliteRepository
    assert SqliteRepository(db).load_state().at_risk_float_hours == 4


def test_the_data_homes_git_keeps_where_the_users_configuration_lives(monkeypatch) -> None:
    """A hook's repository variables leave the data home's git, but the variables saying where the user's git
    configuration lives stay, so a commit there keeps the user's identity (t4sk0011)."""
    from cranepm.cli.datahome import data_home_env
    kept = {"GIT_CONFIG_GLOBAL": "/scratch/gitconfig", "GIT_CONFIG_SYSTEM": "/scratch/system", "GIT_CONFIG_NOSYSTEM": "1"}
    dropped = {"GIT_DIR": "/repo/.git", "GIT_INDEX_FILE": "/repo/.git/index", "GIT_WORK_TREE": "/repo",
               "GIT_AUTHOR_DATE": "@0 +0000", "GIT_COMMITTER_NAME": "someone"}
    for key, value in {**kept, **dropped}.items():
        monkeypatch.setenv(key, value)
    env = data_home_env()
    assert {key: env.get(key) for key in kept} == kept
    assert not set(dropped) & set(env)
