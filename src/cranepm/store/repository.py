"""The `Repository` plug-in point: where inputs are stored.

A repository holds inputs only; derived values are computed every time by the engine. Saved
baselines are inputs: their dates were frozen when saved, and CranePM cannot compute them again. A new
storage is a new implementation beside `SqliteRepository`.
"""

from collections.abc import Sequence
from typing import Protocol

from cranepm.domain.model import Baseline, Category, State, TaskType


class Repository(Protocol):
    """Loads and replaces the stored inputs as one domain `State` with the saved baselines, and holds the registries."""

    def load_state(self) -> State:
        """Return every stored input as a validated `State`."""
        ...

    def replace_state(self, state: State, baselines: Sequence[Baseline] = ()) -> None:
        """Replace every stored input with `state` and the saved `baselines`, in one transaction."""
        ...

    def load_baselines(self) -> tuple[Baseline, ...]:
        """Return the saved baselines, oldest first."""
        ...

    def register_category(self, category: Category) -> bool:
        """Add `category` to the registry; return False when it is already registered as given.

        Registering a name already present with other settings is an error.
        """
        ...

    def register_task_type(self, task_type: TaskType) -> bool:
        """Add `task_type` to the registry; return False when it is already registered."""
        ...
