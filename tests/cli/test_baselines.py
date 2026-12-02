"""Baselines and the late and slipped report on a scratch data home. Expected values are worked by hand from the fixture's README:
the plan is saved at Monday's data date; then Write draft grows from 8 h to 12 h and Order poster tube
gains a deadline already passed.

s45tvwmk (the user) starts Tuesday 20:00Z as in the saved plan; 12 h take Tuesday's 2, Wednesday's 8 and Thursday's
first 2: finish Thursday 16:00Z, 20 calendar hours later. e3vnz0s7 follows it at once. vzqq7f7r (agents,
6 h) runs Thursday 16:00Z to 22:00Z, 4 h later than its 18:00Z. z4h6m1d6 (the user, 3 h) then runs Friday
14:00Z to 17:00Z, 20 h after Thursday 21:00Z, and yqkddq13 with it. qm4gpp99 still runs Monday 14:00Z to
15:00Z: late, since its deadline has passed, and not slipped. wv0fmx0q is neither.
"""

import json
import re
import subprocess
import sys
from pathlib import Path

from datahome_builder import commit_all, git, update_node, write_data_home
from scratch_governance import ROOT as ROOT_ID

ROOT = Path(__file__).resolve().parents[2]
MONDAY = "2026-11-16T14:00:00Z"
PLAN = "plan-before-nsf"


