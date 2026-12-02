"""The machine a benchmark ran on, for its report: each report names its machine."""

import os
import platform
import subprocess
from importlib.metadata import version


def processor() -> str:
    """The processor's name: macOS's brand string, or what the platform reports."""
    if platform.system() == "Darwin":
        found = subprocess.run(["sysctl", "-n", "machdep.cpu.brand_string"], capture_output=True, text=True)
        if found.returncode == 0 and found.stdout.strip():
            return found.stdout.strip()
    return platform.processor() or platform.machine()


def machine() -> str:
    """The processor and its cores, the system, and the versions of Python and the solver."""
    system = f"macOS {platform.mac_ver()[0]}" if platform.system() == "Darwin" else platform.platform()
    return (f"{processor()}, {os.cpu_count()} cores, {system}, Python {platform.python_version()}, "
            f"OR-Tools {version('ortools')}, PyJobShop {version('pyjobshop')}")
