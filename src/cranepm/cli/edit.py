"""`cranepm add <kind> <field>=<value> …` and `cranepm edit <id> <field>=<value> …`: the writers of nodes.jsonl.

Both take a node's fields as `field=value` words, in the field names of the node schema
(contract/nodes.schema.json; cranepm/cli/nodes.py). A value is read by its field's type:

- text fields (title, purpose, governance, parent, status, ...) take the value as written;
- numbers (hours, remaining_hours) and true/false fields (archived, attended) take that form;
- lists of names (places, serves) take names joined by commas: `serves=a,b`;
- `dependencies` takes predecessors joined by commas, each with an optional lag in working
  hours after a colon: `dependencies=k7qdm3vx,rym2k4c0:2`;
- `deadline` and `usage` take JSON: `deadline={"at": "2026-11-30T22:00:00Z", "kind": "soft"}`.

`field=` with no value removes the field. `cranepm edit` may change a node's kind, so a group becomes a
project in place, keeping its id and its children: a field the new kind does not allow is removed by
naming it with no value, and the edit is refused until the node fits its kind. `cranepm add` draws a
fresh id; a new task's status is not started unless given. Every change is checked before it is
written (`checked_nodes`): the node schema and the tree always, and when the data home loads, all of
`cranepm load` and one engine run; the file is written in its canonical form, and the change is
committed in the data home, alone, as `chore(<id>): added, <title>` or `chore(<id>): edited, <title>`
(`subject`), the fields an edit changed and the `--note` in its body (`commit_node`,
cranepm/cli/datahome.py).
"""

import json
from collections.abc import Iterable, Sequence
from typing import Any

from cranepm.cli.datahome import new_id
from cranepm.cli.inputs import InputError
from cranepm.cli.nodes import KINDS, line_problems, models, named

LIST_FIELDS = {"places", "serves"}
JSON_FIELDS = {"deadline", "usage"}


def assignments(words: Iterable[str]) -> list[tuple[str, str]]:
    """The `field=value` words, in order; a field given twice is refused."""
    found: list[tuple[str, str]] = []
    for word in words:
        field, equals, value = word.partition("=")
        if not equals or not field:
            raise InputError(f"{word!r} is not field=value; name a field of the node schema, e.g. title=Write the draft")
        if any(field == f for f, _ in found):
            raise InputError(f"{field} is given twice")
        found.append((field, value))
    return found


def _shape(kind: str, field: str) -> str:
    """How a field's value is written on the command line: text, number, flag, names, dependencies or json."""
    if field in LIST_FIELDS:
        return "names"
    if field == "dependencies":
        return "dependencies"
    if field in JSON_FIELDS:
        return "json"
    schema = models()[kind].model_json_schema()
    prop = schema["properties"].get(field)
    if prop is None:
        allowed = ", ".join(schema["properties"])
        raise InputError(f"{field} is not a field of a {kind}; a {kind} has {allowed}")
    options = prop.get("anyOf", [prop])
    types = {o.get("type") for o in options} - {"null"}
    if "number" in types:
        return "number"
    if "boolean" in types:
        return "flag"
    return "text"


def value(kind: str, field: str, text: str) -> Any:
    """The value of `field` for a node of `kind`, read from the command line's `text`."""
    shape = _shape(kind, field)
    if shape == "names":
        return [name.strip() for name in text.split(",") if name.strip()]
    if shape == "dependencies":
        found = []
        for item in (d.strip() for d in text.split(",") if d.strip()):
            predecessor, _, lag = item.partition(":")
            try:
                found.append({"predecessor": predecessor, "lag_hours": float(lag) if lag else 0.0})
            except ValueError as error:
                raise InputError(f"dependencies: the lag after ':' in {item!r} must be a number of hours") from error
        return found
    if shape == "json":
        try:
            return json.loads(text)
        except json.JSONDecodeError as error:
            raise InputError(f"{field} takes JSON, e.g. {field}={{...}}: {error.msg}") from error
    if shape == "number":
        try:
            return float(text)
        except ValueError as error:
            raise InputError(f"{field} takes a number of hours, got {text!r}") from error
    if shape == "flag":
        if text not in ("true", "false"):
            raise InputError(f"{field} takes true or false, got {text!r}")
        return text == "true"
    return text


def applied(record: dict[str, Any], changes: list[tuple[str, str]]) -> dict[str, Any]:
    """`record` with `changes` made: its kind first, then each field set, or removed when given no value.
    Refused, naming the node, when the result breaks the node schema."""
    result = dict(record)
    for field, text in changes:
        if field == "id":
            raise InputError(f"{named(record)}: an id is stable forever and never changes")
        if field == "kind":
            if text not in KINDS:
                raise InputError(f"kind must be project, group or task, got {text!r}")
            result["kind"] = text
    for field, text in changes:
        if field == "kind":
            continue
        if text == "":
            result.pop(field, None)
        else:
            result[field] = value(result["kind"], field, text)
    problems = line_problems(result)
    if problems:
        hint = ""
        allowed = set(models()[result["kind"]].model_fields)
        outside = [f for f in result if f not in allowed]
        if outside:
            hint = f"; remove {', '.join(f + '=' for f in outside)} or keep the node's kind"
        raise InputError("\n".join(f"{named(result)}: {p}" for p in problems) + hint)
    return result


def with_added(records: Sequence[dict[str, Any]], kind: str, words: Iterable[str],
               taken: set[str]) -> tuple[list[dict[str, Any]], str]:
    """`records` with a node of `kind` added, its fields from the `field=value` `words`, and its fresh id,
    drawn apart from every node's and from `taken` (`cranepm add`); a new task is not started unless given."""
    ident = new_id({r["id"] for r in records} | taken)
    start: dict[str, Any] = {"id": ident, "kind": kind}
    if kind == "task":
        start["status"] = "not_started"
    return [*records, applied(start, assignments(words))], ident


def with_edited(records: Sequence[dict[str, Any]], ident: str, words: Iterable[str],
                where: str) -> tuple[list[dict[str, Any]], dict[str, Any], dict[str, Any]]:
    """`records` with the node `ident` changed by the `field=value` `words` (`cranepm edit`), and that node
    before and after; `where` names the file for a node not found."""
    raw = next((r for r in records if r["id"] == ident), None)
    if raw is None:
        raise InputError(f"no node {ident} in {where}")
    changed = applied(raw, assignments(words))
    return [changed if r is raw else r for r in records], raw, changed


def changed_fields(before: dict[str, Any], after: dict[str, Any]) -> list[str]:
    """The fields an edit changed, set, removed or given a new value, in the node's order."""
    return [f for f in dict.fromkeys([*before, *after]) if before.get(f) != after.get(f)]


def subject(before: dict[str, Any] | None, after: dict[str, Any]) -> str:
    """The data home's commit subject for an add (`before` None) or an edit, in the form `cranepm status`
    writes (cranepm/cli/status.py): `chore(<id>): added, <title>` or `chore(<id>): edited, <title>`."""
    return f"chore({after['id']}): {'added' if before is None else 'edited'}, {after['title']}"