def cli(*args: str | Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run([sys.executable, "-m", "cranepm.cli.main", *map(str, args)], capture_output=True, text=True,
                          cwd=ROOT)


def _ok(result: subprocess.CompletedProcess[str]) -> str:
    assert result.returncode == 0, result.stderr
    return result.stdout


def _save(home: Path, db: Path, name: str, saved_at: str = MONDAY) -> str:
    """Save a baseline under `name` and return the id it was given, as `cranepm baseline save` reports it."""
    out = _ok(cli("baseline", "save", name, "--data-home", home, "--db", db, "--data-date", MONDAY, "--saved-at", saved_at))
    found = re.search(r" as ([0-9a-z]{8}) at ", out)
    assert found, out
    return found.group(1)


def _saved_then_changed(tmp_path: Path) -> tuple[Path, Path, str]:
    home = write_data_home(tmp_path / "data")
    planned = commit_all(home, "fixture as a data home")
    db = tmp_path / "store.db"
    _ok(cli("load", "--data-home", home, "--db", db))
    _save(home, db, PLAN)  # commits the baseline's file alone
    assert git(home, "status", "--porcelain") == ""
    # The changed inputs and the saved baseline enter the store together, by `cranepm load`.
    update_node(home, "s45tvwmk", hours=12)
    update_node(home, "qm4gpp99", deadline={"at": "2026-11-13T22:00:00Z", "kind": "soft"})
    commit_all(home, "the draft grows; the tube was due last week")
    _ok(cli("load", "--data-home", home, "--db", db))
    return home, db, planned


def _expected(commit: str, ident: str) -> str:
    return f"""against baseline '{PLAN}' ({ident}), saved {MONDAY} (data home {commit[:12]})

LATE
- qm4gpp99  Order poster tube  soft deadline 2026-11-13T22:00:00Z

SLIPPED
- e3vnz0s7  Draft submitted to co-authors  finish 2026-11-18T20:00:00Z -> 2026-11-19T16:00:00Z  (+20 h)
- s45tvwmk  Write draft  finish 2026-11-18T20:00:00Z -> 2026-11-19T16:00:00Z  (+20 h)
- vzqq7f7r  Make slides  finish 2026-11-19T18:00:00Z -> 2026-11-19T22:00:00Z  (+4 h)
- yqkddq13  Talk at group meeting  finish 2026-11-19T21:00:00Z -> 2026-11-20T17:00:00Z  (+20 h)
- z4h6m1d6  Rehearse talk  finish 2026-11-19T21:00:00Z -> 2026-11-20T17:00:00Z  (+20 h)
"""


def _only_id(home: Path) -> str:
    [path] = (home / "baselines").glob("*.json")
    return path.stem


def test_a_saved_baseline_is_named_by_its_id_and_holds_its_name_time_commit_and_dates(tmp_path: Path) -> None:
    # The file is <id>.json, the id of the nodes' form; the name and the time
    # of saving live only inside it, and the id only in the file's name.
    home, _, planned = _saved_then_changed(tmp_path)
    ident = _only_id(home)
    assert re.fullmatch(r"[0-9a-hjkmnp-tv-z]{8}", ident), ident
    saved = json.loads((home / "baselines" / f"{ident}.json").read_text())
    assert set(saved) == {"name", "savedAt", "dataDate", "dataHomeCommit", "inputsChangedSinceCommit", "tasks"}
    assert (saved["name"], saved["savedAt"], saved["dataDate"], saved["dataHomeCommit"],
            saved["inputsChangedSinceCommit"]) == (PLAN, MONDAY, MONDAY, planned, False)
    assert saved["tasks"]["s45tvwmk"] == {"start": "2026-11-17T20:00:00Z", "finish": "2026-11-18T20:00:00Z"}


def test_late_and_slipped_against_the_named_baseline(tmp_path: Path) -> None:
    home, db, planned = _saved_then_changed(tmp_path)
    report = _ok(cli("baseline", "compare", PLAN, "--db", db, "--data-date", MONDAY))
    assert report == _expected(planned, _only_id(home))


def test_the_most_recently_saved_baseline_is_compared_by_default(tmp_path: Path) -> None:
    # Control for the comparison: against a baseline saved after the change, nothing has slipped.
    home, db, planned = _saved_then_changed(tmp_path)
    _save(home, db, "after-the-draft-grew", "2026-11-16T15:00:00Z")
    _ok(cli("load", "--data-home", home, "--db", db))
    report = _ok(cli("baseline", "compare", "--db", db, "--data-date", MONDAY))
    assert report.startswith("against baseline 'after-the-draft-grew'")
    assert report.endswith("\nSLIPPED\n")
    assert _ok(cli("baseline", "list", "--db", db)).splitlines()[0].endswith(PLAN)


def test_inputs_not_yet_committed_are_marked_on_the_baseline(tmp_path: Path) -> None:
    home, db, _ = _saved_then_changed(tmp_path)
    update_node(home, "wv0fmx0q", hours=5)
    head = git(home, "rev-parse", "HEAD").strip()
    ident = _save(home, db, "uncommitted", "2026-11-16T16:00:00Z")
    saved = json.loads((home / "baselines" / f"{ident}.json").read_text())
    assert (saved["dataHomeCommit"], saved["inputsChangedSinceCommit"]) == (head, True)


def test_a_save_commits_its_baseline_alone_and_another_sessions_change_stays_uncommitted(tmp_path: Path) -> None:
    home, db, _ = _saved_then_changed(tmp_path)
    update_node(home, "wv0fmx0q", hours=5)   # another session's change, uncommitted
    ident = _save(home, db, "weekly", "2026-11-16T16:00:00Z")
    assert git(home, "show", "--name-only", "--format=%s", "HEAD").split() == [
        f"chore({ROOT_ID}):", "baseline", "saved,", "weekly", f"({ident})", f"baselines/{ident}.json"]
    assert git(home, "status", "--porcelain") == " M nodes.jsonl\n"


def test_two_saves_under_one_name_both_succeed_and_a_name_finds_the_most_recent_an_id_its_own(tmp_path: Path) -> None:
    # Names may repeat (a weekly review); a name means the most recent with it.
    home, db, planned = _saved_then_changed(tmp_path)
    first = _only_id(home)
    second = _save(home, db, PLAN, "2026-11-16T15:00:00Z")
    _ok(cli("load", "--data-home", home, "--db", db))
    assert second != first and {p.stem for p in (home / "baselines").glob("*.json")} == {first, second}
    by_name = _ok(cli("baseline", "compare", PLAN, "--db", db, "--data-date", MONDAY))
    assert by_name.startswith(f"against baseline '{PLAN}' ({second}), saved 2026-11-16T15:00:00Z")
    assert _ok(cli("baseline", "compare", first, "--db", db, "--data-date", MONDAY)) == _expected(planned, first)
    assert [line.split()[0] for line in _ok(cli("baseline", "list", "--db", db)).splitlines()] == [first, second]


def test_an_id_is_found_before_a_name_of_the_same_form(tmp_path: Path) -> None:
    # A name is any lowercase hyphenated word, so a later baseline may be named with an earlier one's id;
    # compare finds the id first.
    home, db, _ = _saved_then_changed(tmp_path)
    first = _only_id(home)
    _save(home, db, first, "2026-11-16T15:00:00Z")
    _ok(cli("load", "--data-home", home, "--db", db))
    report = _ok(cli("baseline", "compare", first, "--db", db, "--data-date", MONDAY))
    assert report.startswith(f"against baseline '{PLAN}' ({first})")


def test_an_unknown_id_or_name_is_refused_naming_the_saved_ones(tmp_path: Path) -> None:
    home, db, _ = _saved_then_changed(tmp_path)
    unknown = cli("baseline", "compare", "no such plan", "--db", db, "--data-date", MONDAY)
    assert unknown.returncode == 1 and "no baseline has the id or the name 'no such plan'" in unknown.stderr
    assert f"{_only_id(home)} '{PLAN}'" in unknown.stderr


def test_a_baseline_file_not_named_by_an_id_is_refused_on_load(tmp_path: Path) -> None:
    home, db, _ = _saved_then_changed(tmp_path)
    ident = _only_id(home)
    (home / "baselines" / f"{ident}.json").rename(home / "baselines" / "plan-before-nsf.json")
    result = cli("load", "--data-home", home, "--db", db)
    assert result.returncode == 1 and "a baseline's file is named by its id; 'plan-before-nsf' is not a node id" in result.stderr


def test_with_no_baseline_saved_compare_says_how_to_save_one(tmp_path: Path) -> None:
    home = write_data_home(tmp_path / "data")
    commit_all(home, "fixture")
    db = tmp_path / "store.db"
    _ok(cli("load", "--data-home", home, "--db", db))
    result = cli("baseline", "compare", "--db", db, "--data-date", MONDAY)
    assert result.returncode == 1 and "save one with `cranepm baseline save <name>`, then `cranepm load`" in result.stderr


def test_list_and_compare_read_the_store_which_cranepm_load_fills(tmp_path: Path) -> None:
    # A baseline saved in the data home reaches list and compare only once `cranepm load` reads it into the
    # store; list and compare take no data home at all.
    home = write_data_home(tmp_path / "data")
    commit_all(home, "fixture")
    db = tmp_path / "store.db"
    _ok(cli("load", "--data-home", home, "--db", db))
    _ok(cli("baseline", "save", PLAN, "--data-home", home, "--db", db, "--data-date", MONDAY, "--saved-at", MONDAY))
    assert _ok(cli("baseline", "list", "--db", db)) == ""
    assert cli("baseline", "compare", "--db", db, "--data-date", MONDAY).returncode == 1
    loaded = _ok(cli("load", "--data-home", home, "--db", db))
    assert loaded.endswith(", with 1 baseline, into " + str(db) + "\n")
    assert _ok(cli("baseline", "list", "--db", db)).endswith(f"{PLAN}\n")
    assert _ok(cli("baseline", "list", "--db", db)).startswith(_only_id(home) + "  ")
    assert _ok(cli("baseline", "compare", "--db", db, "--data-date", MONDAY)).startswith(f"against baseline '{PLAN}'")
    refused = cli("baseline", "list", "--data-home", home, "--db", db)
    assert refused.returncode == 2 and "unrecognized arguments: --data-home" in refused.stderr


def test_a_name_that_is_not_lowercase_hyphenated_is_refused_naming_the_rule(tmp_path: Path) -> None:
    # A name is lowercase letters and digits joined by single hyphens.
    home, db, _ = _saved_then_changed(tmp_path)
    for bad in ("M3 close", "M3-close", "m3--close", "m3_close"):
        result = cli("baseline", "save", bad, "--data-home", home, "--db", db, "--data-date", MONDAY)
        assert result.returncode == 1 and "must be lowercase letters and digits joined by hyphens" in result.stderr, bad
