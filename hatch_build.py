"""The package's build hook: the wheel and the sdist carry the built dashboard, which git ignores.

The dashboard is built into src/cranepm/dashboard (`npm run build`; frontend/vite.config.ts). The wheel and the
sdist fail without it, so no package is made without the views; the sdist carries it, so a wheel built from the
sdist needs no Node. An editable install reads the package from src/, the dashboard with it once it is built, so
it carries nothing and needs no built views: a fresh clone installs before its frontend is built
(CONTRIBUTING.md, Set up).
"""

from pathlib import Path
from typing import Any

from hatchling.builders.hooks.plugin.interface import BuildHookInterface

DASHBOARD = "src/cranepm/dashboard"
INSTALLED = {"wheel": "cranepm/dashboard", "sdist": DASHBOARD}  # each target's path for the views


class DashboardHook(BuildHookInterface):  # type: ignore[type-arg]
    def initialize(self, version: str, build_data: dict[str, Any]) -> None:
        if version == "editable":
            return
        built = Path(self.root) / DASHBOARD
        if not built.is_dir():
            raise FileNotFoundError(f"{DASHBOARD} is missing: build the views first (make package)")
        build_data["force_include"][str(built)] = INSTALLED[self.target_name]
