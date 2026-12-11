"""The PSPLIB quality benchmark's own code (benchmarks/rcpsp_benchmark.py): its reading of PSPLIB's
reference files and instance names, its sample, its gap, and its report, on small inline instances
in PSPLIB's format; no PSPLIB file is needed."""

import json
import re
import sys
from datetime import date
from pathlib import Path

import pytest
from repository_files import BENCHMARKS

sys.path.insert(0, str(BENCHMARKS))

from rcpsp_benchmark import (  # noqa: E402
    Reference, Result, gap, instance_key, main, reference_rows, references, report, sampled,
)

OPT_TEXT = """\
Authors' Name           : E. Demeulemeester / W. Herroelen
Average CPU-Time : 28.97
==================================================================
Paramter Instance Makespan CPU-Time[sec.]
------------------------------------------------------------------
1       1         5       0.30
1       2         7       0.11
10      3         62      0.64
"""

HRS_TEXT = """\
solutionlist data/j30hrs.sm
===============================================================================
Par  Inst  Makespan  Date                     Author
===============================================================================
  1     1        5 Tue May 29 21:35:05 2007 R. Elshaer and E. Elsayed
  1     2        7 Tue May 29 22:35:05 2007 R. Elshaer and E. Elsayed
"""

# Two jobs between a supersource and a sink, each holding the one unit of one resource: 3 + 2 = 5.
INSTANCE = """\
************************************************************************
jobs (incl. supersource/sink ):  4
************************************************************************
PRECEDENCE RELATIONS:
jobnr.    #modes  #successors   successors
   1        1          2           2   3
   2        1          1           4
   3        1          1           4
   4        1          0
************************************************************************
REQUESTS/DURATIONS:
jobnr. mode duration  R 1
------------------------------------------------------------------------
  1      1     0       0
  2      1     3       1
  3      1     2       1
  4      1     0       0
************************************************************************
RESOURCEAVAILABILITIES:
  R 1
    1
************************************************************************
"""


def test_reference_rows_reads_each_data_line_and_no_header() -> None:
    assert reference_rows(OPT_TEXT) == {(1, 1): 5, (1, 2): 7, (10, 3): 62}
    assert reference_rows(HRS_TEXT) == {(1, 1): 5, (1, 2): 7}


def test_an_optimum_is_proven_by_the_opt_file_or_by_a_lower_bound_equal_to_the_best_known(tmp_path: Path) -> None:
    (tmp_path / "j30.hrs").write_text(HRS_TEXT)
    (tmp_path / "j30.opt").write_text(OPT_TEXT)
    (tmp_path / "j60.hrs").write_text(" 1  1  77 x\n 1  2  120 x\n 42  1  90 x\n")
    (tmp_path / "j60.lb").write_text("Par  Inst    LB         Author LB\n 1  1  77\n 1  2  105   Brucker & Knust\n")
    assert references(tmp_path, "j30") == {(1, 1): Reference(5, 5, None), (1, 2): Reference(7, 7, None)}
    assert references(tmp_path, "j60") == {
        (1, 1): Reference(77, 77, 77),  # LB equals the best known: proven
        (1, 2): Reference(120, None, 105),  # LB below the best known: open, its LB beside it
        (42, 1): Reference(90, None, None),  # no LB published
    }


def test_instance_names_read_parameter_and_instance_after_the_set_name() -> None:
    assert instance_key("j30", "j3010_1") == (10, 1)
    assert instance_key("j30", "j301_10") == (1, 10)
    assert instance_key("j120", "j12018_3") == (18, 3)
    with pytest.raises(ValueError, match="not an instance of set j60"):
        instance_key("j60", "j3010_1")


def test_the_sample_takes_every_nth_instance_in_numeric_order_from_the_first() -> None:
    names = [f"j30{p}_{i}" for p in (1, 2) for i in range(1, 11)]
    paths = [Path(f"{n}.sm") for n in sorted(names)]  # the order a folder lists them: j3010 before j302
    assert [p.stem for p in sampled("j30", paths, 5)] == ["j301_1", "j301_6", "j302_1", "j302_6"]
    assert len(sampled("j30", paths, 1)) == 20


def test_the_gap_is_to_the_optimum_when_proven_and_to_the_best_known_otherwise() -> None:
    assert gap(110, Reference(best_known=105, optimum=100, lower_bound=100)) == (10.0, "optimum")
    assert gap(126, Reference(best_known=120, optimum=None, lower_bound=100)) == (5.0, "best known")


def test_the_report_refuses_a_makespan_below_the_published_bound() -> None:
    refs = {"j30": {(1, 1): Reference(5, 5, None)}}
    below = Result("j30", "j301_1", 2, "OPTIMAL", 4, 4.0, 0.0, 0.0)
    with pytest.raises(ValueError, match="below the published bound 5"):
        report([below], refs, {"j30": 1}, {}, "a machine", date(2026, 1, 2))


def test_a_run_solves_each_instance_once_and_reports_source_machine_gap_and_times(tmp_path: Path) -> None:
    (tmp_path / "j60").mkdir()
    for name in ("j601_1", "j601_2"):
        (tmp_path / "j60" / f"{name}.sm").write_text(INSTANCE)
    (tmp_path / "j60.hrs").write_text(" 1  1  5 x\n 1  2  4 x\n")
    (tmp_path / "j60.lb").write_text(" 1  1  5\n")
    args = ["--folder", str(tmp_path), "--sets", "j60", "--date", "2026-01-02"]
    out = main(args)
    text = out.read_text()
    assert out == tmp_path / "reports" / "quality-2026-01-02.md"
    assert "Kolisch, R. and Sprecher, A. (1996)" in text
    assert "Machine: " in text and "OR-Tools" in text
    assert re.search(r"^Load: one-minute load average \d+\.\d\d as the run started and \d+\.\d\d as it ended\.$",
                     text, re.M)
    assert "| j601_1 | 2 | OPTIMAL | 5 | 5 | optimum | 5 | 5 | 0.0 |" in text
    assert "| j601_2 | 2 | OPTIMAL | 5 | 4 | best known | - | 5 | 25.0 |" in text
    assert "| j60 | 2 | 2 of 2 | 2 | 2 | 1 | 12.50 | 25.0 (j601_2) |" in text
    results = tmp_path / "reports" / "quality-2026-01-02.jsonl"
    rows = [json.loads(line) for line in results.read_text().splitlines()]
    assert [r["instance"] for r in rows] == ["j601_1", "j601_2"]
    main(args)  # a second run reads the results and solves nothing again
    assert len(results.read_text().splitlines()) == 2
