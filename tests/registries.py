"""The category and task-type registries the Python tests build states with.

A `State` accepts only registered categories and task types, so every test state names
these registries; the values cover the fixture's and the tests' own.
"""

from cranepm.domain.model import Category, TaskType

CATEGORIES = tuple(Category(name) for name in ("research", "service", "admin"))
TASK_TYPES = tuple(TaskType(name) for name in (
    "analysis", "code", "documentation", "papers", "paperwork", "talks", "admin",
))
