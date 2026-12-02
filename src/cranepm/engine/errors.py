"""Errors the engine raises; a cycle never reaches the data file."""


class CycleError(ValueError):
    """A dependency cycle, named by its tasks in order, starting from the smallest id."""

    def __init__(self, ids: tuple[str, ...]) -> None:
        self.ids = ids
        super().__init__("dependency cycle: " + " -> ".join(ids + ids[:1]))


class SchedulingInputError(ValueError):
    """The state cannot be scheduled as given, for example an owner with no availability."""


class SolverError(ValueError):
    """The solver found no schedule within its work limit."""
