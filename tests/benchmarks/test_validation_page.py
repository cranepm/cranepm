"""The Validation page's generator (benchmarks/validation_page.py) refuses a scale report that holds the user's own
project tree, which a run before the default took the showcase's settings wrote under the published name, and reads
one that holds generated plans alone; and it takes the latest published report among folders and files."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "benchmarks"))

from scale_benchmark import PROJECT_TREE  # noqa: E402
from validation_page import SCALE, generated_sizes, latest, read_report  # noqa: E402

HEADER = "| network | runs | tasks |\n|---|---|---|\n"


def scale_report(folder: Path, name: str, rows: str) -> Path:
    path = folder / name
    path.write_text(f"# A scale report\n\nMachine: a machine.\n\nLoad: a load.\n\n## Summary by size\n\n{HEADER}{rows}")
    return path


def test_a_scale_report_holding_the_users_project_tree_is_refused(tmp_path: Path) -> None:
    generated = read_report(scale_report(tmp_path, f"{SCALE}-2026-01-01.md", "| 100 | 3 | 100 |\n"))
    assert [r["network"] for r in generated_sizes(generated)] == ["100"]
    own = read_report(scale_report(tmp_path, f"{SCALE}-2026-01-02.md", f"| {PROJECT_TREE} | 1 | 554 |\n| 100 | 3 | 100 |\n"))
    with pytest.raises(ValueError, match="own project tree"):
        generated_sizes(own)


def test_the_latest_published_report_among_folders_and_files_is_read(tmp_path: Path) -> None:
    folder = tmp_path / "reports"
    folder.mkdir()
    scale_report(folder, f"{SCALE}-2026-01-01.md", "| 100 | 3 | 100 |\n")
    scale_report(folder, f"{SCALE}-2026-01-03-own-plan.md", "| 100 | 3 | 100 |\n")  # never a published name
    other = scale_report(tmp_path, f"{SCALE}-2026-01-02.md", "| 200 | 3 | 200 |\n")
    assert latest([folder], SCALE).name == f"{SCALE}-2026-01-01.md"
    assert latest([folder, other], SCALE).name == other.name
