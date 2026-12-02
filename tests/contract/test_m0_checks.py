"""The contract's checks on its schemas and its fixture.

- The hand-checked fixture validates against the schema; five planted errors fail.
- The schema is valid draft 2020-12; a planted type error is refused.
- References in the fixture resolve, each project's parent among them, every id has the one form and is unique across
  projects and tasks, dependencies may cross projects, and there is no cycle.
- Every property of both schemas says what it means, and cites no private document and no principle, by its number or
  its slug.
"""

import copy
import json
import re
from pathlib import Path
from typing import Any

import pytest
from jsonschema import Draft202012Validator, SchemaError

NODE_ID = re.compile(r"^[0-9a-hjkmnp-tv-z]{8}$")  # eight characters of Crockford's base32

ROOT = Path(__file__).resolve().parents[2]
SCHEMA = json.loads((ROOT / "contract" / "dashboard-data.schema.json").read_text())
FIXTURE = json.loads((ROOT / "contract" / "fixtures" / "minimal.json").read_text())


def _task(data: dict[str, Any], slug: str) -> dict[str, Any]:
    return next(t for t in data["tasks"] if t["id"] == slug)


# ----- the fixture validates -----

def test_k1_the_fixture_validates() -> None:
    assert list(Draft202012Validator(SCHEMA).iter_errors(FIXTURE)) == []


def _k1_plant(change) -> dict[str, Any]:  # type: ignore[no-untyped-def]
    planted = copy.deepcopy(FIXTURE)
    change(planted)
    return planted


@pytest.mark.parametrize("name, change", [
    ("required field removed", lambda d: _task(d, "kvksfbxw").pop("title")),
    ("wrong type", lambda d: _task(d, "j8x8j1cf").__setitem__("remainingHours", "4")),
    ("status blocked", lambda d: _task(d, "kvksfbxw").__setitem__("status", "blocked")),
    ("instant without Z", lambda d: _task(d, "kvksfbxw").__setitem__("start", "2026-11-16T20:00:00")),
    ("extra property", lambda d: _task(d, "kvksfbxw").__setitem__("shortName", "Review")),
])
def test_k1_each_plant_fails_with_one_error(name: str, change) -> None:  # type: ignore[no-untyped-def]
    assert len(list(Draft202012Validator(SCHEMA).iter_errors(_k1_plant(change)))) == 1, name


# ----- the schema is valid -----

def test_k2_the_schema_is_valid_draft_2020_12() -> None:
    Draft202012Validator.check_schema(SCHEMA)


def test_k2_plant_an_unknown_type_is_refused() -> None:
    planted = copy.deepcopy(SCHEMA)
    planted["$defs"]["Task"]["properties"]["title"]["type"] = "strng"
    with pytest.raises(SchemaError):
        Draft202012Validator.check_schema(planted)


# ----- the fixture's references resolve -----

def reference_problems(d: dict[str, Any]) -> list[str]:
    out: list[str] = []
    pids = {p["id"] for p in d["projects"]}
    slugs = [t["id"] for t in d["tasks"]]
    known = set(slugs)
    every_id = [p["id"] for p in d["projects"]] + slugs
    dupes = sorted({s for s in every_id if every_id.count(s) > 1})
    if dupes:
        out.append("duplicate id(s): " + ", ".join(dupes))
    out += [f"{i}: not an id of the one form" for i in every_id if not NODE_ID.match(i)]
    groups = {t["id"] for t in d["tasks"] if t["kind"] == "group"}
    out += [f"{p['id']}: parent {p['parent']} not a project or group in file"
            for p in d["projects"] if p["parent"] is not None and p["parent"] not in pids | groups]
    for t in d["tasks"]:
        if t["project"] not in pids:
            out.append(f"{t['id']}: project {t['project']} not in file")
        if t["parent"] is not None and t["parent"] not in known:
            out.append(f"{t['id']}: parent {t['parent']} not in file")
        out += [f"{t['id']}: predecessor {x['predecessor']} not in file"
                for x in t["dependencies"] if x["predecessor"] not in known]
    out += [f"today: {s} not in file" for s in d["today"] if s not in known]
    graph = {t["id"]: [x["predecessor"] for x in t["dependencies"] if x["predecessor"] in known] for t in d["tasks"]}
    mark: dict[str, int] = {}

    def visit(n: str, stack: list[str]) -> None:
        mark[n] = 1
        stack.append(n)
        for m in graph.get(n, []):
            if mark.get(m) == 1:
                out.append("cycle: " + " -> ".join(stack[stack.index(m):] + [m]))
            elif not mark.get(m):
                visit(m, stack)
        stack.pop()
        mark[n] = 2

    for n in graph:
        if not mark.get(n):
            visit(n, [])
    return out


