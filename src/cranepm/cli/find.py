"""`cranepm find <words>`: find nodes by their words.

Ids are opaque codes, so a reader finds a node by what it says. Every word must appear,
ignoring case, in a project's title or goal, or in a group's or a task's title or purpose.
Projects are listed first, by id; then groups and tasks, by their nearest project's id and title.

    <id>  <title>
    <id>  <title>  [<status>]  <nearest project's id>
"""

from cranepm.domain.model import State
from cranepm.engine.critical_path import natural_key
from cranepm.engine.schedule import Schedule


def find(state: State, schedule: Schedule, words: list[str]) -> str:
    """The matching nodes as text, or "no match"."""
    wanted = [w.lower() for w in words]

    def matches(*texts: str) -> bool:
        haystack = " ".join(texts).lower()
        return all(w in haystack for w in wanted)

    projects = sorted((p for p in state.projects if matches(p.title, p.goal)), key=lambda p: natural_key(p.id))
    tasks = sorted((n for n in (*state.groups, *state.tasks) if matches(n.title, n.purpose or "")),
                   key=lambda t: (natural_key(state.project_of[t.id]), t.title.lower(), t.id))
    lines = [f"{p.id}  {p.title}" for p in projects]
    lines += [f"{t.id}  {t.title}  [{schedule.tasks[t.id].status.value}]  {state.project_of[t.id]}" for t in tasks]
    return "\n".join(lines or ["no match"]) + "\n"
