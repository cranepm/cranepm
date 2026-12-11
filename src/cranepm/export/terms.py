"""The contract's terms that need no models: an instant's text form, the two roles and the human's display
name. They live apart from the writer, whose generated models load Pydantic's schemas, so a
command that only reads them starts without importing the writer."""

from datetime import datetime, timezone

from cranepm.domain.model import State

HUMAN_ROLE = "human"  # the human role's resource id
AGENTS_ROLE = "agents"  # the agents role's resource id


def instant(value: datetime | None) -> str | None:
    """An instant in the contract's form, `YYYY-MM-DDTHH:MM:SSZ`."""
    return None if value is None else value.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def human_name(state: State) -> str:
    """The display name of the human role: the name of the resource whose id is the role `human`,
    an input the user configures. With no such resource, the role's own label."""
    for resource in state.resources:
        if resource.id == HUMAN_ROLE:
            return resource.name
    return "Human"