def test_k3_the_fixture_references_resolve_across_projects() -> None:
    assert reference_problems(FIXTURE) == []
    project_of = {t["id"]: t["project"] for t in FIXTURE["tasks"]}
    crossing = [(t["id"], x["predecessor"]) for t in FIXTURE["tasks"] for x in t["dependencies"]
                if project_of[x["predecessor"]] != t["project"]]
    assert crossing == [("vzqq7f7r", "s45tvwmk")]


def _rename_to_the_old_form(d: dict[str, Any]) -> None:
    _task(d, "z4h6m1d6")["id"] = "fx-11"
    _task(d, "yqkddq13")["dependencies"][0]["predecessor"] = "fx-11"


@pytest.mark.parametrize("change, expected", [
    (lambda d: _task(d, "kvksfbxw")["dependencies"][0].__setitem__("predecessor", "fx-99"), "predecessor fx-99 not in file"),
    (lambda d: _task(d, "qm4gpp99").__setitem__("id", "f84kdjss"), "duplicate id(s): f84kdjss"),
    (lambda d: _task(d, "qm4gpp99").__setitem__("id", d["projects"][1]["id"]), "duplicate id(s): ta3jcmwy"),
    (lambda d: _task(d, "j8x8j1cf")["dependencies"].append({"predecessor": "kvksfbxw", "lagHours": 0}), "cycle:"),
    (_rename_to_the_old_form, "fx-11: not an id of the one form"),
    (lambda d: d["projects"][0].__setitem__("parent", "s45tvwmk"), "parent s45tvwmk not a project or group in file"),
    (lambda d: d["projects"][0].__setitem__("parent", "zzzzzzzz"), "parent zzzzzzzz not a project or group in file"),
])
def test_k3_each_plant_is_flagged(change, expected: str) -> None:  # type: ignore[no-untyped-def]
    planted = copy.deepcopy(FIXTURE)
    change(planted)
    assert any(expected in p for p in reference_problems(planted))


# ----- every schema property says what it means, citing nothing private -----

NODES = json.loads((ROOT / "contract" / "nodes.schema.json").read_text())
# Each principle's slug, read from the two files that define them: a working principle's line
# starts "- <slug>. ", a design principle's table row "| <slug> | ".
WORKING_SLUG = re.compile(r"^- ([a-z0-9]+(?:-[a-z0-9]+)+)\. ", re.M)
DESIGN_SLUG = re.compile(r"^\| ([a-z0-9]+(?:-[a-z0-9]+)+) \| ", re.M)
PRINCIPLE_SLUGS = (WORKING_SLUG.findall((ROOT / "method" / "working-principles.md").read_text())
                   + DESIGN_SLUG.findall((ROOT / "docs" / "PRINCIPLES.md").read_text()))
PRIVATE = re.compile(r"SPEC|M0|Principle \d|ruling|\bplan\b|\b[SWKDC]\d+\b|ask A\d|\b(?:"
                     + "|".join(map(re.escape, PRINCIPLE_SLUGS)) + r")\b")


def undescribed(schema: dict[str, Any]) -> list[str]:
    """Each property, and each definition without properties, whose description is missing or cites
    a private document, a principle, a plan check or a ruling."""
    def bad(d: dict[str, Any]) -> bool:
        text = d.get("description", "")
        return not text.strip() or bool(PRIVATE.search(text))
    found = [f"(root).{k}" for k, v in schema.get("properties", {}).items() if bad(v)]
    for name, d in schema["$defs"].items():
        if "properties" in d:
            found += [f"{name}.{k}" for k, v in d["properties"].items() if bad(v)]
        elif bad(d):
            found.append(name)
    return found


@pytest.mark.parametrize("schema", [SCHEMA, NODES], ids=["dashboard-data", "nodes"])
def test_every_schema_property_says_what_it_means_citing_nothing_private(schema: dict[str, Any]) -> None:
    assert undescribed(schema) == []


def test_plant_a_citation_or_a_missing_description_is_flagged() -> None:
    planted = copy.deepcopy(SCHEMA)
    planted["$defs"]["Task"]["properties"]["purpose"]["description"] = "Why the task exists (SPEC" + "-V1 section 3)."  # built from parts, so no source line cites it
    planted["$defs"]["Task"]["properties"]["title"]["description"] = ""
    assert undescribed(planted) == ["Task.title", "Task.purpose"]


def test_both_principle_files_give_their_slugs() -> None:
    assert len(WORKING_SLUG.findall((ROOT / "method" / "working-principles.md").read_text())) > 1
    assert len(DESIGN_SLUG.findall((ROOT / "docs" / "PRINCIPLES.md").read_text())) > 1


@pytest.mark.parametrize("slug", PRINCIPLE_SLUGS)
def test_plant_a_principle_cited_by_its_slug_is_flagged(slug: str) -> None:
    planted = copy.deepcopy(SCHEMA)
    planted["$defs"]["Task"]["properties"]["purpose"]["description"] = f"Why the task exists ({slug})."
    assert undescribed(planted) == ["Task.purpose"]
